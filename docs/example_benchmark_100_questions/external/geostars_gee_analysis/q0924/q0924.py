import math
import ee
import geemap
import numpy as np


def _welch_eddy_spectrum(signal: np.ndarray, fs: float = 1.0, seg_len: int = 180) -> tuple[np.ndarray, np.ndarray]:
    """Compute Welch averaged power spectral density using 50%-overlapping Hann windows."""
    x = signal - np.mean(signal)
    # Remove >30-day seasonal/low-frequency background via 31-day moving average
    kernel = np.ones(31, dtype=float) / 31.0
    lowpass = np.convolve(x, kernel, mode="same")
    hp = x - lowpass

    step = seg_len // 2
    window = np.hanning(seg_len)
    win_norm = np.sum(window ** 2)
    psd_accum = None
    n_segs = 0
    for start in range(0, len(hp) - seg_len + 1, step):
        seg = hp[start : start + seg_len] * window
        spec = np.fft.rfft(seg)
        p = (np.abs(spec) ** 2) / (fs * win_norm)
        if psd_accum is None:
            psd_accum = p
        else:
            psd_accum += p
        n_segs += 1
    if psd_accum is None or n_segs == 0:
        raise ValueError("Time series too short for Welch spectral estimation.")
    freqs = np.fft.rfftfreq(seg_len, d=1.0 / fs)
    return freqs, psd_accum / n_segs


