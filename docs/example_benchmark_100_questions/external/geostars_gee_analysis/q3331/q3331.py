import ee
import geemap


def gee_main(
    gs_temp_threshold_k: float = 278.15,
    stress_rzsm_cutoff: float = 0.25,
    stress_vpd_cutoff_kpa: float = 0.8,
    analysis_scale_m: float = 111320.0,
) -> tuple[str, geemap.Map]:
    """Quantify global vegetated land fractions where RZSM vs VPD dominates growing-season GPP (2001-2022) and VPD scaling with drought intensity/duration."""
    global_land = ee.Geometry.BBox(-180.0, -60.0, 180.0, 80.0)
    years = ee.List.sequence(2001, 2022)

    # 1. Global vegetated land mask from MODIS IGBP Land Cover (classes 1..14, excluding snow/ice=15, barren=16, water=17)
    lc_2011 = (
        ee.ImageCollection("MODIS/061/MCD12Q1")
        .filterDate("2011-01-01", "2012-01-01")
        .first()
        .select("LC_Type1")
    )

    era_col = ee.ImageCollection("ECMWF/ERA5_LAND/MONTHLY_AGGR").select(
        [
            "volumetric_soil_water_layer_1",
            "volumetric_soil_water_layer_2",
            "volumetric_soil_water_layer_3",
            "temperature_2m",
            "dewpoint_temperature_2m",
        ]
    )
    gpp_col = ee.ImageCollection("MODIS/061/MOD17A3HGF").select("Gpp")

    # 2. Single-pass annual growing-season sufficient statistics (2001-2022)
    def build_annual(yr_num) -> ee.Image:
        yr = ee.Number(yr_num)
        start = ee.Date.fromYMD(yr, 1, 1)
        end = start.advance(1, "year")

        def prep_month(m_img: ee.Image) -> ee.Image:
            t_k = m_img.select("temperature_2m")
            gs_mask = t_k.gt(gs_temp_threshold_k)
            # Depth-weighted 0-100 cm root-zone soil moisture (m^3/m^3)
            rzsm_m = (
                m_img.select("volumetric_soil_water_layer_1")
                .multiply(0.07)
                .add(m_img.select("volumetric_soil_water_layer_2").multiply(0.21))
                .add(m_img.select("volumetric_soil_water_layer_3").multiply(0.72))
                .rename("rzsm")
            )
            # Magnus-Tetens saturation and actual vapor pressure (kPa)
            tc = t_k.subtract(273.15)
            tdc = m_img.select("dewpoint_temperature_2m").subtract(273.15)
            es = tc.multiply(17.27).divide(tc.add(237.3)).exp().multiply(0.61078)
            ea = tdc.multiply(17.27).divide(tdc.add(237.3)).exp().multiply(0.61078)
            vpd_m = es.subtract(ea).max(0.0).rename("vpd")
            stress_m = (
                rzsm_m.lt(stress_rzsm_cutoff)
                .And(vpd_m.gt(stress_vpd_cutoff_kpa))
                .And(gs_mask)
                .toFloat()
                .rename("stress_m")
            )
            return ee.Image.cat(
                [rzsm_m.updateMask(gs_mask), vpd_m.updateMask(gs_mask), stress_m]
            )

        yr_months = era_col.filterDate(start, end).map(prep_month)
        rzsm = yr_months.select("rzsm").mean().rename("rzsm")
        rzsm_min = yr_months.select("rzsm").min().rename("rzsm_min")
        vpd = yr_months.select("vpd").mean().rename("vpd")
        stress_dur = yr_months.select("stress_m").sum().rename("stress_dur")

        gpp = gpp_col.filterDate(start, end).first().multiply(0.0001).rename("gpp")
        t = ee.Image.constant(yr.subtract(2011.5)).toFloat()

        return ee.Image.cat(
            [
                gpp,
                rzsm,
                vpd,
                gpp.multiply(t).rename("t_gpp"),
                rzsm.multiply(t).rename("t_rzsm"),
                vpd.multiply(t).rename("t_vpd"),
                gpp.multiply(gpp).rename("gpp2"),
                rzsm.multiply(rzsm).rename("rzsm2"),
                vpd.multiply(vpd).rename("vpd2"),
                gpp.multiply(rzsm).rename("gpp_rzsm"),
                gpp.multiply(vpd).rename("gpp_vpd"),
                rzsm.multiply(vpd).rename("rzsm_vpd"),
                rzsm_min,
                stress_dur,
            ]
        )

    annual_col = ee.ImageCollection(years.map(build_annual))

    # Single-pass moments across 2001-2022 (mean(t) = 0, mean(t^2) = (22^2 - 1)/12 = 40.25)
    moms = annual_col.select(
        [
            "gpp",
            "rzsm",
            "vpd",
            "t_gpp",
            "t_rzsm",
            "t_vpd",
            "gpp2",
            "rzsm2",
            "vpd2",
            "gpp_rzsm",
            "gpp_vpd",
            "rzsm_vpd",
        ]
    ).mean()
    min_rzsm_22y = annual_col.select("rzsm_min").min()
    max_dur_22y = annual_col.select("stress_dur").max()

    veg_mask = (
        lc_2011.gte(1)
        .And(lc_2011.lte(14))
        .And(moms.select("gpp").gt(0.05))
    )

    # 3. Exact linearly-detrended covariances, variances, and partial correlations
    t2_val = 40.25
    b_gpp = moms.select("t_gpp").divide(t2_val)
    b_rzsm = moms.select("t_rzsm").divide(t2_val)
    b_vpd = moms.select("t_vpd").divide(t2_val)

    var_gpp = (
        moms.select("gpp2")
        .subtract(moms.select("gpp").pow(2))
        .subtract(b_gpp.pow(2).multiply(t2_val))
        .max(1e-8)
    )
    var_rzsm = (
        moms.select("rzsm2")
        .subtract(moms.select("rzsm").pow(2))
        .subtract(b_rzsm.pow(2).multiply(t2_val))
        .max(1e-8)
    )
    var_vpd = (
        moms.select("vpd2")
        .subtract(moms.select("vpd").pow(2))
        .subtract(b_vpd.pow(2).multiply(t2_val))
        .max(1e-8)
    )

    cov_y1 = (
        moms.select("gpp_rzsm")
        .subtract(moms.select("gpp").multiply(moms.select("rzsm")))
        .subtract(b_gpp.multiply(b_rzsm).multiply(t2_val))
    )
    cov_y2 = (
        moms.select("gpp_vpd")
        .subtract(moms.select("gpp").multiply(moms.select("vpd")))
        .subtract(b_gpp.multiply(b_vpd).multiply(t2_val))
    )
    cov_12 = (
        moms.select("rzsm_vpd")
        .subtract(moms.select("rzsm").multiply(moms.select("vpd")))
        .subtract(b_rzsm.multiply(b_vpd).multiply(t2_val))
    )

    r_y1 = cov_y1.divide(var_gpp.multiply(var_rzsm).sqrt()).clamp(-0.999, 0.999)
    r_y2 = cov_y2.divide(var_gpp.multiply(var_vpd).sqrt()).clamp(-0.999, 0.999)
    r_12 = cov_12.divide(var_rzsm.multiply(var_vpd).sqrt()).clamp(-0.999, 0.999)

    denom_1 = (
        ee.Image.constant(1.0)
        .subtract(r_y2.pow(2))
        .multiply(ee.Image.constant(1.0).subtract(r_12.pow(2)))
        .sqrt()
        .max(1e-4)
    )
    denom_2 = (
        ee.Image.constant(1.0)
        .subtract(r_y1.pow(2))
        .multiply(ee.Image.constant(1.0).subtract(r_12.pow(2)))
        .sqrt()
        .max(1e-4)
    )

    abs_rzsm = r_y1.subtract(r_y2.multiply(r_12)).divide(denom_1).abs()
    abs_vpd = r_y2.subtract(r_y1.multiply(r_12)).divide(denom_2).abs()

    rzsm_dom = abs_rzsm.gt(abs_vpd).And(veg_mask)
    vpd_dom = abs_vpd.gte(abs_rzsm).And(veg_mask)

    # 4. Drought intensity (standardized soil moisture deficit Z-score) & drought duration (months) regimes
    std_rzsm_raw = (
        moms.select("rzsm2").subtract(moms.select("rzsm").pow(2)).max(1e-6).sqrt()
    )
    drought_intensity_sd = (
        moms.select("rzsm").subtract(min_rzsm_22y).divide(std_rzsm_raw)
    )

    mild_int = veg_mask.And(drought_intensity_sd.lt(1.8))
    mod_int = veg_mask.And(drought_intensity_sd.gte(1.8)).And(drought_intensity_sd.lt(2.6))
    sev_int = veg_mask.And(drought_intensity_sd.gte(2.6))

    short_dur = veg_mask.And(max_dur_22y.gte(1)).And(max_dur_22y.lte(2))
    med_dur = veg_mask.And(max_dur_22y.gte(3)).And(max_dur_22y.lte(4))
    long_dur = veg_mask.And(max_dur_22y.gte(5))

    area_km2 = ee.Image.pixelArea().divide(1e6).updateMask(veg_mask)

    summary_img = ee.Image.cat(
        [
            area_km2.rename("veg_total"),
            area_km2.updateMask(rzsm_dom).rename("rzsm_dom_area"),
            area_km2.updateMask(vpd_dom).rename("vpd_dom_area"),
            area_km2.updateMask(mild_int).rename("mild_tot"),
            area_km2.updateMask(mild_int.And(vpd_dom)).rename("mild_vpd"),
            area_km2.updateMask(mod_int).rename("mod_tot"),
            area_km2.updateMask(mod_int.And(vpd_dom)).rename("mod_vpd"),
            area_km2.updateMask(sev_int).rename("sev_tot"),
            area_km2.updateMask(sev_int.And(vpd_dom)).rename("sev_vpd"),
            area_km2.updateMask(short_dur).rename("short_tot"),
            area_km2.updateMask(short_dur.And(vpd_dom)).rename("short_vpd"),
            area_km2.updateMask(med_dur).rename("med_tot"),
            area_km2.updateMask(med_dur.And(vpd_dom)).rename("med_vpd"),
            area_km2.updateMask(long_dur).rename("long_tot"),
            area_km2.updateMask(long_dur.And(vpd_dom)).rename("long_vpd"),
        ]
    )

    stats = summary_img.reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=global_land,
        crs="EPSG:4326",
        scale=analysis_scale_m,
        tileScale=4,
        maxPixels=1e9,
        bestEffort=True,
    ).getInfo()

    if stats is None or not stats.get("veg_total"):
        raise ValueError("Failed to compute global vegetated land GPP dominance statistics.")

    veg_tot = float(stats["veg_total"])
    rzsm_pct = 100.0 * float(stats["rzsm_dom_area"]) / veg_tot
    vpd_pct = 100.0 * float(stats["vpd_dom_area"]) / veg_tot

    vpd_mild_pct = 100.0 * float(stats["mild_vpd"]) / max(float(stats["mild_tot"]), 1.0)
    vpd_mod_pct = 100.0 * float(stats["mod_vpd"]) / max(float(stats["mod_tot"]), 1.0)
    vpd_sev_pct = 100.0 * float(stats["sev_vpd"]) / max(float(stats["sev_tot"]), 1.0)

    vpd_short_pct = 100.0 * float(stats["short_vpd"]) / max(float(stats["short_tot"]), 1.0)
    vpd_med_pct = 100.0 * float(stats["med_vpd"]) / max(float(stats["med_tot"]), 1.0)
    vpd_long_pct = 100.0 * float(stats["long_vpd"]) / max(float(stats["long_tot"]), 1.0)

    intensity_change_pp = vpd_sev_pct - vpd_mild_pct
    duration_change_pp = vpd_long_pct - vpd_short_pct

    results = [
        ("rzsm_dominated_vegetated_land_percentage", rzsm_pct, "percentage"),
        ("vpd_dominated_vegetated_land_percentage", vpd_pct, "percentage"),
        ("rzsm_dominated_land_fraction", rzsm_pct / 100.0, "dimensionless"),
        ("vpd_dominated_land_fraction", vpd_pct / 100.0, "dimensionless"),
        ("vpd_dominance_mild_drought_percentage", vpd_mild_pct, "percentage"),
        ("vpd_dominance_moderate_drought_percentage", vpd_mod_pct, "percentage"),
        ("vpd_dominance_severe_drought_percentage", vpd_sev_pct, "percentage"),
        ("vpd_dominance_change_mild_to_severe_drought", intensity_change_pp, "percentage_points"),
        ("vpd_dominance_short_1_2mo_drought_percentage", vpd_short_pct, "percentage"),
        ("vpd_dominance_medium_3_4mo_drought_percentage", vpd_med_pct, "percentage"),
        ("vpd_dominance_prolonged_5plus_mo_drought_percentage", vpd_long_pct, "percentage"),
        ("vpd_dominance_change_short_to_prolonged_drought", duration_change_pp, "percentage_points"),
    ]

    xml_blocks = [
        f"<RESULT>\n  <VARIABLE_NAME>{name}</VARIABLE_NAME>\n  <VALUE>{val:.4f}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        for name, val, units in results
    ]
    result_xml = "\n".join(xml_blocks)

    m = geemap.Map()
    m.setCenter(0.0, 20.0, 2)
    return result_xml, m
