import math
import ee
import geemap


def _pettitt_test(values: list[float], years: list[int]) -> tuple[int, float, float]:
    """Non-parametric Pettitt single change-point test returning (break_year, K_stat, p_value)."""
    n = len(values)
    best_idx = 0
    best_abs_u = -1.0
    best_u = 0.0
    for t in range(n - 1):
        u_t = 0.0
        for i in range(t + 1):
            xi = values[i]
            for j in range(t + 1, n):
                xj = values[j]
                if xi > xj:
                    u_t += 1.0
                elif xi < xj:
                    u_t -= 1.0
        if abs(u_t) > best_abs_u:
            best_abs_u = abs(u_t)
            best_u = u_t
            best_idx = t
    p_val = min(1.0, 2.0 * math.exp((-6.0 * (best_abs_u ** 2)) / (n ** 3 + n ** 2)))
    return years[best_idx], best_u, p_val


def _two_breakpoints_sse(values: list[float], years: list[int], min_seg: int = 7) -> tuple[int, int]:
    """Find optimal 2 structural breakpoints minimizing piecewise constant residual sum of squares."""
    n = len(values)

    def seg_sse(a: int, b: int) -> float:
        seg = values[a:b]
        mu = sum(seg) / len(seg)
        return sum((v - mu) ** 2 for v in seg)

    best_sse = float("inf")
    bp1, bp2 = years[min_seg], years[2 * min_seg]
    for i in range(min_seg, n - 2 * min_seg + 1):
        sse1 = seg_sse(0, i)
        for j in range(i + min_seg, n - min_seg + 1):
            total = sse1 + seg_sse(i, j) + seg_sse(j, n)
            if total < best_sse:
                best_sse = total
                bp1 = years[i]
                bp2 = years[j]
    return bp1, bp2


def _ols_slope_per_decade(values: list[float], years: list[int]) -> float:
    n = len(values)
    mx = sum(years) / n
    my = sum(values) / n
    num = sum((years[i] - mx) * (values[i] - my) for i in range(n))
    den = sum((years[i] - mx) ** 2 for i in range(n))
    return 10.0 * (num / den)


