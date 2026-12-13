import ee
import geemap


def _mask_s2_l1c(img: ee.Image) -> ee.Image:
    qa = img.select("QA60")
    cloud_bit_mask = 1 << 10
    cirrus_bit_mask = 1 << 11
    mask = qa.bitwiseAnd(cloud_bit_mask).eq(0).And(qa.bitwiseAnd(cirrus_bit_mask).eq(0))
    optical = img.select(["B2", "B3", "B4", "B8", "B11"]).multiply(0.0001)
    ndvi = optical.normalizedDifference(["B8", "B4"]).rename("NDVI")
    bsi = (
        optical.select("B11")
        .add(optical.select("B4"))
        .subtract(optical.select("B8").add(optical.select("B2")))
        .divide(
            optical.select("B11")
            .add(optical.select("B4"))
            .add(optical.select("B8"))
            .add(optical.select("B2"))
        )
        .rename("BSI")
    )
    return optical.addBands([ndvi, bsi]).updateMask(mask)


def gee_main(
    dndvi_threshold: float = -0.15,
    post_ndvi_max: float = 0.52,
    min_slope_deg: float = 4.0,
) -> tuple[str, geemap.Map]:
    # Hrvatska Kostajnica AOI spanning town & Kubarnovo brdo / Stari put (45.223-45.235 N, 16.530-16.568 E)
    aoi = ee.Geometry.Rectangle([16.530, 45.223, 16.568, 45.235])
    # Focused hillslope search zone around Kubarnovo brdo / Stari put (OSM: 45.2274 N, 16.5607 E)
    stari_put_zone = ee.Geometry.Rectangle([16.554, 45.224, 16.566, 45.232])

    # 1. NASADEM 30 m void-filled elevation (m above EGM96 geoid / sea level)
    dem = ee.Image("NASA/NASADEM_HGT/001").select("elevation")
    slope = ee.Terrain.slope(dem)

    # 2. Pre-event (Summer 2017) vs Immediate Post-event (Apr-Jul 2018) Sentinel-2 10 m composites
    s2_pre_col = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2017-05-15", "2017-09-15")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 25))
        .map(_mask_s2_l1c)
    )
    s2_post_col = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2018-04-01", "2018-07-15")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 25))
        .map(_mask_s2_l1c)
    )

    pre_count = s2_pre_col.size().getInfo()
    post_count = s2_post_col.size().getInfo()
    if not pre_count or not post_count:
        raise ValueError(f"Insufficient Sentinel-2 scenes: pre={pre_count}, post={post_count}")

    s2_pre = s2_pre_col.median().clip(aoi)
    s2_post = s2_post_col.median().clip(aoi)
    dndvi = s2_post.select("NDVI").subtract(s2_pre.select("NDVI")).rename("dNDVI")
    dbsi = s2_post.select("BSI").subtract(s2_pre.select("BSI")).rename("dBSI")

    # 3. Detect bare-soil landslide scar on the Kubarnovo brdo / Stari put hillslope (elev >= 110 m, slope >= 4 deg)
    hillslope_mask = dem.gte(110.0).And(dem.lte(190.0)).And(slope.gte(min_slope_deg))
    candidate_scar = (
        dndvi.lte(dndvi_threshold)
        .And(s2_pre.select("NDVI").gte(0.45))
        .And(s2_post.select("NDVI").lte(post_ndvi_max))
        .And(dbsi.gte(0.05))
        .And(hillslope_mask)
        .selfMask()
    )

    vectors = candidate_scar.reduceToVectors(
        geometry=stari_put_zone,
        scale=10,
        geometryType="polygon",
        eightConnected=True,
        maxPixels=1e8,
    )
    with_area = vectors.map(lambda f: f.set("area_m2", f.geometry().area(1)))
    vec_count = with_area.size().getInfo()
    if not vec_count:
        raise ValueError("No hillslope bare-soil landslide scar polygons detected on Kubarnovo brdo / Stari put.")

    # Also compute total hillslope scar area across contiguous/nearby disturbed patches >= 1000 m2 on Stari put slope
    significant_scars = with_area.filter(ee.Filter.gte("area_m2", 1000))
    sig_count = significant_scars.size().getInfo()
    active_fc = significant_scars if sig_count and sig_count > 0 else with_area

    main_scar = ee.Feature(active_fc.sort("area_m2", False).first())
    union_geom = active_fc.geometry()
    main_area_m2 = float(main_scar.get("area_m2").getInfo())
    total_scar_area_m2 = float(union_geom.area(1).getInfo())

    # 4. Elevation profile across the detected Stari put landslide zone (buffered 20 m to capture 30 m DEM crown & toe)
    scar_buffered = union_geom.buffer(20)
    elev_stats = dem.reduceRegion(
        reducer=ee.Reducer.minMax().combine(ee.Reducer.mean(), sharedInputs=True),
        geometry=scar_buffered,
        scale=10,
        maxPixels=1e8,
    ).getInfo()

    crown_elev_m = elev_stats.get("elevation_max")
    toe_elev_m = elev_stats.get("elevation_min")
    if crown_elev_m is None or toe_elev_m is None:
        raise ValueError("Failed to extract NASADEM elevation stats over landslide scar.")

    crown_elev_m = float(crown_elev_m)
    toe_elev_m = float(toe_elev_m)
    elevation_drop_m = crown_elev_m - toe_elev_m

    # Also check full Kubarnovo brdo slope profile above Stari put for topographic reference
    slope_profile_stats = dem.reduceRegion(
        reducer=ee.Reducer.minMax(),
        geometry=stari_put_zone,
        scale=30,
        maxPixels=1e8,
    ).getInfo()

    # 5. Sentinel-1 GRD C-band VV backscatter change across March 13, 2018
    s1_pre = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(aoi)
        .filterDate("2018-01-15", "2018-03-12")
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .select("VV")
        .mean()
    )
    s1_post = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(aoi)
        .filterDate("2018-03-14", "2018-05-15")
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .select("VV")
        .mean()
    )
    s1_dvv = s1_post.subtract(s1_pre).rename("dVV_dB")
    dvv_stats = s1_dvv.reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=union_geom,
        scale=10,
        maxPixels=1e8,
    ).getInfo()
    mean_dvv_db = float(dvv_stats.get("dVV_dB") or 0.0)

    centroid = union_geom.centroid(1).coordinates().getInfo()

    m = geemap.Map(center=[45.2275, 16.5600], zoom=15)
    m.addLayer(
        s2_pre,
        {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.25},
        "Sentinel-2 Pre-Landslide RGB (Summer 2017)",
    )
    m.addLayer(
        s2_post,
        {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.25},
        "Sentinel-2 Post-Landslide RGB (Apr-Jul 2018)",
    )
    m.addLayer(
        dndvi,
        {"min": -0.45, "max": 0.20, "palette": ["#b91c1c", "#f97316", "#fef08a", "#22c55e"]},
        "Sentinel-2 dNDVI (2018 minus 2017)",
    )
    m.addLayer(
        dem.clip(aoi),
        {"min": 100, "max": 195, "palette": ["#0ea5e9", "#22c55e", "#eab308", "#a16207", "#7f1d1d"]},
        "NASADEM 30 m Elevation (m)",
        False,
    )
    m.addLayer(
        active_fc.style(color="FF0000", fillColor="FF000044", width=2),
        {},
        "Detected March 2018 Stari Put Landslide Scar",
    )

    # Units: m^2 for area, m for elevation drop and elevations, dB for Sentinel-1 backscatter change
    result_xml = f"""<RESULT>
  <VARIABLE_NAME>total_area</VARIABLE_NAME>
  <VALUE>{total_scar_area_m2:.1f}</VALUE>
  <UNITS>m^2</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>elevation_drop</VARIABLE_NAME>
  <VALUE>{elevation_drop_m:.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>crown_elevation</VARIABLE_NAME>
  <VALUE>{crown_elev_m:.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>toe_elevation</VARIABLE_NAME>
  <VALUE>{toe_elev_m:.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>sentinel1_vv_backscatter_change</VARIABLE_NAME>
  <VALUE>{mean_dvv_db:.2f}</VALUE>
  <UNITS>dB</UNITS>
</RESULT>
<!-- main_patch_m2={main_area_m2:.1f} centroid={centroid[0]:.5f},{centroid[1]:.5f} zone_elev={slope_profile_stats} -->"""
    return result_xml, m
