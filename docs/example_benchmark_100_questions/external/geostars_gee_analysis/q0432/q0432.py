import ee
import geemap


def gee_main(
    pre_start: str = "2019-06-15",
    event_date: str = "2019-07-30",
    post_end: str = "2019-09-20",
    dndvi_threshold: float = 0.22,
    min_slope_deg: float = 15.0,
    road_buffer_m: float = 500.0,
) -> tuple[str, geemap.Map]:
    """Observable EO analysis of the July 30, 2019 rainstorm-triggered landslides in Jolster, Western Norway."""
    # Jolster / Jolstravatnet & Kjosnesfjorden watershed AOI (Sunnfjord, Western Norway)
    jolster_aoi = ee.Geometry.Rectangle([6.02, 61.46, 6.62, 61.63])

    # 1. Triggering rainstorm accumulation (July 29-31, 2019) from GPM IMERG V07 & ERA5-Land Hourly
    gpm_col = (
        ee.ImageCollection("NASA/GPM_L3/IMERG_V07")
        .filterDate("2019-07-29", "2019-08-01")
        .select("precipitation")
    )
    gpm_July30_mm = (
        gpm_col.filterDate("2019-07-30", "2019-07-31")
        .map(lambda img: img.multiply(0.5))
        .sum()
        .rename("gpm_24h_mm")
    )

    era5_land_col = (
        ee.ImageCollection("ECMWF/ERA5_LAND/HOURLY")
        .filterDate("2019-07-30", "2019-07-31")
        .select("total_precipitation_hourly")
    )
    era5_24h_mm = era5_land_col.sum().multiply(1000.0).rename("era5_24h_mm")

    # 2. Copernicus 30m DEM (COPERNICUS/DEM/GLO30_2024_1) projected to UTM 32N (EPSG:32632) for slope & water mask
    cop_col = (
        ee.ImageCollection("COPERNICUS/DEM/GLO30_2024_1")
        .filterBounds(jolster_aoi)
        .select(["DEM", "WBM"])
    )

    dem_utm = cop_col.select("DEM").mosaic().reproject(crs="EPSG:32632", scale=30)
    wbm = cop_col.select("WBM").mosaic()
    slope_deg = ee.Terrain.slope(dem_utm).rename("slope")
    steep_land_mask = slope_deg.gte(min_slope_deg).And(wbm.eq(0)).And(dem_utm.lt(1250))

    # 3. Pre- vs. Post-event Sentinel-2 Surface Reflectance (COPERNICUS/S2_SR_HARMONIZED)
    def prep_s2(img: ee.Image) -> ee.Image:
        scl = img.select("SCL")
        # Keep vegetated (4), bare soil (5), unclassified low-reflectance land (7) - exclude cloud/shadow/snow/water
        valid = scl.eq(4).Or(scl.eq(5)).Or(scl.eq(7))
        qa60 = img.select("QA60")
        cloud_free = qa60.bitwiseAnd(1 << 10).eq(0).And(qa60.bitwiseAnd(1 << 11).eq(0))
        sr = img.select(["B4", "B8"]).multiply(0.0001)
        ndvi = sr.normalizedDifference(["B8", "B4"]).rename("NDVI")
        red = sr.select("B4").rename("RED")
        return ndvi.addBands(red).updateMask(valid.And(cloud_free))

    s2_pre_col = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(jolster_aoi)
        .filterDate(pre_start, event_date)
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 70))
        .map(prep_s2)
    )
    s2_post_col = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(jolster_aoi)
        .filterDate("2019-07-31", post_end)
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 70))
        .map(prep_s2)
    )
    pre_comp = s2_pre_col.median()
    post_comp = s2_post_col.median()

    # Landslide scar candidate pixels: previously vegetated hillslopes showing abrupt NDVI drop & exposed bright substrate
    dndvi = pre_comp.select("NDVI").subtract(post_comp.select("NDVI")).rename("dNDVI")
    scar_mask = (
        dndvi.gte(dndvi_threshold)
        .And(pre_comp.select("NDVI").gte(0.45))
        .And(post_comp.select("NDVI").lte(0.45))
        .And(post_comp.select("RED").gt(pre_comp.select("RED").add(0.015)))
        .And(steep_land_mask)
    )

    # Filter out single-pixel speckle (>= 3 connected 10m pixels = >= 300 m^2)
    scar_clean = scar_mask.selfMask()
    conn_count = scar_clean.connectedPixelCount(maxSize=128, eightConnected=True)
    scar_filtered = scar_clean.updateMask(conn_count.gte(3)).rename("scar")

    # 4. Infrastructure / road corridor proxy from ESA WorldCover 10m (ESA/WorldCover/v200, class 50 = Built-up)
    wc_col = ee.ImageCollection("ESA/WorldCover/v200").filterBounds(jolster_aoi).select("Map")
    wc_img = wc_col.mosaic()
    built_road_proxy = wc_img.eq(50).selfMask()

    dist_to_infra_m = (
        built_road_proxy.distance(
            ee.Kernel.euclidean(radius=2000, units="meters"), skipMasked=False
        )
        .unmask(9999.0)
        .rename("dist_m")
    )
    within_500m_mask = dist_to_infra_m.lte(road_buffer_m)

    # Connected Sentinel-2 scar polygons at 20 m scale to count observable scar patches & proximity
    scar_vectors = scar_filtered.reduceToVectors(
        geometry=jolster_aoi,
        crs="EPSG:32632",
        scale=20,
        geometryType="polygon",
        eightConnected=True,
        maxPixels=1e9,
        bestEffort=True,
    )

    tagged_scars = dist_to_infra_m.reduceRegions(
        collection=scar_vectors,
        reducer=ee.Reducer.min(),
        scale=20,
    )
    # Batch server-side reductions into a single ee.Dictionary(...).getInfo() call to minimize RPCs
    pixel_ha = ee.Image.pixelArea().divide(10000.0)
    summary_dict = ee.Dictionary(
        {
            "gpm_count": gpm_col.size(),
            "era5_count": era5_land_col.size(),
            "cop_count": cop_col.size(),
            "s2_pre_count": s2_pre_col.size(),
            "s2_post_count": s2_post_col.size(),
            "wc_count": wc_col.size(),
            "max_gpm_24h": gpm_July30_mm.reduceRegion(
                reducer=ee.Reducer.max(),
                geometry=jolster_aoi,
                scale=11132,
                maxPixels=1e9,
                bestEffort=True,
            ).get("gpm_24h_mm"),
            "max_era5_24h": era5_24h_mm.reduceRegion(
                reducer=ee.Reducer.max(),
                geometry=jolster_aoi,
                scale=11132,
                maxPixels=1e9,
                bestEffort=True,
            ).get("era5_24h_mm"),
            "s2_scar_patch_count": tagged_scars.size(),
            "s2_scar_near_count": tagged_scars.filter(ee.Filter.lte("min", road_buffer_m)).size(),
            "total_scar_ha": pixel_ha.updateMask(scar_filtered)
            .reduceRegion(
                reducer=ee.Reducer.sum(),
                geometry=jolster_aoi,
                scale=10,
                maxPixels=1e9,
                bestEffort=True,
            )
            .get("area"),
            "near_scar_ha": pixel_ha.updateMask(scar_filtered.updateMask(within_500m_mask))
            .reduceRegion(
                reducer=ee.Reducer.sum(),
                geometry=jolster_aoi,
                scale=10,
                maxPixels=1e9,
                bestEffort=True,
            )
            .get("area"),
        }
    ).getInfo()

    if (
        summary_dict["gpm_count"] == 0
        or summary_dict["era5_count"] == 0
        or summary_dict["cop_count"] == 0
        or summary_dict["s2_pre_count"] == 0
        or summary_dict["s2_post_count"] == 0
        or summary_dict["wc_count"] == 0
    ):
        raise ValueError("One or more required EO collections returned zero images over Jolster.")

    max_gpm_24h = summary_dict["max_gpm_24h"]
    max_era5_24h = summary_dict["max_era5_24h"]
    if max_gpm_24h is None or max_era5_24h is None:
        raise ValueError("Failed to compute triggering rainfall over Jolster.")

    s2_scar_patch_count = int(summary_dict["s2_scar_patch_count"] or 0)
    s2_scar_near_count = int(summary_dict["s2_scar_near_count"] or 0)
    total_scar_ha = float(summary_dict["total_scar_ha"] or 0.0)
    near_scar_ha = float(summary_dict["near_scar_ha"] or 0.0)
    patch_pct_500m = (100.0 * float(s2_scar_near_count) / float(s2_scar_patch_count)) if s2_scar_patch_count > 0 else 0.0
    area_pct_500m = (100.0 * near_scar_ha / total_scar_ha) if total_scar_ha > 0.0 else 0.0

    m = geemap.Map(center=[61.55, 6.32], zoom=11)
    m.addLayer(jolster_aoi, {"color": "yellow"}, "Jolster Study Area")

    results = [
        ("s2_detected_landslide_scar_patches", int(s2_scar_patch_count), "count"),
        ("s2_scar_patches_within_500m_worldcover_infra_pct", round(patch_pct_500m, 2), "percentage"),
        ("s2_detected_landslide_scar_area", round(total_scar_ha, 2), "ha"),
        ("s2_scar_area_within_500m_worldcover_infra_pct", round(area_pct_500m, 2), "percentage"),
        ("july30_2019_gpm_imerg_24h_rainfall_max", round(float(max_gpm_24h), 2), "mm"),
        ("july30_2019_era5_land_24h_rainfall_max", round(float(max_era5_24h), 2), "mm"),
    ]
    result_xml = "\n".join(
        f"<RESULT>\n  <VARIABLE_NAME>{name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        for name, val, units in results
    )
    return result_xml, m
