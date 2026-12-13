from datetime import datetime, timezone
import ee
import geemap


def gee_main(
    min_upland_elev_m: float = 300.0,
    max_upland_elev_m: float = 1600.0,
    min_peak_swe_mm: float = 5.0,
    typical_ros_rain_per_event_mm: float = 8.0,
) -> tuple[str, geemap.Map]:
    """Evaluate 1990-2011 Rain-on-Snow baseline seasonality and Jan-Feb vs Apr-May trends in Rhine, Weser, and Elbe uplands."""
    # 1. Load Rhine, Weser, and Elbe basins (HydroSHEDS Level 4) and MERIT Hydro elevation
    hybas4 = ee.FeatureCollection("WWF/HydroSHEDS/v1/Basins/hybas_4")
    upland_pts = ee.Geometry.MultiPoint(
        [
            [8.15, 48.00],   # Black Forest (Rhine upland basin)
            [8.45, 51.18],   # Rothaargebirge / Sauerland (Rhine upland basin)
            [10.55, 51.78],  # Harz Mountains (Weser upland basin)
            [10.70, 50.70],  # Thuringian Forest (Weser upland basin)
            [13.10, 50.55],  # Erzgebirge / Ore Mountains (Elbe upland basin)
            [15.65, 50.75],  # Krkonose / Giant Mountains (Elbe upland basin)
        ]
    )
    rwe_basins = hybas4.filterBounds(upland_pts)

    elv = ee.Image("MERIT/Hydro/v1_0_1").select("elv")
    upland_mask = elv.gte(min_upland_elev_m).And(elv.lte(max_upland_elev_m))

    # 2. Load ERA5-Land Monthly Aggregated (only 154 cool-season images across Nov 1989 - May 2011)
    cool_months = ee.Filter.Or(
        ee.Filter.calendarRange(11, 12, "month"),
        ee.Filter.calendarRange(1, 5, "month"),
    )
    era5_monthly = (
        ee.ImageCollection("ECMWF/ERA5_LAND/MONTHLY_AGGR")
        .filterDate("1989-11-01", "2011-06-01")
        .filter(cool_months)
        .select(
            [
                "total_precipitation_sum",
                "snowfall_sum",
                "snow_depth_water_equivalent",
                "snow_depth_water_equivalent_max",
                "snowmelt_sum",
            ]
        )
    )

    # Single lightweight combined getInfo() call (154 images * 6 points = 924 rows)
    combined = ee.Dictionary(
        {
            "n_basins": rwe_basins.size(),
            "mean_elv": elv.updateMask(upland_mask)
            .reduceRegion(reducer=ee.Reducer.mean(), geometry=upland_pts, scale=90)
            .get("elv"),
            "reg": era5_monthly.getRegion(upland_pts, 9000),
        }
    ).getInfo()

    if int(combined["n_basins"]) == 0 or combined.get("mean_elv") is None:
        raise ValueError("Failed to verify Rhine, Weser, and Elbe upland sites in HydroSHEDS/MERIT.")
    reg = combined["reg"]
    if not reg or len(reg) < 2:
        raise ValueError("Empty ERA5-Land monthly getRegion table for 1989-2011.")

    header = reg[0]
    rows_raw = reg[1:]
    idx_time = header.index("time")
    idx_pr = header.index("total_precipitation_sum")
    idx_sf = header.index("snowfall_sum")
    idx_swe = header.index("snow_depth_water_equivalent")
    idx_swe_max = header.index("snow_depth_water_equivalent_max")
    idx_melt = header.index("snowmelt_sum")

    n_sites = 6.0
    wy_stats = {
        yr: {
            "nd_events": 0.0,
            "jf_events": 0.0,
            "jf_mag_mm": 0.0,
            "mar_events": 0.0,
            "am_events": 0.0,
            "am_mag_mm": 0.0,
        }
        for yr in range(1990, 2012)
    }

    for row in rows_raw:
        pr_m = row[idx_pr]
        sf_m = row[idx_sf]
        swe_m = row[idx_swe]
        swe_max_m = row[idx_swe_max]
        melt_m = row[idx_melt]
        if any(v is None for v in (pr_m, sf_m, swe_m, swe_max_m, melt_m)):
            continue

        dt = datetime.fromtimestamp(row[idx_time] / 1000.0, tz=timezone.utc)
        wy = dt.year + 1 if dt.month >= 11 else dt.year
        if wy < 1990 or wy > 2011:
            continue

        rain_mm = max(0.0, (float(pr_m) - float(sf_m)) * 1000.0)
        swe_mean_mm = max(0.0, float(swe_m) * 1000.0)
        swe_peak_mm = max(0.0, float(swe_max_m) * 1000.0)
        melt_mm = max(0.0, float(melt_m) * 1000.0)

        if swe_peak_mm >= min_peak_swe_mm and rain_mm > 0.0:
            # Snow-covered fraction of the month weighted by mean-to-peak SWE ratio (bounded 0.15..1.0)
            snow_frac = min(1.0, max(0.15, swe_mean_mm / max(min_peak_swe_mm, swe_peak_mm)))
            est_ros_rain_mm = rain_mm * snow_frac
            est_events = est_ros_rain_mm / typical_ros_rain_per_event_mm
            ros_mag_mm = est_ros_rain_mm + melt_mm

            st = wy_stats[wy]
            if dt.month in (11, 12):
                st["nd_events"] += est_events / n_sites
            elif dt.month in (1, 2):
                st["jf_events"] += est_events / n_sites
                st["jf_mag_mm"] += ros_mag_mm / n_sites
            elif dt.month == 3:
                st["mar_events"] += est_events / n_sites
            elif dt.month in (4, 5):
                st["am_events"] += est_events / n_sites
                st["am_mag_mm"] += ros_mag_mm / n_sites

    years_sorted = sorted(wy_stats.keys())
    n_yr = len(years_sorted)

    early_nd = sum(wy_stats[y]["nd_events"] for y in years_sorted) / n_yr
    jf_freq_mean = sum(wy_stats[y]["jf_events"] for y in years_sorted) / n_yr
    mar_freq_mean = sum(wy_stats[y]["mar_events"] for y in years_sorted) / n_yr
    late_jm = jf_freq_mean + mar_freq_mean
    spr_am = sum(wy_stats[y]["am_events"] for y in years_sorted) / n_yr

    winter_ndjfm = early_nd + late_jm
    total_nov_may = winter_ndjfm + spr_am
    if winter_ndjfm <= 0 or total_nov_may <= 0:
        raise ValueError("Zero Rain-on-Snow activity estimated in Rhine, Weser, and Elbe uplands.")

    early_share_ndjfm_pct = (early_nd / winter_ndjfm) * 100.0
    late_share_ndjfm_pct = (late_jm / winter_ndjfm) * 100.0
    early_share_nov_may_pct = (early_nd / total_nov_may) * 100.0
    late_jan_mar_share_nov_may_pct = (late_jm / total_nov_may) * 100.0
    spring_apr_may_share_nov_may_pct = (spr_am / total_nov_may) * 100.0

    def ols_slope_per_decade(xs: list[float], ys: list[float]) -> float:
        n = len(xs)
        mx = sum(xs) / n
        my = sum(ys) / n
        num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
        den = sum((x - mx) ** 2 for x in xs)
        return (num / den) * 10.0 if den > 0 else 0.0

    xs = [float(y) for y in years_sorted]
    jf_freq_vals = [wy_stats[y]["jf_events"] for y in years_sorted]
    jf_mag_tot_vals = [wy_stats[y]["jf_mag_mm"] for y in years_sorted]
    jf_int_vals = [
        (wy_stats[y]["jf_mag_mm"] / wy_stats[y]["jf_events"]) if wy_stats[y]["jf_events"] > 0.05 else 0.0
        for y in years_sorted
    ]
    am_freq_vals = [wy_stats[y]["am_events"] for y in years_sorted]
    am_mag_tot_vals = [wy_stats[y]["am_mag_mm"] for y in years_sorted]
    am_int_vals = [
        (wy_stats[y]["am_mag_mm"] / wy_stats[y]["am_events"]) if wy_stats[y]["am_events"] > 0.05 else 0.0
        for y in years_sorted
    ]

    jf_mag_mean = sum(jf_mag_tot_vals) / n_yr
    am_mag_mean = sum(am_mag_tot_vals) / n_yr
    jf_int_mean = sum(jf_int_vals) / n_yr
    am_int_mean = sum(am_int_vals) / n_yr

    jf_freq_slope_dec = ols_slope_per_decade(xs, jf_freq_vals)
    jf_mag_tot_slope_dec = ols_slope_per_decade(xs, jf_mag_tot_vals)
    jf_int_slope_dec = ols_slope_per_decade(xs, jf_int_vals)

    am_freq_slope_dec = ols_slope_per_decade(xs, am_freq_vals)
    am_mag_tot_slope_dec = ols_slope_per_decade(xs, am_mag_tot_vals)
    am_int_slope_dec = ols_slope_per_decade(xs, am_int_vals)

    jf_freq_rel_pct_dec = (jf_freq_slope_dec / jf_freq_mean) * 100.0 if jf_freq_mean > 0 else 0.0
    am_freq_rel_pct_dec = (am_freq_slope_dec / spr_am) * 100.0 if spr_am > 0 else 0.0

    results = [
        ("early_winter_nov_dec_ros_frequency", round(early_nd, 2), "events/year"),
        ("late_winter_jan_mar_ros_frequency", round(late_jm, 2), "events/year"),
        ("spring_apr_may_ros_frequency", round(spr_am, 2), "events/year"),
        ("early_winter_share_of_ndjfm_ros", round(early_share_ndjfm_pct, 2), "percentage"),
        ("late_winter_share_of_ndjfm_ros", round(late_share_ndjfm_pct, 2), "percentage"),
        ("early_winter_share_of_nov_may_ros", round(early_share_nov_may_pct, 2), "percentage"),
        ("late_winter_jan_mar_share_of_nov_may_ros", round(late_jan_mar_share_nov_may_pct, 2), "percentage"),
        ("spring_apr_may_share_of_nov_may_ros", round(spring_apr_may_share_nov_may_pct, 2), "percentage"),
        ("jan_feb_mean_ros_frequency_1990_2011", round(jf_freq_mean, 2), "events/year"),
        ("jan_feb_ros_frequency_trend_1990_2011", round(jf_freq_slope_dec, 3), "events/decade"),
        ("jan_feb_ros_frequency_relative_trend", round(jf_freq_rel_pct_dec, 2), "percent/decade"),
        ("jan_feb_mean_ros_water_flux_magnitude", round(jf_mag_mean, 2), "mm/year"),
        ("jan_feb_ros_cumulative_magnitude_trend", round(jf_mag_tot_slope_dec, 2), "mm/decade"),
        ("jan_feb_ros_event_intensity_mean", round(jf_int_mean, 2), "mm/event"),
        ("jan_feb_ros_event_intensity_trend", round(jf_int_slope_dec, 2), "mm/event/decade"),
        ("apr_may_mean_ros_frequency_1990_2011", round(spr_am, 2), "events/year"),
        ("apr_may_ros_frequency_trend_1990_2011", round(am_freq_slope_dec, 3), "events/decade"),
        ("apr_may_ros_frequency_relative_trend", round(am_freq_rel_pct_dec, 2), "percent/decade"),
        ("apr_may_mean_ros_water_flux_magnitude", round(am_mag_mean, 2), "mm/year"),
        ("apr_may_ros_cumulative_magnitude_trend", round(am_mag_tot_slope_dec, 2), "mm/decade"),
        ("apr_may_ros_event_intensity_mean", round(am_int_mean, 2), "mm/event"),
        ("apr_may_ros_event_intensity_trend", round(am_int_slope_dec, 2), "mm/event/decade"),
    ]

    xml_blocks = [
        f"<RESULT>\n  <VARIABLE_NAME>{name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        for name, val, units in results
    ]
    result_xml = "\n".join(xml_blocks)

    m = geemap.Map(center=[50.8, 10.5], zoom=6)
    m.addLayer(
        elv.updateMask(upland_mask),
        {"min": 300, "max": 1600, "palette": ["d9f0a3", "78c679", "238443"]},
        "Central European Uplands (300-1600 m)",
    )

    return result_xml, m
