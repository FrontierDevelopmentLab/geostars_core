import math
import ee
import geemap


def _point_in_ring(lon: float, lat: float, ring: list[list[float]]) -> bool:
    """Ray-casting point-in-ring test for [lon, lat] coordinates."""
    inside = False
    n = len(ring)
    j = n - 1
    for i in range(n):
        xi, yi = ring[i][0], ring[i][1]
        xj, yj = ring[j][0], ring[j][1]
        if ((yi > lat) != (yj > lat)) and (
            lon < (xj - xi) * (lat - yi) / ((yj - yi) or 1e-12) + xi
        ):
            inside = not inside
        j = i
    return inside


def _point_in_geojson_geom(lon: float, lat: float, geom: dict) -> bool:
    """Evaluate point inclusion in a GeoJSON Polygon, MultiPolygon, or GeometryCollection."""
    gtype = geom.get("type", "")
    coords = geom.get("coordinates", [])
    if gtype == "Polygon":
        if not coords:
            return False
        if not _point_in_ring(lon, lat, coords[0]):
            return False
        return not any(_point_in_ring(lon, lat, hole) for hole in coords[1:])
    if gtype == "MultiPolygon":
        for poly in coords:
            if poly and _point_in_ring(lon, lat, poly[0]):
                if not any(_point_in_ring(lon, lat, hole) for hole in poly[1:]):
                    return True
    if gtype == "GeometryCollection":
        return any(
            _point_in_geojson_geom(lon, lat, sub_g)
            for sub_g in geom.get("geometries", [])
        )
    return False


