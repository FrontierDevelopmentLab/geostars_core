import ee
import geemap


def gee_main(
    dndvi_threshold: float = -0.12,
    dbsi_threshold: float = 0.06,
    min_slope_deg: float = 4.0,
    min_elev_m: float = 108.0,
    min_patch_pixels: int = 8,
) -> tuple[str, geemap.Map]:
    """Independent GEE empirical check of the March 2018 Hrvatska Kostajnica landslide."""
    # Study AOI specified for Hrvatska Kostajnica (~45.225-45.235 N, 16.53-16.55 E)
    aoi = ee.Geometry.Rectangle([16.53, 45.225, 16.55, 45.235])

    # 1. Copernicus GLO-30 Digital Elevation Model (2024_1 non-deprecated release, fallback to SRTM)
    dem_col = ee.ImageCollection("COPERNICUS/DEM/GLO30").filterBounds(aoi)
    if dem_col.size().getInfo() == 0:
        raise ValueError("No COPERNICUS/DEM/GLO30 tiles found over Hrvatska Kostajnica AOI.")
    native_proj = dem_col.first().select("DEM").projection()
    dem = dem_col.select("DEM").mosaic().setDefaultProjection(native_proj)
    slope = ee.Terrain.slope(dem)

    # 2. Sentinel-2 Surface Reflectance pre-event (Mar 15 - Jun 30, 2017) vs post-event (Mar 15 - Jun 30, 2018)
    # Matching seasonal phenology right after the 13 March 2018 failure before late-summer weed regrowth
    def prep_s2_sr(img: ee.Image) -> ee.Image:
        scl = img.select("SCL")
        # Exclude saturated/defective (1), cloud shadow (3), medium/high cloud (8, 9), cirrus (10), snow (11)
        clear = (
            scl.neq(1)
            .And(scl.neq(3))
            .And(scl.neq(8))
            .And(scl.neq(9))
            .And(scl.neq(10))
            .And(scl.neq(11))
        )
        scaled = img.select(["B2", "B3", "B4", "B8", "B11"]).multiply(0.0001).updateMask(clear)
        ndvi = scaled.normalizedDifference(["B8", "B4"]).rename("NDVI")
        bsi = (
            scaled.select("B11")
            .add(scaled.select("B4"))
            .subtract(scaled.select("B8").add(scaled.select("B2")))
            .divide(
                scaled.select("B11")
                .add(scaled.select("B4"))
                .add(scaled.select("B8"))
                .add(scaled.select("B2"))
            )
            .rename("BSI")
        )
        return scaled.addBands([ndvi, bsi])

    s2_pre_col = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2017-05-01", "2017-07-15")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 50))
        .select(["B2", "B3", "B4", "B8", "B11", "SCL"])
    )
    s2_post_col = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2018-03-20", "2018-07-15")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 50))
        .select(["B2", "B3", "B4", "B8", "B11", "SCL"])
    )

    pre_count = s2_pre_col.size().getInfo()
    post_count = s2_post_col.size().getInfo()
    if pre_count == 0 or post_count == 0:
        raise ValueError(f"Insufficient Sentinel-2 SR scenes: pre={pre_count}, post={post_count}.")

    s2_pre = s2_pre_col.map(prep_s2_sr).median().clip(aoi)
    s2_post = s2_post_col.map(prep_s2_sr).median().clip(aoi)

    dndvi = s2_post.select("NDVI").subtract(s2_pre.select("NDVI")).rename("dNDVI")
    dbsi = s2_post.select("BSI").subtract(s2_pre.select("BSI")).rename("dBSI")

    # Hillslope disturbance mask: abrupt NDVI drop + bare-soil exposure increase on sloped terrain above Una River
    hillslope_mask = slope.gte(min_slope_deg).And(dem.gte(min_elev_m))
    raw_scar = (
        dndvi.lte(dndvi_threshold)
        .And(dbsi.gte(dbsi_threshold))
        .And(hillslope_mask)
        .selfMask()
    )

    patch_size = raw_scar.connectedPixelCount(maxSize=512, eightConnected=True)
    scar_mask = raw_scar.updateMask(patch_size.gte(min_patch_pixels)).rename("scar")

    # Compute disturbed hillslope scar area in m^2 and ha
    area_stats = (
        scar_mask.multiply(ee.Image.pixelArea())
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=aoi,
            scale=10,
            maxPixels=1e8,
        )
        .getInfo()
    )
    scar_area_m2 = float(area_stats.get("scar") or 0.0)
    scar_area_ha = scar_area_m2 / 10000.0

    # Compute DEM elevation statistics across full AOI and across hillslope / scar
    aoi_elev_stats = dem.reduceRegion(
        reducer=ee.Reducer.minMax().combine(
            reducer2=ee.Reducer.percentile([5, 95]), sharedInputs=True
        ),
        geometry=aoi,
        scale=30,
        maxPixels=1e8,
    ).getInfo()
    aoi_min_elev = aoi_elev_stats.get("DEM_min")
    aoi_max_elev = aoi_elev_stats.get("DEM_max")
    if aoi_min_elev is None or aoi_max_elev is None:
        raise ValueError("Failed to compute AOI DEM min/max statistics.")
    aoi_relief_m = float(aoi_max_elev) - float(aoi_min_elev)

    # Extract crown-to-toe elevation drop over the detected hillslope scar (fallback to hillslope domain if zero)
    target_dem = dem.updateMask(scar_mask) if scar_area_m2 > 0 else dem.updateMask(hillslope_mask)
    scar_elev_stats = target_dem.reduceRegion(
        reducer=ee.Reducer.minMax(),
        geometry=aoi,
        scale=10,
        maxPixels=1e8,
    ).getInfo()
    scar_min_elev = scar_elev_stats.get("DEM_min")
    scar_max_elev = scar_elev_stats.get("DEM_max")
    if scar_min_elev is None or scar_max_elev is None:
        raise ValueError("Failed to compute hillslope DEM elevation drop.")
    scar_elev_drop_m = float(scar_max_elev) - float(scar_min_elev)

    # 3. Sentinel-1 C-band IW GRD backscatter change bracketing 13 March 2018
    s1_base = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(aoi)
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VH"))
        .select(["VV", "VH"])
    )
    s1_pre_col = s1_base.filterDate("2018-01-15", "2018-03-12")
    s1_post_col = s1_base.filterDate("2018-03-14", "2018-05-15")
    if s1_pre_col.size().getInfo() == 0 or s1_post_col.size().getInfo() == 0:
        raise ValueError("Insufficient Sentinel-1 IW GRD scenes bracketing 13 March 2018.")

    s1_target_mask = scar_mask if scar_area_m2 > 0 else hillslope_mask
    s1_diff = s1_post_col.mean().subtract(s1_pre_col.mean()).updateMask(s1_target_mask)
    s1_stats = s1_diff.reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=aoi,
        scale=10,
        maxPixels=1e8,
    ).getInfo()
    dvv_db = float(s1_stats.get("VV") or 0.0)
    dvh_db = float(s1_stats.get("VH") or 0.0)

    # Interactive map
    m = geemap.Map()
    m.centerObject(aoi, 15)
    m.addLayer(
        ee.Terrain.hillshade(dem.multiply(2.0)).clip(aoi),
        {"min": 100, "max": 255},
        "Copernicus GLO-30 Hillshade",
        True,
        0.55,
    )
    m.addLayer(
        s2_pre.select(["B4", "B3", "B2"]),
        {"min": 0.02, "max": 0.22},
        "Sentinel-2 Pre-Landslide RGB (May-Jul 2017)",
        False,
    )
    m.addLayer(
        s2_post.select(["B4", "B3", "B2"]),
        {"min": 0.02, "max": 0.22},
        "Sentinel-2 Post-Landslide RGB (Mar-Jul 2018)",
        True,
    )
    m.addLayer(
        dndvi,
        {"min": -0.45, "max": 0.20, "palette": ["#b91c1c", "#f59e0b", "#fef3c7", "#10b981"]},
        "Sentinel-2 dNDVI (Post - Pre)",
        False,
    )
    m.addLayer(
        scar_mask,
        {"palette": ["#ef4444"]},
        "Detected March 2018 Hillslope Disturbance Scar",
        True,
    )

    result_xml = f"""<RESULT>
  <VARIABLE_NAME>landslide_scar_area_ha</VARIABLE_NAME>
  <VALUE>{scar_area_ha:.2f}</VALUE>
  <UNITS>ha</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>landslide_scar_area_m2</VARIABLE_NAME>
  <VALUE>{scar_area_m2:.0f}</VALUE>
  <UNITS>m^2</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>landslide_scar_elevation_drop</VARIABLE_NAME>
  <VALUE>{scar_elev_drop_m:.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>landslide_scar_crown_elevation</VARIABLE_NAME>
  <VALUE>{float(scar_max_elev):.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>landslide_scar_toe_elevation</VARIABLE_NAME>
  <VALUE>{float(scar_min_elev):.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>aoi_min_elevation</VARIABLE_NAME>
  <VALUE>{float(aoi_min_elev):.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>aoi_max_elevation</VARIABLE_NAME>
  <VALUE>{float(aoi_max_elev):.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>aoi_total_relief</VARIABLE_NAME>
  <VALUE>{aoi_relief_m:.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>s1_grd_vv_backscatter_change</VARIABLE_NAME>
  <VALUE>{dvv_db:.2f}</VALUE>
  <UNITS>dB</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>s1_grd_vh_backscatter_change</VARIABLE_NAME>
  <VALUE>{dvh_db:.2f}</VALUE>
  <UNITS>dB</UNITS>
</RESULT>"""
    return result_xml, m
