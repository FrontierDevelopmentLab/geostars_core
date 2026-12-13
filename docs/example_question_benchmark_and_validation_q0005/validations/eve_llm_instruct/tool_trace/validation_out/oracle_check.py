import ee
import geemap


def gee_main(
    ndvi_drop_threshold: float = -0.20,
    pre_ndvi_min: float = 0.45,
    min_slope_deg: float = 5.0,
) -> tuple[str, geemap.Map]:
    """Independent GEE empirical check over the March 2018 Hrvatska Kostajnica landslide site."""
    # ~550 x 550 m Kubarnovo brdo / Stari put landslide slope box in Hrvatska Kostajnica
    aoi = ee.Geometry.Rectangle([16.5565, 45.2250, 16.5635, 45.2300])
    # Narrower ~350 x 350 m active southeastern slope zone directly above Stari put
    slope_zone = ee.Geometry.Rectangle([16.5575, 45.2258, 16.5622, 45.2292])

    # 1. Copernicus GLO-30 DEM topography & elevation drop (m above EGM2008)
    dem_col = ee.ImageCollection("COPERNICUS/DEM/GLO30").filterBounds(aoi).select("DEM")
    if dem_col.size().getInfo() == 0:
        raise ValueError("No COPERNICUS/DEM/GLO30 tiles found over Hrvatska Kostajnica AOI.")
    dem = dem_col.mosaic().setDefaultProjection("EPSG:32633", None, 30)
    slope = ee.Terrain.slope(dem)

    elev_stats = dem.reduceRegion(
        reducer=ee.Reducer.minMax(),
        geometry=slope_zone,
        scale=30,
        maxPixels=1e8,
    ).getInfo()
    min_elev = elev_stats.get("DEM_min")
    max_elev = elev_stats.get("DEM_max")
    if min_elev is None or max_elev is None:
        raise ValueError("Failed to compute DEM min/max over Kubarnovo brdo slope zone.")
    elev_drop_m = float(max_elev) - float(min_elev)

    # 2. Sentinel-2 10 m pre- vs. post-March 13, 2018 vegetation loss (bare-earth landslide scar)
    def mask_s2(img: ee.Image) -> ee.Image:
        scl = img.select("SCL")
        valid = (
            scl.neq(3)
            .And(scl.neq(8))
            .And(scl.neq(9))
            .And(scl.neq(10))
            .And(scl.neq(11))
        )
        return (
            img.select(["B2", "B3", "B4", "B8"])
            .updateMask(valid)
            .divide(10000.0)
            .copyProperties(img, ["system:time_start"])
        )

    s2_base = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(aoi)
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 35))
    )
    s2_pre_col = s2_base.filterDate("2017-05-01", "2017-09-30")
    s2_post_col = s2_base.filterDate("2018-04-01", "2018-09-30")
    if s2_pre_col.size().getInfo() == 0 or s2_post_col.size().getInfo() == 0:
        raise ValueError("Insufficient Sentinel-2 SR scenes in 2017 or 2018 windows.")

    s2_pre = s2_pre_col.map(mask_s2).median()
    s2_post = s2_post_col.map(mask_s2).median()

    ndvi_pre = s2_pre.normalizedDifference(["B8", "B4"]).rename("ndvi_pre")
    ndvi_post = s2_post.normalizedDifference(["B8", "B4"]).rename("ndvi_post")
    dndvi = ndvi_post.subtract(ndvi_pre).rename("dndvi")

    scar_mask = (
        ndvi_pre.gte(pre_ndvi_min)
        .And(dndvi.lte(ndvi_drop_threshold))
        .And(slope.gte(min_slope_deg))
    )
    scar_area_m2_dict = (
        scar_mask.selfMask()
        .multiply(ee.Image.pixelArea())
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=aoi,
            scale=10,
            maxPixels=1e8,
        )
        .getInfo()
    )
    scar_area_m2 = float(scar_area_m2_dict.get("ndvi_pre") or 0.0)
    scar_area_ha = scar_area_m2 / 10000.0

    # 3. Sentinel-1 C-band GRD VV backscatter change (dB) across March 13, 2018
    # Note: GEE provides S1_GRD amplitude (not SLC complex phase needed for DInSAR displacement).
    s1_base = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(aoi)
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .select("VV")
    )
    s1_pre_col = s1_base.filterDate("2018-01-01", "2018-03-10")
    s1_post_col = s1_base.filterDate("2018-03-14", "2018-05-15")
    if s1_pre_col.size().getInfo() == 0 or s1_post_col.size().getInfo() == 0:
        raise ValueError("Insufficient Sentinel-1 GRD VV scenes across March 2018.")

    s1_vv_diff = s1_post_col.mean().subtract(s1_pre_col.mean()).rename("vv_diff_db")
    target_geom = slope_zone
    s1_stats = s1_vv_diff.reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=target_geom,
        scale=10,
        maxPixels=1e8,
    ).getInfo()
    vv_diff_db = s1_stats.get("vv_diff_db")
    if vv_diff_db is None:
        raise ValueError("Failed to compute Sentinel-1 VV backscatter difference.")

    m = geemap.Map()
    m.centerObject(aoi, 16)
    m.addLayer(
        dem.clip(aoi),
        {"min": 100, "max": 190, "palette": ["#0284c7", "#84cc16", "#facc15", "#b45309"]},
        "Copernicus GLO-30 DEM (m)",
    )
    m.addLayer(
        s2_pre.clip(aoi),
        {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.25},
        "Sentinel-2 Pre-Landslide RGB (Summer 2017)",
    )
    m.addLayer(
        s2_post.clip(aoi),
        {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.25},
        "Sentinel-2 Post-Landslide RGB (Spring-Summer 2018)",
    )
    m.addLayer(
        dndvi.clip(aoi),
        {"min": -0.5, "max": 0.2, "palette": ["#dc2626", "#fde047", "#f8fafc", "#16a34a"]},
        "Sentinel-2 dNDVI (2018 - 2017)",
    )
    m.addLayer(
        scar_mask.selfMask().clip(aoi),
        {"palette": ["#ef4444"]},
        "Detected Landslide Vegetation-Loss Scar",
    )

    result_xml = (
        f"<RESULT><VARIABLE_NAME>optical_landslide_scar_area</VARIABLE_NAME>"
        f"<VALUE>{scar_area_ha:.2f}</VALUE><UNITS>ha</UNITS></RESULT>\n"
        f"<RESULT><VARIABLE_NAME>slope_elevation_drop</VARIABLE_NAME>"
        f"<VALUE>{elev_drop_m:.1f}</VALUE><UNITS>m</UNITS></RESULT>\n"
        f"<RESULT><VARIABLE_NAME>crown_elevation</VARIABLE_NAME>"
        f"<VALUE>{float(max_elev):.1f}</VALUE><UNITS>m</UNITS></RESULT>\n"
        f"<RESULT><VARIABLE_NAME>toe_elevation</VARIABLE_NAME>"
        f"<VALUE>{float(min_elev):.1f}</VALUE><UNITS>m</UNITS></RESULT>\n"
        f"<RESULT><VARIABLE_NAME>s1_grd_vv_backscatter_change</VARIABLE_NAME>"
        f"<VALUE>{float(vv_diff_db):.2f}</VALUE><UNITS>dB</UNITS></RESULT>"
    )
    return result_xml, m
