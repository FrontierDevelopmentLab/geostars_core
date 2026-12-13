import ee
import geemap


def gee_main(
    susceptible_slope_min_deg: float = 10.0,
    susceptible_slope_max_deg: float = 32.0,
    max_podhale_elev_m: float = 1180.0,
) -> tuple[str, geemap.Map]:
    """Quantify 2016 Podhale region topographic characteristics and landslide susceptibility factors."""
    # Podhale region (Obnizenie Orawsko-Podhalanskie: Central Basin + Southern Wing foothills)
    podhale_bbox = ee.Geometry.Rectangle([19.78, 49.29, 20.30, 49.49])
    central_basin_bbox = ee.Geometry.Rectangle([19.80, 49.40, 20.25, 49.485])
    southern_wing_bbox = ee.Geometry.Rectangle([19.80, 49.29, 20.28, 49.39])

    # 1. Copernicus 30m DEM projected to metric UTM Zone 34N (EPSG:32634) for accurate slope/aspect
    dem_col = ee.ImageCollection("COPERNICUS/DEM/GLO30_2024_1").filterBounds(podhale_bbox)
    if dem_col.size().getInfo() == 0:
        raise ValueError("No Copernicus GLO-30 DEM tiles found over the Podhale region.")

    dem_raw = dem_col.select("DEM").mosaic().setDefaultProjection("EPSG:32634", None, 30)
    # Exclude high Tatra alpine massif (>1180 m) along the southern boundary to isolate Podhale flysch basin/foothills
    podhale_mask = dem_raw.lte(max_podhale_elev_m)
    dem = dem_raw.updateMask(podhale_mask)

    slope = ee.Terrain.slope(dem_raw).updateMask(podhale_mask).rename("slope")
    aspect = ee.Terrain.aspect(dem_raw).updateMask(podhale_mask).rename("aspect")

    # Valley incision / concavity proxy: Topographic Position Index (300 m neighborhood)
    tpi = dem_raw.subtract(dem_raw.focal_mean(300, "circle", "meters")).updateMask(podhale_mask).rename("tpi")

    # Aspect classes on inclined terrain (slope >= 2 deg to avoid noisy aspect on dead-flat floodplains)
    inclined_mask = slope.gte(2.0)
    # Strict North-facing quadrant (315 to 45 deg, i.e. NW-N-NE octants centered on North)
    north_quadrant = aspect.gte(315.0).Or(aspect.lte(45.0))
    north_quadrant_inclined = north_quadrant.And(inclined_mask)
    # Broad Northern-hemisphere aspect (270 to 90 deg, dipping northward in the Podhale synclinorium)
    north_hemisphere_inclined = aspect.gte(270.0).Or(aspect.lte(90.0)).And(inclined_mask)

    # 2. CORINE Land Cover (2012/2018 epoch bracketing 2016)
    clc_col = ee.ImageCollection("COPERNICUS/CORINE/V20/100m").filterDate("2011-01-01", "2019-01-01")
    if clc_col.size().getInfo() == 0:
        raise ValueError("No CORINE Land Cover images found for 2012-2018.")
    clc = clc_col.sort("system:time_start", False).first().select("landcover").updateMask(podhale_mask)
    is_forest = clc.gte(311).And(clc.lte(313))
    is_agri_pasture = clc.gte(211).And(clc.lte(244))

    # 3. 2016 Growing-Season Landsat 8 C2 L2 Surface Reflectance (cloud/shadow masked, scaled)
    def prep_l8(img: ee.Image) -> ee.Image:
        qa = img.select("QA_PIXEL")
        clear = qa.bitwiseAnd((1 << 1) | (1 << 2) | (1 << 3) | (1 << 4) | (1 << 5)).eq(0)
        sr = img.select(["SR_B4", "SR_B5", "SR_B6"]).multiply(0.0000275).add(-0.2)
        ndvi = sr.normalizedDifference(["SR_B5", "SR_B4"]).rename("ndvi")
        ndmi = sr.normalizedDifference(["SR_B5", "SR_B6"]).rename("ndmi")
        return ee.Image.cat([ndvi, ndmi]).updateMask(clear)

    l8_col = (
        ee.ImageCollection("LANDSAT/LC08/C02/T1_L2")
        .filterBounds(podhale_bbox)
        .filterDate("2016-05-01", "2016-10-31")
        .map(prep_l8)
    )
    if l8_col.size().getInfo() == 0:
        raise ValueError("No 2016 Landsat 8 imagery found over Podhale.")
    l8_2016 = l8_col.median().updateMask(podhale_mask)

    # 4. 2016 Annual Precipitation from ERA5-Land Monthly Aggregated (m -> mm)
    era5_2016 = (
        ee.ImageCollection("ECMWF/ERA5_LAND/MONTHLY_AGGR")
        .filterBounds(podhale_bbox)
        .filterDate("2016-01-01", "2017-01-01")
        .select("total_precipitation_sum")
    )
    if era5_2016.size().getInfo() == 0:
        raise ValueError("No 2016 ERA5-Land monthly precipitation data found.")
    precip_2016_mm = era5_2016.sum().multiply(1000.0).updateMask(podhale_mask).rename("precip_mm")

    # 5. Multi-factor EO Landslide-Susceptible Footprint Proxy in Podhale Flysch:
    # Moderate-to-steep flysch hillslopes (10-32 deg) combined with non-forested pasture/agricultural cover
    # OR incised stream-bank concavities (TPI < -3 m) with northern moisture-retaining exposure
    susceptible_slope = slope.gte(susceptible_slope_min_deg).And(slope.lte(susceptible_slope_max_deg))
    eo_landslide_susceptible = susceptible_slope.And(
        is_agri_pasture.Or(tpi.lt(-3.0).And(north_hemisphere_inclined))
    )

    pixel_area_km2 = ee.Image.pixelArea().divide(1e6).updateMask(podhale_mask)
    area_stack = ee.Image.cat([
        pixel_area_km2.rename("total_area_km2"),
        pixel_area_km2.updateMask(north_quadrant_inclined).rename("north_quad_inclined_km2"),
        pixel_area_km2.updateMask(north_quadrant).rename("north_quad_all_km2"),
        pixel_area_km2.updateMask(north_hemisphere_inclined).rename("north_hemi_inclined_km2"),
        pixel_area_km2.updateMask(eo_landslide_susceptible).rename("eo_susceptible_km2"),
        pixel_area_km2.updateMask(is_forest).rename("forest_area_km2"),
        pixel_area_km2.updateMask(is_agri_pasture).rename("agri_pasture_area_km2"),
    ])

    area_stats = area_stack.reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=podhale_bbox,
        crs="EPSG:32634",
        scale=30,
        maxPixels=1e10,
        bestEffort=True,
    ).getInfo()

    slope_reducer = ee.Reducer.mean().combine(
        reducer2=ee.Reducer.percentile([10, 25, 50, 75, 90]),
        sharedInputs=True,
    )

    central_stats = slope.reduceRegion(
        reducer=slope_reducer,
        geometry=central_basin_bbox,
        crs="EPSG:32634",
        scale=30,
        maxPixels=1e10,
        bestEffort=True,
    ).getInfo()

    southern_stats = ee.Image.cat([slope, dem.rename("elev")]).reduceRegion(
        reducer=slope_reducer,
        geometry=southern_wing_bbox,
        crs="EPSG:32634",
        scale=30,
        maxPixels=1e10,
        bestEffort=True,
    ).getInfo()

    env_stats = ee.Image.cat([
        dem.rename("elev"),
        slope,
        l8_2016.select(["ndvi", "ndmi"]),
        precip_2016_mm,
    ]).reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=podhale_bbox,
        crs="EPSG:32634",
        scale=30,
        maxPixels=1e10,
        bestEffort=True,
    ).getInfo()

    if area_stats.get("total_area_km2") is None or central_stats.get("slope_mean") is None:
        raise ValueError("Reduction returned None for Podhale topographic metrics.")

    total_area = float(area_stats["total_area_km2"])
    n_quad_inc = float(area_stats["north_quad_inclined_km2"])
    n_quad_all = float(area_stats["north_quad_all_km2"])
    n_hemi_inc = float(area_stats["north_hemi_inclined_km2"])
    eo_susc_km2 = float(area_stats["eo_susceptible_km2"])
    eo_susc_pct = 100.0 * eo_susc_km2 / total_area
    n_quad_pct = 100.0 * n_quad_all / total_area
    agri_pct = 100.0 * float(area_stats["agri_pasture_area_km2"]) / total_area
    forest_pct = 100.0 * float(area_stats["forest_area_km2"]) / total_area

    cb_mean = float(central_stats["slope_mean"])
    cb_p10 = float(central_stats["slope_p10"])
    cb_p50 = float(central_stats["slope_p50"])
    cb_p90 = float(central_stats["slope_p90"])

    sw_mean = float(southern_stats["slope_mean"])
    sw_p10 = float(southern_stats["slope_p10"])
    sw_p50 = float(southern_stats["slope_p50"])
    sw_p90 = float(southern_stats["slope_p90"])

    mean_precip_2016 = float(env_stats["precip_mm"])
    mean_ndvi_2016 = float(env_stats["ndvi"])
    mean_ndmi_2016 = float(env_stats["ndmi"])

    results = [
        ("podhale_region_area", round(total_area, 2), "km^2"),
        ("eo_landslide_susceptible_footprint_area", round(eo_susc_km2, 2), "km^2"),
        ("eo_landslide_susceptible_footprint_share", round(eo_susc_pct, 2), "percentage"),
        ("north_facing_quadrant_area_all", round(n_quad_all, 2), "km^2"),
        ("north_facing_quadrant_area_inclined", round(n_quad_inc, 2), "km^2"),
        ("north_facing_quadrant_share", round(n_quad_pct, 2), "percentage"),
        ("north_dipping_hemisphere_inclined_area", round(n_hemi_inc, 2), "km^2"),
        ("central_basin_mean_slope", round(cb_mean, 2), "degrees"),
        ("central_basin_slope_p10", round(cb_p10, 2), "degrees"),
        ("central_basin_slope_median", round(cb_p50, 2), "degrees"),
        ("central_basin_slope_p90", round(cb_p90, 2), "degrees"),
        ("southern_wing_mean_slope", round(sw_mean, 2), "degrees"),
        ("southern_wing_slope_p10", round(sw_p10, 2), "degrees"),
        ("southern_wing_slope_median", round(sw_p50, 2), "degrees"),
        ("southern_wing_slope_p90", round(sw_p90, 2), "degrees"),
        ("podhale_agricultural_pasture_share", round(agri_pct, 2), "percentage"),
        ("podhale_forest_cover_share", round(forest_pct, 2), "percentage"),
        ("podhale_2016_annual_precipitation", round(mean_precip_2016, 1), "mm"),
        ("podhale_2016_growing_season_ndvi", round(mean_ndvi_2016, 4), "dimensionless"),
        ("podhale_2016_growing_season_ndmi", round(mean_ndmi_2016, 4), "dimensionless"),
    ]

    result_xml = "\n".join(
        f"<RESULT>\n  <VARIABLE_NAME>{name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        for name, val, units in results
    )

    m = geemap.Map(center=[49.39, 20.04], zoom=11)
    m.addLayer(dem, {"min": 520, "max": 1150, "palette": ["2b83ba", "abdda4", "ffffbf", "fdae61", "d7191c"]}, "Podhale DEM (m)")
    m.addLayer(slope, {"min": 0, "max": 25, "palette": ["ffffcc", "fd8d3c", "bd0026"]}, "Slope (deg)")
    m.addLayer(eo_landslide_susceptible.selfMask(), {"palette": ["ff00ff"]}, "EO Landslide-Susceptible Hillslopes")
    m.addLayer(central_basin_bbox, {"color": "00ffff"}, "Central Basin AOI", False)
    m.addLayer(southern_wing_bbox, {"color": "ffaa00"}, "Southern Wing AOI", False)

    return result_xml, m
