import ee
import geemap


def gee_main(
    dndvi_threshold: float = -0.10,
    min_slope_deg: float = 5.0,
) -> tuple[str, geemap.Map]:
    """Independent GEE empirical cross-check for the 13 March 2018 Hrvatska Kostajnica landslide."""
    # Southeastern slope of Kubarnovo brdo above Stari put Street, Hrvatska Kostajnica
    aoi = ee.Geometry.Rectangle([16.554, 45.2245, 16.565, 45.2325])

    # 1. Copernicus GLO-30 DEM (30 m) for Kubarnovo brdo hillslope elevation & slope
    dem_col = ee.ImageCollection("COPERNICUS/DEM/GLO30").filterBounds(aoi)
    if dem_col.size().getInfo() == 0:
        raise ValueError("Empty COPERNICUS/DEM/GLO30 collection over Hrvatska Kostajnica AOI.")
    native_proj = dem_col.first().select("DEM").projection()
    dem = dem_col.select("DEM").mosaic().setDefaultProjection(native_proj)
    slope = ee.Terrain.slope(dem)

    # 2. Sentinel-2 SR Harmonized (10 m) immediate spring pre-event (Apr-May 2017) vs post-event (late Mar-May 2018)
    def mask_s2_sr(img: ee.Image) -> ee.Image:
        scl = img.select("SCL")
        clear = (
            scl.neq(3)
            .And(scl.neq(8))
            .And(scl.neq(9))
            .And(scl.neq(10))
            .And(scl.neq(11))
        )
        return img.updateMask(clear).select(["B2", "B3", "B4", "B8"]).multiply(0.0001)

    s2_pre_col = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2017-04-01", "2017-06-15")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 40))
    )
    s2_post_col = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2018-03-25", "2018-06-15")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 40))
    )
    if s2_pre_col.size().getInfo() == 0 or s2_post_col.size().getInfo() == 0:
        raise ValueError("Insufficient clear Sentinel-2 SR scenes for spring 2017/2018 comparison.")

    pre_med = s2_pre_col.map(mask_s2_sr).median().clip(aoi)
    post_med = s2_post_col.map(mask_s2_sr).median().clip(aoi)

    ndvi_pre = pre_med.normalizedDifference(["B8", "B4"]).rename("NDVI_pre")
    ndvi_post = post_med.normalizedDifference(["B8", "B4"]).rename("NDVI_post")
    dndvi = ndvi_post.subtract(ndvi_pre).rename("dNDVI")

    # Isolate hillslope vegetation-loss scar on Kubarnovo brdo (exclude flat floodplain < 110 m)
    hillslope_mask = dem.gte(110.0).And(slope.gte(min_slope_deg))
    raw_scar = dndvi.lt(dndvi_threshold).And(hillslope_mask).selfMask()

    # Remove isolated agricultural/garden speckle (< 25 connected 10 m pixels = 0.25 ha)
    connected = raw_scar.connectedPixelCount(256, True)
    scar_mask = raw_scar.updateMask(connected.gte(25)).rename("scar")

    # Compute disturbed landslide scar area in hectares (1 ha = 10,000 m^2)
    area_img = scar_mask.multiply(ee.Image.pixelArea()).divide(10000.0)
    area_stats = area_img.reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=aoi,
        scale=10,
        maxPixels=1e9,
    )
    scar_area_ha = area_stats.get("scar").getInfo()
    if scar_area_ha is None:
        raise ValueError("Failed to compute landslide scar area.")

    # Compute crown-to-toe elevation drop across the detected scar (and full Kubarnovo brdo hillslope)
    scar_dem_stats = dem.updateMask(scar_mask).reduceRegion(
        reducer=ee.Reducer.minMax(),
        geometry=aoi,
        scale=10,
        maxPixels=1e9,
    ).getInfo()

    hill_dem_stats = dem.clip(aoi).reduceRegion(
        reducer=ee.Reducer.minMax(),
        geometry=aoi,
        scale=30,
        maxPixels=1e9,
    ).getInfo()

    if scar_dem_stats.get("DEM_max") is not None and scar_dem_stats.get("DEM_min") is not None:
        crown_elev_m = float(scar_dem_stats["DEM_max"])
        toe_elev_m = float(scar_dem_stats["DEM_min"])
    else:
        crown_elev_m = float(hill_dem_stats["DEM_max"])
        toe_elev_m = float(hill_dem_stats["DEM_min"])

    elevation_drop_m = crown_elev_m - toe_elev_m

    result_xml = (
        "<RESULT>\n"
        "  <VARIABLE_NAME>landslide_scar_area</VARIABLE_NAME>\n"
        f"  <VALUE>{scar_area_ha:.2f}</VALUE>\n"
        "  <UNITS>ha</UNITS>\n"
        "</RESULT>\n"
        "<RESULT>\n"
        "  <VARIABLE_NAME>crown_to_toe_elevation_drop</VARIABLE_NAME>\n"
        f"  <VALUE>{elevation_drop_m:.1f}</VALUE>\n"
        "  <UNITS>m</UNITS>\n"
        "</RESULT>\n"
        "<RESULT>\n"
        "  <VARIABLE_NAME>scar_crown_elevation</VARIABLE_NAME>\n"
        f"  <VALUE>{crown_elev_m:.1f}</VALUE>\n"
        "  <UNITS>m</UNITS>\n"
        "</RESULT>\n"
        "<RESULT>\n"
        "  <VARIABLE_NAME>scar_toe_elevation</VARIABLE_NAME>\n"
        f"  <VALUE>{toe_elev_m:.1f}</VALUE>\n"
        "  <UNITS>m</UNITS>\n"
        "</RESULT>"
    )

    m = geemap.Map()
    m.set_center(16.5595, 45.2280, 15)
    m.add_layer(
        pre_med,
        {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.25},
        "Pre-Landslide S2 RGB (Summer 2017)",
    )
    m.add_layer(
        post_med,
        {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.25},
        "Post-Landslide S2 RGB (Spring-Summer 2018)",
    )
    m.add_layer(
        dndvi,
        {"min": -0.5, "max": 0.2, "palette": ["d7191c", "fdae61", "ffffbf", "a6d96a", "1a9641"]},
        "Sentinel-2 dNDVI (2018 - 2017)",
    )
    m.add_layer(
        scar_mask,
        {"palette": ["ff0044"]},
        "Detected Landslide Bare-Earth Scar (10 m)",
    )
    return result_xml, m
