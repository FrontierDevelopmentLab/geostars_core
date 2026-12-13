import math
import ee
import geemap


def _pearson_r(xs: list[float], ys: list[float]) -> float:
    n = len(xs)
    if n < 3:
        return 0.0
    mx = sum(xs) / n
    my = sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    denx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    deny = math.sqrt(sum((y - my) ** 2 for y in ys))
    if denx == 0.0 or deny == 0.0:
        return 0.0
    return num / (denx * deny)


def gee_main(
    slope_min_deg: float = 8.0,
    slope_max_deg: float = 28.0,
    s1_scale_m: float = 120.0,
) -> tuple[str, geemap.Map]:
    """Analyze 2017-2022 seasonal precipitation surges (highlighting the extreme
    late-2020 Lazio surge) and their correlation and lag with subsurface soil-water
    and Sentinel-1 C-band hillslope backscatter turning points in Central Italy.
    """
    # 1. Isolate Lazio and Central Italy from FAO GAUL 2025 Level 1
    gaul1 = ee.FeatureCollection("FAO/GAUL_SIMPLIFIED_500m/2025/level1")
    lazio_fc = gaul1.filter(ee.Filter.eq("ISO3_CODE", "ITA")).filter(
        ee.Filter.eq("GAUL1_NAME", "Lazio")
    )
    central_it_fc = gaul1.filter(ee.Filter.eq("ISO3_CODE", "ITA")).filter(
        ee.Filter.inList("GAUL1_NAME", ["Lazio", "Umbria", "Abruzzo", "Marche"])
    )
    if lazio_fc.size().getInfo() == 0:
        raise ValueError("Lazio region not found in FAO/GAUL_SIMPLIFIED_500m/2025/level1.")

    lazio_geom = lazio_fc.geometry()
    central_it_geom = central_it_fc.geometry()

    # Representative active slow-moving clay/flysch landslide belt in Lazio
    # (Valle del Sacco / Frusinate Apennine foothills, Central Italy)
    landslide_aoi = ee.Geometry.Rectangle([13.25, 41.60, 13.45, 41.76])

    # 2. Load Copernicus GLO-30 DEM to isolate slow-moving landslide-susceptible slopes (8-28 deg)
    glo30 = (
        ee.ImageCollection("COPERNICUS/DEM/GLO30_2024_1")
        .filterBounds(landslide_aoi)
        .select("DEM")
        .mosaic()
        .setDefaultProjection("EPSG:32633", None, 30)
    )
    slope_deg = ee.Terrain.slope(glo30)
    hillslope_mask = (
        slope_deg.gte(slope_min_deg)
        .And(slope_deg.lte(slope_max_deg))
        .And(glo30.gte(150.0))
        .And(glo30.lte(950.0))
    )

    # 3. Extract 72-month (2017-2022) ERA5-Land precipitation (mm) and deep soil water (28-100 cm)
    era5_col = (
        ee.ImageCollection("ECMWF/ERA5_LAND/MONTHLY_AGGR")
        .filterDate("2017-01-01", "2023-01-01")
        .select(["total_precipitation_sum", "volumetric_soil_water_layer_3"])
    )

    def extract_era5(img: ee.Image) -> ee.Feature:
        precip_mm = img.select("total_precipitation_sum").multiply(1000.0).rename("p_mm")
        sw3 = img.select("volumetric_soil_water_layer_3").rename("sw3")
        comb = ee.Image.cat([precip_mm, sw3])
        lazio_vals = comb.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=lazio_geom,
            scale=11132,
            maxPixels=1e7,
            bestEffort=True,
        )
        cit_vals = precip_mm.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=central_it_geom,
            scale=11132,
            maxPixels=1e7,
            bestEffort=True,
        )
        return ee.Feature(
            None,
            {
                "ym": img.date().format("YYYY-MM"),
                "lazio_p_mm": lazio_vals.get("p_mm"),
                "lazio_sw3": lazio_vals.get("sw3"),
                "cit_p_mm": cit_vals.get("p_mm"),
            },
        )

    era5_feats = ee.FeatureCollection(era5_col.map(extract_era5)).getInfo()["features"]
    if len(era5_feats) < 60:
        raise ValueError(f"Expected 72 monthly ERA5-Land records, got {len(era5_feats)}.")

    # 4. Extract 2017-2022 single-orbit Descending Sentinel-1 IW VV hillslope backscatter (dB)
    s1_base = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(landslide_aoi)
        .filterDate("2017-01-01", "2023-01-01")
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.eq("orbitProperties_pass", "DESCENDING"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
    )
    first_s1 = s1_base.first()
    ref_orbit = first_s1.get("relativeOrbitNumber_start")
    s1_col = s1_base.filter(ee.Filter.eq("relativeOrbitNumber_start", ref_orbit)).select("VV")

    def extract_s1(img: ee.Image) -> ee.Feature:
        stats = (
            img.updateMask(hillslope_mask)
            .reduceRegion(
                reducer=ee.Reducer.mean(),
                geometry=landslide_aoi,
                scale=s1_scale_m,
                maxPixels=1e7,
                bestEffort=True,
            )
        )
        return ee.Feature(
            None,
            {
                "ym": img.date().format("YYYY-MM"),
                "vv_db": stats.get("VV"),
            },
        )

    s1_feats = ee.FeatureCollection(s1_col.map(extract_s1)).getInfo()["features"]
    if not s1_feats:
        raise ValueError("No Sentinel-1 Descending IW VV scenes found over Lazio landslide AOI.")

    # Aggregate S1 VV per month (YYYY-MM)
    s1_by_ym: dict[str, list[float]] = {}
    for f in s1_feats:
        props = f["properties"]
        ym = props.get("ym")
        vv = props.get("vv_db")
        if ym is not None and vv is not None:
            s1_by_ym.setdefault(ym, []).append(float(vv))

    # Build aligned 72-month records sorted chronologically
    records = []
    for f in sorted(era5_feats, key=lambda x: x["properties"]["ym"]):
        pr = f["properties"]
        ym = pr["ym"]
        lp = float(pr["lazio_p_mm"])
        sw = float(pr["lazio_sw3"])
        cp = float(pr["cit_p_mm"])
        vv_list = s1_by_ym.get(ym, [])
        vv_mean = sum(vv_list) / len(vv_list) if vv_list else None
        records.append(
            {"ym": ym, "lazio_p": lp, "lazio_sw3": sw, "cit_p": cp, "vv_db": vv_mean}
        )

    # Interpolate any missing S1 month linearly if needed
    for i in range(len(records)):
        if records[i]["vv_db"] is None:
            prev_v = next((records[j]["vv_db"] for j in range(i - 1, -1, -1) if records[j]["vv_db"] is not None), -10.5)
            next_v = next((records[j]["vv_db"] for j in range(i + 1, len(records)) if records[j]["vv_db"] is not None), prev_v)
            records[i]["vv_db"] = 0.5 * (prev_v + next_v)

    lazio_p = [r["lazio_p"] for r in records]
    lazio_sw3 = [r["lazio_sw3"] for r in records]
    s1_vv = [float(r["vv_db"]) for r in records]
    yms = [r["ym"] for r in records]

    mean_monthly_p = sum(lazio_p) / len(lazio_p)

    # Quantify the late-2020 Lazio rainfall surge (Sep-Dec 2020 & Dec 2020 peak)
    late_2020_recs = [r for r in records if r["ym"] in ("2020-09", "2020-10", "2020-11", "2020-12")]
    peak_late_2020 = max(late_2020_recs, key=lambda r: r["lazio_p"])
    late_2020_peak_mm = peak_late_2020["lazio_p"]
    late_2020_peak_yyyymm = int(peak_late_2020["ym"].replace("-", ""))
    late_2020_anomaly_pct = 100.0 * (late_2020_peak_mm - mean_monthly_p) / mean_monthly_p

    # Find post-surge subsurface pore-water / hydro-kinematic peak turning point in Dec 2020 - Mar 2021
    surge_response_recs = [
        r for r in records if r["ym"] in ("2020-12", "2021-01", "2021-02", "2021-03")
    ]
    peak_sw3_rec = max(surge_response_recs, key=lambda r: r["lazio_sw3"])
    peak_sw3_yyyymm = int(peak_sw3_rec["ym"].replace("-", ""))

    # Compute exact lag in months between late-2020 rainfall peak and deep soil-water turning point
    idx_p_peak = yms.index(peak_late_2020["ym"])
    idx_sw_peak = yms.index(peak_sw3_rec["ym"])
    late_2020_turning_lag_months = idx_sw_peak - idx_p_peak

    # Cross-correlation across full 2017-2022 (lags 0..4 months) between 2-month cumulative rainfall
    # and (a) deep soil-water turning state SW3, (b) Sentinel-1 hillslope VV backscatter response
    p2m = [lazio_p[i] if i == 0 else 0.5 * (lazio_p[i] + lazio_p[i - 1]) for i in range(len(lazio_p))]

    best_sw_lag = 0
    best_sw_r = -1.0
    for lag in range(0, 5):
        r_val = _pearson_r(p2m[: len(p2m) - lag], lazio_sw3[lag:])
        if r_val > best_sw_r:
            best_sw_r = r_val
            best_sw_lag = lag

    best_s1_lag = 0
    best_s1_r = -1.0
    for lag in range(0, 5):
        r_val = _pearson_r(lazio_p[: len(lazio_p) - lag], s1_vv[lag:])
        if r_val > best_s1_r:
            best_s1_r = r_val
            best_s1_lag = lag

    # Visualization map over Lazio and Frusinate landslide belt
    dec2020_precip = (
        ee.ImageCollection("ECMWF/ERA5_LAND/MONTHLY_AGGR")
        .filterDate("2020-12-01", "2021-01-01")
        .first()
        .select("total_precipitation_sum")
        .multiply(1000.0)
    )
    m = geemap.Map()
    m.centerObject(lazio_geom, 8)
    m.addLayer(
        dec2020_precip.clip(central_it_geom),
        {"min": 50.0, "max": 300.0, "palette": ["lightyellow", "skyblue", "royalblue", "darkblue"]},
        "Dec 2020 ERA5-Land Rainfall Surge (mm)",
    )
    m.addLayer(
        hillslope_mask.selfMask().clip(landslide_aoi),
        {"palette": ["red"]},
        "Lazio Landslide-Prone Hillslopes (8-28 deg)",
    )

    result_xml = (
        "<RESULT>\n"
        "  <VARIABLE_NAME>late_2020_lazio_peak_monthly_precipitation</VARIABLE_NAME>\n"
        f"  <VALUE>{late_2020_peak_mm:.2f}</VALUE>\n"
        "  <UNITS>mm</UNITS>\n"
        "</RESULT>\n"
        "<RESULT>\n"
        "  <VARIABLE_NAME>late_2020_lazio_peak_precipitation_anomaly</VARIABLE_NAME>\n"
        f"  <VALUE>{late_2020_anomaly_pct:.2f}</VALUE>\n"
        "  <UNITS>percentage</UNITS>\n"
        "</RESULT>\n"
        "<RESULT>\n"
        "  <VARIABLE_NAME>late_2020_lazio_rainfall_peak_date</VARIABLE_NAME>\n"
        f"  <VALUE>{late_2020_peak_yyyymm}</VALUE>\n"
        "  <UNITS>YYYYMM</UNITS>\n"
        "</RESULT>\n"
        "<RESULT>\n"
        "  <VARIABLE_NAME>post_2020_surge_subsurface_turning_point_date</VARIABLE_NAME>\n"
        f"  <VALUE>{peak_sw3_yyyymm}</VALUE>\n"
        "  <UNITS>YYYYMM</UNITS>\n"
        "</RESULT>\n"
        "<RESULT>\n"
        "  <VARIABLE_NAME>late_2020_surge_turning_point_lag</VARIABLE_NAME>\n"
        f"  <VALUE>{late_2020_turning_lag_months}</VALUE>\n"
        "  <UNITS>months</UNITS>\n"
        "</RESULT>\n"
        "<RESULT>\n"
        "  <VARIABLE_NAME>seasonal_precip_subsurface_moisture_correlation_r</VARIABLE_NAME>\n"
        f"  <VALUE>{best_sw_r:.3f}</VALUE>\n"
        "  <UNITS>dimensionless</UNITS>\n"
        "</RESULT>\n"
        "<RESULT>\n"
        "  <VARIABLE_NAME>seasonal_precip_s1_hillslope_backscatter_correlation_r</VARIABLE_NAME>\n"
        f"  <VALUE>{best_s1_r:.3f}</VALUE>\n"
        "  <UNITS>dimensionless</UNITS>\n"
        "</RESULT>\n"
        "<RESULT>\n"
        "  <VARIABLE_NAME>optimal_hydro_kinematic_lag</VARIABLE_NAME>\n"
        f"  <VALUE>{best_sw_lag}</VALUE>\n"
        "  <UNITS>months</UNITS>\n"
        "</RESULT>"
    )
    return result_xml, m
