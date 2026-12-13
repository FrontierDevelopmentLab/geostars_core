"""Bodele Depression (Chad) 1965-2010 surface wind trends, cubic aeolian drift variability, and Landsat-5 dune metrics."""

import math
import ee
import geemap


def gee_main(
    threshold_wind_ms: float = 6.0,
    era5_scale_m: int = 11132,
    landsat_scale_m: int = 120,
) -> tuple[str, geemap.Map]:
    """Quantify 1965-2010 Bodele wind trends, cubic sand-flux variability, and multi-decadal Landsat-5 dune reflectance."""
    # Chicha / Bodele Depression active barchan (diatomite floor) and transverse sand-sheet corridor, central Sahara, Chad
    aoi_bodele = ee.Geometry.Rectangle([17.8, 16.5, 19.0, 17.4], "EPSG:4326", False)
    aoi_barchan_zone = ee.Geometry.Rectangle([18.15, 16.75, 18.65, 17.05], "EPSG:4326", False)
    aoi_transverse_zone = ee.Geometry.Rectangle([18.45, 17.05, 18.95, 17.35], "EPSG:4326", False)

    # 1. Stream monthly ERA5-Land 10m wind over 1965-2010 (552 monthly images, 1-image-at-a-time O(1) memory reduction)
    era5_col = (
        ee.ImageCollection("ECMWF/ERA5_LAND/MONTHLY_AGGR")
        .filterDate("1965-01-01", "2011-01-01")
        .select(["u_component_of_wind_10m", "v_component_of_wind_10m"])
    )

    def monthly_wind_feat(img: ee.Image) -> ee.Feature:
        wspd = img.select("u_component_of_wind_10m").hypot(
            img.select("v_component_of_wind_10m")
        ).rename("wspd")
        wpower3 = wspd.pow(3).rename("wpower3")
        stats = ee.Image.cat([wspd, wpower3]).reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=aoi_bodele,
            scale=era5_scale_m,
            maxPixels=1e8,
            bestEffort=True,
        )
        return ee.Feature(
            None,
            {
                "year": img.get("year"),
                "month": img.get("month"),
                "wspd": stats.get("wspd"),
                "wpower3": stats.get("wpower3"),
            },
        )

    monthly_fc = ee.FeatureCollection(era5_col.map(monthly_wind_feat))

    # 2. Landsat-5 TM Collection 2 Tier 1 L2 optical surface reflectance over barchan & transverse zones
    # Pre-filter CLOUD_COVER < 10 over hyper-arid Sahara to minimize scene count & memory
    def prep_lt05(img: ee.Image) -> ee.Image:
        qa = img.select("QA_PIXEL")
        clear = (
            qa.bitwiseAnd(1 << 1).eq(0)
            .And(qa.bitwiseAnd(1 << 3).eq(0))
            .And(qa.bitwiseAnd(1 << 4).eq(0))
        )
        sr = (
            img.select(["SR_B1", "SR_B2", "SR_B3", "SR_B4", "SR_B5", "SR_B7"])
            .multiply(0.0000275)
            .add(-0.2)
            .updateMask(clear)
        )
        albedo_proxy = (
            sr.select("SR_B1")
            .add(sr.select("SR_B2"))
            .add(sr.select("SR_B3"))
            .add(sr.select("SR_B4"))
            .add(sr.select("SR_B5"))
            .add(sr.select("SR_B7"))
            .divide(6.0)
            .rename("albedo_proxy")
        )
        sand_ratio = (
            sr.select("SR_B5")
            .subtract(sr.select("SR_B1"))
            .divide(sr.select("SR_B5").add(sr.select("SR_B1")))
            .rename("ndsi_sand_diatomite")
        )
        return ee.Image.cat([albedo_proxy, sand_ratio])

    lt05_early = (
        ee.ImageCollection("LANDSAT/LT05/C02/T1_L2")
        .filterBounds(aoi_bodele)
        .filterDate("1984-01-01", "1989-01-01")
        .filter(ee.Filter.lt("CLOUD_COVER", 10))
        .map(prep_lt05)
    )
    lt05_late = (
        ee.ImageCollection("LANDSAT/LT05/C02/T1_L2")
        .filterBounds(aoi_bodele)
        .filterDate("2006-01-01", "2011-01-01")
        .filter(ee.Filter.lt("CLOUD_COVER", 10))
        .map(prep_lt05)
    )

    early_med = lt05_early.median()
    late_med = lt05_late.median()
    opt_diff = late_med.subtract(early_med).abs()
    opt_stack = ee.Image.cat(
        [
            early_med.select("albedo_proxy").rename("early_alb"),
            late_med.select("albedo_proxy").rename("late_alb"),
            opt_diff.select("albedo_proxy").rename("abs_alb_shift"),
            opt_diff.select("ndsi_sand_diatomite").rename("abs_sand_idx_shift"),
        ]
    )

    barchan_opt = opt_stack.reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=aoi_barchan_zone,
        scale=landsat_scale_m,
        tileScale=4,
        maxPixels=1e8,
        bestEffort=True,
    )
    transverse_opt = opt_stack.reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=aoi_transverse_zone,
        scale=landsat_scale_m,
        tileScale=4,
        maxPixels=1e8,
        bestEffort=True,
    )

    payload = ee.Dictionary(
        {
            "lt05_early_size": lt05_early.size(),
            "lt05_late_size": lt05_late.size(),
            "m_years": monthly_fc.aggregate_array("year"),
            "m_months": monthly_fc.aggregate_array("month"),
            "m_wspd": monthly_fc.aggregate_array("wspd"),
            "m_wpower3": monthly_fc.aggregate_array("wpower3"),
            "barchan_opt": barchan_opt,
            "transverse_opt": transverse_opt,
        }
    ).getInfo()

    if len(payload["m_years"]) == 0:
        raise ValueError("Empty ERA5-Land monthly records for 1965-2010 over Bodele Depression")
    if payload["lt05_early_size"] == 0 or payload["lt05_late_size"] == 0:
        raise ValueError("Empty Landsat-5 early or late collection over Bodele Depression")

    # Group 552 monthly observations into 46 annual & winter-Harmattan (Nov-Mar) records (1965..2010)
    by_year_u: dict[int, list[float]] = {}
    by_year_u3: dict[int, list[float]] = {}
    by_year_hu: dict[int, list[float]] = {}
    by_year_hu3: dict[int, list[float]] = {}

    for y_raw, m_raw, u_raw, u3_raw in zip(
        payload["m_years"], payload["m_months"], payload["m_wspd"], payload["m_wpower3"]
    ):
        yr = int(y_raw)
        mo = int(m_raw)
        u_val = float(u_raw)
        u3_val = float(u3_raw)
        by_year_u.setdefault(yr, []).append(u_val)
        by_year_u3.setdefault(yr, []).append(u3_val)
        if mo in (1, 2, 3, 11, 12):
            by_year_hu.setdefault(yr, []).append(u_val)
            by_year_hu3.setdefault(yr, []).append(u3_val)

    sorted_years = sorted(by_year_u.keys())
    if len(sorted_years) != 46:
        raise ValueError(f"Expected 46 annual records (1965..2010), got {len(sorted_years)}")

    yrs = [float(y) for y in sorted_years]
    wspd = [sum(by_year_u[y]) / len(by_year_u[y]) for y in sorted_years]
    wp3 = [sum(by_year_u3[y]) / len(by_year_u3[y]) for y in sorted_years]
    hwspd = [sum(by_year_hu[y]) / len(by_year_hu[y]) for y in sorted_years]
    hwp3 = [sum(by_year_hu3[y]) / len(by_year_hu3[y]) for y in sorted_years]

    def ols_trend(xs: list[float], ys: list[float]) -> tuple[float, float, float, float]:
        mx = sum(xs) / len(xs)
        my = sum(ys) / len(ys)
        sxx = sum((x - mx) ** 2 for x in xs)
        sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
        slope = sxy / sxx
        resid_ss = sum((y - (my + slope * (x - mx))) ** 2 for x, y in zip(xs, ys))
        se_slope = math.sqrt((resid_ss / (len(xs) - 2)) / sxx)
        std_y = math.sqrt(sum((y - my) ** 2 for y in ys) / (len(ys) - 1))
        return my, std_y, slope, se_slope

    mean_u, std_u, slope_u, se_u = ols_trend(yrs, wspd)
    mean_u3, std_u3, slope_u3, _ = ols_trend(yrs, wp3)
    mean_hu, std_hu, slope_hu, se_hu = ols_trend(yrs, hwspd)
    mean_hu3, std_hu3, _, _ = ols_trend(yrs, hwp3)

    cv_u_pct = (std_u / mean_u) * 100.0
    cv_u3_pct = (std_u3 / mean_u3) * 100.0
    cv_hu3_pct = (std_hu3 / mean_hu3) * 100.0

    p1_u3 = sum(wp3[i] for i, y in enumerate(yrs) if 1965 <= y <= 1984) / 20.0
    p2_u3 = sum(wp3[i] for i, y in enumerate(yrs) if 1985 <= y <= 1999) / 15.0
    p3_u3 = sum(wp3[i] for i, y in enumerate(yrs) if 2000 <= y <= 2010) / 11.0
    subperiod_u3_range_pct = ((max(p1_u3, p2_u3, p3_u3) - min(p1_u3, p2_u3, p3_u3)) / mean_u3) * 100.0

    abs_trend_upper_95_ms_yr = abs(slope_u) + 1.96 * se_u
    abs_trend_upper_95_pct_yr = (abs_trend_upper_95_ms_yr / mean_u) * 100.0
    slope_u_pct_yr = (slope_u / mean_u) * 100.0
    slope_u3_pct_yr = (slope_u3 / mean_u3) * 100.0
    bagnold_implied_wind_trend_pct_yr = abs(slope_u3_pct_yr) / 3.0

    b_opt = payload["barchan_opt"]
    t_opt = payload["transverse_opt"]
    if b_opt.get("early_alb") is None or t_opt.get("early_alb") is None:
        raise ValueError(f"Missing Landsat-5 optical stats over Bodele zones: {b_opt} / {t_opt}")

    outputs = [
        ("bodele_mean_10m_wind_speed_1965_2010", round(mean_u, 4), "m/s"),
        ("bodele_harmattan_mean_10m_wind_speed_1965_2010", round(mean_hu, 4), "m/s"),
        ("bodele_annual_wind_speed_interannual_cv_1965_2010", round(cv_u_pct, 2), "percentage"),
        ("bodele_cubic_wind_drift_power_interannual_cv_1965_2010", round(cv_u3_pct, 2), "percentage"),
        ("bodele_harmattan_cubic_drift_power_interannual_cv_1965_2010", round(cv_hu3_pct, 2), "percentage"),
        ("bodele_multidecadal_subperiod_drift_power_variation", round(subperiod_u3_range_pct, 2), "percentage"),
        ("bodele_ols_wind_speed_trend_1965_2010", round(slope_u, 5), "m/s/yr"),
        ("bodele_ols_wind_speed_trend_pct_1965_2010", round(slope_u_pct_yr, 4), "percentage/yr"),
        ("bodele_wind_speed_trend_95pct_upper_bound_abs", round(abs_trend_upper_95_ms_yr, 5), "m/s/yr"),
        ("bodele_wind_speed_trend_95pct_upper_bound_pct_yr", round(abs_trend_upper_95_pct_yr, 4), "percentage/yr"),
        ("bodele_cubic_drift_power_trend_pct_1965_2010", round(slope_u3_pct_yr, 4), "percentage/yr"),
        ("bagnold_cubic_implied_wind_trend_bound_pct_yr", round(bagnold_implied_wind_trend_pct_yr, 4), "percentage/yr"),
        ("landsat5_barchan_zone_mean_albedo_1984_1988", round(b_opt["early_alb"], 4), "dimensionless"),
        ("landsat5_barchan_zone_abs_albedo_shift_to_2006_2010", round(b_opt["abs_alb_shift"], 4), "dimensionless"),
        ("landsat5_transverse_zone_mean_albedo_1984_1988", round(t_opt["early_alb"], 4), "dimensionless"),
        ("landsat5_transverse_zone_abs_albedo_shift_to_2006_2010", round(t_opt["abs_alb_shift"], 4), "dimensionless"),
    ]

    xml_blocks = []
    for var_name, val, units in outputs:
        xml_blocks.append(
            f"<RESULT>\n  <VARIABLE_NAME>{var_name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        )
    result_xml = "\n".join(xml_blocks)

    m = geemap.Map()
    m.setCenter(18.4, 16.95, 9)
    m.addLayer(
        late_med.select("albedo_proxy").clip(aoi_bodele),
        {"min": 0.20, "max": 0.60, "palette": ["2b2b2b", "8c6d46", "d9b382", "f7f4eb"]},
        "Landsat-5 Broadband Reflectance (2006-2010)",
    )

    return result_xml, m
