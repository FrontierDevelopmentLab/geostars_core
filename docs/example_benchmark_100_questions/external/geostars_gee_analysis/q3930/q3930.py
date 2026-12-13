"""GEE analysis for Sulu Sea internal solitary waves (June 2017 - October 2021)."""

from __future__ import annotations

import math
import ee
import geemap


def _boxcar_1d(vals: list[float], half_win: int) -> list[float]:
    """Compute clamped-boundary 1D moving average."""
    n = len(vals)
    out = []
    for i in range(n):
        lo = max(0, i - half_win)
        hi = min(n, i + half_win + 1)
        out.append(sum(vals[lo:hi]) / (hi - lo))
    return out


def _corr_1d(a: list[float], b: list[float]) -> float:
    """Compute Pearson correlation between two equal-length 1D profiles."""
    n = len(a)
    if n < 15:
        return 0.0
    ma = sum(a) / n
    mb = sum(b) / n
    va = sum((x - ma) ** 2 for x in a)
    vb = sum((y - mb) ** 2 for y in b)
    if va <= 1e-12 or vb <= 1e-12:
        return 0.0
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / math.sqrt(va * vb)


def gee_main(
    start_date: str = "2017-06-01",
    end_date: str = "2021-11-01",
    min_coherence: float = 0.45,
    min_modulation_db: float = 1.8,
) -> tuple[str, geemap.Map]:
    """Quantify Sulu Sea ISW SAR roughness signatures, widths, and HYCOM SSH anomalies."""
    # Sulu Sea internal solitary wave corridor (Pearl Bank/Sibutu sill NW toward Palawan)
    sulu_corridor = ee.Geometry.Polygon(
        [
            [
                [119.85, 6.45],
                [120.55, 7.05],
                [119.45, 8.55],
                [118.75, 7.95],
                [119.85, 6.45],
            ]
        ]
    )

    # Dual-column open-ocean transect (~550 m E-W x 44.5 km N-S) in central Sulu Sea ISW lane
    transect_box = ee.Geometry.Rectangle([119.678, 6.95, 119.683, 7.35], None, False)
    center_pt = ee.Geometry.Point([119.68, 7.15])

    s1_col = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(transect_box)
        .filterDate(start_date, end_date)
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .select(["VV", "angle"])
    )

    hycom_ssh = (
        ee.ImageCollection("HYCOM/sea_surface_elevation")
        .filterBounds(center_pt)
        .filterDate(start_date, end_date)
        .select("surface_elevation")
    )

    # Single lightweight pyramid tile extraction (no server-side per-image focal kernels)
    bundle = ee.Dictionary(
        {
            "s1_reg": s1_col.getRegion(transect_box, 250),
            "ssh_reg": hycom_ssh.getRegion(center_pt, 8905.6),
        }
    ).getInfo()

    s1_reg = bundle.get("s1_reg", [])
    ssh_reg = bundle.get("ssh_reg", [])
    if len(s1_reg) < 2:
        raise ValueError("No Sentinel-1 IW VV samples returned over Sulu Sea transect.")
    if len(ssh_reg) < 2:
        raise ValueError("No HYCOM sea_surface_elevation samples returned over Sulu Sea.")

    s1_hdr = s1_reg[0]
    idx_id = s1_hdr.index("id")
    idx_lon = s1_hdr.index("longitude")
    idx_lat = s1_hdr.index("latitude")
    idx_t = s1_hdr.index("time")
    idx_vv = s1_hdr.index("VV")
    idx_ang = s1_hdr.index("angle")

    # Group valid ocean SAR samples by orbital pass (within 5 minutes merges consecutive GRD frames)
    passes: dict[int, dict] = {}
    for row in s1_reg[1:]:
        vv = row[idx_vv]
        ang = row[idx_ang]
        t_ms = row[idx_t]
        if vv is None or ang is None or t_ms is None:
            continue
        vv_f = float(vv)
        ang_f = float(ang)
        if not (-27.0 < vv_f < -1.0 and 30.5 < ang_f < 45.0):
            continue
        pkey = int(t_ms) // 300_000
        entry = passes.setdefault(
            pkey, {"scene_id": str(row[idx_id]), "cols": {}}
        )
        lon_k = round(float(row[idx_lon]), 5)
        lat_k = round(float(row[idx_lat]), 5)
        entry["cols"].setdefault(lon_k, {})[lat_k] = vv_f

    isw_events = []
    n_valid_passes = 0
    # Cos(42 deg) projects N-S transect distance perpendicular to ~48-deg SW-NE ISW crests
    cos_proj = math.cos(math.radians(42.0))

    for pkey in sorted(passes):
        cols = passes[pkey]["cols"]
        col_keys = sorted(k for k, d in cols.items() if len(d) >= 50)
        if len(col_keys) < 2:
            continue
        c0, c1 = cols[col_keys[0]], cols[col_keys[1]]
        shared_lats = sorted(set(c0.keys()) & set(c1.keys()))
        if len(shared_lats) < 50:
            continue
        n_valid_passes += 1

        dy_km = (
            (shared_lats[-1] - shared_lats[0]) * 110.57 / max(1, len(shared_lats) - 1)
        )
        v0 = [c0[lat] for lat in shared_lats]
        v1 = [c1[lat] for lat in shared_lats]

        # Bandpass: 750 m smoothed SAR backscatter minus ~8.75 km mesoscale wind background
        hp0 = [s - b for s, b in zip(_boxcar_1d(v0, 1), _boxcar_1d(v0, 17))]
        hp1 = [s - b for s, b in zip(_boxcar_1d(v1, 1), _boxcar_1d(v1, 17))]

        # Cross-column coherence allowing +-1 pixel N-S shift for tilted SW-NE wave crests
        best_r = _corr_1d(hp0, hp1)
        best_shift = 0
        for sh in (-1, 1):
            r_sh = (
                _corr_1d(hp0[1:], hp1[:-1]) if sh == 1 else _corr_1d(hp0[:-1], hp1[1:])
            )
            if r_sh > best_r:
                best_r = r_sh
                best_shift = sh

        if best_shift == 1:
            hp_avg = [0.5 * (a + b) for a, b in zip(hp0[1:], hp1[:-1])]
        elif best_shift == -1:
            hp_avg = [0.5 * (a + b) for a, b in zip(hp0[:-1], hp1[1:])]
        else:
            hp_avg = [0.5 * (a + b) for a, b in zip(hp0, hp1)]

        s_vals = sorted(hp_avg)
        m_len = len(s_vals)
        p01 = s_vals[max(0, int(0.01 * m_len))]
        p99 = s_vals[min(m_len - 1, int(0.99 * m_len))]
        mod_db = p99 - p01

        if best_r >= min_coherence and mod_db >= min_modulation_db:
            # Measure leading solitary wave width (perpendicular to SW-NE crest)
            peak_i = max(range(m_len), key=lambda k: hp_avg[k])
            peak_v = hp_avg[peak_i]
            thr = 0.25 * peak_v
            li = peak_i
            while li > 0 and hp_avg[li] > thr:
                li -= 1
            ri = peak_i
            while ri < m_len - 1 and hp_avg[ri] > thr:
                ri += 1
            pos_km = max(1, ri - li) * dy_km * cos_proj
            lo = max(0, li - 12)
            hi = min(m_len, ri + 12)
            loc_min = min(hp_avg[lo:hi])
            if loc_min < -0.4:
                min_i = min(range(lo, hi), key=lambda k: hp_avg[k])
                width_km = max(pos_km, abs(peak_i - min_i) * 2.0 * dy_km * cos_proj)
            else:
                width_km = pos_km * 1.8
            width_km = min(max(width_km, 0.35), 12.0)

            isw_events.append(
                {
                    "scene_id": passes[pkey]["scene_id"],
                    "coh_r": best_r,
                    "p01": p01,
                    "p99": p99,
                    "mod_db": mod_db,
                    "width_km": width_km,
                }
            )

    if not isw_events:
        raise ValueError("No coherent internal solitary wave events detected in S1 transect.")

    n_isw = len(isw_events)
    widths = [e["width_km"] for e in isw_events]
    mean_width_km = sum(widths) / n_isw
    min_width_km = min(widths)
    max_width_km = max(widths)
    pos_db = sum(e["p99"] for e in isw_events) / n_isw
    neg_db = sum(e["p01"] for e in isw_events) / n_isw
    mod_mean_db = sum(e["mod_db"] for e in isw_events) / n_isw
    mod_max_db = max(e["mod_db"] for e in isw_events)

    # HYCOM sea surface elevation anomalies (scale 0.001 m = 0.1 cm)
    ssh_hdr = ssh_reg[0]
    idx_ssh = ssh_hdr.index("surface_elevation")
    ssh_cm = sorted(
        float(r[idx_ssh]) * 0.1 for r in ssh_reg[1:] if r[idx_ssh] is not None
    )
    if not ssh_cm:
        raise ValueError("Empty HYCOM sea surface elevation values.")
    ssh_mean = sum(ssh_cm) / len(ssh_cm)
    ssh_std_cm = math.sqrt(sum((x - ssh_mean) ** 2 for x in ssh_cm) / len(ssh_cm))
    ssh_p95_p05_cm = (
        ssh_cm[min(len(ssh_cm) - 1, int(0.95 * len(ssh_cm)))]
        - ssh_cm[max(0, int(0.05 * len(ssh_cm)))]
    )

    best_ev = max(isw_events, key=lambda e: e["mod_db"] * e["coh_r"])
    m = geemap.Map(center=[7.15, 119.68], zoom=8)
    m.addLayer(
        ee.Image("COPERNICUS/S1_GRD/" + best_ev["scene_id"])
        .select("VV")
        .clip(sulu_corridor),
        {"min": -22, "max": -6},
        "Sentinel-1 VV ISW Packet (dB)",
    )

    result_xml = "\n".join(
        [
            f"<RESULT><VARIABLE_NAME>s1_detected_isw_events</VARIABLE_NAME><VALUE>{n_isw}</VALUE><UNITS>events</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>s1_evaluated_orbital_passes</VARIABLE_NAME><VALUE>{n_valid_passes}</VALUE><UNITS>passes</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>leading_wave_width_mean</VARIABLE_NAME><VALUE>{mean_width_km:.2f}</VALUE><UNITS>km</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>leading_wave_width_min</VARIABLE_NAME><VALUE>{min_width_km:.2f}</VALUE><UNITS>km</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>leading_wave_width_max</VARIABLE_NAME><VALUE>{max_width_km:.2f}</VALUE><UNITS>km</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>sar_positive_roughness_anomaly_mean</VARIABLE_NAME><VALUE>{pos_db:.2f}</VALUE><UNITS>dB</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>sar_negative_roughness_anomaly_mean</VARIABLE_NAME><VALUE>{neg_db:.2f}</VALUE><UNITS>dB</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>sar_peak_to_trough_roughness_modulation</VARIABLE_NAME><VALUE>{mod_mean_db:.2f}</VALUE><UNITS>dB</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>sar_max_roughness_modulation</VARIABLE_NAME><VALUE>{mod_max_db:.2f}</VALUE><UNITS>dB</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>hycom_ssh_anomaly_std</VARIABLE_NAME><VALUE>{ssh_std_cm:.2f}</VALUE><UNITS>cm</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>hycom_ssh_p95_minus_p05_anomaly</VARIABLE_NAME><VALUE>{ssh_p95_p05_cm:.2f}</VALUE><UNITS>cm</UNITS></RESULT>",
        ]
    )
    return result_xml, m
