import ee
import geemap


def _mask_s2_clouds(img: ee.Image) -> ee.Image:
    qa = img.select("QA60")
    cloud_bit_mask = 1 << 10
    cirrus_bit_mask = 1 << 11
    mask = qa.bitwiseAnd(cloud_bit_mask).eq(0).And(
        qa.bitwiseAnd(cirrus_bit_mask).eq(0)
    )
    return img.updateMask(mask).select(["B2", "B3", "B4", "B8", "B11"]).multiply(0.0001)


def _compute_bsi(img: ee.Image) -> ee.Image:
    # Bare Soil Index: ((SWIR1 + Red) - (NIR + Blue)) / ((SWIR1 + Red) + (NIR + Blue))
    num = img.select("B11").add(img.select("B4")).subtract(
        img.select("B8").add(img.select("B2"))
    )
    den = img.select("B11").add(img.select("B4")).add(
        img.select("B8").add(img.select("B2"))
    )
    return num.divide(den).rename("bsi")


def gee_main(
    dndvi_threshold: float = -0.18,
    dbsi_threshold: float = 0.12,
    min_slope_deg: float = 4.5,
    max_river_dist_m: float = 800.0,
    min_patch_area_m2: float = 1000.0,
    cluster_radius_m: float = 220.0,
) -> tuple[str, geemap.Map]:
    # Hrvatska Kostajnica & Kubarnovo brdo hillslope above the Una River
    aoi = ee.Geometry.Rectangle([16.515, 45.218, 16.560, 45.242])

    # Copernicus GLO-30 (2024_1) DEM (orthometric height in meters above EGM2008)
    dem_col = ee.ImageCollection("COPERNICUS/DEM/GLO30_2024_1").filterBounds(aoi)
    if dem_col.size().getInfo() == 0:
        raise ValueError("No COPERNICUS/DEM/GLO30_2024_1 tiles found over Hrvatska Kostajnica AOI.")
    dem = dem_col.select("DEM").mosaic().setDefaultProjection("EPSG:3857", None, 30)
    slope = ee.Terrain.slope(dem)
    aspect = ee.Terrain.aspect(dem)

    # Phenologically matched spring windows before (Apr-May 2017) and right after (Apr-May 2018) the March 13, 2018 failure
    s2_pre_col = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2017-04-01", "2017-05-31")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 25))
        .map(_mask_s2_clouds)
    )
    s2_post_col = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2018-04-01", "2018-05-31")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 25))
        .map(_mask_s2_clouds)
    )

    if s2_pre_col.size().getInfo() == 0 or s2_post_col.size().getInfo() == 0:
        raise ValueError("Empty Sentinel-2 spring 2017 or spring 2018 image collection.")

    s2_pre = s2_pre_col.median().clip(aoi)
    s2_post = s2_post_col.median().clip(aoi)

    ndvi_pre = s2_pre.normalizedDifference(["B8", "B4"]).rename("ndvi_pre")
    ndvi_post = s2_post.normalizedDifference(["B8", "B4"]).rename("ndvi_post")
    dndvi = ndvi_post.subtract(ndvi_pre).rename("dndvi")

    bsi_pre = _compute_bsi(s2_pre)
    bsi_post = _compute_bsi(s2_post)
    dbsi = bsi_post.subtract(bsi_pre).rename("dbsi")

    # Una River water mask & distance transform to isolate the valley-fronting Kubarnovo brdo slope
    wbm = dem_col.select("WBM").mosaic()
    ndwi_pre = s2_pre.normalizedDifference(["B3", "B8"])
    una_water = wbm.gt(0).Or(ndwi_pre.gt(0.05)).selfMask()
    una_dist_img = una_water.fastDistanceTransform(256).sqrt().multiply(10.0)

    # Valley-fronting hillslope above Hrvatska Kostajnica & Una River floodplain (108-190 m a.s.l.)
    hillslope_mask = (
        dem.gte(108.0)
        .And(dem.lte(190.0))
        .And(slope.gte(min_slope_deg))
        .And(una_dist_img.lte(max_river_dist_m))
    )

    # Combine spring (Apr-May) and early-summer (Apr-Jul) bare-soil scarp & toe exposure
    s2_pre_summer = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2017-05-01", "2017-09-15")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 20))
        .map(_mask_s2_clouds)
        .median()
        .clip(aoi)
    )
    s2_post_summer = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2018-04-01", "2018-07-31")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 20))
        .map(_mask_s2_clouds)
        .median()
        .clip(aoi)
    )
    dndvi_summer = s2_post_summer.normalizedDifference(["B8", "B4"]).subtract(
        s2_pre_summer.normalizedDifference(["B8", "B4"])
    )

    # Fresh bare-earth head scarp and toe lobe disturbance across spring & summer 2018
    disturbed = (
        dndvi.lte(dndvi_threshold)
        .Or(dbsi.gte(dbsi_threshold))
        .Or(dndvi_summer.lte(-0.20))
        .And(ndvi_post.lte(0.48))
        .And(hillslope_mask)
    )
    disturbed_closed = disturbed.focal_max(10, "circle", "meters").focal_min(10, "circle", "meters")

    scar_vectors = disturbed_closed.selfMask().reduceToVectors(
        geometry=aoi,
        scale=10,
        geometryType="polygon",
        eightConnected=True,
        maxPixels=1e9,
    )
    if scar_vectors.size().getInfo() == 0:
        raise ValueError("No hillslope bare-soil disturbance polygons detected in 2018.")

    def _add_area(feat: ee.Feature) -> ee.Feature:
        return feat.set("area_m2", feat.geometry().area(1))

    scar_vectors = (
        scar_vectors.map(_add_area)
        .filter(ee.Filter.gte("area_m2", min_patch_area_m2))
        .sort("area_m2", False)
    )
    if scar_vectors.size().getInfo() == 0:
        raise ValueError("No major (>=1500 m^2) landslide scarp/toe disturbance patches found.")

    # Primary failure core + associated upper scarp / rafted / toe patches within cluster_radius_m on the same slope
    core_feat = ee.Feature(scar_vectors.first())
    cluster_zone = core_feat.geometry().buffer(cluster_radius_m)
    slide_patches = scar_vectors.filterBounds(cluster_zone)

    exposed_scar_geom = slide_patches.geometry()
    complex_hull_geom = exposed_scar_geom.convexHull(1)

    exposed_scar_area_m2 = float(exposed_scar_geom.area(1).getInfo())
    complex_hull_area_m2 = float(complex_hull_geom.area(1).getInfo())

    # Planar bounding dimensions of the landslide complex in UTM Zone 33N (EPSG:32633)
    bounds_utm = complex_hull_geom.transform("EPSG:32633", 1).bounds(1, "EPSG:32633")
    coords_utm = bounds_utm.coordinates().get(0).getInfo()
    xs = [pt[0] for pt in coords_utm]
    ys = [pt[1] for pt in coords_utm]
    bbox_ew_m = max(xs) - min(xs)
    bbox_ns_m = max(ys) - min(ys)
    char_dim_m = 0.5 * (bbox_ew_m + bbox_ns_m)

    # Crown & toe elevations from Copernicus GLO-30 DEM across the landslide complex (+15 m half-pixel margin)
    elev_stats = dem.reduceRegion(
        reducer=ee.Reducer.minMax(),
        geometry=complex_hull_geom.buffer(15.0),
        scale=10,
        maxPixels=1e9,
    ).getInfo()

    crown_elev_m = elev_stats.get("DEM_max")
    toe_elev_m = elev_stats.get("DEM_min")
    if crown_elev_m is None or toe_elev_m is None:
        raise ValueError("Failed to extract DEM crown/toe elevations over landslide complex.")

    crown_elev_m = float(crown_elev_m)
    toe_elev_m = float(toe_elev_m)
    elev_drop_m = crown_elev_m - toe_elev_m

    # Distance from landslide centroid to Una River channel
    dist_val = una_dist_img.reduceRegion(
        reducer=ee.Reducer.min(),
        geometry=complex_hull_geom.centroid(1),
        scale=10,
        maxPixels=1e8,
    ).get("distance").getInfo()
    if dist_val is None:
        raise ValueError("Failed to compute distance from landslide centroid to Una River.")
    una_dist_m = float(dist_val)

    centroid_lonlat = complex_hull_geom.centroid(1).coordinates().getInfo()

    m = geemap.Map()
    m.set_center(centroid_lonlat[0], centroid_lonlat[1], 15)
    m.add_layer(s2_pre, {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.22}, "Sentinel-2 Pre-Slide RGB (Apr-May 2017)")
    m.add_layer(s2_post, {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.25}, "Sentinel-2 Post-Slide RGB (Apr-May 2018)")
    m.add_layer(dndvi, {"min": -0.5, "max": 0.2, "palette": ["b91c1c", "f97316", "fef08a", "dcfce7", "15803d"]}, "dNDVI (Spring 2018 - Spring 2017)")
    m.add_layer(dem.clip(aoi), {"min": 95, "max": 200, "palette": ["0ea5e9", "22c55e", "eab308", "b45309", "78350f"]}, "Copernicus GLO-30 DEM (m)", False)
    m.add_layer(ee.FeatureCollection([ee.Feature(complex_hull_geom)]), {"color": "f59e0b"}, "Landslide Complex Hull")
    m.add_layer(slide_patches, {"color": "ef4444"}, "Exposed Bare-Earth Scar Patches")

    result_xml = "\n".join([
        f"<RESULT><VARIABLE_NAME>landslide_characteristic_dimension</VARIABLE_NAME><VALUE>{char_dim_m:.1f}</VALUE><UNITS>m</UNITS></RESULT>",
        f"<RESULT><VARIABLE_NAME>landslide_complex_hull_area</VARIABLE_NAME><VALUE>{complex_hull_area_m2:.1f}</VALUE><UNITS>m^2</UNITS></RESULT>",
        f"<RESULT><VARIABLE_NAME>exposed_scar_area</VARIABLE_NAME><VALUE>{exposed_scar_area_m2:.1f}</VALUE><UNITS>m^2</UNITS></RESULT>",
        f"<RESULT><VARIABLE_NAME>elevation_drop</VARIABLE_NAME><VALUE>{elev_drop_m:.1f}</VALUE><UNITS>m</UNITS></RESULT>",
        f"<RESULT><VARIABLE_NAME>crown_elevation</VARIABLE_NAME><VALUE>{crown_elev_m:.1f}</VALUE><UNITS>m</UNITS></RESULT>",
        f"<RESULT><VARIABLE_NAME>toe_elevation</VARIABLE_NAME><VALUE>{toe_elev_m:.1f}</VALUE><UNITS>m</UNITS></RESULT>",
        f"<RESULT><VARIABLE_NAME>una_river_centroid_distance</VARIABLE_NAME><VALUE>{una_dist_m:.1f}</VALUE><UNITS>m</UNITS></RESULT>",
    ])
    return result_xml, m
