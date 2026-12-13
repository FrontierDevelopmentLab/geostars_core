import ee
import geemap


def gee_main(
    start_year: int = 2001,
    end_year: int = 2016,
    lf_threshold_ha: float = 100.0,
    vlf_threshold_ha: float = 500.0,
    mega_threshold_ha: float = 1000.0,
) -> tuple[str, geemap.Map]:
    """Quantify large wildfire burned-area contribution and meteorological drivers in French Mediterranean regions (2001-2016)."""
    start_date = f"{start_year}-01-01"
    end_date_exclusive = f"{end_year + 1}-01-01"

    med_box = ee.Geometry.Rectangle([2.5, 41.2, 9.8, 45.2])

    gaul1 = ee.FeatureCollection("FAO/GAUL_SIMPLIFIED_500m/2015/level1").filter(
        ee.Filter.eq("ADM0_NAME", "France")
    )
    fr_med_fc = gaul1.filter(
        ee.Filter.Or(
            ee.Filter.stringContains("ADM1_NAME", "Provence"),
            ee.Filter.stringContains("ADM1_NAME", "Languedoc"),
            ee.Filter.stringContains("ADM1_NAME", "Corse"),
        )
    )
    fr_med_geom = fr_med_fc.geometry().simplify(500)

    # 1. GlobFire v2 discrete wildfire events (2001-2016) in French Mediterranean
    start_ms = ee.Date(start_date).millis()
    end_ms = ee.Date(end_date_exclusive).millis()

    def enrich_fire(f: ee.Feature) -> ee.Feature:
        geom = f.geometry()
        area_m2 = geom.area(25)
        area_ha = area_m2.divide(1e4)
        return f.set(
            {
                "area_m2": area_m2,
                "area_ha": area_ha,
                "ymd_idx": ee.Date(f.get("IDate")).format("YYYYMMdd"),
            }
        )

    fires_all = (
        ee.FeatureCollection("JRC/GWIS/GlobFire/v2/FinalPerimeters")
        .filter(ee.Filter.gte("IDate", start_ms))
        .filter(ee.Filter.lt("IDate", end_ms))
        .filterBounds(med_box)
        .map(enrich_fire)
        .filter(ee.Filter.lt("area_m2", 1e11))
        .filterBounds(fr_med_geom)
    )

    fires_100 = fires_all.filter(ee.Filter.gte("area_ha", lf_threshold_ha))
    fires_500 = fires_all.filter(ee.Filter.gte("area_ha", vlf_threshold_ha))
    fires_1000 = fires_all.filter(ee.Filter.gte("area_ha", mega_threshold_ha))

    fire_stats = ee.Dictionary(
        {
            "n_regions": fr_med_fc.size(),
            "n_total": fires_all.size(),
            "area_total_ha": fires_all.aggregate_sum("area_ha"),
            "area_max_ha": fires_all.aggregate_max("area_ha"),
            "n_100": fires_100.size(),
            "area_100_ha": fires_100.aggregate_sum("area_ha"),
            "n_500": fires_500.size(),
            "area_500_ha": fires_500.aggregate_sum("area_ha"),
            "n_1000": fires_1000.size(),
            "area_1000_ha": fires_1000.aggregate_sum("area_ha"),
        }
    ).getInfo()

    if fire_stats is None or int(fire_stats.get("n_regions", 0)) < 3:
        raise ValueError(f"Unexpected French Mediterranean region match: {fire_stats}")
    if int(fire_stats.get("n_total", 0)) == 0:
        raise ValueError("No GlobFire wildfire events found in French Mediterranean (2001-2016).")

    # 2. ESA FireCCI51 250-m monthly burned area cross-check (2001-2016)
    firecci = ee.ImageCollection("ESA/CCI/FireCCI/5_1").filterDate(start_date, end_date_exclusive)

    def prep_firecci(img: ee.Image) -> ee.Image:
        burned = img.select("BurnDate").gt(0).unmask(0)
        return burned.multiply(ee.Image.pixelArea().divide(1e4)).rename("burned_ha").toFloat()

    firecci_sum = firecci.map(prep_firecci).sum()
    firecci_dict = firecci_sum.reduceRegion(
        reducer=ee.Reducer.sum().unweighted(),
        geometry=fr_med_geom,
        scale=250,
        maxPixels=1e10,
        bestEffort=True,
        tileScale=8,
    ).getInfo()
    if firecci_dict is None or firecci_dict.get("burned_ha") is None:
        raise ValueError("Failed to compute FireCCI51 regional burned area.")

    # 3. Meteorological conditions on large-wildfire (>=100 ha) days vs summer (JJA) baseline
    era5_daily = ee.ImageCollection("ECMWF/ERA5_LAND/DAILY_AGGR").filterDate(
        start_date, end_date_exclusive
    )

    matched_days = ee.ImageCollection(
        ee.Join.saveAll("fires").apply(
            primary=era5_daily,
            secondary=fires_100,
            condition=ee.Filter.equals(leftField="system:index", rightField="ymd_idx"),
        )
    )

    def derive_daily_met(img: ee.Image) -> ee.FeatureCollection:
        t_c = img.select("temperature_2m").subtract(273.15).rename("temp_c")
        tmax_c = img.select("temperature_2m_max").subtract(273.15).rename("tmax_c")
        td_c = img.select("dewpoint_temperature_2m").subtract(273.15)

        es = t_c.multiply(17.27).divide(t_c.add(237.3)).exp().multiply(0.6108)
        ea = td_c.multiply(17.27).divide(td_c.add(237.3)).exp().multiply(0.6108)
        rh = ea.divide(es).multiply(100.0).clamp(0.0, 100.0).rename("rh_pct")
        vpd = es.subtract(ea).max(0.0).rename("vpd_kpa")

        u = img.select("u_component_of_wind_10m")
        v = img.select("v_component_of_wind_10m")
        ws_mean = u.hypot(v).rename("wind_mean_ms")

        u_peak = img.select("u_component_of_wind_10m_min").abs().max(
            img.select("u_component_of_wind_10m_max").abs()
        )
        v_peak = img.select("v_component_of_wind_10m_min").abs().max(
            img.select("v_component_of_wind_10m_max").abs()
        )
        ws_peak = u_peak.hypot(v_peak).rename("wind_peak_ms")

        precip_mm = img.select("total_precipitation_sum").multiply(1000.0).rename("precip_mm")
        sm_top = img.select("volumetric_soil_water_layer_1").rename("sm_0_7cm")

        met_img = (
            t_c.addBands(tmax_c)
            .addBands(rh)
            .addBands(vpd)
            .addBands(ws_mean)
            .addBands(ws_peak)
            .addBands(precip_mm)
            .addBands(sm_top)
        )
        pts = ee.FeatureCollection(ee.List(img.get("fires"))).map(
            lambda f: ee.Feature(f.geometry().centroid(50), {"area_ha": f.get("area_ha")})
        )
        return met_img.reduceRegions(
            collection=pts,
            reducer=ee.Reducer.mean(),
            scale=11132,
        )

    lf_met_fc = matched_days.map(derive_daily_met).flatten().filter(
        ee.Filter.notNull(["temp_c", "rh_pct", "vpd_kpa", "wind_peak_ms", "sm_0_7cm"])
    )

    # Summer (June-August) regional climatology from ERA5-Land Monthly Aggregated (2001-2016)
    era5_jja = (
        ee.ImageCollection("ECMWF/ERA5_LAND/MONTHLY_AGGR")
        .filterDate(start_date, end_date_exclusive)
        .filter(ee.Filter.calendarRange(6, 8, "month"))
    )

    def prep_jja(img: ee.Image) -> ee.Image:
        t_c = img.select("temperature_2m").subtract(273.15).rename("temp_c")
        td_c = img.select("dewpoint_temperature_2m").subtract(273.15)
        es = t_c.multiply(17.27).divide(t_c.add(237.3)).exp().multiply(0.6108)
        ea = td_c.multiply(17.27).divide(td_c.add(237.3)).exp().multiply(0.6108)
        rh = ea.divide(es).multiply(100.0).clamp(0.0, 100.0).rename("rh_pct")
        vpd = es.subtract(ea).max(0.0).rename("vpd_kpa")
        ws = img.select("u_component_of_wind_10m").hypot(
            img.select("v_component_of_wind_10m")
        ).rename("wind_mean_ms")
        sm_top = img.select("volumetric_soil_water_layer_1").rename("sm_0_7cm")
        precip_mm_day = (
            img.select("total_precipitation_sum").multiply(1000.0).divide(30.67).rename("precip_mm_day")
        )
        return t_c.addBands(rh).addBands(vpd).addBands(ws).addBands(sm_top).addBands(precip_mm_day)

    jja_clim = era5_jja.map(prep_jja).mean().reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=fr_med_geom,
        scale=11132,
        maxPixels=1e9,
        bestEffort=True,
        tileScale=4,
    )

    met_out = ee.Dictionary(
        {
            "lf_n": lf_met_fc.size(),
            "lf_temp_c": lf_met_fc.aggregate_mean("temp_c"),
            "lf_tmax_c": lf_met_fc.aggregate_mean("tmax_c"),
            "lf_rh_pct": lf_met_fc.aggregate_mean("rh_pct"),
            "lf_vpd_kpa": lf_met_fc.aggregate_mean("vpd_kpa"),
            "lf_wind_mean_ms": lf_met_fc.aggregate_mean("wind_mean_ms"),
            "lf_wind_peak_ms": lf_met_fc.aggregate_mean("wind_peak_ms"),
            "lf_precip_mm": lf_met_fc.aggregate_mean("precip_mm"),
            "lf_sm_0_7cm": lf_met_fc.aggregate_mean("sm_0_7cm"),
            "jja": jja_clim,
        }
    ).getInfo()

    if met_out is None or int(met_out.get("lf_n", 0)) == 0:
        raise ValueError("Failed to retrieve large-wildfire meteorological statistics.")

    n_total = int(fire_stats["n_total"])
    area_total_ha = float(fire_stats["area_total_ha"])
    area_max_ha = float(fire_stats["area_max_ha"])
    n_100 = int(fire_stats["n_100"])
    area_100_ha = float(fire_stats["area_100_ha"])
    n_500 = int(fire_stats["n_500"])
    area_500_ha = float(fire_stats["area_500_ha"])
    n_1000 = int(fire_stats["n_1000"])
    area_1000_ha = float(fire_stats["area_1000_ha"])
    firecci_total_ha = float(firecci_dict["burned_ha"])

    jja = met_out["jja"]
    lf_temp = float(met_out["lf_temp_c"])
    lf_tmax = float(met_out["lf_tmax_c"])
    lf_rh = float(met_out["lf_rh_pct"])
    lf_vpd = float(met_out["lf_vpd_kpa"])
    lf_ws_mean = float(met_out["lf_wind_mean_ms"])
    lf_ws_peak = float(met_out["lf_wind_peak_ms"])
    lf_precip = float(met_out["lf_precip_mm"])
    lf_sm = float(met_out["lf_sm_0_7cm"])

    results = [
        ("total_globfire_wildfire_events", n_total, "count"),
        ("total_globfire_burned_area", round(area_total_ha, 2), "ha"),
        ("total_firecci51_burned_area", round(firecci_total_ha, 2), "ha"),
        ("largest_wildfire_area", round(area_max_ha, 2), "ha"),
        ("large_fires_gte_100ha_count", n_100, "count"),
        ("large_fires_gte_100ha_event_share", round(100.0 * n_100 / n_total, 2), "percentage"),
        ("large_fires_gte_100ha_burned_area", round(area_100_ha, 2), "ha"),
        ("large_fires_gte_100ha_burned_area_share", round(100.0 * area_100_ha / area_total_ha, 2), "percentage"),
        ("very_large_fires_gte_500ha_count", n_500, "count"),
        ("very_large_fires_gte_500ha_event_share", round(100.0 * n_500 / n_total, 2), "percentage"),
        ("very_large_fires_gte_500ha_burned_area", round(area_500_ha, 2), "ha"),
        ("very_large_fires_gte_500ha_burned_area_share", round(100.0 * area_500_ha / area_total_ha, 2), "percentage"),
        ("extreme_fires_gte_1000ha_count", n_1000, "count"),
        ("extreme_fires_gte_1000ha_event_share", round(100.0 * n_1000 / n_total, 2), "percentage"),
        ("extreme_fires_gte_1000ha_burned_area", round(area_1000_ha, 2), "ha"),
        ("extreme_fires_gte_1000ha_burned_area_share", round(100.0 * area_1000_ha / area_total_ha, 2), "percentage"),
        ("large_fire_day_mean_temp_2m", round(lf_temp, 2), "degC"),
        ("large_fire_day_max_temp_2m", round(lf_tmax, 2), "degC"),
        ("large_fire_day_temp_anomaly_vs_jja", round(lf_temp - float(jja["temp_c"]), 2), "degC"),
        ("large_fire_day_relative_humidity", round(lf_rh, 2), "percentage"),
        ("large_fire_day_rh_anomaly_vs_jja", round(lf_rh - float(jja["rh_pct"]), 2), "percentage"),
        ("large_fire_day_vpd", round(lf_vpd, 3), "kPa"),
        ("large_fire_day_vpd_anomaly_vs_jja", round(lf_vpd - float(jja["vpd_kpa"]), 3), "kPa"),
        ("large_fire_day_wind_speed_mean_10m", round(lf_ws_mean, 2), "m/s"),
        ("large_fire_day_wind_speed_peak_10m", round(lf_ws_peak, 2), "m/s"),
        ("large_fire_day_precipitation", round(lf_precip, 3), "mm/day"),
        ("large_fire_day_topsoil_moisture_0_7cm", round(lf_sm, 4), "m^3/m^3"),
        ("large_fire_day_topsoil_moisture_anomaly_vs_jja", round(lf_sm - float(jja["sm_0_7cm"]), 4), "m^3/m^3"),
    ]

    result_xml = "\n".join(
        f"<RESULT>\n  <VARIABLE_NAME>{name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        for name, val, units in results
    )

    m = geemap.Map(center=[43.4, 5.8], zoom=7)
    m.addLayer(fr_med_geom, {"color": "2b8cbe"}, "French Mediterranean Regions")
    m.addLayer(fires_100, {"color": "fd8d3c"}, "Large Wildfires >=100 ha (2001-2016)")
    m.addLayer(fires_500, {"color": "bd0026"}, "Very Large Wildfires >=500 ha (2001-2016)")
    return result_xml, m
