"""GEE pipeline for q4083: Cropland abandonment and recultivation in northern Kazakhstan (1990-2015)."""

import ee
import geemap


def _mask_tm_etm_sr(img: ee.Image) -> ee.Image:
    """Apply Collection 2 QA_PIXEL cloud/shadow/snow bitmask and SR scale/offset for Landsat 5/7."""
    qa = img.select("QA_PIXEL")
    clear = qa.bitwiseAnd(0b111110).eq(0).And(img.select("QA_RADSAT").eq(0))
    sr = (
        img.select(["SR_B2", "SR_B3", "SR_B4", "SR_B5", "SR_B7"], ["green", "red", "nir", "swir1", "swir2"])
        .multiply(0.0000275)
        .add(-0.2)
        .clamp(0.001, 1.0)
        .updateMask(clear)
    )
    ndvi = sr.normalizedDifference(["nir", "red"]).rename("ndvi")
    return sr.addBands(ndvi).copyProperties(img, ["system:time_start"])


def _mask_oli_harmonized_sr(img: ee.Image) -> ee.Image:
    """Apply C2 QA_PIXEL bitmask, SR scaling, and Roy et al. (2016) OLI-to-ETM+ SR harmonization."""
    qa = img.select("QA_PIXEL")
    clear = qa.bitwiseAnd(0b111110).eq(0).And(img.select("QA_RADSAT").eq(0))
    raw = (
        img.select(["SR_B3", "SR_B4", "SR_B5", "SR_B6", "SR_B7"], ["green", "red", "nir", "swir1", "swir2"])
        .multiply(0.0000275)
        .add(-0.2)
    )
    # Roy et al. (2016) OLS surface reflectance harmonization from OLI to TM/ETM+ equivalent
    slopes = ee.Image.constant([0.9570, 0.9492, 0.9045, 0.9604, 0.9467])
    intercepts = ee.Image.constant([0.0029, 0.0041, 0.0180, 0.0068, 0.0048])
    sr = (
        raw.multiply(slopes)
        .add(intercepts)
        .clamp(0.001, 1.0)
        .rename(["green", "red", "nir", "swir1", "swir2"])
        .updateMask(clear)
    )
    ndvi = sr.normalizedDifference(["nir", "red"]).rename("ndvi")
    return sr.addBands(ndvi).copyProperties(img, ["system:time_start"])


def _build_unbiased_epoch_features(
    col_specs: list[tuple[str, bool]],
    start_year: int,
    end_year: int,
    aoi: ee.Geometry,
    max_cloud: float,
) -> ee.Image:
    """Build sample-count-unbiased spring tillage + summer canopy median predictors."""
    spring_parts = []
    summer_parts = []
    for col_id, is_oli in col_specs:
        raw_col = (
            ee.ImageCollection(col_id)
            .filterBounds(aoi)
            .filterDate(f"{start_year}-04-25", f"{end_year}-08-31")
            .filter(ee.Filter.lt("CLOUD_COVER", max_cloud))
        )
        mask_fn = _mask_oli_harmonized_sr if is_oli else _mask_tm_etm_sr
        # Spring tillage/sowing window: May 1 - June 12 (DOY 121-163) -> plowed spring wheat has bare dark soil
        spring_parts.append(raw_col.filter(ee.Filter.calendarRange(121, 163, "day_of_year")).map(mask_fn))
        # Peak cereal heading/canopy window: June 25 - August 15 (DOY 176-227)
        summer_parts.append(raw_col.filter(ee.Filter.calendarRange(176, 227, "day_of_year")).map(mask_fn))

    spring_col = spring_parts[0] if len(spring_parts) == 1 else spring_parts[0].merge(spring_parts[1])
    summer_col = summer_parts[0] if len(summer_parts) == 1 else summer_parts[0].merge(summer_parts[1])

    spring_med = spring_col.select(["ndvi", "swir1", "red"], ["ndvi_spring", "swir1_spring", "red_spring"]).median()
    summer_med = summer_col.select(
        ["green", "red", "nir", "swir1", "swir2", "ndvi"],
        ["green", "red", "nir", "swir1", "swir2", "ndvi_summer"],
    ).median()
    ndvi_gain = summer_med.select("ndvi_summer").subtract(spring_med.select("ndvi_spring")).rename("ndvi_gain")

    return ee.Image.cat([summer_med, spring_med, ndvi_gain])


