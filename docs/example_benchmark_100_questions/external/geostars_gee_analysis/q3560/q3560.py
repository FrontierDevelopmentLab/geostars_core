import ee
import geemap


def gee_main(
    canopy_threshold: float = 10.0,
    frontier_loss_threshold: float = 0.02,
    commodity_consolidation_threshold: float = 0.10,
    grid_scale: int = 2000,
) -> tuple[str, geemap.Map]:
    """Quantify 2000-2020 woodland loss across global tropical dry woodlands,
    continental shares of active deforestation frontier area in South America
    versus Africa, and the extent of fragmented smallholder frontiers versus
    rampant commodity-driven frontiers.
    """
    # 1. Tropical dry woodland ecoregions (dry broadleaf forests + tropical savannas)
    ecoregions = ee.FeatureCollection("RESOLVE/ECOREGIONS/2017")
    tdw_biomes = [
        "Tropical & Subtropical Dry Broadleaf Forests",
        "Tropical & Subtropical Grasslands, Savannas & Shrublands",
    ]
    tdw_fc = ecoregions.filter(ee.Filter.inList("BIOME_NAME", tdw_biomes))
    afro_tdw_fc = tdw_fc.filter(ee.Filter.eq("REALM", "Afrotropic"))
    neo_tdw_fc = tdw_fc.filter(ee.Filter.eq("REALM", "Neotropic"))

    # Country mask to isolate South America from Central America/Mexico within Neotropic
    gaul0 = ee.FeatureCollection("FAO/GAUL_SIMPLIFIED_500m/2015/level0")
    sa_countries = [
        "Argentina",
        "Bolivia",
        "Brazil",
        "Chile",
        "Colombia",
        "Ecuador",
        "Falkland Islands (Malvinas)",
        "French Guiana",
        "Guyana",
        "Paraguay",
        "Peru",
        "Suriname",
        "Uruguay",
        "Venezuela",
    ]
    sa_fc = gaul0.filter(ee.Filter.inList("ADM0_NAME", sa_countries))

    tdw_mask = ee.Image(0).byte().paint(tdw_fc, 1)
    afro_mask = ee.Image(0).byte().paint(afro_tdw_fc, 1)
    neo_mask = ee.Image(0).byte().paint(neo_tdw_fc, 1)
    sa_country_mask = ee.Image(0).byte().paint(sa_fc, 1)
    sa_tdw_mask = neo_mask.eq(1).And(sa_country_mask.eq(1))

    # 2. Year-2000 woodland baseline & 2000-2020 subpixel woodland loss (Hansen GFC v1.13)
    gfc = ee.Image("UMD/hansen/global_forest_change_2025_v1_13")
    woodland_2000 = (
        tdw_mask.eq(1)
        .And(gfc.select("datamask").eq(1))
        .And(gfc.select("treecover2000").gte(canopy_threshold))
    )

    # Hansen 'loss' stores subpixel fractional loss (0..1) over 2001-2025 via MEAN pyramid;
    # 'lossyear' stores modal year (1..25) where >=50% cleared, or 0 where <50% cleared.
    loss_year = gfc.select("lossyear")
    temporal_weight = (
        ee.Image(0.80)
        .where(loss_year.gte(1).And(loss_year.lte(20)), 1.0)
        .where(loss_year.gt(20), 0.0)
    )
    loss_frac_2000_2020 = (
        gfc.select("loss").multiply(temporal_weight).updateMask(woodland_2000)
    )

    # 3. Deforestation frontiers & smallholder vs. commodity typology (WRI/GDM 1 km drivers)
    drivers_img = ee.Image(
        "projects/landandcarbon/assets/wri_gdm_drivers_forest_loss_1km/v1_2001_2022"
    )
    drv_class = drivers_img.select("classification")
    prob_shift_cult = drivers_img.select("probability_3").multiply(0.004)

    # Anthropogenic agricultural/commodity conversion classes:
    # 1 = Permanent agriculture, 2 = Hard commodities, 3 = Shifting cultivation
    anthropogenic_deforestation = (
        drv_class.eq(1).Or(drv_class.eq(2)).Or(drv_class.eq(3))
    )
    active_frontier = (
        woodland_2000.And(anthropogenic_deforestation).And(
            loss_frac_2000_2020.gte(frontier_loss_threshold)
        )
    )

    # Rampant commodity-driven frontiers: consolidated commercial agriculture or hard commodities
    rampant_commodity_frontier = active_frontier.And(
        drv_class.eq(2).Or(
            drv_class.eq(1)
            .And(prob_shift_cult.lt(0.15))
            .And(loss_frac_2000_2020.gte(commodity_consolidation_threshold))
        )
    )
    # Fragmented smallholder frontiers: shifting cultivation & diffuse smallholder mosaics
    fragmented_smallholder_frontier = active_frontier.And(
        rampant_commodity_frontier.Not()
    )

    px_km2 = ee.Image.pixelArea().divide(1e6)
    area_stack = ee.Image.cat(
        [
            woodland_2000.multiply(px_km2).rename("baseline_2000_km2"),
            loss_frac_2000_2020.multiply(px_km2).rename("woodland_lost_km2"),
            active_frontier.multiply(px_km2).rename("frontier_total_km2"),
            active_frontier.And(sa_tdw_mask)
            .multiply(px_km2)
            .rename("frontier_sa_km2"),
            active_frontier.And(afro_mask.eq(1))
            .multiply(px_km2)
            .rename("frontier_africa_km2"),
            fragmented_smallholder_frontier.multiply(px_km2).rename(
                "smallholder_frontier_km2"
            ),
            rampant_commodity_frontier.multiply(px_km2).rename(
                "commodity_frontier_km2"
            ),
        ]
    )

    tropical_belt = ee.Geometry.Rectangle([-180.0, -35.5, 180.0, 31.5], None, False)
    stats = area_stack.reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=tropical_belt,
        scale=grid_scale,
        maxPixels=1e10,
        bestEffort=True,
        tileScale=2,
    ).getInfo()

    if not stats:
        raise ValueError("Failed to compute tropical dry woodland statistics.")

    baseline_km2 = float(stats.get("baseline_2000_km2") or 0.0)
    lost_km2 = float(stats.get("woodland_lost_km2") or 0.0)
    frontier_total_km2 = float(stats.get("frontier_total_km2") or 0.0)
    frontier_sa_km2 = float(stats.get("frontier_sa_km2") or 0.0)
    frontier_africa_km2 = float(stats.get("frontier_africa_km2") or 0.0)
    smallholder_km2 = float(stats.get("smallholder_frontier_km2") or 0.0)
    commodity_km2 = float(stats.get("commodity_frontier_km2") or 0.0)

    if baseline_km2 <= 0 or frontier_total_km2 <= 0 or commodity_km2 <= 0:
        raise ValueError("Unexpected zero area in tropical dry woodland metrics.")

    loss_pct = 100.0 * lost_km2 / baseline_km2
    sa_frontier_pct = 100.0 * frontier_sa_km2 / frontier_total_km2
    africa_frontier_pct = 100.0 * frontier_africa_km2 / frontier_total_km2
    smallholder_to_commodity_ratio = smallholder_km2 / commodity_km2

    outputs = [
        ("tropical_dry_woodland_baseline_2000_area", baseline_km2, "km^2"),
        ("tropical_dry_woodland_area_lost_2000_2020", lost_km2, "km^2"),
        ("tropical_dry_woodland_loss_percentage_2000_2020", loss_pct, "percentage"),
        ("total_deforestation_frontier_area", frontier_total_km2, "km^2"),
        ("south_america_deforestation_frontier_percentage", sa_frontier_pct, "percentage"),
        ("africa_deforestation_frontier_percentage", africa_frontier_pct, "percentage"),
        ("fragmented_smallholder_frontier_area", smallholder_km2, "km^2"),
        ("rampant_commodity_driven_frontier_area", commodity_km2, "km^2"),
        ("smallholder_to_commodity_frontier_area_ratio", smallholder_to_commodity_ratio, "dimensionless"),
    ]

    blocks = [
        f"<RESULT>\n  <VARIABLE_NAME>{k}</VARIABLE_NAME>\n  <VALUE>{v:.2f}</VALUE>\n  <UNITS>{u}</UNITS>\n</RESULT>"
        for k, v, u in outputs
    ]
    result_xml = "\n".join(blocks)

    m = geemap.Map()
    m.setCenter(15.0, -10.0, 2)
    m.addLayer(
        fragmented_smallholder_frontier.selfMask(),
        {"palette": ["#fdae61"]},
        "Fragmented Smallholder Frontiers",
    )
    m.addLayer(
        rampant_commodity_frontier.selfMask(),
        {"palette": ["#d7191c"]},
        "Rampant Commodity-Driven Frontiers",
    )

    return result_xml, m
