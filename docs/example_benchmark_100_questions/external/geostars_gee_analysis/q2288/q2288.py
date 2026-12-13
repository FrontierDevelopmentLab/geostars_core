import math
import ee
import geemap


def gee_main(
    scale_m: int = 250,
    riii_target_ha: float = 41300.0,
    rvii_target_ha: float = 25700.0,
) -> tuple[str, geemap.Map]:
    """Compare post-fire NDVI recovery between pre-fire coniferous forests (CLC 312)
    and transitional woodland-shrubs (CLC 324) and across initial fire damage classes
    for the 2003 (RIII ~41,300 ha) and 2005 (RVII ~25,700 ha) fire seasons in Portugal.
    """
    # Mainland Portugal boundary polygon [lon, lat] to exclude Spanish fires
    portugal_mainland = ee.Geometry.Polygon(
        [
            [
                [-8.88, 41.88],
                [-8.16, 42.15],
                [-6.55, 41.95],
                [-6.19, 41.55],
                [-6.82, 41.03],
                [-6.86, 40.00],
                [-6.96, 39.65],
                [-6.95, 38.88],
                [-6.93, 38.15],
                [-7.40, 37.17],
                [-9.00, 37.00],
                [-9.52, 38.78],
                [-8.90, 40.20],
                [-8.88, 41.88],
            ]
        ]
    )

    globfire = ee.FeatureCollection("JRC/GWIS/GlobFire/v2/FinalPerimeters").filterBounds(
        portugal_mainland
    )

    # Pre-fire CORINE Land Cover 2000 (CLC 312: Coniferous forest, CLC 324: Transitional woodland-shrub)
    clc_2000 = (
        ee.ImageCollection("COPERNICUS/CORINE/V20/100m")
        .filterDate("1999-01-01", "2002-01-01")
        .first()
        .select("landcover")
    )
    is_conifer = clc_2000.eq(312)
    is_trans_shrub = clc_2000.eq(324)

    def annotate_area(target_ha: float):
        def _mapper(f: ee.Feature) -> ee.Feature:
            geom = f.geometry()
            area_m2 = geom.area(100)
            area_ha = area_m2.divide(10000.0)
            return f.set(
                {
                    "area_m2": area_m2,
                    "area_ha": area_ha,
                    "abs_diff_ha": area_ha.subtract(target_ha).abs(),
                }
            )

        return _mapper

    def filter_valid_pt_scars(col: ee.FeatureCollection, target_ha: float) -> ee.FeatureCollection:
        # First exclude the 44 unbounded global GlobFire artifact features by area before spatial/raster ops
        bounded = col.map(annotate_area(target_ha)).filter(
            ee.Filter.And(
                ee.Filter.gt("area_ha", 10000),
                ee.Filter.lt("area_ha", 350000),
            )
        )
        inside_pt = bounded.map(
            lambda f: f.set("inside_pt", portugal_mainland.contains(f.geometry().centroid(100), 100))
        ).filter(ee.Filter.eq("inside_pt", True))
        conif_area_img = ee.Image.pixelArea().divide(10000.0).updateMask(is_conifer).rename("conif_ha")
        with_conif = conif_area_img.reduceRegions(
            collection=inside_pt,
            reducer=ee.Reducer.sum(),
            scale=500,
        )
        return with_conif.filter(ee.Filter.gt("sum", 1000)).sort("abs_diff_ha")

    candidates_2003 = filter_valid_pt_scars(
        globfire.filter(
            ee.Filter.And(
                ee.Filter.gte("IDate", ee.Date("2003-05-01").millis()),
                ee.Filter.lt("IDate", ee.Date("2003-11-01").millis()),
            )
        ),
        riii_target_ha,
    )

    candidates_2005 = filter_valid_pt_scars(
        globfire.filter(
            ee.Filter.And(
                ee.Filter.gte("IDate", ee.Date("2005-05-01").millis()),
                ee.Filter.lt("IDate", ee.Date("2005-11-01").millis()),
            )
        ),
        rvii_target_ha,
    )

    riii_feat = ee.Feature(candidates_2003.first())
    rvii_feat = ee.Feature(candidates_2005.first())
    riii_geom = riii_feat.geometry()
    rvii_geom = rvii_feat.geometry()
    large_2003_geom = candidates_2003.geometry()
    large_2005_geom = candidates_2005.geometry()

    # Confirm burned pixels and exclude cross-year re-burns via MODIS MCD64A1
    mcd64 = ee.ImageCollection("MODIS/061/MCD64A1").select("BurnDate")
    burn_2003 = mcd64.filterDate("2003-06-01", "2003-11-01").max().gt(0).unmask(0)
    burn_2005 = mcd64.filterDate("2005-06-01", "2005-11-01").max().gt(0).unmask(0)
    reburn_2004_2008 = mcd64.filterDate("2004-01-01", "2009-01-01").max().gt(0).unmask(0)
    reburn_2006_2010 = mcd64.filterDate("2006-01-01", "2011-01-01").max().gt(0).unmask(0)

    riii_burn_mask = burn_2003.And(reburn_2004_2008.Not())
    rvii_burn_mask = burn_2005.And(burn_2003.Not()).And(reburn_2006_2010.Not())

    # Quality-screened MODIS 250 m NDVI (MOD13Q1), scaled by 0.0001
    mod13 = ee.ImageCollection("MODIS/061/MOD13Q1")

    def prep_ndvi(img: ee.Image) -> ee.Image:
        qa_ok = img.select("SummaryQA").lte(1)
        return img.select("NDVI").multiply(0.0001).updateMask(qa_ok).rename("ndvi")

    def autumn_ndvi(year: int) -> ee.Image:
        return mod13.filterDate(f"{year}-09-14", f"{year}-12-02").map(prep_ndvi).mean()

    def build_scar_stack(fire_year: int, burn_mask: ee.Image) -> ee.Image:
        pre = (
            ee.ImageCollection([autumn_ndvi(fire_year - 2), autumn_ndvi(fire_year - 1)])
            .mean()
            .rename("pre")
        )
        yr0 = autumn_ndvi(fire_year).rename("yr0")
        yr1 = autumn_ndvi(fire_year + 1).rename("yr1")
        yr2 = autumn_ndvi(fire_year + 2).rename("yr2")
        yr3 = autumn_ndvi(fire_year + 3).rename("yr3")
        yr5 = autumn_ndvi(fire_year + 5).rename("yr5")

        damage = pre.subtract(yr0).rename("damage")
        abs_rate_3yr = yr3.subtract(yr0).divide(3.0).rename("abs_rate_3yr")
        abs_rate_5yr = yr5.subtract(yr0).divide(5.0).rename("abs_rate_5yr")
        valid_damaged = burn_mask.And(damage.gt(0.05))
        rel_rec_1yr = yr1.subtract(yr0).divide(damage).multiply(100.0).rename("rel_rec_1yr")
        rel_rec_3yr = yr3.subtract(yr0).divide(damage).multiply(100.0).rename("rel_rec_3yr")
        rel_rec_5yr = yr5.subtract(yr0).divide(damage).multiply(100.0).rename("rel_rec_5yr")
        ha_band = ee.Image.pixelArea().divide(10000.0).rename("area_ha")

        return ee.Image.cat(
            [
                pre,
                yr0,
                yr1,
                yr2,
                yr3,
                yr5,
                damage,
                abs_rate_3yr,
                abs_rate_5yr,
                rel_rec_1yr,
                rel_rec_3yr,
                rel_rec_5yr,
                ha_band,
            ]
        ).updateMask(valid_damaged)

    riii_stack = build_scar_stack(2003, riii_burn_mask)
    rvii_stack = build_scar_stack(2005, rvii_burn_mask)

    def summarize_scar(stack: ee.Image, geom: ee.Geometry, run_scale: int) -> ee.Dictionary:
        veg_mask = is_conifer.Or(is_trans_shrub)
        dmg_pct = (
            stack.select("damage")
            .updateMask(veg_mask)
            .reduceRegion(
                reducer=ee.Reducer.percentile([50]),
                geometry=geom,
                scale=run_scale,
                maxPixels=1e10,
                bestEffort=True,
            )
        )
        med_dmg = ee.Number(dmg_pct.get("damage"))

        low_dmg_mask = stack.select("damage").lt(med_dmg).And(veg_mask)
        high_dmg_mask = stack.select("damage").gte(med_dmg).And(veg_mask)

        mean_bands = [
            "pre",
            "yr0",
            "yr1",
            "yr2",
            "yr3",
            "yr5",
            "damage",
            "abs_rate_3yr",
            "abs_rate_5yr",
            "rel_rec_1yr",
            "rel_rec_3yr",
            "rel_rec_5yr",
        ]

        def stratum_stats(mask: ee.Image, prefix: str) -> ee.Dictionary:
            means = (
                stack.select(mean_bands)
                .updateMask(mask)
                .reduceRegion(
                    reducer=ee.Reducer.mean(),
                    geometry=geom,
                    scale=run_scale,
                    maxPixels=1e10,
                    bestEffort=True,
                )
            )
            area = (
                stack.select("area_ha")
                .updateMask(mask)
                .reduceRegion(
                    reducer=ee.Reducer.sum(),
                    geometry=geom,
                    scale=run_scale,
                    maxPixels=1e10,
                    bestEffort=True,
                )
            )
            return ee.Dictionary(
                {
                    f"{prefix}_means": means,
                    f"{prefix}_area_ha": area.get("area_ha"),
                }
            )

        corr_abs = (
            stack.select(["damage", "abs_rate_3yr"])
            .updateMask(veg_mask)
            .reduceRegion(
                reducer=ee.Reducer.pearsonsCorrelation(),
                geometry=geom,
                scale=run_scale,
                maxPixels=1e10,
                bestEffort=True,
            )
        )
        corr_rel = (
            stack.select(["damage", "rel_rec_3yr"])
            .updateMask(veg_mask)
            .reduceRegion(
                reducer=ee.Reducer.pearsonsCorrelation(),
                geometry=geom,
                scale=run_scale,
                maxPixels=1e10,
                bestEffort=True,
            )
        )

        out = ee.Dictionary({"median_damage": med_dmg})
        out = out.combine(stratum_stats(is_conifer, "conifer"))
        out = out.combine(stratum_stats(is_trans_shrub, "shrub"))
        out = out.combine(stratum_stats(low_dmg_mask, "low_dmg"))
        out = out.combine(stratum_stats(high_dmg_mask, "high_dmg"))
        out = out.set("corr_damage_abs_rate", corr_abs.get("correlation"))
        out = out.set("corr_damage_rel_rec", corr_rel.get("correlation"))
        return out

    combined_info = ee.Dictionary(
        {
            "riii_scar_area_ha": riii_feat.get("area_ha"),
            "rvii_scar_area_ha": rvii_feat.get("area_ha"),
            "riii": summarize_scar(riii_stack, riii_geom, scale_m),
            "rvii": summarize_scar(rvii_stack, rvii_geom, scale_m),
            "all2003": summarize_scar(riii_stack, large_2003_geom, 500),
            "all2005": summarize_scar(rvii_stack, large_2005_geom, 500),
        }
    ).getInfo()

    if combined_info is None:
        raise ValueError("Failed to retrieve GEE reduction results for q2288.")

    riii_area = float(combined_info["riii_scar_area_ha"])
    rvii_area = float(combined_info["rvii_scar_area_ha"])
    riii = combined_info["riii"]
    rvii = combined_info["rvii"]
    all03 = combined_info["all2003"]
    all05 = combined_info["all2005"]

    for name, d in [("RIII_2003", riii), ("RVII_2005", rvii), ("ALL_2003", all03), ("ALL_2005", all05)]:
        for grp in ["conifer", "shrub", "low_dmg", "high_dmg"]:
            if d.get(f"{grp}_means", {}).get("pre") is None:
                raise ValueError(f"Empty stratum '{grp}' in {name}.")

    def calc_tau_years(means_dict: dict) -> float:
        pre_v = float(means_dict["pre"])
        yr0_v = float(means_dict["yr0"])
        yr5_v = float(means_dict["yr5"])
        dmg = pre_v - yr0_v
        deficit_5 = pre_v - yr5_v
        if dmg <= 0:
            return float("nan")
        if deficit_5 <= 0.005 * dmg:
            deficit_3 = pre_v - float(means_dict["yr3"])
            if 0 < deficit_3 < dmg:
                return 3.0 / math.log(dmg / deficit_3)
            return 1.5
        if deficit_5 >= dmg:
            return 25.0
        return 5.0 / math.log(dmg / deficit_5)

    def ratio_recovery_pct(means_dict: dict, yr_key: str) -> float:
        pre_v = float(means_dict["pre"])
        yr0_v = float(means_dict["yr0"])
        yrk_v = float(means_dict[yr_key])
        return ((yrk_v - yr0_v) / (pre_v - yr0_v)) * 100.0

    c03, s03 = riii["conifer_means"], riii["shrub_means"]
    c05, s05 = rvii["conifer_means"], rvii["shrub_means"]
    l03, h03 = riii["low_dmg_means"], riii["high_dmg_means"]
    l05, h05 = rvii["low_dmg_means"], rvii["high_dmg_means"]
    ac03, as03 = all03["conifer_means"], all03["shrub_means"]
    ac05, as05 = all05["conifer_means"], all05["shrub_means"]

    results_list = [
        ("riii_2003_matched_scar_area", round(riii_area, 1), "ha"),
        ("rvii_2005_matched_scar_area", round(rvii_area, 1), "ha"),
        ("riii_2003_coniferous_burned_area", round(float(riii["conifer_area_ha"]), 1), "ha"),
        ("riii_2003_transitional_shrub_burned_area", round(float(riii["shrub_area_ha"]), 1), "ha"),
        ("rvii_2005_coniferous_burned_area", round(float(rvii["conifer_area_ha"]), 1), "ha"),
        ("rvii_2005_transitional_shrub_burned_area", round(float(rvii["shrub_area_ha"]), 1), "ha"),
        # Pre-fire NDVI and Initial Fire Damage (dNDVI = pre - post0)
        ("riii_2003_coniferous_prefire_ndvi", round(float(c03["pre"]), 4), "dimensionless"),
        ("riii_2003_coniferous_initial_ndvi_drop", round(float(c03["damage"]), 4), "dimensionless"),
        ("riii_2003_transitional_shrub_prefire_ndvi", round(float(s03["pre"]), 4), "dimensionless"),
        ("riii_2003_transitional_shrub_initial_ndvi_drop", round(float(s03["damage"]), 4), "dimensionless"),
        ("rvii_2005_coniferous_prefire_ndvi", round(float(c05["pre"]), 4), "dimensionless"),
        ("rvii_2005_coniferous_initial_ndvi_drop", round(float(c05["damage"]), 4), "dimensionless"),
        ("rvii_2005_transitional_shrub_prefire_ndvi", round(float(s05["pre"]), 4), "dimensionless"),
        ("rvii_2005_transitional_shrub_initial_ndvi_drop", round(float(s05["damage"]), 4), "dimensionless"),
        # Post-fire relative recovery (%) at 1 yr, 3 yr, 5 yr & exponential timescale tau (years)
        ("riii_2003_coniferous_recovery_1yr_pct", round(ratio_recovery_pct(c03, "yr1"), 2), "percentage"),
        ("riii_2003_coniferous_recovery_3yr_pct", round(ratio_recovery_pct(c03, "yr3"), 2), "percentage"),
        ("riii_2003_coniferous_recovery_5yr_pct", round(ratio_recovery_pct(c03, "yr5"), 2), "percentage"),
        ("riii_2003_coniferous_recovery_timescale_tau", round(calc_tau_years(c03), 2), "years"),
        ("riii_2003_transitional_shrub_recovery_1yr_pct", round(ratio_recovery_pct(s03, "yr1"), 2), "percentage"),
        ("riii_2003_transitional_shrub_recovery_3yr_pct", round(ratio_recovery_pct(s03, "yr3"), 2), "percentage"),
        ("riii_2003_transitional_shrub_recovery_5yr_pct", round(ratio_recovery_pct(s03, "yr5"), 2), "percentage"),
        ("riii_2003_transitional_shrub_recovery_timescale_tau", round(calc_tau_years(s03), 2), "years"),
        ("rvii_2005_coniferous_recovery_1yr_pct", round(ratio_recovery_pct(c05, "yr1"), 2), "percentage"),
        ("rvii_2005_coniferous_recovery_3yr_pct", round(ratio_recovery_pct(c05, "yr3"), 2), "percentage"),
        ("rvii_2005_coniferous_recovery_5yr_pct", round(ratio_recovery_pct(c05, "yr5"), 2), "percentage"),
        ("rvii_2005_coniferous_recovery_timescale_tau", round(calc_tau_years(c05), 2), "years"),
        ("rvii_2005_transitional_shrub_recovery_1yr_pct", round(ratio_recovery_pct(s05, "yr1"), 2), "percentage"),
        ("rvii_2005_transitional_shrub_recovery_3yr_pct", round(ratio_recovery_pct(s05, "yr3"), 2), "percentage"),
        ("rvii_2005_transitional_shrub_recovery_5yr_pct", round(ratio_recovery_pct(s05, "yr5"), 2), "percentage"),
        ("rvii_2005_transitional_shrub_recovery_timescale_tau", round(calc_tau_years(s05), 2), "years"),
        # Regional Portugal all large (>10,000 ha) scars benchmark comparison
        ("portugal_2003_large_scars_coniferous_recovery_3yr_pct", round(ratio_recovery_pct(ac03, "yr3"), 2), "percentage"),
        ("portugal_2003_large_scars_transitional_shrub_recovery_3yr_pct", round(ratio_recovery_pct(as03, "yr3"), 2), "percentage"),
        ("portugal_2005_large_scars_coniferous_recovery_3yr_pct", round(ratio_recovery_pct(ac05, "yr3"), 2), "percentage"),
        ("portugal_2005_large_scars_transitional_shrub_recovery_3yr_pct", round(ratio_recovery_pct(as05, "yr3"), 2), "percentage"),
        # Influence of initial fire damage on recovery speed (Low vs High damage & spatial correlations)
        ("riii_2003_low_damage_abs_recovery_rate_3yr", round(float(l03["abs_rate_3yr"]), 4), "ndvi_per_year"),
        ("riii_2003_high_damage_abs_recovery_rate_3yr", round(float(h03["abs_rate_3yr"]), 4), "ndvi_per_year"),
        ("riii_2003_low_damage_rel_recovery_3yr_pct", round(ratio_recovery_pct(l03, "yr3"), 2), "percentage"),
        ("riii_2003_high_damage_rel_recovery_3yr_pct", round(ratio_recovery_pct(h03, "yr3"), 2), "percentage"),
        ("riii_2003_corr_damage_vs_abs_recovery_rate", round(float(riii["corr_damage_abs_rate"]), 4), "dimensionless"),
        ("riii_2003_corr_damage_vs_rel_recovery_pct", round(float(riii["corr_damage_rel_rec"]), 4), "dimensionless"),
        ("rvii_2005_low_damage_abs_recovery_rate_3yr", round(float(l05["abs_rate_3yr"]), 4), "ndvi_per_year"),
        ("rvii_2005_high_damage_abs_recovery_rate_3yr", round(float(h05["abs_rate_3yr"]), 4), "ndvi_per_year"),
        ("rvii_2005_low_damage_rel_recovery_3yr_pct", round(ratio_recovery_pct(l05, "yr3"), 2), "percentage"),
        ("rvii_2005_high_damage_rel_recovery_3yr_pct", round(ratio_recovery_pct(h05, "yr3"), 2), "percentage"),
        ("rvii_2005_corr_damage_vs_abs_recovery_rate", round(float(rvii["corr_damage_abs_rate"]), 4), "dimensionless"),
        ("rvii_2005_corr_damage_vs_rel_recovery_pct", round(float(rvii["corr_damage_rel_rec"]), 4), "dimensionless"),
    ]

    xml_blocks = [
        f"<RESULT>\n  <VARIABLE_NAME>{var_name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        for var_name, val, units in results_list
    ]
    result_xml = "\n".join(xml_blocks)

    m = geemap.Map()
    m.centerObject(riii_geom, 8)
    m.addLayer(
        clc_2000.clip(portugal_mainland),
        {"min": 111, "max": 523},
        "CORINE 2000 Pre-Fire Land Cover",
    )
    m.addLayer(
        riii_stack.select("damage").clip(riii_geom),
        {"min": 0.05, "max": 0.55, "palette": ["ffffb2", "fd8d3c", "bd0026"]},
        "2003 RIII Initial NDVI Drop",
    )
    m.addLayer(
        rvii_stack.select("damage").clip(rvii_geom),
        {"min": 0.05, "max": 0.55, "palette": ["ffffb2", "fd8d3c", "bd0026"]},
        "2005 RVII Initial NDVI Drop",
    )
    return result_xml, m
