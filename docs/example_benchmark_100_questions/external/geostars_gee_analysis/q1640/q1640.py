import ee
import geemap


def gee_main(
    baseline_start_year: int = 1981,
    baseline_end_year: int = 2010,
    station_buffer_m: float = 10000.0,
) -> tuple[str, geemap.Map]:
    """Compute 2019-2020 Nov-Mar Finland temperature anomaly range and Helsinki/Sodankyla snow depth records."""
    # 1. Load Finland national boundary
    gaul = ee.FeatureCollection("FAO/GAUL_SIMPLIFIED_500m/2015/level0")
    finland_fc = gaul.filter(ee.Filter.eq("ADM0_NAME", "Finland"))
    if finland_fc.size().getInfo() == 0:
        raise ValueError("Finland boundary not found in FAO/GAUL_SIMPLIFIED_500m/2015/level0")
    finland_geom = finland_fc.geometry()

    # 2. Load ERA5-Land Monthly Aggregated dataset
    era5_monthly = ee.ImageCollection("ECMWF/ERA5_LAND/MONTHLY_AGGR")
    nov_mar_filter = ee.Filter.Or(
        ee.Filter.calendarRange(11, 12, "month"),
        ee.Filter.calendarRange(1, 3, "month"),
    )

    # 30-winter WMO baseline: Nov of baseline_start_year through Mar of (baseline_end_year + 1)
    base_start = f"{baseline_start_year}-11-01"
    base_end = f"{baseline_end_year + 1}-04-01"
    baseline_temp_col = (
        era5_monthly.filterDate(base_start, base_end)
        .filter(nov_mar_filter)
        .select("temperature_2m")
    )
    target_temp_col = (
        era5_monthly.filterDate("2019-11-01", "2020-04-01")
        .filter(nov_mar_filter)
        .select("temperature_2m")
    )

    if baseline_temp_col.size().getInfo() == 0 or target_temp_col.size().getInfo() == 0:
        raise ValueError("Empty ERA5-Land monthly temperature collection for baseline or 2019-2020 winter.")

    # Convert Kelvin difference directly to Celsius anomaly (1 K difference == 1 degC difference)
    baseline_temp_c = baseline_temp_col.mean().subtract(273.15)
    target_temp_c = target_temp_col.mean().subtract(273.15)
    temp_anom_c = target_temp_c.subtract(baseline_temp_c).rename("temp_anom_c").clip(finland_geom)

    anom_reducer = (
        ee.Reducer.minMax()
        .combine(ee.Reducer.mean(), sharedInputs=True)
        .combine(ee.Reducer.percentile([5, 95]), sharedInputs=True)
    )
    anom_stats = temp_anom_c.reduceRegion(
        reducer=anom_reducer,
        geometry=finland_geom,
        scale=9000,
        maxPixels=1e10,
        bestEffort=True,
    ).getInfo()

    anom_min = anom_stats.get("temp_anom_c_min")
    anom_max = anom_stats.get("temp_anom_c_max")
    anom_mean = anom_stats.get("temp_anom_c_mean")
    anom_p5 = anom_stats.get("temp_anom_c_p5")
    anom_p95 = anom_stats.get("temp_anom_c_p95")
    if anom_min is None or anom_max is None or anom_mean is None:
        raise ValueError("Failed to compute Finland temperature anomaly statistics.")
    anom_span = anom_max - anom_min

    # 3. Define Helsinki (South) and Sodankyla (North) land buffers (meters -> cm via * 100.0)
    helsinki_geom = ee.Geometry.Point([24.95, 60.22]).buffer(station_buffer_m)
    sodankyla_geom = ee.Geometry.Point([26.633, 67.367]).buffer(station_buffer_m)
    sites_fc = ee.FeatureCollection(
        [
            ee.Feature(helsinki_geom, {"site": "helsinki"}),
            ee.Feature(sodankyla_geom, {"site": "sodankyla"}),
        ]
    )

    # 4. Daily snow depth in 2019-2020 (both Nov-Mar and full Oct-May snow season)
    era5_daily = ee.ImageCollection("ECMWF/ERA5_LAND/DAILY_AGGR").select("snow_depth_max")
    daily_2019_2020_nov_mar = era5_daily.filterDate("2019-11-01", "2020-04-01")
    daily_2019_2020_oct_may = era5_daily.filterDate("2019-10-01", "2020-06-01")
    if daily_2019_2020_oct_may.size().getInfo() == 0:
        raise ValueError("Empty ERA5-Land daily snow_depth_max collection for 2019-2020.")

    max_sd_nov_mar_cm = daily_2019_2020_nov_mar.max().multiply(100.0).rename("sd_cm")
    max_sd_oct_may_cm = daily_2019_2020_oct_may.max().multiply(100.0).rename("sd_cm")

    nov_mar_fc = max_sd_nov_mar_cm.reduceRegions(
        collection=sites_fc, reducer=ee.Reducer.mean(), scale=9000
    ).getInfo()["features"]
    oct_may_fc = max_sd_oct_may_cm.reduceRegions(
        collection=sites_fc, reducer=ee.Reducer.mean(), scale=9000
    ).getInfo()["features"]

    sd_nov_mar_2020 = {f["properties"]["site"]: f["properties"].get("mean") for f in nov_mar_fc}
    sd_oct_may_2020 = {f["properties"]["site"]: f["properties"].get("mean") for f in oct_may_fc}
    if any(v is None for v in sd_nov_mar_2020.values()) or any(v is None for v in sd_oct_may_2020.values()):
        raise ValueError("Missing 2019-2020 snow depth values at Helsinki or Sodankyla.")

    # 5. Historical seasonal (Oct-May) maximum snow depth time series 1950/51 - 2018/19 (69 prior winters)
    monthly_sd = era5_monthly.select("snow_depth_max")
    years = ee.List.sequence(1950, 2018)

    def calc_winter_max(yr):
        yr_num = ee.Number(yr)
        start = ee.Date.fromYMD(yr_num, 10, 1)
        end = start.advance(8, "month")
        seasonal_img = monthly_sd.filterDate(start, end).max().multiply(100.0).rename("sd_cm")
        reduced = seasonal_img.reduceRegions(
            collection=sites_fc, reducer=ee.Reducer.mean(), scale=9000
        )
        hel_val = ee.Feature(reduced.filter(ee.Filter.eq("site", "helsinki")).first()).get("mean")
        sod_val = ee.Feature(reduced.filter(ee.Filter.eq("site", "sodankyla")).first()).get("mean")
        return ee.Feature(None, {"start_year": yr_num, "helsinki_cm": hel_val, "sodankyla_cm": sod_val})

    hist_features = ee.FeatureCollection(years.map(calc_winter_max)).getInfo()["features"]
    hel_hist = [
        (int(f["properties"]["start_year"]), float(f["properties"]["helsinki_cm"]))
        for f in hist_features
        if f["properties"].get("helsinki_cm") is not None
    ]
    sod_hist = [
        (int(f["properties"]["start_year"]), float(f["properties"]["sodankyla_cm"]))
        for f in hist_features
        if f["properties"].get("sodankyla_cm") is not None
    ]
    if not hel_hist or not sod_hist:
        raise ValueError("Failed to extract historical seasonal snow depth series.")

    hel_vals = [v for _, v in hel_hist]
    sod_vals = [v for _, v in sod_hist]
    hel_norm_81_10 = [v for y, v in hel_hist if baseline_start_year <= y <= baseline_end_year]
    sod_norm_81_10 = [v for y, v in sod_hist if baseline_start_year <= y <= baseline_end_year]

    hel_hist_mean_81_10 = sum(hel_norm_81_10) / len(hel_norm_81_10)
    sod_hist_mean_81_10 = sum(sod_norm_81_10) / len(sod_norm_81_10)
    hel_hist_min = min(hel_vals)
    hel_hist_max = max(hel_vals)
    sod_hist_min = min(sod_vals)
    sod_hist_max = max(sod_vals)

    hel_2020 = float(sd_oct_may_2020["helsinki"])
    sod_2020 = float(sd_oct_may_2020["sodankyla"])
    hel_2020_nov_mar = float(sd_nov_mar_2020["helsinki"])
    sod_2020_nov_mar = float(sd_nov_mar_2020["sodankyla"])

    # Rank among all 70 winters (1950/51 - 2019/20):
    # For Helsinki: rank from lowest (1 = least snowy winter on record)
    hel_all_sorted_asc = sorted(hel_vals + [hel_2020])
    hel_lowest_rank = hel_all_sorted_asc.index(hel_2020) + 1
    # For Sodankyla: rank from highest (1 = snowiest winter on record)
    sod_all_sorted_desc = sorted(sod_vals + [sod_2020], reverse=True)
    sod_highest_rank = sod_all_sorted_desc.index(sod_2020) + 1

    hel_anom_pct = ((hel_2020 - hel_hist_mean_81_10) / hel_hist_mean_81_10) * 100.0
    sod_anom_pct = ((sod_2020 - sod_hist_mean_81_10) / sod_hist_mean_81_10) * 100.0

    results = [
        ("finland_nov_mar_temp_anomaly_min", round(anom_min, 2), "degC"),
        ("finland_nov_mar_temp_anomaly_max", round(anom_max, 2), "degC"),
        ("finland_nov_mar_temp_anomaly_p5", round(anom_p5, 2), "degC"),
        ("finland_nov_mar_temp_anomaly_p95", round(anom_p95, 2), "degC"),
        ("finland_nov_mar_temp_anomaly_mean", round(anom_mean, 2), "degC"),
        ("finland_nov_mar_temp_anomaly_range_span", round(anom_span, 2), "degC"),
        ("helsinki_2019_2020_max_snow_depth_nov_mar", round(hel_2020_nov_mar, 2), "cm"),
        ("helsinki_2019_2020_max_snow_depth_seasonal", round(hel_2020, 2), "cm"),
        ("helsinki_1981_2010_mean_max_snow_depth", round(hel_hist_mean_81_10, 2), "cm"),
        ("helsinki_1950_2019_record_min_max_snow_depth", round(hel_hist_min, 2), "cm"),
        ("helsinki_1950_2019_record_max_max_snow_depth", round(hel_hist_max, 2), "cm"),
        ("helsinki_snow_depth_anomaly_vs_1981_2010", round(hel_anom_pct, 2), "percentage"),
        ("helsinki_lowest_snow_rank_1950_2020", hel_lowest_rank, "rank_of_70_winters"),
        ("sodankyla_2019_2020_max_snow_depth_nov_mar", round(sod_2020_nov_mar, 2), "cm"),
        ("sodankyla_2019_2020_max_snow_depth_seasonal", round(sod_2020, 2), "cm"),
        ("sodankyla_1981_2010_mean_max_snow_depth", round(sod_hist_mean_81_10, 2), "cm"),
        ("sodankyla_1950_2019_record_min_max_snow_depth", round(sod_hist_min, 2), "cm"),
        ("sodankyla_1950_2019_record_max_max_snow_depth", round(sod_hist_max, 2), "cm"),
        ("sodankyla_snow_depth_anomaly_vs_1981_2010", round(sod_anom_pct, 2), "percentage"),
        ("sodankyla_highest_snow_rank_1950_2020", sod_highest_rank, "rank_of_70_winters"),
    ]

    xml_blocks = [
        f"<RESULT>\n  <VARIABLE_NAME>{name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        for name, val, units in results
    ]
    result_xml = "\n".join(xml_blocks)

    m = geemap.Map()
    m.centerObject(finland_geom, 5)
    m.addLayer(
        temp_anom_c,
        {"min": 1.0, "max": 6.5, "palette": ["ffffb2", "fecc5c", "fd8d3c", "f03b20", "bd0026"]},
        "Nov 2019 - Mar 2020 Temp Anomaly (degC)",
    )
    m.addLayer(
        max_sd_oct_may_cm.clip(finland_geom),
        {"min": 0, "max": 130, "palette": ["f7fbff", "9ecae1", "3182bd", "08519c"]},
        "2019-2020 Max Snow Depth (cm)",
    )
    m.addLayer(sites_fc, {"color": "black"}, "Helsinki & Sodankyla Buffers")

    return result_xml, m
