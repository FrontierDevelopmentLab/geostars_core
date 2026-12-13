import ee
import geemap


def _prep_lt05(img: ee.Image) -> ee.Image:
    """Mask clouds/shadows/snow and compute scaled NDVI for Landsat 5 Collection 2 L2."""
    qa = img.select("QA_PIXEL")
    clear = (
        qa.bitwiseAnd(1 << 1).eq(0)
        .And(qa.bitwiseAnd(1 << 3).eq(0))
        .And(qa.bitwiseAnd(1 << 4).eq(0))
        .And(qa.bitwiseAnd(1 << 5).eq(0))
    )
    sr = img.select(["SR_B3", "SR_B4", "SR_B5"]).multiply(0.0000275).add(-0.2)
    ndvi = sr.normalizedDifference(["SR_B4", "SR_B3"]).rename("NDVI")
    return ndvi.updateMask(clear)


def gee_main(
    dndvi_scar_threshold: float = -0.08,
    fan_max_elev_m: float = 900.0,
) -> tuple[str, geemap.Map]:
    """Analyze the May 2008 Villar Pellice mass-movement trigger, geomorphological footprint, and infrastructure intersection."""
    catchment_aoi = ee.Geometry.Rectangle([7.115, 44.795, 7.185, 44.845])
    fan_runout_aoi = ee.Geometry.Rectangle([7.130, 44.797, 7.175, 44.813])

    # 1. Meteorological trigger: May 2008 ERA5-Land daily precipitation, late-May storm peak, snowmelt & soil moisture
    era5_may2008 = ee.ImageCollection("ECMWF/ERA5_LAND/DAILY_AGGR").filterDate(
        "2008-05-01", "2008-06-01"
    )
    may_precip_mm = (
        era5_may2008.select("total_precipitation_sum").sum().multiply(1000.0).rename("may_precip_mm")
    )
    storm_26_30_mm = (
        era5_may2008.filterDate("2008-05-26", "2008-05-31")
        .select("total_precipitation_sum")
        .sum()
        .multiply(1000.0)
        .rename("storm_precip_mm")
    )
    peak_day_mm = (
        era5_may2008.filterDate("2008-05-26", "2008-05-31")
        .select("total_precipitation_sum")
        .max()
        .multiply(1000.0)
        .rename("peak_daily_precip_mm")
    )
    may_snowmelt_mm = (
        era5_may2008.select("snowmelt_sum").sum().multiply(1000.0).rename("may_snowmelt_mm")
    )
    storm_soil_water = (
        era5_may2008.filterDate("2008-05-28", "2008-05-31")
        .select("volumetric_soil_water_layer_1")
        .mean()
        .rename("soil_moisture_m3m3")
    )

    meteo_stats = ee.Image.cat(
        [may_precip_mm, storm_26_30_mm, peak_day_mm, may_snowmelt_mm, storm_soil_water]
    ).reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=catchment_aoi,
        scale=9000,
        maxPixels=1e8,
        bestEffort=True,
    )

    # 2. Geomorphological footprint: NASADEM elevation/slope + Landsat 5 pre/post May 2008 vegetation scar
    dem = ee.Image("NASA/NASADEM_HGT/001").select("elevation")
    slope = ee.Terrain.slope(dem).rename("slope_deg")

    lt05 = ee.ImageCollection("LANDSAT/LT05/C02/T1_L2").filterBounds(catchment_aoi)
    pre_col = (
        lt05.filterDate("2006-06-01", "2007-09-30")
        .filter(ee.Filter.calendarRange(6, 9, "month"))
        .map(_prep_lt05)
    )
    post_col = (
        lt05.filterDate("2008-06-01", "2009-09-30")
        .filter(ee.Filter.calendarRange(6, 9, "month"))
        .map(_prep_lt05)
    )

    pre_med = pre_col.median()
    post_med = post_col.median()
    dndvi = post_med.subtract(pre_med).rename("dNDVI")
    scar_mask = dndvi.lt(dndvi_scar_threshold).And(pre_med.gt(0.25))

    scar_area_stats = (
        ee.Image.pixelArea()
        .updateMask(scar_mask)
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=catchment_aoi,
            scale=30,
            maxPixels=1e8,
            bestEffort=True,
        )
    )
    terrain_stats = (
        ee.Image.cat([dem, slope])
        .updateMask(scar_mask)
        .reduceRegion(
            reducer=ee.Reducer.mean().combine(ee.Reducer.minMax(), sharedInputs=True),
            geometry=catchment_aoi,
            scale=30,
            maxPixels=1e8,
            bestEffort=True,
        )
    )

    # 3. Intersection with human infrastructure on the alluvial fan / runout zone (GHSL 2005-2010 built-up surface)
    ghsl_col = (
        ee.ImageCollection("JRC/GHSL/P2023A/GHS_BUILT_S")
        .filterDate("2005-01-01", "2011-01-01")
        .select("built_surface")
    )
    built_surface = ghsl_col.mosaic()

    fan_zone_mask = dem.lte(fan_max_elev_m)
    disturbed_fan_proximity = scar_mask.And(fan_zone_mask).focalMax(radius=90, units="meters")

    intersected_built_stats = built_surface.updateMask(disturbed_fan_proximity).reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=fan_runout_aoi,
        scale=100,
        maxPixels=1e8,
        bestEffort=True,
    )
    fan_built_stats = built_surface.updateMask(fan_zone_mask).reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=fan_runout_aoi,
        scale=100,
        maxPixels=1e8,
        bestEffort=True,
    )

    # Single consolidated getInfo() call to minimize GEE concurrency usage
    summary = ee.Dictionary(
        {
            "era5_count": era5_may2008.size(),
            "pre_count": pre_col.size(),
            "post_count": post_col.size(),
            "ghsl_count": ghsl_col.size(),
            "may_precip_mm": meteo_stats.get("may_precip_mm"),
            "storm_precip_mm": meteo_stats.get("storm_precip_mm"),
            "peak_daily_precip_mm": meteo_stats.get("peak_daily_precip_mm"),
            "may_snowmelt_mm": meteo_stats.get("may_snowmelt_mm"),
            "soil_moisture_m3m3": meteo_stats.get("soil_moisture_m3m3"),
            "scar_area_m2": scar_area_stats.get("area"),
            "elev_min": terrain_stats.get("elevation_min"),
            "elev_max": terrain_stats.get("elevation_max"),
            "slope_mean": terrain_stats.get("slope_deg_mean"),
            "intersected_built_m2": intersected_built_stats.get("built_surface"),
            "total_fan_built_m2": fan_built_stats.get("built_surface"),
        }
    ).getInfo()

    if int(summary.get("era5_count") or 0) == 0:
        raise ValueError("No ERA5-Land daily records found for May 2008.")
    if int(summary.get("pre_count") or 0) == 0 or int(summary.get("post_count") or 0) == 0:
        raise ValueError("Insufficient pre/post May 2008 Landsat 5 imagery over Villar Pellice.")
    if int(summary.get("ghsl_count") or 0) == 0:
        raise ValueError("No GHSL built_surface epoch found for 2005-2010.")

    may_rain = float(summary.get("may_precip_mm") or 0.0)
    storm_rain = float(summary.get("storm_precip_mm") or 0.0)
    peak_day_rain = float(summary.get("peak_daily_precip_mm") or 0.0)
    snowmelt = float(summary.get("may_snowmelt_mm") or 0.0)
    soil_moist = float(summary.get("soil_moisture_m3m3") or 0.0)

    scar_area_ha = float(summary.get("scar_area_m2") or 0.0) / 10000.0
    elev_min = float(summary.get("elev_min") or 0.0)
    elev_max = float(summary.get("elev_max") or 0.0)
    elev_relief = max(0.0, elev_max - elev_min)
    mean_slope = float(summary.get("slope_mean") or 0.0)

    intersected_built_m2 = float(summary.get("intersected_built_m2") or 0.0)
    total_fan_built_m2 = float(summary.get("total_fan_built_m2") or 0.0)
    intersects_flag = 1 if intersected_built_m2 > 0.0 else 0

    result_xml = (
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>late_may_2008_storm_precipitation</VARIABLE_NAME>\n"
        f"  <VALUE>{storm_rain:.1f}</VALUE>\n"
        f"  <UNITS>mm</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>may_2008_cumulative_precipitation</VARIABLE_NAME>\n"
        f"  <VALUE>{may_rain:.1f}</VALUE>\n"
        f"  <UNITS>mm</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>peak_daily_precipitation_may_2008</VARIABLE_NAME>\n"
        f"  <VALUE>{peak_day_rain:.1f}</VALUE>\n"
        f"  <UNITS>mm/day</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>may_2008_snowmelt_equivalent</VARIABLE_NAME>\n"
        f"  <VALUE>{snowmelt:.1f}</VALUE>\n"
        f"  <UNITS>mm</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>top_layer_soil_moisture_during_storm</VARIABLE_NAME>\n"
        f"  <VALUE>{soil_moist:.3f}</VALUE>\n"
        f"  <UNITS>m^3/m^3</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>optical_mass_movement_scar_area</VARIABLE_NAME>\n"
        f"  <VALUE>{scar_area_ha:.2f}</VALUE>\n"
        f"  <UNITS>ha</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>scar_elevation_relief</VARIABLE_NAME>\n"
        f"  <VALUE>{elev_relief:.1f}</VALUE>\n"
        f"  <UNITS>m</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>mean_scar_slope</VARIABLE_NAME>\n"
        f"  <VALUE>{mean_slope:.1f}</VALUE>\n"
        f"  <UNITS>degrees</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>intersected_built_up_surface_in_runout_corridor</VARIABLE_NAME>\n"
        f"  <VALUE>{intersected_built_m2:.1f}</VALUE>\n"
        f"  <UNITS>m^2</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>total_alluvial_fan_built_up_surface</VARIABLE_NAME>\n"
        f"  <VALUE>{total_fan_built_m2:.1f}</VALUE>\n"
        f"  <UNITS>m^2</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>debris_flow_intersects_human_infrastructure</VARIABLE_NAME>\n"
        f"  <VALUE>{intersects_flag}</VALUE>\n"
        f"  <UNITS>boolean_flag</UNITS>\n"
        f"</RESULT>"
    )

    m = geemap.Map(center=[44.815, 7.150], zoom=13)
    return result_xml, m
