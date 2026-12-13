import ee
import geemap


def _ols_slope_per_year(pairs: list[tuple[float, float]]) -> float:
    """Ordinary least-squares linear trend (units per year)."""
    n = len(pairs)
    if n < 2:
        raise ValueError("Insufficient observations for trend calculation.")
    mx = sum(x for x, _ in pairs) / n
    my = sum(y for _, y in pairs) / n
    num = sum((x - mx) * (y - my) for x, y in pairs)
    den = sum((x - mx) ** 2 for x, _ in pairs)
    if den == 0.0:
        raise ValueError("Zero variance in decimal year axis.")
    return num / den


def gee_main(
    baseline_start: str = "2003-01-01",
    baseline_end: str = "2024-01-01",
    extended_end: str = "2024-10-01",
    drought_z_threshold: float = -1.0,
    east_kenya_lon: float = 38.0,
) -> tuple[str, geemap.Map]:
    """Quantify 2003-2023 TWS drought area evolution in Tanzania & Kenya and East Kenya's 2019-2023 drought metrics."""
    # 1. Country geometries from USDOS/LSIB_SIMPLE/2017
    lsib = ee.FeatureCollection("USDOS/LSIB_SIMPLE/2017")
    tanzania_geom = lsib.filter(ee.Filter.eq("country_na", "Tanzania")).geometry()
    kenya_geom = lsib.filter(ee.Filter.eq("country_na", "Kenya")).geometry()
    east_kenya_box = ee.Geometry.Rectangle([east_kenya_lon, -5.0, 42.5, 5.5], None, False)
    east_kenya_geom = kenya_geom.intersection(east_kenya_box, ee.ErrorMargin(1000))
    study_region = tanzania_geom.union(kenya_geom, ee.ErrorMargin(1000))

    # 2. GRACE & GRACE-FO CRI-filtered monthly LWE thickness (cm -> mm via * 10.0)
    grace_full = (
        ee.ImageCollection("NASA/GRACE/MASS_GRIDS_V04/MASCON_CRI")
        .filterDate(baseline_start, extended_end)
        .select("lwe_thickness")
    )

    def to_mm(img: ee.Image) -> ee.Image:
        dt = ee.Date(img.get("system:time_start"))
        return (
            img.multiply(10.0)
            .rename("tws_mm")
            .set("system:time_start", img.get("system:time_start"))
            .set("year", dt.get("year"))
            .set("month", dt.get("month"))
            .set("dec_yr", dt.get("year").add(dt.getFraction("year")))
        )

    grace_mm_full = grace_full.map(to_mm)
    grace_mm_2003_2023 = grace_mm_full.filterDate(baseline_start, baseline_end)

    # 3. 2003-2023 calendar-month climatology (mean and stdDev per month 1..12)
    months_ee = ee.List.sequence(1, 12)

    def build_month_clim(m):
        m_col = grace_mm_2003_2023.filter(ee.Filter.eq("month", m))
        m_mean = m_col.mean().rename("clim_mean")
        m_std = m_col.reduce(ee.Reducer.stdDev()).rename("clim_std")
        return m_mean.addBands(m_std).set("month", m)

    clim_ic = ee.ImageCollection.fromImages(months_ee.map(build_month_clim))

    # 4. Compute deseasonalized water storage anomaly (DSA, mm) and standardized drought mask per month
    pixel_area = ee.Image.pixelArea().rename("area_m2")

    def analyze_month(img: ee.Image) -> ee.Feature:
        m = img.get("month")
        clim = ee.Image(clim_ic.filter(ee.Filter.eq("month", m)).first())
        dsa_mm = img.select("tws_mm").subtract(clim.select("clim_mean")).rename("dsa_mm")
        z_score = dsa_mm.divide(clim.select("clim_std")).rename("z_score")
        # Standardized TWS drought (z < -1.0) and moderate/any negative storage deficit (dsa < 0)
        drought_area_m2 = z_score.lt(drought_z_threshold).multiply(pixel_area).rename("drought_area_m2")
        stack = drought_area_m2.addBands(pixel_area).addBands(dsa_mm).addBands(z_score)

        tz_stats = stack.select(["drought_area_m2", "area_m2"]).reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=tanzania_geom,
            scale=55660,
            maxPixels=1e9,
            bestEffort=True,
        )
        ke_stats = stack.select(["drought_area_m2", "area_m2"]).reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=kenya_geom,
            scale=55660,
            maxPixels=1e9,
            bestEffort=True,
        )
        ek_stats = stack.select(["dsa_mm", "z_score"]).reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=east_kenya_geom,
            scale=55660,
            maxPixels=1e9,
            bestEffort=True,
        )

        tz_pct = ee.Number(tz_stats.get("drought_area_m2")).divide(ee.Number(tz_stats.get("area_m2"))).multiply(100.0)
        ke_pct = ee.Number(ke_stats.get("drought_area_m2")).divide(ee.Number(ke_stats.get("area_m2"))).multiply(100.0)

        return ee.Feature(
            None,
            {
                "year": img.get("year"),
                "month": m,
                "dec_yr": img.get("dec_yr"),
                "tz_drought_pct": tz_pct,
                "ke_drought_pct": ke_pct,
                "ek_dsa_mm": ek_stats.get("dsa_mm"),
                "ek_z": ek_stats.get("z_score"),
            },
        )

    ts_fc = grace_mm_full.map(analyze_month).filter(ee.Filter.notNull(["tz_drought_pct", "ke_drought_pct", "ek_dsa_mm"]))
    props = ["year", "month", "dec_yr", "tz_drought_pct", "ke_drought_pct", "ek_dsa_mm", "ek_z"]
    rows = ts_fc.reduceColumns(ee.Reducer.toList(len(props)), props).get("list").getInfo()

    if not rows or len(rows) < 100:
        raise ValueError(f"Unexpectedly short GRACE time series returned: {len(rows) if rows else 0}")

    # Sort chronologically by decimal year
    rows.sort(key=lambda r: float(r[2]))

    # Filter 2003-2023 records for national drought area evolution
    rows_03_23 = [r for r in rows if 2003 <= int(r[0]) <= 2023]
    rows_03_12 = [r for r in rows_03_23 if int(r[0]) <= 2012]
    rows_13_23 = [r for r in rows_03_23 if int(r[0]) >= 2013]

    tz_mean_03_23 = sum(float(r[3]) for r in rows_03_23) / len(rows_03_23)
    tz_mean_03_12 = sum(float(r[3]) for r in rows_03_12) / len(rows_03_12)
    tz_mean_13_23 = sum(float(r[3]) for r in rows_13_23) / len(rows_13_23)
    tz_peak_pct = max(float(r[3]) for r in rows_03_23)
    tz_trend = _ols_slope_per_year([(float(r[2]), float(r[3])) for r in rows_03_23])

    ke_mean_03_23 = sum(float(r[4]) for r in rows_03_23) / len(rows_03_23)
    ke_mean_03_12 = sum(float(r[4]) for r in rows_03_12) / len(rows_03_12)
    ke_mean_13_23 = sum(float(r[4]) for r in rows_13_23) / len(rows_13_23)
    ke_peak_pct = max(float(r[4]) for r in rows_03_23)
    ke_trend = _ols_slope_per_year([(float(r[2]), float(r[4])) for r in rows_03_23])

    # Build regular monthly grid (year, month) from Jan 2019 through latest available month in 2024
    # linearly interpolating occasional missing GRACE-FO months for exact Thomas et al. (2014) WSD integration
    obs_by_ym: dict[tuple[int, int], float] = {}
    for yr, mo, _, _, _, dsa_mm, _ in rows:
        ym = (int(yr), int(mo))
        # If two GRACE solutions fall in the same calendar month, average them
        if ym in obs_by_ym:
            obs_by_ym[ym] = 0.5 * (obs_by_ym[ym] + float(dsa_mm))
        else:
            obs_by_ym[ym] = float(dsa_mm)

    last_yr, last_mo = max(obs_by_ym.keys())
    ym_grid: list[tuple[int, int]] = []
    y_cur, m_cur = 2019, 1
    while (y_cur, m_cur) <= (last_yr, last_mo):
        ym_grid.append((y_cur, m_cur))
        m_cur += 1
        if m_cur > 12:
            m_cur = 1
            y_cur += 1

    # Interpolate missing single months in East Kenya DSA series
    dsa_series: list[float] = []
    known_idx = [i for i, ym in enumerate(ym_grid) if ym in obs_by_ym]
    for i, ym in enumerate(ym_grid):
        if ym in obs_by_ym:
            dsa_series.append(obs_by_ym[ym])
        else:
            prev_i = max([k for k in known_idx if k < i], default=known_idx[0])
            next_i = min([k for k in known_idx if k > i], default=known_idx[-1])
            if prev_i == next_i:
                dsa_series.append(obs_by_ym[ym_grid[prev_i]])
            else:
                w = (i - prev_i) / (next_i - prev_i)
                dsa_series.append((1.0 - w) * obs_by_ym[ym_grid[prev_i]] + w * obs_by_ym[ym_grid[next_i]])

    # Identify peak deficit within 2019-2023 (indices where year <= 2023)
    idx_2019_2023 = [i for i, (yr, _) in enumerate(ym_grid) if 2019 <= yr <= 2023]
    peak_idx = min(idx_2019_2023, key=lambda i: dsa_series[i])
    peak_deficit_mm = -dsa_series[peak_idx]  # positive magnitude of deficit in mm
    peak_deficit_cm = peak_deficit_mm / 10.0

    # Find continuous deficit event (DSA < 0) bracketing peak_idx (Thomas et al., 2014 WSD method)
    onset_idx = peak_idx
    while onset_idx > 0 and dsa_series[onset_idx - 1] < 0.0:
        onset_idx -= 1

    end_idx = peak_idx
    recovered = False
    while end_idx + 1 < len(dsa_series):
        if dsa_series[end_idx + 1] >= 0.0:
            recovered = True
            end_idx += 1
            break
        end_idx += 1

    # Cumulative severity = sum of deficit magnitudes (-DSA for DSA < 0) across drought spell within 2019-2023/termination
    spell_end_for_sum = end_idx - 1 if recovered else end_idx
    cumulative_severity_mm_mo = sum(-dsa_series[i] for i in range(onset_idx, spell_end_for_sum + 1) if dsa_series[i] < 0.0)
    cumulative_severity_cm_mo = cumulative_severity_mm_mo / 10.0

    # Recovery time = months from peak deficit trough to first non-deficit month (DSA >= 0),
    # or linear recovery extrapolation if still slightly negative at end of record
    if recovered:
        recovery_months = float(end_idx - peak_idx)
    else:
        # Linear recovery rate from peak_idx to end_idx
        elapsed = float(end_idx - peak_idx)
        recovered_frac = (dsa_series[end_idx] - dsa_series[peak_idx]) / (-dsa_series[peak_idx]) if dsa_series[peak_idx] < 0 else 1.0
        recovery_months = elapsed / recovered_frac if recovered_frac > 0.1 else elapsed

    result_xml = (
        f"<RESULT><VARIABLE_NAME>tanzania_mean_tws_drought_area_2003_2012</VARIABLE_NAME><VALUE>{tz_mean_03_12:.2f}</VALUE><UNITS>percentage</UNITS></RESULT>\n"
        f"<RESULT><VARIABLE_NAME>tanzania_mean_tws_drought_area_2013_2023</VARIABLE_NAME><VALUE>{tz_mean_13_23:.2f}</VALUE><UNITS>percentage</UNITS></RESULT>\n"
        f"<RESULT><VARIABLE_NAME>tanzania_mean_tws_drought_area_2003_2023</VARIABLE_NAME><VALUE>{tz_mean_03_23:.2f}</VALUE><UNITS>percentage</UNITS></RESULT>\n"
        f"<RESULT><VARIABLE_NAME>tanzania_peak_tws_drought_area_2003_2023</VARIABLE_NAME><VALUE>{tz_peak_pct:.2f}</VALUE><UNITS>percentage</UNITS></RESULT>\n"
        f"<RESULT><VARIABLE_NAME>tanzania_tws_drought_area_trend_2003_2023</VARIABLE_NAME><VALUE>{tz_trend:.3f}</VALUE><UNITS>percentage/yr</UNITS></RESULT>\n"
        f"<RESULT><VARIABLE_NAME>kenya_mean_tws_drought_area_2003_2012</VARIABLE_NAME><VALUE>{ke_mean_03_12:.2f}</VALUE><UNITS>percentage</UNITS></RESULT>\n"
        f"<RESULT><VARIABLE_NAME>kenya_mean_tws_drought_area_2013_2023</VARIABLE_NAME><VALUE>{ke_mean_13_23:.2f}</VALUE><UNITS>percentage</UNITS></RESULT>\n"
        f"<RESULT><VARIABLE_NAME>kenya_mean_tws_drought_area_2003_2023</VARIABLE_NAME><VALUE>{ke_mean_03_23:.2f}</VALUE><UNITS>percentage</UNITS></RESULT>\n"
        f"<RESULT><VARIABLE_NAME>kenya_peak_tws_drought_area_2003_2023</VARIABLE_NAME><VALUE>{ke_peak_pct:.2f}</VALUE><UNITS>percentage</UNITS></RESULT>\n"
        f"<RESULT><VARIABLE_NAME>kenya_tws_drought_area_trend_2003_2023</VARIABLE_NAME><VALUE>{ke_trend:.3f}</VALUE><UNITS>percentage/yr</UNITS></RESULT>\n"
        f"<RESULT><VARIABLE_NAME>east_kenya_2019_2023_peak_water_storage_deficit_mm</VARIABLE_NAME><VALUE>{peak_deficit_mm:.2f}</VALUE><UNITS>mm</UNITS></RESULT>\n"
        f"<RESULT><VARIABLE_NAME>east_kenya_2019_2023_peak_water_storage_deficit_cm</VARIABLE_NAME><VALUE>{peak_deficit_cm:.2f}</VALUE><UNITS>cm</UNITS></RESULT>\n"
        f"<RESULT><VARIABLE_NAME>east_kenya_2019_2023_cumulative_drought_severity_mm_months</VARIABLE_NAME><VALUE>{cumulative_severity_mm_mo:.2f}</VALUE><UNITS>mm*months</UNITS></RESULT>\n"
        f"<RESULT><VARIABLE_NAME>east_kenya_2019_2023_cumulative_drought_severity_cm_months</VARIABLE_NAME><VALUE>{cumulative_severity_cm_mo:.2f}</VALUE><UNITS>cm*months</UNITS></RESULT>\n"
        f"<RESULT><VARIABLE_NAME>east_kenya_2019_2023_drought_recovery_time</VARIABLE_NAME><VALUE>{recovery_months:.1f}</VALUE><UNITS>months</UNITS></RESULT>"
    )

    m = geemap.Map(center=[-2.0, 36.5], zoom=5)
    return result_xml, m