def gee_main(
    start_year: int = 1960,
    end_year: int = 2012,
    ffwi_extreme_threshold: float = 20.0,
) -> tuple[str, geemap.Map]:
    """Quantify 1960-2012 multi-decadal shift and structural breakpoints in Southern European summer fire danger and European temperature warming up to 2002-2011."""
    euro_box = ee.Geometry.Rectangle([-11.0, 35.0, 40.0, 71.5])
    south_euro_box = ee.Geometry.Rectangle([-10.0, 35.5, 29.0, 45.0])

    non_euro = [
        "Morocco",
        "Algeria",
        "Tunisia",
        "Libya",
        "Egypt",
        "Syrian Arab Republic",
        "Lebanon",
        "Israel",
        "Jordan",
        "Iraq",
        "Turkey",
    ]
    gaul = ee.FeatureCollection("FAO/GAUL_SIMPLIFIED_500m/2015/level0")
    euro_land = (
        gaul.filterBounds(euro_box)
        .filter(ee.Filter.inList("ADM0_NAME", non_euro).Not())
        .geometry()
        .intersection(euro_box, 2000)
        .simplify(5000)
    )

    south_euro_countries = [
        "Portugal",
        "Spain",
        "France",
        "Italy",
        "Slovenia",
        "Croatia",
        "Bosnia and Herzegovina",
        "Montenegro",
        "Albania",
        "Greece",
        "Bulgaria",
        "Serbia",
        "The former Yugoslav Republic of Macedonia",
    ]
    south_euro_land = (
        gaul.filter(ee.Filter.inList("ADM0_NAME", south_euro_countries))
        .geometry()
        .intersection(south_euro_box, 2000)
        .simplify(5000)
    )

    # 1. Observed European land surface temperature increases up to 2002-2011 (1 single aggregation)
    era5_monthly = ee.ImageCollection("ECMWF/ERA5_LAND/MONTHLY_AGGR").select("temperature_2m")

    def period_temp_band(d0: str, d1: str, jja_only: bool, name: str) -> ee.Image:
        col = era5_monthly.filterDate(d0, d1)
        if jja_only:
            col = col.filter(ee.Filter.calendarRange(6, 8, "month"))
        return col.mean().subtract(273.15).rename(name).toFloat()

    eu_temp_stack = ee.Image.cat(
        [
            period_temp_band("1950-02-01", "1960-01-01", False, "eu_ann_1950_1959"),
            period_temp_band("1960-01-01", "1970-01-01", False, "eu_ann_1960_1969"),
            period_temp_band("1961-01-01", "1991-01-01", False, "eu_ann_1961_1990"),
            period_temp_band("2002-01-01", "2012-01-01", False, "eu_ann_2002_2011"),
            period_temp_band("1960-01-01", "1970-01-01", True, "eu_jja_1960_1969"),
            period_temp_band("1961-01-01", "1991-01-01", True, "eu_jja_1961_1990"),
            period_temp_band("2002-01-01", "2012-01-01", True, "eu_jja_2002_2011"),
        ]
    )
    eu_temp = eu_temp_stack.reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=euro_land,
        scale=27830,
        maxPixels=1e9,
        bestEffort=True,
        tileScale=4,
    ).getInfo()
    if eu_temp is None or eu_temp.get("eu_ann_2002_2011") is None:
        raise ValueError("Failed to compute European ERA5-Land temperature context.")

    seu_temp_stack = ee.Image.cat(
        [
            period_temp_band("1960-01-01", "1970-01-01", True, "seu_jja_1960_1969"),
            period_temp_band("2002-01-01", "2012-01-01", True, "seu_jja_2002_2011"),
        ]
    )
    seu_temp = seu_temp_stack.reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=south_euro_land,
        scale=27830,
        maxPixels=1e9,
        bestEffort=True,
        tileScale=4,
    ).getInfo()
    if seu_temp is None or seu_temp.get("seu_jja_2002_2011") is None:
        raise ValueError("Failed to compute Southern Europe summer temperature context.")

    # 2. Annual summer (JJA, 1960-2012) extreme fire danger across Southern Europe
    def daily_fire_danger(img: ee.Image) -> ee.Image:
        tmax_c = img.select("temperature_2m_max").subtract(273.15)
        td_c = img.select("dewpoint_temperature_2m").subtract(273.15)

        es = tmax_c.multiply(17.27).divide(tmax_c.add(237.3)).exp().multiply(0.6108)
        ea = td_c.multiply(17.27).divide(td_c.add(237.3)).exp().multiply(0.6108)
        h = ea.divide(es).multiply(100.0).clamp(1.0, 100.0)
        vpd_max = es.subtract(ea).max(0.0)

        tf = tmax_c.multiply(1.8).add(32.0)
        emc_low = h.multiply(0.281073).add(0.03229).subtract(h.multiply(tf).multiply(0.000578))
        emc_mid = h.multiply(0.160107).add(2.22749).subtract(tf.multiply(0.01478))
        emc_high = (
            h.pow(2)
            .multiply(0.005565)
            .add(21.0606)
            .subtract(h.multiply(tf).multiply(0.00035))
            .subtract(h.multiply(0.483199))
        )
        emc = emc_mid.where(h.lt(10.0), emc_low).where(h.gt(50.0), emc_high).max(0.0)
        m_ratio = emc.divide(30.0)
        eta = (
            ee.Image.constant(1.0)
            .subtract(m_ratio.multiply(2.0))
            .add(m_ratio.pow(2).multiply(1.5))
            .subtract(m_ratio.pow(3).multiply(0.5))
            .max(0.0)
        )

        u_peak = img.select("u_component_of_wind_10m_min").abs().max(
            img.select("u_component_of_wind_10m_max").abs()
        )
        v_peak = img.select("v_component_of_wind_10m_min").abs().max(
            img.select("v_component_of_wind_10m_max").abs()
        )
        ws_mph = u_peak.hypot(v_peak).multiply(2.23694)
        ffwi = eta.multiply(ws_mph.pow(2).add(1.0).sqrt()).divide(0.3002).clamp(0.0, 100.0)

        ext_ffwi_day = ffwi.gte(ffwi_extreme_threshold).toFloat()
        hot_dry_day = tmax_c.gte(30.0).And(h.lte(30.0)).toFloat()

        return (
            ffwi.rename("ffwi")
            .addBands(ext_ffwi_day.rename("ext_days"))
            .addBands(hot_dry_day.rename("hot_dry_days"))
            .addBands(vpd_max.rename("vpd_kpa"))
        )

    def make_summer_bands(y: int) -> ee.Image:
        summer_col = (
            ee.ImageCollection("ECMWF/ERA5_LAND/DAILY_AGGR")
            .filterDate(f"{y}-06-01", f"{y}-09-01")
            .map(daily_fire_danger)
        )
        p90_ffwi = summer_col.select("ffwi").reduce(ee.Reducer.percentile([90])).rename(f"p90_{y}")
        vpd_mean = summer_col.select("vpd_kpa").mean().rename(f"vpd_{y}")
        sums = summer_col.select(["ext_days", "hot_dry_days"]).sum().rename([f"ext_{y}", f"hd_{y}"])
        return p90_ffwi.toFloat().addBands(vpd_mean.toFloat()).addBands(sums.toFloat())

    # Stack multi-year bands and execute ONE single reduceRegion aggregation per chunk
    all_years = list(range(start_year, end_year + 1))
    chunks = [all_years[0:18], all_years[18:36], all_years[36:]]
    merged_dict = {}
    for chunk in chunks:
        chunk_stack = ee.Image.cat([make_summer_bands(y) for y in chunk])
        chunk_res = chunk_stack.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=south_euro_land,
            scale=27830,
            maxPixels=1e9,
            bestEffort=True,
            tileScale=8,
        ).getInfo()
        if chunk_res is None:
            raise ValueError(f"Failed to compute summer fire danger chunk {chunk[0]}-{chunk[-1]}.")
        merged_dict.update(chunk_res)

    years = all_years
    p90_series = [float(merged_dict[f"p90_{y}"]) for y in years]
    ext_days_series = [float(merged_dict[f"ext_{y}"]) for y in years]
    hot_dry_series = [float(merged_dict[f"hd_{y}"]) for y in years]
    vpd_series = [float(merged_dict[f"vpd_{y}"]) for y in years]

    # Pettitt primary breakpoint & 2-breakpoint structural regime shifts
    pettitt_yr_p90, _, pettitt_p_p90 = _pettitt_test(p90_series, years)
    pettitt_yr_days, _, pettitt_p_days = _pettitt_test(ext_days_series, years)
    bp1_p90, bp2_p90 = _two_breakpoints_sse(p90_series, years, min_seg=7)
    bp1_days, bp2_days = _two_breakpoints_sse(ext_days_series, years, min_seg=7)

    split_idx = years.index(pettitt_yr_p90) + 1
    pre_p90 = sum(p90_series[:split_idx]) / split_idx
    post_p90 = sum(p90_series[split_idx:]) / (len(p90_series) - split_idx)
    pre_days = sum(ext_days_series[:split_idx]) / split_idx
    post_days = sum(ext_days_series[split_idx:]) / (len(ext_days_series) - split_idx)

    def dec_mean(series: list[float], y0: int, y1: int) -> float:
        vals = [series[i] for i, y in enumerate(years) if y0 <= y <= y1]
        return sum(vals) / len(vals)

    p90_1960s = dec_mean(p90_series, 1960, 1969)
    p90_2002_2011 = dec_mean(p90_series, 2002, 2011)
    p90_2003_2012 = dec_mean(p90_series, 2003, 2012)

    days_1960s = dec_mean(ext_days_series, 1960, 1969)
    days_2002_2011 = dec_mean(ext_days_series, 2002, 2011)
    days_2003_2012 = dec_mean(ext_days_series, 2003, 2012)

    hd_1960s = dec_mean(hot_dry_series, 1960, 1969)
    hd_2003_2012 = dec_mean(hot_dry_series, 2003, 2012)

    vpd_1960s = dec_mean(vpd_series, 1960, 1969)
    vpd_2003_2012 = dec_mean(vpd_series, 2003, 2012)

    eu_warm_vs_1950s = float(eu_temp["eu_ann_2002_2011"]) - float(eu_temp["eu_ann_1950_1959"])
    eu_warm_vs_1960s = float(eu_temp["eu_ann_2002_2011"]) - float(eu_temp["eu_ann_1960_1969"])
    eu_warm_vs_1961_1990 = float(eu_temp["eu_ann_2002_2011"]) - float(eu_temp["eu_ann_1961_1990"])
    eu_jja_warm_vs_1960s = float(eu_temp["eu_jja_2002_2011"]) - float(eu_temp["eu_jja_1960_1969"])
    seu_jja_warm_vs_1960s = float(seu_temp["seu_jja_2002_2011"]) - float(seu_temp["seu_jja_1960_1969"])

    results = [
        ("pettitt_primary_breakpoint_year_extreme_ffwi", pettitt_yr_p90, "year"),
        ("pettitt_primary_breakpoint_pvalue_extreme_ffwi", round(pettitt_p_p90, 6), "dimensionless"),
        ("pettitt_primary_breakpoint_year_extreme_days", pettitt_yr_days, "year"),
        ("pettitt_primary_breakpoint_pvalue_extreme_days", round(pettitt_p_days, 6), "dimensionless"),
        ("piecewise_structural_breakpoint_1_year", bp1_p90, "year"),
        ("piecewise_structural_breakpoint_2_year", bp2_p90, "year"),
        ("piecewise_extreme_days_breakpoint_1_year", bp1_days, "year"),
        ("piecewise_extreme_days_breakpoint_2_year", bp2_days, "year"),
        ("pre_breakpoint_summer_p90_ffwi", round(pre_p90, 2), "index"),
        ("post_breakpoint_summer_p90_ffwi", round(post_p90, 2), "index"),
        ("regime_shift_summer_p90_ffwi_increase", round(100.0 * (post_p90 - pre_p90) / pre_p90, 2), "percentage"),
        ("pre_breakpoint_extreme_fire_danger_days", round(pre_days, 2), "days"),
        ("post_breakpoint_extreme_fire_danger_days", round(post_days, 2), "days"),
        ("regime_shift_extreme_fire_danger_days_increase", round(100.0 * (post_days - pre_days) / pre_days, 2), "percentage"),
        ("summer_p90_ffwi_1960_1969", round(p90_1960s, 2), "index"),
        ("summer_p90_ffwi_2002_2011", round(p90_2002_2011, 2), "index"),
        ("summer_p90_ffwi_2003_2012", round(p90_2003_2012, 2), "index"),
        ("summer_p90_ffwi_trend_1960_2012", round(_ols_slope_per_decade(p90_series, years), 3), "index/decade"),
        ("extreme_fire_danger_days_1960_1969", round(days_1960s, 2), "days"),
        ("extreme_fire_danger_days_2002_2011", round(days_2002_2011, 2), "days"),
        ("extreme_fire_danger_days_2003_2012", round(days_2003_2012, 2), "days"),
        ("extreme_fire_danger_days_trend_1960_2012", round(_ols_slope_per_decade(ext_days_series, years), 3), "days/decade"),
        ("hot_dry_30c_30rh_days_1960_1969", round(hd_1960s, 2), "days"),
        ("hot_dry_30c_30rh_days_2003_2012", round(hd_2003_2012, 2), "days"),
        ("summer_peak_vpd_1960_1969", round(vpd_1960s, 3), "kPa"),
        ("summer_peak_vpd_2003_2012", round(vpd_2003_2012, 3), "kPa"),
        ("european_land_temp_2002_2011_annual_mean", round(float(eu_temp["eu_ann_2002_2011"]), 2), "degC"),
        ("european_land_temp_increase_2002_2011_vs_1950_1959", round(eu_warm_vs_1950s, 2), "degC"),
        ("european_land_temp_increase_2002_2011_vs_1960_1969", round(eu_warm_vs_1960s, 2), "degC"),
        ("european_land_temp_increase_2002_2011_vs_1961_1990", round(eu_warm_vs_1961_1990, 2), "degC"),
        ("european_summer_temp_increase_2002_2011_vs_1960_1969", round(eu_jja_warm_vs_1960s, 2), "degC"),
        ("southern_europe_summer_temp_increase_2002_2011_vs_1960_1969", round(seu_jja_warm_vs_1960s, 2), "degC"),
    ]

    result_xml = "\n".join(
        f"<RESULT>\n  <VARIABLE_NAME>{name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        for name, val, units in results
    )

    m = geemap.Map(center=[40.5, 12.0], zoom=4)
    m.addLayer(euro_land, {"color": "737373"}, "European Land")
    m.addLayer(south_euro_land, {"color": "d7301f"}, "Southern Europe Fire Danger Domain")
    return result_xml, m
