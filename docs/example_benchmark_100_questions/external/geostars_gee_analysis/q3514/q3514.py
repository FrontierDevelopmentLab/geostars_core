import ee
import geemap


def gee_main(
    canopy_threshold: float = 30.0,
    direct_lag_years: int = 3,
    ecor_scale: int = 500,
) -> tuple[str, geemap.Map]:
    """Quantify 2001-2019 South American and Brazilian soybean expansion and
    2001-2016 natural forest loss vs. direct (<=3-yr) and latent (>3-yr)
    soybean-driven clearing across Cerrado, Gran Chaco, and Chiquitania.
    Uses rasterized zone masks and fractional subpixel pyramid areas so
    continental reductions complete rapidly without timeout.
    All area outputs are reported in km^2.
    """
    # 1. Rasterize country masks (1 = non-Brazil South America, 2 = Brazil)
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
    brazil_fc = gaul0.filter(ee.Filter.eq("ADM0_NAME", "Brazil"))

    country_zone = (
        ee.Image(0)
        .byte()
        .paint(sa_fc, 1)
        .paint(brazil_fc, 2)
    )

    # 2. Rasterize ecoregion masks (1 = Cerrado, 2 = Gran Chaco, 3 = Chiquitania)
    ecoregions = ee.FeatureCollection("RESOLVE/ECOREGIONS/2017")
    cerrado_fc = ecoregions.filter(ee.Filter.eq("ECO_NAME", "Cerrado"))
    gran_chaco_fc = ecoregions.filter(
        ee.Filter.inList("ECO_NAME", ["Dry Chaco", "Humid Chaco"])
    )
    chiquitania_fc = ecoregions.filter(
        ee.Filter.eq("ECO_NAME", "Chiquitano dry forests")
    )

    eco_zone = (
        ee.Image(0)
        .byte()
        .paint(cerrado_fc, 1)
        .paint(gran_chaco_fc, 2)
        .paint(chiquitania_fc, 3)
    )

    # 3. Continental and Brazilian soybean area in 2001 and 2019 (km^2)
    px_km2 = ee.Image.pixelArea().divide(1e6)
    soy_2001 = ee.Image("projects/glad/soy_annual_SA/2001").select("b1")
    soy_2019 = ee.Image("projects/glad/soy_annual_SA/2019").select("b1")

    sa_mask = country_zone.gte(1)
    br_mask = country_zone.eq(2)

    soy_area_stack = ee.Image.cat(
        [
            soy_2001.updateMask(sa_mask).multiply(px_km2).rename("sa_2001"),
            soy_2019.updateMask(sa_mask).multiply(px_km2).rename("sa_2019"),
            soy_2001.updateMask(br_mask).multiply(px_km2).rename("br_2001"),
            soy_2019.updateMask(br_mask).multiply(px_km2).rename("br_2019"),
        ]
    )

    # Planar bounding rectangle covering the South American soybean belt
    sa_soy_rect = ee.Geometry.Rectangle([-70.0, -40.5, -34.5, 5.5], None, False)
    soy_stats = soy_area_stack.reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=sa_soy_rect,
        scale=500,
        maxPixels=1e10,
        bestEffort=True,
        tileScale=2,
    )

    # 4. First year of soybean cultivation (1..19 for 2001..2019) & max soy fraction
    soy_year_imgs = []
    soy_frac_imgs = []
    for idx, yr in enumerate(range(2001, 2020), start=1):
        im_frac = ee.Image(f"projects/glad/soy_annual_SA/{yr}").select("b1").unmask(0)
        soy_frac_imgs.append(im_frac)
        yr_img = ee.Image.constant(99).where(im_frac.gte(0.15), idx).toInt16()
        soy_year_imgs.append(yr_img)

    first_soy_year = ee.ImageCollection(soy_year_imgs).min()
    max_soy_frac = ee.ImageCollection(soy_frac_imgs).max()
    pre_2001_soy_frac = soy_frac_imgs[0]

    # 5. Natural forest loss (2001-2016) & direct/latent soy clearing
    gfc = ee.Image("UMD/hansen/global_forest_change_2025_v1_13")
    drivers = ee.Image(
        "projects/landandcarbon/assets/wri_gdm_drivers_forest_loss_1km/v1_2001_2022"
    ).select("classification")

    non_plantation = drivers.unmask(0).neq(4)
    natural_forest_2000 = (
        gfc.select("datamask")
        .eq(1)
        .And(gfc.select("treecover2000").gte(canopy_threshold))
        .And(non_plantation)
    )

    # Subpixel fractional loss (0..1) from Hansen MEAN pyramid, restricted to 2001-2016
    loss_year = gfc.select("lossyear")
    valid_loss_window = natural_forest_2000.And(loss_year.gte(1)).And(loss_year.lte(16))
    net_forest_loss_frac = (
        gfc.select("loss")
        .subtract(pre_2001_soy_frac)
        .max(0)
        .updateMask(valid_loss_window)
    )

    net_new_soy_frac = max_soy_frac.subtract(pre_2001_soy_frac).max(0)
    soy_on_loss_frac = net_forest_loss_frac.min(net_new_soy_frac)

    lag = first_soy_year.subtract(loss_year)
    is_direct = first_soy_year.lte(19).And(lag.gte(0)).And(lag.lte(direct_lag_years))
    is_latent = first_soy_year.lte(19).And(lag.gt(direct_lag_years))

    # Build 9-band ecoregion area stack (3 metrics x 3 ecoregions) for a single pass
    bands = []
    for z_id, z_prefix in [(1, "cer"), (2, "cha"), (3, "chi")]:
        z_mask = eco_zone.eq(z_id)
        bands.extend(
            [
                net_forest_loss_frac.updateMask(z_mask)
                .multiply(px_km2)
                .rename(f"{z_prefix}_loss"),
                soy_on_loss_frac.updateMask(z_mask.And(is_direct))
                .multiply(px_km2)
                .rename(f"{z_prefix}_direct"),
                soy_on_loss_frac.updateMask(z_mask.And(is_latent))
                .multiply(px_km2)
                .rename(f"{z_prefix}_latent"),
            ]
        )

    # Tight bounding rectangle of Cerrado + Gran Chaco + Chiquitania
    eco_rect = ee.Geometry.Rectangle([-66.5, -35.5, -41.0, -2.0], None, False)
    eco_stats = ee.Image.cat(bands).reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=eco_rect,
        scale=ecor_scale,
        maxPixels=1e10,
        bestEffort=True,
        tileScale=2,
    )

    res_dict = ee.Dictionary({"soy": soy_stats, "eco": eco_stats}).getInfo()
    if not res_dict:
        raise ValueError("Empty result returned from Earth Engine.")

    soy_d = res_dict["soy"]
    eco_d = res_dict["eco"]

    sa_2001 = float(soy_d.get("sa_2001") or 0.0)
    sa_2019 = float(soy_d.get("sa_2019") or 0.0)
    sa_exp = sa_2019 - sa_2001

    br_2001 = float(soy_d.get("br_2001") or 0.0)
    br_2019 = float(soy_d.get("br_2019") or 0.0)
    br_exp = br_2019 - br_2001

    if sa_2019 <= 0 or br_2019 <= 0:
        raise ValueError("Computed soybean area is zero.")

    outputs = [
        ("south_america_soybean_area_2001", sa_2001, "km^2"),
        ("south_america_soybean_area_2019", sa_2019, "km^2"),
        ("south_america_soybean_expansion_2001_2019", sa_exp, "km^2"),
        ("brazil_soybean_area_2001", br_2001, "km^2"),
        ("brazil_soybean_area_2019", br_2019, "km^2"),
        ("brazil_soybean_expansion_2001_2019", br_exp, "km^2"),
        ("cerrado_natural_forest_loss_2001_2016", float(eco_d.get("cer_loss") or 0.0), "km^2"),
        ("cerrado_direct_soybean_clearing_2001_2016", float(eco_d.get("cer_direct") or 0.0), "km^2"),
        ("cerrado_latent_soybean_clearing_2001_2016", float(eco_d.get("cer_latent") or 0.0), "km^2"),
        ("gran_chaco_natural_forest_loss_2001_2016", float(eco_d.get("cha_loss") or 0.0), "km^2"),
        ("gran_chaco_direct_soybean_clearing_2001_2016", float(eco_d.get("cha_direct") or 0.0), "km^2"),
        ("gran_chaco_latent_soybean_clearing_2001_2016", float(eco_d.get("cha_latent") or 0.0), "km^2"),
        ("chiquitania_natural_forest_loss_2001_2016", float(eco_d.get("chi_loss") or 0.0), "km^2"),
        ("chiquitania_direct_soybean_clearing_2001_2016", float(eco_d.get("chi_direct") or 0.0), "km^2"),
        ("chiquitania_latent_soybean_clearing_2001_2016", float(eco_d.get("chi_latent") or 0.0), "km^2"),
    ]

    blocks = [
        f"<RESULT>\n  <VARIABLE_NAME>{k}</VARIABLE_NAME>\n  <VALUE>{v:.2f}</VALUE>\n  <UNITS>{u}</UNITS>\n</RESULT>"
        for k, v, u in outputs
    ]
    result_xml = "\n".join(blocks)

    m = geemap.Map()
    m.setCenter(-55.0, -16.0, 4)
    m.addLayer(soy_2001.selfMask(), {"palette": ["#fde725"]}, "Soybean 2001")
    m.addLayer(soy_2019.selfMask(), {"palette": ["#e31a1c"]}, "Soybean 2019")

    return result_xml, m
