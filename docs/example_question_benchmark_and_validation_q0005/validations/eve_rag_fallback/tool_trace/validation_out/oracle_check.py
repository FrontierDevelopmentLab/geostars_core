import ee
import geemap


def gee_main(
    ndvi_pre_min: float = 0.55,
    ndvi_post_max: float = 0.40,
    ndvi_drop_threshold: float = -0.25,
    min_slope_deg: float = 5.0,
    min_elev_m: float = 110.0,
) -> tuple[str, geemap.Map]:
    """Independent GEE empirical cross-check of the March 13, 2018 Hrvatska Kostajnica landslide.

    Measures:
    1. Persistent bare-earth landslide scar area (km^2) via Sentinel-2 10 m NDVI loss between
       summer 2017 (pre-event) and spring/summer 2018 (post-event) on Kubarnovo brdo hillslopes.
    2. Elevation drop (m) across the persistent bare-marl scarp from Copernicus GLO-30 DEM.
    Note: Sentinel-1 C-band DInSAR centimeter LOS phase requires SLC complex interferometry
    (not available in GEE's GRD amplitude archive), and individual household damage counts
    cannot be resolved at 10 m resolution.
    """
    aoi = ee.Geometry.Rectangle([16.515, 45.220, 16.555, 45.240])

    def mask_s2_sr(img: ee.Image) -> ee.Image:
        scl = img.select("SCL")
        clear = (
            scl.neq(1)
            .And(scl.neq(3))
            .And(scl.neq(8))
            .And(scl.neq(9))
            .And(scl.neq(10))
            .And(scl.neq(11))
        )
        return img.updateMask(clear)

    def add_ndvi(img: ee.Image) -> ee.Image:
        ndvi = img.normalizedDifference(["B8", "B4"]).rename("NDVI")
        return img.select(["B2", "B3", "B4", "B8"]).addBands(ndvi)

    s2 = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(aoi)
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 60))
        .map(mask_s2_sr)
        .map(add_ndvi)
    )

    pre_col = s2.filterDate("2017-05-15", "2017-09-15")
    post_col = s2.filterDate("2018-04-10", "2018-08-31")

    pre_count = pre_col.size().getInfo()
    post_count = post_col.size().getInfo()
    if pre_count == 0 or post_count == 0:
        raise ValueError(f"Insufficient Sentinel-2 imagery: pre={pre_count}, post={post_count}")

    pre_comp = pre_col.median().clip(aoi)
    post_comp = post_col.median().clip(aoi)

    ndvi_pre = pre_comp.select("NDVI")
    ndvi_post = post_comp.select("NDVI")
    ndvi_diff = ndvi_post.subtract(ndvi_pre).rename("NDVI_DIFF")

    dem_col = ee.ImageCollection("COPERNICUS/DEM/GLO30").filterBounds(aoi)
    dem_proj = dem_col.first().select("DEM").projection()
    dem = dem_col.select("DEM").mosaic().setDefaultProjection(dem_proj).clip(aoi)
    slope = ee.Terrain.slope(dem)

    raw_scar = (
        ndvi_pre.gt(ndvi_pre_min)
        .And(ndvi_post.lt(ndvi_post_max))
        .And(ndvi_diff.lt(ndvi_drop_threshold))
        .And(slope.gt(min_slope_deg))
        .And(dem.gt(min_elev_m))
    )

    connected = raw_scar.selfMask().connectedPixelCount(100, False)
    scar_mask = raw_scar.And(connected.gte(10)).selfMask()

    area_km2_img = ee.Image.pixelArea().divide(1e6).updateMask(scar_mask).rename("area_km2")
    area_stats = area_km2_img.reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=aoi,
        scale=10,
        maxPixels=1e9,
    ).getInfo()

    scar_area_km2 = area_stats.get("area_km2")
    if scar_area_km2 is None or scar_area_km2 <= 0:
        raise ValueError(f"No landslide scar detected in AOI (area={scar_area_km2})")

    elev_stats = dem.updateMask(scar_mask).reduceRegion(
        reducer=ee.Reducer.minMax(),
        geometry=aoi,
        scale=10,
        maxPixels=1e9,
    ).getInfo()

    crown_m = elev_stats.get("DEM_max")
    toe_m = elev_stats.get("DEM_min")
    if crown_m is None or toe_m is None:
        raise ValueError(f"Could not extract DEM min/max over scar: {elev_stats}")

    elev_drop_m = float(crown_m) - float(toe_m)

    result_xml = (
        "<RESULT>\n"
        "  <VARIABLE_NAME>total_landslide_area</VARIABLE_NAME>\n"
        f"  <VALUE>{scar_area_km2:.4f}</VALUE>\n"
        "  <UNITS>km^2</UNITS>\n"
        "</RESULT>\n"
        "<RESULT>\n"
        "  <VARIABLE_NAME>elevation_drop</VARIABLE_NAME>\n"
        f"  <VALUE>{elev_drop_m:.1f}</VALUE>\n"
        "  <UNITS>m</UNITS>\n"
        "</RESULT>\n"
        "<RESULT>\n"
        "  <VARIABLE_NAME>crown_elevation</VARIABLE_NAME>\n"
        f"  <VALUE>{float(crown_m):.1f}</VALUE>\n"
        "  <UNITS>m</UNITS>\n"
        "</RESULT>\n"
        "<RESULT>\n"
        "  <VARIABLE_NAME>toe_elevation</VARIABLE_NAME>\n"
        f"  <VALUE>{float(toe_m):.1f}</VALUE>\n"
        "  <UNITS>m</UNITS>\n"
        "</RESULT>"
    )

    m = geemap.Map()
    m.centerObject(aoi, 15)
    m.addLayer(
        post_comp,
        {"bands": ["B4", "B3", "B2"], "min": 200, "max": 2500},
        "Post-Landslide Sentinel-2 RGB (Spring/Summer 2018)",
    )
    m.addLayer(
        ndvi_diff,
        {"min": -0.6, "max": 0.2, "palette": ["d7191c", "fdae61", "ffffbf", "a6d96a", "1a9641"]},
        "NDVI Change (2018 minus 2017)",
    )
    m.addLayer(
        scar_mask,
        {"palette": ["ff0055"]},
        "Detected March 2018 Landslide Scar",
    )

    return result_xml, m
