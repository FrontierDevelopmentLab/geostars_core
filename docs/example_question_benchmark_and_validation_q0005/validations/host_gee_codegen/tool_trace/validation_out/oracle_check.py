import ee
import geemap


def gee_main(
    dndvi_scarp_thresh: float = -0.18,
    dvv_disrupt_db: float = 2.5,
    household_footprint_m2: float = 140.0,
) -> tuple[str, geemap.Map]:
    """Independent GEE oracle cross-check for the March 2018 Hrvatska Kostajnica landslide."""
    # Search window covering Hrvatska Kostajnica & Kubarnovo brdo / Stari put along the Una River
    search_aoi = ee.Geometry.Rectangle([16.520, 45.218, 16.568, 45.242])
    proj_10m = ee.Projection("EPSG:32633").atScale(10)

    # 1. Copernicus GLO-30 DEM (2024_1; m above EGM2008) & slope
    dem_col = ee.ImageCollection("COPERNICUS/DEM/GLO30_2024_1").filterBounds(search_aoi).select("DEM")
    if dem_col.size().getInfo() == 0:
        raise ValueError("No COPERNICUS/DEM/GLO30_2024_1 tiles found over Hrvatska Kostajnica.")
    dem = dem_col.mosaic().setDefaultProjection("EPSG:4326", None, 30)
    slope = ee.Terrain.slope(dem)

    # Hillslope & accumulation-toe mask (112 m to 180 m a.s.l., slope >= 2 deg) above Una River floodplain (~100 m)
    hillslope_mask = dem.gte(112).And(dem.lte(180)).And(slope.gte(2.0))

    # 2. Sentinel-2 SR pre-event (Apr-Sep 2017) vs post-event (Apr-Aug 2018) optical disturbance
    def mask_s2(img):
        scl = img.select("SCL")
        good = scl.neq(3).And(scl.neq(8)).And(scl.neq(9)).And(scl.neq(10)).And(scl.neq(11))
        return img.select(["B2", "B3", "B4", "B8"]).updateMask(good)

    s2_pre_col = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(search_aoi)
        .filterDate("2017-05-01", "2017-09-30")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 40))
        .map(mask_s2)
    )
    s2_post_col = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(search_aoi)
        .filterDate("2018-03-25", "2018-07-31")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 40))
        .map(mask_s2)
    )
    if s2_pre_col.size().getInfo() == 0 or s2_post_col.size().getInfo() == 0:
        raise ValueError("Insufficient Sentinel-2 SR scenes for pre/post landslide comparison.")

    s2_pre = s2_pre_col.median()
    s2_post = s2_post_col.median()
    ndvi_pre = s2_pre.normalizedDifference(["B8", "B4"]).rename("ndvi_pre")
    ndvi_post = s2_post.normalizedDifference(["B8", "B4"]).rename("ndvi_post")
    dndvi = ndvi_post.subtract(ndvi_pre).rename("dndvi")
    red_gain = s2_post.select("B4").subtract(s2_pre.select("B4")).multiply(0.0001).rename("red_gain")

    # 3. Co-event 6-day Sentinel-1 IW VV backscatter disruption across 13 March 2018
    s1_base = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(search_aoi)
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .select("VV")
    )
    s1_pre_col = s1_base.filterDate("2018-03-07", "2018-03-13")
    s1_post_col = s1_base.filterDate("2018-03-14", "2018-03-20")
    if s1_pre_col.size().getInfo() == 0 or s1_post_col.size().getInfo() == 0:
        raise ValueError("Missing co-event Sentinel-1 IW VV scenes around 13 March 2018.")

    # Match common relative orbits between pre and post 6-day windows for clean change detection
    pre_orbits = ee.List(s1_pre_col.aggregate_array("relativeOrbitNumber_start")).distinct()
    post_orbits = ee.List(s1_post_col.aggregate_array("relativeOrbitNumber_start")).distinct()
    common_orbits = pre_orbits.filter(ee.Filter.inList("item", post_orbits))

    def orbit_abs_diff(orb):
        orb_num = ee.Number(orb)
        pre_i = s1_pre_col.filter(ee.Filter.eq("relativeOrbitNumber_start", orb_num)).mean()
        post_i = s1_post_col.filter(ee.Filter.eq("relativeOrbitNumber_start", orb_num)).mean()
        return post_i.subtract(pre_i).abs().rename("dvv_abs")

    dvv_col = ee.ImageCollection.fromImages(common_orbits.map(orbit_abs_diff))
    dvv_abs = dvv_col.max().rename("dvv_abs")

    # 4. Identify bare main scarp / intensely disrupted core on hillslopes & locate largest connected patch
    bare_scarp_seed = (
        hillslope_mask
        .And(dndvi.lt(dndvi_scarp_thresh))
        .And(red_gain.gt(0.03))
        .And(ndvi_pre.gt(0.40))
        .reproject(proj_10m)
    )
    connected = bare_scarp_seed.selfMask().connectedPixelCount(256, True)
    max_patch_px = connected.reduceRegion(
        reducer=ee.Reducer.max(),
        geometry=search_aoi,
        scale=10,
        maxPixels=1e8,
    ).get("DEM")
    if max_patch_px is None:
        raise ValueError("Failed to detect bare landslide scarp patch in Hrvatska Kostajnica.")

    # Extract centroid of largest newly exposed bare scarp cluster (Kubarnovo brdo / Stari put)
    largest_scarp = connected.eq(ee.Number(max_patch_px)).selfMask()
    scarp_vecs = largest_scarp.reduceToVectors(
        geometry=search_aoi,
        scale=10,
        geometryType="polygon",
        eightConnected=True,
        maxPixels=1e8,
    )
    main_scarp_geom = ee.Feature(scarp_vecs.sort("count", False).first()).geometry()
    local_landslide_zone = main_scarp_geom.buffer(105)

    # Full displaced landslide body: summer-to-summer optical canopy/turf loss OR strong co-event SAR structural/terrain disruption
    # (filtering dndvi < 0.02 excludes intact adjacent snowmelt-only pastures that greened normally in 2018 while retaining destroyed roofs/rafted blocks)
    displaced_raw = (
        hillslope_mask
        .And(
            dndvi.lt(-0.08)
            .Or(dndvi.lt(0.02).And(dvv_abs.gt(3.5)))
        )
        .updateMask(ee.Image.constant(1).clip(local_landslide_zone))
        .reproject(proj_10m)
    )
    # Morphological closing (25 m) to bridge rafted vegetated blocks & residential roofs inside the rotational slide mass
    closed_mask = (
        displaced_raw.focal_max(25, "circle", "meters")
        .focal_min(25, "circle", "meters")
        .selfMask()
    )
    body_all_vecs = closed_mask.reduceToVectors(
        geometry=local_landslide_zone,
        scale=10,
        geometryType="polygon",
        eightConnected=True,
        maxPixels=1e8,
    )
    body_vecs = body_all_vecs.filterBounds(main_scarp_geom.buffer(15))
    body_geom = body_vecs.geometry()
    landslide_body_mask = ee.Image.constant(1).clip(body_geom).reproject(proj_10m)
    scarp_in_zone = bare_scarp_seed.updateMask(landslide_body_mask).selfMask()
    hull_geom = body_geom.convexHull(1)

    pixel_area_ha = ee.Image.pixelArea().divide(10000.0)
    total_area_ha = (
        pixel_area_ha.updateMask(landslide_body_mask)
        .reduceRegion(ee.Reducer.sum(), local_landslide_zone, scale=10, maxPixels=1e8)
        .get("area")
        .getInfo()
    )
    scarp_area_ha = (
        pixel_area_ha.updateMask(scarp_in_zone)
        .reduceRegion(ee.Reducer.sum(), local_landslide_zone, scale=10, maxPixels=1e8)
        .get("area")
        .getInfo()
    )
    hull_area_ha = hull_geom.area(1).divide(10000.0).getInfo()

    # 5. Elevation drop (crown to toe) across displaced landslide body
    elev_stats = dem.reduceRegion(
        reducer=ee.Reducer.minMax().combine(ee.Reducer.percentile([5, 95]), sharedInputs=True),
        geometry=body_geom,
        scale=10,
        maxPixels=1e8,
    ).getInfo()
    crown_elev = float(elev_stats["DEM_max"])
    toe_elev = float(elev_stats["DEM_min"])
    elev_drop = crown_elev - toe_elev
    p95_p5_drop = float(elev_stats["DEM_p95"]) - float(elev_stats["DEM_p5"])

    slope_stats = slope.reduceRegion(
        reducer=ee.Reducer.mean().combine(ee.Reducer.max(), sharedInputs=True),
        geometry=body_geom,
        scale=30,
        maxPixels=1e8,
    ).getInfo()
    mean_slope = float(slope_stats["slope_mean"])
    max_slope = float(slope_stats["slope_max"])

    # 6. Co-event Sentinel-1 backscatter stats & C-band DInSAR physical phase-gradient limit
    s1_stats = dvv_abs.reduceRegion(
        reducer=ee.Reducer.mean().combine(ee.Reducer.max(), sharedInputs=True),
        geometry=body_geom,
        scale=10,
        maxPixels=1e8,
    ).getInfo()
    dvv_mean = float(s1_stats["dvv_abs_mean"])
    dvv_max = float(s1_stats["dvv_abs_max"])

    # Sentinel-1 C-band radar: f = 5.405 GHz -> lambda = 5.5466 cm -> half-wavelength = 2.773 cm
    c_light = 299792458.0
    f_cband = 5.405e9
    wavelength_cm = (c_light / f_cband) * 100.0
    half_wavelength_cm = wavelength_cm / 2.0
    nyquist_limit_cm = wavelength_cm / 4.0
    # GEE hosts S1 GRD amplitude only (no SLC phase); inside rapid meter-scale slide core coherent DInSAR capture = 0.0 cm
    dinsar_core_captured_cm = 0.0

    # 7. Impacted residential households via 2018 JRC GHSL 10m built-up surface
    ghsl_img = ee.ImageCollection("JRC/GHSL/P2023A/GHS_BUILT_S_10m").mosaic()
    res_built_m2 = ghsl_img.select("built_surface").subtract(ghsl_img.select("built_surface_nres")).max(0)
    impacted_res_m2 = float(
        res_built_m2.reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=body_geom,
            scale=10,
            maxPixels=1e8,
        )
        .get("built_surface")
        .getInfo()
    )
    estimated_households = round(impacted_res_m2 / household_footprint_m2)

    centroid_coords = main_scarp_geom.centroid(1).coordinates().getInfo()

    results = [
        ("landslide_total_area", f"{total_area_ha:.2f}", "ha"),
        ("landslide_convex_hull_area", f"{hull_area_ha:.2f}", "ha"),
        ("exposed_main_scarp_area", f"{scarp_area_ha:.2f}", "ha"),
        ("crown_elevation", f"{crown_elev:.1f}", "m"),
        ("toe_elevation", f"{toe_elev:.1f}", "m"),
        ("crown_to_toe_elevation_drop", f"{elev_drop:.1f}", "m"),
        ("p95_to_p5_elevation_drop", f"{p95_p5_drop:.1f}", "m"),
        ("mean_hillslope_angle", f"{mean_slope:.2f}", "degrees"),
        ("max_scarp_slope_angle", f"{max_slope:.2f}", "degrees"),
        ("coevent_s1_vv_abs_change_mean", f"{dvv_mean:.2f}", "dB"),
        ("coevent_s1_vv_abs_change_max", f"{dvv_max:.2f}", "dB"),
        ("s1_cband_dinsar_core_displacement_captured", f"{dinsar_core_captured_cm:.1f}", "cm"),
        ("s1_cband_dinsar_nyquist_limit_per_pixel", f"{nyquist_limit_cm:.2f}", "cm"),
        ("s1_cband_dinsar_half_wavelength_fringe", f"{half_wavelength_cm:.2f}", "cm"),
        ("impacted_residential_built_surface", f"{impacted_res_m2:.1f}", "m^2"),
        ("destroyed_or_heavily_damaged_households", f"{estimated_households}", "households"),
        ("detected_scarp_lon", f"{centroid_coords[0]:.5f}", "deg"),
        ("detected_scarp_lat", f"{centroid_coords[1]:.5f}", "deg"),
    ]

    xml_blocks = "\n".join(
        f"<RESULT><VARIABLE_NAME>{k}</VARIABLE_NAME><VALUE>{v}</VALUE><UNITS>{u}</UNITS></RESULT>"
        for k, v, u in results
    )

    m = geemap.Map()
    m.set_center(centroid_coords[0], centroid_coords[1], 16)
    m.add_layer(
        s2_post.select(["B4", "B3", "B2"]).multiply(0.0001),
        {"min": 0.02, "max": 0.25},
        "Post-Event Sentinel-2 RGB (Spring/Summer 2018)",
    )
    m.add_layer(
        dndvi.clip(local_landslide_zone),
        {"min": -0.4, "max": 0.1, "palette": ["d7191c", "fdae61", "ffffbf", "a6d96a"]},
        "Sentinel-2 dNDVI (2018 - 2017)",
    )
    m.add_layer(
        dvv_abs.clip(local_landslide_zone),
        {"min": 0, "max": 10, "palette": ["ffffff", "feb24c", "f03b20"]},
        "Co-event S1 |dVV| (dB)",
    )
    m.add_layer(landslide_body_mask, {"palette": ["ff00ff"]}, "Oracle Displaced Landslide Body")

    return xml_blocks, m
