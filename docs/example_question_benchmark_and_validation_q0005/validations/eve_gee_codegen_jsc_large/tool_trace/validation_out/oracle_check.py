import ee
import geemap


def gee_main(
    dndvi_threshold: float = -0.22,
    min_slope_deg: float = 8.0,
) -> tuple[str, geemap.Map]:
    """Independent GEE empirical cross-check for the March 2018 Hrvatska Kostajnica landslide.

    Measures:
    1. Landslide scar area (ha) from Sentinel-2 10 m pre- vs. post-event NDVI loss & bare-marl brightening
       on steep hillslopes (>= min_slope_deg) around Hrvatska Kostajnica, Croatia.
    2. Crown-to-toe elevation drop (m) across the detected landslide scar from 30 m SRTM DEM.
    Note: Sentinel-1 C-band interferometric phase DInSAR (SLC) and household structural damage counts are
    not directly computable from GEE GRD/10 m archives alone.
    """
    aoi = ee.Geometry.Rectangle([16.520, 45.218, 16.562, 45.242])

    def mask_s2_clouds(img: ee.Image) -> ee.Image:
        qa = img.select("QA60")
        cloud_mask = qa.bitwiseAnd(1 << 10).eq(0).And(qa.bitwiseAnd(1 << 11).eq(0))
        return img.select(["B4", "B8"]).multiply(0.0001).updateMask(cloud_mask)

    s2_pre_col = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2017-06-01", "2017-09-15")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 20))
        .map(mask_s2_clouds)
    )
    s2_post_col = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2018-04-15", "2018-08-31")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 20))
        .map(mask_s2_clouds)
    )

    pre_med = s2_pre_col.median()
    post_med = s2_post_col.median()

    ndvi_pre = pre_med.normalizedDifference(["B8", "B4"]).rename("ndvi_pre")
    ndvi_post = post_med.normalizedDifference(["B8", "B4"]).rename("ndvi_post")
    dndvi = ndvi_post.subtract(ndvi_pre).rename("dndvi")

    dem = ee.Image("USGS/SRTMGL1_003").select("elevation")
    slope = ee.Terrain.slope(dem)

    raw_scar = (
        ndvi_pre.gt(0.45)
        .And(dndvi.lt(dndvi_threshold))
        .And(post_med.select("B4").gt(0.10))
        .And(slope.gte(min_slope_deg))
        .selfMask()
    )

    patch_size = raw_scar.connectedPixelCount(25, True)
    scar_mask = raw_scar.updateMask(patch_size.gte(10))

    scar_area_img = ee.Image.pixelArea().divide(10000.0).updateMask(scar_mask).rename("area_ha")
    scar_buffered = scar_mask.focal_max(30, "circle", "meters")
    scar_dem = dem.updateMask(scar_buffered)

    stats = ee.Dictionary(
        {
            "pre_count": s2_pre_col.size(),
            "post_count": s2_post_col.size(),
            "area_sum": scar_area_img.reduceRegion(
                reducer=ee.Reducer.sum(),
                geometry=aoi,
                scale=10,
                maxPixels=1e8,
            ).get("area_ha"),
            "elev_stats": scar_dem.reduceRegion(
                reducer=ee.Reducer.minMax(),
                geometry=aoi,
                scale=30,
                maxPixels=1e8,
            ),
        }
    ).getInfo()

    if not stats or stats.get("pre_count", 0) == 0 or stats.get("post_count", 0) == 0:
        raise ValueError(f"Empty Sentinel-2 composite over AOI: {stats}")

    area_ha = stats.get("area_sum")
    elev_stats = stats.get("elev_stats") or {}
    elev_min = elev_stats.get("elevation_min")
    elev_max = elev_stats.get("elevation_max")

    if area_ha is None or elev_min is None or elev_max is None:
        raise ValueError(f"No landslide scar pixels detected under thresholds: {stats}")

    landslide_area_ha = round(float(area_ha), 2)
    elevation_drop_m = round(float(elev_max) - float(elev_min), 1)

    m = geemap.Map(center=[45.230, 16.541], zoom=14)

    result_xml = (
        "<RESULT>\n"
        "  <VARIABLE_NAME>landslide_area</VARIABLE_NAME>\n"
        f"  <VALUE>{landslide_area_ha}</VALUE>\n"
        "  <UNITS>ha</UNITS>\n"
        "</RESULT>\n"
        "<RESULT>\n"
        "  <VARIABLE_NAME>elevation_drop</VARIABLE_NAME>\n"
        f"  <VALUE>{elevation_drop_m}</VALUE>\n"
        "  <UNITS>m</UNITS>\n"
        "</RESULT>"
    )
    return result_xml, m
