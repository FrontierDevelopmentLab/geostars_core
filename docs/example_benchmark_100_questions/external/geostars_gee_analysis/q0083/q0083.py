import ee
import geemap


def gee_main(
    min_slope_deg: float = 6.5,
    max_ndvi_summer: float = 0.38,
) -> tuple[str, geemap.Map]:
    """Quantify La Verbena retrogressive landslide spatial extent and winter 2009-2010 precipitation anomaly in Arcos de la Frontera."""
    # La Verbena urban-bordering retrogressive marl/clay slope in Arcos de la Frontera (Cadiz, Andalusia, Spain)
    la_verbena_aoi = ee.Geometry.Polygon(
        [
            [
                [-5.8140, 36.7585],
                [-5.8062, 36.7585],
                [-5.8062, 36.7535],
                [-5.8140, 36.7535],
                [-5.8140, 36.7585],
            ]
        ]
    )
    precip_roi = la_verbena_aoi.centroid(1).buffer(2500)

    # 1. Geomorphometric & Spectral Delineation of Active Retrogressive Landslide Zone
    dem_col = (
        ee.ImageCollection("COPERNICUS/DEM/GLO30_2024_1")
        .filterBounds(la_verbena_aoi)
        .select("DEM")
    )
    dem_proj = dem_col.first().projection()
    dem = dem_col.mosaic().setDefaultProjection(dem_proj)
    slope = ee.Terrain.slope(dem)

    worldcover = ee.ImageCollection("ESA/WorldCover/v200").first().select("Map")
    # Built-up La Verbena neighborhood crest (class 50) and adjacent/downslope unbuilt clay-marl slope (grassland/sparse classes 30, 60)
    urban_proximity = worldcover.eq(50).focal_max(220, "circle", "meters")
    unbuilt_marl_slope = worldcover.eq(30).Or(worldcover.eq(60))

    # Dry-summer Sentinel-2 surface reflectance to isolate active sparsely vegetated/disturbed clay scarp and lobe
    def prep_s2(img: ee.Image) -> ee.Image:
        scl = img.select("SCL")
        clear = scl.neq(3).And(scl.neq(8)).And(scl.neq(9)).And(scl.neq(10))
        sr = img.select(["B4", "B8"]).multiply(0.0001)
        return sr.normalizedDifference(["B8", "B4"]).rename("ndvi").updateMask(clear)

    s2_summer_ndvi = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(la_verbena_aoi)
        .filterDate("2020-07-01", "2020-09-15")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 15))
        .map(prep_s2)
        .median()
    )

    # Active retrogressive landslide zone downslope of the La Verbena urban margin (elev 125-182 m, inclined marl slope, low summer NDVI)
    active_landslide_mask = (
        unbuilt_marl_slope
        .And(urban_proximity)
        .And(slope.gte(min_slope_deg))
        .And(dem.gte(125.0))
        .And(dem.lte(182.0))
        .And(s2_summer_ndvi.lte(max_ndvi_summer))
    )

    landslide_area_img = ee.Image.pixelArea().updateMask(active_landslide_mask).rename("landslide_area_m2")

    # 2. Winter 2009-2010 Precipitation Anomaly vs 1981-2010 Historical Average (CHIRPS Daily + ERA5-Land Monthly)
    chirps = ee.ImageCollection("UCSB-CHG/CHIRPS/DAILY").filterBounds(precip_roi).select("precipitation")
    # Meteorological winter DJF 2009-2010 (2009-12-01 to 2010-03-01)
    chirps_djf_0910 = chirps.filterDate("2009-12-01", "2010-03-01").sum().rename("chirps_djf_0910")
    # Wet season / hydrological winter-spring Oct 2009 - Mar 2010 (2009-10-01 to 2010-04-01)
    chirps_octmar_0910 = chirps.filterDate("2009-10-01", "2010-04-01").sum().rename("chirps_octmar_0910")
    # Historical 30-year baseline (1981-2010) DJF mean and annual mean
    chirps_hist_30y = chirps.filterDate("1981-01-01", "2011-01-01")
    chirps_djf_hist = (
        chirps_hist_30y.filter(
            ee.Filter.Or(
                ee.Filter.calendarRange(12, 12, "month"),
                ee.Filter.calendarRange(1, 2, "month"),
            )
        )
        .sum()
        .divide(30.0)
        .rename("chirps_djf_hist")
    )
    chirps_octmar_hist = (
        chirps_hist_30y.filter(
            ee.Filter.Or(
                ee.Filter.calendarRange(10, 12, "month"),
                ee.Filter.calendarRange(1, 3, "month"),
            )
        )
        .sum()
        .divide(30.0)
        .rename("chirps_octmar_hist")
    )
    chirps_ann_hist = chirps_hist_30y.sum().divide(30.0).rename("chirps_ann_hist")

    # ERA5-Land Monthly cross-check (meters -> * 1000 mm)
    era5 = ee.ImageCollection("ECMWF/ERA5_LAND/MONTHLY_AGGR").filterBounds(precip_roi).select("total_precipitation_sum")
    era5_djf_0910 = era5.filterDate("2009-12-01", "2010-03-01").sum().multiply(1000.0).rename("era5_djf_0910")
    era5_djf_hist = (
        era5.filterDate("1981-01-01", "2011-01-01")
        .filter(ee.Filter.Or(ee.Filter.eq("month", 12), ee.Filter.lte("month", 2)))
        .sum()
        .multiply(1000.0 / 30.0)
        .rename("era5_djf_hist")
    )

    # Combine spatial extent and climate reductions cleanly into two server-side dictionary evaluations ( combined via ee.Dictionary )
    area_dict = landslide_area_img.reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=la_verbena_aoi,
        scale=10,
        maxPixels=1e8,
    )
    precip_dict = (
        chirps_djf_0910.addBands([
            chirps_octmar_0910,
            chirps_djf_hist,
            chirps_octmar_hist,
            chirps_ann_hist,
            era5_djf_0910,
            era5_djf_hist,
        ])
        .reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=precip_roi,
            scale=5000,
            maxPixels=1e8,
        )
    )

    combined = area_dict.combine(precip_dict).getInfo()

    area_m2 = combined.get("landslide_area_m2")
    c_djf_0910 = combined.get("chirps_djf_0910")
    c_octmar_0910 = combined.get("chirps_octmar_0910")
    c_djf_hist = combined.get("chirps_djf_hist")
    c_octmar_hist = combined.get("chirps_octmar_hist")
    c_ann_hist = combined.get("chirps_ann_hist")
    e_djf_0910 = combined.get("era5_djf_0910")
    e_djf_hist = combined.get("era5_djf_hist")

    if area_m2 is None or c_djf_0910 is None or c_djf_hist is None:
        raise ValueError("Missing computed landslide area or precipitation values for La Verbena AOI.")

    area_m2_f = float(area_m2)
    area_ha_f = area_m2_f / 10000.0

    c_djf_anom_mm = float(c_djf_0910) - float(c_djf_hist)
    c_djf_anom_pct = 100.0 * c_djf_anom_mm / float(c_djf_hist)

    c_octmar_anom_mm = float(c_octmar_0910) - float(c_octmar_hist)
    c_octmar_anom_pct = 100.0 * c_octmar_anom_mm / float(c_octmar_hist)

    e_djf_anom_mm = float(e_djf_0910) - float(e_djf_hist)
    e_djf_anom_pct = 100.0 * e_djf_anom_mm / float(e_djf_hist)

    # Visualization map
    m = geemap.Map(center=[36.7560, -5.8100], zoom=16)
    m.addLayer(dem.clip(la_verbena_aoi), {"min": 115, "max": 195, "palette": ["2b83ba", "abdda4", "ffffbf", "fdae61", "d7191c"]}, "La Verbena Elevation (m)")
    m.addLayer(active_landslide_mask.selfMask().clip(la_verbena_aoi), {"palette": ["ff3300"]}, "Active Retrogressive Landslide Extent")

    results = [
        ("active_landslide_spatial_extent_m2", round(area_m2_f, 1), "m^2"),
        ("active_landslide_spatial_extent_ha", round(area_ha_f, 2), "ha"),
        ("winter_2009_2010_djf_rainfall_chirps", round(float(c_djf_0910), 1), "mm"),
        ("historical_1981_2010_djf_average_rainfall_chirps", round(float(c_djf_hist), 1), "mm"),
        ("winter_2009_2010_djf_rainfall_anomaly_chirps", round(c_djf_anom_mm, 1), "mm"),
        ("winter_2009_2010_djf_rainfall_relative_anomaly_chirps", round(c_djf_anom_pct, 1), "percentage"),
        ("wet_season_oct2009_mar2010_rainfall_chirps", round(float(c_octmar_0910), 1), "mm"),
        ("historical_1981_2010_oct_mar_average_rainfall_chirps", round(float(c_octmar_hist), 1), "mm"),
        ("wet_season_oct2009_mar2010_rainfall_anomaly_chirps", round(c_octmar_anom_mm, 1), "mm"),
        ("wet_season_oct2009_mar2010_relative_anomaly_chirps", round(c_octmar_anom_pct, 1), "percentage"),
        ("historical_1981_2010_annual_average_rainfall_chirps", round(float(c_ann_hist), 1), "mm"),
        ("winter_2009_2010_djf_rainfall_era5_land", round(float(e_djf_0910), 1), "mm"),
        ("historical_1981_2010_djf_average_rainfall_era5_land", round(float(e_djf_hist), 1), "mm"),
        ("winter_2009_2010_djf_rainfall_anomaly_era5_land", round(e_djf_anom_mm, 1), "mm"),
        ("winter_2009_2010_djf_rainfall_relative_anomaly_era5_land", round(e_djf_anom_pct, 1), "percentage"),
    ]

    result_xml = "\n".join(
        f"<RESULT><VARIABLE_NAME>{name}</VARIABLE_NAME><VALUE>{val}</VALUE><UNITS>{units}</UNITS></RESULT>"
        for name, val, units in results
    )
    return result_xml, m
