import ee
import geemap


def gee_main(
    cs_threshold: float = 0.60,
    pre_ndvi_min: float = 0.42,
    post_ndvi_max: float = 0.36,
    ndvi_drop_min: float = 0.18,
    min_slope_deg: float = 5.0,
    min_elev_m: float = 110.0,
    min_cluster_px: int = 15,
) -> tuple[str, geemap.Map]:
    # Exact Kubarnovo brdo - Stari put hillside AOI in Hrvatska Kostajnica (OSM: 45.2274 N, 16.5607 E)
    aoi = ee.Geometry.Rectangle([16.553, 45.224, 16.567, 45.234])

    # 30 m SRTM Digital Elevation Model (non-deprecated)
    dem = ee.Image("USGS/SRTMGL1_003").select("elevation")
    slope = ee.Terrain.slope(dem)

    # Harmonized Sentinel-2 Level-1C paired with Cloud Score+ clear-sky mask
    s2 = ee.ImageCollection("COPERNICUS/S2_HARMONIZED").filterBounds(aoi)
    cs_plus = ee.ImageCollection("GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED").filterBounds(aoi)
    s2_linked = s2.linkCollection(cs_plus, ["cs_cdf"])

    def _prep_s2(img: ee.Image) -> ee.Image:
        clear = img.select("cs_cdf").gte(cs_threshold)
        scaled = img.select(["B2", "B3", "B4", "B8"]).multiply(0.0001)
        ndvi = scaled.normalizedDifference(["B8", "B4"]).rename("NDVI")
        return scaled.addBands(ndvi).updateMask(clear).copyProperties(img, ["system:time_start"])

    # Matched spring / early-summer phenological windows before vs. immediately after March 13, 2018
    pre_col = s2_linked.filterDate("2017-03-20", "2017-07-15").map(_prep_s2)
    post_col = s2_linked.filterDate("2018-03-20", "2018-07-15").map(_prep_s2)

    pre_count = pre_col.size().getInfo()
    post_count = post_col.size().getInfo()
    if pre_count == 0 or post_count == 0:
        raise ValueError(f"Insufficient Sentinel-2 imagery: pre={pre_count}, post={post_count}")

    pre_med = pre_col.median().clip(aoi)
    post_med = post_col.median().clip(aoi)

    pre_ndvi = pre_med.select("NDVI")
    post_ndvi = post_med.select("NDVI")
    ndvi_drop = pre_ndvi.subtract(post_ndvi).rename("NDVI_DROP")

    # Bare-earth landslide scar pixels on Kubarnovo brdo hillside above Una River floodplain
    raw_scar = (
        pre_ndvi.gte(pre_ndvi_min)
        .And(post_ndvi.lte(post_ndvi_max))
        .And(ndvi_drop.gte(ndvi_drop_min))
        .And(slope.gte(min_slope_deg))
        .And(dem.gte(min_elev_m))
    )

    scar_10m = raw_scar.selfMask().reproject(crs="EPSG:32633", scale=10)
    cc = scar_10m.connectedPixelCount(512, True)
    clean_scar = scar_10m.updateMask(cc.gte(min_cluster_px))

    # Compute landslide scar area in km^2
    area_img = clean_scar.multiply(ee.Image.pixelArea()).divide(1e6).rename("area_km2")
    area_stats = area_img.reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=aoi,
        scale=10,
        maxPixels=1e9,
    ).getInfo()

    scar_area_km2 = float(area_stats.get("area_km2") or 0.0)
    if scar_area_km2 <= 0.0:
        raise ValueError("No coherent landslide scar detected under current thresholds.")

    # Compute crown-to-toe elevation span (m) across the detected landslide scar
    scar_elev = dem.updateMask(clean_scar).reduceRegion(
        reducer=ee.Reducer.minMax(),
        geometry=aoi,
        scale=10,
        maxPixels=1e9,
    ).getInfo()

    elev_min = scar_elev.get("elevation_min")
    elev_max = scar_elev.get("elevation_max")
    if elev_min is None or elev_max is None:
        raise ValueError("Could not extract DEM min/max over detected landslide scar.")

    elev_drop_m = float(elev_max) - float(elev_min)

    # Sentinel-1 C-band GRD backscatter change over scar (amplitude-only; GEE lacks SLC phase for DInSAR)
    s1 = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(aoi)
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .select("VV")
    )
    s1_pre = s1.filterDate("2018-01-01", "2018-03-12").mean()
    s1_post = s1.filterDate("2018-03-14", "2018-05-31").mean()
    s1_diff_db = s1_post.subtract(s1_pre).rename("VV_diff_dB")
    s1_stats = s1_diff_db.updateMask(clean_scar).reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=aoi,
        scale=10,
        maxPixels=1e9,
    ).getInfo()
    vv_diff_val = float(s1_stats.get("VV_diff_dB") or 0.0)

    m = geemap.Map()
    m.centerObject(aoi, 16)
    m.addLayer(
        pre_med,
        {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.25},
        "Pre-Landslide Sentinel-2 RGB (Spring-Summer 2017)",
        False,
    )
    m.addLayer(
        post_med,
        {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.25},
        "Post-Landslide Sentinel-2 RGB (Spring-Summer 2018)",
        True,
    )
    m.addLayer(
        ndvi_drop,
        {"min": -0.1, "max": 0.45, "palette": ["#2b83ba", "#ffffbf", "#d7191c"]},
        "NDVI Loss (2017 minus 2018)",
        False,
    )
    m.addLayer(
        dem.clip(aoi),
        {"min": 100, "max": 200, "palette": ["#006837", "#78c679", "#ffffcc", "#d95f0e", "#993404"]},
        "SRTM 30m Elevation (m a.s.l.)",
        False,
    )
    m.addLayer(
        clean_scar,
        {"palette": ["#ff0055"]},
        "Detected March 2018 Landslide Scar (10 m)",
        True,
    )

    # Measurement units: km^2 for scar area, m for elevation bounds/drop, dB for S1 GRD VV backscatter shift
    result_xml = (
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>landslide_scar_area</VARIABLE_NAME>\n"
        f"  <VALUE>{scar_area_km2:.4f}</VALUE>\n"
        f"  <UNITS>km^2</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>scar_elevation_drop</VARIABLE_NAME>\n"
        f"  <VALUE>{elev_drop_m:.2f}</VALUE>\n"
        f"  <UNITS>m</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>scar_crown_elevation</VARIABLE_NAME>\n"
        f"  <VALUE>{float(elev_max):.2f}</VALUE>\n"
        f"  <UNITS>m</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>scar_toe_elevation</VARIABLE_NAME>\n"
        f"  <VALUE>{float(elev_min):.2f}</VALUE>\n"
        f"  <UNITS>m</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>sentinel1_grd_vv_shift</VARIABLE_NAME>\n"
        f"  <VALUE>{vv_diff_val:.2f}</VALUE>\n"
        f"  <UNITS>dB</UNITS>\n"
        f"</RESULT>"
    )
    return result_xml, m
