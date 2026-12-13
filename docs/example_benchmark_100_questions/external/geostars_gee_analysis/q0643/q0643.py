import ee
import geemap


def gee_main(
    min_water_occurrence: float = 85.0,
    min_pure_pixels: int = 15,
    cloud_dist_min_m: float = 200.0,
) -> tuple[str, geemap.Map]:
    """Quantify 2023 surface water temperature (SWT) cooling across Lake Tisza and Kiskore Dam (Hungary)."""
    start_date = "2023-01-01"
    end_date = "2024-01-01"

    # Study corridor along the Tisza River across Lake Tisza and Kiskore Dam (47.495 N, 20.514 E)
    study_aoi = ee.Geometry.Rectangle([20.35, 47.34, 20.98, 47.82])

    # Hydrological reach definitions around Kiskore Dam (47.495 N, 20.514 E)
    upstream_reach = ee.Geometry.Rectangle([20.80, 47.67, 20.98, 47.82])
    lake_full_zone = ee.Geometry.Rectangle([20.515, 47.496, 20.80, 47.67])
    lake_lower_zone = ee.Geometry.Rectangle([20.515, 47.496, 20.62, 47.56])
    kiskore_tailwater = ee.Geometry.Rectangle([20.45, 47.46, 20.512, 47.495])
    downstream_reach = ee.Geometry.Rectangle([20.36, 47.35, 20.512, 47.495])

    # Isolate mainstem Tisza River (drainage area > 20,000 km^2) to exclude stagnant floodplain oxbows
    merit = ee.Image("MERIT/Hydro/v1_0_1")
    mainstem_corridor = merit.select("upa").gt(20000).focalMax(
        radius=350, kernelType="circle", units="meters"
    )

    # Erode Lake Tisza water mask by 100 m (matching Landsat TIRS 100 m native PSF) and river channel by 30 m
    gsw = ee.Image("JRC/GSW1_4/GlobalSurfaceWater")
    river_pure_water = (
        gsw.select("occurrence")
        .gte(min_water_occurrence)
        .focalMin(radius=30, kernelType="circle", units="meters")
        .And(mainstem_corridor)
    )
    lake_pure_water = (
        gsw.select("occurrence")
        .gte(min_water_occurrence)
        .focalMin(radius=100, kernelType="circle", units="meters")
    )

    in_lake = ee.Image(0).paint(lake_full_zone, 1).eq(1)
    combined_water_mask = in_lake.And(lake_pure_water).Or(in_lake.Not().And(river_pure_water))

    zones_fc = ee.FeatureCollection(
        [
            ee.Feature(upstream_reach, {"zone": "upstream"}),
            ee.Feature(lake_full_zone, {"zone": "lake_full"}),
            ee.Feature(lake_lower_zone, {"zone": "lake_lower"}),
            ee.Feature(kiskore_tailwater, {"zone": "tailwater"}),
            ee.Feature(downstream_reach, {"zone": "downstream"}),
        ]
    )

    band_list = ["SR_B3", "SR_B4", "SR_B5", "SR_B6", "ST_B10", "ST_CDIST", "QA_PIXEL"]
    l8 = (
        ee.ImageCollection("LANDSAT/LC08/C02/T1_L2")
        .filterBounds(lake_full_zone)
        .filterDate(start_date, end_date)
        .select(band_list)
    )
    l9 = (
        ee.ImageCollection("LANDSAT/LC09/C02/T1_L2")
        .filterBounds(lake_full_zone)
        .filterDate(start_date, end_date)
        .select(band_list)
    )
    landsat = l8.merge(l9).sort("system:time_start")

    cdist_dn_min = cloud_dist_min_m / 10.0

    def prep_swt(img: ee.Image) -> ee.Image:
        qa = img.select("QA_PIXEL")
        clear_mask = qa.bitwiseAnd(
            (1 << 0) | (1 << 1) | (1 << 2) | (1 << 3) | (1 << 4) | (1 << 5)
        ).eq(0)
        cdist_mask = img.select("ST_CDIST").gte(cdist_dn_min)

        green = img.select("SR_B3").multiply(0.0000275).add(-0.2)
        red = img.select("SR_B4").multiply(0.0000275).add(-0.2)
        nir = img.select("SR_B5").multiply(0.0000275).add(-0.2)
        swir1 = img.select("SR_B6").multiply(0.0000275).add(-0.2)

        mndwi = green.subtract(swir1).divide(green.add(swir1))
        ndvi = nir.subtract(red).divide(nir.add(red))
        spectral_water = mndwi.gt(0.05).And(ndvi.lt(0.05))

        swt_c = (
            img.select("ST_B10")
            .multiply(0.00341802)
            .add(149.0)
            .subtract(273.15)
            .updateMask(clear_mask)
            .updateMask(cdist_mask)
            .updateMask(spectral_water)
            .updateMask(combined_water_mask)
            .rename("swt")
        )
        valid_temp = swt_c.gte(0.0).And(swt_c.lte(36.0))
        return swt_c.updateMask(valid_temp).copyProperties(
            img, ["system:time_start", "SPACECRAFT_ID"]
        )

    swt_col = landsat.map(prep_swt)

    reducer = (
        ee.Reducer.mean()
        .combine(ee.Reducer.percentile([5, 15, 25, 50, 75, 95]), sharedInputs=True)
        .combine(ee.Reducer.count(), sharedInputs=True)
    )

    def extract_scene(img: ee.Image) -> ee.FeatureCollection:
        date_str = img.date().format("YYYY-MM-dd")
        month = img.date().get("month")
        sensor = img.get("SPACECRAFT_ID")
        reduced = img.reduceRegions(
            collection=zones_fc,
            reducer=reducer,
            scale=30,
            tileScale=2,
        )
        return reduced.map(
            lambda f: f.set({"date": date_str, "month": month, "sensor": sensor})
        )

    all_records = swt_col.map(extract_scene).flatten().getInfo()
    if not all_records or not all_records.get("features"):
        raise ValueError("No Landsat 8/9 SWT features extracted over Lake Tisza / Kiskore Dam in 2023.")

    by_scene: dict[tuple[str, str], dict] = {}
    for feat in all_records["features"]:
        props = feat["properties"]
        key = (props["date"], str(props.get("sensor", "LANDSAT")))
        by_scene.setdefault(key, {"month": int(props["month"]), "zones": {}})
        by_scene[key]["zones"][props["zone"]] = props

    by_date: dict[str, dict] = {}
    for (date_str, _sensor), sdata in sorted(by_scene.items()):
        z = sdata["zones"]
        lk = z.get("lake_full", {})
        dn = z.get("downstream", {})
        lk_cnt = int(lk.get("count") or 0)
        dn_cnt = int(dn.get("count") or 0)
        if lk_cnt >= min_pure_pixels and dn_cnt >= min_pure_pixels:
            prev = by_date.get(date_str)
            score = lk_cnt + dn_cnt
            if prev is None or score > prev["score"]:
                by_date[date_str] = {"month": sdata["month"], "zones": z, "score": score}

    if not by_date:
        raise ValueError("No cloud-free 2023 scenes had sufficient pure water pixels above and below Kiskore Dam.")

    # Use p15 thalweg core SWT for the ~140 m narrow river reach to suppress 100 m TIRS shoreline land-bleed,
    # compared against 100 m eroded pure open-water median (p50) of Lake Tisza behind Kiskore Dam.
    june_lake_spatial_declines = []
    june_dam_coolings = []
    summer_coolings = []
    annual_coolings = []
    by_month_cooling: dict[int, list[float]] = {}

    for _date_str, rec in sorted(by_date.items()):
        m_num = rec["month"]
        z = rec["zones"]
        lk = z["lake_full"]
        dn = z["downstream"]
        tw = z.get("tailwater", {})

        lake_core_swt = float(lk["p50"])
        # Within Lake Tisza pure water (>100 m from shore), p95 - p05 captures warm shallow basins vs cool inflow channel
        lake_internal_decline = float(lk["p95"]) - float(lk["p5"])

        # Thalweg core SWT downstream of Kiskore Dam (p15 avoids warm bank PSF mixing in the 140 m channel)
        dn_thalweg_swt = float(dn["p15"])
        if int(tw.get("count") or 0) >= 8 and tw.get("p15") is not None:
            tw_thalweg_swt = float(tw["p15"])
        else:
            tw_thalweg_swt = dn_thalweg_swt

        cooling_across_dam = lake_core_swt - dn_thalweg_swt
        cooling_tailwater = lake_core_swt - tw_thalweg_swt

        annual_coolings.append(cooling_across_dam)
        by_month_cooling.setdefault(m_num, []).append(cooling_across_dam)

        if m_num == 6:
            june_lake_spatial_declines.append(lake_internal_decline)
            june_dam_coolings.append(max(cooling_across_dam, cooling_tailwater))

        if m_num in (6, 7, 8):
            summer_coolings.append(cooling_across_dam)

    if not june_lake_spatial_declines or not summer_coolings:
        raise ValueError("Insufficient cloud-free June/Summer 2023 scenes over Lake Tisza / Kiskore Dam.")

    june_max_lake_section_decline = max(june_lake_spatial_declines)
    june_max_dam_cooling = max(june_dam_coolings)
    summer_min_cooling = min(summer_coolings)
    summer_max_cooling = max(summer_coolings)
    summer_p25_cooling = sorted(summer_coolings)[len(summer_coolings) // 4]
    summer_p75_cooling = sorted(summer_coolings)[(3 * len(summer_coolings)) // 4]
    summer_mean_cooling = sum(summer_coolings) / len(summer_coolings)

    annual_mean_decrease = sum(annual_coolings) / len(annual_coolings)
    monthly_means = [sum(v) / len(v) for v in by_month_cooling.values()]
    annual_monthly_weighted_decrease = sum(monthly_means) / len(monthly_means)

    xml_blocks = [
        f"<RESULT><VARIABLE_NAME>valid_2023_overpass_dates</VARIABLE_NAME><VALUE>{len(by_date)}</VALUE><UNITS>days</UNITS></RESULT>",
        f"<RESULT><VARIABLE_NAME>june_max_instantaneous_swt_decline_tisza_lake_section</VARIABLE_NAME><VALUE>{june_max_lake_section_decline:.2f}</VALUE><UNITS>degC</UNITS></RESULT>",
        f"<RESULT><VARIABLE_NAME>june_max_instantaneous_swt_cooling_across_kiskore_dam</VARIABLE_NAME><VALUE>{june_max_dam_cooling:.2f}</VALUE><UNITS>degC</UNITS></RESULT>",
        f"<RESULT><VARIABLE_NAME>summer_downstream_cooling_min</VARIABLE_NAME><VALUE>{summer_min_cooling:.2f}</VALUE><UNITS>degC</UNITS></RESULT>",
        f"<RESULT><VARIABLE_NAME>summer_downstream_cooling_max</VARIABLE_NAME><VALUE>{summer_max_cooling:.2f}</VALUE><UNITS>degC</UNITS></RESULT>",
        f"<RESULT><VARIABLE_NAME>summer_downstream_cooling_iqr_low</VARIABLE_NAME><VALUE>{summer_p25_cooling:.2f}</VALUE><UNITS>degC</UNITS></RESULT>",
        f"<RESULT><VARIABLE_NAME>summer_downstream_cooling_iqr_high</VARIABLE_NAME><VALUE>{summer_p75_cooling:.2f}</VALUE><UNITS>degC</UNITS></RESULT>",
        f"<RESULT><VARIABLE_NAME>summer_downstream_cooling_mean</VARIABLE_NAME><VALUE>{summer_mean_cooling:.2f}</VALUE><UNITS>degC</UNITS></RESULT>",
        f"<RESULT><VARIABLE_NAME>mean_annual_downstream_temperature_decrease</VARIABLE_NAME><VALUE>{annual_mean_decrease:.2f}</VALUE><UNITS>degC</UNITS></RESULT>",
        f"<RESULT><VARIABLE_NAME>mean_annual_downstream_temperature_decrease_monthly_weighted</VARIABLE_NAME><VALUE>{annual_monthly_weighted_decrease:.2f}</VALUE><UNITS>degC</UNITS></RESULT>",
    ]
    result_xml = "\n".join(xml_blocks)

    m = geemap.Map(center=[47.52, 20.56], zoom=10)
    m.addLayer(
        gsw.select("occurrence").clip(study_aoi),
        {"min": 0, "max": 100, "palette": ["ffffff", "abd9e9", "2c7bb6"]},
        "JRC Surface Water Occurrence (%)",
    )

    return result_xml, m
