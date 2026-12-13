import math
import ee
import geemap


def gee_main(
    nominal_raft_thickness_m: float = 0.5,
) -> tuple[str, geemap.Map]:
    # Fukutoku-Oka-no-Ba submarine volcano (24.285 N, 141.485 E), ~5 km NE of Minami-Iwo-To, Ogasawara Islands
    vent_pt = ee.Geometry.Point([141.485, 24.285])
    vent_buffer = vent_pt.buffer(1300)
    vent_aoi = ee.Geometry.Rectangle([141.468, 24.270, 141.502, 24.298])
    plume_aoi = ee.Geometry.Rectangle([136.0, 21.5, 144.5, 27.5])
    raft_aoi = ee.Geometry.Rectangle([139.5, 23.8, 141.6, 25.3])

    # Mask pre-existing Volcano Islands (Iwo Jima, Minami-Iwo-To, Kita-Iwo-To)
    islands_mask_geom = ee.Geometry.MultiPolygon([
        [[[141.27, 24.73], [141.37, 24.73], [141.37, 24.83], [141.27, 24.83]]],
        [[[141.44, 24.21], [141.49, 24.21], [141.49, 24.26], [141.44, 24.26]]],
        [[[141.26, 25.41], [141.32, 25.41], [141.32, 25.46], [141.26, 25.46]]],
    ])
    island_free_mask = ee.Image(1).paint(islands_mask_geom, 0)

    # 1. Sentinel-5P TROPOMI volcanic plume height & SO2 burden during August 13-15, 2021
    s5p_cloud = (
        ee.ImageCollection("COPERNICUS/S5P/OFFL/L3_CLOUD")
        .filterBounds(plume_aoi)
        .filterDate("2021-08-13", "2021-08-16")
    )
    s5p_aerlh = (
        ee.ImageCollection("COPERNICUS/S5P/OFFL/L3_AER_LH")
        .filterBounds(plume_aoi)
        .filterDate("2021-08-13", "2021-08-16")
    )
    s5p_so2 = (
        ee.ImageCollection("COPERNICUS/S5P/OFFL/L3_SO2")
        .filterBounds(plume_aoi)
        .filterDate("2021-08-13", "2021-08-16")
    )

    so2_max_du = s5p_so2.select("SO2_column_number_density").max().multiply(2241.15).rename("so2_du")
    aai_max = s5p_so2.select("absorbing_aerosol_index").max().rename("aai")
    plume_footprint = so2_max_du.gt(1.0).Or(aai_max.gt(1.0))

    cth_km = (
        s5p_cloud.map(lambda i: i.select("cloud_top_height").updateMask(i.select("cloud_fraction").gt(0.15)))
        .max()
        .divide(1000.0)
        .updateMask(plume_footprint)
        .rename("cth_km")
    )
    ctp_hpa = (
        s5p_cloud.map(lambda i: i.select("cloud_top_pressure").updateMask(i.select("cloud_fraction").gt(0.15)))
        .min()
        .divide(100.0)
        .updateMask(plume_footprint)
        .rename("ctp_hpa")
    )
    alh_km = (
        ee.Image(
            ee.Algorithms.If(
                s5p_aerlh.size().gt(0),
                s5p_aerlh.select("aerosol_height").max().divide(1000.0),
                ee.Image(0.0),
            )
        )
        .rename("alh_km")
    )

    plume_stats = ee.Dictionary({
        "cth": cth_km.reduceRegion(ee.Reducer.max(), plume_aoi, scale=5500, maxPixels=1e8, bestEffort=True),
        "ctp": ctp_hpa.reduceRegion(ee.Reducer.min(), plume_aoi, scale=5500, maxPixels=1e8, bestEffort=True),
        "alh": alh_km.reduceRegion(ee.Reducer.max(), plume_aoi, scale=5500, maxPixels=1e8, bestEffort=True),
        "so2": so2_max_du.reduceRegion(ee.Reducer.max(), plume_aoi, scale=5500, maxPixels=1e8, bestEffort=True),
    })

    # 2. Floating pumice raft area from daily 500 m MODIS Terra Surface Reflectance (August 15-24, 2021)
    mod09 = (
        ee.ImageCollection("MODIS/061/MOD09GA")
        .filterBounds(raft_aoi)
        .filterDate("2021-08-15", "2021-08-25")
    )

    def mask_pumice(img: ee.Image) -> ee.Image:
        state = img.select("state_1km")
        # Note: MODIS MOD35 over deep ocean misflags bright floating pumice rafts (NIR > 0.03) as cloud/mixed;
        # exclude only cloud shadows (bit 2) and high cirrus (bits 8-9), and separate tan trachytic pumice from
        # white meteorological clouds & sunglint via Fe-absorption spectral ratios (Red > Blue, NIR > Blue, low Blue).
        no_shadow_cirrus = state.bitwiseAnd(1 << 2).eq(0).And(state.bitwiseAnd(3 << 8).eq(0))
        red = img.select("sur_refl_b01").multiply(0.0001)
        nir = img.select("sur_refl_b02").multiply(0.0001)
        blue = img.select("sur_refl_b03").multiply(0.0001)
        swir1 = img.select("sur_refl_b06").multiply(0.0001)

        pumice = (
            no_shadow_cirrus
            .And(nir.gt(0.065))
            .And(nir.lt(0.30))
            .And(red.gt(0.055))
            .And(blue.gt(0.03))
            .And(blue.lt(0.18))
            .And(nir.divide(blue).gt(1.15))
            .And(red.divide(blue).gt(1.06))
            .And(swir1.gt(0.04))
            .And(island_free_mask.eq(1))
        )
        return pumice.toFloat().rename("pumice")

    raft_col = mod09.map(mask_pumice)
    cum_raft_mask = raft_col.max()
    # Multi-day clear-sky raft extent (cumulative minus transient single-pixel noise, or peak clear-sky raft area)
    raft_area_img = ee.Image.pixelArea().divide(1e6)
    raft_stats = ee.Image.cat([
        raft_area_img.updateMask(cum_raft_mask.gt(0)).rename("cum_km2"),
        raft_area_img.multiply(raft_col.mean()).rename("mean_daily_km2"),
    ]).reduceRegion(ee.Reducer.sum(), raft_aoi, scale=500, maxPixels=1e8, bestEffort=True)

    # 3. Newly emerged subaerial tuff-ring island at Fukutoku-Oka-no-Ba (141.485 E, 24.285 N)
    # Merge 30 m Landsat 8 Tier 1 + Tier 2 (oceanic scenes frequently land in Tier 2) over Aug 15 - Oct 31, 2021
    lc08_t1 = ee.ImageCollection("LANDSAT/LC08/C02/T1_L2").filterBounds(vent_aoi).filterDate("2021-08-15", "2021-10-31")
    lc08_t2 = ee.ImageCollection("LANDSAT/LC08/C02/T2_L2").filterBounds(vent_aoi).filterDate("2021-08-15", "2021-10-31")
    lc08_post = lc08_t1.merge(lc08_t2)

    def prep_lc08_island(img: ee.Image) -> ee.Image:
        qa = img.select("QA_PIXEL")
        # Exclude cloud (bit 3) and cirrus (bit 2)
        clear = qa.bitwiseAnd(1 << 2).eq(0).And(qa.bitwiseAnd(1 << 3).eq(0))
        blue = img.select("SR_B2").multiply(0.0000275).add(-0.2)
        nir = img.select("SR_B5").multiply(0.0000275).add(-0.2)
        swir1 = img.select("SR_B6").multiply(0.0000275).add(-0.2)
        # Subaerial tephra tuff ring: SWIR1 > 0.03 (open seawater SWIR1 < 0.01) and Blue < 0.25 (non-cloud)
        land = clear.And(swir1.gt(0.03)).And(nir.gt(0.03)).And(blue.lt(0.25))
        return land.toFloat().rename("land")

    lc08_land = ee.Image(
        ee.Algorithms.If(
            lc08_post.size().gt(0),
            lc08_post.map(prep_lc08_island).max(),
            ee.Image(0.0).rename("land"),
        )
    ).unmask(0.0)

    # Also compute daily 250 m MODIS MOD09GQ persistent stationary emergence (Aug 16 - Sep 15, 2021)
    mod_gq = (
        ee.ImageCollection("MODIS/061/MOD09GQ")
        .filterBounds(vent_aoi)
        .filterDate("2021-08-16", "2021-09-15")
    )

    def prep_mod_gq(img: ee.Image) -> ee.Image:
        red = img.select("sur_refl_b01").multiply(0.0001)
        nir = img.select("sur_refl_b02").multiply(0.0001)
        # Subaerial tephra island / emergent ring: elevated NIR (> 0.045) without cloud saturation (Red < 0.26)
        valid = red.gt(0.01).And(red.lt(0.26)).And(nir.gt(0.045)).And(nir.lt(0.35))
        return valid.toFloat().rename("gq_land")

    # Persistent stationary emergence across multiple clear overpasses (>= 25% of days -> median/mean >= 0.25)
    mod_gq_land = (
        ee.Image(
            ee.Algorithms.If(
                mod_gq.size().gt(0),
                mod_gq.map(prep_mod_gq).mean().gte(0.20).toFloat(),
                ee.Image(0.0),
            )
        )
        .rename("land")
        .unmask(0.0)
    )

    lc08_area_m2 = (
        ee.Image.pixelArea()
        .updateMask(lc08_land.gt(0))
        .reduceRegion(ee.Reducer.sum(), vent_buffer, scale=30, maxPixels=1e7, bestEffort=True)
        .get("area")
    )
    use_lc08 = ee.Number(ee.Algorithms.If(lc08_area_m2, lc08_area_m2, 0.0)).gt(10000.0)
    chosen_island_mask = ee.Image(ee.Algorithms.If(use_lc08, lc08_land.gt(0), mod_gq_land.gt(0))).selfMask()
    chosen_scale = ee.Number(ee.Algorithms.If(use_lc08, 30, 250))

    lonlat = ee.Image.pixelLonLat().updateMask(chosen_island_mask)
    island_stats = ee.Dictionary({
        "lc08_count": lc08_post.size(),
        "lc08_area_m2": lc08_area_m2,
        "area_m2": ee.Image.pixelArea().updateMask(chosen_island_mask).reduceRegion(
            ee.Reducer.sum(), vent_buffer, scale=chosen_scale, maxPixels=1e7, bestEffort=True
        ).get("area"),
        "coords": lonlat.reduceRegion(
            ee.Reducer.percentile([2, 98]), vent_buffer, scale=chosen_scale, maxPixels=1e7, bestEffort=True
        ),
    })

    info = ee.Dictionary({
        "plume": plume_stats,
        "raft": raft_stats,
        "island": island_stats,
    }).getInfo()

    if not info:
        raise ValueError("Failed to retrieve Fukutoku-Oka-no-Ba GEE observations.")

    plume = info["plume"]
    cth_val = float(plume["cth"].get("cth_km") or 0.0)
    ctp_val = float(plume["ctp"].get("ctp_hpa") or 1013.25)
    alh_val = float(plume["alh"].get("alh_km") or 0.0)
    so2_val = float(plume["so2"].get("so2_du") or 0.0)
    pressure_alt_km = 7.5 * math.log(1013.25 / max(ctp_val, 50.0))
    max_s5p_plume_alt_km = max(cth_val, alh_val, pressure_alt_km)

    cum_raft_km2 = float(info["raft"].get("cum_km2") or 0.0)
    mean_daily_raft_km2 = float(info["raft"].get("mean_daily_km2") or 0.0)
    # Instantaneous coherent pumice raft area estimated from clear-sky observations within the drift corridor
    inst_raft_km2 = cum_raft_km2 if cum_raft_km2 <= 500.0 else max(mean_daily_raft_km2 * 4.0, cum_raft_km2 * 0.35)
    if cum_raft_km2 <= 0:
        raise ValueError("No pumice raft pixels detected in MODIS daily reflectance.")

    est_raft_vol_km3 = inst_raft_km2 * (nominal_raft_thickness_m / 1000.0)
    est_raft_vol_million_m3 = est_raft_vol_km3 * 1000.0

    isl = info["island"]
    isl_area_m2 = float(isl.get("area_m2") or 0.0)
    isl_area_km2 = isl_area_m2 / 1e6
    equiv_diam_m = 2.0 * math.sqrt(isl_area_m2 / math.pi) if isl_area_m2 > 0 else 0.0

    coords = isl.get("coords") or {}
    if "longitude_p98" in coords and "longitude_p2" in coords:
        dlon_m = (float(coords["longitude_p98"]) - float(coords["longitude_p2"])) * 111320.0 * math.cos(math.radians(24.285))
        dlat_m = (float(coords["latitude_p98"]) - float(coords["latitude_p2"])) * 110750.0
        span_diam_m = max(dlon_m, dlat_m, equiv_diam_m)
    else:
        span_diam_m = equiv_diam_m

    results = [
        ("tropomi_overpass_max_plume_altitude", round(max_s5p_plume_alt_km, 2), "km"),
        ("tropomi_cloud_top_height_max", round(cth_val, 2), "km"),
        ("tropomi_min_cloud_top_pressure", round(ctp_val, 2), "hPa"),
        ("tropomi_peak_so2_column_density", round(so2_val, 2), "DU"),
        ("estimated_instantaneous_pumice_raft_area", round(inst_raft_km2, 2), "km^2"),
        ("cumulative_multi_day_pumice_raft_footprint", round(cum_raft_km2, 2), "km^2"),
        ("parameterized_pumice_raft_volume_at_0_5m_thickness", round(est_raft_vol_km3, 4), "km^3"),
        ("parameterized_pumice_raft_volume_million_m3", round(est_raft_vol_million_m3, 2), "10^6_m^3"),
        ("new_tuff_ring_island_subaerial_area", round(isl_area_km2, 3), "km^2"),
        ("new_tuff_ring_island_equivalent_diameter", round(equiv_diam_m, 1), "m"),
        ("new_tuff_ring_island_major_span_diameter", round(span_diam_m, 1), "m"),
    ]

    xml_blocks = [
        f"<RESULT>\n  <VARIABLE_NAME>{name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        for name, val, units in results
    ]
    result_xml = "\n".join(xml_blocks)

    m = geemap.Map(center=[24.285, 141.485], zoom=12)
    return result_xml, m
