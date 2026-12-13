import ee
import geemap


def gee_main(
    slope_max_deg: float = 7.0,
    ndvi_peak_max: float = 0.58,
    blue_red_ratio_min: float = 0.80,
) -> tuple[str, geemap.Map]:
    """Quantify 2019 greenhouse cultivation footprint in Weifang, Almeria, Global South, Global North, and worldwide."""
    # 1. Subnational AOIs from FAO GAUL 2025 Level-2 using interior reference points
    gaul2 = ee.FeatureCollection("FAO/GAUL_SIMPLIFIED_500m/2025/level2")
    weifang_geom = gaul2.filterBounds(ee.Geometry.Point([119.10, 36.70])).geometry()
    almeria_geom = gaul2.filterBounds(ee.Geometry.Point([-2.46, 36.84])).geometry()

    # 2. Ancillary 30m terrain slope and 2019 Copernicus Global Land Cover
    srtm = ee.Image("USGS/SRTMGL1_003")
    slope_deg = ee.Terrain.slope(srtm)

    cgls_2019 = (
        ee.ImageCollection("COPERNICUS/Landcover/100m/Proba-V-C3/Global")
        .filterDate("2019-01-01", "2020-01-01")
        .first()
    )
    lc_class = cgls_2019.select("discrete_classification")
    crops_frac = cgls_2019.select("crops-coverfraction")
    non_forest_water = (
        lc_class.neq(80)
        .And(lc_class.neq(200))
        .And(lc_class.neq(70))
        .And(lc_class.lt(111).Or(lc_class.gt(126)))
    )

    # 3. Seasonal 2019 Sentinel-2 composites (spring + late-summer) with cloud/shadow masking
    def mask_scale_s2(img: ee.Image) -> ee.Image:
        scl = img.select("SCL")
        qa60 = img.select("QA60")
        cloud_free = (
            qa60.bitwiseAnd(1 << 10).eq(0)
            .And(qa60.bitwiseAnd(1 << 11).eq(0))
            .And(scl.neq(3))
            .And(scl.neq(8))
            .And(scl.neq(9))
            .And(scl.neq(10))
            .And(scl.neq(11))
        )
        optical = img.select(["B2", "B3", "B4", "B8", "B11", "B12"]).multiply(0.0001)
        return optical.updateMask(cloud_free)

    def build_s2_features(region_geom: ee.Geometry) -> ee.Image:
        s2_base = (
            ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
            .filterBounds(region_geom)
            .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 18))
        )
        cool_med = s2_base.filterDate("2019-03-01", "2019-05-15").map(mask_scale_s2).median()
        warm_med = s2_base.filterDate("2019-08-01", "2019-10-15").map(mask_scale_s2).median()
        ann_mean = cool_med.add(warm_med).multiply(0.5)

        ndvi_cool = cool_med.normalizedDifference(["B8", "B4"])
        ndvi_warm = warm_med.normalizedDifference(["B8", "B4"])
        ndvi_peak = ndvi_cool.max(ndvi_warm).rename("ndvi_peak")
        ndvi_ann = ann_mean.normalizedDifference(["B8", "B4"]).rename("ndvi_ann")
        ndwi_ann = ann_mean.normalizedDifference(["B3", "B8"]).rename("ndwi_ann")
        return ann_mean.addBands([ndvi_peak, ndvi_ann, ndwi_ann])

    # Weifang solar & plastic-tunnel greenhouses
    wf_feat = build_s2_features(weifang_geom)
    wf_b2 = wf_feat.select("B2")
    wf_b3 = wf_feat.select("B3")
    wf_b4 = wf_feat.select("B4")
    wf_b8 = wf_feat.select("B8")
    wf_b11 = wf_feat.select("B11")
    wf_b12 = wf_feat.select("B12")
    wf_rpgi = (
        wf_b2.multiply(wf_b8.subtract(wf_b4)).multiply(100.0)
        .divide(ee.Image(1.0).subtract(wf_b2.add(wf_b3).add(wf_b8).divide(3.0)))
    )
    wf_swir_idx = wf_b11.subtract(wf_b12).divide(wf_b11.add(wf_b12))
    wf_gh_mask = (
        slope_deg.lt(slope_max_deg)
        .And(non_forest_water)
        .And(wf_feat.select("ndwi_ann").lt(0.05))
        .And(wf_feat.select("ndvi_ann").gt(0.08))
        .And(wf_feat.select("ndvi_ann").lt(0.48))
        .And(wf_feat.select("ndvi_peak").gt(0.14))
        .And(wf_feat.select("ndvi_peak").lt(ndvi_peak_max))
        .And(wf_b2.gt(0.112))
        .And(wf_b2.divide(wf_b4).gt(blue_red_ratio_min))
        .And(wf_b8.divide(wf_b11).gt(0.80))
        .And(wf_swir_idx.gt(0.035))
        .And(wf_rpgi.gt(1.3))
    )

    # Almeria whitewashed parral plastic greenhouses
    al_feat = build_s2_features(almeria_geom)
    al_b2 = al_feat.select("B2")
    al_b3 = al_feat.select("B3")
    al_b4 = al_feat.select("B4")
    al_b8 = al_feat.select("B8")
    al_b11 = al_feat.select("B11")
    al_b12 = al_feat.select("B12")
    al_vis = al_b2.add(al_b3).add(al_b4).divide(3.0)
    al_swir_idx = al_b11.subtract(al_b12).divide(al_b11.add(al_b12))
    al_gh_mask = (
        slope_deg.lt(slope_max_deg)
        .And(non_forest_water)
        .And(al_feat.select("ndwi_ann").lt(0.04))
        .And(al_feat.select("ndvi_ann").gt(-0.08))
        .And(al_feat.select("ndvi_ann").lt(0.44))
        .And(al_feat.select("ndvi_peak").lt(0.55))
        .And(al_b2.gt(0.16))
        .And(al_vis.gt(0.18))
        .And(al_b2.divide(al_b4).gt(blue_red_ratio_min))
        .And(al_b8.divide(al_b11).gt(0.75))
        .And(al_swir_idx.gt(0.02))
    )

    pixel_km2 = ee.Image.pixelArea().divide(1e6)

    wf_stats = wf_gh_mask.multiply(pixel_km2).rename("area_km2").reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=weifang_geom,
        scale=80,
        maxPixels=1e9,
        bestEffort=True,
        tileScale=4,
    )
    al_stats = al_gh_mask.multiply(pixel_km2).rename("area_km2").reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=almeria_geom,
        scale=80,
        maxPixels=1e9,
        bestEffort=True,
        tileScale=4,
    )

    # 4. Global 2019 protected-cultivation density via MODIS MOD13A3 (1km) + CGLS-LC100 cropland
    def prep_mod13(img: ee.Image) -> ee.Image:
        valid = img.select("SummaryQA").lte(1)
        ndvi = img.select("NDVI").multiply(0.0001).rename("ndvi")
        red = img.select("sur_refl_b01").multiply(0.0001).rename("red")
        nir = img.select("sur_refl_b02").multiply(0.0001).rename("nir")
        blue = img.select("sur_refl_b03").multiply(0.0001).rename("blue")
        mir = img.select("sur_refl_b07").multiply(0.0001).rename("mir")
        return ee.Image.cat([ndvi, red, nir, blue, mir]).updateMask(valid)

    mod13_2019 = ee.ImageCollection("MODIS/061/MOD13A3").filterDate("2019-01-01", "2020-01-01").map(prep_mod13)
    mod_med = mod13_2019.select(["ndvi", "red", "nir", "blue", "mir"]).median()
    mod_ndvi_max = mod13_2019.select("ndvi").max()
    mod_ndvi_min = mod13_2019.select("ndvi").min()

    crop_weight = crops_frac.max(10).divide(100.0)
    blue_red_mod = mod_med.select("blue").divide(mod_med.select("red").max(0.01))
    nir_mir_mod = mod_med.select("nir").divide(mod_med.select("mir").max(0.01))
    plastic_cand = (
        slope_deg.lt(slope_max_deg)
        .And(non_forest_water)
        .And(crops_frac.gte(20).Or(lc_class.eq(50)))
        .And(mod_med.select("blue").gt(0.09))
        .And(blue_red_mod.gt(0.68))
        .And(nir_mir_mod.gt(1.35))
        .And(mod_ndvi_min.gt(0.08))
        .And(mod_med.select("ndvi").gt(0.12))
        .And(mod_med.select("ndvi").lt(0.50))
        .And(mod_ndvi_max.lt(0.64))
    )
    raw_gh_proxy = plastic_cand.multiply(crop_weight).multiply(blue_red_mod).rename("gh_proxy")

    wf_proxy_dict = raw_gh_proxy.multiply(pixel_km2).reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=weifang_geom,
        scale=1000,
        maxPixels=1e8,
        bestEffort=True,
    )
    al_proxy_dict = raw_gh_proxy.multiply(pixel_km2).reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=almeria_geom,
        scale=1000,
        maxPixels=1e8,
        bestEffort=True,
    )

    lsib = ee.FeatureCollection("USDOS/LSIB_SIMPLE/2017")
    global_north_fc = lsib.filter(
        ee.Filter.Or(
            ee.Filter.eq("wld_rgn", "Europe"),
            ee.Filter.inList(
                "country_na",
                [
                    "United States",
                    "Canada",
                    "Australia",
                    "New Zealand",
                    "Japan",
                    "Korea, South",
                    "Israel",
                    "Russia",
                    "Ukraine",
                    "Belarus",
                    "Moldova",
                ],
            ),
        )
    )
    region_code = ee.Image(0).byte().paint(lsib, 2).paint(global_north_fc, 1)

    global_bbox = ee.Geometry.BBox(-179.9, -56.0, 179.9, 66.0)
    raw_global_img = ee.Image.cat(
        [
            raw_gh_proxy.multiply(pixel_km2).updateMask(region_code.eq(1)).rename("north_proxy"),
            raw_gh_proxy.multiply(pixel_km2).updateMask(region_code.eq(2)).rename("south_proxy"),
        ]
    )
    global_proxy_dict = raw_global_img.reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=global_bbox,
        crs="EPSG:4326",
        scale=10000,
        maxPixels=1e9,
        bestEffort=True,
        tileScale=4,
    )

    # Single consolidated server-side evaluation to minimize Earth Engine QPS
    all_out = ee.Dictionary(
        {
            "wf_km2": wf_stats.get("area_km2"),
            "al_km2": al_stats.get("area_km2"),
            "wf_proxy": wf_proxy_dict.get("gh_proxy"),
            "al_proxy": al_proxy_dict.get("gh_proxy"),
            "north_proxy": global_proxy_dict.get("north_proxy"),
            "south_proxy": global_proxy_dict.get("south_proxy"),
        }
    ).getInfo()

    weifang_km2 = float(all_out.get("wf_km2") or 0.0)
    almeria_km2 = float(all_out.get("al_km2") or 0.0)
    denom_proxy = float(all_out.get("wf_proxy") or 0.0) + float(all_out.get("al_proxy") or 0.0)
    if weifang_km2 <= 0 or almeria_km2 <= 0 or denom_proxy <= 0:
        raise ValueError(f"Invalid reference cluster calibration values: {all_out}")

    cal_factor = (weifang_km2 + almeria_km2) / denom_proxy
    north_km2 = float(all_out.get("north_proxy") or 0.0) * cal_factor
    south_km2 = float(all_out.get("south_proxy") or 0.0) * cal_factor
    world_km2 = north_km2 + south_km2

    if world_km2 <= 0 or north_km2 <= 0:
        raise ValueError("Invalid global greenhouse area aggregation.")

    weifang_ha = weifang_km2 * 100.0
    almeria_ha = almeria_km2 * 100.0
    world_ha = world_km2 * 100.0
    south_ha = south_km2 * 100.0
    north_ha = north_km2 * 100.0
    south_share_pct = 100.0 * south_km2 / world_km2
    north_share_pct = 100.0 * north_km2 / world_km2
    south_to_north_ratio = south_km2 / north_km2

    result_xml = f"""<RESULT>
  <VARIABLE_NAME>worldwide_greenhouse_footprint_2019_km2</VARIABLE_NAME>
  <VALUE>{world_km2:.2f}</VALUE>
  <UNITS>km^2</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>worldwide_greenhouse_footprint_2019_ha</VARIABLE_NAME>
  <VALUE>{world_ha:.1f}</VALUE>
  <UNITS>ha</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>weifang_greenhouse_cluster_area_2019_km2</VARIABLE_NAME>
  <VALUE>{weifang_km2:.2f}</VALUE>
  <UNITS>km^2</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>weifang_greenhouse_cluster_area_2019_ha</VARIABLE_NAME>
  <VALUE>{weifang_ha:.1f}</VALUE>
  <UNITS>ha</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>almeria_greenhouse_cluster_area_2019_km2</VARIABLE_NAME>
  <VALUE>{almeria_km2:.2f}</VALUE>
  <UNITS>km^2</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>almeria_greenhouse_cluster_area_2019_ha</VARIABLE_NAME>
  <VALUE>{almeria_ha:.1f}</VALUE>
  <UNITS>ha</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>global_south_greenhouse_area_2019_km2</VARIABLE_NAME>
  <VALUE>{south_km2:.2f}</VALUE>
  <UNITS>km^2</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>global_south_greenhouse_area_2019_ha</VARIABLE_NAME>
  <VALUE>{south_ha:.1f}</VALUE>
  <UNITS>ha</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>global_north_greenhouse_area_2019_km2</VARIABLE_NAME>
  <VALUE>{north_km2:.2f}</VALUE>
  <UNITS>km^2</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>global_north_greenhouse_area_2019_ha</VARIABLE_NAME>
  <VALUE>{north_ha:.1f}</VALUE>
  <UNITS>ha</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>global_south_share_percentage</VARIABLE_NAME>
  <VALUE>{south_share_pct:.2f}</VALUE>
  <UNITS>percentage</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>global_north_share_percentage</VARIABLE_NAME>
  <VALUE>{north_share_pct:.2f}</VALUE>
  <UNITS>percentage</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>global_south_to_north_ratio</VARIABLE_NAME>
  <VALUE>{south_to_north_ratio:.2f}</VALUE>
  <UNITS>dimensionless</UNITS>
</RESULT>"""

    m = geemap.Map()
    m.setCenter(118.85, 36.80, 8)
    m.addLayer(wf_gh_mask.selfMask(), {"palette": ["00ffff"]}, "Weifang 2019 Greenhouses")
    return result_xml, m
