import math
import ee
import geemap


def gee_main(
    da_ps_threshold: float = 0.25,
    cliff_slope_threshold: float = 10.0,
) -> tuple[str, geemap.Map]:
    """Analyze 2014-2020 Sentinel-1 SAR geometry, amplitude stability, backscatter trends, and cliff retreat at Capo Colonna."""
    # Capo Colonna promontory east of Crotone, Calabria, southern Italy (Hera Lacinia marine terrace & sea cliffs)
    capo_colonna_aoi = ee.Geometry.Polygon(
        [
            [
                [17.1860, 39.0312],
                [17.2078, 39.0295],
                [17.2082, 39.0218],
                [17.1860, 39.0185],
                [17.1860, 39.0312],
            ]
        ]
    )

    # 1. Promontory Topography & Coastal Cliff Zone from Copernicus DEM GLO-30 (2024_1)
    dem_col = (
        ee.ImageCollection("COPERNICUS/DEM/GLO30_2024_1")
        .filterBounds(capo_colonna_aoi)
        .select("DEM")
    )
    if dem_col.size().getInfo() == 0:
        raise ValueError("Empty COPERNICUS/DEM/GLO30_2024_1 collection over Capo Colonna.")
    dem_proj = dem_col.first().projection()
    dem = dem_col.mosaic().setDefaultProjection(dem_proj)
    slope = ee.Terrain.slope(dem)

    land_mask = dem.gt(0.5)
    cliff_mask = land_mask.And(slope.gte(cliff_slope_threshold))
    pixel_area = ee.Image.pixelArea()

    topo_stats = (
        dem.updateMask(land_mask)
        .rename("elev")
        .addBands(slope.updateMask(land_mask).rename("slope"))
        .addBands(pixel_area.updateMask(land_mask).rename("land_area_m2"))
        .reduceRegion(
            reducer=ee.Reducer.max()
            .combine(ee.Reducer.mean(), sharedInputs=True)
            .combine(ee.Reducer.sum(), sharedInputs=True),
            geometry=capo_colonna_aoi,
            scale=10,
            maxPixels=1e8,
        )
        .getInfo()
    )
    elev_max = topo_stats.get("elev_max")
    slope_max = topo_stats.get("slope_max")
    land_area_m2 = topo_stats.get("land_area_m2_sum")
    if elev_max is None or land_area_m2 is None:
        raise ValueError("Failed to compute topographic metrics over Capo Colonna.")

    # 2. Sentinel-1 IW GRD Ascending & Descending Stacks (2014-2020)
    # Note: GEE hosts Ground Range Detected log-backscatter (COPERNICUS/S1_GRD), not complex SLC phase.
    s1_base = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(capo_colonna_aoi)
        .filterDate("2014-01-01", "2021-01-01")
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
    )

    s1_asc = s1_base.filter(ee.Filter.eq("orbitProperties_pass", "ASCENDING"))
    s1_desc = s1_base.filter(ee.Filter.eq("orbitProperties_pass", "DESCENDING"))

    asc_count = int(s1_asc.size().getInfo())
    desc_count = int(s1_desc.size().getInfo())
    if asc_count == 0 or desc_count == 0:
        raise ValueError("Missing Ascending or Descending Sentinel-1 IW stack at Capo Colonna.")

    # Mean incidence angles for 2D Vertical & East-West geometric decomposition sensitivity
    asc_inc = float(
        s1_asc.select("angle")
        .mean()
        .reduceRegion(ee.Reducer.mean(), capo_colonna_aoi, 30, maxPixels=1e8)
        .get("angle")
        .getInfo()
    )
    desc_inc = float(
        s1_desc.select("angle")
        .mean()
        .reduceRegion(ee.Reducer.mean(), capo_colonna_aoi, 30, maxPixels=1e8)
        .get("angle")
        .getInfo()
    )

    # Sentinel-1 sun-synchronous heading at 39N (~ -10.2 deg ascending, ~ -169.8 deg descending)
    heading_asc_rad = math.radians(-10.2)
    heading_desc_rad = math.radians(-169.8)
    vert_sens_mean = 0.5 * (math.cos(math.radians(asc_inc)) + math.cos(math.radians(desc_inc)))
    ew_sens_diff = abs(
        -math.sin(math.radians(asc_inc)) * math.cos(heading_asc_rad)
        + math.sin(math.radians(desc_inc)) * math.cos(heading_desc_rad)
    )

    # Ferretti amplitude dispersion index D_A = sigma_A / mu_A on linear amplitude (10^(dB/20)) over 2014-2020 ascending VV
    def to_lin_amp(img: ee.Image) -> ee.Image:
        return ee.Image(10.0).pow(img.select("VV").divide(20.0)).rename("amp")

    amp_col = s1_asc.map(to_lin_amp)
    da_img = amp_col.reduce(ee.Reducer.stdDev()).divide(amp_col.reduce(ee.Reducer.mean())).rename("da")
    ps_candidates = land_mask.And(da_img.lt(da_ps_threshold))

    # Annual VV backscatter linear trend (dB/year) across 2015-2020 full calendar years to detect cliff surface destabilization
    years = ee.List.sequence(2015, 2020)

    def annual_s1(yr):
        yr_num = ee.Number(yr)
        start = ee.Date.fromYMD(yr_num, 1, 1)
        end = start.advance(1, "year")
        vv_yr = s1_asc.filterDate(start, end).select("VV").mean().rename("vv")
        t_band = ee.Image.constant(yr_num).toFloat().rename("year")
        return t_band.addBands(vv_yr)

    annual_s1_col = ee.ImageCollection.fromImages(years.map(annual_s1))
    vv_trend = annual_s1_col.reduce(ee.Reducer.linearFit()).select("scale").rename("vv_slope_db_yr")

    sar_stats = (
        pixel_area.updateMask(ps_candidates)
        .rename("ps_area_m2")
        .reduceRegion(ee.Reducer.sum(), capo_colonna_aoi, 10, maxPixels=1e8)
        .getInfo()
    )
    trend_stats = (
        vv_trend.updateMask(cliff_mask.Or(land_mask))
        .reduceRegion(
            reducer=ee.Reducer.minMax().combine(ee.Reducer.mean(), sharedInputs=True),
            geometry=capo_colonna_aoi,
            scale=10,
            maxPixels=1e8,
        )
        .getInfo()
    )

    ps_area_m2 = float(sar_stats.get("ps_area_m2") or 0.0)
    vv_min_slope = float(trend_stats.get("vv_slope_db_yr_min") or 0.0)

    # 3. Landsat 8 C2 Surface Reflectance (2014-2015 vs 2019-2020) Coastal Cliff-Edge NDWI Shift
    def prep_l8(start_date: str, end_date: str) -> ee.Image:
        col = (
            ee.ImageCollection("LANDSAT/LC08/C02/T1_L2")
            .filterBounds(capo_colonna_aoi)
            .filterDate(start_date, end_date)
        )

        def mask_l8(img: ee.Image) -> ee.Image:
            qa = img.select("QA_PIXEL")
            clear = qa.bitwiseAnd(1 << 3).eq(0).And(qa.bitwiseAnd(1 << 4).eq(0))
            sr = img.select(["SR_B3", "SR_B4", "SR_B5"]).multiply(0.0000275).add(-0.2)
            ndwi = sr.normalizedDifference(["SR_B3", "SR_B5"]).rename("ndwi")
            return ndwi.updateMask(clear)

        return col.map(mask_l8).median()

    ndwi_early = prep_l8("2014-01-01", "2015-12-31")
    ndwi_late = prep_l8("2019-01-01", "2020-12-31")
    # Coastal edge pixels transitioning toward water/wet cliff toe (NDWI increase > 0.08 along promontory perimeter)
    coastal_erosion_proxy = ndwi_late.subtract(ndwi_early).gt(0.08).And(dem.lt(15.0))
    erosion_area_m2 = float(
        pixel_area.updateMask(coastal_erosion_proxy)
        .reduceRegion(ee.Reducer.sum(), capo_colonna_aoi, 30, maxPixels=1e8)
        .get("area")
        .getInfo()
        or 0.0
    )

    # Visualization map
    m = geemap.Map(center=[39.0252, 17.1995], zoom=15)
    m.addLayer(dem.updateMask(land_mask).clip(capo_colonna_aoi), {"min": 0, "max": 25, "palette": ["ffffcc", "a1dab4", "41b6c4", "225ea8"]}, "Promontory Elevation (m)")
    m.addLayer(da_img.updateMask(land_mask).clip(capo_colonna_aoi), {"min": 0.1, "max": 0.5, "palette": ["00ff00", "ffff00", "ff0000"]}, "S1 Amplitude Dispersion (D_A)")
    m.addLayer(vv_trend.updateMask(land_mask).clip(capo_colonna_aoi), {"min": -0.5, "max": 0.5, "palette": ["d7191c", "ffffbf", "2b83ba"]}, "S1 VV Backscatter Trend (dB/yr)")
    m.addLayer(ee.FeatureCollection([ee.Feature(capo_colonna_aoi)]), {"color": "red"}, "Capo Colonna AOI")

    results = [
        ("promontory_land_area", round(float(land_area_m2) / 1e6, 4), "km^2"),
        ("promontory_max_elevation", round(float(elev_max), 2), "m"),
        ("coastal_cliff_max_slope", round(float(slope_max), 2), "degrees"),
        ("sentinel1_ascending_iw_scenes_2014_2020", asc_count, "scenes"),
        ("sentinel1_descending_iw_scenes_2014_2020", desc_count, "scenes"),
        ("sentinel1_ascending_mean_incidence_angle", round(asc_inc, 2), "degrees"),
        ("sentinel1_descending_mean_incidence_angle", round(desc_inc, 2), "degrees"),
        ("insar_vertical_los_projection_factor", round(vert_sens_mean, 4), "dimensionless"),
        ("insar_east_west_differential_projection_factor", round(ew_sens_diff, 4), "dimensionless"),
        ("persistent_scatterer_candidate_area_da_lt_025", round(ps_area_m2, 1), "m^2"),
        ("max_cliff_vv_backscatter_decline_rate_2015_2020", round(vv_min_slope, 4), "dB/year"),
        ("landsat8_coastal_cliff_edge_change_proxy_area_2014_2020", round(erosion_area_m2, 1), "m^2"),
    ]

    result_xml = "\n".join(
        f"<RESULT><VARIABLE_NAME>{name}</VARIABLE_NAME><VALUE>{val}</VALUE><UNITS>{units}</UNITS></RESULT>"
        for name, val, units in results
    )
    return result_xml, m
