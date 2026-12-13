import ee
import geemap


def _mask_s2_qa60(img: ee.Image) -> ee.Image:
    qa = img.select("QA60")
    cloud_bit = 1 << 10
    cirrus_bit = 1 << 11
    mask = qa.bitwiseAnd(cloud_bit).eq(0).And(qa.bitwiseAnd(cirrus_bit).eq(0))
    scaled = img.select(["B2", "B3", "B4", "B8", "B11"]).multiply(0.0001)
    return scaled.updateMask(mask).copyProperties(img, ["system:time_start"])


def _compute_bsi(img: ee.Image) -> ee.Image:
    # Bare Soil Index: ((SWIR1 + Red) - (NIR + Blue)) / ((SWIR1 + Red) + (NIR + Blue))
    num = img.select("B11").add(img.select("B4")).subtract(img.select("B8").add(img.select("B2")))
    den = img.select("B11").add(img.select("B4")).add(img.select("B8")).add(img.select("B2"))
    return num.divide(den).rename("bsi")


def gee_main(
    ndvi_drop_threshold: float = -0.07,
    bsi_gain_threshold: float = 0.015,
    min_slope_deg: float = 5.0,
    min_patch_pixels: int = 6,
) -> tuple[str, geemap.Map]:
    # Study AOI over Hrvatska Kostajnica & Kubarnovo brdo (~45.225-45.235 N, 16.53-16.55 E)
    aoi = ee.Geometry.Rectangle([16.53, 45.225, 16.55, 45.235])

    # 30 m SRTM Digital Elevation Model (m a.s.l.) and terrain slope (degrees)
    dem = ee.Image("USGS/SRTMGL1_003").select("elevation").clip(aoi)
    slope = ee.Terrain.slope(dem)

    # Matched spring Sentinel-2 L1C Harmonized composites (10 m optical)
    # Pre-failure: 20 Mar - 15 Jun 2017; Post-failure: 20 Mar - 15 Jun 2018 (after 13 Mar 2018 collapse)
    s2_pre_col = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2017-03-20", "2017-06-15")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 25))
        .map(_mask_s2_qa60)
    )
    s2_post_col = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2018-03-20", "2018-06-15")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 25))
        .map(_mask_s2_qa60)
    )

    pre_count = s2_pre_col.size().getInfo()
    post_count = s2_post_col.size().getInfo()
    if pre_count == 0 or post_count == 0:
        raise ValueError(f"Insufficient Sentinel-2 scenes (pre={pre_count}, post={post_count}).")

    s2_pre = s2_pre_col.median().clip(aoi)
    s2_post = s2_post_col.median().clip(aoi)

    ndvi_pre = s2_pre.normalizedDifference(["B8", "B4"]).rename("ndvi_pre")
    ndvi_post = s2_post.normalizedDifference(["B8", "B4"]).rename("ndvi_post")
    dndvi = ndvi_post.subtract(ndvi_pre).rename("dndvi")
    dbsi = _compute_bsi(s2_post).subtract(_compute_bsi(s2_pre)).rename("dbsi")

    # Detect coherent hillslope disturbance & exposed bare marl/scarp on Kubarnovo brdo
    scar_proj = s2_post_col.first().select("B4").projection()
    raw_scar = (
        dndvi.lt(ndvi_drop_threshold)
        .And(dbsi.gt(bsi_gain_threshold))
        .And(slope.gte(min_slope_deg))
        .And(dem.gte(112.0))
        .And(dem.lte(185.0))
        .reproject(crs=scar_proj, scale=10)
    )
    conn = raw_scar.connectedPixelCount(100, True)
    scar_mask = raw_scar.And(conn.gte(min_patch_pixels)).selfMask()

    # Landslide optical disturbance / bare-scar area in km^2 and ha
    area_stats = (
        ee.Image.pixelArea()
        .divide(1e6)
        .updateMask(scar_mask)
        .rename("area_km2")
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=aoi,
            scale=10,
            maxPixels=1e9,
        )
        .getInfo()
    )
    scar_area_km2 = area_stats.get("area_km2")
    if scar_area_km2 is None or float(scar_area_km2) <= 0.0:
        raise ValueError("No coherent landslide scar pixels detected in Hrvatska Kostajnica AOI.")
    scar_area_km2 = float(scar_area_km2)
    scar_area_ha = scar_area_km2 * 100.0

    # Crown-to-toe elevation drop (m) across the detected Kubarnovo brdo scar
    elev_stats = (
        dem.updateMask(scar_mask)
        .reduceRegion(
            reducer=ee.Reducer.minMax(),
            geometry=aoi,
            scale=10,
            maxPixels=1e9,
        )
        .getInfo()
    )
    elev_min = elev_stats.get("elevation_min")
    elev_max = elev_stats.get("elevation_max")
    if elev_min is None or elev_max is None:
        raise ValueError("Failed to extract SRTM elevation min/max over detected scar.")
    elev_min = float(elev_min)
    elev_max = float(elev_max)
    elev_drop_m = elev_max - elev_min

    # Sentinel-1 C-band GRD VV backscatter disruption (dB) across 13 March 2018 failure
    # Note: GEE provides GRD intensity only (no complex SLC phase for DInSAR interferometry)
    s1_col = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(aoi)
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .select("VV")
    )
    s1_pre = s1_col.filterDate("2018-01-15", "2018-03-12").mean()
    s1_post = s1_col.filterDate("2018-03-14", "2018-05-15").mean()
    s1_abs_diff = s1_post.subtract(s1_pre).abs().rename("vv_abs_diff_db")
    s1_stats = (
        s1_abs_diff.updateMask(scar_mask)
        .reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=aoi,
            scale=10,
            maxPixels=1e9,
        )
        .getInfo()
    )
    vv_diff_db = s1_stats.get("vv_abs_diff_db")
    if vv_diff_db is None:
        raise ValueError("Failed to compute Sentinel-1 GRD VV backscatter change over scar.")
    vv_diff_db = float(vv_diff_db)

    m = geemap.Map(center=[45.2302, 16.5355], zoom=15)
    m.addLayer(
        s2_pre,
        {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.22},
        "Sentinel-2 Pre-Failure RGB (Spring 2017)",
    )
    m.addLayer(
        s2_post,
        {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.22},
        "Sentinel-2 Post-Failure RGB (Spring 2018)",
    )
    m.addLayer(
        dndvi,
        {"min": -0.35, "max": 0.25, "palette": ["#991b1b", "#f97316", "#fef08a", "#22c55e", "#15803d"]},
        "Sentinel-2 dNDVI (Spring 2018 - Spring 2017)",
    )
    m.addLayer(
        dem,
        {"min": 105, "max": 220, "palette": ["#1e3a8a", "#38bdf8", "#bef264", "#d97706", "#7c2d12"]},
        "SRTM 30m Elevation (m a.s.l.)",
        False,
    )
    m.addLayer(
        scar_mask,
        {"palette": ["#ef4444"]},
        "Detected Kubarnovo Brdo Landslide Scar (10 m)",
    )

    result_xml = f"""<RESULT>
  <VARIABLE_NAME>landslide_optical_scar_area</VARIABLE_NAME>
  <VALUE>{scar_area_km2:.4f}</VALUE>
  <UNITS>km^2</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>landslide_optical_scar_area_ha</VARIABLE_NAME>
  <VALUE>{scar_area_ha:.2f}</VALUE>
  <UNITS>ha</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>landslide_scar_elevation_drop</VARIABLE_NAME>
  <VALUE>{elev_drop_m:.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>scar_crown_elevation</VARIABLE_NAME>
  <VALUE>{elev_max:.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>scar_toe_elevation</VARIABLE_NAME>
  <VALUE>{elev_min:.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>sentinel1_grd_vv_backscatter_change</VARIABLE_NAME>
  <VALUE>{vv_diff_db:.2f}</VALUE>
  <UNITS>dB</UNITS>
</RESULT>"""
    return result_xml, m
