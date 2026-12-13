"""Global and 40-55N Mollisol cropland 0-20 cm baseline SOC stocks and 1990-2020 ERA5-Land warming rates."""

import ee
import geemap


def gee_main(
    mollisol_code_min: int = 268,
    mollisol_code_max: int = 312,
    reduction_scale_m: int = 20000,
) -> tuple[str, geemap.Map]:
    """Quantify global and 40-55N Mollisol cropland 0-20 cm SOC stocks and 1990-2020 annual warming rates."""
    # Planar geometries for ice-free global land and the 40-55N northern mid-latitude belt
    aoi_global = ee.Geometry.Rectangle([-180.0, -60.0, 180.0, 75.0], "EPSG:4326", False)
    aoi_belt_40_55n = ee.Geometry.Rectangle([-180.0, 40.0, 180.0, 55.0], "EPSG:4326", False)

    # 1. Mollisol cropland mask: USDA Soil Taxonomy Great Groups 268..312 (all 38 -olls great groups) & GFSAD1000 classes 1..5
    soiltax = ee.Image("OpenLandMap/SOL/SOL_GRTGROUP_USDA-SOILTAX_C/v01").select("grtgroup")
    mollisol_mask = soiltax.gte(mollisol_code_min).And(soiltax.lte(mollisol_code_max))

    gfsad = ee.Image("USGS/GFSAD1000_V1").select("landcover")
    cropland_mask = gfsad.gte(1).And(gfsad.lte(5))
    mol_crop_mask = mollisol_mask.And(cropland_mask)

    # 2. Baseline 0-20 cm Soil Organic Carbon stock (Mg C / ha) via trapezoidal integration of 0, 10, 30 cm depths
    # OpenLandMap SOC scale = 5 (g/kg per DN); Bulk Density scale = 10 (kg/m^3 per DN)
    soc_raw = ee.Image("OpenLandMap/SOL/SOL_ORGANIC-CARBON_USDA-6A1C_M/v02")
    bd_raw = ee.Image("OpenLandMap/SOL/SOL_BULKDENS-FINEEARTH_USDA-4A1H_M/v02")

    # Carbon volumetric density rho_c (kg C / m^3) = BD (kg/m^3) * SOC (g/kg) * 1e-3
    rho_0 = bd_raw.select("b0").multiply(10.0).multiply(soc_raw.select("b0").multiply(5.0)).multiply(1e-3)
    rho_10 = bd_raw.select("b10").multiply(10.0).multiply(soc_raw.select("b10").multiply(5.0)).multiply(1e-3)
    rho_30 = bd_raw.select("b30").multiply(10.0).multiply(soc_raw.select("b30").multiply(5.0)).multiply(1e-3)

    # Trapezoidal 0-20 cm stock (Mg C / ha = 10 * kg C / m^2):
    # 10 * [0.05*(rho_0 + rho_10) + 0.05*(rho_10 + 0.5*(rho_10 + rho_30))] = 0.5*rho_0 + 1.25*rho_10 + 0.25*rho_30
    soc_0_20_mg_ha = (
        rho_0.multiply(0.5)
        .add(rho_10.multiply(1.25))
        .add(rho_30.multiply(0.25))
        .rename("soc_0_20_mg_ha")
    )

    # 3. ERA5-Land Monthly Aggregated (1990-2020): annual air (2m) and 0-20 cm soil warming trends
    era5_col = (
        ee.ImageCollection("ECMWF/ERA5_LAND/MONTHLY_AGGR")
        .filterDate("1990-01-01", "2021-01-01")
        .select(["temperature_2m", "soil_temperature_level_1", "soil_temperature_level_2"])
    )

    years = ee.List.sequence(1990, 2020)

    def make_annual(yr_obj: ee.ComputedObject) -> ee.Image:
        yr = ee.Number(yr_obj)
        ann = era5_col.filter(ee.Filter.eq("year", yr)).mean()
        t_yr = ee.Image.constant(yr.subtract(1990.0)).toFloat().rename("t_yr")
        t2m_c = ann.select("temperature_2m").subtract(273.15).toFloat().rename("t2m_c")
        # 0-20 cm soil temp: level 1 covers 0-7 cm (0.35 weight), level 2 covers 7-28 cm -> 7-20 cm (0.65 weight)
        tsoil_c = (
            ann.select("soil_temperature_level_1")
            .multiply(0.35)
            .add(ann.select("soil_temperature_level_2").multiply(0.65))
            .subtract(273.15)
            .toFloat()
            .rename("tsoil_0_20_c")
        )
        return ee.Image.cat([t_yr, t2m_c, tsoil_c])

    annual_col = ee.ImageCollection.fromImages(years.map(make_annual))

    air_fit = annual_col.select(["t_yr", "t2m_c"]).reduce(ee.Reducer.linearFit())
    air_warming_rate = air_fit.select("scale").rename("air_warming_c_yr")

    soil_fit = annual_col.select(["t_yr", "tsoil_0_20_c"]).reduce(ee.Reducer.linearFit())
    soil_warming_rate = soil_fit.select("scale").rename("soil_warming_c_yr")

    mat_1990_2020 = annual_col.select("t2m_c").mean().rename("mat_c")

    # Pixel area in Mha (1 Mha = 1e6 ha = 1e10 m^2) masked to Mollisol croplands
    area_mha = ee.Image.pixelArea().divide(1e10).updateMask(mol_crop_mask).rename("area_mha")

    # EPSG:4326 with GEE's default area-weighted ee.Reducer.mean() and consolidated single getInfo() call
    summary_stack = ee.Image.cat(
        [soc_0_20_mg_ha, air_warming_rate, soil_warming_rate, mat_1990_2020]
    ).updateMask(mol_crop_mask)

    reducer_combined = ee.Reducer.mean().combine(
        reducer2=ee.Reducer.percentile([10, 25, 50, 75, 90]),
        sharedInputs=True,
    )

    global_areas_dict = area_mha.reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=aoi_global,
        crs="EPSG:4326",
        scale=reduction_scale_m,
        maxPixels=1e10,
        bestEffort=True,
    )
    belt_areas_dict = area_mha.reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=aoi_belt_40_55n,
        crs="EPSG:4326",
        scale=reduction_scale_m,
        maxPixels=1e10,
        bestEffort=True,
    )
    global_stats_dict = summary_stack.reduceRegion(
        reducer=reducer_combined,
        geometry=aoi_global,
        crs="EPSG:4326",
        scale=reduction_scale_m,
        maxPixels=1e10,
        bestEffort=True,
    )
    belt_stats_dict = summary_stack.reduceRegion(
        reducer=reducer_combined,
        geometry=aoi_belt_40_55n,
        crs="EPSG:4326",
        scale=reduction_scale_m,
        maxPixels=1e10,
        bestEffort=True,
    )
    spatial_grad_global_dict = (
        ee.Image.cat([mat_1990_2020, soc_0_20_mg_ha])
        .updateMask(mol_crop_mask)
        .reduceRegion(
            reducer=ee.Reducer.linearFit(),
            geometry=aoi_global,
            crs="EPSG:4326",
            scale=reduction_scale_m,
            maxPixels=1e10,
            bestEffort=True,
        )
    )
    spatial_grad_belt_dict = (
        ee.Image.cat([mat_1990_2020, soc_0_20_mg_ha])
        .updateMask(mol_crop_mask)
        .reduceRegion(
            reducer=ee.Reducer.linearFit(),
            geometry=aoi_belt_40_55n,
            crs="EPSG:4326",
            scale=reduction_scale_m,
            maxPixels=1e10,
            bestEffort=True,
        )
    )

    all_res = ee.Dictionary(
        {
            "era5_size": era5_col.size(),
            "global_areas": global_areas_dict,
            "belt_areas": belt_areas_dict,
            "global_stats": global_stats_dict,
            "belt_stats": belt_stats_dict,
            "spatial_grad_global": spatial_grad_global_dict,
            "spatial_grad_belt": spatial_grad_belt_dict,
        }
    ).getInfo()

    if all_res["era5_size"] == 0:
        raise ValueError("Empty ERA5-Land Monthly collection for 1990-2020")

    global_areas = all_res["global_areas"]
    belt_areas = all_res["belt_areas"]
    global_stats = all_res["global_stats"]
    belt_stats = all_res["belt_stats"]
    spatial_grad_global = all_res["spatial_grad_global"]
    spatial_grad_belt = all_res["spatial_grad_belt"]

    glob_area_mha = global_areas.get("area_mha")
    belt_area_mha = belt_areas.get("area_mha")
    glob_soc = global_stats.get("soc_0_20_mg_ha_mean")
    belt_soc = belt_stats.get("soc_0_20_mg_ha_mean")
    glob_warm = global_stats.get("air_warming_c_yr_mean")
    belt_warm = belt_stats.get("air_warming_c_yr_mean")

    if any(v is None for v in [glob_area_mha, belt_area_mha, glob_soc, belt_soc, glob_warm, belt_warm]):
        raise ValueError(f"Missing global or 40-55N Mollisol cropland statistics: {global_stats} / {belt_stats}")

    # Total baseline 0-20 cm SOC pool in Pg C (1 Mha * 1 Mg/ha = 1e6 Mg = 1e12 g = 0.001 Pg C)
    glob_pool_pg = glob_area_mha * glob_soc * 1e-3
    belt_pool_pg = belt_area_mha * belt_soc * 1e-3
    belt_area_share_pct = (belt_area_mha / glob_area_mha) * 100.0

    # Space-for-time thermal SOC benchmark over 30 years (1990-2020)
    glob_dsoc_dt = spatial_grad_global["scale"]
    belt_dsoc_dt = spatial_grad_belt["scale"]
    glob_sft_30yr_mg_ha = glob_dsoc_dt * (glob_warm * 30.0)
    glob_sft_dec_mg_ha = glob_dsoc_dt * (glob_warm * 10.0)
    glob_sft_30yr_pct = (glob_sft_30yr_mg_ha / glob_soc) * 100.0
    glob_sft_dec_pct = (glob_sft_dec_mg_ha / glob_soc) * 100.0

    outputs = [
        ("global_mollisol_cropland_area", round(glob_area_mha, 2), "Mha"),
        ("belt_40_55n_mollisol_cropland_area", round(belt_area_mha, 2), "Mha"),
        ("belt_40_55n_share_of_global_mollisol_cropland", round(belt_area_share_pct, 2), "percentage"),
        ("global_mollisol_cropland_baseline_soc_0_20cm", round(glob_soc, 2), "Mg_C/ha"),
        ("belt_40_55n_mollisol_cropland_baseline_soc_0_20cm", round(belt_soc, 2), "Mg_C/ha"),
        ("global_mollisol_cropland_baseline_soc_pool_0_20cm", round(glob_pool_pg, 3), "Pg_C"),
        ("belt_40_55n_mollisol_cropland_baseline_soc_pool_0_20cm", round(belt_pool_pg, 3), "Pg_C"),
        ("global_mollisol_cropland_air_warming_rate_1990_2020", round(glob_warm, 4), "degC/yr"),
        ("global_mollisol_cropland_air_warming_decade_1990_2020", round(glob_warm * 10.0, 3), "degC/decade"),
        ("global_mollisol_cropland_soil_0_20cm_warming_rate_1990_2020", round(global_stats["soil_warming_c_yr_mean"], 4), "degC/yr"),
        ("belt_40_55n_mollisol_cropland_air_warming_rate_1990_2020", round(belt_warm, 4), "degC/yr"),
        ("belt_40_55n_mollisol_cropland_air_warming_decade_1990_2020", round(belt_warm * 10.0, 3), "degC/decade"),
        ("belt_40_55n_mollisol_cropland_soil_0_20cm_warming_rate_1990_2020", round(belt_stats["soil_warming_c_yr_mean"], 4), "degC/yr"),
        ("global_mollisol_cropland_air_warming_p10_p50_p90_p10", round(global_stats["air_warming_c_yr_p10"], 4), "degC/yr"),
        ("global_mollisol_cropland_air_warming_median", round(global_stats["air_warming_c_yr_p50"], 4), "degC/yr"),
        ("global_mollisol_cropland_air_warming_p90", round(global_stats["air_warming_c_yr_p90"], 4), "degC/yr"),
        ("belt_40_55n_mollisol_cropland_air_warming_p10", round(belt_stats["air_warming_c_yr_p10"], 4), "degC/yr"),
        ("belt_40_55n_mollisol_cropland_air_warming_median", round(belt_stats["air_warming_c_yr_p50"], 4), "degC/yr"),
        ("belt_40_55n_mollisol_cropland_air_warming_p90", round(belt_stats["air_warming_c_yr_p90"], 4), "degC/yr"),
        ("global_spatial_soc_temperature_sensitivity", round(glob_dsoc_dt, 3), "Mg_C/ha/degC"),
        ("belt_40_55n_spatial_soc_temperature_sensitivity", round(belt_dsoc_dt, 3), "Mg_C/ha/degC"),
        ("global_space_for_time_thermal_soc_shift_1990_2020", round(glob_sft_30yr_mg_ha, 3), "Mg_C/ha"),
        ("global_space_for_time_thermal_soc_shift_per_decade", round(glob_sft_dec_mg_ha, 3), "Mg_C/ha/decade"),
        ("global_space_for_time_thermal_soc_shift_pct_1990_2020", round(glob_sft_30yr_pct, 2), "percentage"),
        ("global_space_for_time_thermal_soc_shift_pct_per_decade", round(glob_sft_dec_pct, 2), "percentage"),
    ]

    xml_blocks = []
    for var_name, val, units in outputs:
        xml_blocks.append(
            f"<RESULT>\n  <VARIABLE_NAME>{var_name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        )
    result_xml = "\n".join(xml_blocks)

    m = geemap.Map()
    m.setCenter(20.0, 47.0, 2)
    m.addLayer(
        soc_0_20_mg_ha.updateMask(mol_crop_mask),
        {"min": 20.0, "max": 120.0, "palette": ["ffffcc", "a1dab4", "41b6c4", "2c7fb8", "253494"]},
        "Mollisol Cropland Baseline 0-20 cm SOC (Mg C/ha)",
    )

    return result_xml, m
