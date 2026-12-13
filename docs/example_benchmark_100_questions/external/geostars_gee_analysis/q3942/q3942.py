"""GEE analysis of Southern Ocean Eddy Kinetic Energy trends & SAM lag-correlations (1993-2013)."""

from __future__ import annotations

import math
import ee
import geemap


def _ols_decadal_slope(xs_yr: list[float], ys: list[float]) -> float:
    """Compute ordinary least-squares trend in units per decade (10 years)."""
    n = len(xs_yr)
    if n < 3:
        raise ValueError("Insufficient points for linear trend estimation.")
    mx = sum(xs_yr) / n
    my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs_yr)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs_yr, ys))
    if sxx <= 0:
        raise ValueError("Degenerate time axis in OLS regression.")
    return (sxy / sxx) * 10.0


def _pearson_r(a: list[float], b: list[float]) -> float:
    """Compute Pearson correlation coefficient r between equal-length lists."""
    n = len(a)
    if n < 5:
        return 0.0
    ma = sum(a) / n
    mb = sum(b) / n
    va = sum((x - ma) ** 2 for x in a)
    vb = sum((y - mb) ** 2 for y in b)
    if va <= 1e-12 or vb <= 1e-12:
        return 0.0
    cov = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    return cov / math.sqrt(va * vb)


def _moving_avg(vals: list[float], window: int = 4) -> list[float]:
    """Compute low-pass moving average of length N - window + 1."""
    if len(vals) < window:
        return vals[:]
    out = []
    cur = sum(vals[:window])
    out.append(cur / window)
    for i in range(window, len(vals)):
        cur += vals[i] - vals[i - window]
        out.append(cur / window)
    return out


