import ee
import geemap


def gee_main(
    s1_vv_threshold_db: float = -15.5,
    s1_drop_threshold_db: float = -3.0,
    modis_mndwi_threshold: float = 0.10,
    perm_water_occurrence_pct: float = 80.0,
    max_floodplain_elev_m: float = 280.0,
) -> tuple[str, geemap.Map]:
    """Compare multi-sensor flooded area and cropland exposure across the ~165,000 km^2
    Indus River Basin flood domain in Pakistan (Aug 25 - Sep 10, 2022) and quantify
    urban flood exposure around Larkana, Sindh.
    """
    # 1. Delineate the ~165,000 km^2 Lower/Middle Indus alluvial flood domain in Pakistan
    # HydroSHEDS Level 3 (WWF/HydroSHEDS/v1/Basins/hybas_3) captures the entire Indus River Basin!
    pak = (
        ee.FeatureCollection("FAO/GAUL_SIMPLIFIED_500m/2015/level0")
        .filter(ee.Filter.eq("ADM0_NAME", "Pakistan"))
        .geometry()
    )
    indus_box = ee.Geometry.Rectangle([66.2, 23.7, 74.5, 32.8])
    hybas_indus = (
        ee.FeatureCollection("WWF/HydroSHEDS/v1/Basins/hybas_3")
        .filterBounds(ee.Geometry.Point([68.3, 27.5]))
        .geometry()
    )
    indus_pak_geom = pak.intersection(hybas_indus, 1000).intersection(indus_box, 1000)

    # Delineate Larkana District, Sindh via point-in-polygon at Larkana city (68.212E, 27.559N)
    larkana_pt = ee.Geometry.Point([68.212, 27.559])
    larkana_fc = ee.FeatureCollection("FAO/GAUL_SIMPLIFIED_500m/2025/level2").filterBounds(larkana_pt)
    larkana_geom = larkana_fc.geometry()

    # 2. Terrain & Permanent Water Masks
    dem = ee.Image("USGS/SRTMGL1_003").select("elevation")
    slope = ee.Terrain.slope(dem)
    # Low-relief Indus alluvial plain mask (< 200 m elevation, slope < 5 deg for flood detection)
    domain_mask = dem.lt(max_floodplain_elev_m)
    flat_mask = domain_mask.And(slope.lt(5.0))

    gsw_occ = ee.Image("JRC/GSW1_4/GlobalSurfaceWater").select("occurrence").unmask(0)
    wc = ee.ImageCollection("ESA/WorldCover/v200").first().select("Map")
    perm_water = gsw_occ.gte(perm_water_occurrence_pct).Or(wc.eq(80))
    non_perm_flat = flat_mask.And(perm_water.Not())

    cropland_mask = wc.eq(40).And(domain_mask)
    urban_mask = wc.eq(50)

    # 3. Sentinel-1 SAR Flood Detection (Aug 25 - Sep 10, 2022 vs Apr 1 - Jun 15, 2022 dry baseline)
    # End date in GEE filterDate is exclusive, so '2022-09-11' includes all of Sep 10, 2022.
    s1_col = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(indus_pak_geom)
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .select("VV")
    )
    s1_pre = s1_col.filterDate("2022-04-01", "2022-06-15").median()
    s1_flood_col = s1_col.filterDate("2022-08-25", "2022-09-11")
    s1_flood_min = s1_flood_col.min()

    # Require both low flood-period backscatter and clear drop relative to pre-monsoon baseline
    # to prevent false positives over dry sandy deserts (Thar/Cholistan).
    s1_flood_mask = (
        s1_flood_min.lt(s1_vv_threshold_db)
        .And(s1_flood_min.subtract(s1_pre).lt(s1_drop_threshold_db))
        .And(non_perm_flat)
    )

    # 4. MODIS Terra Daily Surface Reflectance Optical Flood Detection (Aug 25 - Sep 10, 2022)
    def prep_modis_water(img: ee.Image) -> ee.Image:
        state = img.select("state_1km")
        # Bits 0-1 == 0 (clear), bit 2 == 0 (no cloud shadow)
        clear = state.bitwiseAnd(3).eq(0).And(state.bitwiseAnd(4).eq(0))
        red = img.select("sur_refl_b01").multiply(0.0001)
        nir = img.select("sur_refl_b02").multiply(0.0001)
        green = img.select("sur_refl_b04").multiply(0.0001)
        swir1 = img.select("sur_refl_b06").multiply(0.0001)
        mndwi = green.subtract(swir1).divide(green.add(swir1).add(1e-6))
        ndvi = nir.subtract(red).divide(nir.add(red).add(1e-6))
        # Open/turbid floodwater in Indus plain: positive MNDWI, low NIR reflectance, low NDVI
        water = mndwi.gt(modis_mndwi_threshold).And(nir.lt(0.16)).And(ndvi.lt(0.20))
        return water.updateMask(clear).rename("modis_water")

    modis_col = (
        ee.ImageCollection("MODIS/061/MOD09GA")
        .filterBounds(indus_pak_geom)
        .filterDate("2022-08-25", "2022-09-11")
        .map(prep_modis_water)
    )

    # Maximum clear-sky optical flood extent over the 17-day window
    modis_flood_mask = modis_col.max().unmask(0).gt(0).And(non_perm_flat)
    combined_flood_mask = s1_flood_mask.Or(modis_flood_mask)

    # 5. Regional Area Integrations across the Indus Flood Domain (km^2)
    pix_km2 = ee.Image.pixelArea().divide(1e6)
    regional_stack = ee.Image.cat([
        domain_mask.multiply(pix_km2).rename("domain_km2"),
        cropland_mask.multiply(pix_km2).rename("total_crop_km2"),
        s1_flood_mask.multiply(pix_km2).rename("s1_flood_km2"),
        modis_flood_mask.multiply(pix_km2).rename("modis_flood_km2"),
        combined_flood_mask.multiply(pix_km2).rename("union_flood_km2"),
        s1_flood_mask.And(cropland_mask).multiply(pix_km2).rename("s1_crop_flood_km2"),
        modis_flood_mask.And(cropland_mask).multiply(pix_km2).rename("modis_crop_flood_km2"),
        combined_flood_mask.And(cropland_mask).multiply(pix_km2).rename("union_crop_flood_km2"),
    ])

    reg_stats = regional_stack.reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=indus_pak_geom,
        scale=250,
        maxPixels=1e10,
        bestEffort=True,
        tileScale=4,
    )

    # 6. High-Resolution (30 m) Flood & Urban Exposure around Larkana, Sindh
    # Augment SAR with cloud-screened Sentinel-2 MNDWI over Larkana to capture peri-urban/urban water
    def prep_s2_larkana(img: ee.Image) -> ee.Image:
        scl = img.select("SCL")
        clear = scl.neq(3).And(scl.neq(8)).And(scl.neq(9)).And(scl.neq(10))
        green = img.select("B3").multiply(0.0001)
        nir = img.select("B8").multiply(0.0001)
        swir1 = img.select("B11").multiply(0.0001)
        mndwi = green.subtract(swir1).divide(green.add(swir1).add(1e-6))
        water = mndwi.gt(0.05).And(nir.lt(0.18))
        return water.updateMask(clear).rename("s2_water")

    s2_larkana = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(larkana_geom)
        .filterDate("2022-08-25", "2022-09-11")
        .map(prep_s2_larkana)
    )
    s2_larkana_water = (
        ee.Algorithms.If(
            s2_larkana.size().gt(0),
            s2_larkana.max().unmask(0).gt(0).And(perm_water.Not()),
            ee.Image.constant(0).rename("s2_water"),
        )
    )
    s2_larkana_mask = ee.Image(s2_larkana_water)
    larkana_flood = s1_flood_mask.Or(s2_larkana_mask)

    larkana_stack = ee.Image.cat([
        ee.Image.constant(1).multiply(pix_km2).rename("larkana_total_km2"),
        larkana_flood.multiply(pix_km2).rename("larkana_flood_km2"),
        larkana_flood.And(cropland_mask).multiply(pix_km2).rename("larkana_crop_flood_km2"),
        urban_mask.multiply(pix_km2).rename("larkana_urban_total_km2"),
        s1_flood_mask.And(urban_mask).multiply(pix_km2).rename("larkana_urban_s1_flood_km2"),
        larkana_flood.And(urban_mask).multiply(pix_km2).rename("larkana_urban_flood_km2"),
    ])

    lark_stats = larkana_stack.reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=larkana_geom,
        scale=30,
        maxPixels=1e10,
        bestEffort=True,
        tileScale=2,
    )

    all_stats = ee.Dictionary({
        "lark_cnt": larkana_fc.size(),
        "s1_cnt": s1_flood_col.size(),
        "mod_cnt": modis_col.size(),
        "reg": reg_stats,
        "lark": lark_stats,
    }).getInfo()
    if all_stats["lark_cnt"] == 0 or all_stats["s1_cnt"] == 0 or all_stats["mod_cnt"] == 0:
        raise ValueError(f"Missing input collections: {all_stats}")
    reg = all_stats["reg"]
    lark = all_stats["lark"]

    if reg.get("domain_km2") is None or lark.get("larkana_total_km2") is None:
        raise ValueError(f"Incomplete reduction stats: {all_stats}")

    domain_km2 = float(reg["domain_km2"])
    total_crop_km2 = float(reg["total_crop_km2"])
    s1_flood_km2 = float(reg["s1_flood_km2"])
    modis_flood_km2 = float(reg["modis_flood_km2"])
    union_flood_km2 = float(reg["union_flood_km2"])
    s1_crop_km2 = float(reg["s1_crop_flood_km2"])
    modis_crop_km2 = float(reg["modis_crop_flood_km2"])
    union_crop_km2 = float(reg["union_crop_flood_km2"])

    union_crop_pct_of_cropland = (100.0 * union_crop_km2 / total_crop_km2) if total_crop_km2 > 0 else 0.0
    crop_share_of_union_flood_pct = (100.0 * union_crop_km2 / union_flood_km2) if union_flood_km2 > 0 else 0.0

    lark_total_km2 = float(lark["larkana_total_km2"])
    lark_flood_km2 = float(lark["larkana_flood_km2"])
    lark_crop_flood_km2 = float(lark["larkana_crop_flood_km2"])
    lark_urban_total_km2 = float(lark["larkana_urban_total_km2"])
    lark_urban_s1_km2 = float(lark["larkana_urban_s1_flood_km2"])
    lark_urban_flood_km2 = float(lark["larkana_urban_flood_km2"])
    lark_urban_flood_pct = (
        100.0 * lark_urban_flood_km2 / lark_urban_total_km2 if lark_urban_total_km2 > 0 else 0.0
    )

    results = [
        ("indus_flood_domain_area", f"{domain_km2:.1f}", "km^2"),
        ("s1_sar_flooded_area", f"{s1_flood_km2:.1f}", "km^2"),
        ("modis_optical_flooded_area", f"{modis_flood_km2:.1f}", "km^2"),
        ("multi_sensor_union_flooded_area", f"{union_flood_km2:.1f}", "km^2"),
        ("indus_baseline_cropland_area", f"{total_crop_km2:.1f}", "km^2"),
        ("s1_sar_flooded_cropland_area", f"{s1_crop_km2:.1f}", "km^2"),
        ("modis_optical_flooded_cropland_area", f"{modis_crop_km2:.1f}", "km^2"),
        ("multi_sensor_union_flooded_cropland_area", f"{union_crop_km2:.1f}", "km^2"),
        ("flooded_share_of_indus_cropland", f"{union_crop_pct_of_cropland:.2f}", "percentage"),
        ("cropland_share_of_total_flooded_area", f"{crop_share_of_union_flood_pct:.2f}", "percentage"),
        ("larkana_district_area", f"{lark_total_km2:.1f}", "km^2"),
        ("larkana_district_flooded_area", f"{lark_flood_km2:.1f}", "km^2"),
        ("larkana_district_flooded_cropland_area", f"{lark_crop_flood_km2:.1f}", "km^2"),
        ("larkana_total_urban_builtup_area", f"{lark_urban_total_km2:.2f}", "km^2"),
        ("larkana_s1_sar_flooded_urban_area", f"{lark_urban_s1_km2:.2f}", "km^2"),
        ("larkana_multi_sensor_flooded_urban_area", f"{lark_urban_flood_km2:.2f}", "km^2"),
        ("larkana_urban_flood_exposure_percentage", f"{lark_urban_flood_pct:.2f}", "percentage"),
    ]

    result_xml = "\n".join(
        f"<RESULT><VARIABLE_NAME>{k}</VARIABLE_NAME><VALUE>{v}</VALUE><UNITS>{u}</UNITS></RESULT>"
        for k, v, u in results
    )

    m = geemap.Map(center=[27.56, 68.21], zoom=7)
    m.addLayer(combined_flood_mask.selfMask().clip(indus_pak_geom), {"palette": ["08519c"]}, "Multi-Sensor Flood Extent (Aug 25 - Sep 10, 2022)")

    return result_xml, m
