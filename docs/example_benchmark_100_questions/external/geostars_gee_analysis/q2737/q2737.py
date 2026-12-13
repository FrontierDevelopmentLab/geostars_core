"""GEE analysis for 2016-2018 smallholder cropland extent changes in southern South Sudan."""

from __future__ import annotations

import ee
import geemap


def gee_main(
    cgls_crop_threshold_pct: float = 20.0,
    dw_crop_prob_threshold: float = 0.35,
    scale_m: int = 500,
) -> tuple[str, geemap.Map]:
    """Quantify 2016-2018 active cropland extent and abandonment across Western Equatoria, Central Equatoria, and Lakes.

    Uses verified public GEE datasets:
    - FAO/GAUL_SIMPLIFIED_500m/2025/level1 (South Sudan state boundaries: Western Equatoria, Central Equatoria, Lakes)
    - COPERNICUS/Landcover/100m/Proba-V-C3/Global (annual 100 m crops-coverfraction and discrete cropland 2016, 2017, 2018)
    - GOOGLE/DYNAMICWORLD/V1 (10 m Sentinel-2 growing-season crop probability 2016 vs 2018)
    """
    gaul1 = ee.FeatureCollection("FAO/GAUL_SIMPLIFIED_500m/2025/level1").filter(
        ee.Filter.eq("ISO3_CODE", "SSD")
    )
    target_states = gaul1.filter(
        ee.Filter.Or(
            ee.Filter.stringContains("GAUL1_NAME", "Western Equatoria"),
            ee.Filter.stringContains("GAUL1_NAME", "Central Equatoria"),
            ee.Filter.stringContains("GAUL1_NAME", "Lakes"),
        )
    )

    # Copernicus Global Land Cover 100 m Collection 3 (annual 2016, 2017, 2018)
    cgls_col = ee.ImageCollection("COPERNICUS/Landcover/100m/Proba-V-C3/Global")
    cgls_2016 = cgls_col.filterDate("2016-01-01", "2017-01-01").first()
    cgls_2017 = cgls_col.filterDate("2017-01-01", "2018-01-01").first()
    cgls_2018 = cgls_col.filterDate("2018-01-01", "2019-01-01").first()

    # Fractional cropland cover (0..100%) -> fraction (0..1)
    cf_2016 = cgls_2016.select("crops-coverfraction").divide(100.0)
    cf_2017 = cgls_2017.select("crops-coverfraction").divide(100.0)
    cf_2018 = cgls_2018.select("crops-coverfraction").divide(100.0)

    # Active cropland binary mask (>= threshold % crop fraction OR discrete class 40)
    active_cgls_2016 = (
        cgls_2016.select("crops-coverfraction")
        .gte(cgls_crop_threshold_pct)
        .Or(cgls_2016.select("discrete_classification").eq(40))
    )
    active_cgls_2018 = (
        cgls_2018.select("crops-coverfraction")
        .gte(cgls_crop_threshold_pct)
        .Or(cgls_2018.select("discrete_classification").eq(40))
    )

    # Fractional gross loss (abandonment) and gross gain between 2016 and 2018
    cf_loss_16_18 = cf_2016.subtract(cf_2018).max(0.0)
    cf_gain_16_18 = cf_2018.subtract(cf_2016).max(0.0)
    binary_abandoned_16_18 = active_cgls_2016.And(active_cgls_2018.Not())

    # Sentinel-2 Dynamic World V1 growing-season (April-November) crop probability in 2016 vs 2018
    region_bbox = ee.Geometry.Rectangle([26.0, 3.3, 32.6, 8.0], None, False)
    dw_col = ee.ImageCollection("GOOGLE/DYNAMICWORLD/V1").filterBounds(region_bbox).select("crops")

    dw_2016 = dw_col.filterDate("2016-04-01", "2016-12-01").mean()
    dw_2018 = dw_col.filterDate("2018-04-01", "2018-12-01").mean()
    common_dw_mask = dw_2016.mask().And(dw_2018.mask())

    dw_2016_clean = dw_2016.updateMask(common_dw_mask)
    dw_2018_clean = dw_2018.updateMask(common_dw_mask)

    dw_active_2016 = dw_2016_clean.gte(dw_crop_prob_threshold)
    dw_active_2018 = dw_2018_clean.gte(dw_crop_prob_threshold)
    dw_abandoned_16_18 = dw_active_2016.And(dw_active_2018.Not())
    dw_expanded_16_18 = dw_active_2018.And(dw_active_2016.Not())

    # Multiply all fractional/binary layers by pixelArea (ha) for exact scale-invariant area sums
    ha_pixel = ee.Image.pixelArea().divide(1e4)

    area_bands = (
        ee.Image.cat(
            [
                ee.Image(1.0).rename("state_area_ha"),
                cf_2016.rename("cgls_frac_2016_ha"),
                cf_2017.rename("cgls_frac_2017_ha"),
                cf_2018.rename("cgls_frac_2018_ha"),
                cf_loss_16_18.rename("cgls_frac_loss_ha"),
                cf_gain_16_18.rename("cgls_frac_gain_ha"),
                active_cgls_2016.toFloat().rename("cgls_active_2016_ha"),
                active_cgls_2018.toFloat().rename("cgls_active_2018_ha"),
                binary_abandoned_16_18.toFloat().rename("cgls_abandoned_ha"),
                dw_2016_clean.unmask(0.0).rename("dw_prob_2016_ha"),
                dw_2018_clean.unmask(0.0).rename("dw_prob_2018_ha"),
                dw_active_2016.toFloat().unmask(0.0).rename("dw_active_2016_ha"),
                dw_active_2018.toFloat().unmask(0.0).rename("dw_active_2018_ha"),
                dw_abandoned_16_18.toFloat().unmask(0.0).rename("dw_abandoned_ha"),
                dw_expanded_16_18.toFloat().unmask(0.0).rename("dw_expanded_ha"),
            ]
        )
        .multiply(ha_pixel)
    )

    stats_fc = area_bands.reduceRegions(
        collection=target_states,
        reducer=ee.Reducer.sum(),
        scale=scale_m,
    ).getInfo()

    if stats_fc is None or len(stats_fc.get("features", [])) < 3:
        found = 0 if stats_fc is None else len(stats_fc.get("features", []))
        raise ValueError(f"Expected 3 South Sudan target states from GAUL level1, found {found}")

    by_state: dict[str, dict[str, float]] = {}
    for feat in stats_fc["features"]:
        props = feat["properties"]
        raw_name = str(props.get("GAUL1_NAME", ""))
        if "Western Equatoria" in raw_name:
            key = "western_equatoria"
        elif "Central Equatoria" in raw_name:
            key = "central_equatoria"
        elif "Lakes" in raw_name:
            key = "lakes"
        else:
            continue
        acc = by_state.setdefault(key, {})
        for k, v in props.items():
            if isinstance(v, (int, float)):
                acc[k] = acc.get(k, 0.0) + float(v)

    if len(by_state) < 3:
        raise ValueError(f"Missing one or more target states; matched keys: {list(by_state.keys())}")

    def pct_change(v16: float, v18: float) -> float:
        return ((v18 - v16) / v16 * 100.0) if v16 > 0.0 else 0.0

    def pct_share(part: float, whole: float) -> float:
        return (part / whole * 100.0) if whole > 0.0 else 0.0

    metrics: list[tuple[str, float, str]] = []

    # Aggregate 3-state regional totals
    reg: dict[str, float] = {}
    for st_dict in by_state.values():
        for k, v in st_dict.items():
            reg[k] = reg.get(k, 0.0) + v

    metrics.extend(
        [
            ("three_states_total_area", round(reg["state_area_ha"], 1), "ha"),
            ("three_states_cgls_cropland_2016", round(reg["cgls_frac_2016_ha"], 1), "ha"),
            ("three_states_cgls_cropland_2017", round(reg["cgls_frac_2017_ha"], 1), "ha"),
            ("three_states_cgls_cropland_2018", round(reg["cgls_frac_2018_ha"], 1), "ha"),
            (
                "three_states_cgls_net_cropland_change_2016_2018",
                round(reg["cgls_frac_2018_ha"] - reg["cgls_frac_2016_ha"], 1),
                "ha",
            ),
            (
                "three_states_cgls_net_cropland_change_pct",
                round(pct_change(reg["cgls_frac_2016_ha"], reg["cgls_frac_2018_ha"]), 2),
                "percentage",
            ),
            ("three_states_cgls_gross_cropland_loss_2016_2018", round(reg["cgls_frac_loss_ha"], 1), "ha"),
            ("three_states_cgls_gross_cropland_gain_2016_2018", round(reg["cgls_frac_gain_ha"], 1), "ha"),
            ("three_states_dynamic_world_active_cropland_2016", round(reg["dw_active_2016_ha"], 1), "ha"),
            ("three_states_dynamic_world_active_cropland_2018", round(reg["dw_active_2018_ha"], 1), "ha"),
            (
                "three_states_dynamic_world_net_change_2016_2018",
                round(reg["dw_active_2018_ha"] - reg["dw_active_2016_ha"], 1),
                "ha",
            ),
            (
                "three_states_dynamic_world_net_change_pct",
                round(pct_change(reg["dw_active_2016_ha"], reg["dw_active_2018_ha"]), 2),
                "percentage",
            ),
            ("three_states_dynamic_world_abandoned_2016_2018", round(reg["dw_abandoned_ha"], 1), "ha"),
            (
                "three_states_dynamic_world_abandonment_rate_of_2016_cropland",
                round(pct_share(reg["dw_abandoned_ha"], reg["dw_active_2016_ha"]), 2),
                "percentage",
            ),
            ("three_states_dynamic_world_expanded_2016_2018", round(reg["dw_expanded_ha"], 1), "ha"),
            ("three_states_dynamic_world_prob_weighted_2016", round(reg["dw_prob_2016_ha"], 1), "ha"),
            ("three_states_dynamic_world_prob_weighted_2018", round(reg["dw_prob_2018_ha"], 1), "ha"),
        ]
    )

    for st_key in ("western_equatoria", "central_equatoria", "lakes"):
        sd = by_state[st_key]
        metrics.extend(
            [
                (f"{st_key}_cgls_cropland_2016", round(sd["cgls_frac_2016_ha"], 1), "ha"),
                (f"{st_key}_cgls_cropland_2018", round(sd["cgls_frac_2018_ha"], 1), "ha"),
                (
                    f"{st_key}_cgls_net_change_pct",
                    round(pct_change(sd["cgls_frac_2016_ha"], sd["cgls_frac_2018_ha"]), 2),
                    "percentage",
                ),
                (f"{st_key}_dynamic_world_active_cropland_2016", round(sd["dw_active_2016_ha"], 1), "ha"),
                (f"{st_key}_dynamic_world_active_cropland_2018", round(sd["dw_active_2018_ha"], 1), "ha"),
                (
                    f"{st_key}_dynamic_world_net_change_2016_2018",
                    round(sd["dw_active_2018_ha"] - sd["dw_active_2016_ha"], 1),
                    "ha",
                ),
                (
                    f"{st_key}_dynamic_world_net_change_pct",
                    round(pct_change(sd["dw_active_2016_ha"], sd["dw_active_2018_ha"]), 2),
                    "percentage",
                ),
                (f"{st_key}_dynamic_world_abandoned_2016_2018", round(sd["dw_abandoned_ha"], 1), "ha"),
                (
                    f"{st_key}_dynamic_world_abandonment_rate",
                    round(pct_share(sd["dw_abandoned_ha"], sd["dw_active_2016_ha"]), 2),
                    "percentage",
                ),
            ]
        )

    blocks = []
    for var_name, val, units in metrics:
        blocks.append(
            f"<RESULT>\n  <VARIABLE_NAME>{var_name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        )
    result_xml = "\n".join(blocks)

    m = geemap.Map(center=[5.5, 29.8], zoom=6)
    return result_xml, m
