"""Independent GEE empirical oracle check for the March 13, 2018 Hrvatska Kostajnica landslide (q0005)."""

import ee
import geemap


def _mask_s2_sr(img: ee.Image) -> ee.Image:
    """Mask clouds, cloud shadows, cirrus, and snow using Sentinel-2 L2A Scene Classification Layer (SCL)."""
    scl = img.select("SCL")
    clear = (
        scl.neq(1)
        .And(scl.neq(3))
        .And(scl.neq(8))
        .And(scl.neq(9))
        .And(scl.neq(10))
        .And(scl.neq(11))
    )
    optical = img.select(["B2", "B3", "B4", "B8", "B11"]).multiply(0.0001)
    return optical.updateMask(clear).copyProperties(img, ["system:time_start"])


def gee_main(
    delta_ndvi_threshold: float = -0.15,
    bare_ndvi_max: float = 0.60,
    min_elev_m: float = 108.0,
    min_slope_deg: float = 0.0,
) -> tuple[str, geemap.Map]:
    """Quantify the March 2018 Kubarnovo brdo / Stari put landslide scar area, elevation drop, and S1 GRD shift."""
    # Exact Kubarnovo brdo SE slope & Stari put hillside study area in Hrvatska Kostajnica (16.5604E, 45.2286N)
    hillside_aoi = ee.Geometry.Rectangle([16.5565, 45.2262, 16.5645, 45.2318])
    context_aoi = ee.Geometry.Rectangle([16.5250, 45.2180, 16.5720, 45.2380])

    # Pre-failure (Spring 2017) vs. Immediate Post-failure (14 March - 31 May 2018) Sentinel-2 L2A (10 m)
    s2_pre_col = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(context_aoi)
        .filterDate("2017-04-01", "2017-05-31")
        .map(_mask_s2_sr)
    )
    s2_post_col = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(context_aoi)
        .filterDate("2018-03-14", "2018-05-31")
        .map(_mask_s2_sr)
    )

    pre_count = s2_pre_col.size().getInfo()
    post_count = s2_post_col.size().getInfo()
    if not pre_count or not post_count:
        raise ValueError(f"Insufficient Sentinel-2 scenes: pre={pre_count}, post={post_count}")

    s2_pre = s2_pre_col.median().clip(context_aoi)
    s2_post = s2_post_col.median().clip(context_aoi)

    ndvi_pre = s2_pre.normalizedDifference(["B8", "B4"]).rename("ndvi_pre")
    ndvi_post = s2_post.normalizedDifference(["B8", "B4"]).rename("ndvi_post")
    delta_ndvi = ndvi_post.subtract(ndvi_pre).rename("delta_ndvi")

    # 30 m SRTM Digital Elevation Model and terrain slope
    srtm = ee.Image("USGS/SRTMGL1_003")
    slope_deg = ee.Terrain.slope(srtm).rename("slope")

    # Detect newly denuded/disturbed landslide scar on the Kubarnovo brdo SE slope above the floodplain
    scar_candidates = (
        delta_ndvi.lte(delta_ndvi_threshold)
        .And(ndvi_post.lte(bare_ndvi_max))
        .And(srtm.gte(min_elev_m))
        .And(slope_deg.gte(min_slope_deg))
        .clip(hillside_aoi)
        .selfMask()
    )
    patch_size = scar_candidates.reproject("EPSG:32633", None, 10).connectedPixelCount(1024, True)
    scar_mask = scar_candidates.updateMask(patch_size.gte(25)).rename("scar")

    # 1. Optical bare/denuded scar area on Kubarnovo brdo SE slope (ha; 1 ha = 10,000 m^2)
    area_dict = (
        scar_mask.multiply(ee.Image.pixelArea().divide(10000.0))
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=hillside_aoi,
            scale=10,
            maxPixels=1e8,
        )
        .getInfo()
    )
    scar_area_ha = area_dict.get("scar")
    if scar_area_ha is None or scar_area_ha <= 0:
        raise ValueError(f"No landslide scar detected in Kubarnovo brdo AOI: {area_dict}")

    # 2. Crown-to-toe elevation drop across the detected landslide scar (m a.s.l. from 30 m SRTM)
    elev_stats = (
        srtm.updateMask(scar_mask)
        .reduceRegion(
            reducer=ee.Reducer.minMax(),
            geometry=hillside_aoi,
            scale=10,
            maxPixels=1e8,
        )
        .getInfo()
    )
    crown_elev_m = elev_stats.get("elevation_max")
    toe_elev_m = elev_stats.get("elevation_min")
    if crown_elev_m is None or toe_elev_m is None:
        raise ValueError(f"Failed to extract SRTM elevation min/max over scar: {elev_stats}")
    elev_drop_m = float(crown_elev_m) - float(toe_elev_m)

    # 3. Sentinel-1 C-band IW VV GRD backscatter shift across 13 March 2018 (amplitude only; no SLC phase in GEE)
    s1_vv = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(hillside_aoi)
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .select("VV")
    )
    s1_pre = s1_vv.filterDate("2018-01-15", "2018-03-12").mean()
    s1_post = s1_vv.filterDate("2018-03-14", "2018-05-15").mean()
    s1_diff_db = s1_post.subtract(s1_pre).rename("vv_diff_db")
    s1_stats = (
        s1_diff_db.updateMask(scar_mask)
        .reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=hillside_aoi,
            scale=10,
            maxPixels=1e8,
        )
        .getInfo()
    )
    vv_shift_db = s1_stats.get("vv_diff_db")
    if vv_shift_db is None:
        raise ValueError("Failed to compute Sentinel-1 VV backscatter shift over landslide scar.")

    # Diagnostic comparison: what the candidate's flawed 5 km regional buffer measures on SRTM
    cand_roi = ee.Geometry.Point([16.5333, 45.2167]).buffer(5000)
    cand_srtm = srtm.reduceRegion(
        reducer=ee.Reducer.minMax(),
        geometry=cand_roi,
        scale=30,
        maxPixels=1e9,
    ).getInfo()
    cand_regional_relief_m = float(cand_srtm["elevation_max"]) - float(cand_srtm["elevation_min"])

    # Build interactive geemap visualization
    m = geemap.Map(center=[45.2286, 16.5604], zoom=15)
    m.addLayer(
        s2_pre,
        {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.20},
        "Sentinel-2 RGB Pre-Landslide (Spring 2017)",
        False,
    )
    m.addLayer(
        s2_post,
        {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.22},
        "Sentinel-2 RGB Post-Landslide (Spring 2018)",
        True,
    )
    m.addLayer(
        delta_ndvi,
        {"min": -0.45, "max": 0.15, "palette": ["#991b1b", "#ef4444", "#fde047", "#bbf7d0", "#15803d"]},
        "Sentinel-2 Delta NDVI (Spring 2018 - Spring 2017)",
        True,
    )
    m.addLayer(
        srtm.clip(context_aoi),
        {"min": 95, "max": 210, "palette": ["#1e3a8a", "#38bdf8", "#fde047", "#d97706", "#78350f"]},
        "SRTM 30m Elevation (m a.s.l.)",
        False,
    )
    m.addLayer(
        scar_mask,
        {"palette": ["#dc2626"]},
        "Detected March 2018 Kubarnovo Brdo Scar (10 m)",
        True,
    )

    result_xml = "\n".join(
        [
            f"<RESULT><VARIABLE_NAME>optical_denuded_scar_area</VARIABLE_NAME><VALUE>{scar_area_ha:.2f}</VALUE><UNITS>ha</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>landslide_elevation_drop</VARIABLE_NAME><VALUE>{elev_drop_m:.2f}</VALUE><UNITS>m</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>landslide_crown_elevation</VARIABLE_NAME><VALUE>{float(crown_elev_m):.2f}</VALUE><UNITS>m</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>landslide_toe_elevation</VARIABLE_NAME><VALUE>{float(toe_elev_m):.2f}</VALUE><UNITS>m</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>s1_grd_vv_backscatter_change</VARIABLE_NAME><VALUE>{float(vv_shift_db):.2f}</VALUE><UNITS>dB</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>candidate_5km_buffer_relief_artifact</VARIABLE_NAME><VALUE>{cand_regional_relief_m:.2f}</VALUE><UNITS>m</UNITS></RESULT>",
        ]
    )
    return result_xml, m
