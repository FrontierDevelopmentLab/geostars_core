import ee
import geemap


def _prep_lc08_summer(img: ee.Image) -> ee.Image:
    qa = img.select("QA_PIXEL")
    radsat = img.select("QA_RADSAT")
    mask = (
        qa.bitwiseAnd(1 << 1).eq(0)
        .And(qa.bitwiseAnd(1 << 2).eq(0))
        .And(qa.bitwiseAnd(1 << 3).eq(0))
        .And(qa.bitwiseAnd(1 << 4).eq(0))
        .And(qa.bitwiseAnd(1 << 5).eq(0))
        .And(radsat.eq(0))
    )

    sr = (
        img.select(["SR_B2", "SR_B3", "SR_B4", "SR_B5", "SR_B6", "SR_B7"])
        .multiply(0.0000275)
        .add(-0.2)
        .rename(["blue", "green", "red", "nir", "swir1", "swir2"])
    )
    # Liang (2001) shortwave broadband surface albedo for Landsat OLI
    albedo = (
        sr.select("blue").multiply(0.356)
        .add(sr.select("red").multiply(0.130))
        .add(sr.select("nir").multiply(0.373))
        .add(sr.select("swir1").multiply(0.085))
        .add(sr.select("swir2").multiply(0.072))
        .subtract(0.0018)
        .rename("albedo")
    )
    lst_c = img.select("ST_B10").multiply(0.00341802).add(149.0).subtract(273.15).rename("lst_c")
    ndvi = sr.normalizedDifference(["nir", "red"]).rename("ndvi")

    valid = albedo.gt(0.02).And(albedo.lt(0.65)).And(lst_c.gt(5.0)).And(lst_c.lt(55.0))
    return (
        ee.Image.cat([albedo, lst_c, ndvi])
        .updateMask(mask)
        .updateMask(valid)
        .copyProperties(img, ["system:time_start"])
    )


