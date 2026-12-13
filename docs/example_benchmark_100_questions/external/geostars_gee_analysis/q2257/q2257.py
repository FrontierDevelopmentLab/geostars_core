import ee
import geemap


def gee_main(
    canopy_threshold_pct: float = 10.0,
    scar_buffer_m: float = 1000.0,
    firecci_min_conf: float = 50.0,
) -> tuple[str, geemap.Map]:
    """Quantify the total and forested area burned during the August 2014 Vastmanland
    wildfire in central Sweden across multi-resolution EO archives (30m Hansen GFC,
    100m CORINE, 250m FireCCI51, 500m MCD64A1) and inspect satellite-resolvable boreal
    forest fire patch sizes in Finland (2001-2014).
    """
    # 1. Vastmanland August 2014 wildfire ROI (Sala / Surahammar / Fagersta / Norberg, Sweden)
    vast_roi = ee.Geometry.Rectangle([15.80, 59.75, 16.45, 60.10])

    gaul2 = ee.FeatureCollection("FAO/GAUL_SIMPLIFIED_500m/2025/level2")
    finland_geom = gaul2.filter(ee.Filter.eq("ISO3_CODE", "FIN")).geometry()

    # 2. Detect August 2014 Vastmanland fire scar from FireCCI51 (250m) and MCD64A1 (500m)
    firecci_2014 = (
        ee.ImageCollection("ESA/CCI/FireCCI/5_1")
        .filterDate("2014-07-01", "2014-10-01")
        .filterBounds(vast_roi)
    )
    if firecci_2014.size().getInfo() == 0:
        raise ValueError("No FireCCI51 imagery found for Summer 2014 over Vastmanland.")

    cci_burn = (
        firecci_2014.map(
            lambda img: img.select("BurnDate")
            .gt(0)
            .And(img.select("ConfidenceLevel").gte(firecci_min_conf))
        )
        .max()
        .gt(0)
    )
    # Tree cover classes in FireCCI51 LandCover band (50..100 = closed/open broadleaved, needleleaved, mixed, tree-shrub mosaic)
    cci_lc_max = firecci_2014.select("LandCover").max()
    cci_tree_burn = cci_burn.And(cci_lc_max.gte(50)).And(cci_lc_max.lte(100))

    mcd64_2014 = (
        ee.ImageCollection("MODIS/061/MCD64A1")
        .filterDate("2014-07-01", "2014-10-01")
        .filterBounds(vast_roi)
    )
    mcd_burn = mcd64_2014.map(lambda img: img.select("BurnDate").gt(0)).max().gt(0)

    # Buffered scar envelope to isolate fire-induced 30m Hansen forest loss from unrelated forestry clearcuts
    scar_union = cci_burn.Or(mcd_burn)
    scar_envelope = scar_union.focalMax(
        radius=scar_buffer_m, kernelType="circle", units="meters"
    )

    # 3. Pre-fire CORINE 2012 and post-fire CORINE 2018 (100m)
    clc_col = ee.ImageCollection("COPERNICUS/CORINE/V20/100m")
    clc_2012 = clc_col.filterDate("2011-01-01", "2013-01-01").first().select("landcover")
    clc_2018 = clc_col.filterDate("2017-01-01", "2019-01-01").first().select("landcover")

    # Closed/mature forest classes (311=broadleaved, 312=coniferous, 313=mixed)
    corine_2012_forest_strict = clc_2012.gte(311).And(clc_2012.lte(313))
    # Forest + transitional woodland-shrub (324, regenerating boreal stands)
    corine_2012_forest_woodland = corine_2012_forest_strict.Or(clc_2012.eq(324))

    # Forest in 2012 converted to burnt (334) or transitional woodland-shrub (324) in 2018 inside scar envelope
    corine_forest_disturbed_2018 = (
        corine_2012_forest_strict.And(clc_2018.eq(334).Or(clc_2018.eq(324)))
        .And(scar_envelope)
    )

    # 4. 30m Hansen Global Forest Change v1.13
    hansen = ee.Image("UMD/hansen/global_forest_change_2025_v1_13")
    treecover = hansen.select("treecover2000")
    lossyear = hansen.select("lossyear")

    # FAO forest definition >= 10% canopy cover (and >= 30% closed boreal canopy check)
    is_forest_10 = treecover.gte(canopy_threshold_pct)
    is_forest_30 = treecover.gte(30.0)

    # August 2014 late-summer fire: primary canopy loss in 2014 (lossyear=14) plus immediate post-fire
    # late-2014/2015 crown mortality & salvage within the FireCCI/MODIS scar
    loss_2014_in_env = lossyear.eq(14).And(scar_envelope)
    loss_2014_2015_in_scar = (lossyear.eq(14).Or(lossyear.eq(15))).And(scar_union)

    ha_img = ee.Image.pixelArea().divide(10000.0)

    # Fine-scale (30m) area reductions over Vastmanland ROI
    fine_layers = ee.Image.cat(
        [
            loss_2014_in_env.And(is_forest_10).multiply(ha_img).rename("hansen_forest10_loss2014_ha"),
            loss_2014_in_env.And(is_forest_30).multiply(ha_img).rename("hansen_forest30_loss2014_ha"),
            loss_2014_2015_in_scar.And(is_forest_10).multiply(ha_img).rename("hansen_forest10_loss14_15_scar_ha"),
            corine_forest_disturbed_2018.multiply(ha_img).rename("corine_2012_2018_forest_disturbed_ha"),
        ]
    )

    # Moderate-scale (100m-250m) burned perimeter & forested burn reductions
    mod_layers = ee.Image.cat(
        [
            cci_burn.multiply(ha_img).rename("cci_total_burned_ha"),
            cci_tree_burn.multiply(ha_img).rename("cci_tree_lc_burned_ha"),
            cci_burn.And(corine_2012_forest_strict).multiply(ha_img).rename("cci_corine_strict_forest_burned_ha"),
            cci_burn.And(corine_2012_forest_woodland).multiply(ha_img).rename("cci_corine_forest_woodland_burned_ha"),
            mcd_burn.multiply(ha_img).rename("mcd_total_burned_ha"),
            mcd_burn.And(corine_2012_forest_woodland).multiply(ha_img).rename("mcd_corine_forest_woodland_burned_ha"),
        ]
    )

    fine_stats = fine_layers.reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=vast_roi,
        scale=30,
        maxPixels=1e10,
        bestEffort=True,
    )
    mod_stats = mod_layers.reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=vast_roi,
        scale=100,
        maxPixels=1e10,
        bestEffort=True,
    )

    # 5. Inspect satellite-resolvable boreal forest fire patches in Finland (2001-2014, FireCCI51 250m)
    fin_cci = (
        ee.ImageCollection("ESA/CCI/FireCCI/5_1")
        .filterDate("2001-01-01", "2015-01-01")
        .filterBounds(finland_geom)
    )
    fin_forest_burn_any = (
        fin_cci.map(
            lambda img: img.select("BurnDate")
            .gt(0)
            .And(img.select("ConfidenceLevel").gte(firecci_min_conf))
            .And(img.select("LandCover").gte(50))
            .And(img.select("LandCover").lte(100))
        )
        .max()
        .gt(0)
    )
    # Equal-area European LAEA (EPSG:3035) at 250m: each pixel is exactly 6.25 ha
    proj_fin = ee.Projection("EPSG:3035").atScale(250)
    fin_reproj = fin_forest_burn_any.reproject(proj_fin)
    fin_conn_px = fin_reproj.selfMask().connectedPixelCount(128, True).unmask(0)
    fin_patch_ha = fin_conn_px.multiply(6.25).rename("fin_patch_ha")
    fin_ge10_mask = fin_reproj.And(fin_patch_ha.gte(10.0))

    fin_stats = ee.Image.cat(
        [
            fin_reproj.multiply(6.25).rename("fin_total_forest_burned_2001_2014_ha"),
            fin_ge10_mask.multiply(6.25).rename("fin_ge10ha_forest_burned_2001_2014_ha"),
        ]
    ).reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=finland_geom,
        crs="EPSG:3035",
        scale=250,
        maxPixels=1e10,
        bestEffort=True,
    )
    fin_min_patch = fin_patch_ha.updateMask(fin_reproj).reduceRegion(
        reducer=ee.Reducer.min(),
        geometry=finland_geom,
        crs="EPSG:3035",
        scale=250,
        maxPixels=1e10,
        bestEffort=True,
    )

    out = ee.Dictionary(
        {
            "fine": fine_stats,
            "mod": mod_stats,
            "fin": fin_stats,
            "fin_min": fin_min_patch,
        }
    ).getInfo()

    fs = out["fine"]
    ms = out["mod"]
    fns = out["fin"]
    fnm = out["fin_min"]

    if fs is None or ms is None:
        raise ValueError("Failed to compute Vastmanland wildfire statistics.")

    results = [
        ("vastmanland_forested_burned_area_firecci_corine_forest_woodland", round(float(ms["cci_corine_forest_woodland_burned_ha"]), 1), "ha"),
        ("vastmanland_forested_burned_area_firecci_corine_strict_forest", round(float(ms["cci_corine_strict_forest_burned_ha"]), 1), "ha"),
        ("vastmanland_forested_burned_area_firecci_tree_landcover", round(float(ms["cci_tree_lc_burned_ha"]), 1), "ha"),
        ("vastmanland_forested_burned_area_hansen30m_2014_loss", round(float(fs["hansen_forest10_loss2014_ha"]), 1), "ha"),
        ("vastmanland_forested_burned_area_hansen30m_2014_2015_scar_loss", round(float(fs["hansen_forest10_loss14_15_scar_ha"]), 1), "ha"),
        ("vastmanland_forested_burned_area_corine_2012_to_2018_disturbed", round(float(fs["corine_2012_2018_forest_disturbed_ha"]), 1), "ha"),
        ("vastmanland_forested_burned_area_mcd64_corine_forest_woodland", round(float(ms["mcd_corine_forest_woodland_burned_ha"]), 1), "ha"),
        ("vastmanland_total_burned_area_firecci", round(float(ms["cci_total_burned_ha"]), 1), "ha"),
        ("vastmanland_total_burned_area_mcd64", round(float(ms["mcd_total_burned_ha"]), 1), "ha"),
        ("finland_firecci_min_detectable_boreal_fire_patch_2001_2014", round(float(fnm["fin_patch_ha"]), 2), "ha"),
        ("finland_firecci_total_boreal_forest_burned_2001_2014", round(float(fns["fin_total_forest_burned_2001_2014_ha"]), 1), "ha"),
        ("finland_firecci_ge10ha_boreal_forest_burned_2001_2014", round(float(fns["fin_ge10ha_forest_burned_2001_2014_ha"]), 1), "ha"),
    ]

    xml_blocks = [
        f"<RESULT>\n  <VARIABLE_NAME>{k}</VARIABLE_NAME>\n  <VALUE>{v}</VALUE>\n  <UNITS>{u}</UNITS>\n</RESULT>"
        for k, v, u in results
    ]
    result_xml = "\n".join(xml_blocks)

    m = geemap.Map()
    m.centerObject(vast_roi, 10)
    m.addLayer(
        clc_2012.clip(vast_roi),
        {"min": 111, "max": 523},
        "Pre-fire CORINE 2012 Land Cover",
    )
    m.addLayer(
        cci_burn.clip(vast_roi).selfMask(),
        {"palette": ["orange"]},
        "FireCCI51 August 2014 Burned Perimeter (250m)",
    )
    m.addLayer(
        loss_2014_2015_in_scar.And(is_forest_10).clip(vast_roi).selfMask(),
        {"palette": ["red"]},
        "Hansen 30m Forest Loss in Scar (2014-2015)",
    )

    return result_xml, m
