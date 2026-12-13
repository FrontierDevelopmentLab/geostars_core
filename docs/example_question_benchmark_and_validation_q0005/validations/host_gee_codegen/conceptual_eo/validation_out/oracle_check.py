import ee
import geemap


def _mask_s2_clouds(img: ee.Image) -> ee.Image:
    qa = img.select("QA60")
    cloud_mask = qa.bitwiseAnd(1 << 10).eq(0).And(qa.bitwiseAnd(1 << 11).eq(0))
    scaled = img.select(["B2", "B3", "B4", "B8", "B11"]).multiply(0.0001)
    ndvi = scaled.normalizedDifference(["B8", "B4"]).rename("NDVI")
    bsi = (
        scaled.select("B11")
        .add(scaled.select("B4"))
        .subtract(scaled.select("B8").add(scaled.select("B2")))
        .divide(
            scaled.select("B11")
            .add(scaled.select("B4"))
            .add(scaled.select("B8").add(scaled.select("B2")))
            .add(1e-6)
        )
        .rename("BSI")
    )
    return scaled.addBands([ndvi, bsi]).updateMask(cloud_mask)


def gee_main(
    dndvi_threshold: float = -0.06,
    dbsi_threshold: float = 0.04,
    household_footprint_m2: float = 135.0,
) -> tuple[str, geemap.Map]:
    # Stari put & SE slope of Kubarnovo brdo in Hrvatska Kostajnica, Croatia
    slide_center = ee.Geometry.Point([16.5594, 45.2280])
    aoi = ee.Geometry.Rectangle([16.5555, 45.2255, 16.5630, 45.2305])

    # 1. Copernicus GLO-30 DEM (reprojected to UTM 33N at 30 m for terrain derivatives)
    dem_col = ee.ImageCollection("COPERNICUS/DEM/GLO30_2024_1").filterBounds(aoi).select("DEM")
    if dem_col.size().getInfo() == 0:
        raise ValueError("Empty Copernicus GLO-30 DEM collection over Hrvatska Kostajnica AOI")
    dem = dem_col.mosaic().setDefaultProjection("EPSG:32633", None, 30)
    slope = ee.Terrain.slope(dem).rename("slope")
    aspect = ee.Terrain.aspect(dem).rename("aspect")

    # 2. Pre-event (May-Sep 2017) vs Post-event (Apr-Aug 2018) Sentinel-2 L1C Harmonized (leaf-on snow-free)
    s2_pre_col = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2017-05-01", "2017-09-15")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 25))
        .map(_mask_s2_clouds)
    )
    s2_post_col = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2018-04-15", "2018-08-31")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 25))
        .map(_mask_s2_clouds)
    )
    if s2_pre_col.size().getInfo() == 0 or s2_post_col.size().getInfo() == 0:
        raise ValueError("Empty pre- or post-event Sentinel-2 collection")

    s2_pre = s2_pre_col.median()
    s2_post = s2_post_col.median()
    dndvi = s2_post.select("NDVI").subtract(s2_pre.select("NDVI")).rename("dNDVI")
    dbsi = s2_post.select("BSI").subtract(s2_pre.select("BSI")).rename("dBSI")

    # 3. Co-event 6-day Sentinel-1 IW VV GRD pairs immediately bracketing 13 March 2018 (same orbit pass)
    s1_base = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(aoi)
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .select("VV")
    )
    s1_pre_col = s1_base.filterDate("2018-03-06", "2018-03-13")
    s1_post_col = s1_base.filterDate("2018-03-14", "2018-03-21")
    if s1_pre_col.size().getInfo() == 0 or s1_post_col.size().getInfo() == 0:
        raise ValueError("Empty 6-day co-event Sentinel-1 IW VV collection")

    orbit_nums = s1_post_col.aggregate_array("relativeOrbitNumber_start").distinct().getInfo()
    dvv_images = []
    for orb in orbit_nums:
        pre_orb = s1_pre_col.filter(ee.Filter.eq("relativeOrbitNumber_start", orb))
        post_orb = s1_post_col.filter(ee.Filter.eq("relativeOrbitNumber_start", orb))
        if pre_orb.size().getInfo() > 0 and post_orb.size().getInfo() > 0:
            pre_last = pre_orb.sort("system:time_start", False).first()
            post_first = post_orb.sort("system:time_start", True).first()
            dvv_images.append(post_first.subtract(pre_last).abs().rename("abs_dVV"))
    if not dvv_images:
        raise ValueError("No matching 6-day co-event Sentinel-1 relative orbit pairs found")
    coevent_abs_dvv = ee.ImageCollection(dvv_images).mean().rename("abs_dVV")

    # 4. Landslide body delineation on SE-facing slope of Kubarnovo brdo using snow-free optical disturbance
    se_hillslope = (
        dem.gte(112)
        .And(dem.lte(176))
        .And(slope.gte(5.0))
        .And(aspect.gte(55).And(aspect.lte(195)))
        .And(ee.Image.pixelLonLat().clip(slide_center.buffer(220)).select(0).mask())
    )
    optical_disturbed = dndvi.lte(dndvi_threshold).Or(dbsi.gte(dbsi_threshold))
    raw_slide = optical_disturbed.And(se_hillslope)

    # Morphological closing (25 m) to bridge rafted vegetated blocks inside rotational slide body
    closed_body = (
        raw_slide.focal_max(25, "circle", "meters")
        .focal_min(20, "circle", "meters")
        .And(se_hillslope)
        .selfMask()
    )
    connected = closed_body.reproject("EPSG:32633", None, 10).connectedPixelCount(512, True)
    landslide_mask = closed_body.updateMask(connected.gte(80))

    exposed_scarp_mask = landslide_mask.updateMask(
        dndvi.lte(-0.12).And(dbsi.gte(0.05))
    )

    vectors = landslide_mask.reduceToVectors(
        geometry=aoi,
        crs="EPSG:32633",
        scale=10,
        geometryType="polygon",
        eightConnected=True,
        maxPixels=1e8,
    )
    if vectors.size().getInfo() == 0:
        raise ValueError("No coherent landslide polygon detected on SE slope of Kubarnovo brdo")
    hull_geom = vectors.geometry().convexHull(1)

    pixel_area_ha = ee.Image.pixelArea().divide(10000.0)
    area_stats = (
        pixel_area_ha.updateMask(landslide_mask)
        .rename("body_ha")
        .addBands(pixel_area_ha.updateMask(exposed_scarp_mask).rename("scarp_ha"))
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=aoi,
            crs="EPSG:32633",
            scale=10,
            maxPixels=1e8,
        )
        .getInfo()
    )
    body_area_ha = float(area_stats["body_ha"] or 0.0)
    scarp_area_ha = float(area_stats["scarp_ha"] or 0.0)
    hull_area_ha = float(hull_geom.area(1).divide(10000.0).getInfo())

    # 5. Elevation drop and slope metrics across the delineated landslide body
    elev_stats = (
        dem.updateMask(landslide_mask)
        .reduceRegion(
            reducer=ee.Reducer.minMax().combine(
                ee.Reducer.percentile([5, 95]), sharedInputs=True
            ),
            geometry=aoi,
            crs="EPSG:32633",
            scale=10,
            maxPixels=1e8,
        )
        .getInfo()
    )
    crown_elev = float(elev_stats["DEM_max"])
    toe_elev = float(elev_stats["DEM_min"])
    elev_drop = crown_elev - toe_elev
    p95_p5_drop = float(elev_stats["DEM_p95"]) - float(elev_stats["DEM_p5"])

    slope_stats = (
        slope.updateMask(landslide_mask)
        .reduceRegion(
            reducer=ee.Reducer.mean().combine(ee.Reducer.max(), sharedInputs=True),
            geometry=aoi,
            crs="EPSG:32633",
            scale=10,
            maxPixels=1e8,
        )
        .getInfo()
    )
    mean_slope_deg = float(slope_stats["slope_mean"])
    max_slope_deg = float(slope_stats["slope_max"])

    # 6. Co-event 6-day Sentinel-1 backscatter disruption & C-band DInSAR physical phase limits
    s1_stats = (
        coevent_abs_dvv.updateMask(landslide_mask)
        .rename("dvv")
        .addBands(
            coevent_abs_dvv.gte(3.0)
            .updateMask(landslide_mask)
            .multiply(100.0)
            .rename("high_frac")
        )
        .addBands(dndvi.updateMask(landslide_mask).rename("dndvi"))
        .reduceRegion(
            reducer=ee.Reducer.mean().combine(ee.Reducer.max(), sharedInputs=True),
            geometry=aoi,
            crs="EPSG:32633",
            scale=10,
            maxPixels=1e8,
        )
        .getInfo()
    )
    dvv_mean = float(s1_stats["dvv_mean"])
    dvv_max = float(s1_stats["dvv_max"])
    high_disrupt_pct = float(s1_stats["high_frac_mean"])
    mean_dndvi_val = float(s1_stats["dndvi_mean"])

    # Sentinel-1 C-band radar carrier f = 5.405 GHz -> lambda = 5.546576 cm
    wavelength_cm = (299792458.0 / 5.405e9) * 100.0
    half_wavelength_fringe_cm = wavelength_cm / 2.0
    nyquist_limit_cm = wavelength_cm / 4.0
    dinsar_core_captured_cm = 0.0

    # 7. GHSL 2018 10 m residential built-up surface inside the landslide body & hull
    ghsl_col = ee.ImageCollection("JRC/GHSL/P2023A/GHS_BUILT_S_10m").filterBounds(aoi)
    if ghsl_col.size().getInfo() == 0:
        raise ValueError("Empty GHSL 10m built-up collection")
    ghsl = ghsl_col.mosaic()
    res_built = ghsl.select("built_surface").subtract(ghsl.select("built_surface_nres")).max(0)

    built_stats = (
        res_built.updateMask(landslide_mask)
        .rename("body_res_m2")
        .addBands(res_built.clip(hull_geom).rename("hull_res_m2"))
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=aoi,
            scale=10,
            maxPixels=1e8,
        )
        .getInfo()
    )
    body_res_m2 = float(built_stats["body_res_m2"] or 0.0)
    est_households = int(round(body_res_m2 / household_footprint_m2))

    # Format as `<RESULT>metric: value unit</RESULT>` matching prepare_oracle contract
    results = [
        ("landslide_total_area", f"{body_area_ha:.2f}", "ha"),
        ("landslide_convex_hull_area", f"{hull_area_ha:.2f}", "ha"),
        ("exposed_main_scarp_area", f"{scarp_area_ha:.2f}", "ha"),
        ("crown_elevation", f"{crown_elev:.1f}", "m"),
        ("toe_elevation", f"{toe_elev:.1f}", "m"),
        ("crown_to_toe_elevation_drop", f"{elev_drop:.1f}", "m"),
        ("p95_to_p5_elevation_drop", f"{p95_p5_drop:.1f}", "m"),
        ("mean_hillslope_angle", f"{mean_slope_deg:.2f}", "degrees"),
        ("max_scarp_slope_angle", f"{max_slope_deg:.2f}", "degrees"),
        ("mean_ndvi_change", f"{mean_dndvi_val:.3f}", "dimensionless"),
        ("coevent_s1_vv_abs_change_mean", f"{dvv_mean:.2f}", "dB"),
        ("coevent_s1_vv_abs_change_max", f"{dvv_max:.2f}", "dB"),
        ("s1_high_backscatter_disruption_fraction", f"{high_disrupt_pct:.1f}", "%"),
        ("s1_cband_dinsar_core_displacement_captured", f"{dinsar_core_captured_cm:.1f}", "cm"),
        ("s1_cband_dinsar_nyquist_limit_per_pixel", f"{nyquist_limit_cm:.2f}", "cm"),
        ("s1_cband_dinsar_half_wavelength_fringe", f"{half_wavelength_fringe_cm:.2f}", "cm"),
        ("impacted_residential_built_surface", f"{body_res_m2:.1f}", "m^2"),
        ("destroyed_or_heavily_damaged_households", f"{est_households}", "households"),
    ]
    result_xml = "\n".join(
        f"<RESULT><VARIABLE_NAME>{k}</VARIABLE_NAME><VALUE>{v}</VALUE><UNITS>{u}</UNITS></RESULT>"
        for k, v, u in results
    )

    m = geemap.Map(center=[45.2279, 16.5597], zoom=16)
    m.addLayer(s2_post.clip(aoi), {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.25}, "Post-Event S2 RGB (2018)")
    m.addLayer(dem.clip(aoi), {"min": 100, "max": 190, "palette": ["#1b7837", "#f7f7f7", "#762a83"]}, "GLO-30 DEM (m)")
    m.addLayer(coevent_abs_dvv.clip(aoi), {"min": 0, "max": 10, "palette": ["#ffffcc", "#fd8d3c", "#bd0026"]}, "Co-Event S1 |dVV| (dB)")
    m.addLayer(landslide_mask, {"palette": ["#ef4444"]}, "Delineated Landslide Body")
    m.addLayer(res_built.updateMask(res_built.gt(0)).clip(aoi), {"min": 0, "max": 80, "palette": ["#fde047", "#ca8a04"]}, "GHSL 10m Residential Built (m2)")
    return result_xml, m