def gee_main(
    min_town_area_km2: float = 2.0,
) -> tuple[str, geemap.Map]:
    aoi = ee.Geometry.Rectangle([-71.42, 42.12, -70.88, 42.58])

    nlcd_col = ee.ImageCollection("USGS/NLCD_RELEASES/2019_REL/NLCD")
    nlcd_2013 = nlcd_col.filterDate("2013-01-01", "2013-12-31").first()
    nlcd_2016 = nlcd_col.filterDate("2016-01-01", "2016-12-31").first()
    non_water = nlcd_2013.select("landcover").neq(11).And(nlcd_2016.select("landcover").neq(11))

    lc08_all = (
        ee.ImageCollection("LANDSAT/LC08/C02/T1_L2")
        .filterBounds(aoi)
        .filterDate("2013-06-01", "2016-08-31")
        .filter(ee.Filter.calendarRange(6, 8, "month"))
        .filter(ee.Filter.lt("CLOUD_COVER", 60))
        .map(_prep_lc08_summer)
    )

    summer_med = lc08_all.median().updateMask(non_water)
    albedo_med = summer_med.select("albedo")
    lst_med = summer_med.select("lst_c")

    alb_early = (
        lc08_all.filterDate("2013-06-01", "2014-08-31")
        .select(["albedo", "ndvi"])
        .median()
        .updateMask(non_water)
    )
    alb_late = (
        lc08_all.filterDate("2015-06-01", "2016-08-31")
        .select(["albedo", "ndvi"])
        .median()
        .updateMask(non_water)
    )
    delta_albedo = alb_late.select("albedo").subtract(alb_early.select("albedo")).rename("d_albedo")

    imp_2013 = nlcd_2013.select("impervious").toFloat().updateMask(non_water)
    imp_2016 = nlcd_2016.select("impervious").toFloat().updateMask(non_water)
    imp_exp_pct = imp_2016.subtract(imp_2013).max(0).rename("imp_exp_pct")

    hansen = ee.Image("UMD/hansen/global_forest_change_2025_v1_13")
    tc2000 = hansen.select("treecover2000").toFloat()
    lossyear = hansen.select("lossyear")
    tc_2012 = tc2000.where(lossyear.gte(1).And(lossyear.lte(12)), 0.0)
    hansen_loss_pct = ee.Image(0.0).where(lossyear.gte(13).And(lossyear.lte(16)), tc_2012).updateMask(non_water)

    fvc_early = alb_early.select("ndvi").subtract(0.15).divide(0.70).clamp(0.0, 1.0).multiply(100.0)
    fvc_late = alb_late.select("ndvi").subtract(0.15).divide(0.70).clamp(0.0, 1.0).multiply(100.0)
    subpixel_canopy_loss_pct = fvc_early.subtract(fvc_late).max(0.0).multiply(tc_2012.divide(100.0))
    canopy_loss_pct = hansen_loss_pct.max(subpixel_canopy_loss_pct).rename("canopy_loss_pct")

    pix_km2 = ee.Image.pixelArea().divide(1e6)
    area_loss_stack = ee.Image.cat([
        pix_km2.multiply(canopy_loss_pct.divide(100.0)).rename("canopy_loss_km2"),
        pix_km2.multiply(imp_exp_pct.divide(100.0)).rename("imp_exp_km2"),
    ])

    regional_stats = ee.Image.cat([albedo_med, lst_med]).reduceRegion(
        reducer=ee.Reducer.median().combine(ee.Reducer.mean(), sharedInputs=True),
        geometry=aoi,
        scale=90,
        maxPixels=1e9,
        bestEffort=True,
    )
    area_totals = area_loss_stack.reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=aoi,
        scale=90,
        maxPixels=1e9,
        bestEffort=True,
    )

    changed_albedo_drop = (
        canopy_loss_pct.gt(5.0).Or(imp_exp_pct.gt(5.0))
    ).And(delta_albedo.lt(-0.002))
    neg_001_units = delta_albedo.multiply(-100.0).rename("neg_001_units")
    conv_means = (
        ee.Image.cat([canopy_loss_pct, imp_exp_pct, neg_001_units])
        .updateMask(changed_albedo_drop)
        .reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=aoi,
            scale=60,
            maxPixels=1e9,
            bestEffort=True,
        )
    )

    # Single-pass town-level reduction over Metro Boston municipal ZCTAs (TIGER/2026/ZCTA5)
    zctas = ee.FeatureCollection("TIGER/2026/ZCTA5").filterBounds(aoi)

    def clip_zcta(feat: ee.Feature) -> ee.Feature:
        geom = feat.geometry().intersection(aoi, 30)
        return feat.setGeometry(geom).set("clip_area_km2", geom.area(30).divide(1e6))

    towns_fc = zctas.map(clip_zcta).filter(ee.Filter.gte("clip_area_km2", min_town_area_km2))
    town_stack = ee.Image.cat([
        albedo_med.rename("albedo"),
        lst_med.rename("lst_c"),
        imp_2016.rename("imp_pct"),
    ])
    town_features = (
        town_stack.reduceRegions(
            collection=towns_fc,
            reducer=ee.Reducer.mean(),
            scale=120,
        )
        .filter(ee.Filter.notNull(["albedo", "lst_c", "imp_pct"]))
        .select(["albedo", "lst_c", "imp_pct"], None, False)
    )

    payload = ee.Dictionary({
        "regional": regional_stats,
        "areas": area_totals,
        "conv": conv_means,
        "towns": town_features.toList(200),
    }).getInfo()

    if not payload or not payload.get("regional"):
        raise ValueError("Failed to compute Metropolitan Boston statistics.")

    reg = payload["regional"]
    areas = payload["areas"]
    conv = payload["conv"]
    town_list = [f["properties"] for f in payload["towns"] if f.get("properties")]
    if not town_list:
        raise ValueError("No valid town-level ZCTA reductions returned.")

    med_albedo = float(reg["albedo_median"])
    mean_albedo = float(reg["albedo_mean"])
    med_lst = float(reg["lst_c_median"])

    u_units = float(conv["neg_001_units"])
    if u_units <= 0:
        raise ValueError("Invalid negative albedo change denominator on disturbed pixels.")
    canopy_loss_per_001 = float(conv["canopy_loss_pct"]) / u_units
    imp_exp_per_001 = float(conv["imp_exp_pct"]) / u_units

    tot_canopy_loss_km2 = float(areas["canopy_loss_km2"])
    tot_imp_exp_km2 = float(areas["imp_exp_km2"])

    albs = [float(t["albedo"]) for t in town_list]
    lsts = [float(t["lst_c"]) for t in town_list]
    urb_towns = [t for t in town_list if float(t["imp_pct"]) >= 50.0]
    sub_towns = [t for t in town_list if float(t["imp_pct"]) < 25.0]

    t_alb_min, t_alb_max = min(albs), max(albs)
    t_alb_range = t_alb_max - t_alb_min
    t_lst_min, t_lst_max = min(lsts), max(lsts)
    t_lst_range = t_lst_max - t_lst_min

    urb_alb = sum(float(t["albedo"]) for t in urb_towns) / len(urb_towns)
    sub_alb = sum(float(t["albedo"]) for t in sub_towns) / len(sub_towns)
    urb_lst = sum(float(t["lst_c"]) for t in urb_towns) / len(urb_towns)
    sub_lst = sum(float(t["lst_c"]) for t in sub_towns) / len(sub_towns)

    # OLS slope of mid-morning LST (degC) per -0.01 albedo reduction across towns
    xs = [-100.0 * a for a in albs]
    mx = sum(xs) / len(xs)
    my = sum(lsts) / len(lsts)
    sxx = sum((x - mx) ** 2 for x in xs)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, lsts))
    town_lst_slope_per_001 = sxy / sxx if sxx > 0 else 0.0

    results = [
        ("median_non_water_surface_albedo", round(med_albedo, 4), "dimensionless"),
        ("mean_non_water_surface_albedo", round(mean_albedo, 4), "dimensionless"),
        ("tree_canopy_loss_per_0_01_albedo_reduction", round(canopy_loss_per_001, 2), "percentage_points"),
        ("impervious_expansion_per_0_01_albedo_reduction", round(imp_exp_per_001, 2), "percentage_points"),
        ("total_tree_canopy_loss_area_2013_2016", round(tot_canopy_loss_km2, 2), "km^2"),
        ("total_impervious_expansion_area_2013_2016", round(tot_imp_exp_km2, 2), "km^2"),
        ("analyzed_metro_boston_town_zones", len(town_list), "count"),
        ("min_town_mean_summer_albedo", round(t_alb_min, 4), "dimensionless"),
        ("max_town_mean_summer_albedo", round(t_alb_max, 4), "dimensionless"),
        ("inter_town_summer_albedo_range", round(t_alb_range, 4), "dimensionless"),
        ("urban_core_towns_mean_albedo", round(urb_alb, 4), "dimensionless"),
        ("suburban_forested_towns_mean_albedo", round(sub_alb, 4), "dimensionless"),
        ("urban_minus_suburban_town_albedo_diff", round(urb_alb - sub_alb, 4), "dimensionless"),
        ("median_mid_morning_lst", round(med_lst, 2), "degC"),
        ("min_town_mean_mid_morning_lst", round(t_lst_min, 2), "degC"),
        ("max_town_mean_mid_morning_lst", round(t_lst_max, 2), "degC"),
        ("inter_town_mid_morning_lst_range", round(t_lst_range, 2), "degC"),
        ("urban_core_towns_mean_mid_morning_lst", round(urb_lst, 2), "degC"),
        ("suburban_forested_towns_mean_mid_morning_lst", round(sub_lst, 2), "degC"),
        ("urban_minus_suburban_town_mid_morning_lst_diff", round(urb_lst - sub_lst, 2), "degC"),
        ("inter_town_lst_change_per_0_01_albedo_reduction", round(town_lst_slope_per_001, 2), "degC"),
    ]

    xml_blocks = [
        f"<RESULT>\n  <VARIABLE_NAME>{name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        for name, val, units in results
    ]
    result_xml = "\n".join(xml_blocks)

    m = geemap.Map(center=[42.35, -71.10], zoom=10)
    return result_xml, m
