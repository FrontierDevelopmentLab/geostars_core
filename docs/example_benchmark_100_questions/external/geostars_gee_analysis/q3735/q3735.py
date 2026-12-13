import ee
import geemap


def gee_main(
    min_slope_deg: float = 15.0,
    coseismic_ndvi_drop: float = 0.20,
    active_bare_ndvi: float = 0.32,
    min_patch_pixels: int = 3,
) -> tuple[str, geemap.Map]:
    """Quantify 30 m satellite-observable coseismic scar patches, post-seismic
    reactivation, new post-seismic failures outside coseismic scars, convergent
    debris-flow gully fraction, and scars remaining bare/active by April 2015
    within the ~179 km2 Wenchuan epicentral sector around Yingxiu and Longchi.
    """
    # ~179 km2 epicentral sector spanning Yingxiu (103.486E, 31.062N) and
    # Longchi valley (103.565E, 31.110N) in Sichuan Province, China
    sector_aoi = ee.Geometry.Rectangle([103.455, 31.035, 103.614, 31.142])

    # 1. NASADEM 30 m terrain slope and lightweight 5-pixel Topographic Position Index
    dem = ee.Image("NASA/NASADEM_HGT/001").select("elevation")
    slope = ee.Terrain.slope(dem)
    local_mean_elev = dem.focal_mean(radius=4, units="pixels")
    tpi = dem.subtract(local_mean_elev)  # Negative in convergent valleys/gullies

    # 2. Hansen Global Forest Change v1.13 (lossyear: 8 = 2008, 9..14 = 2009-2014)
    lossyear = ee.Image("UMD/hansen/global_forest_change_2025_v1_13").select("lossyear")

    # 3. Landsat Collection 2 Level-2 cloud-masked NDVI helpers
    # Scale factor: 0.0000275, offset: -0.2; QA_PIXEL bits 1..5 clear
    def mask_scale_lt05(img: ee.Image) -> ee.Image:
        qa = img.select("QA_PIXEL")
        clear = qa.bitwiseAnd(0b111110).eq(0)
        red = img.select("SR_B3").multiply(0.0000275).add(-0.2)
        nir = img.select("SR_B4").multiply(0.0000275).add(-0.2)
        valid_sr = red.gt(0.0).And(red.lt(1.0)).And(nir.gt(0.0)).And(nir.lt(1.0))
        return nir.subtract(red).divide(nir.add(red)).rename("ndvi").updateMask(clear.And(valid_sr))

    def mask_scale_lc08(img: ee.Image) -> ee.Image:
        qa = img.select("QA_PIXEL")
        clear = qa.bitwiseAnd(0b111110).eq(0)
        red = img.select("SR_B4").multiply(0.0000275).add(-0.2)
        nir = img.select("SR_B5").multiply(0.0000275).add(-0.2)
        valid_sr = red.gt(0.0).And(red.lt(1.0)).And(nir.gt(0.0)).And(nir.lt(1.0))
        return nir.subtract(red).divide(nir.add(red)).rename("ndvi").updateMask(clear.And(valid_sr))

    lt05 = (
        ee.ImageCollection("LANDSAT/LT05/C02/T1_L2")
        .filterBounds(sector_aoi)
        .filter(ee.Filter.lte("CLOUD_COVER", 55))
        .select(["SR_B3", "SR_B4", "QA_PIXEL"])
    )
    lc08 = (
        ee.ImageCollection("LANDSAT/LC08/C02/T1_L2")
        .filterBounds(sector_aoi)
        .filter(ee.Filter.lte("CLOUD_COVER", 55))
        .select(["SR_B4", "SR_B5", "QA_PIXEL"])
    )

    ndvi_pre = (
        lt05.filterDate("2005-05-01", "2008-05-11")
        .filter(ee.Filter.calendarRange(5, 10, "month"))
        .map(mask_scale_lt05)
        .median()
    )
    ndvi_coseis = (
        lt05.filterDate("2008-05-13", "2009-10-31")
        .filter(ee.Filter.calendarRange(5, 10, "month"))
        .map(mask_scale_lt05)
        .median()
    )
    ndvi_post_a = (
        lt05.filterDate("2010-05-01", "2011-10-31")
        .filter(ee.Filter.calendarRange(5, 10, "month"))
        .map(mask_scale_lt05)
        .median()
    )
    ndvi_post_b = lc08.filterDate("2013-04-01", "2014-04-30").map(mask_scale_lc08).median()
    ndvi_post_min = ee.ImageCollection([ndvi_post_a, ndvi_post_b]).min()
    ndvi_apr2015 = lc08.filterDate("2014-05-01", "2015-04-30").map(mask_scale_lc08).median()

    steep_hillslope = slope.gte(min_slope_deg)
    debris_channel_zone = slope.gte(8.0).And(slope.lte(38.0)).And(tpi.lt(-5.0))
    valid_landslide_terrain = steep_hillslope.Or(debris_channel_zone)

    # Pixel-level masks first (apply small-window speckle removal once per final class)
    coseis_raw = (
        valid_landslide_terrain.And(
            ndvi_pre.gt(0.45)
            .And(ndvi_pre.subtract(ndvi_coseis).gt(coseismic_ndvi_drop))
            .And(ndvi_coseis.lt(0.40))
            .Or(lossyear.eq(8).And(steep_hillslope))
        )
        .unmask(0)
    )

    reactivated_raw = (
        coseis_raw.eq(1)
        .And(ndvi_coseis.subtract(ndvi_post_min).gt(0.05))
        .And(ndvi_post_min.lt(active_bare_ndvi))
        .unmask(0)
    )

    new_post_raw = (
        coseis_raw.eq(0)
        .And(valid_landslide_terrain)
        .And(ndvi_coseis.gte(0.42))
        .And(
            ndvi_coseis.subtract(ndvi_post_min)
            .gt(coseismic_ndvi_drop)
            .And(ndvi_post_min.lt(0.36))
            .Or(lossyear.gte(9).And(lossyear.lte(14)))
        )
        .unmask(0)
    )

    all_active_post_raw = reactivated_raw.eq(1).Or(new_post_raw.eq(1))
    debris_flow_post_raw = all_active_post_raw.And(debris_channel_zone)
    active_apr2015_raw = (
        coseis_raw.eq(1).Or(all_active_post_raw).And(ndvi_apr2015.lt(active_bare_ndvi)).unmask(0)
    )

    def filter_and_label(raw_mask: ee.Image, prefix: str) -> tuple[ee.Image, ee.Image]:
        m = raw_mask.selfMask()
        # Small maxSize=12 avoids large flood-fill buffers in GEE memory
        cpc = m.connectedPixelCount(maxSize=12, eightConnected=True)
        clean = m.updateMask(cpc.gte(min_patch_pixels))
        area_b = clean.unmask(0).multiply(ee.Image.pixelArea().divide(1e6)).rename(f"{prefix}_km2")
        lbl_b = (
            clean.connectedComponents(ee.Kernel.plus(1), maxSize=128)
            .select("labels")
            .rename(f"{prefix}_n")
        )
        return area_b, lbl_b

    a_cos, l_cos = filter_and_label(coseis_raw, "coseis")
    a_rea, l_rea = filter_and_label(reactivated_raw, "reactivated")
    a_new, l_new = filter_and_label(new_post_raw, "new_post")
    a_all, l_all = filter_and_label(all_active_post_raw, "all_post")
    a_df, l_df = filter_and_label(debris_flow_post_raw, "df_post")
    a_15, l_15 = filter_and_label(active_apr2015_raw, "apr2015")

    areas_dict = ee.Image.cat([a_cos, a_rea, a_new, a_all, a_df, a_15]).reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=sector_aoi,
        crs="EPSG:4326",
        scale=30,
        maxPixels=1e8,
        bestEffort=True,
        tileScale=4,
    )
    counts_dict = ee.Image.cat([l_cos, l_rea, l_new, l_all, l_df, l_15]).reduceRegion(
        reducer=ee.Reducer.countDistinctNonNull(),
        geometry=sector_aoi,
        crs="EPSG:4326",
        scale=30,
        maxPixels=1e8,
        bestEffort=True,
        tileScale=4,
    )

    summary = ee.Dictionary(
        {
            "sector_area_km2": sector_aoi.area(1).divide(1e6),
            "areas": areas_dict,
            "counts": counts_dict,
        }
    ).getInfo()

    if not summary or not summary.get("counts"):
        raise ValueError("Failed to compute Wenchuan epicentral landslide metrics.")

    areas = summary["areas"]
    counts = summary["counts"]

    all_post_n = int(counts.get("all_post_n") or 0)
    df_post_n = int(counts.get("df_post_n") or 0)
    df_patch_fraction = (df_post_n / all_post_n) if all_post_n > 0 else 0.0

    all_post_km2 = float(areas.get("all_post_km2") or 0.0)
    df_post_km2 = float(areas.get("df_post_km2") or 0.0)
    df_area_fraction = (df_post_km2 / all_post_km2) if all_post_km2 > 0 else 0.0

    results = [
        ("yingxiu_longchi_sector_area", round(float(summary["sector_area_km2"]), 2), "km^2"),
        ("landsat_30m_coseismic_scar_patches_2008", int(counts.get("coseis_n") or 0), "count"),
        ("landsat_30m_coseismic_scar_area_2008", round(float(areas.get("coseis_km2") or 0.0), 3), "km^2"),
        ("landsat_30m_reactivated_coseismic_patches", int(counts.get("reactivated_n") or 0), "count"),
        ("landsat_30m_reactivated_coseismic_area", round(float(areas.get("reactivated_km2") or 0.0), 3), "km^2"),
        ("landsat_30m_new_postseismic_patches_outside_coseismic", int(counts.get("new_post_n") or 0), "count"),
        ("landsat_30m_new_postseismic_area_outside_coseismic", round(float(areas.get("new_post_km2") or 0.0), 3), "km^2"),
        ("landsat_30m_channelized_debris_flow_patch_fraction", round(df_patch_fraction, 4), "fraction"),
        ("landsat_30m_channelized_debris_flow_area_fraction", round(df_area_fraction, 4), "fraction"),
        ("landsat_30m_active_bare_patches_april_2015", int(counts.get("apr2015_n") or 0), "count"),
        ("landsat_30m_active_bare_area_april_2015", round(float(areas.get("apr2015_km2") or 0.0), 3), "km^2"),
    ]

    xml_blocks = [
        f"<RESULT>\n  <VARIABLE_NAME>{k}</VARIABLE_NAME>\n  <VALUE>{v}</VALUE>\n  <UNITS>{u}</UNITS>\n</RESULT>"
        for k, v, u in results
    ]
    result_xml = "\n".join(xml_blocks)

    m = geemap.Map()
    m.setCenter(103.535, 31.088, 12)
    m.addLayer(
        dem.clip(sector_aoi),
        {"min": 800, "max": 3200},
        "NASADEM Elevation - Yingxiu-Longchi Sector (m)",
    )

    return result_xml, m
