"""GEE analysis for q4437: Ukraine nighttime light drop after 24 Feb 2022 invasion, reduction severity shares, and oblast population correlation."""

import math
import ee
import geemap


def gee_main(
    lit_threshold_nw: float = 1.5,
    significant_drop_pct: float = 25.0,
    severe_drop_pct: float = 50.0,
) -> tuple[str, geemap.Map]:
    """Quantify Ukraine nighttime light area/brightness drop 1 week post-invasion, severity proportions, and oblast correlation."""
    # 1. Ukraine oblasts and national geometry from FAO GAUL 2025 Level-1
    ukr_oblasts = ee.FeatureCollection(
        "FAO/GAUL_SIMPLIFIED_500m/2025/level1"
    ).filter(ee.Filter.eq("ISO3_CODE", "UKR"))
    ukr_geom = ukr_oblasts.geometry()

    # 2. NASA Black Marble VNP46A2 500m daily lunar/BRDF-corrected gap-filled nighttime lights (nW cm^-2 sr^-1)
    ntl_col = (
        ee.ImageCollection("NASA/VIIRS/002/VNP46A2")
        .filterBounds(ukr_geom)
        .select("Gap_Filled_DNB_BRDF_Corrected_NTL")
    )

    # Pre-invasion baseline: 16 Dec 2021 to 23 Feb 2022 (end exclusive 2022-02-24)
    pre_ntl = ntl_col.filterDate("2021-12-16", "2022-02-24").mean().rename("pre_ntl")

    # Exact 1-week post-invasion snapshot (3 March 2022, 7 days after 24 Feb 2022) and first-week mean (25 Feb - 3 Mar 2022)
    day7_ntl = ntl_col.filterDate("2022-03-03", "2022-03-04").mean().rename("day7_ntl")
    week1_ntl = ntl_col.filterDate("2022-02-25", "2022-03-04").mean().rename("week1_ntl")

    # Full post-invasion study period: 24 Feb 2022 through 2 May 2022 (end exclusive 2022-05-03)
    post_ntl = ntl_col.filterDate("2022-02-24", "2022-05-03").mean().rename("post_ntl")

    # 3. Lit masks and pixel area in km^2
    pix_km2 = ee.Image.pixelArea().divide(1e6)
    pre_lit_mask = pre_ntl.gte(lit_threshold_nw)
    day7_lit_mask = day7_ntl.gte(lit_threshold_nw)
    week1_lit_mask = week1_ntl.gte(lit_threshold_nw)
    post_lit_mask = post_ntl.gte(lit_threshold_nw)

    # Relative brightness loss (%) on pre-invasion lit pixels: (pre - target) / pre * 100
    rel_loss_post = (
        pre_ntl.subtract(post_ntl)
        .divide(pre_ntl)
        .multiply(100.0)
        .updateMask(pre_lit_mask)
    )
    rel_loss_day7 = (
        pre_ntl.subtract(day7_ntl)
        .divide(pre_ntl)
        .multiply(100.0)
        .updateMask(pre_lit_mask)
    )

    # Area bands (km^2) for single-pass national area reduction at 500m native scale
    area_stack = ee.Image.cat(
        [
            pix_km2.updateMask(pre_lit_mask).rename("pre_lit_area"),
            pix_km2.updateMask(day7_lit_mask).rename("day7_lit_area"),
            pix_km2.updateMask(week1_lit_mask).rename("week1_lit_area"),
            pix_km2.updateMask(post_lit_mask).rename("post_lit_area"),
            # Post-invasion (24 Feb - 2 May 2022) reduction tiers within pre-invasion lit area
            pix_km2.updateMask(rel_loss_post.gte(significant_drop_pct)).rename("post_sig_ge25_area"),
            pix_km2.updateMask(
                rel_loss_post.gte(significant_drop_pct).And(rel_loss_post.lt(severe_drop_pct))
            ).rename("post_mod_25_50_area"),
            pix_km2.updateMask(rel_loss_post.gte(severe_drop_pct)).rename("post_sev_ge50_area"),
            pix_km2.updateMask(rel_loss_post.gte(75.0)).rename("post_vsev_ge75_area"),
            # One-week post-invasion (3 Mar 2022) reduction tiers within pre-invasion lit area
            pix_km2.updateMask(rel_loss_day7.gte(significant_drop_pct)).rename("day7_sig_ge25_area"),
            pix_km2.updateMask(rel_loss_day7.gte(severe_drop_pct)).rename("day7_sev_ge50_area"),
        ]
    )

    area_stats = area_stack.reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=ukr_geom,
        scale=500,
        maxPixels=1e10,
        bestEffort=True,
        tileScale=4,
    )

    # Mean brightness across pre-invasion lit area and across all Ukraine (nW cm^-2 sr^-1)
    lit_rad_stack = ee.Image.cat([pre_ntl, day7_ntl, week1_ntl, post_ntl]).updateMask(pre_lit_mask)
    all_rad_stack = ee.Image.cat([pre_ntl, day7_ntl, week1_ntl, post_ntl])

    lit_rad_means = lit_rad_stack.reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=ukr_geom,
        scale=500,
        maxPixels=1e10,
        bestEffort=True,
        tileScale=4,
    )
    all_rad_means = all_rad_stack.reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=ukr_geom,
        scale=500,
        maxPixels=1e10,
        bestEffort=True,
        tileScale=4,
    )

    # 4. Oblast-level NTL loss vs pre-war residential population exposure (JRC GHSL 2020, 100m x 100m = 10,000 m^2 cells)
    ghs_pop_2020 = (
        ee.ImageCollection("JRC/GHSL/P2023A/GHS_POP")
        .filterDate("2020-01-01", "2021-01-01")
        .first()
        .select("population_count")
    )
    # Convert 100m x 100m cell inhabitants to density (people/m^2) then multiply by target pixelArea
    pop_mass_conserving = (
        ghs_pop_2020.divide(10000.0).multiply(ee.Image.pixelArea()).rename("pop_count")
    )

    # Radiance-weighted area loss (nW cm^-2 sr^-1 * km^2) and lit-area loss (km^2) per pixel
    rad_loss_flux = pre_ntl.subtract(post_ntl).max(0).multiply(pix_km2).rename("rad_loss_flux")
    sig_loss_km2 = pix_km2.updateMask(rel_loss_post.gte(significant_drop_pct)).unmask(0).rename("sig_loss_km2")

    oblast_stack = ee.Image.cat([rad_loss_flux, sig_loss_km2, pop_mass_conserving])
    oblast_reduced = oblast_stack.reduceRegions(
        collection=ukr_oblasts,
        reducer=ee.Reducer.sum(),
        scale=1000,
        tileScale=4,
    )

    res = ee.Dictionary(
        {
            "areas": area_stats,
            "lit_means": lit_rad_means,
            "all_means": all_rad_means,
            "oblast_rad_loss": oblast_reduced.aggregate_array("rad_loss_flux"),
            "oblast_sig_km2": oblast_reduced.aggregate_array("sig_loss_km2"),
            "oblast_pop": oblast_reduced.aggregate_array("pop_count"),
            "oblast_count": oblast_reduced.size(),
        }
    ).getInfo()

    areas = res["areas"]
    lit_m = res["lit_means"]
    all_m = res["all_means"]

    pre_area = float(areas["pre_lit_area"])
    if pre_area <= 0:
        raise ValueError("Pre-invasion lit area in Ukraine evaluated to zero.")

    day7_area = float(areas["day7_lit_area"])
    week1_area = float(areas["week1_lit_area"])
    post_area = float(areas["post_lit_area"])

    area_drop_day7_pct = (pre_area - day7_area) / pre_area * 100.0
    area_drop_week1_pct = (pre_area - week1_area) / pre_area * 100.0
    area_drop_post_pct = (pre_area - post_area) / pre_area * 100.0

    pre_lit_b = float(lit_m["pre_ntl"])
    day7_lit_b = float(lit_m["day7_ntl"])
    week1_lit_b = float(lit_m["week1_ntl"])
    post_lit_b = float(lit_m["post_ntl"])

    bright_drop_day7_lit_pct = (pre_lit_b - day7_lit_b) / pre_lit_b * 100.0
    bright_drop_week1_lit_pct = (pre_lit_b - week1_lit_b) / pre_lit_b * 100.0
    bright_drop_post_lit_pct = (pre_lit_b - post_lit_b) / pre_lit_b * 100.0

    pre_all_b = float(all_m["pre_ntl"])
    day7_all_b = float(all_m["day7_ntl"])
    bright_drop_day7_national_pct = (pre_all_b - day7_all_b) / pre_all_b * 100.0

    # Proportions of pre-invasion lit area experiencing significant or severe reductions
    post_sig_ge25_pct = float(areas["post_sig_ge25_area"]) / pre_area * 100.0
    post_mod_25_50_pct = float(areas["post_mod_25_50_area"]) / pre_area * 100.0
    post_sev_ge50_pct = float(areas["post_sev_ge50_area"]) / pre_area * 100.0
    post_vsev_ge75_pct = float(areas["post_vsev_ge75_area"]) / pre_area * 100.0

    day7_sig_ge25_pct = float(areas["day7_sig_ge25_area"]) / pre_area * 100.0
    day7_sev_ge50_pct = float(areas["day7_sev_ge50_area"]) / pre_area * 100.0

    # Pearson r across oblasts between NTL loss and pre-war exposed population
    def pearson_r(xs: list[float], ys: list[float]) -> float:
        pairs = [(float(x), float(y)) for x, y in zip(xs, ys) if x is not None and y is not None]
        n = len(pairs)
        if n < 3:
            return 0.0
        mx = sum(p[0] for p in pairs) / n
        my = sum(p[1] for p in pairs) / n
        num = sum((p[0] - mx) * (p[1] - my) for p in pairs)
        den = math.sqrt(sum((p[0] - mx) ** 2 for p in pairs) * sum((p[1] - my) ** 2 for p in pairs))
        return num / den if den > 0 else 0.0

    r_flux_pop = pearson_r(res["oblast_rad_loss"], res["oblast_pop"])
    r_area_pop = pearson_r(res["oblast_sig_km2"], res["oblast_pop"])

    results_list = [
        ("pre_invasion_lit_area", f"{pre_area:.2f}", "km^2"),
        ("one_week_post_invasion_lit_area_2022_03_03", f"{day7_area:.2f}", "km^2"),
        ("lit_area_drop_one_week_post_invasion_pct", f"{area_drop_day7_pct:.2f}", "percentage"),
        ("lit_area_drop_first_week_mean_pct", f"{area_drop_week1_pct:.2f}", "percentage"),
        ("lit_area_drop_full_post_invasion_pct", f"{area_drop_post_pct:.2f}", "percentage"),
        ("pre_invasion_avg_lit_brightness", f"{pre_lit_b:.3f}", "nW/(cm^2*sr)"),
        ("one_week_post_invasion_avg_lit_brightness", f"{day7_lit_b:.3f}", "nW/(cm^2*sr)"),
        ("avg_lit_brightness_drop_one_week_pct", f"{bright_drop_day7_lit_pct:.2f}", "percentage"),
        ("avg_lit_brightness_drop_first_week_mean_pct", f"{bright_drop_week1_lit_pct:.2f}", "percentage"),
        ("avg_national_brightness_drop_one_week_pct", f"{bright_drop_day7_national_pct:.2f}", "percentage"),
        ("avg_lit_brightness_drop_full_post_invasion_pct", f"{bright_drop_post_lit_pct:.2f}", "percentage"),
        ("significant_or_severe_reduction_ge25pct_area_share", f"{post_sig_ge25_pct:.2f}", "percentage"),
        ("significant_moderate_reduction_25_to_50pct_area_share", f"{post_mod_25_50_pct:.2f}", "percentage"),
        ("severe_reduction_ge50pct_area_share", f"{post_sev_ge50_pct:.2f}", "percentage"),
        ("very_severe_blackout_ge75pct_area_share", f"{post_vsev_ge75_pct:.2f}", "percentage"),
        ("one_week_significant_or_severe_reduction_ge25pct_area_share", f"{day7_sig_ge25_pct:.2f}", "percentage"),
        ("one_week_severe_reduction_ge50pct_area_share", f"{day7_sev_ge50_pct:.2f}", "percentage"),
        ("oblast_ntl_radiance_loss_vs_prewar_population_pearson_r", f"{r_flux_pop:.4f}", "dimensionless"),
        ("oblast_ntl_radiance_loss_vs_prewar_population_r2", f"{r_flux_pop ** 2:.4f}", "dimensionless"),
        ("oblast_lit_area_loss_vs_prewar_population_pearson_r", f"{r_area_pop:.4f}", "dimensionless"),
    ]

    xml_blocks = [
        f"<RESULT>\n  <VARIABLE_NAME>{k}</VARIABLE_NAME>\n  <VALUE>{v}</VALUE>\n  <UNITS>{u}</UNITS>\n</RESULT>"
        for k, v, u in results_list
    ]
    result_xml = "\n".join(xml_blocks)

    m = geemap.Map()
    m.setCenter(31.2, 48.5, 6)
    m.addLayer(
        pre_ntl.clip(ukr_geom),
        {"min": 0.5, "max": 15.0, "palette": ["000839", "005082", "ffa41b", "ffffff"]},
        "Pre-invasion Nighttime Lights (16 Dec 2021 - 23 Feb 2022)",
    )
    m.addLayer(
        rel_loss_post.clip(ukr_geom),
        {"min": 0, "max": 80, "palette": ["ffffbf", "fdae61", "f46d43", "d73027", "a50026"]},
        "Post-invasion Relative NTL Reduction (%)",
    )

    return result_xml, m
