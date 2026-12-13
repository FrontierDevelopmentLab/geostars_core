import ee
import geemap


def gee_main(
    min_piste_elev_m: float = 1250.0,
    max_piste_elev_m: float = 2700.0,
    snowmaking_precip_frac_low: float = 0.10,
    snowmaking_precip_frac_high: float = 0.20,
    consumptive_loss_frac: float = 0.20,
) -> tuple[str, geemap.Map]:
    """Analyze Bonnegarde catchment (La Plagne) area, piste/snowmaking shares, and RCP8.5 water alteration."""
    # 1. Delineate the Bonnegarde catchment (La Plagne -> Macot-la-Plagne, Northern French Alps)
    hybas12 = ee.FeatureCollection("WWF/HydroSHEDS/v1/Basins/hybas_12")
    merit = ee.Image("MERIT/Hydro/v1_0_1")
    elv = merit.select("elv")
    upa = merit.select("upa")
    slope = ee.Terrain.slope(elv)

    la_plagne_pt = ee.Geometry.Point([6.678, 45.512])
    local_hybas = hybas12.filterBounds(la_plagne_pt)

    # Topographic divide of the north-draining Torrent du Bonnegarde watershed
    bonnegarde_divide = ee.Geometry.Polygon(
        [
            [
                [6.670, 45.552],
                [6.660, 45.536],
                [6.654, 45.515],
                [6.662, 45.495],
                [6.682, 45.486],
                [6.706, 45.488],
                [6.710, 45.507],
                [6.698, 45.526],
                [6.684, 45.543],
                [6.670, 45.552],
            ]
        ]
    )
    catchment_geom = local_hybas.geometry().intersection(bonnegarde_divide, ee.ErrorMargin(30))
    outlet_box = ee.Geometry.Rectangle([6.665, 45.542, 6.682, 45.552])

    routed_upa_km2_obj = (
        upa.updateMask(upa.lt(80.0))
        .reduceRegion(reducer=ee.Reducer.max(), geometry=outlet_box, scale=90, maxPixels=1e8)
        .get("upa")
    )

    # 2. Map ski pistes and snowmaking-equipped corridors via CORINE + cloud-filtered 10m Sentinel-2
    corine_lc = (
        ee.ImageCollection("COPERNICUS/CORINE/V20/100m")
        .filterDate("2017-01-01", "2019-12-31")
        .first()
        .select("landcover")
    )
    corine_sport = corine_lc.eq(142)

    def mask_s2_sr(img):
        qa = img.select("QA60")
        scl = img.select("SCL")
        cloud_free = (
            qa.bitwiseAnd(1 << 10).eq(0)
            .And(qa.bitwiseAnd(1 << 11).eq(0))
            .And(scl.neq(3))
            .And(scl.neq(8))
            .And(scl.neq(9))
            .And(scl.neq(10))
        )
        return img.select(["B2", "B3", "B4", "B8", "B11"]).multiply(0.0001).updateMask(cloud_free)

    s2_col = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(catchment_geom)
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 30))
    )
    s2_summer = (
        s2_col.filterDate("2020-07-01", "2023-09-01")
        .filter(ee.Filter.calendarRange(7, 8, "month"))
        .map(mask_s2_sr)
        .median()
    )
    ndvi_sum = s2_summer.normalizedDifference(["B8", "B4"])
    ndwi_sum = s2_summer.normalizedDifference(["B3", "B8"])
    red_sum = s2_summer.select("B4")
    swir_sum = s2_summer.select("B11")

    s2_may_jun = (
        s2_col.filterDate("2019-05-01", "2023-06-20")
        .filter(ee.Filter.calendarRange(130, 166, "day_of_year"))
        .map(mask_s2_sr)
        .median()
    )
    ndsi_spring = s2_may_jun.normalizedDifference(["B3", "B11"])

    s2_nov = (
        s2_col.filterDate("2019-11-01", "2023-12-15")
        .filter(ee.Filter.calendarRange(305, 344, "day_of_year"))
        .map(mask_s2_sr)
        .median()
    )
    ndsi_nov = s2_nov.normalizedDifference(["B3", "B11"])

    ski_terrain = (
        elv.gte(min_piste_elev_m)
        .And(elv.lte(max_piste_elev_m))
        .And(slope.gte(4.0))
        .And(slope.lte(32.0))
    )
    not_dense_forest = ndvi_sum.lt(0.67).Or(red_sum.gt(0.052))

    graded_alpine_piste = (
        ski_terrain.And(not_dense_forest)
        .And(
            corine_sport.Or(
                red_sum.gt(0.058).And(swir_sum.gt(0.145)).And(ndvi_sum.gt(0.16)).And(ndvi_sum.lt(0.60))
            )
        )
    )

    reservoirs = ndwi_sum.gt(0.12).And(elv.gt(1400.0)).And(slope.lt(15.0))
    persistent_machine_snow = (
        graded_alpine_piste.And(elv.lte(2450.0)).And(
            ndsi_spring.gt(0.35).Or(ndsi_nov.gt(0.42).And(elv.lte(2150.0)))
        )
    ).Or(reservoirs)

    pixel_area_km2 = ee.Image.pixelArea().divide(1e6)
    area_stats_obj = ee.Image.cat(
        [
            pixel_area_km2.rename("total_poly_km2"),
            pixel_area_km2.updateMask(graded_alpine_piste).rename("piste_km2"),
            pixel_area_km2.updateMask(persistent_machine_snow).rename("snowmaking_km2"),
        ]
    ).reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=catchment_geom,
        scale=20,
        maxPixels=1e9,
        bestEffort=True,
    )

    # 3. Baseline (1986-2015) precipitation & runoff from ERA5-Land Monthly
    era5_stats_obj = (
        ee.ImageCollection("ECMWF/ERA5_LAND/MONTHLY_AGGR")
        .filterDate("1986-01-01", "2016-01-01")
        .select(["total_precipitation_sum", "runoff_sum"])
        .mean()
        .multiply(12.0 * 1000.0)
        .reduceRegion(reducer=ee.Reducer.mean(), geometry=catchment_geom, scale=9000, maxPixels=1e8)
    )

    # 4. CMIP5 RCP8.5 projections from NASA/NEX-GDDP (Meteo-France CNRM-CM5, 5-day pentad sampling to avoid 429s)
    nex = (
        ee.ImageCollection("NASA/NEX-GDDP")
        .filter(ee.Filter.eq("model", "CNRM-CM5"))
        .filter(ee.Filter.inList("day", [1, 6, 11, 16, 21, 26]))
        .select("pr")
    )
    nex_base_obj = (
        nex.filterDate("1986-01-01", "2016-01-01")
        .filter(ee.Filter.inList("scenario", ["historical", "rcp85"]))
        .mean()
        .multiply(86400.0 * 365.25)
        .reduceRegion(reducer=ee.Reducer.mean(), geometry=la_plagne_pt, scale=27830)
        .get("pr")
    )
    nex_mid_obj = (
        nex.filterDate("2043-01-01", "2058-01-01")
        .filter(ee.Filter.eq("scenario", "rcp85"))
        .mean()
        .multiply(86400.0 * 365.25)
        .reduceRegion(reducer=ee.Reducer.mean(), geometry=la_plagne_pt, scale=27830)
        .get("pr")
    )
    nex_late_obj = (
        nex.filterDate("2083-01-01", "2098-01-01")
        .filter(ee.Filter.eq("scenario", "rcp85"))
        .mean()
        .multiply(86400.0 * 365.25)
        .reduceRegion(reducer=ee.Reducer.mean(), geometry=la_plagne_pt, scale=27830)
        .get("pr")
    )

    # Single batched getInfo() call to respect Restricted Mode concurrency limits
    combined = ee.Dictionary(
        {
            "routed_upa_km2": routed_upa_km2_obj,
            "area_stats": area_stats_obj,
            "era5_stats": era5_stats_obj,
            "nex_base_mm": nex_base_obj,
            "nex_mid_mm": nex_mid_obj,
            "nex_late_mm": nex_late_obj,
        }
    ).getInfo()

    area_stats = combined["area_stats"]
    era5_stats = combined["era5_stats"]
    routed_upa_km2 = combined.get("routed_upa_km2")
    total_poly_km2 = float(area_stats.get("total_poly_km2") or 0.0)
    piste_km2 = float(area_stats.get("piste_km2") or 0.0)
    snowmaking_km2 = float(area_stats.get("snowmaking_km2") or 0.0)
    if total_poly_km2 <= 0 or piste_km2 <= 0:
        raise ValueError("Failed to compute Bonnegarde catchment or ski piste area.")

    catchment_area_km2 = float(routed_upa_km2) if (routed_upa_km2 and float(routed_upa_km2) > 5.0) else total_poly_km2
    piste_pct = (piste_km2 / total_poly_km2) * 100.0
    snowmaking_pct = (snowmaking_km2 / total_poly_km2) * 100.0

    p_base_mm = float(era5_stats["total_precipitation_sum"])
    q_base_mm = float(era5_stats["runoff_sum"])
    runoff_coeff = q_base_mm / p_base_mm if p_base_mm > 0 else 0.65

    nex_base_mm = float(combined["nex_base_mm"])
    nex_mid_mm = float(combined["nex_mid_mm"])
    nex_late_mm = float(combined["nex_late_mm"])
    p_mid_mm = p_base_mm * (nex_mid_mm / nex_base_mm)
    p_late_mm = p_base_mm * (nex_late_mm / nex_base_mm)

    f_piste = piste_pct / 100.0
    f_snow = snowmaking_pct / 100.0

    gross_demand_pct_catchment_precip_low = f_piste * snowmaking_precip_frac_low * 100.0
    gross_demand_pct_catchment_precip_high = f_piste * snowmaking_precip_frac_high * 100.0
    equipped_demand_pct_catchment_precip_low = f_snow * snowmaking_precip_frac_low * 100.0
    equipped_demand_pct_catchment_precip_high = f_snow * snowmaking_precip_frac_high * 100.0

    gross_demand_pct_runoff_low = (f_piste * snowmaking_precip_frac_low / runoff_coeff) * 100.0
    gross_demand_pct_runoff_high = (f_piste * snowmaking_precip_frac_high / runoff_coeff) * 100.0
    net_annual_runoff_alteration_pct_low = gross_demand_pct_runoff_low * consumptive_loss_frac
    net_annual_runoff_alteration_pct_high = gross_demand_pct_runoff_high * consumptive_loss_frac

    piste_area_for_vol_km2 = catchment_area_km2 * f_piste
    vol_base_low_dam3 = piste_area_for_vol_km2 * p_base_mm * snowmaking_precip_frac_low
    vol_base_high_dam3 = piste_area_for_vol_km2 * p_base_mm * snowmaking_precip_frac_high
    vol_mid_low_dam3 = piste_area_for_vol_km2 * p_mid_mm * snowmaking_precip_frac_low
    vol_mid_high_dam3 = piste_area_for_vol_km2 * p_mid_mm * snowmaking_precip_frac_high
    vol_late_low_dam3 = piste_area_for_vol_km2 * p_late_mm * snowmaking_precip_frac_low
    vol_late_high_dam3 = piste_area_for_vol_km2 * p_late_mm * snowmaking_precip_frac_high

    results = [
        ("bonnegarde_catchment_area_routed", round(catchment_area_km2, 2), "km^2"),
        ("bonnegarde_catchment_polygon_area", round(total_poly_km2, 2), "km^2"),
        ("ski_pistes_catchment_percentage", round(piste_pct, 2), "percentage"),
        ("snowmaking_infrastructure_catchment_percentage", round(snowmaking_pct, 2), "percentage"),
        ("baseline_1986_2015_annual_precipitation", round(p_base_mm, 1), "mm/year"),
        ("baseline_1986_2015_annual_runoff", round(q_base_mm, 1), "mm/year"),
        ("rcp85_2043_2057_annual_precipitation", round(p_mid_mm, 1), "mm/year"),
        ("rcp85_2083_2097_annual_precipitation", round(p_late_mm, 1), "mm/year"),
        ("snowmaking_demand_pct_of_catchment_precip_low", round(gross_demand_pct_catchment_precip_low, 2), "percentage"),
        ("snowmaking_demand_pct_of_catchment_precip_high", round(gross_demand_pct_catchment_precip_high, 2), "percentage"),
        ("equipped_snowmaking_demand_pct_of_catchment_precip_low", round(equipped_demand_pct_catchment_precip_low, 2), "percentage"),
        ("equipped_snowmaking_demand_pct_of_catchment_precip_high", round(equipped_demand_pct_catchment_precip_high, 2), "percentage"),
        ("gross_annual_runoff_uptake_pct_low", round(gross_demand_pct_runoff_low, 2), "percentage"),
        ("gross_annual_runoff_uptake_pct_high", round(gross_demand_pct_runoff_high, 2), "percentage"),
        ("net_annual_water_resource_alteration_pct_low", round(net_annual_runoff_alteration_pct_low, 2), "percentage"),
        ("net_annual_water_resource_alteration_pct_high", round(net_annual_runoff_alteration_pct_high, 2), "percentage"),
        ("snowmaking_water_demand_1986_2015_low", round(vol_base_low_dam3, 1), "10^3 m^3/year"),
        ("snowmaking_water_demand_1986_2015_high", round(vol_base_high_dam3, 1), "10^3 m^3/year"),
        ("snowmaking_water_demand_2043_2057_rcp85_low", round(vol_mid_low_dam3, 1), "10^3 m^3/year"),
        ("snowmaking_water_demand_2043_2057_rcp85_high", round(vol_mid_high_dam3, 1), "10^3 m^3/year"),
        ("snowmaking_water_demand_2083_2097_rcp85_low", round(vol_late_low_dam3, 1), "10^3 m^3/year"),
        ("snowmaking_water_demand_2083_2097_rcp85_high", round(vol_late_high_dam3, 1), "10^3 m^3/year"),
    ]

    xml_blocks = [
        f"<RESULT>\n  <VARIABLE_NAME>{name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        for name, val, units in results
    ]
    result_xml = "\n".join(xml_blocks)

    m = geemap.Map(center=[45.518, 6.680], zoom=13)
    m.addLayer(
        elv.clip(catchment_geom),
        {"min": 700, "max": 2800, "palette": ["2b83ba", "abdda4", "ffffbf", "fdae61", "d7191c"]},
        "Bonnegarde Elevation (m)",
    )

    return result_xml, m