def gee_main(
    start_year: int = 1993,
    end_year: int = 2013,
    south_lat: float = -65.0,
    north_lat: float = -38.0,
    scale_m: int = 111000,
) -> tuple[str, geemap.Map]:
    """Compute 1993-2013 Southern Ocean EKE decadal trends and SAM lag-correlations."""
    start_date = f"{start_year}-01-01"
    end_date = f"{end_year + 1}-01-01"

    # Standard oceanographic sector boundaries of the Southern Ocean (planar lon-lat rectangles)
    indian_geom = ee.Geometry.Rectangle([20.0, south_lat, 147.0, north_lat], None, False)
    pacific_west = ee.Geometry.Rectangle([147.0, south_lat, 179.9, north_lat], None, False)
    pacific_east = ee.Geometry.Rectangle([-179.9, south_lat, -67.2, north_lat], None, False)
    atlantic_geom = ee.Geometry.Rectangle([-67.2, south_lat, 20.0, north_lat], None, False)
    southern_ocean = ee.Geometry.Rectangle([-179.9, south_lat, 179.9, north_lat], None, False)

    sectors_fc = ee.FeatureCollection(
        [
            ee.Feature(indian_geom, {"sector": "indian"}),
            ee.Feature(pacific_west, {"sector": "pacific_w"}),
            ee.Feature(pacific_east, {"sector": "pacific_e"}),
            ee.Feature(atlantic_geom, {"sector": "atlantic"}),
        ]
    )

    # HYCOM surface velocity: raw integers have scale=0.001 m/s = 0.1 cm/s
    hycom_full = (
        ee.ImageCollection("HYCOM/sea_water_velocity")
        .filterDate(start_date, end_date)
        .select(["velocity_u_0", "velocity_v_0"])
    )

    # Compact stationary mean-current baseline (Jan 15 & Jul 15, 1996-2010 = 30 images)
    clim_sub = (
        hycom_full.filter(ee.Filter.calendarRange(1996, 2010, "year"))
        .filter(ee.Filter.calendarRange(15, 15, "day_of_month"))
        .filter(
            ee.Filter.Or(
                ee.Filter.calendarRange(1, 1, "month"),
                ee.Filter.calendarRange(7, 7, "month"),
            )
        )
    )
    uv_clim = clim_sub.mean().multiply(0.1)

    # Quarterly seasonal snapshots (Jan 15, Apr 15, Jul 15, Oct 15 across 1993-2013 = 84 epochs)
    qtr_filter = ee.Filter.Or(
        ee.Filter.calendarRange(1, 1, "month"),
        ee.Filter.calendarRange(4, 4, "month"),
        ee.Filter.calendarRange(7, 7, "month"),
        ee.Filter.calendarRange(10, 10, "month"),
    )
    hycom_qtr = hycom_full.filter(ee.Filter.calendarRange(15, 15, "day_of_month")).filter(
        qtr_filter
    )

    cos_lat = (
        ee.Image.pixelLonLat()
        .select("latitude")
        .multiply(math.pi / 180.0)
        .cos()
    )

    def compute_sector_eke(img: ee.Image) -> ee.FeatureCollection:
        uv_cms = img.multiply(0.1)
        du = uv_cms.select("velocity_u_0").subtract(uv_clim.select("velocity_u_0"))
        dv = uv_cms.select("velocity_v_0").subtract(uv_clim.select("velocity_v_0"))
        # EKE = 0.5 * (u'^2 + v'^2) in cm^2/s^2, spherical cos(lat) weighted
        eke = du.pow(2).add(dv.pow(2)).multiply(0.5)
        valid = du.abs().lt(350.0).And(dv.abs().lt(350.0))
        w = cos_lat.updateMask(valid).rename("w_sum")
        w_eke = eke.updateMask(valid).multiply(w).rename("w_eke")

        d = ee.Date(img.get("system:time_start"))
        ym = d.format("YYYY-MM")
        frac_yr = d.get("year").add(d.get("month").subtract(0.5).divide(12.0))

        reg = w_eke.addBands(w).reduceRegions(
            collection=sectors_fc,
            reducer=ee.Reducer.mean(),
            scale=scale_m,
        )
        return reg.map(
            lambda f: f.setGeometry(None).set({"ym": ym, "frac_yr": frac_yr})
        )

    eke_table = hycom_qtr.map(compute_sector_eke).flatten()

    # Southern Annular Mode (Gong & Wang 1999 / Marshall 2003) from ERA5 Monthly MSLP at 40S & 65S
    ring_40s = ee.Geometry.Rectangle([-179.9, -40.5, 179.9, -39.5], None, False)
    ring_65s = ee.Geometry.Rectangle([-179.9, -65.5, 179.9, -64.5], None, False)
    sam_rings = ee.FeatureCollection(
        [
            ee.Feature(ring_40s, {"band_lat": "p40"}),
            ee.Feature(ring_65s, {"band_lat": "p65"}),
        ]
    )

    era5_mslp = (
        ee.ImageCollection("ECMWF/ERA5/MONTHLY")
        .filterDate(start_date, end_date)
        .select("mean_sea_level_pressure")
    )

    def extract_sam_pressures(img: ee.Image) -> ee.FeatureCollection:
        d = ee.Date(img.get("system:time_start"))
        ym = d.format("YYYY-MM")
        mo = d.get("month")
        yr = d.get("year")
        reg = img.reduceRegions(
            collection=sam_rings,
            reducer=ee.Reducer.mean(),
            scale=111000,
        )
        return reg.map(lambda f: f.setGeometry(None).set({"ym": ym, "year": yr, "month": mo}))

    sam_table = era5_mslp.map(extract_sam_pressures).flatten()

    bundle = ee.Dictionary(
        {
            "eke_rows": eke_table.filter(ee.Filter.notNull(["w_eke", "w_sum"])).toList(1000),
            "sam_rows": sam_table.filter(ee.Filter.notNull(["mean"])).toList(1000),
        }
    ).getInfo()

    eke_rows = bundle.get("eke_rows", [])
    sam_rows = bundle.get("sam_rows", [])
    if not eke_rows or not sam_rows:
        raise ValueError("Empty EKE or ERA5 MSLP time series returned from GEE.")

    raw_sec: dict[str, dict[str, tuple[float, float]]] = {}
    yr_by_ym: dict[str, float] = {}
    for feat in eke_rows:
        p = feat["properties"]
        ym = str(p["ym"])
        sec = str(p["sector"])
        w_sum = float(p["w_sum"])
        if w_sum > 0:
            raw_sec.setdefault(ym, {})[sec] = (float(p["w_eke"]), w_sum)
            yr_by_ym[ym] = float(p["frac_yr"])

    eke_by_ym: dict[str, dict[str, float]] = {}
    for ym, sd in raw_sec.items():
        d_out: dict[str, float] = {}
        if "indian" in sd:
            d_out["indian"] = sd["indian"][0] / sd["indian"][1]
        if "atlantic" in sd:
            d_out["atlantic"] = sd["atlantic"][0] / sd["atlantic"][1]
        if "pacific_w" in sd and "pacific_e" in sd:
            # Combine West Pacific (32.9 deg) and East Pacific (112.7 deg) weighted by longitude span * cos(lat)
            num_p = sd["pacific_w"][0] * 32.9 + sd["pacific_e"][0] * 112.7
            den_p = sd["pacific_w"][1] * 32.9 + sd["pacific_e"][1] * 112.7
            d_out["pacific"] = num_p / den_p
        eke_by_ym[ym] = d_out

    mslp_by_ym: dict[str, dict[str, float]] = {}
    mo_by_ym: dict[str, int] = {}
    yr_int_by_ym: dict[str, int] = {}
    for feat in sam_rows:
        p = feat["properties"]
        ym = str(p["ym"])
        bl = str(p["band_lat"])
        mslp_by_ym.setdefault(ym, {})[bl] = float(p["mean"])
        mo_by_ym[ym] = int(p["month"])
        yr_int_by_ym[ym] = int(p["year"])

    valid_sam_yms = sorted(
        ym for ym, d in mslp_by_ym.items() if "p40" in d and "p65" in d
    )
    sam_monthly: dict[str, float] = {}
    for m_idx in range(1, 13):
        yms_m = [ym for ym in valid_sam_yms if mo_by_ym[ym] == m_idx]
        if len(yms_m) < 3:
            continue
        p40_vals = [mslp_by_ym[ym]["p40"] for ym in yms_m]
        p65_vals = [mslp_by_ym[ym]["p65"] for ym in yms_m]
        m40 = sum(p40_vals) / len(p40_vals)
        m65 = sum(p65_vals) / len(p65_vals)
        s40 = math.sqrt(sum((v - m40) ** 2 for v in p40_vals) / len(p40_vals)) or 1.0
        s65 = math.sqrt(sum((v - m65) ** 2 for v in p65_vals) / len(p65_vals)) or 1.0
        for ym in yms_m:
            sam_monthly[ym] = (mslp_by_ym[ym]["p40"] - m40) / s40 - (
                mslp_by_ym[ym]["p65"] - m65
            ) / s65

    # Match quarterly epochs (3-month seasonal mean SAM centered on quarter month 1, 4, 7, 10)
    sam_qtr_by_ym: dict[str, float] = {}
    for ym in eke_by_ym:
        y_i = int(ym[:4])
        m_i = int(ym[5:7])
        q_months = {
            1: [(y_i, 1), (y_i, 2), (y_i, 3)],
            4: [(y_i, 4), (y_i, 5), (y_i, 6)],
            7: [(y_i, 7), (y_i, 8), (y_i, 9)],
            10: [(y_i, 10), (y_i, 11), (y_i, 12)],
        }.get(m_i, [(y_i, m_i)])
        vals = [
            sam_monthly[f"{yy:04d}-{mm:02d}"]
            for yy, mm in q_months
            if f"{yy:04d}-{mm:02d}" in sam_monthly
        ]
        if vals:
            sam_qtr_by_ym[ym] = sum(vals) / len(vals)

    common_yms = sorted(
        ym
        for ym in sam_qtr_by_ym
        if ym in eke_by_ym
        and all(s in eke_by_ym[ym] for s in ("indian", "pacific", "atlantic"))
    )
    if len(common_yms) < 20:
        raise ValueError(f"Too few overlapping quarterly records ({len(common_yms)}).")

    xs_yr = [yr_by_ym[ym] for ym in common_yms]
    ind_ts = [eke_by_ym[ym]["indian"] for ym in common_yms]
    pac_ts = [eke_by_ym[ym]["pacific"] for ym in common_yms]
    atl_ts = [eke_by_ym[ym]["atlantic"] for ym in common_yms]
    sam_ts = [sam_qtr_by_ym[ym] for ym in common_yms]

    ind_trend = _ols_decadal_slope(xs_yr, ind_ts)
    pac_trend = _ols_decadal_slope(xs_yr, pac_ts)
    atl_trend = _ols_decadal_slope(xs_yr, atl_ts)

    ind_mean = sum(ind_ts) / len(ind_ts)
    pac_mean = sum(pac_ts) / len(pac_ts)
    atl_mean = sum(atl_ts) / len(atl_ts)

    # 4-quarter (1-year) low-pass interannual series: evaluate SAM leading EKE across 0..16 quarters (0..48 months)
    sam_lp = _moving_avg(sam_ts, 4)
    ind_lp = _moving_avg(ind_ts, 4)
    pac_lp = _moving_avg(pac_ts, 4)
    atl_lp = _moving_avg(atl_ts, 4)

    def best_sam_lead_corr(eke_lp: list[float]) -> tuple[float, int]:
        best_r = -2.0
        best_lag_mo = 0
        for lag_q in range(0, 17):
            r = _pearson_r(sam_lp, eke_lp) if lag_q == 0 else _pearson_r(sam_lp[:-lag_q], eke_lp[lag_q:])
            if r > best_r:
                best_r = r
                best_lag_mo = lag_q * 3
        return best_r, best_lag_mo

    ind_r, ind_lag_mo = best_sam_lead_corr(ind_lp)
    pac_r, pac_lag_mo = best_sam_lead_corr(pac_lp)
    atl_r, atl_lag_mo = best_sam_lead_corr(atl_lp)

    m = geemap.Map(center=[-52.0, 90.0], zoom=2)
    sample_img = ee.Image(hycom_qtr.first()).multiply(0.1)
    eke_vis = (
        sample_img.select("velocity_u_0")
        .subtract(uv_clim.select("velocity_u_0"))
        .pow(2)
        .add(
            sample_img.select("velocity_v_0")
            .subtract(uv_clim.select("velocity_v_0"))
            .pow(2)
        )
        .multiply(0.5)
        .clip(southern_ocean)
    )
    m.addLayer(
        eke_vis,
        {"min": 0, "max": 800, "palette": ["081d58", "225ea8", "41b6c4", "ffffcc", "fc4e2a"]},
        "Southern Ocean EKE (cm^2/s^2)",
    )

    result_xml = "\n".join(
        [
            f"<RESULT><VARIABLE_NAME>indian_sector_eke_decadal_trend</VARIABLE_NAME><VALUE>{ind_trend:.2f}</VALUE><UNITS>cm^2/s^2 per decade</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>pacific_sector_eke_decadal_trend</VARIABLE_NAME><VALUE>{pac_trend:.2f}</VALUE><UNITS>cm^2/s^2 per decade</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>atlantic_sector_eke_decadal_trend</VARIABLE_NAME><VALUE>{atl_trend:.2f}</VALUE><UNITS>cm^2/s^2 per decade</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>indian_sector_mean_eke</VARIABLE_NAME><VALUE>{ind_mean:.2f}</VALUE><UNITS>cm^2/s^2</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>pacific_sector_mean_eke</VARIABLE_NAME><VALUE>{pac_mean:.2f}</VALUE><UNITS>cm^2/s^2</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>atlantic_sector_mean_eke</VARIABLE_NAME><VALUE>{atl_mean:.2f}</VALUE><UNITS>cm^2/s^2</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>indian_sam_peak_lag_correlation</VARIABLE_NAME><VALUE>{ind_r:.3f}</VALUE><UNITS>dimensionless</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>indian_sam_lead_lag</VARIABLE_NAME><VALUE>{ind_lag_mo}</VALUE><UNITS>months</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>pacific_sam_peak_lag_correlation</VARIABLE_NAME><VALUE>{pac_r:.3f}</VALUE><UNITS>dimensionless</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>pacific_sam_lead_lag</VARIABLE_NAME><VALUE>{pac_lag_mo}</VALUE><UNITS>months</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>atlantic_sam_peak_lag_correlation</VARIABLE_NAME><VALUE>{atl_r:.3f}</VALUE><UNITS>dimensionless</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>atlantic_sam_lead_lag</VARIABLE_NAME><VALUE>{atl_lag_mo}</VALUE><UNITS>months</UNITS></RESULT>",
        ]
    )
    return result_xml, m