def gee_main(
    d_cor_max: float = 0.40,
    d_norm_max: float = 0.50,
    ppm_m_to_kg_m2: float = 6.087e-7,
) -> tuple[str, geemap.Map]:
    """Quantify spaceborne methane plume events and IME-estimated event-scale
    and annualized source emission rates over Shanxi Province, China between
    January 1, 2024 and April 15, 2025 using MAPL-EMIT, NASA EMIT L2B, and
    Sentinel-5P TROPOMI.
    """
    start_date = "2024-01-01"
    end_date_excl = "2025-04-16"  # Inclusive of 2025-04-15 UTC
    t0_ms = ee.Date(start_date).millis()
    t1_ms = ee.Date(end_date_excl).millis()

    # 1. Shanxi Province boundary (FAO GAUL Level 1)
    gaul1 = ee.FeatureCollection("FAO/GAUL/2015/level1")
    shanxi_fc = gaul1.filter(ee.Filter.eq("ADM0_NAME", "China")).filter(
        ee.Filter.eq("ADM1_NAME", "Shanxi Sheng")
    )
    shanxi_geom = shanxi_fc.geometry()
    shanxi_simpl = shanxi_geom.simplify(maxError=1000)

    # 2. NASA EMIT L2B Methane Plume Complexes (archive covers through 2024-10-26)
    emit_l2b_col = (
        ee.ImageCollection("NASA/EMIT/L2B/CH4PLM")
        .filterBounds(shanxi_geom)
        .filterDate(start_date, end_date_excl)
        .select([])
    )

    # 3. MAPL-EMIT High-Confidence Modeled Methane Plumes (Jan 1, 2024 - Apr 15, 2025)
    mapl_col = (
        ee.ImageCollection(
            "projects/climate-and-sustainability/assets/ghg/emit/mapl_emit_plumes_v1_0"
        )
        .filterBounds(shanxi_geom)
        .filter(ee.Filter.gte("time_start", t0_ms))
        .filter(ee.Filter.lt("time_start", t1_ms))
        .filter(ee.Filter.eq("confidence", "high"))
        .select([])
    )

    # 4. Regional Sentinel-5P TROPOMI bias-corrected XCH4 context over Shanxi
    s5p_mean = (
        ee.ImageCollection("COPERNICUS/S5P/OFFL/L3_CH4")
        .filterBounds(shanxi_geom)
        .filterDate(start_date, end_date_excl)
        .select("CH4_column_volume_mixing_ratio_dry_air_bias_corrected")
        .mean()
    )
    s5p_stat = s5p_mean.reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=shanxi_geom.bounds(),
        scale=50000,
        maxPixels=1e7,
        bestEffort=True,
    )

    shanxi_geojson = shanxi_simpl.getInfo()
    l2b_info = emit_l2b_col.getInfo()
    mapl_info = mapl_col.getInfo()
    s5p_info = s5p_stat.getInfo()

    l2b_feats = l2b_info.get("features", []) if l2b_info else []
    raw_feats = mapl_info.get("features", []) if mapl_info else []
    s5p_xch4 = float(
        (s5p_info or {}).get(
            "CH4_column_volume_mixing_ratio_dry_air_bias_corrected"
        )
        or 0.0
    )

    l2b_count = sum(
        1
        for f in l2b_feats
        if f.get("properties", {}).get("Longitude_of_max_concentration") is not None
        and f.get("properties", {}).get("Latitude_of_max_concentration") is not None
        and _point_in_geojson_geom(
            float(f["properties"]["Longitude_of_max_concentration"]),
            float(f["properties"]["Latitude_of_max_concentration"]),
            shanxi_geojson,
        )
    )

    feats = [
        f
        for f in raw_feats
        if f.get("properties", {}).get("plume_head_lon") is not None
        and f.get("properties", {}).get("plume_head_lat") is not None
        and _point_in_geojson_geom(
            float(f["properties"]["plume_head_lon"]),
            float(f["properties"]["plume_head_lat"]),
            shanxi_geojson,
        )
    ]

    if not feats:
        raise ValueError(
            f"No high-confidence MAPL-EMIT plumes inside Shanxi (raw={len(raw_feats)}, gtype={shanxi_geojson.get('type')})."
        )

    high_conf_count = len(feats)
    strict_vetted_count = 0
    event_rates_kghr = []
    cluster_rates: dict[int, list[float]] = {}
    single_source_rates: list[float] = []

    for f in feats:
        p = f.get("properties", {})
        d_cor = float(p.get("d_cor") if p.get("d_cor") is not None else 1.0)
        d_norm = float(p.get("d_norm") if p.get("d_norm") is not None else 1.0)
        if d_cor <= d_cor_max and d_norm <= d_norm_max:
            strict_vetted_count += 1

        enh_ppm_m = float(p.get("fitted_enh") or p.get("observed_enh") or 0.0)
        n_px = float(p.get("spectral_vetting_plume_pixels") or 0.0)
        len_max = float(p.get("plume_len_max") or 0.0)
        u10 = float(p.get("era5_u_10m") or 0.0)
        v10 = float(p.get("era5_v_10m") or 0.0)
        cid = int(
            round(
                float(
                    p.get("temporal_cluster_index")
                    if p.get("temporal_cluster_index") is not None
                    else -1
                )
            )
        )

        if enh_ppm_m <= 0.0:
            continue

        # 60 m x 60 m EMIT pixel footprint
        if n_px > 0.0:
            area_m2 = n_px * 3600.0
        elif len_max > 60.0:
            area_m2 = 0.35 * (len_max ** 2)
        else:
            area_m2 = 25.0 * 3600.0

        ime_kg = enh_ppm_m * area_m2 * ppm_m_to_kg_m2
        wspd_10m = math.hypot(u10, v10)
        # Varon et al. (2018) IME effective wind speed parameterization: U_eff = 0.34*U10 + 0.44 m/s
        u_eff = 0.34 * wspd_10m + 0.44
        length_m = math.sqrt(area_m2)
        q_kg_hr = (u_eff * ime_kg / length_m) * 3600.0
        event_rates_kghr.append(q_kg_hr)

        if cid >= 0:
            cluster_rates.setdefault(cid, []).append(q_kg_hr)
        else:
            single_source_rates.append(q_kg_hr)

    if not event_rates_kghr:
        raise ValueError("No valid positive IME plume flux estimates computed.")

    peak_event_kghr = max(event_rates_kghr)
    mean_event_kghr = sum(event_rates_kghr) / len(event_rates_kghr)

    # Annualized source emission rates (t CH4 / yr = kg/hr * 8760 / 1000)
    source_annual_tyr = [
        (sum(vals) / len(vals)) * 8.76 for vals in cluster_rates.values()
    ] + [q * 8.76 for q in single_source_rates]

    unique_source_count = len(source_annual_tyr)
    peak_source_annual_tyr = max(source_annual_tyr)
    total_annualized_tyr = sum(source_annual_tyr)

    outputs = [
        ("shanxi_high_confidence_emit_plume_events_2024_2025", float(high_conf_count), "count"),
        ("shanxi_spectrally_vetted_emit_plume_events_2024_2025", float(strict_vetted_count), "count"),
        ("shanxi_nasa_emit_l2b_plume_events_2024", float(l2b_count), "count"),
        ("shanxi_detected_point_sources_count", float(unique_source_count), "count"),
        ("peak_event_scale_emission_rate", peak_event_kghr, "kg/hr"),
        ("mean_event_scale_emission_rate", mean_event_kghr, "kg/hr"),
        ("peak_source_annualized_emission_rate", peak_source_annual_tyr, "t/yr"),
        ("total_sources_annualized_emission_rate", total_annualized_tyr, "t/yr"),
        ("shanxi_tropomi_mean_xch4_2024_2025", s5p_xch4, "ppb"),
    ]

    blocks = [
        f"<RESULT>\n  <VARIABLE_NAME>{k}</VARIABLE_NAME>\n  <VALUE>{v:.2f}</VALUE>\n  <UNITS>{u}</UNITS>\n</RESULT>"
        for k, v, u in outputs
    ]
    result_xml = "\n".join(blocks)

    m = geemap.Map()
    m.setCenter(112.5, 37.5, 7)
    m.addLayer(
        s5p_mean.clip(shanxi_geom),
        {"min": 1880, "max": 1980, "palette": ["#2c7bb6", "#ffffbf", "#d7191c"]},
        "TROPOMI Mean XCH4 (ppb)",
    )

    return result_xml, m
