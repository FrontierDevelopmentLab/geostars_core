import ee
import geemap


def gee_main(
    dnbr_threshold: float = 0.10,
    buffer_m: float = 1200.0,
) -> tuple[str, geemap.Map]:
    """Quantify geophysical and ecological parameters of the August 2011 Evros wildfire."""
    # Southern-central Evros wildfire zone (Lefkimi - Dadia - Provatonas, Greece)
    evros_aoi = ee.Geometry.Rectangle([25.98, 40.93, 26.25, 41.12])

    # 1. MODIS MCD64A1 500m monthly burned area for August 2011 (DOY 213..246)
    mcd64 = (
        ee.ImageCollection("MODIS/061/MCD64A1")
        .filterBounds(evros_aoi)
        .filterDate("2011-08-01", "2011-09-15")
        .select("BurnDate")
    )
    burn_doy = mcd64.max().clip(evros_aoi)
    aug_burn_mask = burn_doy.gte(213).And(burn_doy.lte(246))
    burn_doy_masked = burn_doy.updateMask(aug_burn_mask)

    modis_doy_stats = burn_doy_masked.reduceRegion(
        reducer=ee.Reducer.minMax(),
        geometry=evros_aoi,
        scale=500,
        maxPixels=1e8,
    )
    pixel_ha = ee.Image.pixelArea().divide(1e4)
    modis_area_ha_expr = (
        pixel_ha.updateMask(aug_burn_mask)
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=evros_aoi,
            scale=500,
            maxPixels=1e8,
        )
        .get("area")
    )

    # 2. Terra (MOD14A1) + Aqua (MYD14A1) daily 1 km thermal anomalies (FireMask >= 7)
    thermal_col = (
        ee.ImageCollection("MODIS/061/MOD14A1")
        .filterBounds(evros_aoi)
        .filterDate("2011-08-20", "2011-09-03")
        .select("FireMask")
        .merge(
            ee.ImageCollection("MODIS/061/MYD14A1")
            .filterBounds(evros_aoi)
            .filterDate("2011-08-20", "2011-09-03")
            .select("FireMask")
        )
    )

    def check_daily_thermal(img: ee.Image) -> ee.Feature:
        cnt = (
            img.select("FireMask")
            .gte(7)
            .selfMask()
            .reduceRegion(
                reducer=ee.Reducer.count(),
                geometry=evros_aoi,
                scale=1000,
                maxPixels=1e8,
            )
            .get("FireMask")
        )
        return ee.Feature(
            None,
            {
                "doy": img.date().getRelative("day", "year").add(1),
                "hot_pixels": ee.Algorithms.If(cnt, cnt, 0),
            },
        )

    active_fc = ee.FeatureCollection(thermal_col.map(check_daily_thermal)).filter(
        ee.Filter.gt("hot_pixels", 0)
    )

    # 3. High-resolution 30 m burned scar mapping via Landsat 5 TM Collection 2 Level 2
    def prep_lt05(img: ee.Image) -> ee.Image:
        qa = img.select("QA_PIXEL")
        radsat = img.select("QA_RADSAT")
        clear = (
            qa.bitwiseAnd(1 << 1).eq(0)
            .And(qa.bitwiseAnd(1 << 3).eq(0))
            .And(qa.bitwiseAnd(1 << 4).eq(0))
            .And(qa.bitwiseAnd(1 << 5).eq(0))
            .And(qa.bitwiseAnd(1 << 7).eq(0))
            .And(radsat.eq(0))
        )
        sr = img.select(["SR_B3", "SR_B4", "SR_B7"]).multiply(0.0000275).add(-0.2)
        valid = sr.select("SR_B4").gt(0).And(sr.select("SR_B7").gt(0)).And(sr.select("SR_B4").lt(1))
        sr = sr.updateMask(clear.And(valid))
        nbr = sr.normalizedDifference(["SR_B4", "SR_B7"]).rename("NBR")
        ndvi = sr.normalizedDifference(["SR_B4", "SR_B3"]).rename("NDVI")
        return nbr.addBands(ndvi).copyProperties(img, ["system:time_start"])

    pre_comp = (
        ee.ImageCollection("LANDSAT/LT05/C02/T1_L2")
        .filterBounds(evros_aoi)
        .filterDate("2011-07-01", "2011-08-23")
        .map(prep_lt05)
        .median()
    )
    post_comp = (
        ee.ImageCollection("LANDSAT/LT05/C02/T1_L2")
        .filterBounds(evros_aoi)
        .filterDate("2011-08-27", "2011-10-31")
        .map(prep_lt05)
        .median()
    )
    dnbr = pre_comp.select("NBR").subtract(post_comp.select("NBR")).rename("dNBR")

    # Raster morphological buffer around MODIS burned pixels avoids expensive vectorization
    scar_proximity = aug_burn_mask.focalMax(radius=buffer_m, units="meters")
    burn_30m_mask = (
        dnbr.gte(dnbr_threshold)
        .And(post_comp.select("NBR").lt(0.32))
        .And(pre_comp.select("NDVI").gt(0.15))
        .And(scar_proximity.eq(1))
    )

    burned_area_expr = (
        pixel_ha.updateMask(burn_30m_mask)
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=evros_aoi,
            scale=30,
            maxPixels=1e9,
            bestEffort=True,
        )
        .get("area")
    )
    mod_high_expr = (
        pixel_ha.updateMask(burn_30m_mask.And(dnbr.gte(0.27)))
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=evros_aoi,
            scale=30,
            maxPixels=1e9,
            bestEffort=True,
        )
        .get("area")
    )
    lonlat_expr = (
        ee.Image.pixelLonLat()
        .updateMask(burn_30m_mask)
        .reduceRegion(
            reducer=ee.Reducer.mean().combine(ee.Reducer.minMax(), sharedInputs=True),
            geometry=evros_aoi,
            scale=30,
            maxPixels=1e9,
            bestEffort=True,
        )
    )

    # 4. Elevation range inside 30 m burned scar from NASA SRTM 30m (USGS/SRTMGL1_003)
    elev_expr = (
        ee.Image("USGS/SRTMGL1_003")
        .select("elevation")
        .updateMask(burn_30m_mask)
        .reduceRegion(
            reducer=ee.Reducer.minMax().combine(ee.Reducer.mean(), sharedInputs=True),
            geometry=evros_aoi,
            scale=30,
            maxPixels=1e9,
            bestEffort=True,
        )
    )

    # 5. Pre-fire vegetation composition from CORINE Land Cover 2006 (COPERNICUS/CORINE/V20/100m)
    corine_2006 = (
        ee.ImageCollection("COPERNICUS/CORINE/V20/100m")
        .filterDate("2005-01-01", "2008-01-01")
        .first()
        .select("landcover")
    )
    clc_expr = (
        pixel_ha.addBands(corine_2006)
        .updateMask(burn_30m_mask)
        .reduceRegion(
            reducer=ee.Reducer.sum().group(groupField=1, groupName="clc_code"),
            geometry=evros_aoi,
            scale=30,
            maxPixels=1e9,
            bestEffort=True,
        )
        .get("groups")
    )

    # 6. Short-term post-fire NDVI recovery context from MODIS MOD13Q1 (250m, scale 0.0001)
    def prep_mod13(img: ee.Image) -> ee.Image:
        return (
            img.select("NDVI")
            .multiply(0.0001)
            .updateMask(img.select("SummaryQA").lte(1))
            .copyProperties(img, ["system:time_start"])
        )

    mod13 = ee.ImageCollection("MODIS/061/MOD13Q1").filterBounds(evros_aoi).map(prep_mod13)
    ndvi_expr = (
        mod13.filterDate("2011-07-01", "2011-08-23").mean().rename("ndvi_pre")
        .addBands(mod13.filterDate("2011-09-05", "2011-10-31").mean().rename("ndvi_post"))
        .addBands(mod13.filterDate("2012-07-01", "2012-08-24").mean().rename("ndvi_1yr"))
        .updateMask(burn_30m_mask)
        .reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=evros_aoi,
            scale=250,
            maxPixels=1e8,
        )
    )

    # Single unified server-side getInfo() call
    out = ee.Dictionary(
        {
            "modis_doy": modis_doy_stats,
            "modis_area_ha": modis_area_ha_expr,
            "active_doys": active_fc.aggregate_array("doy"),
            "burned_area_ha": burned_area_expr,
            "mod_high_ha": mod_high_expr,
            "coords": lonlat_expr,
            "elev": elev_expr,
            "clc_groups": clc_expr,
            "ndvi": ndvi_expr,
        }
    ).getInfo()

    if out["burned_area_ha"] is None or float(out["burned_area_ha"]) <= 0:
        raise ValueError("Computed 30m burned area is empty.")

    modis_min_doy = int(out["modis_doy"]["BurnDate_min"])
    modis_max_doy = int(out["modis_doy"]["BurnDate_max"])
    modis_area_ha = float(out["modis_area_ha"])
    active_doys = sorted(set(int(d) for d in out["active_doys"]))

    if len(active_doys) > 0:
        start_doy = min(min(active_doys), modis_min_doy)
        end_doy = max(max(active_doys), modis_max_doy)
        active_detection_days = len(active_doys)
    else:
        start_doy = modis_min_doy
        end_doy = modis_max_doy
        active_detection_days = end_doy - start_doy + 1
    duration_days = end_doy - start_doy + 1

    burned_area_ha = float(out["burned_area_ha"])
    burned_area_km2 = burned_area_ha / 100.0
    mod_high_ha = float(out["mod_high_ha"])

    coord_stats = out["coords"]
    centroid_lon = float(coord_stats["longitude_mean"])
    centroid_lat = float(coord_stats["latitude_mean"])
    min_lon = float(coord_stats["longitude_min"])
    max_lon = float(coord_stats["longitude_max"])
    min_lat = float(coord_stats["latitude_min"])
    max_lat = float(coord_stats["latitude_max"])

    elev_stats = out["elev"]
    elev_min_m = float(elev_stats["elevation_min"])
    elev_max_m = float(elev_stats["elevation_max"])
    elev_mean_m = float(elev_stats["elevation_mean"])
    elev_range_m = elev_max_m - elev_min_m

    clc_areas = {int(g["clc_code"]): float(g["sum"]) for g in out["clc_groups"]}
    total_clc_ha = sum(clc_areas.values())
    if total_clc_ha <= 0:
        raise ValueError("No CORINE land cover pixels found inside burned scar.")

    broadleaved_pct = 100.0 * clc_areas.get(311, 0.0) / total_clc_ha
    coniferous_pct = 100.0 * clc_areas.get(312, 0.0) / total_clc_ha
    mixed_forest_pct = 100.0 * clc_areas.get(313, 0.0) / total_clc_ha
    total_forest_pct = broadleaved_pct + coniferous_pct + mixed_forest_pct

    grassland_pct = 100.0 * clc_areas.get(321, 0.0) / total_clc_ha
    heathland_pct = 100.0 * clc_areas.get(322, 0.0) / total_clc_ha
    sclerophyllous_pct = 100.0 * clc_areas.get(323, 0.0) / total_clc_ha
    transitional_woodland_shrub_pct = 100.0 * clc_areas.get(324, 0.0) / total_clc_ha
    total_shrub_scrub_pct = (
        grassland_pct + heathland_pct + sclerophyllous_pct + transitional_woodland_shrub_pct
    )
    agri_pct = (
        100.0
        * sum(area for code, area in clc_areas.items() if 200 <= code < 300)
        / total_clc_ha
    )

    ndvi_stats = out["ndvi"]
    ndvi_pre_val = float(ndvi_stats["ndvi_pre"])
    ndvi_post_val = float(ndvi_stats["ndvi_post"])
    ndvi_1yr_val = float(ndvi_stats["ndvi_1yr"])

    results = [
        ("centroid_latitude", round(centroid_lat, 4), "degrees_north"),
        ("centroid_longitude", round(centroid_lon, 4), "degrees_east"),
        ("scar_min_latitude", round(min_lat, 4), "degrees_north"),
        ("scar_max_latitude", round(max_lat, 4), "degrees_north"),
        ("scar_min_longitude", round(min_lon, 4), "degrees_east"),
        ("scar_max_longitude", round(max_lon, 4), "degrees_east"),
        ("fire_start_doy_2011", start_doy, "day_of_year"),
        ("fire_end_doy_2011", end_doy, "day_of_year"),
        ("fire_duration", duration_days, "days"),
        ("active_thermal_detection_days", active_detection_days, "days"),
        ("total_burned_area_ha", round(burned_area_ha, 2), "ha"),
        ("total_burned_area_km2", round(burned_area_km2, 2), "km^2"),
        ("modis_mcd64a1_burned_area_ha", round(modis_area_ha, 2), "ha"),
        ("moderate_high_severity_burned_area_ha", round(mod_high_ha, 2), "ha"),
        ("elevation_min", round(elev_min_m, 1), "m"),
        ("elevation_max", round(elev_max_m, 1), "m"),
        ("elevation_mean", round(elev_mean_m, 1), "m"),
        ("elevation_range", round(elev_range_m, 1), "m"),
        ("prefire_total_forest_percentage", round(total_forest_pct, 2), "percentage"),
        ("prefire_coniferous_forest_percentage", round(coniferous_pct, 2), "percentage"),
        ("prefire_broadleaved_forest_percentage", round(broadleaved_pct, 2), "percentage"),
        ("prefire_mixed_forest_percentage", round(mixed_forest_pct, 2), "percentage"),
        ("prefire_shrub_and_scrub_percentage", round(total_shrub_scrub_pct, 2), "percentage"),
        ("prefire_transitional_woodland_shrub_percentage", round(transitional_woodland_shrub_pct, 2), "percentage"),
        ("prefire_sclerophyllous_vegetation_percentage", round(sclerophyllous_pct, 2), "percentage"),
        ("prefire_natural_grassland_percentage", round(grassland_pct, 2), "percentage"),
        ("prefire_agricultural_land_percentage", round(agri_pct, 2), "percentage"),
        ("prefire_summer_ndvi_2011", round(ndvi_pre_val, 4), "dimensionless"),
        ("postfire_autumn_ndvi_2011", round(ndvi_post_val, 4), "dimensionless"),
        ("postfire_1yr_summer_ndvi_2012", round(ndvi_1yr_val, 4), "dimensionless"),
    ]

    xml_blocks = []
    for var_name, val, units in results:
        xml_blocks.append(
            f"<RESULT>\n  <VARIABLE_NAME>{var_name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        )
    result_xml = "\n".join(xml_blocks)

    m = geemap.Map()
    m.setCenter(centroid_lon, centroid_lat, 11)
    m.addLayer(burn_30m_mask.selfMask(), {"palette": ["ff2200"]}, "30m Burned Scar")

    return result_xml, m
