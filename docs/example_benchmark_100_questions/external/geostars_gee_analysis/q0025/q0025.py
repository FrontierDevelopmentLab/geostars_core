import ee
import geemap


def gee_main(
    valley_max_slope_deg: float = 5.0,
    valley_max_elev_m: float = 250.0,
    hillslope_min_slope_deg: float = 15.0,
    very_steep_slope_deg: float = 25.0,
    summer_irrigated_ndvi_min: float = 0.45,
    ndvi_loss_threshold: float = -0.08,
) -> tuple[str, geemap.Map]:
    """Characterize the Crati Valley (Calabria, southern Italy) valley-floor alluvial
    domain versus steep fault-bounded hillslopes and 2004-2010 Landsat-5 TM and
    ERA5-Land hydro-environmental deformation indicators.
    """
    # 1. Cosenza Province clipped to the Crati Valley graben & Sibari plain corridor
    cosenza_pt = ee.Geometry.Point([16.253, 39.298])
    cosenza_fc = (
        ee.FeatureCollection("FAO/GAUL/2025/level2")
        .filter(ee.Filter.eq("ISO3_CODE", "ITA"))
        .filterBounds(cosenza_pt)
    )
    if cosenza_fc.size().getInfo() == 0:
        raise ValueError("Failed to locate Cosenza Province in FAO/GAUL/2025/level2.")

    crati_corridor_box = ee.Geometry.Rectangle([16.12, 39.22, 16.55, 39.76])
    aoi = cosenza_fc.geometry().intersection(crati_corridor_box, 30)

    # 2. Copernicus DEM GLO-30 (30m) morphometric domain partitioning
    dem_col = (
        ee.ImageCollection("COPERNICUS/DEM/GLO30_2024_1")
        .filterBounds(aoi)
        .select("DEM")
    )
    if dem_col.size().getInfo() == 0:
        raise ValueError("No COPERNICUS/DEM/GLO30_2024_1 tiles over Crati Valley.")

    dem = dem_col.mosaic().setDefaultProjection("EPSG:32633", None, 30)
    slope = ee.Terrain.slope(dem)

    # Domain 1: Quaternary/Holocene flat alluvial valley floor & Sibari deltaic plain
    valley_floor_mask = slope.lt(valley_max_slope_deg).And(dem.lt(valley_max_elev_m)).And(dem.gt(0.5))
    # Domain 2: Steep normal-fault-bounded hillslopes (Catena Costiera & Sila Massif flanks)
    steep_hillslope_mask = slope.gte(hillslope_min_slope_deg)
    very_steep_hillslope_mask = slope.gte(very_steep_slope_deg)

    # 3. Landsat 5 TM Collection 2 Tier 1 Surface Reflectance (2004-2010)
    def prep_lt5(img):
        qa = img.select("QA_PIXEL")
        clear = (
            qa.bitwiseAnd(1 << 1).eq(0)
            .And(qa.bitwiseAnd(1 << 2).eq(0))
            .And(qa.bitwiseAnd(1 << 3).eq(0))
            .And(qa.bitwiseAnd(1 << 4).eq(0))
        )
        red = img.select("SR_B3").multiply(0.0000275).add(-0.2)
        nir = img.select("SR_B4").multiply(0.0000275).add(-0.2)
        swir1 = img.select("SR_B5").multiply(0.0000275).add(-0.2)
        ndvi = nir.subtract(red).divide(nir.add(red)).rename("NDVI")
        ndbi = swir1.subtract(nir).divide(swir1.add(nir)).rename("NDBI")
        return ee.Image.cat([ndvi, ndbi]).updateMask(clear).copyProperties(
            img, ["system:time_start"]
        )

    lt5_col = (
        ee.ImageCollection("LANDSAT/LT05/C02/T1_L2")
        .filterBounds(aoi)
        .filterDate("2004-01-01", "2011-01-01")
        .map(prep_lt5)
    )
    lt5_count = lt5_col.size().getInfo()
    if lt5_count == 0:
        raise ValueError("Empty LANDSAT/LT05/C02/T1_L2 collection for 2004-2010 over Crati Valley.")

    ndvi_all = lt5_col.select("NDVI").median()
    ndbi_all = lt5_col.select("NDBI").median()
    # Dry summer (June-August) greenness proxy for groundwater-irrigated agriculture on valley floor
    ndvi_summer = (
        lt5_col.filter(ee.Filter.calendarRange(6, 8, "month")).select("NDVI").median()
    )
    # Pre-crisis (2004-2007) vs intense Calabrian landslide wet period (2008-2010)
    ndvi_04_07 = lt5_col.filterDate("2004-01-01", "2008-01-01").select("NDVI").median()
    ndvi_08_10 = lt5_col.filterDate("2008-01-01", "2011-01-01").select("NDVI").median()
    ndvi_change = ndvi_08_10.subtract(ndvi_04_07)

    # Land-surface process proxy masks
    valley_irrigated_mask = valley_floor_mask.And(ndvi_summer.gte(summer_irrigated_ndvi_min))
    valley_urban_bare_mask = valley_floor_mask.And(ndbi_all.gt(0.0)).And(ndvi_all.lt(0.28))
    hillslope_bare_scar_mask = steep_hillslope_mask.And(ndvi_all.lt(0.28))
    hillslope_ndvi_loss_mask = steep_hillslope_mask.And(ndvi_change.lt(ndvi_loss_threshold))

    pixel_km2 = ee.Image.pixelArea().divide(1e6)
    area_img = ee.Image.cat(
        [
            pixel_km2.rename("corridor_total_km2"),
            pixel_km2.updateMask(valley_floor_mask).rename("valley_floor_km2"),
            pixel_km2.updateMask(valley_irrigated_mask).rename("valley_irrigated_km2"),
            pixel_km2.updateMask(valley_urban_bare_mask).rename("valley_urban_bare_km2"),
            pixel_km2.updateMask(steep_hillslope_mask).rename("steep_hillslope_km2"),
            pixel_km2.updateMask(very_steep_hillslope_mask).rename("very_steep_hillslope_km2"),
            pixel_km2.updateMask(hillslope_bare_scar_mask).rename("hillslope_bare_scar_km2"),
            pixel_km2.updateMask(hillslope_ndvi_loss_mask).rename("hillslope_ndvi_loss_km2"),
        ]
    )

    area_totals = (
        area_img.reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=aoi,
            scale=30,
            maxPixels=1e9,
            bestEffort=True,
        ).getInfo()
    )

    morph_img = ee.Image.cat(
        [
            slope.updateMask(valley_floor_mask).rename("valley_slope_deg"),
            dem.updateMask(valley_floor_mask).rename("valley_elev_m"),
            slope.updateMask(steep_hillslope_mask).rename("hillslope_slope_deg"),
            dem.updateMask(steep_hillslope_mask).rename("hillslope_elev_m"),
        ]
    )
    morph_means = (
        morph_img.reduceRegion(
            reducer=ee.Reducer.mean().combine(ee.Reducer.minMax(), sharedInputs=True),
            geometry=aoi,
            scale=60,
            maxPixels=1e9,
            bestEffort=True,
        ).getInfo()
    )

    # 4. ERA5-Land Daily precipitation forcing 2004-2010 (comparing 2004-2007 vs 2008-2010)
    era5_04_10 = (
        ee.ImageCollection("ECMWF/ERA5_LAND/DAILY_AGGR")
        .filterDate("2004-01-01", "2011-01-01")
        .select("total_precipitation_sum")
    )
    pr_annual_04_10_img = era5_04_10.sum().divide(7.0).multiply(1000.0)
    pr_annual_04_07_img = (
        era5_04_10.filterDate("2004-01-01", "2008-01-01")
        .sum()
        .divide(4.0)
        .multiply(1000.0)
    )
    pr_annual_08_10_img = (
        era5_04_10.filterDate("2008-01-01", "2011-01-01")
        .sum()
        .divide(3.0)
        .multiply(1000.0)
    )
    pr_max_daily_img = era5_04_10.max().multiply(1000.0)

    pr_stats = (
        ee.Image.cat(
            [
                pr_annual_04_10_img.rename("pr_ann_04_10"),
                pr_annual_04_07_img.rename("pr_ann_04_07"),
                pr_annual_08_10_img.rename("pr_ann_08_10"),
                pr_max_daily_img.rename("pr_max_daily"),
            ]
        )
        .reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=aoi,
            scale=11132,
            maxPixels=1e8,
        )
        .getInfo()
    )

    hillslope_relief_m = float(morph_means["hillslope_elev_m_max"]) - float(
        morph_means["valley_elev_m_min"]
    )

    metrics = [
        ("crati_corridor_total_area", round(float(area_totals["corridor_total_km2"]), 2), "km^2"),
        ("valley_floor_alluvial_domain_extent", round(float(area_totals["valley_floor_km2"]), 2), "km^2"),
        ("valley_floor_summer_irrigated_cropland_extent", round(float(area_totals["valley_irrigated_km2"]), 2), "km^2"),
        ("valley_floor_urban_impervious_extent", round(float(area_totals["valley_urban_bare_km2"]), 2), "km^2"),
        ("valley_floor_mean_slope", round(float(morph_means["valley_slope_deg_mean"]), 2), "degrees"),
        ("valley_floor_mean_elevation", round(float(morph_means["valley_elev_m_mean"]), 1), "m"),
        ("steep_hillslope_domain_extent_gt15deg", round(float(area_totals["steep_hillslope_km2"]), 2), "km^2"),
        ("very_steep_hillslope_extent_gt25deg", round(float(area_totals["very_steep_hillslope_km2"]), 2), "km^2"),
        ("steep_hillslope_bare_scar_extent_2004_2010", round(float(area_totals["hillslope_bare_scar_km2"]), 2), "km^2"),
        ("steep_hillslope_2008_2010_ndvi_loss_disturbance_extent", round(float(area_totals["hillslope_ndvi_loss_km2"]), 2), "km^2"),
        ("steep_hillslope_mean_slope", round(float(morph_means["hillslope_slope_deg_mean"]), 2), "degrees"),
        ("crati_graben_topographic_relief", round(hillslope_relief_m, 1), "m"),
        ("landsat5_clear_scenes_2004_2010", int(lt5_count), "scenes"),
        ("mean_annual_precipitation_2004_2010", round(float(pr_stats["pr_ann_04_10"]), 1), "mm/yr"),
        ("mean_annual_precipitation_2004_2007", round(float(pr_stats["pr_ann_04_07"]), 1), "mm/yr"),
        ("mean_annual_precipitation_2008_2010_wet_anomaly", round(float(pr_stats["pr_ann_08_10"]), 1), "mm/yr"),
        ("peak_daily_precipitation_2004_2010", round(float(pr_stats["pr_max_daily"]), 1), "mm/day"),
    ]

    result_blocks = []
    for var_name, val, units in metrics:
        result_blocks.append(
            f"<RESULT>\n  <VARIABLE_NAME>{var_name}</VARIABLE_NAME>\n"
            f"  <VALUE>{val}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        )
    result_xml = "\n".join(result_blocks)

    m = geemap.Map(center=[39.50, 16.28], zoom=10)
    m.addLayer(dem.clip(aoi), {"min": 0, "max": 1600}, "Copernicus DEM GLO-30 (m)")
    m.addLayer(valley_floor_mask.clip(aoi).selfMask(), {"palette": ["3182bd"]}, "Alluvial Valley Floor (<5 deg, <250 m)")
    m.addLayer(steep_hillslope_mask.clip(aoi).selfMask(), {"palette": ["fd8d3c"]}, "Steep Bounding Hillslopes (>=15 deg)")
    m.addLayer(hillslope_ndvi_loss_mask.clip(aoi).selfMask(), {"palette": ["e31a1c"]}, "2008-2010 Hillslope NDVI Loss Scars")

    return result_xml, m
