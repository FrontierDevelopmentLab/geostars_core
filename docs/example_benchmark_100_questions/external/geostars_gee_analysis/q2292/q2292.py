import ee
import geemap


def gee_main(
    scale_m: int = 30,
    mod_dnbr_threshold: float = 0.27,
    high_dnbr_threshold: float = 0.66,
    scar_buffer_m: float = 3000.0,
) -> tuple[str, geemap.Map]:
    """Quantify moderate-to-high burn severity area, immediate pre- vs post-fire
    vegetation condition change, and 6-year (2008-2014) post-fire vegetation
    regeneration across 8 slope aspects for the 2008 Mersin-Gulnar wildfire.
    """
    # Search box covering Gulnar, Buyukeceli, Aydincik, and Silifke in Mersin Province
    gulnar_bbox = ee.Geometry.Rectangle([33.10, 36.08, 33.85, 36.52])

    # Detect exact 2008 fire burn dates and burned footprint via MODIS MCD64A1 + GlobFire
    mcd64_2008 = (
        ee.ImageCollection("MODIS/061/MCD64A1")
        .filterDate("2008-05-01", "2008-11-01")
        .select("BurnDate")
    )
    burn_doy_min = mcd64_2008.map(lambda img: img.updateMask(img.gt(0))).min()
    burn_doy_max = mcd64_2008.max()
    burned_mask_500m = burn_doy_max.gt(0)

    doy_stats = ee.Image.cat(
        [burn_doy_min.rename("doy_min"), burn_doy_max.updateMask(burned_mask_500m).rename("doy_max")]
    ).reduceRegion(
        reducer=ee.Reducer.minMax(),
        geometry=gulnar_bbox,
        scale=500,
        maxPixels=1e8,
        bestEffort=True,
    )

    # Also check GlobFire across May-Oct 2008 over Gulnar
    globfire_2008 = (
        ee.FeatureCollection("JRC/GWIS/GlobFire/v2/FinalPerimeters")
        .filterBounds(gulnar_bbox)
        .filter(
            ee.Filter.And(
                ee.Filter.gte("IDate", ee.Date("2008-05-01").millis()),
                ee.Filter.lte("IDate", ee.Date("2008-11-01").millis()),
            )
        )
        .map(lambda f: f.set("area_ha", f.geometry().area(100).divide(10000.0)))
        .filter(ee.Filter.And(ee.Filter.gt("area_ha", 100), ee.Filter.lt("area_ha", 200000)))
    )

    burned_vectors = (
        burned_mask_500m.selfMask()
        .reduceToVectors(
            geometry=gulnar_bbox,
            scale=500,
            geometryType="polygon",
            eightConnected=True,
            maxPixels=1e8,
        )
    )

    has_mcd = burned_vectors.size().gt(0)
    has_gf = globfire_2008.size().gt(0)
    raw_scar_geom = ee.Geometry(
        ee.Algorithms.If(
            has_gf,
            globfire_2008.geometry(),
            ee.Algorithms.If(has_mcd, burned_vectors.geometry(), gulnar_bbox),
        )
    )
    scar_aoi = raw_scar_geom.buffer(scar_buffer_m, 100).intersection(gulnar_bbox, 100)

    # Determine exact pre-fire and immediate post-fire windows from detected burn DOY (defaulting to Aug 1-7 = DOY 214-220)
    start_doy = ee.Number(ee.Algorithms.If(doy_stats.get("doy_min_min"), doy_stats.get("doy_min_min"), 214))
    end_doy = ee.Number(ee.Algorithms.If(doy_stats.get("doy_max_max"), doy_stats.get("doy_max_max"), 222))

    jan1_2008 = ee.Date("2008-01-01")
    pre_start = jan1_2008.advance(start_doy.subtract(65), "day")
    pre_end = jan1_2008.advance(start_doy.subtract(3), "day")
    post_start = jan1_2008.advance(end_doy.add(2), "day")
    post_end = jan1_2008.advance(end_doy.add(55), "day")

    jan1_2014 = ee.Date("2014-01-01")
    post2014_start = jan1_2014.advance(end_doy.subtract(10), "day")
    post2014_end = jan1_2014.advance(end_doy.add(55), "day")

    def prep_lt05(img: ee.Image) -> ee.Image:
        qa = img.select("QA_PIXEL")
        clear = (
            qa.bitwiseAnd(1 << 1).eq(0)
            .And(qa.bitwiseAnd(1 << 3).eq(0))
            .And(qa.bitwiseAnd(1 << 4).eq(0))
            .And(qa.bitwiseAnd(1 << 5).eq(0))
            .And(qa.bitwiseAnd(1 << 7).eq(0))
        )
        sr = img.select(["SR_B3", "SR_B4", "SR_B7"]).multiply(0.0000275).add(-0.2)
        valid_sr = (
            sr.select("SR_B3").gt(0)
            .And(sr.select("SR_B4").gt(0))
            .And(sr.select("SR_B7").gt(0))
            .And(sr.select("SR_B4").lt(1.0))
        )
        ndvi = sr.normalizedDifference(["SR_B4", "SR_B3"]).rename("ndvi")
        nbr = sr.normalizedDifference(["SR_B4", "SR_B7"]).rename("nbr")
        return ee.Image.cat([ndvi, nbr]).updateMask(clear.And(valid_sr))

    def prep_lc08(img: ee.Image) -> ee.Image:
        qa = img.select("QA_PIXEL")
        clear = (
            qa.bitwiseAnd(1 << 1).eq(0)
            .And(qa.bitwiseAnd(1 << 2).eq(0))
            .And(qa.bitwiseAnd(1 << 3).eq(0))
            .And(qa.bitwiseAnd(1 << 4).eq(0))
            .And(qa.bitwiseAnd(1 << 5).eq(0))
            .And(qa.bitwiseAnd(1 << 7).eq(0))
        )
        sr = img.select(["SR_B4", "SR_B5", "SR_B7"]).multiply(0.0000275).add(-0.2)
        valid_sr = (
            sr.select("SR_B4").gt(0)
            .And(sr.select("SR_B5").gt(0))
            .And(sr.select("SR_B7").gt(0))
            .And(sr.select("SR_B5").lt(1.0))
        )
        ndvi = sr.normalizedDifference(["SR_B5", "SR_B4"]).rename("ndvi")
        nbr = sr.normalizedDifference(["SR_B5", "SR_B7"]).rename("nbr")
        return ee.Image.cat([ndvi, nbr]).updateMask(clear.And(valid_sr))

    lt05 = ee.ImageCollection("LANDSAT/LT05/C02/T1_L2").filterBounds(scar_aoi)
    lc08 = ee.ImageCollection("LANDSAT/LC08/C02/T1_L2").filterBounds(scar_aoi)

    pre_2008 = lt05.filterDate(pre_start, pre_end).map(prep_lt05).median()
    post_2008 = lt05.filterDate(post_start, post_end).map(prep_lt05).median()
    post_2014 = lc08.filterDate(post2014_start, post2014_end).map(prep_lc08).median()

    ndvi_pre = pre_2008.select("ndvi").rename("ndvi_pre")
    nbr_pre = pre_2008.select("nbr").rename("nbr_pre")
    ndvi_post = post_2008.select("ndvi").rename("ndvi_post")
    nbr_post = post_2008.select("nbr").rename("nbr_post")
    ndvi_2014 = post_2014.select("ndvi").rename("ndvi_2014")
    nbr_2014 = post_2014.select("nbr").rename("nbr_2014")

    dnbr = nbr_pre.subtract(nbr_post).rename("dnbr")
    dndvi_immediate = ndvi_post.subtract(ndvi_pre).rename("dndvi_immediate")
    ndvi_gain_6yr = ndvi_2014.subtract(ndvi_post).rename("ndvi_gain_6yr")
    ndvi_rate_yr = ndvi_gain_6yr.divide(6.0).rename("ndvi_rate_yr")

    # Require pre-fire vegetated land (NDVI > 0.12) and genuine post-fire NDVI drop (dndvi_immediate < -0.03)
    veg_prefire = ndvi_pre.gt(0.12).And(dndvi_immediate.lt(-0.03))
    low_sev_mask = veg_prefire.And(dnbr.gte(0.10)).And(dnbr.lt(mod_dnbr_threshold))
    mod_low_mask = veg_prefire.And(dnbr.gte(mod_dnbr_threshold)).And(dnbr.lt(0.44))
    mod_high_only_mask = veg_prefire.And(dnbr.gte(0.44)).And(dnbr.lt(high_dnbr_threshold))
    high_sev_mask = veg_prefire.And(dnbr.gte(high_dnbr_threshold))
    mod_to_high_mask = veg_prefire.And(dnbr.gte(mod_dnbr_threshold))
    total_burn_mask = veg_prefire.And(dnbr.gte(0.10))

    ha_img = ee.Image.pixelArea().divide(10000.0)
    area_stack = ee.Image.cat(
        [
            ha_img.updateMask(mod_to_high_mask).rename("mod_to_high_ha"),
            ha_img.updateMask(mod_low_mask).rename("mod_low_ha"),
            ha_img.updateMask(mod_high_only_mask).rename("mod_high_ha"),
            ha_img.updateMask(high_sev_mask).rename("high_ha"),
            ha_img.updateMask(low_sev_mask).rename("low_ha"),
            ha_img.updateMask(total_burn_mask).rename("total_burn_ha"),
        ]
    )

    area_stats = area_stack.reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=scar_aoi,
        scale=scale_m,
        maxPixels=1e10,
        bestEffort=True,
    )

    cond_bands = ee.Image.cat(
        [
            ndvi_pre,
            ndvi_post,
            dndvi_immediate,
            nbr_pre,
            nbr_post,
            dnbr,
            ndvi_2014,
            nbr_2014,
            ndvi_gain_6yr,
            ndvi_rate_yr,
        ]
    )

    mod_high_cond = cond_bands.updateMask(mod_to_high_mask).reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=scar_aoi,
        scale=scale_m,
        maxPixels=1e10,
        bestEffort=True,
    )

    high_only_cond = cond_bands.updateMask(high_sev_mask).reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=scar_aoi,
        scale=scale_m,
        maxPixels=1e10,
        bestEffort=True,
    )

    # Terrain slope and 8-octant aspect from 30 m SRTM DEM
    srtm = ee.Image("USGS/SRTMGL1_003").select("elevation")
    terrain = ee.Terrain.products(srtm)
    slope = terrain.select("slope")
    aspect = terrain.select("aspect")

    # Aspect octant codes: 1=N, 2=NE, 3=E, 4=SE, 5=S, 6=SW, 7=W, 8=NW
    aspect_octant = (
        ee.Image(1)
        .where(aspect.gte(22.5).And(aspect.lt(67.5)), 2)
        .where(aspect.gte(67.5).And(aspect.lt(112.5)), 3)
        .where(aspect.gte(112.5).And(aspect.lt(157.5)), 4)
        .where(aspect.gte(157.5).And(aspect.lt(202.5)), 5)
        .where(aspect.gte(202.5).And(aspect.lt(247.5)), 6)
        .where(aspect.gte(247.5).And(aspect.lt(292.5)), 7)
        .where(aspect.gte(292.5).And(aspect.lt(337.5)), 8)
        .rename("aspect_code")
    )

    sloped_burn_mask = mod_to_high_mask.And(slope.gte(2.0))
    aspect_group_input = ee.Image.cat(
        [
            ndvi_pre,
            ndvi_post,
            ndvi_2014,
            ndvi_gain_6yr,
            ndvi_rate_yr,
            aspect_octant,
        ]
    ).updateMask(sloped_burn_mask)

    aspect_grouped = aspect_group_input.reduceRegion(
        reducer=ee.Reducer.mean().repeat(5).group(groupField=5, groupName="aspect_code"),
        geometry=scar_aoi,
        scale=scale_m,
        maxPixels=1e10,
        bestEffort=True,
    )

    payload = ee.Dictionary(
        {
            "detected_start_doy": start_doy,
            "detected_end_doy": end_doy,
            "areas": area_stats,
            "mod_high_cond": mod_high_cond,
            "high_only_cond": high_only_cond,
            "aspect_groups": aspect_grouped.get("groups"),
        }
    ).getInfo()

    if payload is None or payload.get("areas") is None:
        raise ValueError("Failed to compute Mersin-Gulnar burn severity statistics.")

    areas = payload["areas"]
    mh = payload["mod_high_cond"]
    hi = payload["high_only_cond"]
    groups = payload["aspect_groups"] or []

    if mh.get("ndvi_pre") is None or len(groups) == 0:
        raise ValueError("Empty burn severity or aspect regeneration results for q2292.")

    octant_names = {
        1: "N",
        2: "NE",
        3: "E",
        4: "SE",
        5: "S",
        6: "SW",
        7: "W",
        8: "NW",
    }

    aspect_records = []
    for g in groups:
        code = int(g["aspect_code"])
        means = g["mean"]
        pre_v, post_v, v2014, gain6, rate_yr = [float(x) for x in means]
        loss = pre_v - post_v
        rel_rec_pct = (gain6 / loss * 100.0) if loss > 0 else 0.0
        aspect_records.append(
            {
                "name": octant_names[code],
                "pre_ndvi": pre_v,
                "post_ndvi": post_v,
                "ndvi_2014": v2014,
                "gain_6yr": gain6,
                "rate_yr": rate_yr,
                "rel_rec_pct": rel_rec_pct,
            }
        )

    aspect_by_rate = sorted(aspect_records, key=lambda r: r["rate_yr"], reverse=True)
    aspect_by_rel = sorted(aspect_records, key=lambda r: r["rel_rec_pct"], reverse=True)

    mod_to_high_ha = float(areas["mod_to_high_ha"])
    mod_low_ha = float(areas["mod_low_ha"])
    mod_high_ha = float(areas["mod_high_ha"])
    high_ha = float(areas["high_ha"])
    low_ha = float(areas["low_ha"])
    total_burn_ha = float(areas["total_burn_ha"])

    mh_pre_ndvi = float(mh["ndvi_pre"])
    mh_post_ndvi = float(mh["ndvi_post"])
    mh_dndvi = float(mh["dndvi_immediate"])
    mh_ndvi_rel_drop_pct = (mh_dndvi / mh_pre_ndvi) * 100.0
    mh_pre_nbr = float(mh["nbr_pre"])
    mh_post_nbr = float(mh["nbr_post"])
    mh_dnbr = float(mh["dnbr"])
    mh_ndvi_2014 = float(mh["ndvi_2014"])
    mh_rel_rec_2014_pct = ((mh_ndvi_2014 - mh_post_ndvi) / (mh_pre_ndvi - mh_post_ndvi)) * 100.0

    results_list = [
        ("detected_fire_burn_start_doy_2008", int(round(float(payload["detected_start_doy"]))), "day_of_year"),
        ("detected_fire_burn_end_doy_2008", int(round(float(payload["detected_end_doy"]))), "day_of_year"),
        ("moderate_to_high_burn_severity_area_ha", round(mod_to_high_ha, 2), "ha"),
        ("moderate_to_high_burn_severity_area_km2", round(mod_to_high_ha / 100.0, 3), "km^2"),
        ("moderate_low_burn_severity_area_ha", round(mod_low_ha, 2), "ha"),
        ("moderate_high_burn_severity_area_ha", round(mod_high_ha, 2), "ha"),
        ("high_burn_severity_area_ha", round(high_ha, 2), "ha"),
        ("low_burn_severity_area_ha", round(low_ha, 2), "ha"),
        ("total_burned_area_dnbr_ge_010_ha", round(total_burn_ha, 2), "ha"),
        ("severely_burned_prefire_mean_ndvi", round(mh_pre_ndvi, 4), "dimensionless"),
        ("severely_burned_postfire_2008_mean_ndvi", round(mh_post_ndvi, 4), "dimensionless"),
        ("severely_burned_immediate_ndvi_change", round(mh_dndvi, 4), "dimensionless"),
        ("severely_burned_immediate_ndvi_decline_pct", round(abs(mh_ndvi_rel_drop_pct), 2), "percentage"),
        ("severely_burned_prefire_mean_nbr", round(mh_pre_nbr, 4), "dimensionless"),
        ("severely_burned_postfire_2008_mean_nbr", round(mh_post_nbr, 4), "dimensionless"),
        ("severely_burned_mean_dnbr", round(mh_dnbr, 4), "dimensionless"),
        ("high_severity_only_prefire_mean_ndvi", round(float(hi["ndvi_pre"]), 4), "dimensionless"),
        ("high_severity_only_postfire_2008_mean_ndvi", round(float(hi["ndvi_post"]), 4), "dimensionless"),
        ("severely_burned_2014_mean_ndvi", round(mh_ndvi_2014, 4), "dimensionless"),
        ("severely_burned_6yr_relative_ndvi_recovery_pct", round(mh_rel_rec_2014_pct, 2), "percentage"),
        ("highest_regeneration_rate_slope_aspect", aspect_by_rate[0]["name"], "compass_octant"),
        ("second_highest_regeneration_rate_slope_aspect", aspect_by_rate[1]["name"], "compass_octant"),
        ("highest_relative_recovery_slope_aspect", aspect_by_rel[0]["name"], "compass_octant"),
    ]

    for rec in sorted(aspect_records, key=lambda r: list(octant_names.values()).index(r["name"])):
        asp = rec["name"]
        results_list.append(
            (f"aspect_{asp}_annual_ndvi_regeneration_rate", round(rec["rate_yr"], 5), "ndvi_per_year")
        )
        results_list.append(
            (f"aspect_{asp}_6yr_ndvi_gain", round(rec["gain_6yr"], 4), "dimensionless")
        )
        results_list.append(
            (f"aspect_{asp}_6yr_relative_ndvi_recovery_pct", round(rec["rel_rec_pct"], 2), "percentage")
        )

    xml_blocks = [
        f"<RESULT>\n  <VARIABLE_NAME>{var_name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        for var_name, val, units in results_list
    ]
    result_xml = "\n".join(xml_blocks)

    m = geemap.Map()
    m.centerObject(scar_aoi, 11)
    m.addLayer(
        dnbr.clip(scar_aoi),
        {"min": 0.0, "max": 0.9, "palette": ["feebe2", "fbb4b9", "f768a1", "c51b8a", "7a0177"]},
        "2008 Mersin-Gulnar dNBR",
    )
    m.addLayer(
        ndvi_gain_6yr.updateMask(mod_to_high_mask).clip(scar_aoi),
        {"min": 0.0, "max": 0.45, "palette": ["ffffcc", "a1dab4", "41b6c4", "225ea8"]},
        "2008-2014 Post-Fire NDVI Gain",
    )
    return result_xml, m
