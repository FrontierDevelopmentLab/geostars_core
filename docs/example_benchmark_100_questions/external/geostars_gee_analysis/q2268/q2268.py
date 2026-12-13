import ee
import geemap


def gee_main(
    start_year: int = 2001,
    end_year: int = 2019,
    fire_mask_min: int = 7,
    high_conf_min: int = 8,
) -> tuple[str, geemap.Map]:
    """Quantify 2001-2019 Fennoscandian and Norwegian wildfire occurrences and ERA5-Land soil moisture depth anomalies."""
    start_date = f"{start_year}-01-01"
    end_date_exclusive = f"{end_year + 1}-01-01"

    # Continental Fennoscandia box (excludes Arctic Svalbard/Jan Mayen islands)
    continental_box = ee.Geometry.Rectangle([4.0, 55.0, 32.0, 71.5])

    gaul = ee.FeatureCollection("FAO/GAUL_SIMPLIFIED_500m/2015/level0")
    fenn_fc = gaul.filter(ee.Filter.inList("ADM0_NAME", ["Norway", "Sweden", "Finland"]))
    norway_fc = gaul.filter(ee.Filter.eq("ADM0_NAME", "Norway"))

    # Simplify high-vertex fjord coastlines to 1 km to keep server memory low
    fenn_geom = fenn_fc.geometry().intersection(continental_box, 500).simplify(1000)
    norway_geom = norway_fc.geometry().intersection(continental_box, 500).simplify(1000)

    # 1. GlobFire v2 discrete wildfire events (2001-2019) derived from monthly MCD64A1
    start_ms = ee.Date(start_date).millis()
    end_ms = ee.Date(end_date_exclusive).millis()

    def tag_globfire(f: ee.Feature) -> ee.Feature:
        geom = f.geometry()
        return f.set(
            {
                "area_m2": geom.area(100),
                "ym": ee.Date(f.get("IDate")).format("YYYY-MM"),
            }
        )

    globfire_box = (
        ee.FeatureCollection("JRC/GWIS/GlobFire/v2/FinalPerimeters")
        .filter(ee.Filter.gte("IDate", start_ms))
        .filter(ee.Filter.lt("IDate", end_ms))
        .filterBounds(continental_box)
        .map(tag_globfire)
        .filter(ee.Filter.lt("area_m2", 1e11))
    )
    globfire_fenn_fc = globfire_box.filterBounds(fenn_geom)
    globfire_norway_fc = globfire_box.filterBounds(norway_geom)

    gf_counts = ee.Dictionary(
        {
            "fenn": globfire_fenn_fc.size(),
            "norway": globfire_norway_fc.size(),
        }
    ).getInfo()
    if gf_counts is None:
        raise ValueError("Failed to retrieve GlobFire event counts.")

    # 2. MODIS MCD64A1 v061 monthly burned area & monthly burned-pixel occurrences (500 m)
    mcd64 = ee.ImageCollection("MODIS/061/MCD64A1").filterDate(start_date, end_date_exclusive)

    def prep_mcd64(img: ee.Image) -> ee.Image:
        burned = img.select("BurnDate").gt(0).And(img.select("QA").bitwiseAnd(1).eq(1)).unmask(0)
        area_km2 = burned.multiply(ee.Image.pixelArea().divide(1e6)).rename("burned_area_km2")
        return burned.rename("burned_px_occ").toFloat().addBands(area_km2.toFloat())

    mcd64_sum = mcd64.map(prep_mcd64).sum()
    mcd_stats = ee.Dictionary(
        {
            "fenn": mcd64_sum.reduceRegion(
                reducer=ee.Reducer.sum().unweighted(),
                geometry=fenn_geom,
                scale=500,
                maxPixels=1e10,
                bestEffort=True,
                tileScale=8,
            ),
            "norway": mcd64_sum.reduceRegion(
                reducer=ee.Reducer.sum().unweighted(),
                geometry=norway_geom,
                scale=500,
                maxPixels=1e10,
                bestEffort=True,
                tileScale=8,
            ),
        }
    ).getInfo()
    if mcd_stats is None or mcd_stats.get("fenn") is None:
        raise ValueError("Failed to retrieve MCD64A1 burned area statistics.")

    # 3. MODIS MOD14A2 v061 1-km active fire detections across 2001-2019
    mod14 = ee.ImageCollection("MODIS/061/MOD14A2").filterDate(start_date, end_date_exclusive)

    def prep_mod14(img: ee.Image) -> ee.Image:
        fm = img.select("FireMask")
        f_all = fm.gte(fire_mask_min).unmask(0).toFloat().rename("fire_all")
        f_high = fm.gte(high_conf_min).unmask(0).toFloat().rename("fire_high")
        return f_all.addBands(f_high)

    mod14_sum = mod14.map(prep_mod14).sum()
    mod14_stats = ee.Dictionary(
        {
            "fenn": mod14_sum.reduceRegion(
                reducer=ee.Reducer.sum().unweighted(),
                geometry=fenn_geom,
                scale=1000,
                maxPixels=1e10,
                bestEffort=True,
                tileScale=8,
            ),
            "norway": mod14_sum.reduceRegion(
                reducer=ee.Reducer.sum().unweighted(),
                geometry=norway_geom,
                scale=1000,
                maxPixels=1e10,
                bestEffort=True,
                tileScale=8,
            ),
        }
    ).getInfo()
    if mod14_stats is None or mod14_stats.get("fenn") is None:
        raise ValueError("Failed to retrieve MOD14A2 active fire statistics.")

    # 4. ERA5-Land monthly volumetric soil moisture z-score anomalies across 4 depth layers
    sm_bands = [
        "volumetric_soil_water_layer_1",  # 0-7 cm
        "volumetric_soil_water_layer_2",  # 7-28 cm
        "volumetric_soil_water_layer_3",  # 28-100 cm
        "volumetric_soil_water_layer_4",  # 100-289 cm
    ]
    era5_raw = (
        ee.ImageCollection("ECMWF/ERA5_LAND/MONTHLY_AGGR")
        .filterDate(start_date, end_date_exclusive)
        .select(sm_bands)
        .map(
            lambda img: img.clip(continental_box).set(
                {
                    "month": img.date().get("month"),
                    "ym": img.date().format("YYYY-MM"),
                }
            )
        )
    )

    months = ee.List.sequence(1, 12)

    def make_month_clim(m):
        m_num = ee.Number(m)
        sub = era5_raw.filter(ee.Filter.eq("month", m_num))
        mean_img = sub.mean().rename(["m1", "m2", "m3", "m4"])
        std_img = sub.reduce(ee.Reducer.stdDev()).rename(["s1", "s2", "s3", "s4"])
        return mean_img.addBands(std_img).set("month", m_num)

    clim_col = ee.ImageCollection.fromImages(months.map(make_month_clim))
    era5_with_clim = ee.ImageCollection(
        ee.Join.saveFirst("clim").apply(
            primary=era5_raw,
            secondary=clim_col,
            condition=ee.Filter.equals(leftField="month", rightField="month"),
        )
    )

    def compute_sm_anomalies(img: ee.Image) -> ee.Image:
        clim = ee.Image(img.get("clim"))
        mean_img = clim.select(["m1", "m2", "m3", "m4"])
        std_img = clim.select(["s1", "s2", "s3", "s4"]).max(1e-6)
        raw_sm = img.select(sm_bands)
        anom = raw_sm.subtract(mean_img)
        z_sm = anom.divide(std_img).rename(["z_0_7", "z_7_28", "z_28_100", "z_100_289"])
        a_sm = anom.rename(["a_0_7", "a_7_28", "a_28_100", "a_100_289"])
        return z_sm.addBands(a_sm).copyProperties(img, ["ym"])

    era5_anom_col = era5_with_clim.map(compute_sm_anomalies)

    # Match each active fire month with Fennoscandian wildfire event occurrences
    matched_months = ee.ImageCollection(
        ee.Join.saveAll("fires").apply(
            primary=era5_anom_col,
            secondary=globfire_fenn_fc,
            condition=ee.Filter.equals(leftField="ym", rightField="ym"),
        )
    )

    def sample_event_sm(img: ee.Image) -> ee.FeatureCollection:
        fires_fc = ee.FeatureCollection(ee.List(img.get("fires"))).map(
            lambda f: ee.Feature(f.geometry().centroid(100))
        )
        return img.reduceRegions(
            collection=fires_fc,
            reducer=ee.Reducer.mean(),
            scale=11132,
        )

    sampled_events = matched_months.map(sample_event_sm).flatten().filter(
        ee.Filter.notNull(["z_0_7", "z_7_28", "z_28_100", "z_100_289"])
    )

    sm_summary = ee.Dictionary(
        {
            "n_events": sampled_events.size(),
            "z_0_7": sampled_events.aggregate_mean("z_0_7"),
            "z_7_28": sampled_events.aggregate_mean("z_7_28"),
            "z_28_100": sampled_events.aggregate_mean("z_28_100"),
            "z_100_289": sampled_events.aggregate_mean("z_100_289"),
            "a_0_7": sampled_events.aggregate_mean("a_0_7"),
            "a_7_28": sampled_events.aggregate_mean("a_7_28"),
            "a_28_100": sampled_events.aggregate_mean("a_28_100"),
            "a_100_289": sampled_events.aggregate_mean("a_100_289"),
        }
    ).getInfo()

    if sm_summary is None or int(sm_summary.get("n_events", 0)) == 0:
        raise ValueError("No valid soil moisture anomaly samples extracted at Fennoscandian fire events.")

    globfire_fenn = int(gf_counts["fenn"])
    globfire_norway = int(gf_counts["norway"])

    mcd64_occ_fenn = int(round(float(mcd_stats["fenn"]["burned_px_occ"])))
    mcd64_area_fenn = round(float(mcd_stats["fenn"]["burned_area_km2"]), 2)
    mcd64_occ_norway = int(round(float(mcd_stats["norway"]["burned_px_occ"])))
    mcd64_area_norway = round(float(mcd_stats["norway"]["burned_area_km2"]), 2)

    mod14_occ_fenn_all = int(round(float(mod14_stats["fenn"]["fire_all"])))
    mod14_occ_fenn_high = int(round(float(mod14_stats["fenn"]["fire_high"])))
    mod14_occ_norway_all = int(round(float(mod14_stats["norway"]["fire_all"])))
    mod14_occ_norway_high = int(round(float(mod14_stats["norway"]["fire_high"])))

    z_layers = {
        (0, 7): float(sm_summary["z_0_7"]),
        (7, 28): float(sm_summary["z_7_28"]),
        (28, 100): float(sm_summary["z_28_100"]),
        (100, 289): float(sm_summary["z_100_289"]),
    }
    a_layers = {
        (0, 7): float(sm_summary["a_0_7"]),
        (7, 28): float(sm_summary["a_7_28"]),
        (28, 100): float(sm_summary["a_28_100"]),
        (100, 289): float(sm_summary["a_100_289"]),
    }

    best_depth = min(z_layers.keys(), key=lambda k: z_layers[k])

    results = [
        ("fennoscandia_globfire_monthly_fire_events", globfire_fenn, "count"),
        ("fennoscandia_mcd64a1_monthly_burned_pixel_occurrences", mcd64_occ_fenn, "count"),
        ("fennoscandia_mod14a2_active_fire_occurrences_1km", mod14_occ_fenn_all, "count"),
        ("fennoscandia_mod14a2_high_conf_fire_occurrences_1km", mod14_occ_fenn_high, "count"),
        ("fennoscandia_burned_area", mcd64_area_fenn, "km^2"),
        ("norway_globfire_monthly_fire_events", globfire_norway, "count"),
        ("norway_mcd64a1_monthly_burned_pixel_occurrences", mcd64_occ_norway, "count"),
        ("norway_mod14a2_active_fire_occurrences_1km", mod14_occ_norway_all, "count"),
        ("norway_mod14a2_high_conf_fire_occurrences_1km", mod14_occ_norway_high, "count"),
        ("norway_burned_area", mcd64_area_norway, "km^2"),
        ("norway_share_of_fennoscandia_fire_events", round(100.0 * globfire_norway / max(globfire_fenn, 1), 2), "percentage"),
        ("sm_zscore_0_7cm_at_fire_events", round(z_layers[(0, 7)], 4), "z_score"),
        ("sm_zscore_7_28cm_at_fire_events", round(z_layers[(7, 28)], 4), "z_score"),
        ("sm_zscore_28_100cm_at_fire_events", round(z_layers[(28, 100)], 4), "z_score"),
        ("sm_zscore_100_289cm_at_fire_events", round(z_layers[(100, 289)], 4), "z_score"),
        ("sm_volumetric_anomaly_0_7cm_at_fires", round(a_layers[(0, 7)], 5), "m^3/m^3"),
        ("sm_volumetric_anomaly_7_28cm_at_fires", round(a_layers[(7, 28)], 5), "m^3/m^3"),
        ("dominant_soil_moisture_anomaly_min_depth", best_depth[0], "cm"),
        ("dominant_soil_moisture_anomaly_max_depth", best_depth[1], "cm"),
    ]

    result_xml = "\n".join(
        f"<RESULT>\n  <VARIABLE_NAME>{name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        for name, val, units in results
    )

    m = geemap.Map(center=[63.0, 17.5], zoom=4)
    m.addLayer(fenn_geom, {"color": "333333"}, "Continental Fennoscandia")
    m.addLayer(globfire_fenn_fc, {"color": "e31a1c"}, "GlobFire Wildfire Perimeters (2001-2019)")
    return result_xml, m
