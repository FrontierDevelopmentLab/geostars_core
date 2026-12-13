import ee
import geemap


def gee_main(
    forest_ndvi_threshold: float = 0.38,
    forest_nbr_threshold: float = 0.18,
    dnbr_burn_threshold: float = 0.15,
) -> tuple[str, geemap.Map]:
    """Quantify the impact of the mid-1980s wildfires on Thasos Island's overall
    forest cover and the spatial extent of the subsequent August 1989 wildfire
    using matched dry-summer Landsat 4/5 TM Collection 2 Surface Reflectance."""

    # Bounding box enclosing 100% of Thasos main island (~385 km^2) and 0% of mainland Greece
    aoi = ee.Geometry.Rectangle([24.50, 40.55, 24.80, 40.805])

    # Terrestrial coastline mask from 30m SRTM DEM
    srtm = ee.Image("USGS/SRTMGL1_003").select("elevation")
    land_mask = srtm.gt(0)

    # Landsat 4 & 5 TM Collection 2 Level 2 preprocessing
    def prep_tm(img: ee.Image) -> ee.Image:
        qa = img.select("QA_PIXEL")
        # Mask Fill(0), DilatedCloud(1), Cloud(3), CloudShadow(4), Snow(5), Water(7)
        clear = (
            qa.bitwiseAnd(1 << 0).eq(0)
            .And(qa.bitwiseAnd(1 << 1).eq(0))
            .And(qa.bitwiseAnd(1 << 3).eq(0))
            .And(qa.bitwiseAnd(1 << 4).eq(0))
            .And(qa.bitwiseAnd(1 << 5).eq(0))
            .And(qa.bitwiseAnd(1 << 7).eq(0))
        )
        radsat = img.select("QA_RADSAT").eq(0)
        sr = (
            img.select(["SR_B3", "SR_B4", "SR_B7"])
            .multiply(0.0000275)
            .add(-0.2)
            .clamp(0.0001, 1.0)
        )
        # Landsat TM: SR_B3 = Red, SR_B4 = NIR, SR_B7 = SWIR2
        ndvi = sr.normalizedDifference(["SR_B4", "SR_B3"]).rename("NDVI")
        nbr = sr.normalizedDifference(["SR_B4", "SR_B7"]).rename("NBR")
        return (
            ee.Image.cat([ndvi, nbr])
            .updateMask(clear)
            .updateMask(radsat)
            .updateMask(land_mask)
        )

    tm = (
        ee.ImageCollection("LANDSAT/LT04/C02/T1_L2")
        .merge(ee.ImageCollection("LANDSAT/LT05/C02/T1_L2"))
        .filterBounds(aoi)
        .filter(ee.Filter.lt("CLOUD_COVER", 50))
    )

    # Matched dry-summer anniversary windows (June 15 - Sept 05) to eliminate
    # spring grass flush, autumn deciduous leaf drop, and low-sun terrain shadows:
    # 1. Pre-mid-1980s baseline (dry summers 1982-1984 prior to Aug 1984 & Aug 1985 fires,
    #    gap-filled only where masked by pre-fire summer 1985 prior to 15 Aug 1985)
    pre_82_84 = (
        tm.filterDate("1982-06-15", "1982-09-05")
        .merge(tm.filterDate("1983-06-15", "1983-09-05"))
        .merge(tm.filterDate("1984-06-15", "1984-08-05"))
        .map(prep_tm)
        .median()
    )
    pre_85_fill = tm.filterDate("1985-06-15", "1985-08-10").map(prep_tm).median()
    pre_mid80s = pre_82_84.unmask(pre_85_fill).updateMask(land_mask)

    # 2. Post-mid-1980s fires dry-summer composite (1986 gap-filled with 1987)
    comp_1986 = tm.filterDate("1986-06-15", "1986-09-05").map(prep_tm).median()
    comp_1987 = tm.filterDate("1987-06-15", "1987-09-05").map(prep_tm).median()
    post_mid80s = comp_1986.unmask(comp_1987).updateMask(land_mask)

    # 3. Pre-1989 fire dry-summer composite (prior to 16 August 1989 wildfire, gap-filled with 1988)
    comp_1989_pre = tm.filterDate("1989-06-15", "1989-08-13").map(prep_tm).median()
    comp_1988 = tm.filterDate("1988-06-15", "1988-09-05").map(prep_tm).median()
    pre_1989 = comp_1989_pre.unmask(comp_1988).updateMask(land_mask)

    # 4. Post-1989 fire dry-summer anniversary composite (summer 1990 gap-filled with late-Aug/Sept 1989)
    comp_1990 = tm.filterDate("1990-06-15", "1990-09-05").map(prep_tm).median()
    comp_1989_late_sum = tm.filterDate("1989-08-22", "1989-09-25").map(prep_tm).median()
    post_1989 = comp_1990.unmask(comp_1989_late_sum).updateMask(land_mask)

    # Closed/semi-closed Mediterranean forest cover across epochs
    forest_pre_mid80s = (
        pre_mid80s.select("NDVI")
        .gte(forest_ndvi_threshold)
        .And(pre_mid80s.select("NBR").gte(forest_nbr_threshold))
    )
    forest_post_mid80s = (
        post_mid80s.select("NDVI")
        .gte(forest_ndvi_threshold)
        .And(post_mid80s.select("NBR").gte(forest_nbr_threshold))
    )
    forest_post_1989 = (
        post_1989.select("NDVI")
        .gte(forest_ndvi_threshold)
        .And(post_1989.select("NBR").gte(forest_nbr_threshold))
    )

    # Mid-1980s (1984-1985) burned scar via anniversary dNBR
    dnbr_mid80s = pre_mid80s.select("NBR").subtract(post_mid80s.select("NBR")).rename("dNBR_mid80s")
    burned_mid80s = (
        dnbr_mid80s.gte(dnbr_burn_threshold)
        .And(pre_mid80s.select("NDVI").gt(0.25))
        .And(post_mid80s.select("NBR").lt(0.16))
    )

    # Subsequent August 1989 wildfire burned scar via anniversary dNBR
    dnbr_1989 = pre_1989.select("NBR").subtract(post_1989.select("NBR")).rename("dNBR_1989")
    burned_1989 = (
        dnbr_1989.gte(dnbr_burn_threshold)
        .And(pre_1989.select("NDVI").gt(0.25))
        .And(post_1989.select("NBR").lt(0.16))
    )

    pixel_km2 = ee.Image.pixelArea().divide(1e6)
    pixel_ha = ee.Image.pixelArea().divide(1e4)

    area_stack = ee.Image.cat([
        pixel_km2.updateMask(land_mask).rename("island_area_km2"),
        pixel_km2.updateMask(forest_pre_mid80s).rename("forest_pre_mid80s_km2"),
        pixel_km2.updateMask(forest_post_mid80s).rename("forest_post_mid80s_km2"),
        pixel_km2.updateMask(forest_post_1989).rename("forest_post_1989_km2"),
        pixel_km2.updateMask(burned_mid80s).rename("burned_mid80s_km2"),
        pixel_ha.updateMask(burned_mid80s).rename("burned_mid80s_ha"),
        pixel_km2.updateMask(burned_1989).rename("burned_1989_km2"),
        pixel_ha.updateMask(burned_1989).rename("burned_1989_ha"),
        pixel_km2.updateMask(forest_pre_mid80s.And(forest_post_mid80s.Not())).rename("direct_forest_lost_mid80s_km2"),
    ])

    stats = area_stack.reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=aoi,
        scale=30,
        maxPixels=1e9,
        bestEffort=True,
    ).getInfo()

    island_km2 = float(stats.get("island_area_km2") or 0.0)
    f_pre_km2 = float(stats.get("forest_pre_mid80s_km2") or 0.0)
    f_post80s_km2 = float(stats.get("forest_post_mid80s_km2") or 0.0)
    f_post89_km2 = float(stats.get("forest_post_1989_km2") or 0.0)
    direct_lost_mid80s_km2 = float(stats.get("direct_forest_lost_mid80s_km2") or 0.0)
    burn_mid80s_km2 = float(stats.get("burned_mid80s_km2") or 0.0)
    burn_mid80s_ha = float(stats.get("burned_mid80s_ha") or 0.0)
    burn_1989_km2 = float(stats.get("burned_1989_km2") or 0.0)
    burn_1989_ha = float(stats.get("burned_1989_ha") or 0.0)

    if island_km2 <= 0.0 or f_pre_km2 <= 0.0 or burn_1989_km2 <= 0.0:
        raise ValueError("Invalid area metrics computed for Thasos Island.")

    net_forest_loss_mid80s_km2 = f_pre_km2 - f_post80s_km2
    net_forest_loss_mid80s_ha = net_forest_loss_mid80s_km2 * 100.0
    pre_forest_island_pct = (f_pre_km2 / island_km2) * 100.0
    post_mid80s_forest_island_pct = (f_post80s_km2 / island_km2) * 100.0
    post_1989_forest_island_pct = (f_post89_km2 / island_km2) * 100.0
    island_forest_cover_drop_pct_pts = pre_forest_island_pct - post_mid80s_forest_island_pct
    relative_forest_loss_mid80s_pct = (net_forest_loss_mid80s_km2 / f_pre_km2) * 100.0
    burn_1989_island_share_pct = (burn_1989_km2 / island_km2) * 100.0

    results = [
        ("thasos_island_land_area_km2", round(island_km2, 2), "km^2"),
        ("pre_mid1980s_forest_cover_area_km2", round(f_pre_km2, 2), "km^2"),
        ("pre_mid1980s_forest_cover_island_pct", round(pre_forest_island_pct, 2), "percentage"),
        ("post_mid1980s_forest_cover_area_km2", round(f_post80s_km2, 2), "km^2"),
        ("post_mid1980s_forest_cover_island_pct", round(post_mid80s_forest_island_pct, 2), "percentage"),
        ("mid1980s_net_forest_cover_loss_km2", round(net_forest_loss_mid80s_km2, 2), "km^2"),
        ("mid1980s_net_forest_cover_loss_ha", round(net_forest_loss_mid80s_ha, 2), "ha"),
        ("mid1980s_direct_forest_stand_loss_km2", round(direct_lost_mid80s_km2, 2), "km^2"),
        ("mid1980s_relative_forest_cover_reduction_pct", round(relative_forest_loss_mid80s_pct, 2), "percentage"),
        ("mid1980s_island_forest_cover_drop_pct_points", round(island_forest_cover_drop_pct_pts, 2), "percentage"),
        ("mid1980s_total_burned_area_km2", round(burn_mid80s_km2, 2), "km^2"),
        ("mid1980s_total_burned_area_ha", round(burn_mid80s_ha, 2), "ha"),
        ("subsequent_1989_fire_extent_km2", round(burn_1989_km2, 2), "km^2"),
        ("subsequent_1989_fire_extent_ha", round(burn_1989_ha, 2), "ha"),
        ("subsequent_1989_fire_island_percentage", round(burn_1989_island_share_pct, 2), "percentage"),
        ("post_1989_remaining_forest_cover_area_km2", round(f_post89_km2, 2), "km^2"),
        ("post_1989_remaining_forest_cover_island_pct", round(post_1989_forest_island_pct, 2), "percentage"),
    ]

    xml_blocks = [
        f"<RESULT>\n  <VARIABLE_NAME>{name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        for name, val, units in results
    ]
    result_xml = "\n".join(xml_blocks)

    m = geemap.Map(center=[40.68, 24.65], zoom=11)
    m.addLayer(aoi, {"color": "blue"}, "Thasos Island AOI")
    m.addLayer(
        burned_1989.selfMask(),
        {"palette": ["#ff3300"]},
        "1989 Thasos Fire Burned Extent",
    )

    return result_xml, m
