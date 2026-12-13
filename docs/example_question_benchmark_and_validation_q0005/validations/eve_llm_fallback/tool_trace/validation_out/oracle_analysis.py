import ee
import geemap


def _mask_s2_l1c(img: ee.Image) -> ee.Image:
    qa = img.select("QA60")
    clear = qa.bitwiseAnd(1 << 10).eq(0).And(qa.bitwiseAnd(1 << 11).eq(0))
    # Also exclude bright thick clouds missed by QA60 using B2 blue reflectance < 0.22
    scaled = img.select(["B2", "B3", "B4", "B8", "B11", "B12"]).divide(10000.0)
    not_cloud = scaled.select("B2").lt(0.22)
    return scaled.updateMask(clear.And(not_cloud)).copyProperties(img, ["system:time_start"])


def gee_main(
    ndvi_drop_threshold: float = 0.14,
    red_gain_threshold: float = 0.025,
    min_slope_deg: float = 4.0,
    min_patch_m2: float = 2000.0,
) -> tuple[str, geemap.Map]:
    # Town & Kubarnovo brdo hillslope corridor in Hrvatska Kostajnica (north of Una River)
    aoi = ee.Geometry.Rectangle([16.510, 45.218, 16.565, 45.242])

    # Copernicus GLO-30 (2024_1) 30 m Digital Surface Model
    dem_col = ee.ImageCollection("COPERNICUS/DEM/GLO30_2024_1").filterBounds(aoi)
    if dem_col.size().getInfo() == 0:
        raise ValueError("No COPERNICUS/DEM/GLO30_2024_1 tiles found over Hrvatska Kostajnica AOI.")
    dem_proj = dem_col.first().projection()
    dem = dem_col.select("DEM").mosaic().setDefaultProjection(dem_proj)
    wbm = dem_col.select("WBM").mosaic().setDefaultProjection(dem_proj)
    slope = ee.Terrain.slope(dem)

    # Immediate post-landslide spring window (Mar 15 - May 20, 2018) vs matched spring 2017 (Mar 15 - May 20, 2017)
    s2_pre_col = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2017-03-15", "2017-05-25")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 40))
        .map(_mask_s2_l1c)
    )
    s2_post_col = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2018-03-15", "2018-05-25")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 40))
        .map(_mask_s2_l1c)
    )
    if s2_pre_col.size().getInfo() == 0 or s2_post_col.size().getInfo() == 0:
        raise ValueError("Empty pre- or post-event Sentinel-2 L1C collection.")

    pre_med = s2_pre_col.median().clip(aoi)
    post_med = s2_post_col.median().clip(aoi)

    pre_ndvi = pre_med.normalizedDifference(["B8", "B4"]).rename("pre_ndvi")
    post_ndvi = post_med.normalizedDifference(["B8", "B4"]).rename("post_ndvi")
    ndvi_drop = pre_ndvi.subtract(post_ndvi).rename("ndvi_drop")
    red_gain = post_med.select("B4").subtract(pre_med.select("B4")).rename("red_gain")

    # Freshly exposed bare marl landslide scar on hillslopes (excluding Una River water and floodplain)
    scar_candidates = (
        ndvi_drop.gte(ndvi_drop_threshold)
        .And(red_gain.gte(red_gain_threshold))
        .And(pre_ndvi.gte(0.32))
        .And(slope.gte(min_slope_deg))
        .And(wbm.eq(0))
        .And(dem.gte(110.0))
        .And(dem.lte(220.0))
        .selfMask()
    )

    # Vectorize at 10 m UTM 33N
    raw_vectors = scar_candidates.reduceToVectors(
        geometry=aoi,
        crs="EPSG:32633",
        scale=10,
        geometryType="polygon",
        eightConnected=True,
        maxPixels=1e8,
    )

    def _with_area(feat: ee.Feature) -> ee.Feature:
        geom = feat.geometry()
        return feat.set("area_m2", geom.area(1))

    filtered_scars = raw_vectors.map(_with_area).filter(ee.Filter.gte("area_m2", min_patch_m2)).sort("area_m2", False)
    scar_count = filtered_scars.size().getInfo()
    if scar_count == 0:
        # Diagnostic fallback info in error message so we know observed max ndvi_drop/red_gain on hillslopes
        diag = (
            ndvi_drop.addBands(red_gain)
            .updateMask(slope.gte(min_slope_deg).And(wbm.eq(0)))
            .reduceRegion(reducer=ee.Reducer.percentile([95, 99, 100]), geometry=aoi, scale=10, maxPixels=1e8)
            .getInfo()
        )
        raise ValueError(f"No scar >= {min_patch_m2} m2 found; hillslope percentiles={diag}")

    main_scar = ee.Feature(filtered_scars.first())
    main_geom = main_scar.geometry()
    main_area_m2 = float(main_scar.get("area_m2").getInfo())
    main_area_km2 = main_area_m2 / 1e6

    total_scar_m2 = float(filtered_scars.aggregate_sum("area_m2").getInfo())
    total_scar_km2 = total_scar_m2 / 1e6

    # Measure full crown-to-toe slope elevation drop across the Kubarnovo brdo slope corridor (100 m buffer)
    slope_corridor = main_geom.buffer(100)
    elev_stats = dem.reduceRegion(
        reducer=ee.Reducer.minMax(),
        geometry=slope_corridor,
        scale=30,
        maxPixels=1e8,
    ).getInfo()
    elev_min = elev_stats.get("DEM_min")
    elev_max = elev_stats.get("DEM_max")
    if elev_min is None or elev_max is None:
        raise ValueError("Failed to compute DEM crown/toe elevation over landslide corridor.")
    elevation_drop_m = float(elev_max) - float(elev_min)

    # Sentinel-1 C-band GRD amplitude backscatter change
    s1_pre = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(aoi)
        .filterDate("2018-01-01", "2018-03-12")
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .select(["VV", "VH"])
        .mean()
    )
    s1_post = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(aoi)
        .filterDate("2018-03-14", "2018-05-31")
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .select(["VV", "VH"])
        .mean()
    )
    vh_diff_db = s1_post.select("VH").subtract(s1_pre.select("VH")).rename("vh_diff_db")
    s1_stats = vh_diff_db.reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=main_geom,
        scale=10,
        maxPixels=1e8,
    ).getInfo()
    vh_change_db = float(s1_stats.get("vh_diff_db") or 0.0)

    centroid = main_geom.centroid(1).coordinates().getInfo()

    m = geemap.Map()
    m.setCenter(float(centroid[0]), float(centroid[1]), 15)
    m.addLayer(
        pre_med,
        {"bands": ["B4", "B3", "B2"], "min": 0.03, "max": 0.20},
        "Pre-Landslide Sentinel-2 RGB (Spring 2017)",
    )
    m.addLayer(
        post_med,
        {"bands": ["B4", "B3", "B2"], "min": 0.03, "max": 0.22},
        "Post-Landslide Sentinel-2 RGB (Spring 2018)",
    )
    m.addLayer(
        ndvi_drop,
        {"min": -0.1, "max": 0.35, "palette": ["#2b83ba", "#ffffbf", "#fdae61", "#d7191c"]},
        "Sentinel-2 NDVI Drop (Spring 2017 - Spring 2018)",
    )
    m.addLayer(
        dem.clip(aoi),
        {"min": 105, "max": 215, "palette": ["#1a9850", "#fee08b", "#d73027", "#ffffff"]},
        "Copernicus DEM GLO-30 (m)",
        False,
    )
    m.addLayer(
        filtered_scars.style(color="ff0055", fillColor="ff005566", width=2),
        {},
        "Detected March 2018 Landslide Scar Polygons",
    )

    result_xml = (
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>active_landslide_area</VARIABLE_NAME>\n"
        f"  <VALUE>{main_area_km2:.4f}</VALUE>\n"
        f"  <UNITS>km^2</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>aoi_total_disturbed_hillslope_area</VARIABLE_NAME>\n"
        f"  <VALUE>{total_scar_km2:.4f}</VALUE>\n"
        f"  <UNITS>km^2</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>crown_to_toe_elevation_drop</VARIABLE_NAME>\n"
        f"  <VALUE>{elevation_drop_m:.2f}</VALUE>\n"
        f"  <UNITS>m</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>crown_elevation_egm2008</VARIABLE_NAME>\n"
        f"  <VALUE>{float(elev_max):.2f}</VALUE>\n"
        f"  <UNITS>m</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>toe_elevation_egm2008</VARIABLE_NAME>\n"
        f"  <VALUE>{float(elev_min):.2f}</VALUE>\n"
        f"  <UNITS>m</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>sentinel1_grd_vh_backscatter_change</VARIABLE_NAME>\n"
        f"  <VALUE>{vh_change_db:.2f}</VALUE>\n"
        f"  <UNITS>dB</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>scar_centroid_lon_lat</VARIABLE_NAME>\n"
        f"  <VALUE>{centroid[0]:.5f},{centroid[1]:.5f}</VALUE>\n"
        f"  <UNITS>deg</UNITS>\n"
        f"</RESULT>"
    )
    return result_xml, m
