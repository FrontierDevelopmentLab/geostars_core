import ee
import geemap


def gee_main(
    cloud_threshold: float = 35.0,
    ndwi_water_cutoff: float = 0.05,
    slope_buffer_m: float = 600.0,
) -> tuple[str, geemap.Map]:
    """Quantify observable SAR backscatter, optical reservoir water-level cycling,
    and slope terrain metrics across the 63.5 km Three Gorges Reservoir corridor
    (March 2017 - December 2023) and the Muyubao, Chuwangjing, Tanjiahe, and
    Kaziwan landslide zones.
    """
    start_date = "2017-03-01"
    end_date = "2023-12-31"

    # 63.5 km Three Gorges Reservoir corridor from Badong/Guojiaba through
    # Shazhenxi/Zigui to Three Gorges Dam (Sandouping) along the Yangtze gorge
    corridor_line = ee.Geometry.LineString(
        [
            [110.390, 31.040],
            [110.500, 31.015],
            [110.602, 30.995],
            [110.680, 30.970],
            [110.780, 30.935],
            [110.900, 30.865],
            [111.003, 30.823],
        ]
    )
    corridor_aoi = corridor_line.buffer(3500)

    # Four reservoir bank landslide slope zones in the Zigui-Shazhenxi reach
    landslide_specs = [
        ("muyubao", 110.602, 30.991),
        ("chuwangjing", 110.748, 30.946),
        ("tanjiahe", 110.626, 30.985),
        ("kaziwan", 110.678, 30.968),
    ]
    landslide_fc = ee.FeatureCollection(
        [
            ee.Feature(
                ee.Geometry.Point([lon, lat]).buffer(slope_buffer_m),
                {"site": name},
            )
            for name, lon, lat in landslide_specs
        ]
    )

    # 1. Pre-impoundment (Feb 2000) NASADEM 30 m terrain elevation & slope
    nasadem = ee.Image("NASA/NASADEM_HGT/001").select("elevation")
    slope_deg = ee.Terrain.slope(nasadem).rename("slope_deg")

    # 2. Harmonized Sentinel-2 MSI (March 2017 - December 2023) for seasonal
    # reservoir water extent & hydro-fluctuation zone elevation cycling
    s2_raw = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(corridor_aoi)
        .filterDate(start_date, end_date)
        .filter(ee.Filter.lte("CLOUDY_PIXEL_PERCENTAGE", cloud_threshold))
    )
    s2_count = s2_raw.size().getInfo()
    if not s2_count or s2_count == 0:
        raise ValueError("No Sentinel-2 scenes found for Three Gorges corridor.")

    def prep_s2(img: ee.Image) -> ee.Image:
        scl = img.select("SCL")
        # Retain clear vegetation (4), bare soil (5), water (6), unclassified (7)
        valid = (
            scl.eq(4)
            .Or(scl.eq(5))
            .Or(scl.eq(6))
            .Or(scl.eq(7))
        )
        b3 = img.select("B3").multiply(0.0001)
        b4 = img.select("B4").multiply(0.0001)
        b8 = img.select("B8").multiply(0.0001)
        ndwi = b3.subtract(b8).divide(b3.add(b8)).rename("ndwi")
        ndvi = b8.subtract(b4).divide(b8.add(b4)).rename("ndvi")
        return ee.Image.cat([ndwi, ndvi]).updateMask(valid).copyProperties(
            img, ["system:time_start"]
        )

    s2_clean = s2_raw.map(prep_s2)

    # Three Gorges operational water-level cycle:
    # Winter impoundment (~175 m ASL): Nov-Jan
    # Summer flood-control drawdown (~145 m ASL): Jun-Aug
    s2_winter = s2_clean.filter(ee.Filter.calendarRange(11, 1, "month")).median()
    s2_summer = s2_clean.filter(ee.Filter.calendarRange(6, 8, "month")).median()
    s2_all_median = s2_clean.median()

    winter_water = s2_winter.select("ndwi").gt(ndwi_water_cutoff)
    summer_water = s2_summer.select("ndwi").gt(ndwi_water_cutoff)
    # Hydro-fluctuation zone (submerged at winter high water, exposed at summer low water)
    fluctuation_zone = winter_water.And(summer_water.Not())

    pixel_area_km2 = ee.Image.pixelArea().divide(1e6)
    water_area_img = ee.Image.cat(
        [
            winter_water.multiply(pixel_area_km2).rename("winter_water_km2"),
            summer_water.multiply(pixel_area_km2).rename("summer_water_km2"),
            fluctuation_zone.multiply(pixel_area_km2).rename("fluctuation_km2"),
        ]
    )
    corridor_water_stats = water_area_img.reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=corridor_aoi,
        scale=20,
        maxPixels=1e10,
        bestEffort=True,
    ).getInfo()

    fluctuation_elev_stats = (
        nasadem.updateMask(fluctuation_zone)
        .reduceRegion(
            reducer=ee.Reducer.percentile([10, 50, 90]),
            geometry=corridor_aoi,
            scale=30,
            maxPixels=1e10,
            bestEffort=True,
        )
        .getInfo()
    )

    # 3. Sentinel-1 C-band SAR GRD (March 2017 - December 2023)
    # Note: S1_GRD provides log-scaled backscatter intensity (dB) without SLC phase.
    s1_base = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(corridor_aoi)
        .filterDate(start_date, end_date)
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VH"))
    )
    asc_count = s1_base.filter(
        ee.Filter.eq("orbitProperties_pass", "ASCENDING")
    ).size()
    s1_col = ee.ImageCollection(
        ee.Algorithms.If(
            asc_count.gt(0),
            s1_base.filter(ee.Filter.eq("orbitProperties_pass", "ASCENDING")),
            s1_base.filter(ee.Filter.eq("orbitProperties_pass", "DESCENDING")),
        )
    )
    s1_count = s1_col.size().getInfo()
    if not s1_count or s1_count == 0:
        raise ValueError("No Sentinel-1 IW scenes found for Three Gorges corridor.")

    def prep_s1(img: ee.Image) -> ee.Image:
        vv = img.select("VV")
        vh = img.select("VH")
        ang = img.select("angle")
        valid = vv.gt(-25.0).And(vv.lt(5.0)).And(ang.gt(30.0)).And(ang.lt(45.0))
        t_yr = (
            ee.Number(img.get("system:time_start"))
            .divide(1000.0 * 86400.0 * 365.25)
            .subtract(47.0)
        )
        t_band = ee.Image.constant(t_yr).toFloat().rename("t_yr")
        return (
            ee.Image.cat([t_band, vv.toFloat().rename("vv"), vh.toFloat().rename("vh")])
            .updateMask(valid)
            .copyProperties(img, ["system:time_start"])
        )

    s1_clean = s1_col.map(prep_s1)

    # Linear temporal rate of VV backscatter (dB/yr) and seasonal high-vs-low water VV delta
    vv_trend = (
        s1_clean.select(["t_yr", "vv"])
        .reduce(ee.Reducer.linearFit())
        .select("scale")
        .rename("vv_rate_db_yr")
    )
    vv_abs_rate = vv_trend.abs().rename("vv_abs_rate_db_yr")

    s1_winter_vv = (
        s1_clean.filter(ee.Filter.calendarRange(11, 1, "month"))
        .select("vv")
        .mean()
        .rename("vv_winter_db")
    )
    s1_summer_vv = (
        s1_clean.filter(ee.Filter.calendarRange(6, 8, "month"))
        .select("vv")
        .mean()
        .rename("vv_summer_db")
    )
    # Seasonal SAR backscatter response (winter 175m impoundment minus summer 145m drawdown)
    vv_seasonal_delta = s1_winter_vv.subtract(s1_summer_vv).rename(
        "vv_winter_minus_summer_db"
    )

    # Mask out permanent summer river channel on landslide slope buffers
    subaerial_mask = summer_water.Not()
    bare_disturbed = (
        s2_all_median.select("ndvi").lt(0.35).multiply(100.0).rename("bare_pct")
    )
    ndvi_seasonal_delta = (
        s2_summer.select("ndvi")
        .subtract(s2_winter.select("ndvi"))
        .rename("ndvi_summer_minus_winter")
    )

    slope_stack_mean = ee.Image.cat(
        [
            nasadem.rename("elev_m"),
            slope_deg,
            vv_trend,
            vv_seasonal_delta,
            s2_all_median.select("ndvi").rename("ndvi_median"),
            ndvi_seasonal_delta,
            bare_disturbed,
        ]
    ).updateMask(subaerial_mask)

    mean_fc = slope_stack_mean.reduceRegions(
        collection=landslide_fc,
        reducer=ee.Reducer.mean(),
        scale=20,
    )
    max_fc = (
        vv_abs_rate.updateMask(subaerial_mask)
        .reduceRegions(
            collection=landslide_fc,
            reducer=ee.Reducer.max(),
            scale=20,
        )
    )

    mean_info = mean_fc.getInfo()["features"]
    max_info = max_fc.getInfo()["features"]

    site_means = {f["properties"]["site"]: f["properties"] for f in mean_info}
    site_max = {f["properties"]["site"]: f["properties"] for f in max_info}

    winter_km2 = float(corridor_water_stats.get("winter_water_km2") or 0.0)
    summer_km2 = float(corridor_water_stats.get("summer_water_km2") or 0.0)
    fluct_km2 = float(corridor_water_stats.get("fluctuation_km2") or 0.0)
    elev_p10 = float(fluctuation_elev_stats.get("elevation_p10") or 0.0)
    elev_p90 = float(fluctuation_elev_stats.get("elevation_p90") or 0.0)
    elev_cycle_m = elev_p90 - elev_p10

    results = [
        ("s1_iw_scene_count_2017_2023", s1_count, "count"),
        ("s2_scene_count_2017_2023", s2_count, "count"),
        ("corridor_winter_impoundment_water_area", round(winter_km2, 3), "km^2"),
        ("corridor_summer_drawdown_water_area", round(summer_km2, 3), "km^2"),
        ("corridor_hydro_fluctuation_zone_area", round(fluct_km2, 3), "km^2"),
        ("corridor_fluctuation_zone_p10_elevation", round(elev_p10, 2), "m"),
        ("corridor_fluctuation_zone_p90_elevation", round(elev_p90, 2), "m"),
        ("corridor_observable_water_level_cycling_range", round(elev_cycle_m, 2), "m"),
    ]

    for site, _, _ in landslide_specs:
        m_props = site_means.get(site, {})
        x_props = site_max.get(site, {})
        if m_props.get("slope_deg") is None or x_props.get("max") is None:
            raise ValueError(f"Missing reduced metrics for landslide site: {site}")
        results.extend(
            [
                (f"{site}_mean_slope", round(float(m_props["slope_deg"]), 2), "deg"),
                (f"{site}_mean_elevation", round(float(m_props["elev_m"]), 1), "m"),
                (
                    f"{site}_max_s1_vv_backscatter_rate",
                    round(float(x_props["max"]), 4),
                    "dB/yr",
                ),
                (
                    f"{site}_seasonal_s1_vv_impoundment_minus_drawdown",
                    round(float(m_props["vv_winter_minus_summer_db"]), 3),
                    "dB",
                ),
                (
                    f"{site}_bare_disturbed_slope_fraction",
                    round(float(m_props["bare_pct"]), 2),
                    "percentage",
                ),
            ]
        )

    xml_blocks = []
    for var_name, val, units in results:
        xml_blocks.append(
            f"<RESULT>\n"
            f"  <VARIABLE_NAME>{var_name}</VARIABLE_NAME>\n"
            f"  <VALUE>{val}</VALUE>\n"
            f"  <UNITS>{units}</UNITS>\n"
            f"</RESULT>"
        )
    result_xml = "\n".join(xml_blocks)

    m = geemap.Map()
    m.centerObject(corridor_aoi, 11)
    m.addLayer(nasadem.clip(corridor_aoi), {"min": 80, "max": 1200}, "NASADEM Elevation (m)")
    m.addLayer(
        fluctuation_zone.selfMask().clip(corridor_aoi),
        {"palette": ["00ffff"]},
        "Seasonal Reservoir Hydro-Fluctuation Zone (145-175m)",
    )
    m.addLayer(
        vv_seasonal_delta.clip(corridor_aoi),
        {"min": -2.0, "max": 2.0, "palette": ["blue", "white", "red"]},
        "S1 VV Winter Impoundment minus Summer Drawdown (dB)",
    )
    m.addLayer(landslide_fc, {"color": "yellow"}, "Four Landslide Zones")

    return result_xml, m
