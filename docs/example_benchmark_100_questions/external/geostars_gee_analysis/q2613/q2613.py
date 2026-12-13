"""GEE analysis for 2020 Colorado wildfires: burn area, prior treatments/disturbances, and forest composition."""

from __future__ import annotations

import ee
import geemap


def gee_main(
    min_forest_cover_pct: float = 20.0,
    thinning_min_drop_pct: float = 10.0,
    thinning_min_residual_pct: float = 15.0,
    scale_m: int = 90,
) -> tuple[str, geemap.Map]:
    """Quantify burned areas and high-severity burn proportions across stand regimes and forest types.

    Analyzes the 2020 Cameron Peak, East Troublesome, Mullen, and Pine Gulch wildfires using:
    - USFS/GTAC/MTBS/burned_area_boundaries/v1 (2020 fire perimeters and 1984-2019 Wildfire / Prescribed Fire history)
    - USFS/GTAC/MTBS/annual_burn_severity_mosaics/v1 (2020 30m thematic burn severity; class 4 = High Severity)
    - UMD/hansen/global_forest_change_2025_v1_13 (2000 tree cover and 2001-2019 stand-replacing canopy loss)
    - NASA/MEASURES/GFCC/TC/v3 (2000 and 2015 30m Landsat VCF tree canopy cover for partial canopy thinning vs clearcut)
    - LANDFIRE/Vegetation/EVT/v1_4_0 (pre-fire forest composition cohorts)
    """
    # Rectangular AOI covering northern/western Colorado and southern Wyoming (4 vertices -> fast filtering)
    search_aoi = ee.Geometry.Rectangle([-109.2, 39.1, -105.1, 41.4], None, False)

    mtbs_perims = ee.FeatureCollection("USFS/GTAC/MTBS/burned_area_boundaries/v1").filterBounds(search_aoi)

    t_2020_start = 1577836800000
    t_2021_start = 1609459200000

    target_names = ["CAMERON PEAK", "EAST TROUBLESOME", "MULLEN", "PINE GULCH"]
    fires_2020 = mtbs_perims.filter(
        ee.Filter.And(
            ee.Filter.gte("Ig_Date", t_2020_start),
            ee.Filter.lt("Ig_Date", t_2021_start),
            ee.Filter.inList("Incid_Name", target_names),
        )
    )

    def add_area_props(feat: ee.Feature) -> ee.Feature:
        area_m2 = feat.geometry().area(maxError=30)
        return feat.set({"poly_area_ha": area_m2.divide(1e4)})

    fire_list_expr = (
        fires_2020.map(add_area_props)
        .reduceColumns(ee.Reducer.toList(3), ["Incid_Name", "poly_area_ha", "BurnBndAc"])
        .get("list")
    )

    # Rasterize 2020 target fire perimeters directly without expensive polygon union
    in_2020_fires = ee.Image(0).byte().paint(fires_2020, 1).gt(0)

    # Pre-2020 MTBS fire history (1984-2019)
    prior_mtbs = mtbs_perims.filter(ee.Filter.lt("Ig_Date", t_2020_start))
    prior_wildfires = prior_mtbs.filter(ee.Filter.eq("Incid_Type", "Wildfire"))
    prior_rx_fires = prior_mtbs.filter(
        ee.Filter.inList("Incid_Type", ["Prescribed Fire", "Wildland Fire Use"])
    )

    reburned_mask = ee.Image(0).byte().paint(prior_wildfires, 1).gt(0)
    rx_fire_mask = ee.Image(0).byte().paint(prior_rx_fires, 1).gt(0)

    # 2020 MTBS thematic burn severity (1=Unburned/Low, 2=Low, 3=Moderate, 4=High, 5=Increased Greenness)
    sev_2020 = (
        ee.ImageCollection("USFS/GTAC/MTBS/annual_burn_severity_mosaics/v1")
        .filterDate("2020-01-01", "2021-01-01")
        .filterBounds(search_aoi)
        .select("Severity")
        .mosaic()
    )
    valid_sev_mask = in_2020_fires.And(sev_2020.gte(1)).And(sev_2020.lte(5))
    is_high_sev = sev_2020.eq(4)

    # Hansen Global Forest Change v1.13 (2000-2025)
    hansen = ee.Image("UMD/hansen/global_forest_change_2025_v1_13")
    tc2000 = hansen.select("treecover2000")
    lossyear = hansen.select("lossyear")
    pre2020_loss = lossyear.gte(1).And(lossyear.lte(19))

    # NASA GFCC 30m tree canopy cover in 2000 and 2015 (valid range 0..100%)
    gfcc_col = (
        ee.ImageCollection("NASA/MEASURES/GFCC/TC/v3")
        .filterBounds(search_aoi)
        .select("tree_canopy_cover")
    )

    def clean_gfcc(img: ee.Image) -> ee.Image:
        return img.updateMask(img.lte(100))

    gfcc_2000 = gfcc_col.filterDate("2000-01-01", "2001-01-01").map(clean_gfcc).mean().unmask(tc2000)
    gfcc_2015 = gfcc_col.filterDate("2015-01-01", "2016-01-01").map(clean_gfcc).mean().unmask(tc2000)
    canopy_drop_2000_2015 = gfcc_2000.subtract(gfcc_2015)

    # LANDFIRE EVT v1.4.0 pre-fire vegetation composition
    evt = (
        ee.ImageCollection("LANDFIRE/Vegetation/EVT/v1_4_0")
        .filterBounds(search_aoi)
        .select("EVT")
        .mosaic()
    )

    is_lodgepole = evt.eq(3050).Or(evt.eq(3167))
    is_spruce_fir = evt.eq(3055).Or(evt.eq(3056)).Or(evt.eq(3046)).Or(evt.eq(3057))
    is_ponderosa_mc = (
        evt.eq(3054)
        .Or(evt.eq(3117))
        .Or(evt.eq(3051))
        .Or(evt.eq(3052))
        .Or(evt.eq(3049))
        .Or(evt.eq(3045))
        .Or(evt.eq(3047))
        .Or(evt.eq(3053))
        .Or(evt.eq(3166))
    )
    is_pinyon_juniper = evt.eq(3016).Or(evt.eq(3019)).Or(evt.eq(3059)).Or(evt.eq(3119))
    is_aspen = evt.eq(3011).Or(evt.eq(3061)).Or(evt.eq(3009)).Or(evt.eq(3159)).Or(evt.eq(3160))

    comp_group = (
        ee.Image(0)
        .where(is_aspen, 5)
        .where(is_pinyon_juniper, 4)
        .where(is_ponderosa_mc, 3)
        .where(is_spruce_fir, 2)
        .where(is_lodgepole, 1)
    )

    is_forested = (
        comp_group.gt(0)
        .Or(tc2000.gte(min_forest_cover_pct))
        .Or(gfcc_2000.gte(min_forest_cover_pct))
    )

    no_prior_fire = reburned_mask.Not().And(rx_fire_mask.Not())
    clearcut_proxy = is_forested.And(no_prior_fire).And(
        pre2020_loss.Or(
            gfcc_2000.gte(min_forest_cover_pct)
            .And(canopy_drop_2000_2015.gte(25.0))
            .And(gfcc_2015.lt(thinning_min_residual_pct))
        )
    )
    thinned_proxy = (
        is_forested.And(no_prior_fire)
        .And(clearcut_proxy.Not())
        .And(canopy_drop_2000_2015.gte(thinning_min_drop_pct))
        .And(gfcc_2015.gte(thinning_min_residual_pct))
    )

    stand_regime = (
        ee.Image(0)
        .where(is_forested, 1)
        .where(thinned_proxy, 2)
        .where(clearcut_proxy, 3)
        .where(is_forested.And(rx_fire_mask), 4)
        .where(is_forested.And(reburned_mask), 5)
    )

    combo_code = (
        comp_group.multiply(100)
        .add(stand_regime.multiply(10))
        .add(is_high_sev.toInt())
        .updateMask(valid_sev_mask)
        .rename("combo_code")
    )

    area_ha_img = ee.Image.pixelArea().divide(1e4).updateMask(valid_sev_mask).rename("area_ha")

    grouped_expr = (
        area_ha_img.addBands(combo_code)
        .reduceRegion(
            reducer=ee.Reducer.sum().group(groupField=1, groupName="code"),
            geometry=search_aoi,
            scale=scale_m,
            maxPixels=1e10,
            bestEffort=True,
        )
        .get("groups")
    )

    payload = ee.Dictionary(
        {
            "fire_list": fire_list_expr,
            "groups": grouped_expr,
        }
    ).getInfo()

    if payload is None:
        raise ValueError("GEE dictionary evaluation returned None.")

    fire_list = payload.get("fire_list") or []
    if len(fire_list) < 4:
        raise ValueError(f"Expected 4 target 2020 MTBS wildfire perimeters, found {len(fire_list)}")

    per_fire_ha: dict[str, float] = {}
    for name, area_ha, _acres in fire_list:
        per_fire_ha[str(name)] = per_fire_ha.get(str(name), 0.0) + float(area_ha)

    total_perimeter_ha = sum(per_fire_ha.values())
    groups_raw = payload.get("groups") or []
    if len(groups_raw) == 0:
        raise ValueError("Grouped area reduction returned no pixel summaries.")

    total_mapped_burned_ha = 0.0
    total_high_sev_ha = 0.0
    regime_tot_ha = {0: 0.0, 1: 0.0, 2: 0.0, 3: 0.0, 4: 0.0, 5: 0.0}
    regime_hi_ha = {0: 0.0, 1: 0.0, 2: 0.0, 3: 0.0, 4: 0.0, 5: 0.0}

    comp_regime_tot: dict[tuple[int, int], float] = {}
    comp_regime_hi: dict[tuple[int, int], float] = {}

    for item in groups_raw:
        code = int(item["code"])
        ha = float(item["sum"])
        c_grp = code // 100
        s_reg = (code % 100) // 10
        hi = code % 10

        total_mapped_burned_ha += ha
        if hi == 1:
            total_high_sev_ha += ha

        regime_tot_ha[s_reg] = regime_tot_ha.get(s_reg, 0.0) + ha
        if hi == 1:
            regime_hi_ha[s_reg] = regime_hi_ha.get(s_reg, 0.0) + ha

        key = (c_grp, s_reg)
        comp_regime_tot[key] = comp_regime_tot.get(key, 0.0) + ha
        if hi == 1:
            comp_regime_hi[key] = comp_regime_hi.get(key, 0.0) + ha

    def pct(num: float, den: float) -> float:
        return (100.0 * num / den) if den > 0.0 else 0.0

    previously_treated_disturbed_ha = (
        regime_tot_ha[2] + regime_tot_ha[3] + regime_tot_ha[4] + regime_tot_ha[5]
    )
    active_silvicultural_rx_ha = regime_tot_ha[2] + regime_tot_ha[3] + regime_tot_ha[4]
    total_forested_burned_ha = regime_tot_ha[1] + previously_treated_disturbed_ha

    def comp_stats(c_id: int) -> tuple[float, float, float, float]:
        unt_tot = comp_regime_tot.get((c_id, 1), 0.0)
        unt_hi = comp_regime_hi.get((c_id, 1), 0.0)
        trt_tot = sum(comp_regime_tot.get((c_id, r), 0.0) for r in (2, 3, 4, 5))
        trt_hi = sum(comp_regime_hi.get((c_id, r), 0.0) for r in (2, 3, 4, 5))
        unt_p = pct(unt_hi, unt_tot)
        trt_p = pct(trt_hi, trt_tot)
        return unt_tot + trt_tot, unt_p, trt_p, unt_p - trt_p

    lp_ha, lp_unt_hi_pct, lp_trt_hi_pct, lp_diff_pp = comp_stats(1)
    sf_ha, sf_unt_hi_pct, sf_trt_hi_pct, sf_diff_pp = comp_stats(2)
    pm_ha, pm_unt_hi_pct, pm_trt_hi_pct, pm_diff_pp = comp_stats(3)
    pj_ha, pj_unt_hi_pct, pj_trt_hi_pct, pj_diff_pp = comp_stats(4)
    as_ha, as_unt_hi_pct, as_trt_hi_pct, as_diff_pp = comp_stats(5)

    metrics = [
        ("total_perimeter_burned_area", round(total_perimeter_ha, 2), "ha"),
        ("total_perimeter_burned_area_km2", round(total_perimeter_ha / 100.0, 2), "km^2"),
        ("total_mapped_severity_burned_area", round(total_mapped_burned_ha, 2), "ha"),
        ("cameron_peak_burned_area", round(per_fire_ha.get("CAMERON PEAK", 0.0), 2), "ha"),
        ("east_troublesome_burned_area", round(per_fire_ha.get("EAST TROUBLESOME", 0.0), 2), "ha"),
        ("mullen_burned_area", round(per_fire_ha.get("MULLEN", 0.0), 2), "ha"),
        ("pine_gulch_burned_area", round(per_fire_ha.get("PINE GULCH", 0.0), 2), "ha"),
        ("total_forested_burned_area", round(total_forested_burned_ha, 2), "ha"),
        ("previously_treated_or_disturbed_burned_area", round(previously_treated_disturbed_ha, 2), "ha"),
        ("previously_treated_non_reburn_burned_area", round(active_silvicultural_rx_ha, 2), "ha"),
        ("untreated_forest_burned_area", round(regime_tot_ha[1], 2), "ha"),
        ("thinned_stand_burned_area", round(regime_tot_ha[2], 2), "ha"),
        ("clearcut_stand_burned_area", round(regime_tot_ha[3], 2), "ha"),
        ("prescribed_fire_stand_burned_area", round(regime_tot_ha[4], 2), "ha"),
        ("reburned_stand_burned_area", round(regime_tot_ha[5], 2), "ha"),
        ("overall_high_severity_proportion", round(pct(total_high_sev_ha, total_mapped_burned_ha), 2), "percentage"),
        ("untreated_high_severity_proportion", round(pct(regime_hi_ha[1], regime_tot_ha[1]), 2), "percentage"),
        ("thinned_high_severity_proportion", round(pct(regime_hi_ha[2], regime_tot_ha[2]), 2), "percentage"),
        ("clearcut_high_severity_proportion", round(pct(regime_hi_ha[3], regime_tot_ha[3]), 2), "percentage"),
        ("prescribed_fire_high_severity_proportion", round(pct(regime_hi_ha[4], regime_tot_ha[4]), 2), "percentage"),
        ("reburned_high_severity_proportion", round(pct(regime_hi_ha[5], regime_tot_ha[5]), 2), "percentage"),
        ("lodgepole_pine_burned_area", round(lp_ha, 2), "ha"),
        ("lodgepole_pine_untreated_high_severity_proportion", round(lp_unt_hi_pct, 2), "percentage"),
        ("lodgepole_pine_treated_high_severity_proportion", round(lp_trt_hi_pct, 2), "percentage"),
        ("lodgepole_pine_high_severity_reduction", round(lp_diff_pp, 2), "percentage_points"),
        ("spruce_fir_burned_area", round(sf_ha, 2), "ha"),
        ("spruce_fir_untreated_high_severity_proportion", round(sf_unt_hi_pct, 2), "percentage"),
        ("spruce_fir_treated_high_severity_proportion", round(sf_trt_hi_pct, 2), "percentage"),
        ("spruce_fir_high_severity_reduction", round(sf_diff_pp, 2), "percentage_points"),
        ("ponderosa_mixed_conifer_burned_area", round(pm_ha, 2), "ha"),
        ("ponderosa_mixed_conifer_untreated_high_severity_proportion", round(pm_unt_hi_pct, 2), "percentage"),
        ("ponderosa_mixed_conifer_treated_high_severity_proportion", round(pm_trt_hi_pct, 2), "percentage"),
        ("ponderosa_mixed_conifer_high_severity_reduction", round(pm_diff_pp, 2), "percentage_points"),
        ("pinyon_juniper_burned_area", round(pj_ha, 2), "ha"),
        ("pinyon_juniper_untreated_high_severity_proportion", round(pj_unt_hi_pct, 2), "percentage"),
        ("pinyon_juniper_treated_high_severity_proportion", round(pj_trt_hi_pct, 2), "percentage"),
        ("aspen_burned_area", round(as_ha, 2), "ha"),
        ("aspen_untreated_high_severity_proportion", round(as_unt_hi_pct, 2), "percentage"),
        ("aspen_treated_high_severity_proportion", round(as_trt_hi_pct, 2), "percentage"),
    ]

    blocks = []
    for var_name, val, units in metrics:
        blocks.append(
            f"<RESULT>\n  <VARIABLE_NAME>{var_name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        )
    result_xml = "\n".join(blocks)

    m = geemap.Map(center=[40.2, -106.5], zoom=7)
    return result_xml, m
