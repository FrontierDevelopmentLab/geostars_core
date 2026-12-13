import ee
import geemap


def gee_main(
    s1_vv_flood_db: float = -15.0,
    s1_vv_drop_db: float = -2.5,
    perm_water_occ_pct: float = 80.0,
    small_parcel_max_ha: float = 10.0,
    medium_parcel_max_ha: float = 50.0,
) -> tuple[str, geemap.Map]:
    """Quantify peak monthly flooded crop losses (soybeans, wheat, rice, corn, cotton)
    and low-persistence flood exposure across parcel size classes in seven counties of
    the Yazoo-Mississippi Delta (January-August 2019).
    """
    # 1. Seven Lower Yazoo-Mississippi Delta backwater counties in Mississippi (FIPS '28')
    county_names = [
        "Issaquena",
        "Sharkey",
        "Humphreys",
        "Yazoo",
        "Warren",
        "Washington",
        "Sunflower",
    ]
    counties_fc = (
        ee.FeatureCollection("TIGER/2026/Counties")
        .filter(ee.Filter.eq("STATEFP", "28"))
        .filter(ee.Filter.inList("NAME", county_names))
    )
    if counties_fc.size().getInfo() != 7:
        raise ValueError("Expected exactly 7 Yazoo-Mississippi Delta counties in TIGER/2026/Counties.")
    aoi = counties_fc.geometry()

    # 2. Pre-flood 2018 USDA NASS CDL crop masks (30 m)
    # Using 2018 baseline prevents underestimation from 2019 prevented-planting fields labeled open water/fallow.
    cdl_2018 = (
        ee.ImageCollection("USDA/NASS/CDL")
        .filterDate("2018-01-01", "2018-12-31")
        .first()
        .select("cropland")
    )

    # USDA CDL codes: 1=Corn, 2=Cotton, 3=Rice, 5=Soybeans, 24=Winter Wheat, 26=Dbl Crop WinWht/Soybeans
    soybeans_mask = cdl_2018.eq(5).Or(cdl_2018.eq(26))
    wheat_mask = cdl_2018.eq(24).Or(cdl_2018.eq(26))
    rice_mask = cdl_2018.eq(3)
    corn_mask = cdl_2018.eq(1)
    cotton_mask = cdl_2018.eq(2)
    any_target_crop = (
        soybeans_mask.Or(wheat_mask).Or(rice_mask).Or(corn_mask).Or(cotton_mask)
    )

    # 3. Permanent water exclusion (rivers, oxbow lakes, and commercial catfish aquaculture ponds: CDL=92)
    gsw_occ = ee.Image("JRC/GSW1_4/GlobalSurfaceWater").select("occurrence").unmask(0)
    perm_water = gsw_occ.gte(perm_water_occ_pct).Or(cdl_2018.eq(111)).Or(cdl_2018.eq(92))
    non_perm = perm_water.Not()

    # 4. Sentinel-1 dry baseline (Sep-Oct 2018) and monthly flood masks (Jan-Aug 2019)
    s1_base = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(aoi)
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .select("VV")
    )
    s1_dry = s1_base.filterDate("2018-09-01", "2018-11-01").median()

    jrc_monthly = (
        ee.ImageCollection("JRC/GSW1_4/MonthlyHistory")
        .filterBounds(aoi)
        .filterDate("2019-01-01", "2019-09-01")
    )

    def build_month_flood(m_num: ee.Number) -> ee.Image:
        m_int = ee.Number(m_num)
        start = ee.Date.fromYMD(2019, m_int, 1)
        end = start.advance(1, "month")

        s1_m = s1_base.filterDate(start, end)
        s1_water = ee.Image(
            ee.Algorithms.If(
                s1_m.size().gt(0),
                s1_m.min().lt(s1_vv_flood_db).And(s1_m.min().subtract(s1_dry).lt(s1_vv_drop_db)),
                ee.Image.constant(0),
            )
        )

        jrc_m = jrc_monthly.filter(ee.Filter.eq("month", m_int))
        jrc_water = ee.Image(
            ee.Algorithms.If(
                jrc_m.size().gt(0),
                jrc_m.first().select("water").eq(2),
                ee.Image.constant(0),
            )
        )

        flood_m = s1_water.Or(jrc_water).And(non_perm).rename("flood")
        return flood_m.set("month", m_int)

    months_list = ee.List.sequence(1, 8)
    monthly_flood_ic = ee.ImageCollection.fromImages(months_list.map(build_month_flood))

    pix_km2 = ee.Image.pixelArea().divide(1e6)

    # Compute monthly flooded crop areas (km^2) for each of the 8 months in one server-side map
    def monthly_crop_stats(flood_img: ee.Image) -> ee.Feature:
        f = flood_img.select("flood")
        stack = ee.Image.cat([
            f.multiply(pix_km2).rename("total_flood_km2"),
            f.And(soybeans_mask).multiply(pix_km2).rename("soybeans_km2"),
            f.And(wheat_mask).multiply(pix_km2).rename("wheat_km2"),
            f.And(rice_mask).multiply(pix_km2).rename("rice_km2"),
            f.And(corn_mask).multiply(pix_km2).rename("corn_km2"),
            f.And(cotton_mask).multiply(pix_km2).rename("cotton_km2"),
        ])
        sums = stack.reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=aoi,
            scale=60,
            maxPixels=1e10,
            bestEffort=True,
            tileScale=4,
        )
        return ee.Feature(None, sums).set("month", flood_img.get("month"))

    monthly_fc = ee.FeatureCollection(monthly_flood_ic.map(monthly_crop_stats))

    # 5. Flood persistence (number of inundated months in Jan-Aug 2019: 0..8)
    persistence_months = monthly_flood_ic.sum().rename("persist_months")
    low_persist_flood = persistence_months.gte(1).And(persistence_months.lte(2))
    high_persist_flood = persistence_months.gte(3)
    ever_flooded = persistence_months.gte(1)

    # 6. Parcel-size segmentation of contiguous homogeneous crop fields in NAD83 Conus Albers (60 m = 0.36 ha/px)
    # At 60 m, maxSize=1024 spans up to 368.6 ha without saturating connectedPixelCount!
    crop_class_60m = (
        cdl_2018.updateMask(any_target_crop)
        .reproject(crs="EPSG:5070", scale=60)
    )
    cc_pixels = crop_class_60m.connectedPixelCount(maxSize=1024, eightConnected=False)
    parcel_area_ha = cc_pixels.multiply(0.36)

    small_parcel = any_target_crop.And(parcel_area_ha.lt(small_parcel_max_ha))
    medium_parcel = any_target_crop.And(
        parcel_area_ha.gte(small_parcel_max_ha).And(parcel_area_ha.lte(medium_parcel_max_ha))
    )
    large_parcel = any_target_crop.And(parcel_area_ha.gt(medium_parcel_max_ha))

    parcel_stack = ee.Image.cat([
        small_parcel.multiply(pix_km2).rename("small_total_km2"),
        small_parcel.And(low_persist_flood).multiply(pix_km2).rename("small_lowp_km2"),
        small_parcel.And(ever_flooded).multiply(pix_km2).rename("small_anyf_km2"),
        medium_parcel.multiply(pix_km2).rename("med_total_km2"),
        medium_parcel.And(low_persist_flood).multiply(pix_km2).rename("med_lowp_km2"),
        medium_parcel.And(ever_flooded).multiply(pix_km2).rename("med_anyf_km2"),
        large_parcel.multiply(pix_km2).rename("large_total_km2"),
        large_parcel.And(low_persist_flood).multiply(pix_km2).rename("large_lowp_km2"),
        large_parcel.And(ever_flooded).multiply(pix_km2).rename("large_anyf_km2"),
        high_persist_flood.And(any_target_crop).multiply(pix_km2).rename("crop_highp_km2"),
        low_persist_flood.And(any_target_crop).multiply(pix_km2).rename("crop_lowp_km2"),
    ])

    parcel_stats = parcel_stack.reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=aoi,
        scale=60,
        maxPixels=1e10,
        bestEffort=True,
        tileScale=4,
    )

    payload = ee.Dictionary({
        "monthly": monthly_fc.toList(8).map(lambda f: ee.Feature(f).toDictionary()),
        "parcels": parcel_stats,
    }).getInfo()

    monthly_rows = payload["monthly"]
    p = payload["parcels"]
    if not monthly_rows or len(monthly_rows) != 8:
        raise ValueError(f"Expected 8 monthly records, got: {monthly_rows}")

    def peak_for(key: str) -> tuple[float, int]:
        best_val = -1.0
        best_m = 1
        for row in monthly_rows:
            v = float(row.get(key, 0.0) or 0.0)
            if v > best_val:
                best_val = v
                best_m = int(row["month"])
        return best_val, best_m

    soy_km2, soy_m = peak_for("soybeans_km2")
    wht_km2, wht_m = peak_for("wheat_km2")
    ric_km2, ric_m = peak_for("rice_km2")
    cor_km2, cor_m = peak_for("corn_km2")
    cot_km2, cot_m = peak_for("cotton_km2")
    tot_f_km2, tot_f_m = peak_for("total_flood_km2")

    # Parcel low-persistence exposure percentages (both % of total parcel class area and % of flooded class area)
    sm_tot = float(p["small_total_km2"])
    sm_low = float(p["small_lowp_km2"])
    sm_any = float(p["small_anyf_km2"])

    md_tot = float(p["med_total_km2"])
    md_low = float(p["med_lowp_km2"])
    md_any = float(p["med_anyf_km2"])

    lg_tot = float(p["large_total_km2"])
    lg_low = float(p["large_lowp_km2"])
    lg_any = float(p["large_anyf_km2"])

    sm_low_pct_class = 100.0 * sm_low / sm_tot if sm_tot > 0 else 0.0
    md_low_pct_class = 100.0 * md_low / md_tot if md_tot > 0 else 0.0
    lg_low_pct_class = 100.0 * lg_low / lg_tot if lg_tot > 0 else 0.0

    sm_low_share_of_flood = 100.0 * sm_low / sm_any if sm_any > 0 else 0.0
    md_low_share_of_flood = 100.0 * md_low / md_any if md_any > 0 else 0.0
    lg_low_share_of_flood = 100.0 * lg_low / lg_any if lg_any > 0 else 0.0

    results = [
        ("peak_monthly_total_flooded_area", f"{tot_f_km2:.2f}", "km^2"),
        ("peak_flood_month_number", f"{tot_f_m}", "month_index"),
        ("peak_monthly_flooded_soybeans_loss", f"{soy_km2:.2f}", "km^2"),
        ("peak_monthly_flooded_soybeans_loss_ha", f"{soy_km2 * 100.0:.1f}", "ha"),
        ("peak_monthly_flooded_wheat_loss", f"{wht_km2:.2f}", "km^2"),
        ("peak_monthly_flooded_wheat_loss_ha", f"{wht_km2 * 100.0:.1f}", "ha"),
        ("peak_monthly_flooded_rice_loss", f"{ric_km2:.2f}", "km^2"),
        ("peak_monthly_flooded_rice_loss_ha", f"{ric_km2 * 100.0:.1f}", "ha"),
        ("peak_monthly_flooded_corn_loss", f"{cor_km2:.2f}", "km^2"),
        ("peak_monthly_flooded_corn_loss_ha", f"{cor_km2 * 100.0:.1f}", "ha"),
        ("peak_monthly_flooded_cotton_loss", f"{cot_km2:.2f}", "km^2"),
        ("peak_monthly_flooded_cotton_loss_ha", f"{cot_km2 * 100.0:.1f}", "ha"),
        ("small_parcels_under_10ha_low_persistence_flood_area", f"{sm_low:.2f}", "km^2"),
        ("small_parcels_low_persistence_exposure_rate", f"{sm_low_pct_class:.2f}", "percentage"),
        ("small_parcels_low_persistence_share_of_flooded", f"{sm_low_share_of_flood:.2f}", "percentage"),
        ("medium_parcels_10_to_50ha_low_persistence_flood_area", f"{md_low:.2f}", "km^2"),
        ("medium_parcels_low_persistence_exposure_rate", f"{md_low_pct_class:.2f}", "percentage"),
        ("medium_parcels_low_persistence_share_of_flooded", f"{md_low_share_of_flood:.2f}", "percentage"),
        ("large_parcels_over_50ha_low_persistence_flood_area", f"{lg_low:.2f}", "km^2"),
        ("large_parcels_low_persistence_exposure_rate", f"{lg_low_pct_class:.2f}", "percentage"),
        ("large_parcels_low_persistence_share_of_flooded", f"{lg_low_share_of_flood:.2f}", "percentage"),
    ]

    result_xml = "\n".join(
        f"<RESULT><VARIABLE_NAME>{k}</VARIABLE_NAME><VALUE>{v}</VALUE><UNITS>{u}</UNITS></RESULT>"
        for k, v, u in results
    )

    m = geemap.Map(center=[32.90, -90.75], zoom=8)
    m.addLayer(cdl_2018.clip(aoi), {"min": 1, "max": 254}, "USDA CDL 2018 Baseline")
    m.addLayer(
        persistence_months.updateMask(ever_flooded).clip(aoi),
        {"min": 1, "max": 8, "palette": ["fee8c8", "fdbb84", "e34a33", "08519c"]},
        "Flood Persistence Months (Jan-Aug 2019)",
    )
    m.addLayer(counties_fc, {"color": "black"}, "7 Yazoo-Mississippi Delta Counties")

    return result_xml, m
