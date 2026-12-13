import ee
import geemap


def gee_main(
    min_slope_deg: float = 15.0,
    pre_ndvi_min: float = 0.45,
    dndvi_max: float = -0.20,
    dred_min: float = 0.025,
    road_buffer_m: float = 500.0,
) -> tuple[str, geemap.Map]:
    """Map 10m satellite-resolvable landslide scars triggered by the 30 July 2019 summer
    rainstorm in Jolster, Norway, compute the percentage within 500 m of mapped
    built-up/road corridors, and quantify storm-event rainfall.
    """
    crs_utm = "EPSG:32632"

    # Jolster (Jolstravatnet - Vassenden - Alhus - Skei - Kjosnesfjorden), Vestland, Norway
    jolster_aoi = ee.Geometry.Rectangle([6.05, 61.47, 6.62, 61.63])

    # 1. Terrain slope & elevation from Copernicus GLO-30 DEM (COPERNICUS/DEM/GLO30_2024_1)
    glo30_col = ee.ImageCollection("COPERNICUS/DEM/GLO30_2024_1").filterBounds(jolster_aoi)
    if glo30_col.size().getInfo() == 0:
        raise ValueError("No COPERNICUS/DEM/GLO30_2024_1 tiles found over Jolster AOI.")
    dem = glo30_col.select("DEM").mosaic().setDefaultProjection(crs_utm, None, 30)
    slope_deg = ee.Terrain.slope(dem)

    # 2. Land cover from ESA WorldCover 10m v200 (ESA/WorldCover/v200)
    wc_col = ee.ImageCollection("ESA/WorldCover/v200").filterBounds(jolster_aoi)
    if wc_col.size().getInfo() == 0:
        raise ValueError("No ESA/WorldCover/v200 tiles found over Jolster AOI.")
    wc = wc_col.select("Map").mosaic()

    # Exclude permanent water (80), snow/ice (70), cropland hayfields (40), and pre-existing built-up (50)
    valid_hillslope_lc = (
        wc.neq(80).And(wc.neq(70)).And(wc.neq(40)).And(wc.neq(50))
    )

    # 3. Pre-storm (June 1 - July 29, 2019) and post-storm (July 31 - Sept 30, 2019) 10m Sentinel-2 SR
    def mask_s2(img: ee.Image) -> ee.Image:
        qa = img.select("QA60")
        scl = img.select("SCL")
        clear_qa = qa.bitwiseAnd(1 << 10).eq(0).And(qa.bitwiseAnd(1 << 11).eq(0))
        clear_scl = (
            scl.neq(3)
            .And(scl.neq(6))
            .And(scl.neq(8))
            .And(scl.neq(9))
            .And(scl.neq(10))
            .And(scl.neq(11))
        )
        scaled = img.select(["B3", "B4", "B8"]).multiply(0.0001)
        return scaled.updateMask(clear_qa.And(clear_scl))

    s2_pre_col = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(jolster_aoi)
        .filterDate("2019-06-01", "2019-07-30")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 50))
    )
    s2_post_col = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(jolster_aoi)
        .filterDate("2019-07-31", "2019-09-30")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 50))
    )
    if s2_pre_col.size().getInfo() == 0 or s2_post_col.size().getInfo() == 0:
        raise ValueError("Insufficient pre- or post-storm Sentinel-2 scenes over Jolster.")

    s2_pre = s2_pre_col.map(mask_s2).median()
    s2_post = s2_post_col.map(mask_s2).median()

    ndvi_pre = s2_pre.normalizedDifference(["B8", "B4"])
    ndvi_post = s2_post.normalizedDifference(["B8", "B4"])
    dndvi = ndvi_post.subtract(ndvi_pre).rename("dndvi")
    dred = s2_post.select("B4").subtract(s2_pre.select("B4")).rename("dred")

    # Newly stripped bare mineral landslide scars at native 10m VNIR resolution
    scar_binary = (
        slope_deg.gte(min_slope_deg)
        .And(dem.gte(180.0))
        .And(dem.lte(1150.0))
        .And(valid_hillslope_lc)
        .And(ndvi_pre.gte(pre_ndvi_min))
        .And(dndvi.lte(dndvi_max))
        .And(dred.gte(dred_min))
    )
    scar_label = scar_binary.selfMask().toByte().rename("scar")

    # 4. Euclidean distance (m) from WorldCover 10m built-up / road infrastructure corridor
    road_built_mask = wc.eq(50).reproject(crs=crs_utm, scale=10)
    dist_to_road_m = (
        road_built_mask.fastDistanceTransform(512)
        .sqrt()
        .multiply(10.0)
        .rename("dist_m")
    )

    # Vectorize connected landslide scar components at native 10m resolution
    vec_input = ee.Image.cat([scar_label, dist_to_road_m])
    scar_vectors = vec_input.reduceToVectors(
        reducer=ee.Reducer.min().combine(ee.Reducer.count(), sharedInputs=True),
        geometry=jolster_aoi,
        crs=crs_utm,
        scale=10,
        eightConnected=True,
        labelProperty="scar",
        maxPixels=1e9,
        bestEffort=True,
    )

    # Require >= 3 contiguous 10m pixels (>= 300 m^2) to suppress single-pixel co-registration speckle
    valid_scars = scar_vectors.filter(ee.Filter.gte("count", 3))
    total_scars = int(valid_scars.size().getInfo())
    if total_scars == 0:
        raise ValueError("Zero landslide scars detected; check spectral/slope thresholds.")

    near_road_scars = int(
        valid_scars.filter(ee.Filter.lte("min", road_buffer_m)).size().getInfo()
    )
    pct_within_500m = (100.0 * near_road_scars) / float(total_scars)

    # 5. Storm precipitation context (ECMWF/ERA5_LAND/DAILY_AGGR, 30-31 July 2019, m -> mm)
    era5_storm = (
        ee.ImageCollection("ECMWF/ERA5_LAND/DAILY_AGGR")
        .filterBounds(jolster_aoi)
        .filterDate("2019-07-30", "2019-08-01")
        .select("total_precipitation_sum")
        .sum()
        .multiply(1000.0)
        .rename("precip_mm")
    )
    precip_stats = era5_storm.reduceRegion(
        reducer=ee.Reducer.max(),
        geometry=jolster_aoi,
        scale=9000,
        maxPixels=1e7,
        bestEffort=True,
    ).getInfo()
    peak_precip_mm = precip_stats.get("precip_mm")
    if peak_precip_mm is None:
        raise ValueError("Missing ERA5-Land precipitation data over Jolster for 30 July 2019.")

    # Visualization map
    m = geemap.Map()
    m.centerObject(jolster_aoi, 11)
    m.addLayer(
        s2_post.clip(jolster_aoi),
        {"bands": ["B4", "B3", "B8"], "min": 0.02, "max": 0.30},
        "Post-Storm 10m Sentinel-2 Composite (Aug-Sep 2019)",
    )
    m.addLayer(
        dndvi.clip(jolster_aoi),
        {"min": -0.5, "max": 0.2, "palette": ["red", "orange", "white", "green"]},
        "Pre-to-Post Storm 10m dNDVI",
    )
    m.addLayer(
        wc.eq(50).selfMask().clip(jolster_aoi),
        {"palette": ["cyan"]},
        "WorldCover 10m Built-Up / Road Corridor",
    )
    m.addLayer(valid_scars, {"color": "yellow"}, "Mapped 10m Landslide Scars")

    result_xml = (
        "<RESULT>\n"
        "  <VARIABLE_NAME>total_mapped_landslides</VARIABLE_NAME>\n"
        f"  <VALUE>{total_scars}</VALUE>\n"
        "  <UNITS>count</UNITS>\n"
        "</RESULT>\n"
        "<RESULT>\n"
        "  <VARIABLE_NAME>landslides_within_500m_of_road_percentage</VARIABLE_NAME>\n"
        f"  <VALUE>{pct_within_500m:.2f}</VALUE>\n"
        "  <UNITS>percentage</UNITS>\n"
        "</RESULT>\n"
        "<RESULT>\n"
        "  <VARIABLE_NAME>storm_2day_peak_precipitation_2019_07_30</VARIABLE_NAME>\n"
        f"  <VALUE>{float(peak_precip_mm):.2f}</VALUE>\n"
        "  <UNITS>mm</UNITS>\n"
        "</RESULT>"
    )
    return result_xml, m
