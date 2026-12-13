import math
import ee
import geemap


def gee_main(
    dnbr_burned_threshold: float = 0.10,
    dnbr_mod_low_threshold: float = 0.27,
    dnbr_mod_high_threshold: float = 0.44,
    dnbr_high_threshold: float = 0.66,
    severe_erosion_threshold_t_ha: float = 2.0,
) -> tuple[str, geemap.Map]:
    """Quantify 2014 Malesina wildfire burned area, dominant burn severity extent,
    and post-fire winter soil loss rates & erosion percentages in 2015 and 2020."""

    # Malesina peninsula / Lokroi coastal hills AOI in Central Greece
    aoi = ee.Geometry.Rectangle([23.10, 38.53, 23.38, 38.68])

    # 1. Load SRTM 30m DEM for coastline/land masking and topographic LS factor
    srtm = ee.Image("USGS/SRTMGL1_003").select("elevation")
    land_mask = srtm.gt(1)

    # 2. Check MODIS MCD64A1 in 2014 to locate exact fire core & burn DOY
    mcd64 = (
        ee.ImageCollection("MODIS/061/MCD64A1")
        .filterBounds(aoi)
        .filterDate("2014-05-01", "2014-11-01")
        .select("BurnDate")
    )
    modis_burn_max = mcd64.max().updateMask(land_mask)
    modis_burn_mask = modis_burn_max.gt(0)

    modis_stats = modis_burn_max.updateMask(modis_burn_mask).reduceRegion(
        reducer=ee.Reducer.minMax().combine(ee.Reducer.count(), sharedInputs=True),
        geometry=aoi,
        scale=500,
        maxPixels=1e8,
        bestEffort=True,
    ).getInfo()

    modis_count = modis_stats.get("BurnDate_count") or 0
    min_doy = modis_stats.get("BurnDate_min")
    max_doy = modis_stats.get("BurnDate_max")

    # Determine pre-fire and post-fire date windows in summer 2014
    # Using late June - early August pre-fire avoids May-early June cereal harvest artifacts
    if modis_count > 0 and min_doy is not None and max_doy is not None:
        pre_end = ee.Date.fromYMD(2014, 1, 1).advance(int(min_doy) - 3, "day")
        pre_start = pre_end.advance(-60, "day")
        post_start = ee.Date.fromYMD(2014, 1, 1).advance(int(max_doy) + 2, "day")
        post_end = post_start.advance(60, "day")
        # Buffer at native 500m MODIS grid (6 pixels = 3 km) to avoid expensive 30m meter-kernel convolution
        fire_search_mask = (
            modis_burn_mask.unmask(0)
            .reproject(crs="EPSG:4326", scale=500)
            .focal_max(radius=6, units="pixels")
            .gt(0)
            .And(land_mask)
        )
    else:
        pre_start = ee.Date("2014-06-15")
        pre_end = ee.Date("2014-08-08")
        post_start = ee.Date("2014-08-12")
        post_end = ee.Date("2014-10-15")
        fire_search_mask = land_mask

    # 3. Landsat 8 C2 L2 cloud/shadow/water masking and optical scaling
    def prep_l8(img: ee.Image) -> ee.Image:
        qa = img.select("QA_PIXEL")
        # Mask Fill(0), DilatedCloud(1), Cirrus(2), Cloud(3), CloudShadow(4), Snow(5), Water(7)
        clear = (
            qa.bitwiseAnd(1 << 0).eq(0)
            .And(qa.bitwiseAnd(1 << 1).eq(0))
            .And(qa.bitwiseAnd(1 << 2).eq(0))
            .And(qa.bitwiseAnd(1 << 3).eq(0))
            .And(qa.bitwiseAnd(1 << 4).eq(0))
            .And(qa.bitwiseAnd(1 << 5).eq(0))
            .And(qa.bitwiseAnd(1 << 7).eq(0))
        )
        radsat = img.select("QA_RADSAT").eq(0)
        sr = (
            img.select(["SR_B4", "SR_B5", "SR_B7"])
            .multiply(0.0000275)
            .add(-0.2)
            .clamp(0.0001, 1.0)
        )
        nbr = sr.normalizedDifference(["SR_B5", "SR_B7"]).rename("NBR")
        ndvi = sr.normalizedDifference(["SR_B5", "SR_B4"]).rename("NDVI")
        return (
            sr.addBands([nbr, ndvi])
            .updateMask(clear)
            .updateMask(radsat)
            .updateMask(land_mask)
        )

    l8_col = (
        ee.ImageCollection("LANDSAT/LC08/C02/T1_L2")
        .filterBounds(aoi)
        .filter(ee.Filter.lt("CLOUD_COVER", 65))
    )

    pre_col = l8_col.filterDate(pre_start, pre_end).map(prep_l8)
    post_col = l8_col.filterDate(post_start, post_end).map(prep_l8)

    if pre_col.size().getInfo() == 0 or post_col.size().getInfo() == 0:
        raise ValueError("Empty pre-fire or post-fire Landsat 8 collection over Malesina.")

    pre_comp = pre_col.median()
    post_comp = post_col.median()

    dnbr = pre_comp.select("NBR").subtract(post_comp.select("NBR")).rename("dNBR")

    # Require pre-fire vegetated cover (NDVI > 0.22) and post-fire burn signature (NBR_post < 0.18)
    burned_mask = (
        dnbr.gte(dnbr_burned_threshold)
        .And(pre_comp.select("NDVI").gt(0.22))
        .And(post_comp.select("NBR").lt(0.18))
        .And(fire_search_mask)
        .rename("burned")
    )

    # USGS / Key & Benson (2006) Burn Severity Classes within burned perimeter:
    # 1: Low (0.10 - 0.27), 2: Moderate-Low (0.27 - 0.44),
    # 3: Moderate-High (0.44 - 0.66), 4: High (>= 0.66)
    severity_class = (
        ee.Image(0)
        .where(dnbr.gte(dnbr_burned_threshold).And(dnbr.lt(dnbr_mod_low_threshold)), 1)
        .where(dnbr.gte(dnbr_mod_low_threshold).And(dnbr.lt(dnbr_mod_high_threshold)), 2)
        .where(dnbr.gte(dnbr_mod_high_threshold).And(dnbr.lt(dnbr_high_threshold)), 3)
        .where(dnbr.gte(dnbr_high_threshold), 4)
        .updateMask(burned_mask)
        .rename("severity")
    )

    pixel_area_ha = ee.Image.pixelArea().divide(1e4)
    pixel_area_km2 = ee.Image.pixelArea().divide(1e6)

    area_bands = ee.Image.cat([
        pixel_area_km2.updateMask(burned_mask).rename("burned_km2"),
        pixel_area_ha.updateMask(burned_mask).rename("burned_ha"),
        pixel_area_km2.updateMask(severity_class.eq(1)).rename("sev1_low_km2"),
        pixel_area_km2.updateMask(severity_class.eq(2)).rename("sev2_modlow_km2"),
        pixel_area_km2.updateMask(severity_class.eq(3)).rename("sev3_modhigh_km2"),
        pixel_area_km2.updateMask(severity_class.eq(4)).rename("sev4_high_km2"),
    ])

    area_stats = area_bands.reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=aoi,
        scale=30,
        maxPixels=1e9,
        bestEffort=True,
    ).getInfo()

    total_burned_km2 = float(area_stats.get("burned_km2") or 0.0)
    total_burned_ha = float(area_stats.get("burned_ha") or 0.0)
    if total_burned_km2 <= 0.0:
        raise ValueError("Burned area evaluated to zero; check fire window and AOI.")

    sev_4class = {
        "low": float(area_stats.get("sev1_low_km2") or 0.0),
        "moderate_low": float(area_stats.get("sev2_modlow_km2") or 0.0),
        "moderate_high": float(area_stats.get("sev3_modhigh_km2") or 0.0),
        "high": float(area_stats.get("sev4_high_km2") or 0.0),
    }
    sev_3class = {
        "low": sev_4class["low"],
        "moderate": sev_4class["moderate_low"] + sev_4class["moderate_high"],
        "high": sev_4class["high"],
    }

    dom_4_name, dom_4_km2 = max(sev_4class.items(), key=lambda kv: kv[1])
    dom_3_name, dom_3_km2 = max(sev_3class.items(), key=lambda kv: kv[1])

    # 4. RUSLE / G2 Winter Soil Loss Model over the Malesina Burned Area
    # 4a. Topographic LS factor from 30m SRTM (McCool et al. 1987 / RUSLE)
    slope_deg = ee.Terrain.slope(srtm)
    slope_rad = slope_deg.multiply(math.pi / 180.0)
    sin_theta = slope_rad.sin()
    tan_theta = slope_rad.tan()
    beta_ratio = sin_theta.divide(0.0896).divide(
        sin_theta.pow(0.8).multiply(3.0).add(0.56)
    )
    m_exp = beta_ratio.divide(beta_ratio.add(1.0))
    l_factor = ee.Image(30.0 / 22.13).pow(m_exp)
    s_gentle = sin_theta.multiply(10.8).add(0.03)
    s_steep = sin_theta.multiply(16.8).subtract(0.50)
    s_factor = s_gentle.where(tan_theta.gte(0.09), s_steep).max(0.03)
    ls_factor = l_factor.multiply(s_factor).rename("LS")

    # 4b. Soil Erodibility K factor (Williams 1995 EPIC equation in SI units: t ha h ha^-1 MJ^-1 mm^-1)
    sand = ee.Image("OpenLandMap/SOL/SOL_SAND-WFRACTION_USDA-3A1A1A_M/v02").select("b0")
    clay = ee.Image("OpenLandMap/SOL/SOL_CLAY-WFRACTION_USDA-3A1A1A_M/v02").select("b0")
    silt = ee.Image(100.0).subtract(sand).subtract(clay).max(1.0)
    # OpenLandMap organic carbon b0 is in units of 5 g/kg -> 1 unit = 0.5% OC
    orgc_pct = (
        ee.Image("OpenLandMap/SOL/SOL_ORGANIC-CARBON_USDA-6A1C_M/v02")
        .select("b0")
        .multiply(0.5)
    )
    sn1 = ee.Image(1.0).subtract(sand.divide(100.0))

    f_csand = (
        sand.multiply(-0.0256)
        .multiply(ee.Image(1.0).subtract(silt.divide(100.0)))
        .exp()
        .multiply(0.3)
        .add(0.2)
    )
    f_cl_si = silt.divide(clay.add(silt).max(1.0)).pow(0.3)
    f_orgc = ee.Image(1.0).subtract(
        orgc_pct.multiply(0.25).divide(
            orgc_pct.add(orgc_pct.multiply(2.95).subtract(3.72).exp())
        )
    )
    f_hisand = ee.Image(1.0).subtract(
        sn1.multiply(0.7).divide(
            sn1.add(sn1.multiply(22.9).subtract(5.51).exp())
        )
    )
    k_factor = (
        f_csand.multiply(f_cl_si)
        .multiply(f_orgc)
        .multiply(f_hisand)
        .multiply(0.1317)
        .rename("K")
    )

    # 4c. Winter Rainfall Erosivity R factor from CHIRPS Daily at native 5.5 km scale
    # Mediterranean daily power-law erosivity r_d = 0.26 * P_d^1.50 for rainy days (P_d >= 1 mm)
    chirps = ee.ImageCollection("UCSB-CHG/CHIRPS/DAILY").filterBounds(aoi).select("precipitation")

    def compute_winter_r_scalar(start_str: str, end_str: str) -> float:
        daily_r = chirps.filterDate(start_str, end_str).map(
            lambda im: im.pow(1.50).multiply(0.26).where(im.lt(1.0), 0.0)
        )
        r_img = daily_r.sum().rename("R_winter")
        val = r_img.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=aoi,
            scale=5566,
            maxPixels=1e6,
            bestEffort=True,
        ).getInfo().get("R_winter")
        if val is None:
            raise ValueError(f"Missing CHIRPS winter erosivity for {start_str}..{end_str}")
        return float(val)

    r_val_2014 = compute_winter_r_scalar("2013-12-01", "2014-03-01")
    r_val_2015 = compute_winter_r_scalar("2014-12-01", "2015-03-01")
    r_val_2020 = compute_winter_r_scalar("2019-12-01", "2020-03-01")

    # 4d. Winter Cover-Management C factor from Landsat 8 NDVI (Van der Knijff et al. 2000)
    def compute_winter_c(start_str: str, end_str: str, fallback_start: str, fallback_end: str) -> ee.Image:
        w_col = l8_col.filterDate(start_str, end_str).map(prep_l8).select("NDVI")
        ext_col = l8_col.filterDate(fallback_start, fallback_end).map(prep_l8).select("NDVI")
        ndvi_med = w_col.median().unmask(ext_col.median()).clamp(0.01, 0.85)
        c_val = (
            ndvi_med.multiply(-2.0)
            .divide(ee.Image(1.0).subtract(ndvi_med))
            .exp()
            .clamp(0.001, 1.0)
        )
        return c_val.rename("C")

    c_pre_2014 = compute_winter_c("2013-11-15", "2014-03-31", "2013-10-01", "2014-05-15")
    c_post_2015 = compute_winter_c("2014-11-15", "2015-03-31", "2014-09-15", "2015-05-15")
    c_post_2020 = compute_winter_c("2019-11-15", "2020-03-31", "2019-10-01", "2020-05-15")

    # 4e. Winter Soil Loss A = R * K * LS * C * P (P = 1.0), units: t ha^-1 per winter
    base_kls = k_factor.multiply(ls_factor)
    loss_pre_2014 = base_kls.multiply(r_val_2014).multiply(c_pre_2014).updateMask(burned_mask).rename("loss_2014")
    loss_2015 = base_kls.multiply(r_val_2015).multiply(c_post_2015).updateMask(burned_mask).rename("loss_2015")
    loss_2020 = base_kls.multiply(r_val_2020).multiply(c_post_2020).updateMask(burned_mask).rename("loss_2020")

    erosion_reducer = ee.Reducer.mean().combine(ee.Reducer.max(), sharedInputs=True)
    erosion_stats = (
        ee.Image.cat([loss_pre_2014, loss_2015, loss_2020])
        .reduceRegion(
            reducer=erosion_reducer,
            geometry=aoi,
            scale=30,
            maxPixels=1e9,
            bestEffort=True,
        )
        .getInfo()
    )

    eroded_frac_stats = (
        ee.Image.cat([
            pixel_area_ha.updateMask(loss_pre_2014.gt(severe_erosion_threshold_t_ha)).rename("eroded_ha_2014"),
            pixel_area_ha.updateMask(loss_2015.gt(severe_erosion_threshold_t_ha)).rename("eroded_ha_2015"),
            pixel_area_ha.updateMask(loss_2020.gt(severe_erosion_threshold_t_ha)).rename("eroded_ha_2020"),
        ])
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=aoi,
            scale=30,
            maxPixels=1e9,
            bestEffort=True,
        )
        .getInfo()
    )

    max_loss_2014 = float(erosion_stats.get("loss_2014_max") or 0.0)
    max_loss_2015 = float(erosion_stats.get("loss_2015_max") or 0.0)
    max_loss_2020 = float(erosion_stats.get("loss_2020_max") or 0.0)

    mean_loss_2014 = float(erosion_stats.get("loss_2014_mean") or 0.0)
    mean_loss_2015 = float(erosion_stats.get("loss_2015_mean") or 0.0)
    mean_loss_2020 = float(erosion_stats.get("loss_2020_mean") or 0.0)

    if mean_loss_2014 <= 0.0 or mean_loss_2015 <= 0.0:
        raise ValueError("Computed mean winter soil loss is non-positive.")

    overall_erosion_pct_change_2015_vs_prefire = ((mean_loss_2015 - mean_loss_2014) / mean_loss_2014) * 100.0
    overall_erosion_pct_change_2020_vs_prefire = ((mean_loss_2020 - mean_loss_2014) / mean_loss_2014) * 100.0
    overall_erosion_pct_change_2020_vs_2015 = ((mean_loss_2020 - mean_loss_2015) / mean_loss_2015) * 100.0

    eroded_area_pct_2014 = (float(eroded_frac_stats.get("eroded_ha_2014") or 0.0) / total_burned_ha) * 100.0
    eroded_area_pct_2015 = (float(eroded_frac_stats.get("eroded_ha_2015") or 0.0) / total_burned_ha) * 100.0
    eroded_area_pct_2020 = (float(eroded_frac_stats.get("eroded_ha_2020") or 0.0) / total_burned_ha) * 100.0

    results = [
        ("total_burned_area_km2", round(total_burned_km2, 2), "km^2"),
        ("total_burned_area_ha", round(total_burned_ha, 2), "ha"),
        (f"dominant_burn_severity_{dom_4_name}_area_km2", round(dom_4_km2, 2), "km^2"),
        (f"dominant_burn_severity_{dom_4_name}_area_ha", round(dom_4_km2 * 100.0, 2), "ha"),
        (f"dominant_burn_severity_{dom_4_name}_percentage", round((dom_4_km2 / total_burned_km2) * 100.0, 2), "percentage"),
        (f"dominant_3class_severity_{dom_3_name}_area_km2", round(dom_3_km2, 2), "km^2"),
        ("low_severity_burned_area_km2", round(sev_4class["low"], 2), "km^2"),
        ("moderate_low_severity_burned_area_km2", round(sev_4class["moderate_low"], 2), "km^2"),
        ("moderate_high_severity_burned_area_km2", round(sev_4class["moderate_high"], 2), "km^2"),
        ("high_severity_burned_area_km2", round(sev_4class["high"], 2), "km^2"),
        ("prefire_2014_max_winter_soil_loss_rate", round(max_loss_2014, 2), "t ha^-1"),
        ("postfire_2015_max_winter_soil_loss_rate", round(max_loss_2015, 2), "t ha^-1"),
        ("postfire_2020_max_winter_soil_loss_rate", round(max_loss_2020, 2), "t ha^-1"),
        ("prefire_2014_mean_winter_soil_loss_rate", round(mean_loss_2014, 2), "t ha^-1"),
        ("postfire_2015_mean_winter_soil_loss_rate", round(mean_loss_2015, 2), "t ha^-1"),
        ("postfire_2020_mean_winter_soil_loss_rate", round(mean_loss_2020, 2), "t ha^-1"),
        ("overall_soil_erosion_change_2015_vs_prefire_pct", round(overall_erosion_pct_change_2015_vs_prefire, 2), "percentage"),
        ("overall_soil_erosion_change_2020_vs_prefire_pct", round(overall_erosion_pct_change_2020_vs_prefire, 2), "percentage"),
        ("overall_soil_erosion_change_2020_vs_2015_pct", round(overall_erosion_pct_change_2020_vs_2015, 2), "percentage"),
        ("accelerated_erosion_area_share_prefire_2014_pct", round(eroded_area_pct_2014, 2), "percentage"),
        ("accelerated_erosion_area_share_2015_pct", round(eroded_area_pct_2015, 2), "percentage"),
        ("accelerated_erosion_area_share_2020_pct", round(eroded_area_pct_2020, 2), "percentage"),
    ]

    xml_blocks = []
    for var_name, val, units in results:
        xml_blocks.append(
            f"<RESULT>\n  <VARIABLE_NAME>{var_name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        )
    result_xml = "\n".join(xml_blocks)

    m = geemap.Map(center=[38.61, 23.23], zoom=12)
    m.addLayer(aoi, {"color": "blue"}, "Malesina AOI")
    m.addLayer(
        severity_class,
        {"min": 1, "max": 4, "palette": ["#ffff66", "#ff9933", "#ff3300", "#800000"]},
        "2014 Burn Severity Class (1=Low..4=High)",
    )
    m.addLayer(
        loss_2015,
        {"min": 0, "max": 30, "palette": ["#f7fcb9", "#addd8e", "#feb24c", "#f03b20", "#bd0026"]},
        "Winter 2015 Soil Loss (t/ha)",
    )
    m.addLayer(
        loss_2020,
        {"min": 0, "max": 30, "palette": ["#f7fcb9", "#addd8e", "#feb24c", "#f03b20", "#bd0026"]},
        "Winter 2020 Soil Loss (t/ha)",
    )

    return result_xml, m
