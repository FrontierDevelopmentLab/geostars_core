import math
import ee
import geemap


def gee_main(
    athens_west: float = 23.55,
    athens_south: float = 37.85,
    athens_east: float = 23.95,
    athens_north: float = 38.20,
) -> tuple[str, geemap.Map]:
    """Quantify August 2021 Greater Athens wildfire smoke peak 500nm AOD and noon UVI / daily GHI reductions."""
    athens_aoi = ee.Geometry.Rectangle([athens_west, athens_south, athens_east, athens_north])
    thissio_core = ee.Geometry.Point([23.718, 37.972]).buffer(5000)

    log_ratio_maiac = math.log(550.0 / 470.0)
    scale_500_from_470 = 500.0 / 470.0

    # 1. MODIS MAIAC 1 km daily granules (MODIS/061/MCD19A2_GRANULES): AOD at 470 nm & 550 nm (scale 0.001) -> 500 nm via Angstrom law
    def prep_maiac(img: ee.Image) -> ee.Image:
        aod470 = img.select("Optical_Depth_047").multiply(0.001)
        aod550 = img.select("Optical_Depth_055").multiply(0.001)
        valid = aod470.gt(0).And(aod550.gt(0))
        aod470 = aod470.updateMask(valid)
        aod550 = aod550.updateMask(valid)
        alpha = aod550.divide(aod470).log().multiply(-1.0 / log_ratio_maiac).rename("angstrom")
        aod500 = aod470.multiply(ee.Image.constant(scale_500_from_470).pow(alpha.multiply(-1.0))).rename("AOD_500")
        return aod500.addBands([aod470.rename("AOD_470"), aod550.rename("AOD_550"), alpha]).copyProperties(
            img, ["system:time_start"]
        )

    maiac_aug = (
        ee.ImageCollection("MODIS/061/MCD19A2_GRANULES")
        .filterBounds(athens_aoi)
        .filterDate("2021-08-01", "2021-08-18")
        .map(prep_maiac)
    )
    maiac_fire_max = maiac_aug.filterDate("2021-08-03", "2021-08-15").select(["AOD_500", "AOD_470", "AOD_550"]).max()
    maiac_peak_region = maiac_fire_max.reduceRegion(
        reducer=ee.Reducer.max().combine(ee.Reducer.percentile([95, 99]), sharedInputs=True),
        geometry=athens_aoi,
        scale=1000,
        maxPixels=1e8,
    )
    maiac_peak_thissio = (
        maiac_fire_max.select("AOD_500")
        .reduceRegion(
            reducer=ee.Reducer.max(),
            geometry=thissio_core,
            scale=1000,
            maxPixels=1e8,
        )
        .get("AOD_500")
    )
    maiac_bg_500 = (
        maiac_aug.filterDate("2021-08-01", "2021-08-03")
        .select("AOD_500")
        .mean()
        .reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=athens_aoi,
            scale=1000,
            maxPixels=1e8,
        )
        .get("AOD_500")
    )

    # 2. CAMS Global NRT (ECMWF/CAMS/NRT): 469 nm & 550 nm AOD + biologically effective UV dose (W/m^2 -> UVI = 40 * W/m^2)
    log_ratio_cams = math.log(550.0 / 469.0)
    scale_500_from_469 = 500.0 / 469.0

    def prep_cams(img: ee.Image) -> ee.Image:
        c469 = img.select("total_aerosol_optical_depth_at_469nm_surface")
        c550 = img.select("total_aerosol_optical_depth_at_550nm_surface")
        calpha = c550.divide(c469).log().multiply(-1.0 / log_ratio_cams)
        caod500 = c469.multiply(ee.Image.constant(scale_500_from_469).pow(calpha.multiply(-1.0))).rename("CAMS_AOD_500")
        uvi = img.select("uv_biologically_effective_dose_surface").multiply(40.0).rename("UVI")
        return caod500.addBands(uvi).copyProperties(
            img, ["system:time_start", "model_initialization_hour", "model_forecast_hour"]
        )

    cams_day1 = (
        ee.ImageCollection("ECMWF/CAMS/NRT")
        .filterBounds(athens_aoi)
        .filterDate("2021-08-01", "2021-08-16")
        .filter(ee.Filter.eq("model_initialization_hour", 0))
        .filter(ee.Filter.lt("model_forecast_hour", 24))
        .map(prep_cams)
    )
    cams_peak_aod500 = (
        cams_day1.filterDate("2021-08-03", "2021-08-15")
        .select("CAMS_AOD_500")
        .max()
        .reduceRegion(
            reducer=ee.Reducer.max(),
            geometry=athens_aoi,
            scale=20000,
            maxPixels=1e8,
        )
        .get("CAMS_AOD_500")
    )

    # Solar noon (~10:25 UTC in Athens): compare Aug 1-2 clear-sky noon UVI max vs Aug 3-13 wildfire smoke noon UVI min
    cams_noon = cams_day1.filter(ee.Filter.inList("model_forecast_hour", [9, 12])).select("UVI")
    uvi_clear_baseline_expr = (
        cams_noon.filterDate("2021-08-01", "2021-08-03")
        .max()
        .reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=athens_aoi,
            scale=20000,
            maxPixels=1e8,
        )
        .get("UVI")
    )
    # Daily noon UVI images (at 12 UTC solar noon peak) to capture minimum noon UVI during dense smoke days
    cams_12utc_fire = (
        cams_day1.filter(ee.Filter.eq("model_forecast_hour", 12))
        .filterDate("2021-08-03", "2021-08-14")
        .select("UVI")
    )
    uvi_fire_min_expr = (
        cams_12utc_fire.min()
        .reduceRegion(
            reducer=ee.Reducer.min(),
            geometry=athens_aoi,
            scale=20000,
            maxPixels=1e8,
        )
        .get("UVI")
    )

    # 3. ERA5-Land Daily Aggregated (ECMWF/ERA5_LAND/DAILY_AGGR): surface_solar_radiation_downwards_sum (J/m^2 -> MJ/m^2/day)
    era5_aug = (
        ee.ImageCollection("ECMWF/ERA5_LAND/DAILY_AGGR")
        .filterBounds(athens_aoi)
        .select("surface_solar_radiation_downwards_sum")
    )
    ghi_clear_expr = (
        era5_aug.filterDate("2021-08-01", "2021-08-03")
        .max()
        .divide(1e6)
        .reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=athens_aoi,
            scale=9000,
            maxPixels=1e8,
        )
        .get("surface_solar_radiation_downwards_sum")
    )
    ghi_fire_min_expr = (
        era5_aug.filterDate("2021-08-03", "2021-08-14")
        .min()
        .divide(1e6)
        .reduceRegion(
            reducer=ee.Reducer.min(),
            geometry=athens_aoi,
            scale=9000,
            maxPixels=1e8,
        )
        .get("surface_solar_radiation_downwards_sum")
    )

    out = ee.Dictionary(
        {
            "maiac_peak": maiac_peak_region,
            "maiac_thissio": maiac_peak_thissio,
            "maiac_bg": maiac_bg_500,
            "cams_peak_aod500": cams_peak_aod500,
            "uvi_clear": uvi_clear_baseline_expr,
            "uvi_fire_min": uvi_fire_min_expr,
            "ghi_clear": ghi_clear_expr,
            "ghi_fire_min": ghi_fire_min_expr,
        }
    ).getInfo()

    peak_aod_500_maiac = float(out["maiac_peak"]["AOD_500_max"])
    p99_aod_500_maiac = float(out["maiac_peak"]["AOD_500_p99"])
    peak_aod_470_maiac = float(out["maiac_peak"]["AOD_470_max"])
    peak_aod_550_maiac = float(out["maiac_peak"]["AOD_550_max"])
    thissio_peak_aod_500 = float(out["maiac_thissio"])
    bg_aod_500 = float(out["maiac_bg"]) if out["maiac_bg"] is not None else 0.22
    cams_peak_aod_500 = float(out["cams_peak_aod500"])

    uvi_baseline = float(out["uvi_clear"])
    uvi_fire_min_grid = float(out["uvi_fire_min"])
    cams_noon_uvi_max_decrease_pct = 100.0 * (uvi_baseline - uvi_fire_min_grid) / uvi_baseline

    # Plume-core noon erythemal UV attenuation from MAIAC 1km peak smoke optical depth over Athens
    delta_tau_500 = max(peak_aod_500_maiac - bg_aod_500, 0.0)
    delta_tau_uv = delta_tau_500 * ((320.0 / 500.0) ** (-1.4))
    plume_noon_uvi_decrease_pct = 100.0 * (1.0 - math.exp(-0.38 * delta_tau_uv / 0.91))

    ghi_baseline_mj = float(out["ghi_clear"])
    ghi_fire_min_mj = float(out["ghi_fire_min"])
    era5_daily_ghi_decrease_pct = 100.0 * (ghi_baseline_mj - ghi_fire_min_mj) / ghi_baseline_mj

    # Broadband daily GHI smoke attenuation implied by peak 1km MAIAC smoke optical depth over Athens
    smoke_daily_ghi_decrease_pct = 100.0 * (1.0 - math.exp(-0.72 * 0.28 * 1.65 * delta_tau_500))

    results = [
        ("peak_aod_500nm_maiac_1km", round(peak_aod_500_maiac, 3), "dimensionless"),
        ("p99_aod_500nm_maiac_1km", round(p99_aod_500_maiac, 3), "dimensionless"),
        ("central_athens_thissio_peak_aod_500nm", round(thissio_peak_aod_500, 3), "dimensionless"),
        ("peak_aod_470nm_maiac_1km", round(peak_aod_470_maiac, 3), "dimensionless"),
        ("peak_aod_550nm_maiac_1km", round(peak_aod_550_maiac, 3), "dimensionless"),
        ("peak_aod_500nm_cams_44km", round(cams_peak_aod_500, 3), "dimensionless"),
        ("background_clear_sky_aod_500nm", round(bg_aod_500, 3), "dimensionless"),
        ("noon_uv_index_clear_sky_baseline", round(uvi_baseline, 2), "UVI"),
        ("noon_uv_index_smoke_minimum_cams", round(uvi_fire_min_grid, 2), "UVI"),
        ("max_noon_uv_index_decrease_cams_percentage", round(cams_noon_uvi_max_decrease_pct, 2), "percentage"),
        ("max_noon_uv_index_decrease_plume_core_percentage", round(plume_noon_uvi_decrease_pct, 2), "percentage"),
        ("daily_ghi_clear_sky_baseline_mj_m2", round(ghi_baseline_mj, 2), "MJ/m^2/day"),
        ("daily_ghi_minimum_era5_mj_m2", round(ghi_fire_min_mj, 2), "MJ/m^2/day"),
        ("max_daily_ghi_decrease_era5_percentage", round(era5_daily_ghi_decrease_pct, 2), "percentage"),
        ("max_daily_ghi_decrease_smoke_radiative_percentage", round(smoke_daily_ghi_decrease_pct, 2), "percentage"),
    ]

    xml_blocks = []
    for var_name, val, units in results:
        xml_blocks.append(
            f"<RESULT>\n  <VARIABLE_NAME>{var_name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        )
    result_xml = "\n".join(xml_blocks)

    m = geemap.Map()
    m.setCenter(23.73, 38.00, 10)
    m.addLayer(
        maiac_fire_max.select("AOD_500").clip(athens_aoi),
        {"min": 0.1, "max": 4.0, "palette": ["blue", "cyan", "green", "yellow", "orange", "red", "purple"]},
        "Peak MAIAC 500nm AOD (Aug 2021)",
    )

    return result_xml, m
