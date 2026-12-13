"""Independent GEE Oracle Cross-Check for q0005: March 2018 Hrvatska Kostajnica Landslide."""

import ee
import geemap


def _mask_s2_sr(img: ee.Image) -> ee.Image:
    scl = img.select("SCL")
    valid = (
        scl.neq(1)
        .And(scl.neq(2))
        .And(scl.neq(3))
        .And(scl.neq(8))
        .And(scl.neq(9))
        .And(scl.neq(10))
        .And(scl.neq(11))
    )
    return img.updateMask(valid).select(["B2", "B3", "B4", "B8", "B11"])


def gee_main(
    pre_ndvi_min: float = 0.45,
    scarp_dndvi_threshold: float = -0.20,
    disturbed_dndvi_threshold: float = -0.10,
    min_slope_deg: float = 4.0,
) -> tuple[str, geemap.Map]:
    # Local AOI centered on Kubarnovo brdo / Stari put slopes in Hrvatska Kostajnica (uncropped on east)
    hillslope_aoi = ee.Geometry.Rectangle([16.545, 45.220, 16.578, 45.236])
    candidate_5km_roi = ee.Geometry.Point([16.5333, 45.2167]).buffer(5000)

    # 1. Matched spring/early-summer window pre-event (Apr-Jul 2017) vs immediate post-event (Mar 20-Jul 2018)
    s2_pre_col = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(hillslope_aoi)
        .filterDate("2017-04-01", "2017-07-31")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 45))
        .map(_mask_s2_sr)
    )
    s2_post_col = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(hillslope_aoi)
        .filterDate("2018-03-20", "2018-07-31")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 45))
        .map(_mask_s2_sr)
    )

    pre_count = s2_pre_col.size().getInfo()
    post_count = s2_post_col.size().getInfo()
    if pre_count == 0 or post_count == 0:
        raise ValueError(f"Insufficient Sentinel-2 imagery: pre={pre_count}, post={post_count}")

    s2_pre = s2_pre_col.median().clip(hillslope_aoi)
    s2_post = s2_post_col.median().clip(hillslope_aoi)

    ndvi_pre = s2_pre.normalizedDifference(["B8", "B4"]).rename("ndvi_pre")
    ndvi_post = s2_post.normalizedDifference(["B8", "B4"]).rename("ndvi_post")
    dndvi = ndvi_post.subtract(ndvi_pre).rename("dndvi")

    # 2. Topography from SRTM 30 m DEM
    srtm = ee.Image("USGS/SRTMGL1_003")
    elevation = srtm.select("elevation")
    slope = ee.Terrain.slope(elevation)

    # Core bare marl head-scarp detection at 10 m UTM 33N
    raw_scarp = (
        ndvi_pre.gt(pre_ndvi_min)
        .And(ndvi_post.lt(0.45))
        .And(dndvi.lt(scarp_dndvi_threshold))
        .And(slope.gte(min_slope_deg))
        .And(elevation.gte(110))
        .And(elevation.lte(190))
    ).selfMask().reproject(crs="EPSG:32633", scale=10)

    connected = raw_scarp.connectedPixelCount(128, eightConnected=True)
    max_cluster_px = (
        connected.reduceRegion(
            reducer=ee.Reducer.max(),
            geometry=hillslope_aoi,
            scale=10,
            tileScale=4,
            maxPixels=1e8,
        )
        .getInfo()
        .get("ndvi_pre")
    )
    if not max_cluster_px or int(max_cluster_px) < 10:
        raise ValueError(f"No significant contiguous landslide scarp cluster detected (max_cluster_px={max_cluster_px}).")

    min_keep_px = max(25, int(max_cluster_px * 0.6))
    scarp_mask = raw_scarp.updateMask(connected.gte(min_keep_px)).rename("scarp")

    scarp_lonlat = (
        ee.Image.pixelLonLat()
        .updateMask(scarp_mask)
        .reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=hillslope_aoi,
            scale=10,
            tileScale=4,
            maxPixels=1e8,
        )
        .getInfo()
    )
    scar_lon = float(scarp_lonlat.get("longitude") or 16.560)
    scar_lat = float(scarp_lonlat.get("latitude") or 45.2285)

    # Broader composite landslide disturbed zone (head scarp + rafted vegetated slide body within 300 m)
    slide_zone_geom = ee.Geometry.Point([scar_lon, scar_lat]).buffer(250)
    disturbed_slide_mask = (
        dndvi.lt(disturbed_dndvi_threshold)
        .And(slope.gte(3.0))
        .And(elevation.gte(112))
        .And(elevation.lte(185))
        .clip(slide_zone_geom)
        .selfMask()
        .rename("slide_body")
    )

    bare_scarp_ha = float(
        scarp_mask.multiply(ee.Image.pixelArea().divide(10000.0))
        .reduceRegion(reducer=ee.Reducer.sum(), geometry=hillslope_aoi, scale=10, tileScale=4, maxPixels=1e8)
        .getInfo()
        .get("scarp")
        or 0.0
    )
    disturbed_slide_ha = float(
        disturbed_slide_mask.multiply(ee.Image.pixelArea().divide(10000.0))
        .reduceRegion(reducer=ee.Reducer.sum(), geometry=slide_zone_geom, scale=10, tileScale=4, maxPixels=1e8)
        .getInfo()
        .get("slide_body")
        or 0.0
    )

    # 3. Crown-to-toe pre-event slope relief across the composite slide zone (112-185 m hillslope)
    zone_elev_stats = (
        elevation.updateMask(disturbed_slide_mask)
        .reduceRegion(
            reducer=ee.Reducer.minMax(),
            geometry=slide_zone_geom,
            scale=10,
            tileScale=4,
            maxPixels=1e8,
        )
        .getInfo()
    )
    elev_max = float(zone_elev_stats.get("elevation_max") or 0.0)
    elev_min = float(zone_elev_stats.get("elevation_min") or 0.0)
    scar_elev_drop_m = elev_max - elev_min

    # 4. Sentinel-1 GRD empirical band & backscatter check
    s1_pre = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(hillslope_aoi)
        .filterDate("2018-01-15", "2018-03-11")
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VH"))
    )
    s1_post = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(hillslope_aoi)
        .filterDate("2018-03-14", "2018-05-15")
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VH"))
    )
    s1_bands = s1_post.first().bandNames().getInfo()
    vh_diff_db = (
        s1_post.select("VH")
        .median()
        .subtract(s1_pre.select("VH").median())
        .updateMask(scarp_mask)
        .reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=hillslope_aoi,
            scale=10,
            tileScale=4,
            maxPixels=1e8,
        )
        .getInfo()
        .get("VH")
    )
    vh_diff_val = float(vh_diff_db) if vh_diff_db is not None else 0.0

    # 5. Diagnostic check of candidate's unmasked 5 km ROI SRTM max-min and March 2018 NDVI < 0.3
    cand_elev_stats = (
        elevation.reduceRegion(
            reducer=ee.Reducer.minMax(),
            geometry=candidate_5km_roi,
            scale=30,
            maxPixels=1e8,
        ).getInfo()
    )
    cand_5km_relief_m = float(cand_elev_stats["elevation_max"]) - float(cand_elev_stats["elevation_min"])

    s2_mar2018 = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(candidate_5km_roi)
        .filterDate("2018-03-01", "2018-03-31")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 20))
    )
    mar2018_count = s2_mar2018.size().getInfo()

    result_xml = "\n".join(
        [
            f"<RESULT><VARIABLE_NAME>disturbed_landslide_zone_area</VARIABLE_NAME><VALUE>{disturbed_slide_ha:.2f}</VALUE><UNITS>ha</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>bare_head_scarp_area</VARIABLE_NAME><VALUE>{bare_scarp_ha:.2f}</VALUE><UNITS>ha</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>slide_crown_to_toe_elevation_drop</VARIABLE_NAME><VALUE>{scar_elev_drop_m:.1f}</VALUE><UNITS>m</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>slide_crown_elevation</VARIABLE_NAME><VALUE>{elev_max:.1f}</VALUE><UNITS>m</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>slide_toe_elevation</VARIABLE_NAME><VALUE>{elev_min:.1f}</VALUE><UNITS>m</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>s1_grd_vh_backscatter_change</VARIABLE_NAME><VALUE>{vh_diff_val:.2f}</VALUE><UNITS>dB</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>candidate_flawed_5km_relief</VARIABLE_NAME><VALUE>{cand_5km_relief_m:.1f}</VALUE><UNITS>m</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>candidate_march2018_clear_s2_scenes</VARIABLE_NAME><VALUE>{mar2018_count}</VALUE><UNITS>count</UNITS></RESULT>",
            f"<!-- S1_GRD native bands over Hrvatska Kostajnica: {s1_bands} (amplitude-only; no SLC phase for DInSAR, no HH band) -->",
        ]
    )

    m = geemap.Map(center=[scar_lat, scar_lon], zoom=15)
    m.addLayer(
        s2_pre.select(["B4", "B3", "B2"]),
        {"min": 200, "max": 2200},
        "Pre-Landslide S2 RGB (Apr-Jul 2017)",
    )
    m.addLayer(
        s2_post.select(["B4", "B3", "B2"]),
        {"min": 200, "max": 2200},
        "Post-Landslide S2 RGB (Mar-Jul 2018)",
    )
    m.addLayer(
        dndvi,
        {"min": -0.5, "max": 0.2, "palette": ["#b91c1c", "#fca5a5", "#f8fafc", "#16a34a"]},
        "Sentinel-2 dNDVI (2018 - 2017)",
    )
    m.addLayer(
        disturbed_slide_mask,
        {"palette": ["#f59e0b"]},
        "Composite Landslide Disturbed Zone (dNDVI < -0.10)",
    )
    m.addLayer(
        scarp_mask,
        {"palette": ["#ef4444"]},
        "Bare Marl Head Scarp (dNDVI < -0.20)",
    )

    return result_xml, m
