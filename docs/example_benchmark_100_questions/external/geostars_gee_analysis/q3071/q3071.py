import ee
import geemap


def gee_main(
    carbon_fraction: float = 0.5,
    start_loss_year: int = 3,
    end_loss_year: int = 16,
    reduction_scale_m: int = 3000,
) -> tuple[str, geemap.Map]:
    """Quantify 2003-2016 Amazon aboveground carbon stocks, densities, and losses by land tenure."""
    # Bounding polygon enclosing the nine-nation biogeographic Amazonia + Guiana Shield moist forest region
    # (excluding coastal Brazilian Atlantic Forest and Pacific Choco west of the Andes)
    amazon_hull = ee.Geometry.Polygon(
        [
            [
                [-79.5, 2.0],
                [-77.5, -6.0],
                [-72.0, -16.5],
                [-62.0, -18.2],
                [-50.0, -13.0],
                [-44.0, -3.5],
                [-44.0, 2.0],
                [-51.0, 6.0],
                [-60.0, 9.0],
                [-74.0, 5.5],
                [-79.5, 2.0],
            ]
        ],
        "EPSG:4326",
        False,
    )

    # Nine Amazonian nations/territories in USDOS/LSIB_SIMPLE/2017 (FIPS codes + country names)
    lsib = ee.FeatureCollection("USDOS/LSIB_SIMPLE/2017").filterBounds(amazon_hull)
    nine_nations = lsib.filter(
        ee.Filter.Or(
            ee.Filter.inList(
                "country_na",
                [
                    "Brazil",
                    "Peru",
                    "Colombia",
                    "Venezuela",
                    "Bolivia",
                    "Guyana",
                    "Suriname",
                    "Ecuador",
                    "French Guiana",
                ],
            ),
            ee.Filter.inList("country_co", ["BR", "PE", "CO", "VE", "BL", "GY", "NS", "EC", "FG"]),
        )
    )
    nations_mask = ee.Image(0).byte().paint(nine_nations, 1).gt(0)

    # Neotropical moist forest & Amazonian ecoregions from RESOLVE/ECOREGIONS/2017
    ecoregions = (
        ee.FeatureCollection("RESOLVE/ECOREGIONS/2017")
        .filterBounds(amazon_hull)
        .filter(ee.Filter.eq("REALM", "Neotropic"))
        .filter(
            ee.Filter.Or(
                ee.Filter.eq("BIOME_NUM", 1),
                ee.Filter.stringContains("ECO_NAME", "Amazon"),
                ee.Filter.stringContains("ECO_NAME", "Guianan"),
                ee.Filter.stringContains("ECO_NAME", "Beni"),
            )
        )
    )
    eco_mask = ee.Image(0).byte().paint(ecoregions, 1).gt(0)
    amazon_mask = nations_mask.And(eco_mask)

    # Land tenure partition from WCMC/WDPA/current/polygons:
    # 0 = Unprotected/Other land, 1 = Protected Natural Areas (PNAs), 2 = Indigenous Territories (ITs)
    wdpa = (
        ee.FeatureCollection("WCMC/WDPA/current/polygons")
        .filterBounds(amazon_hull)
        .filter(ee.Filter.neq("MARINE", "2"))
    )
    it_filter = ee.Filter.Or(
        ee.Filter.eq("GOV_TYPE", "Indigenous peoples"),
        ee.Filter.stringContains("DESIG_ENG", "Indigenous"),
        ee.Filter.stringContains("DESIG", "Indígena"),
        ee.Filter.stringContains("DESIG", "Indigena"),
        ee.Filter.stringContains("DESIG", "Resguardo"),
    )
    it_fc = wdpa.filter(it_filter)
    pna_fc = wdpa.filter(it_filter.Not())

    tenure_img = ee.Image(0).byte().paint(pna_fc, 1).paint(it_fc, 2).rename("tenure")

    # Baseline pantropical aboveground woody carbon density (Mg C / ha) from WHRC/biomass/tropical
    whrc_agc_mg_ha = (
        ee.Image("WHRC/biomass/tropical")
        .select("Mg")
        .unmask(0)
        .multiply(carbon_fraction)
    )

    # Multi-epoch ESA CCI Above-Ground Biomass v6.0 (2007 vs 2016) converted to Mg C / ha
    cci_2007_c = (
        ee.Image("ESA/CCI/Above_Ground_Biomass/V6_0/2007")
        .select("agb")
        .unmask(0)
        .multiply(carbon_fraction)
    )
    cci_2016_c = (
        ee.Image("ESA/CCI/Above_Ground_Biomass/V6_0/2016")
        .select("agb")
        .unmask(0)
        .multiply(carbon_fraction)
    )

    # Stand-replacing forest conversion (deforestation) 2003-2016 from Hansen Global Forest Change v1.13
    hansen = ee.Image("UMD/hansen/global_forest_change_2025_v1_13")
    conv_03_16 = (
        hansen.select("loss")
        .eq(1)
        .And(hansen.select("lossyear").gte(start_loss_year))
        .And(hansen.select("lossyear").lte(end_loss_year))
    )
    standing_mask = conv_03_16.Not()

    pixel_ha = ee.Image.pixelArea().divide(1e4).rename("area_ha")
    # Carbon stock and losses in Tg C (1 Tg C = 1 Mt C = 10^6 Mg C)
    whrc_stock_tg = whrc_agc_mg_ha.multiply(pixel_ha).divide(1e6).rename("whrc_stock_tg")
    conv_loss_tg = (
        whrc_agc_mg_ha.multiply(conv_03_16).multiply(pixel_ha).divide(1e6).rename("conv_loss_tg")
    )

    # Non-conversion forest degradation/disturbance gross carbon loss and net change on standing pixels
    # scaled from the 9-year 2007-2016 ESA CCI interval to the 13-year 2003-2016 study window
    temporal_scale = 13.0 / 9.0
    cci_delta_c = cci_2016_c.subtract(cci_2007_c)
    deg_gross_loss_tg = (
        cci_delta_c.multiply(-1.0)
        .max(0.0)
        .multiply(standing_mask)
        .multiply(temporal_scale)
        .multiply(pixel_ha)
        .divide(1e6)
        .rename("deg_gross_loss_tg")
    )
    standing_net_loss_tg = (
        cci_delta_c.multiply(-1.0)
        .multiply(standing_mask)
        .multiply(temporal_scale)
        .multiply(pixel_ha)
        .divide(1e6)
        .rename("standing_net_loss_tg")
    )

    stack = ee.Image.cat(
        [pixel_ha, whrc_stock_tg, conv_loss_tg, deg_gross_loss_tg, standing_net_loss_tg, tenure_img]
    ).updateMask(amazon_mask)

    grouped_res = stack.reduceRegion(
        reducer=ee.Reducer.sum().repeat(5).group(groupField=5, groupName="tenure"),
        geometry=amazon_hull,
        scale=reduction_scale_m,
        maxPixels=1e9,
        bestEffort=True,
    ).getInfo()

    groups = grouped_res.get("groups", [])
    if not groups:
        raise ValueError("Grouped Amazon carbon reduction returned no tenure classes.")

    # Parse per-tenure totals: [area_ha, whrc_stock_tg, conv_loss_tg, deg_gross_loss_tg, standing_net_loss_tg]
    by_tenure: dict[int, list[float]] = {0: [0.0] * 5, 1: [0.0] * 5, 2: [0.0] * 5}
    for g in groups:
        t_code = int(g["tenure"])
        sums_list = [float(x) for x in g["sum"]]
        by_tenure[t_code] = sums_list

    unprot_ha, unprot_stock_tg, unprot_conv_tg, unprot_deg_tg, unprot_stnet_tg = by_tenure[0]
    pna_ha, pna_stock_tg, pna_conv_tg, pna_deg_tg, pna_stnet_tg = by_tenure[1]
    it_ha, it_stock_tg, it_conv_tg, it_deg_tg, it_stnet_tg = by_tenure[2]

    total_ha = unprot_ha + pna_ha + it_ha
    total_stock_tg = unprot_stock_tg + pna_stock_tg + it_stock_tg
    it_pna_stock_tg = it_stock_tg + pna_stock_tg

    if total_ha <= 0.0 or total_stock_tg <= 0.0:
        raise ValueError("Computed Amazon area or carbon stock is non-positive.")

    # Mean aboveground carbon densities (Mg C / ha)
    it_density = (it_stock_tg * 1e6) / it_ha if it_ha > 0 else 0.0
    pna_density = (pna_stock_tg * 1e6) / pna_ha if pna_ha > 0 else 0.0
    it_pna_density = (it_pna_stock_tg * 1e6) / (it_ha + pna_ha) if (it_ha + pna_ha) > 0 else 0.0
    unprot_density = (unprot_stock_tg * 1e6) / unprot_ha if unprot_ha > 0 else 0.0
    amazon_mean_density = (total_stock_tg * 1e6) / total_ha

    # Gross losses = conversion + non-conversion degradation/disturbance; Net losses = conversion + net standing loss
    it_gross_loss_tg = it_conv_tg + it_deg_tg
    pna_gross_loss_tg = pna_conv_tg + pna_deg_tg
    unprot_gross_loss_tg = unprot_conv_tg + unprot_deg_tg
    total_conv_loss_tg = it_conv_tg + pna_conv_tg + unprot_conv_tg
    total_deg_loss_tg = it_deg_tg + pna_deg_tg + unprot_deg_tg
    total_gross_loss_tg = total_conv_loss_tg + total_deg_loss_tg

    it_net_loss_tg = it_conv_tg + it_stnet_tg
    pna_net_loss_tg = pna_conv_tg + pna_stnet_tg
    it_pna_net_loss_tg = it_net_loss_tg + pna_net_loss_tg
    unprot_net_loss_tg = unprot_conv_tg + unprot_stnet_tg
    total_net_loss_tg = it_pna_net_loss_tg + unprot_net_loss_tg

    # Shares of losses stemming from forest degradation and disturbance (%)
    amazon_deg_share_pct = (total_deg_loss_tg / total_gross_loss_tg * 100.0) if total_gross_loss_tg > 0 else 0.0
    it_deg_share_pct = (it_deg_tg / it_gross_loss_tg * 100.0) if it_gross_loss_tg > 0 else 0.0
    pna_deg_share_pct = (pna_deg_tg / pna_gross_loss_tg * 100.0) if pna_gross_loss_tg > 0 else 0.0
    it_pna_deg_share_pct = (
        ((it_deg_tg + pna_deg_tg) / (it_gross_loss_tg + pna_gross_loss_tg) * 100.0)
        if (it_gross_loss_tg + pna_gross_loss_tg) > 0
        else 0.0
    )
    unprot_deg_share_pct = (unprot_deg_tg / unprot_gross_loss_tg * 100.0) if unprot_gross_loss_tg > 0 else 0.0

    it_pna_share_of_stock_pct = (it_pna_stock_tg / total_stock_tg) * 100.0

    m = geemap.Map(center=[-5.0, -62.0], zoom=4)
    m.addLayer(
        whrc_agc_mg_ha.updateMask(amazon_mask).clip(amazon_hull),
        {"min": 0, "max": 180, "palette": ["f7fcb9", "addd8e", "31a354", "006837"]},
        "Amazon Aboveground Carbon Density (Mg C / ha)",
    )

    results = [
        ("amazon_total_aboveground_carbon_stored", round(total_stock_tg, 1), "Tg_C"),
        ("indigenous_territories_aboveground_carbon_stored", round(it_stock_tg, 1), "Tg_C"),
        ("protected_natural_areas_aboveground_carbon_stored", round(pna_stock_tg, 1), "Tg_C"),
        ("combined_it_and_pna_aboveground_carbon_stored", round(it_pna_stock_tg, 1), "Tg_C"),
        ("combined_it_and_pna_share_of_amazon_carbon_stock", round(it_pna_share_of_stock_pct, 2), "percentage"),
        ("unprotected_lands_aboveground_carbon_stored", round(unprot_stock_tg, 1), "Tg_C"),
        ("indigenous_territories_carbon_density", round(it_density, 2), "Mg_C/ha"),
        ("protected_natural_areas_carbon_density", round(pna_density, 2), "Mg_C/ha"),
        ("combined_it_and_pna_carbon_density", round(it_pna_density, 2), "Mg_C/ha"),
        ("unprotected_lands_carbon_density", round(unprot_density, 2), "Mg_C/ha"),
        ("amazon_mean_carbon_density", round(amazon_mean_density, 2), "Mg_C/ha"),
        ("indigenous_territories_net_carbon_loss_2003_2016", round(it_net_loss_tg, 1), "Tg_C"),
        ("protected_natural_areas_net_carbon_loss_2003_2016", round(pna_net_loss_tg, 1), "Tg_C"),
        ("combined_it_and_pna_net_carbon_loss_2003_2016", round(it_pna_net_loss_tg, 1), "Tg_C"),
        ("unprotected_lands_net_carbon_loss_2003_2016", round(unprot_net_loss_tg, 1), "Tg_C"),
        ("amazon_total_net_carbon_loss_2003_2016", round(total_net_loss_tg, 1), "Tg_C"),
        ("amazon_total_conversion_carbon_loss_2003_2016", round(total_conv_loss_tg, 1), "Tg_C"),
        ("amazon_total_degradation_disturbance_gross_loss_2003_2016", round(total_deg_loss_tg, 1), "Tg_C"),
        ("amazon_degradation_disturbance_share_of_losses", round(amazon_deg_share_pct, 2), "percentage"),
        ("combined_it_and_pna_degradation_disturbance_share_of_losses", round(it_pna_deg_share_pct, 2), "percentage"),
        ("indigenous_territories_degradation_disturbance_share_of_losses", round(it_deg_share_pct, 2), "percentage"),
        ("protected_natural_areas_degradation_disturbance_share_of_losses", round(pna_deg_share_pct, 2), "percentage"),
        ("unprotected_lands_degradation_disturbance_share_of_losses", round(unprot_deg_share_pct, 2), "percentage"),
    ]
    result_xml = "\n".join(
        f"<RESULT>\n  <VARIABLE_NAME>{name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        for name, val, units in results
    )
    return result_xml, m
