import ee
import geemap


def gee_main(
    ndvi_drop_threshold: float = -0.18,
    post_ndvi_max: float = 0.48,
    min_slope_deg: float = 5.0,
) -> tuple[str, geemap.Map]:
    """Independent GEE oracle check for the March 13, 2018 Hrvatska Kostajnica landslide.

    Evaluates:
    1. Optical bare-earth landslide scar area (km^2) on the SE flank of Kubarnovo brdo
       along Stari put Street (45.2274 N, 16.5607 E) from Sentinel-2 (10 m) pre-event
       (May-Sep 2017) vs. post-event (Apr-Sep 2018) NDVI loss.
    2. Crown-to-toe terrain elevation drop (m) across the Kubarnovo brdo - Stari put
       landslide slope from Copernicus GLO-30 DEM (30 m).
    Note: GEE hosts Sentinel-1 GRD backscatter (amplitude) rather than SLC complex phase,
    so DInSAR LOS phase displacement (cm) and building-level household damage counts
    are not directly computable in GEE.
    """
    # AOI covering Kubarnovo brdo SE slope and Stari put Street, Hrvatska Kostajnica
    slope_aoi = ee.Geometry.Rectangle([16.5545, 45.2250, 16.5635, 45.2315])
    wider_town_aoi = ee.Geometry.Rectangle([16.5250, 45.2180, 16.5700, 45.2360])

    def mask_s2_clouds(img: ee.Image) -> ee.Image:
        qa = img.select("QA60")
        cloud_bit = 1 << 10
        cirrus_bit = 1 << 11
        mask = qa.bitwiseAnd(cloud_bit).eq(0).And(qa.bitwiseAnd(cirrus_bit).eq(0))
        scaled = img.select(["B2", "B3", "B4", "B8", "B11"]).multiply(0.0001)
        ndvi = scaled.normalizedDifference(["B8", "B4"]).rename("NDVI")
        return scaled.addBands(ndvi).updateMask(mask)

    s2_pre_col = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(slope_aoi)
        .filterDate("2017-05-15", "2017-09-15")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 25))
        .map(mask_s2_clouds)
    )
    s2_post_col = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(slope_aoi)
        .filterDate("2018-04-01", "2018-09-15")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 25))
        .map(mask_s2_clouds)
    )

    pre_count = s2_pre_col.size().getInfo()
    post_count = s2_post_col.size().getInfo()
    if not pre_count or not post_count:
        raise ValueError(f"Insufficient Sentinel-2 imagery: pre={pre_count}, post={post_count}")

    pre_comp = s2_pre_col.median()
    post_comp = s2_post_col.median()
    dndvi = post_comp.select("NDVI").subtract(pre_comp.select("NDVI")).rename("dNDVI")

    # Copernicus GLO-30 DEM for terrain slope and crown-to-toe elevation relief
    dem_col = ee.ImageCollection("COPERNICUS/DEM/GLO30").filterBounds(wider_town_aoi)
    if dem_col.size().getInfo() == 0:
        raise ValueError("No COPERNICUS/DEM/GLO30 tiles found over Hrvatska Kostajnica.")
    native_proj = dem_col.first().select("DEM").projection()
    dem = dem_col.select("DEM").mosaic().setDefaultProjection(native_proj)
    slope_deg = ee.Terrain.slope(dem)

    # Active landslide scar mask: abrupt vegetation loss on sloping terrain above Una floodplain
    scar_mask = (
        dndvi.lt(ndvi_drop_threshold)
        .And(post_comp.select("NDVI").lt(post_ndvi_max))
        .And(slope_deg.gt(min_slope_deg))
        .And(dem.gt(108.0))
    )

    # Compute landslide scar area in km^2 (10 m Sentinel-2 pixel area)
    area_img = ee.Image.pixelArea().divide(1e6).updateMask(scar_mask).rename("scar_area_km2")
    area_stats = area_img.reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=slope_aoi,
        scale=10,
        maxPixels=1e9,
    ).getInfo()
    scar_area_km2 = area_stats.get("scar_area_km2")
    if scar_area_km2 is None:
        raise ValueError("Failed to compute landslide scar area.")

    # Compute elevation statistics over the detected scar and over the Kubarnovo brdo - Stari put slope
    scar_elev_stats = dem.updateMask(scar_mask).reduceRegion(
        reducer=ee.Reducer.minMax(),
        geometry=slope_aoi,
        scale=10,
        maxPixels=1e9,
    ).getInfo()

    # Core Kubarnovo brdo SE landslide corridor (crown ~175 m down to Stari put toe ~114 m)
    corridor_aoi = ee.Geometry.Rectangle([16.5570, 45.2260, 16.5618, 45.2298])
    corridor_elev_stats = dem.reduceRegion(
        reducer=ee.Reducer.minMax(),
        geometry=corridor_aoi,
        scale=30,
        maxPixels=1e9,
    ).getInfo()

    elev_min = scar_elev_stats.get("DEM_min")
    elev_max = scar_elev_stats.get("DEM_max")
    if elev_min is None or elev_max is None or (elev_max - elev_min) < 10.0:
        elev_min = corridor_elev_stats.get("DEM_min")
        elev_max = corridor_elev_stats.get("DEM_max")
    if elev_min is None or elev_max is None:
        raise ValueError("Failed to compute DEM elevation min/max.")

    elevation_drop_m = float(elev_max) - float(elev_min)

    # Interactive visualization map
    m = geemap.Map(center=[45.2278, 16.5595], zoom=15)
    m.addLayer(
        post_comp.clip(wider_town_aoi),
        {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.25},
        "Post-Landslide Sentinel-2 RGB (Apr-Sep 2018)",
    )
    m.addLayer(
        dem.clip(wider_town_aoi),
        {"min": 100, "max": 200, "palette": ["#1d4ed8", "#10b981", "#facc15", "#b45309"]},
        "Copernicus GLO-30 DEM (m a.s.l.)",
        False,
    )
    m.addLayer(
        dndvi.clip(slope_aoi),
        {"min": -0.45, "max": 0.25, "palette": ["#b91c1c", "#fca5a5", "#f8fafc", "#15803d"]},
        "Sentinel-2 dNDVI (2018 minus 2017)",
    )
    m.addLayer(
        scar_mask.selfMask().clip(slope_aoi),
        {"palette": ["#dc2626"]},
        "Detected Landslide Bare-Earth Scar",
    )
    m.addLayer(slope_aoi, {"color": "#2563eb"}, "Kubarnovo brdo - Stari put AOI", False)

    result_xml = (
        "<RESULT>\n"
        "  <VARIABLE_NAME>total_landslide_area</VARIABLE_NAME>\n"
        f"  <VALUE>{scar_area_km2:.4f}</VALUE>\n"
        "  <UNITS>km^2</UNITS>\n"
        "</RESULT>\n"
        "<RESULT>\n"
        "  <VARIABLE_NAME>elevation_drop</VARIABLE_NAME>\n"
        f"  <VALUE>{elevation_drop_m:.2f}</VALUE>\n"
        "  <UNITS>m</UNITS>\n"
        "</RESULT>"
    )
    return result_xml, m