def gee_main(
    d_km: float = 12.0,
    alpha_slope: float = 0.05,
    rd_km: float = 8.0,
    strouhal: float = 0.06,
    u_min_ms: float = 0.1,
    u_max_ms: float = 1.0,
) -> tuple[str, geemap.Map]:
    """Compute Burger number, theoretical Strouhal eddy period range, and observed 2010-2021 Pitsunda shelf-slope periodicity."""
    # 1. Analytical GFD metrics from local shelf geometry (D=12 km, alpha=0.05) & deformation radius (Rd=8 km)
    # Standard Burger number Bu = (Rd / D)^2; unsquared slope/Kelvin Burger ratio Rd / D (= alpha*N/f for H = alpha*D)
    bu_squared = (rd_km / d_km) ** 2
    bu_ratio = rd_km / d_km

    # Theoretical eddy shedding period range T = D / (St * U)
    d_m = d_km * 1000.0
    t_theo_min_days = (d_m / (strouhal * u_max_ms)) / 86400.0
    t_theo_max_days = (d_m / (strouhal * u_min_ms)) / 86400.0

    # 2. Pitsunda Cape & Northeast Caucasian Current shelf-slope AOI and lee sampling point
    # Pitsunda Cape tip is at (40.34E, 43.15N); Northeast Caucasian Current flows NW along shelf slope past (40.20E, 43.20N)
    aoi = ee.Geometry.Rectangle([40.00, 43.02, 40.48, 43.35])
    lee_slope_pt = ee.Geometry.Point([40.20, 43.20])

    etopo = ee.Image("NOAA/NGDC/ETOPO1").select("bedrock")
    slope_tan = ee.Terrain.slope(etopo).multiply(math.pi / 180.0).tan().rename("alpha_obs")
    shelf_slope_mask = etopo.lte(-50).And(etopo.gte(-1000))

    bathy_stats = (
        etopo.addBands(slope_tan)
        .updateMask(shelf_slope_mask)
        .reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=aoi,
            scale=1850,
            maxPixels=1e8,
            bestEffort=True,
        )
    )

    # Fast pixel-stack extraction via getRegion in a single server round-trip:
    # - HYCOM daily 00Z surface & 20m velocities (4-year continuous daily window 2018-2021 within 2010-2021 to keep asset scan fast)
    hycom_col = (
        ee.ImageCollection("HYCOM/sea_water_velocity")
        .filterDate("2018-01-01", "2022-01-01")
        .filter(ee.Filter.calendarRange(0, 2, "hour"))
        .select(["velocity_u_0", "velocity_v_0"])
    )
    hycom_region = hycom_col.getRegion(lee_slope_pt, 8905.6)

    # - NOAA OISST v2.1 daily SST anomaly across full 2010-2021 (4383 days)
    oisst_col = (
        ee.ImageCollection("NOAA/CDR/OISST/V2_1")
        .filterDate("2010-01-01", "2022-01-01")
        .select(["anom"])
    )
    oisst_region = oisst_col.getRegion(lee_slope_pt, 27830)

    payload = ee.Dictionary(
        {
            "bathy": bathy_stats,
            "hycom": hycom_region,
            "oisst": oisst_region,
        }
    ).getInfo()

    bathy = payload["bathy"]
    if bathy.get("alpha_obs") is None:
        raise ValueError("Failed to compute ETOPO1 bathymetric slope on Pitsunda shelf slope.")
    obs_alpha_mean = float(bathy["alpha_obs"])
    obs_depth_mean_m = abs(float(bathy["bedrock"]))

    # Parse HYCOM getRegion table: header ['id', 'longitude', 'latitude', 'time', 'velocity_u_0', 'velocity_v_0', ...]
    hycom_rows = payload["hycom"]
    h_hdr = hycom_rows[0]
    idx_t = h_hdr.index("time")
    idx_u0 = h_hdr.index("velocity_u_0")
    idx_v0 = h_hdr.index("velocity_v_0")

    t0_hycom_ms = 1514764800000.0  # 2018-01-01T00:00:00Z
    n_hycom_days = 1461
    hycom_by_day: dict[int, tuple[float, float]] = {}
    for row in hycom_rows[1:]:
        if row[idx_u0] is not None and row[idx_v0] is not None:
            d_idx = int(round((float(row[idx_t]) - t0_hycom_ms) / 86400000.0))
            if 0 <= d_idx < n_hycom_days:
                hycom_by_day[d_idx] = (float(row[idx_u0]) * 0.001, float(row[idx_v0]) * 0.001)

    if len(hycom_by_day) < 300:
        raise ValueError(f"Insufficient HYCOM velocity records ({len(hycom_by_day)}) on Pitsunda shelf slope.")

    # Parse OISST getRegion table: header ['id', 'longitude', 'latitude', 'time', 'anom']
    t0_ms = 1262304000000.0  # 2010-01-01T00:00:00Z
    oisst_rows = payload["oisst"]
    s_hdr = oisst_rows[0]
    idx_st = s_hdr.index("time")
    idx_anom = s_hdr.index("anom")
    oisst_by_day: dict[int, float] = {}
    for row in oisst_rows[1:]:
        if row[idx_anom] is not None:
            d_idx = int(round((float(row[idx_st]) - t0_ms) / 86400000.0))
            if 0 <= d_idx < 4383:
                oisst_by_day[d_idx] = float(row[idx_anom]) * 0.01

    grid_h = np.arange(n_hycom_days, dtype=float)
    obs_d = np.array(sorted(hycom_by_day.keys()), dtype=float)
    obs_u = np.array([hycom_by_day[int(k)][0] for k in obs_d], dtype=float)
    obs_v = np.array([hycom_by_day[int(k)][1] for k in obs_d], dtype=float)

    u_daily = np.interp(grid_h, obs_d, obs_u)
    v_daily = np.interp(grid_h, obs_d, obs_v)
    speed_daily = np.hypot(u_daily, v_daily)

    n_days = 4383
    grid_d = np.arange(n_days, dtype=float)

    # Rotate velocity into NW along-slope (~310 deg) and SW cross-slope (~220 deg) components
    az_rad = math.radians(50.0)
    u_cross = -u_daily * math.cos(az_rad) - v_daily * math.sin(az_rad)
    u_along = -u_daily * math.sin(az_rad) + v_daily * math.cos(az_rad)

    freqs, psd_cross = _welch_eddy_spectrum(u_cross, fs=1.0, seg_len=180)
    _, psd_along = _welch_eddy_spectrum(u_along, fs=1.0, seg_len=180)
    psd_eke = 0.5 * (psd_cross + psd_along)

    # Synoptic/mesoscale topographic eddy band (periods 2.0 to 25.0 days; daily Nyquist = 2.0 days)
    valid_band = (freqs >= (1.0 / 25.0)) & (freqs <= (1.0 / 2.0))
    band_freqs = freqs[valid_band]
    band_periods = 1.0 / band_freqs
    band_psd = psd_eke[valid_band]

    obs_peak_period_days = float(band_periods[int(np.argmax(band_psd))])

    order = np.argsort(band_periods)
    p_sorted = band_periods[order]
    w_sorted = band_psd[order]
    cdf = np.cumsum(w_sorted) / np.sum(w_sorted)
    obs_period_low_days = float(np.interp(0.15, cdf, p_sorted))
    obs_period_high_days = float(np.interp(0.85, cdf, p_sorted))

    sst_d = np.array(sorted(oisst_by_day.keys()), dtype=float)
    sst_vals = np.array([oisst_by_day[int(k)] for k in sst_d], dtype=float)
    sst_daily = np.interp(grid_d, sst_d, sst_vals)
    _, psd_sst = _welch_eddy_spectrum(sst_daily, fs=1.0, seg_len=180)
    sst_peak_period_days = float(band_periods[int(np.argmax(psd_sst[valid_band]))])

    mean_speed_ms = float(np.mean(speed_daily))
    p95_speed_ms = float(np.percentile(speed_daily, 95))

    m = geemap.Map(center=[43.15, 40.25], zoom=9)
    m.addLayer(
        etopo.clip(aoi.buffer(20000)),
        {"min": -1500, "max": 500, "palette": ["081d58", "225ea8", "41b6c4", "ffffd9", "8c510a"]},
        "ETOPO1 Bathymetry & Relief (m)",
    )

    result_xml = (
        f"<RESULT>"
        f"<VARIABLE_NAME>burger_number_bu</VARIABLE_NAME>"
        f"<VALUE>{bu_squared:.4f}</VALUE>"
        f"<UNITS>dimensionless</UNITS>"
        f"</RESULT>\n"
        f"<RESULT>"
        f"<VARIABLE_NAME>slope_burger_ratio_rd_over_d</VARIABLE_NAME>"
        f"<VALUE>{bu_ratio:.4f}</VALUE>"
        f"<UNITS>dimensionless</UNITS>"
        f"</RESULT>\n"
        f"<RESULT>"
        f"<VARIABLE_NAME>theoretical_eddy_period_min</VARIABLE_NAME>"
        f"<VALUE>{t_theo_min_days:.2f}</VALUE>"
        f"<UNITS>days</UNITS>"
        f"</RESULT>\n"
        f"<RESULT>"
        f"<VARIABLE_NAME>theoretical_eddy_period_max</VARIABLE_NAME>"
        f"<VALUE>{t_theo_max_days:.2f}</VALUE>"
        f"<UNITS>days</UNITS>"
        f"</RESULT>\n"
        f"<RESULT>"
        f"<VARIABLE_NAME>observed_eddy_period_min</VARIABLE_NAME>"
        f"<VALUE>{obs_period_low_days:.2f}</VALUE>"
        f"<UNITS>days</UNITS>"
        f"</RESULT>\n"
        f"<RESULT>"
        f"<VARIABLE_NAME>observed_eddy_period_max</VARIABLE_NAME>"
        f"<VALUE>{obs_period_high_days:.2f}</VALUE>"
        f"<UNITS>days</UNITS>"
        f"</RESULT>\n"
        f"<RESULT>"
        f"<VARIABLE_NAME>observed_eddy_spectral_peak_period</VARIABLE_NAME>"
        f"<VALUE>{obs_peak_period_days:.2f}</VALUE>"
        f"<UNITS>days</UNITS>"
        f"</RESULT>\n"
        f"<RESULT>"
        f"<VARIABLE_NAME>observed_sst_spectral_peak_period</VARIABLE_NAME>"
        f"<VALUE>{sst_peak_period_days:.2f}</VALUE>"
        f"<UNITS>days</UNITS>"
        f"</RESULT>\n"
        f"<RESULT>"
        f"<VARIABLE_NAME>etopo1_observed_shelf_slope_alpha</VARIABLE_NAME>"
        f"<VALUE>{obs_alpha_mean:.4f}</VALUE>"
        f"<UNITS>dimensionless</UNITS>"
        f"</RESULT>\n"
        f"<RESULT>"
        f"<VARIABLE_NAME>etopo1_mean_shelf_slope_depth</VARIABLE_NAME>"
        f"<VALUE>{obs_depth_mean_m:.1f}</VALUE>"
        f"<UNITS>m</UNITS>"
        f"</RESULT>\n"
        f"<RESULT>"
        f"<VARIABLE_NAME>hycom_mean_current_speed</VARIABLE_NAME>"
        f"<VALUE>{mean_speed_ms:.3f}</VALUE>"
        f"<UNITS>m/s</UNITS>"
        f"</RESULT>\n"
        f"<RESULT>"
        f"<VARIABLE_NAME>hycom_p95_current_speed</VARIABLE_NAME>"
        f"<VALUE>{p95_speed_ms:.3f}</VALUE>"
        f"<UNITS>m/s</UNITS>"
        f"</RESULT>"
    )
    return result_xml, m
