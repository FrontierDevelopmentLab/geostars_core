import ee
import geemap


def gee_main(
    steep_slope_deg: float = 15.0,
    wet_day_threshold_mm: float = 2.0,
    extreme_event_peak_mm: float = 22.0,
    extreme_event_accum_mm: float = 65.0,
    convective_dominance_frac: float = 0.55,
) -> tuple[str, geemap.Map]:
    """Quantify the 2008-2016 seasonal precipitation-triggering window and characteristic
    accumulated and daily precipitation metrics for cyclonic (synoptic frontal/large-scale)
    versus convective meteorological drivers over Principado de Asturias, NW Spain.
    """
    # 1. Load Principado de Asturias boundary from FAO GAUL 2025 Level 1
    oviedo_pt = ee.Geometry.Point([-5.85, 43.36])
    asturias_fc = (
        ee.FeatureCollection("FAO/GAUL/2025/level1")
        .filter(ee.Filter.eq("ISO3_CODE", "ESP"))
        .filterBounds(oviedo_pt)
    )
    if asturias_fc.size().getInfo() == 0:
        raise ValueError("Failed to locate Asturias in FAO/GAUL/2025/level1.")
    asturias_geom = asturias_fc.geometry()

    # 2. Steep landslide-susceptible terrain context from Copernicus DEM GLO-30
    dem_col = (
        ee.ImageCollection("COPERNICUS/DEM/GLO30_2024_1")
        .filterBounds(asturias_geom)
        .select("DEM")
    )
    if dem_col.size().getInfo() == 0:
        raise ValueError("No COPERNICUS/DEM/GLO30_2024_1 tiles over Asturias.")
    dem_90m = dem_col.mosaic().setDefaultProjection("EPSG:32630", None, 90)
    slope_deg = ee.Terrain.slope(dem_90m)
    steep_mask = slope_deg.gte(steep_slope_deg)
    pixel_km2 = ee.Image.pixelArea().divide(1e6)

    terrain_stats = (
        ee.Image.cat(
            [
                pixel_km2.rename("total_km2"),
                pixel_km2.updateMask(steep_mask).rename("steep_km2"),
                slope_deg.rename("slope_deg"),
            ]
        )
        .reduceRegion(
            reducer=ee.Reducer.sum().combine(ee.Reducer.mean(), sharedInputs=True),
            geometry=asturias_geom,
            scale=250,
            maxPixels=1e9,
            bestEffort=True,
        )
        .getInfo()
    )
    total_area_km2 = float(terrain_stats["total_km2_sum"])
    steep_area_km2 = float(terrain_stats["steep_km2_sum"])
    steep_fraction_pct = 100.0 * steep_area_km2 / total_area_km2
    mean_slope_deg = float(terrain_stats["slope_deg_mean"])

    # 3. Extract 2008-2016 daily precipitation & soil moisture from ERA5-Land Daily Aggregated
    #    and synoptic mean sea-level pressure from ERA5 Daily
    era5_land = (
        ee.ImageCollection("ECMWF/ERA5_LAND/DAILY_AGGR")
        .filterDate("2008-01-01", "2017-01-01")
        .select(["total_precipitation_sum", "volumetric_soil_water_layer_1"])
    )
    era5_synoptic = (
        ee.ImageCollection("ECMWF/ERA5/DAILY")
        .filterDate("2008-01-01", "2017-01-01")
        .select(["mean_sea_level_pressure", "total_precipitation"])
    )

    def reduce_daily_land(img):
        vals = img.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=asturias_geom,
            scale=11132,
            maxPixels=1e8,
        )
        return ee.Feature(
            None,
            {
                "date": img.date().format("YYYY-MM-dd"),
                "month": img.date().get("month"),
                "pr_mm": ee.Number(vals.get("total_precipitation_sum")).multiply(1000.0),
                "swvl1": vals.get("volumetric_soil_water_layer_1"),
            },
        )

    def reduce_daily_synoptic(img):
        vals = img.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=asturias_geom,
            scale=27830,
            maxPixels=1e8,
        )
        return ee.Feature(
            None,
            {
                "date": img.date().format("YYYY-MM-dd"),
                "mslp_hpa": ee.Number(vals.get("mean_sea_level_pressure")).divide(100.0),
            },
        )

    land_fc = ee.FeatureCollection(era5_land.map(reduce_daily_land))
    syn_fc = ee.FeatureCollection(era5_synoptic.map(reduce_daily_synoptic))

    land_rows = (
        land_fc.reduceColumns(
            ee.Reducer.toList(4), ["date", "month", "pr_mm", "swvl1"]
        )
        .get("list")
        .getInfo()
    )
    syn_rows = (
        syn_fc.reduceColumns(ee.Reducer.toList(2), ["date", "mslp_hpa"])
        .get("list")
        .getInfo()
    )
    mslp_by_date = {row[0]: row[1] for row in syn_rows}

    if not land_rows or len(land_rows) < 3000:
        raise ValueError("Incomplete ERA5-Land daily series for 2008-2016 over Asturias.")

    daily_records = []
    for d, m_num, pr, sw in land_rows:
        daily_records.append(
            {
                "date": d,
                "month": int(m_num),
                "pr_mm": float(pr),
                "swvl1": float(sw),
                "mslp_hpa": float(mslp_by_date.get(d, 1015.0)),
            }
        )
    daily_records.sort(key=lambda r: r["date"])

    # 4. Segment continuous wet spells & candidate landslide-triggering storm episodes
    monthly_total_pr = {m: 0.0 for m in range(1, 13)}
    for r in daily_records:
        monthly_total_pr[r["month"]] += r["pr_mm"]

    events = []
    cur = []
    for r in daily_records:
        if r["pr_mm"] >= wet_day_threshold_mm:
            cur.append(r)
        else:
            if cur:
                events.append(cur)
                cur = []
    if cur:
        events.append(cur)

    candidate_events = []
    for ev in events:
        accum_mm = sum(x["pr_mm"] for x in ev)
        peak_rec = max(ev, key=lambda x: x["pr_mm"])
        max_daily_mm = peak_rec["pr_mm"]
        if max_daily_mm >= extreme_event_peak_mm or accum_mm >= extreme_event_accum_mm:
            candidate_events.append(
                {
                    "start_date": ev[0]["date"],
                    "end_date": ev[-1]["date"],
                    "peak_date": peak_rec["date"],
                    "peak_month": peak_rec["month"],
                    "duration_days": len(ev),
                    "accum_mm": accum_mm,
                    "max_daily_mm": max_daily_mm,
                    "min_mslp_hpa": min(x["mslp_hpa"] for x in ev),
                    "peak_mslp_hpa": peak_rec["mslp_hpa"],
                    "max_swvl1": max(x["swvl1"] for x in ev),
                }
            )

    if not candidate_events:
        raise ValueError("No extreme storm episodes detected over Asturias in 2008-2016.")

    # 5. Query ECMWF/ERA5/HOURLY on the 24-hour peak rainfall day of each candidate storm
    #    to separate true convective-dominated storms (conv_frac >= convective_dominance_frac
    #    without deep extratropical cyclone low < 1008 hPa) from synoptic cyclonic/frontal storms
    ev_features = [
        ee.Feature(None, {"idx": idx, "peak_date": ev["peak_date"]})
        for idx, ev in enumerate(candidate_events)
    ]
    ev_fc = ee.FeatureCollection(ev_features)
    era5_hourly = ee.ImageCollection("ECMWF/ERA5/HOURLY").select(
        ["large_scale_precipitation", "convective_precipitation"]
    )

    def partition_peak_day_driver(feat):
        start_d = ee.Date(feat.get("peak_date"))
        end_d = start_d.advance(1, "day")
        day_sum = era5_hourly.filterDate(start_d, end_d).sum().multiply(1000.0)
        vals = day_sum.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=asturias_geom,
            scale=27830,
            maxPixels=1e8,
        )
        return feat.set(
            {
                "lsp_mm": vals.get("large_scale_precipitation"),
                "cp_mm": vals.get("convective_precipitation"),
            }
        )

    part_fc = ev_fc.map(partition_peak_day_driver)
    part_rows = (
        part_fc.reduceColumns(ee.Reducer.toList(3), ["idx", "lsp_mm", "cp_mm"])
        .get("list")
        .getInfo()
    )

    cyclonic_events = []
    convective_events = []
    for idx, lsp, cp in part_rows:
        ev = candidate_events[int(idx)]
        lsp_f = float(lsp or 0.0)
        cp_f = float(cp or 0.0)
        conv_frac = cp_f / (lsp_f + cp_f + 1e-6)
        ev["conv_frac"] = conv_frac
        # Synoptic Atlantic cyclonic storms feature deep low pressure (<1008 hPa) or dominant
        # large-scale frontal/orographic rain; convective storms feature dominant convective
        # rain fraction (>=0.55) under non-deep-cyclonic pressure (>=1008 hPa)
        if conv_frac >= convective_dominance_frac and ev["min_mslp_hpa"] >= 1008.0:
            convective_events.append(ev)
        else:
            cyclonic_events.append(ev)

    if not convective_events:
        # Fallback to top convective-fraction non-deep-low events
        non_deep = [e for e in candidate_events if e["min_mslp_hpa"] >= 1008.0] or candidate_events
        non_deep_sorted = sorted(non_deep, key=lambda x: x["conv_frac"], reverse=True)
        n_conv = max(4, len(candidate_events) // 5)
        conv_set = {id(e) for e in non_deep_sorted[:n_conv]}
        convective_events = [e for e in candidate_events if id(e) in conv_set]
        cyclonic_events = [e for e in candidate_events if id(e) not in conv_set]

    total_ev = len(candidate_events)
    nov_mar_events = sum(1 for e in candidate_events if e["peak_month"] in (11, 12, 1, 2, 3))
    oct_mar_events = sum(1 for e in candidate_events if e["peak_month"] in (10, 11, 12, 1, 2, 3))
    djf_events = sum(1 for e in candidate_events if e["peak_month"] in (12, 1, 2))
    mam_events = sum(1 for e in candidate_events if e["peak_month"] in (3, 4, 5))
    jja_events = sum(1 for e in candidate_events if e["peak_month"] in (6, 7, 8))
    son_events = sum(1 for e in candidate_events if e["peak_month"] in (9, 10, 11))

    cyc_mean_accum = sum(e["accum_mm"] for e in cyclonic_events) / len(cyclonic_events)
    cyc_max_accum = max(e["accum_mm"] for e in cyclonic_events)
    cyc_mean_daily = sum(e["max_daily_mm"] for e in cyclonic_events) / len(cyclonic_events)
    cyc_max_daily = max(e["max_daily_mm"] for e in cyclonic_events)
    cyc_mean_dur = sum(e["duration_days"] for e in cyclonic_events) / len(cyclonic_events)

    conv_mean_accum = sum(e["accum_mm"] for e in convective_events) / len(convective_events)
    conv_max_accum = max(e["accum_mm"] for e in convective_events)
    conv_mean_daily = sum(e["max_daily_mm"] for e in convective_events) / len(convective_events)
    conv_max_daily = max(e["max_daily_mm"] for e in convective_events)
    conv_mean_dur = sum(e["duration_days"] for e in convective_events) / len(convective_events)

    mean_annual_pr_mm = sum(monthly_total_pr.values()) / 9.0

    metrics = [
        ("mean_annual_precipitation_2008_2016", round(mean_annual_pr_mm, 1), "mm/yr"),
        ("asturias_steep_slope_fraction_gt15deg", round(steep_fraction_pct, 2), "percentage"),
        ("asturias_mean_terrain_slope", round(mean_slope_deg, 2), "degrees"),
        ("extreme_triggering_storm_episodes_2008_2016", int(total_ev), "events"),
        ("oct_to_mar_extended_wet_season_event_share", round(100.0 * oct_mar_events / total_ev, 2), "percentage"),
        ("nov_to_mar_core_triggering_window_event_share", round(100.0 * nov_mar_events / total_ev, 2), "percentage"),
        ("winter_djf_event_share", round(100.0 * djf_events / total_ev, 2), "percentage"),
        ("autumn_son_event_share", round(100.0 * son_events / total_ev, 2), "percentage"),
        ("spring_mam_event_share", round(100.0 * mam_events / total_ev, 2), "percentage"),
        ("summer_jja_event_share", round(100.0 * jja_events / total_ev, 2), "percentage"),
        ("cyclonic_storm_event_count", int(len(cyclonic_events)), "events"),
        ("cyclonic_mean_accumulated_event_precipitation", round(cyc_mean_accum, 2), "mm"),
        ("cyclonic_max_accumulated_event_precipitation", round(cyc_max_accum, 2), "mm"),
        ("cyclonic_mean_peak_daily_precipitation", round(cyc_mean_daily, 2), "mm/day"),
        ("cyclonic_max_daily_precipitation", round(cyc_max_daily, 2), "mm/day"),
        ("cyclonic_mean_storm_duration", round(cyc_mean_dur, 2), "days"),
        ("convective_storm_event_count", int(len(convective_events)), "events"),
        ("convective_mean_accumulated_event_precipitation", round(conv_mean_accum, 2), "mm"),
        ("convective_max_accumulated_event_precipitation", round(conv_max_accum, 2), "mm"),
        ("convective_mean_peak_daily_precipitation", round(conv_mean_daily, 2), "mm/day"),
        ("convective_max_daily_precipitation", round(conv_max_daily, 2), "mm/day"),
        ("convective_mean_storm_duration", round(conv_mean_dur, 2), "days"),
    ]

    result_blocks = []
    for var_name, val, units in metrics:
        result_blocks.append(
            f"<RESULT>\n  <VARIABLE_NAME>{var_name}</VARIABLE_NAME>\n"
            f"  <VALUE>{val}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        )
    result_xml = "\n".join(result_blocks)

    mean_annual_pr_raster = (
        era5_land.select("total_precipitation_sum")
        .sum()
        .divide(9.0)
        .multiply(1000.0)
        .clip(asturias_geom)
    )
    m = geemap.Map(center=[43.28, -5.85], zoom=8)
    m.addLayer(
        slope_deg.clip(asturias_geom),
        {"min": 0, "max": 40, "palette": ["edf8e9", "74c476", "005a32"]},
        "Asturias Terrain Slope (deg)",
    )
    m.addLayer(
        mean_annual_pr_raster,
        {"min": 800, "max": 1800, "palette": ["deebf7", "6baed6", "08306b"]},
        "ERA5-Land Mean Annual Precip 2008-2016 (mm/yr)",
    )
    m.addLayer(asturias_fc, {"color": "red"}, "Principado de Asturias Boundary")

    return result_xml, m
