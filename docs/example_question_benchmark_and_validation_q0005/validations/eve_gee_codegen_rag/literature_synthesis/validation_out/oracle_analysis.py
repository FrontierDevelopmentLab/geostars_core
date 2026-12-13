"""Independent GEE empirical oracle check for the March 2018 Hrvatska Kostajnica landslide."""

import ee
import geemap


def gee_main(
    dndvi_threshold: float = -0.12,
    dbsi_threshold: float = 0.06,
    min_slope_deg: float = 4.0,
    s1_db_change_threshold: float = 2.0,
) -> tuple[str, geemap.Map]:
    # Target AOI over Hrvatska Kostajnica & Kubarnovo brdo (~45.225-45.235 N, 16.53-16.55 E)
    aoi = ee.Geometry.Rectangle([16.53, 45.225, 16.55, 45.235])
    # Core southeastern slope of Kubarnovo brdo / Stari put neighborhood
    kubarnovo_slope = ee.Geometry.Rectangle([16.536, 45.226, 16.548, 45.233])

    # Topography from Copernicus GLO-30 & SRTM 30m
    srtm = ee.Image("USGS/SRTMGL1_003")
    elevation = srtm.select("elevation").clip(aoi)
    slope = ee.Terrain.slope(srtm).clip(aoi)
    hillslope_mask = slope.gte(min_slope_deg)

    # Clear-sky peak-summer Sentinel-2 Surface Reflectance: July-Aug 2017 (pre) vs July-Aug 2018 (post)
    bands = ["B2", "B3", "B4", "B8", "B11"]
    s2_pre = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2017-06-15", "2017-09-15")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 15))
        .select(bands)
    )
    s2_post = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2018-06-15", "2018-09-15")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 15))
        .select(bands)
    )

    if s2_pre.size().getInfo() == 0 or s2_post.size().getInfo() == 0:
        raise ValueError("Empty clear-sky summer S2_SR_HARMONIZED collection.")

    pre_med = s2_pre.median().clip(aoi)
    post_med = s2_post.median().clip(aoi)

    ndvi_pre = pre_med.normalizedDifference(["B8", "B4"]).rename("ndvi_pre")
    ndvi_post = post_med.normalizedDifference(["B8", "B4"]).rename("ndvi_post")
    dndvi = ndvi_post.subtract(ndvi_pre).rename("dndvi")

    # Bare Soil Index (BSI) change to capture exposed marl/clay scarp & displaced residential plots
    bsi_pre = pre_med.expression(
        "((SWIR + RED) - (NIR + BLUE)) / ((SWIR + RED) + (NIR + BLUE))",
        {"SWIR": pre_med.select("B11"), "RED": pre_med.select("B4"), "NIR": pre_med.select("B8"), "BLUE": pre_med.select("B2")},
    )
    bsi_post = post_med.expression(
        "((SWIR + RED) - (NIR + BLUE)) / ((SWIR + RED) + (NIR + BLUE))",
        {"SWIR": post_med.select("B11"), "RED": post_med.select("B4"), "NIR": post_med.select("B8"), "BLUE": post_med.select("B2")},
    )
    dbsi = bsi_post.subtract(bsi_pre).rename("dbsi")

    scar_raw = (
        hillslope_mask
        .And(dndvi.lt(dndvi_threshold))
        .And(dbsi.gt(dbsi_threshold))
        .rename("scar")
        .reproject(crs="EPSG:32633", scale=10)
    )
    connected = scar_raw.selfMask().connectedPixelCount(maxSize=256, eightConnected=True)
    scar_clean = scar_raw.And(connected.gte(5)).selfMask()

    scar_area_m2 = (
        scar_clean.multiply(ee.Image.pixelArea())
        .reduceRegion(reducer=ee.Reducer.sum(), geometry=aoi, scale=10, maxPixels=1e8)
        .get("scar")
        .getInfo()
    )
    scar_area_ha = round(float(scar_area_m2 or 0.0) / 10000.0, 2)

    # SRTM elevation relief over Kubarnovo brdo SE slope and over detected optical scar
    slope_elev = elevation.reduceRegion(
        reducer=ee.Reducer.minMax(), geometry=kubarnovo_slope, scale=30, maxPixels=1e8
    ).getInfo()
    kubarnovo_relief_m = round(float(slope_elev["elevation_max"]) - float(slope_elev["elevation_min"]), 1)

    scar_elev = elevation.updateMask(scar_clean).reduceRegion(
        reducer=ee.Reducer.minMax(), geometry=aoi, scale=10, maxPixels=1e8
    ).getInfo()
    scar_relief_m = (
        round(float(scar_elev["elevation_max"]) - float(scar_elev["elevation_min"]), 1)
        if scar_elev.get("elevation_max") is not None and scar_elev.get("elevation_min") is not None
        else kubarnovo_relief_m
    )

    # Sentinel-1 C-band GRD amplitude disturbance before vs after 13 March 2018
    s1 = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(aoi)
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .filter(ee.Filter.eq("orbitProperties_pass", "DESCENDING"))
    )
    s1_pre = s1.filterDate("2018-01-15", "2018-03-12").select("VV").mean().clip(aoi)
    s1_post = s1.filterDate("2018-03-14", "2018-04-30").select("VV").mean().clip(aoi)
    s1_abs_diff = s1_post.subtract(s1_pre).abs().rename("s1_diff")
    s1_disturbed = hillslope_mask.And(s1_abs_diff.gt(s1_db_change_threshold)).rename("s1_dist").selfMask()
    s1_disturbed_m2 = (
        s1_disturbed.multiply(ee.Image.pixelArea())
        .reduceRegion(reducer=ee.Reducer.sum(), geometry=aoi, scale=10, maxPixels=1e8)
        .get("s1_dist")
        .getInfo()
    )
    s1_disturbed_ha = round(float(s1_disturbed_m2 or 0.0) / 10000.0, 2)

    # Candidate's 5 km buffer SRTM relief (demonstrating spatial scope distortion in candidate script)
    cand_roi = ee.Geometry.Point(16.5333, 45.2167).buffer(5000)
    cand_elev = srtm.select("elevation").reduceRegion(
        reducer=ee.Reducer.minMax(), geometry=cand_roi, scale=30, maxPixels=1e8
    ).getInfo()
    cand_5km_relief_m = round(float(cand_elev["elevation_max"]) - float(cand_elev["elevation_min"]), 1)

    result_xml = "\n".join([
        f"<RESULT><VARIABLE_NAME>optical_landslide_scar_area</VARIABLE_NAME><VALUE>{scar_area_ha}</VALUE><UNITS>ha</UNITS></RESULT>",
        f"<RESULT><VARIABLE_NAME>scar_srtm_elevation_relief</VARIABLE_NAME><VALUE>{scar_relief_m}</VALUE><UNITS>m</UNITS></RESULT>",
        f"<RESULT><VARIABLE_NAME>kubarnovo_brdo_slope_srtm_relief</VARIABLE_NAME><VALUE>{kubarnovo_relief_m}</VALUE><UNITS>m</UNITS></RESULT>",
        f"<RESULT><VARIABLE_NAME>s1_grd_amplitude_disturbed_slope_area</VARIABLE_NAME><VALUE>{s1_disturbed_ha}</VALUE><UNITS>ha</UNITS></RESULT>",
        f"<RESULT><VARIABLE_NAME>candidate_5km_buffer_srtm_relief</VARIABLE_NAME><VALUE>{cand_5km_relief_m}</VALUE><UNITS>m</UNITS></RESULT>",
    ])

    m = geemap.Map(center=[45.230, 16.541], zoom=15)
    m.addLayer(post_med.multiply(0.0001), {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.22}, "Post-Landslide S2 SR RGB (Summer 2018)")
    m.addLayer(dndvi, {"min": -0.4, "max": 0.2, "palette": ["d7191c", "fdae61", "ffffbf", "a6d96a", "1a9641"]}, "Sentinel-2 dNDVI (2018 - 2017)")
    m.addLayer(dbsi, {"min": -0.1, "max": 0.25, "palette": ["2b83ba", "ffffbf", "d7191c"]}, "Bare Soil Index Change (dBSI)")
    m.addLayer(scar_clean, {"palette": ["ff0055"]}, "Detected Optical Bare-Soil Landslide Scar")
    m.addLayer(s1_disturbed, {"palette": ["00e5ff"]}, "Sentinel-1 Descending VV Change (>2.0 dB)")
    return result_xml, m