def gee_main(
    max_cloud_cover: float = 45.0,
    rf_trees: int = 40,
    reduction_scale_m: int = 4000,
) -> tuple[str, geemap.Map]:
    """Classify 1990, 2000, and 2015 cropland across Kostanay, Akmola, and North Kazakhstan."""
    kaz_fc = ee.FeatureCollection("FAO/GAUL_SIMPLIFIED_500m/2025/level1").filter(
        ee.Filter.eq("ISO3_CODE", "KAZ")
    )

    kostanay_fc = kaz_fc.filter(
        ee.Filter.Or(
            ee.Filter.stringContains("GAUL1_NAME", "Kostan"),
            ee.Filter.stringContains("GAUL1_NAME", "Qostan"),
            ee.Filter.stringContains("DISP_EN", "Kostan"),
            ee.Filter.stringContains("DISP_EN", "Qostan"),
        )
    )
    akmola_fc = kaz_fc.filter(
        ee.Filter.Or(
            ee.Filter.stringContains("GAUL1_NAME", "Akmol"),
            ee.Filter.stringContains("GAUL1_NAME", "Aqmol"),
            ee.Filter.stringContains("DISP_EN", "Akmol"),
            ee.Filter.stringContains("DISP_EN", "Aqmol"),
        )
    )
    nkaz_fc = kaz_fc.filter(
        ee.Filter.Or(
            ee.Filter.stringContains("GAUL1_NAME", "North Kaz"),
            ee.Filter.stringContains("GAUL1_NAME", "Solt"),
            ee.Filter.stringContains("GAUL1_NAME", "Sever"),
            ee.Filter.stringContains("DISP_EN", "North Kaz"),
            ee.Filter.stringContains("DISP_EN", "Solt"),
        )
    )

    study_bbox = ee.Geometry.Rectangle([60.0, 49.0, 74.5, 55.6])

    # Rasterize provinces: 1=Kostanay, 2=Akmola, 3=North Kazakhstan
    prov_img = (
        ee.Image(0)
        .byte()
        .paint(kostanay_fc, 1)
        .paint(akmola_fc, 2)
        .paint(nkaz_fc, 3)
    )
    in_study = prov_img.gt(0)

    mcd_col = ee.ImageCollection("MODIS/061/MCD12Q1")
    mcd_2001 = mcd_col.filterDate("2001-01-01", "2002-01-01").first().select("LC_Type1")
    mcd_2015 = mcd_col.filterDate("2015-01-01", "2016-01-01").first().select("LC_Type1")
    arable_mask = (
        mcd_2001.eq(10)
        .Or(mcd_2001.eq(12))
        .Or(mcd_2001.eq(14))
        .And(in_study)
    )

    # Pure endmember training labels in 2000/2001:
    # class 1 = active cultivated cereal fields (persistent MCD12Q1=12 in 2001 & 2015 and GFSAD1000>0)
    # class 0 = unplowed natural steppe (MCD12Q1=10 in both 2001 & 2015 and GFSAD1000==0)
    gfsad = ee.Image("USGS/GFSAD1000_V1").select("landcover").unmask(0)
    train_crop = mcd_2001.eq(12).And(mcd_2015.eq(12)).And(gfsad.gt(0))
    train_steppe = mcd_2001.eq(10).And(mcd_2015.eq(10)).And(gfsad.eq(0))
    train_mask = train_crop.Or(train_steppe).And(arable_mask)
    label_2000 = (
        ee.Image(0)
        .byte()
        .where(train_crop, 1)
        .updateMask(train_mask)
        .rename("cropland_label")
    )

    predictor_names = [
        "green",
        "red",
        "nir",
        "swir1",
        "swir2",
        "ndvi_summer",
        "ndvi_spring",
        "swir1_spring",
        "red_spring",
        "ndvi_gain",
    ]

    # 1988-1991 captures late-Soviet Virgin Lands cultivation peak with full spatial coverage across Akmola
    feat_1990 = _build_unbiased_epoch_features(
        [("LANDSAT/LT05/C02/T1_L2", False)], 1988, 1991, study_bbox, max_cloud_cover
    )
    feat_2000 = _build_unbiased_epoch_features(
        [("LANDSAT/LT05/C02/T1_L2", False), ("LANDSAT/LE07/C02/T1_L2", False)],
        1999,
        2001,
        study_bbox,
        max_cloud_cover,
    )
    feat_2015 = _build_unbiased_epoch_features(
        [("LANDSAT/LC08/C02/T1_L2", True)], 2014, 2016, study_bbox, max_cloud_cover
    )

    training_fc = feat_2000.addBands(label_2000).stratifiedSample(
        numPoints=400,
        classBand="cropland_label",
        region=study_bbox,
        scale=5000,
        seed=42,
        geometries=False,
    )

    classifier = ee.Classifier.smileRandomForest(numberOfTrees=rf_trees, seed=42).train(
        features=training_fc,
        classProperty="cropland_label",
        inputProperties=predictor_names,
    )

    c1990 = feat_1990.select(predictor_names).classify(classifier).updateMask(arable_mask)
    c2000 = feat_2000.select(predictor_names).classify(classifier).updateMask(arable_mask)
    c2015 = feat_2015.select(predictor_names).classify(classifier).updateMask(arable_mask)

    joint_valid = c1990.mask().And(c2000.mask()).And(c2015.mask()).And(in_study)
    c90 = c1990.updateMask(joint_valid)
    c00 = c2000.updateMask(joint_valid)
    c15 = c2015.updateMask(joint_valid)

    px_km2 = ee.Image.pixelArea().divide(1e6)

    a_c90 = c90.eq(1).multiply(px_km2).rename("c90_km2")
    a_c00 = c00.eq(1).multiply(px_km2).rename("c00_km2")
    a_c15 = c15.eq(1).multiply(px_km2).rename("c15_km2")
    a_aband_90_00 = c90.eq(1).And(c00.eq(0)).multiply(px_km2).rename("aband_90_00_km2")
    a_aband_90_15 = c90.eq(1).And(c15.eq(0)).multiply(px_km2).rename("aband_90_15_km2")
    a_recult_00_15 = c90.eq(1).And(c00.eq(0)).And(c15.eq(1)).multiply(px_km2).rename("recult_00_15_km2")
    a_new_exp_00_15 = c90.eq(0).And(c00.eq(0)).And(c15.eq(1)).multiply(px_km2).rename("new_exp_00_15_km2")
    a_new_aband_00_15 = c00.eq(1).And(c15.eq(0)).multiply(px_km2).rename("new_aband_00_15_km2")
    a_ever_aband = (
        c90.eq(1).And(c00.eq(0)).Or(c00.eq(1).And(c15.eq(0))).multiply(px_km2).rename("ever_aband_km2")
    )
    a_valid = joint_valid.multiply(px_km2).rename("valid_arable_km2")

    area_bands = [
        a_c90,
        a_c00,
        a_c15,
        a_aband_90_00,
        a_aband_90_15,
        a_recult_00_15,
        a_new_exp_00_15,
        a_new_aband_00_15,
        a_ever_aband,
        a_valid,
    ]
    n_bands = len(area_bands)
    stack = ee.Image.cat(area_bands + [prov_img.updateMask(joint_valid).rename("province")])

    grouped = stack.reduceRegion(
        reducer=ee.Reducer.sum().repeat(n_bands).group(groupField=n_bands, groupName="province"),
        geometry=study_bbox,
        scale=reduction_scale_m,
        maxPixels=1e10,
        bestEffort=True,
    ).getInfo()

    groups = grouped.get("groups", [])
    if len(groups) < 3:
        avail = kaz_fc.aggregate_array("GAUL1_NAME").getInfo()
        raise ValueError(f"Expected 3 provinces in reduction, got {len(groups)}. Available KAZ ADM1: {avail}")

    prov_names = {1: "kostanay", 2: "akmola", 3: "north_kazakhstan"}
    prov_stats: dict[str, list[float]] = {}
    for g in groups:
        p_code = int(g["province"])
        if p_code in prov_names:
            prov_stats[prov_names[p_code]] = [float(x) for x in g["sum"]]

    for p_name in ("kostanay", "akmola", "north_kazakhstan"):
        if p_name not in prov_stats or prov_stats[p_name][0] <= 0.0:
            raise ValueError(f"Missing or zero 1990 cropland for province {p_name}.")

    tot = [sum(prov_stats[p][i] for p in ("kostanay", "akmola", "north_kazakhstan")) for i in range(n_bands)]
    (
        tot_c90,
        tot_c00,
        tot_c15,
        tot_aband_90_00,
        tot_aband_90_15,
        tot_recult_00_15,
        tot_new_exp_00_15,
        tot_new_aband_00_15,
        tot_ever_aband,
        tot_valid_arable,
    ) = tot

    overall_aband_rate_90_15 = 100.0 * tot_aband_90_15 / tot_c90
    aband_rate_90_00 = 100.0 * tot_aband_90_00 / tot_c90
    recult_share_pct = 100.0 * tot_recult_00_15 / tot_aband_90_00 if tot_aband_90_00 > 0 else 0.0
    new_aband_rate_00_15 = 100.0 * tot_new_aband_00_15 / tot_c00 if tot_c00 > 0 else 0.0

    results = [
        ("cropland_1990_total_mha", round(tot_c90 / 1e4, 4), "Mha"),
        ("cropland_2000_total_mha", round(tot_c00 / 1e4, 4), "Mha"),
        ("cropland_2015_total_mha", round(tot_c15 / 1e4, 4), "Mha"),
        ("abandoned_cropland_overall_1990_2015_km2", round(tot_aband_90_15, 2), "km^2"),
        ("abandoned_cropland_overall_1990_2015_mha", round(tot_aband_90_15 / 1e4, 4), "Mha"),
        ("gross_ever_abandoned_1990_2015_mha", round(tot_ever_aband / 1e4, 4), "Mha"),
        ("overall_abandonment_rate_1990_2015_pct", round(overall_aband_rate_90_15, 2), "percentage"),
        ("abandoned_cropland_1990_2000_km2", round(tot_aband_90_00, 2), "km^2"),
        ("abandoned_cropland_1990_2000_mha", round(tot_aband_90_00 / 1e4, 4), "Mha"),
        ("abandonment_rate_1990_2000_pct", round(aband_rate_90_00, 2), "percentage"),
        ("recultivated_cropland_2000_2015_km2", round(tot_recult_00_15, 2), "km^2"),
        ("recultivated_cropland_2000_2015_mha", round(tot_recult_00_15 / 1e4, 4), "Mha"),
        ("total_cropland_gain_2000_2015_mha", round((tot_recult_00_15 + tot_new_exp_00_15) / 1e4, 4), "Mha"),
        ("recultivation_rate_of_1990_2000_abandoned_pct", round(recult_share_pct, 2), "percentage"),
        ("new_abandonment_2000_2015_km2", round(tot_new_aband_00_15, 2), "km^2"),
        ("new_abandonment_2000_2015_mha", round(tot_new_aband_00_15 / 1e4, 4), "Mha"),
        ("new_abandonment_rate_2000_2015_pct", round(new_aband_rate_00_15, 2), "percentage"),
    ]

    for p_name in ("kostanay", "akmola", "north_kazakhstan"):
        vals = prov_stats[p_name]
        p_c90, p_c00, p_c15, p_ab90_00, p_ab90_15, p_rec00_15, _, p_newab00_15, _, p_valid = vals
        results.extend([
            (f"{p_name}_valid_arable_mha", round(p_valid / 1e4, 4), "Mha"),
            (f"{p_name}_cropland_1990_mha", round(p_c90 / 1e4, 4), "Mha"),
            (f"{p_name}_abandoned_1990_2000_mha", round(p_ab90_00 / 1e4, 4), "Mha"),
            (f"{p_name}_abandonment_rate_1990_2000_pct", round(100.0 * p_ab90_00 / p_c90, 2), "percentage"),
            (f"{p_name}_abandoned_overall_1990_2015_mha", round(p_ab90_15 / 1e4, 4), "Mha"),
            (f"{p_name}_abandonment_rate_1990_2015_pct", round(100.0 * p_ab90_15 / p_c90, 2), "percentage"),
            (f"{p_name}_recultivated_2000_2015_mha", round(p_rec00_15 / 1e4, 4), "Mha"),
            (f"{p_name}_new_abandonment_2000_2015_mha", round(p_newab00_15 / 1e4, 4), "Mha"),
        ])

    xml_blocks = [
        f"<RESULT>\n  <VARIABLE_NAME>{k}</VARIABLE_NAME>\n  <VALUE>{v}</VALUE>\n  <UNITS>{u}</UNITS>\n</RESULT>"
        for k, v, u in results
    ]
    result_xml = "\n".join(xml_blocks)

    m = geemap.Map()
    m.setCenter(67.2, 52.3, 6)
    m.addLayer(
        mcd_2015.updateMask(in_study),
        {"min": 10, "max": 14, "palette": ["feb24c", "31a354", "2b8cbe"]},
        "MODIS Land Cover 2015 (Kostanay, Akmola, North Kazakhstan)",
    )

    return result_xml, m
