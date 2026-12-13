import ee
import geemap


def _mask_s2_sr(img: ee.Image) -> ee.Image:
    scl = img.select("SCL")
    # Keep vegetation (4), bare soils (5), water (6), unclassified (7) - exclude cloud/shadow/snow
    clear = scl.eq(4).Or(scl.eq(5)).Or(scl.eq(6))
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
    return optical.addBands([ndvi, bsi]).updateMask(clear)


def gee_main(
    ndvi_drop_threshold: float = 0.22,
    slope_min_deg: float = 6.0,
    aoi_buffer_m: float = 1500.0,
) -> tuple[str, geemap.Map]:
    """
    Independent GEE Earth Observation replication over Hrvatska Kostajnica, Croatia
    for the March 13, 2018 landslide (using Sentinel-2 10 m SR, Copernicus GLO-30 DEM,
    Sentinel-1 GRD backscatter, and JRC GHSL built-up surface — zero hardcoded event values).
    """
    # Search AOI centered on Hrvatska Kostajnica hillslope (from candidate AOI center)
    center = ee.Geometry.Point([16.539, 45.228])
    aoi = ee.Geometry.Point([16.5491384, 45.2228815]).buffer(aoi_buffer_m).union(
        center.buffer(aoi_buffer_m), 1
    )

    # 1. Copernicus GLO-30 DEM (30 m)
    dem_col = ee.ImageCollection("COPERNICUS/DEM/GLO30").filterBounds(aoi)
    proj = dem_col.first().select("DEM").projection()
    dem = dem_col.select("DEM").mosaic().setDefaultProjection(proj)
    slope = ee.Terrain.slope(dem)

    # 2. Sentinel-2 Surface Reflectance pre-event (Apr-Sep 2017) vs post-event (Apr-Sep 2018)
    s2 = ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED").filterBounds(aoi).filter(
        ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 50)
    )
    pre_col = s2.filterDate("2017-05-01", "2017-09-30").map(_mask_s2_sr)
    post_col = s2.filterDate("2018-04-01", "2018-09-30").map(_mask_s2_sr)

    if pre_col.size().getInfo() == 0 or post_col.size().getInfo() == 0:
        raise ValueError("Empty Sentinel-2 collection for pre- or post-event window.")

    pre = pre_col.median()
    post = post_col.median()

    ndvi_drop = pre.select("NDVI").subtract(post.select("NDVI")).rename("NDVI_DROP")
    bsi_gain = post.select("BSI").subtract(pre.select("BSI")).rename("BSI_GAIN")

    # Hillslope mask above Una River floodplain (>110 m EGM2008, slope >= slope_min_deg, north of Una river)
    una_north = ee.Geometry.Polygon(
        [[[16.515, 45.220], [16.565, 45.220], [16.565, 45.242], [16.515, 45.242], [16.515, 45.220]]]
    )
    hillslope_mask = dem.gt(110).And(slope.gte(slope_min_deg))

    # Candidate bare-earth landslide scar pixels: strong vegetation loss + bare-soil increase on hillslope
    raw_scar = (
        pre.select("NDVI")
        .gt(0.50)
        .And(ndvi_drop.gt(ndvi_drop_threshold))
        .And(bsi_gain.gt(0.12))
        .And(hillslope_mask)
        .selfMask()
    )

    # Keep contiguous patches >= 15 pixels (~0.15 ha at 10 m) to suppress isolated tree cuts
    patch_size = raw_scar.connectedPixelCount(256, eightConnected=True)
    scar_mask = raw_scar.updateMask(patch_size.gte(15))

    scar_geom_fc = scar_mask.reduceToVectors(
        geometry=aoi.intersection(una_north, 1),
        scale=10,
        geometryType="polygon",
        eightConnected=True,
        maxPixels=1e8,
    )

    # Compute area of each polygon so we can inspect the largest contiguous landslide scar
    def _add_area(feat: ee.Feature) -> ee.Feature:
        return feat.set("area_ha", feat.geometry().area(1).divide(10000.0))

    scar_with_area = scar_geom_fc.map(_add_area).sort("area_ha", False)
    patch_count = scar_with_area.size().getInfo()
    if patch_count == 0:
        raise ValueError("No contiguous hillslope bare-soil scar detected under thresholds.")

    main_scar = ee.Feature(scar_with_area.first()).geometry()
    landslide_area_ha = float(ee.Feature(scar_with_area.first()).get("area_ha").getInfo())

    # 3. Elevation drop across the detected main landslide scar (max - min DEM in m)
    elev_stats = dem.reduceRegion(
        reducer=ee.Reducer.minMax(),
        geometry=main_scar.buffer(15),
        scale=10,
        maxPixels=1e8,
    ).getInfo()
    elev_min = elev_stats.get("DEM_min")
    elev_max = elev_stats.get("DEM_max")
    if elev_min is None or elev_max is None:
        raise ValueError("Failed to extract DEM min/max over detected scar.")
    elevation_drop_m = float(elev_max - elev_min)

    # 4. Sentinel-1 C-band check: GEE hosts GRD amplitude (dB), NOT SLC phase required for DInSAR (cm)
    s1 = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(main_scar)
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .filter(ee.Filter.eq("instrumentMode", "IW"))
    )
    s1_pre = s1.filterDate("2018-01-01", "2018-03-12").select("VV").mean()
    s1_post = s1.filterDate("2018-03-14", "2018-05-31").select("VV").mean()
    s1_diff_db = float(
        s1_post.subtract(s1_pre)
        .reduceRegion(ee.Reducer.mean(), main_scar, 10)
        .get("VV")
        .getInfo()
    )

    # 5. JRC GHSL 2018 10 m residential built-up surface inside/adjacent (30 m toe buffer) to detected scar
    ghsl_img = ee.ImageCollection("JRC/GHSL/P2023A/GHS_BUILT_S_10m").mosaic()
    res_built = ghsl_img.select("built_surface").subtract(ghsl_img.select("built_surface_nres")).max(0)
    built_m2 = float(
        res_built.reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=main_scar.buffer(30),
            scale=10,
            maxPixels=1e8,
        )
        .get("built_surface")
        .getInfo()
        or 0.0
    )
    # Approximate rural single-family building footprint (~120 m2 per household structure)
    estimated_structures = round(built_m2 / 120.0, 1)

    result_xml = f"""<RESULT>
  <VARIABLE_NAME>landslide_area</VARIABLE_NAME>
  <VALUE>{landslide_area_ha:.2f}</VALUE>
  <UNITS>ha</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>elevation_drop</VARIABLE_NAME>
  <VALUE>{elevation_drop_m:.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>s1_grd_vv_backscatter_change</VARIABLE_NAME>
  <VALUE>{s1_diff_db:.2f}</VALUE>
  <UNITS>dB</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>ghsl_affected_structures_proxy</VARIABLE_NAME>
  <VALUE>{estimated_structures:.1f}</VALUE>
  <UNITS>households_proxy</UNITS>
</RESULT>"""

    m = geemap.Map()
    m.centerObject(main_scar, 15)
    m.addLayer(
        pre.select(["B4", "B3", "B2"]),
        {"min": 0.02, "max": 0.25},
        "Sentinel-2 Pre-Event RGB (Summer 2017)",
    )
    m.addLayer(
        post.select(["B4", "B3", "B2"]),
        {"min": 0.02, "max": 0.25},
        "Sentinel-2 Post-Event RGB (Spring-Summer 2018)",
    )
    m.addLayer(
        ndvi_drop.clip(aoi),
        {"min": -0.1, "max": 0.5, "palette": ["#2b83ba", "#ffffbf", "#d7191c"]},
        "NDVI Loss (2017 - 2018)",
    )
    m.addLayer(
        scar_mask,
        {"palette": ["#ff0055"]},
        "Detected Landslide Scar (S2 + GLO-30 Slope)",
    )
    return result_xml, m
