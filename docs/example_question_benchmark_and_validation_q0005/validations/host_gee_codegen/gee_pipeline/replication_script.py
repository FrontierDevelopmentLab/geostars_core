"""Independent GEE replication and parametric sensitivity runner for q0005 (Hrvatska Kostajnica landslide)."""

import math
import ee
import geemap


def _clean_s2_sr(img: ee.Image) -> ee.Image:
    """Mask clouds/shadows/cirrus/snow via QA60 + SCL and scale optical reflectance by 0.0001."""
    qa60 = img.select("QA60")
    qa_ok = qa60.bitwiseAnd(1 << 10).eq(0).And(qa60.bitwiseAnd(1 << 11).eq(0))
    scl = img.select("SCL")
    scl_ok = (
        scl.neq(1)
        .And(scl.neq(3))
        .And(scl.neq(8))
        .And(scl.neq(9))
        .And(scl.neq(10))
        .And(scl.neq(11))
    )
    scaled = img.select(["B2", "B3", "B4", "B8", "B11", "B12"]).multiply(0.0001)
    return scaled.updateMask(qa_ok.And(scl_ok)).copyProperties(img, ["system:time_start"])


def _fmt_result(name: str, val: str, units: str) -> str:
    return (
        "<RESULT>\n"
        f"  <VARIABLE_NAME>{name}</VARIABLE_NAME>\n"
        f"  <VALUE>{val}</VALUE>\n"
        f"  <UNITS>{units}</UNITS>\n"
        "</RESULT>"
    )


def gee_main(
    west: float = 16.5580,
    south: float = 45.2272,
    east: float = 16.5622,
    north: float = 45.2300,
    s2_pre_start: str = "2017-05-01",
    s2_pre_end: str = "2017-09-30",
    s2_post_start: str = "2018-04-01",
    s2_post_end: str = "2018-06-30",
    s1_pre_start: str = "2018-03-01",
    s1_pre_end: str = "2018-03-12",
    s1_post_start: str = "2018-03-14",
    s1_post_end: str = "2018-03-25",
    cloud_pct_max: float = 20.0,
    dndvi_body_thresh: float = -0.08,
    dred_body_thresh: float = 0.02,
    dvv_body_thresh: float = 3.5,
    closing_radius_m: float = 20.0,
    household_footprint_m2: float = 140.0,
    dem_dataset_id: str = "USGS/SRTMGL1_003",
    dem_band: str = "elevation",
) -> tuple[str, geemap.Map]:
    """Execute independent GEE multi-sensor analysis of the March 2018 Stari put landslide."""
    aoi = ee.Geometry.Rectangle([west, south, east, north])

    # 1. Pre/post Sentinel-2 Level-2A surface reflectance composites
    s2_pre_ic = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(aoi)
        .filterDate(s2_pre_start, s2_pre_end)
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", cloud_pct_max))
    )
    s2_post_ic = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(aoi)
        .filterDate(s2_post_start, s2_post_end)
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", cloud_pct_max))
    )

    s2_pre_comp = s2_pre_ic.map(_clean_s2_sr).median().clip(aoi)
    s2_post_comp = s2_post_ic.map(_clean_s2_sr).median().clip(aoi)

    ndvi_pre = s2_pre_comp.normalizedDifference(["B8", "B4"]).rename("ndvi_pre")
    ndvi_post = s2_post_comp.normalizedDifference(["B8", "B4"]).rename("ndvi_post")
    dndvi = ndvi_post.subtract(ndvi_pre).rename("dndvi")
    dred = s2_post_comp.select("B4").subtract(s2_pre_comp.select("B4")).rename("dred")

    # 2. Co-event Sentinel-1 IW ascending VV/VH GRD backscatter
    s1_base = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(aoi)
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.eq("orbitProperties_pass", "ASCENDING"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VH"))
    )
    s1_pre_ic = s1_base.filterDate(s1_pre_start, s1_pre_end)
    s1_post_ic = s1_base.filterDate(s1_post_start, s1_post_end)

    s1_pre_mean = s1_pre_ic.select(["VV", "VH"]).mean().clip(aoi)
    s1_post_mean = s1_post_ic.select(["VV", "VH"]).mean().clip(aoi)
    dvv_abs = s1_post_mean.select("VV").subtract(s1_pre_mean.select("VV")).abs().rename("dvv_abs")

    # 3. Digital elevation model (SRTM 30 m default, or Copernicus GLO-30 ImageCollection for substitution)
    if dem_dataset_id == "COPERNICUS/DEM/GLO30":
        dem_img = (
            ee.ImageCollection("COPERNICUS/DEM/GLO30")
            .filterBounds(aoi)
            .select(dem_band)
            .mosaic()
            .rename("elevation")
            .clip(aoi)
        )
        slope_img = (
            ee.ImageCollection("COPERNICUS/DEM/GLO30")
            .filterBounds(aoi)
            .select(dem_band)
            .map(lambda im: ee.Terrain.slope(im))
            .mosaic()
            .rename("slope")
            .clip(aoi)
        )
    else:
        dem_img = ee.Image(dem_dataset_id).select(dem_band).rename("elevation").clip(aoi)
        slope_img = ee.Terrain.slope(dem_img).rename("slope")

    # 4. Hillslope conditioning, scarp mask, morphological closing, largest polygon
    hillslope = dem_img.gte(116).And(slope_img.gte(4))
    scar_mask = dndvi.lt(-0.15).And(dred.gt(0.02)).And(hillslope).rename("scar")
    disturbance = (
        dndvi.lt(dndvi_body_thresh)
        .Or(dred.gt(dred_body_thresh))
        .Or(dvv_abs.gt(dvv_body_thresh))
        .And(hillslope)
    )
    closed_mask = (
        disturbance.focalMax(closing_radius_m, "circle", "meters")
        .focalMin(closing_radius_m, "circle", "meters")
        .clip(aoi)
    )

    polygons = closed_mask.selfMask().reduceToVectors(
        geometry=aoi,
        scale=10,
        geometryType="polygon",
        eightConnected=True,
        maxPixels=1e8,
    )
    poly_count = int(polygons.size().getInfo())
    if poly_count == 0:
        raise ValueError("No landslide polygon detected inside AOI under current thresholds.")

    main_poly_feat = ee.Feature(
        polygons.map(lambda f: f.set("area_m2", f.geometry().area(1)))
        .sort("area_m2", False)
        .first()
    )
    poly_geom = main_poly_feat.geometry()
    hull_geom = poly_geom.convexHull(1)

    scar_area_m2_obj = (
        scar_mask.multiply(ee.Image.pixelArea())
        .reduceRegion(ee.Reducer.sum(), poly_geom, 10, maxPixels=1e8)
        .get("scar")
    )

    # 5. GHSL 10 m 2018 residential built-up exposure
    ghsl_ic = (
        ee.ImageCollection("JRC/GHSL/P2023A/GHS_BUILT_S_10m")
        .filterBounds(aoi)
        .filterDate("2018-01-01", "2019-01-01")
    )
    ghsl_mosaic = ghsl_ic.mosaic().clip(aoi)
    res_m2 = (
        ghsl_mosaic.select("built_surface")
        .multiply(ghsl_mosaic.select("built_surface_nres").eq(0))
        .rename("res_m2")
    )
    impact_res_m2 = res_m2.updateMask(
        dvv_abs.gt(2.5).Or(dred.gt(0.015)).Or(dndvi.lt(dndvi_body_thresh))
    ).rename("impact_res_m2")

    raw = ee.Dictionary(
        {
            "n_s2_pre": s2_pre_ic.size(),
            "n_s2_post": s2_post_ic.size(),
            "n_s1_pre": s1_pre_ic.size(),
            "n_s1_post": s1_post_ic.size(),
            "n_ghsl": ghsl_ic.size(),
            "poly_area_m2": poly_geom.area(1),
            "hull_area_m2": hull_geom.area(1),
            "scar_area_m2": scar_area_m2_obj,
            "elev": dem_img.reduceRegion(
                reducer=ee.Reducer.minMax().combine(
                    ee.Reducer.percentile([5, 95]), sharedInputs=True
                ),
                geometry=poly_geom,
                scale=10,
                maxPixels=1e8,
            ),
            "slope": slope_img.reduceRegion(
                reducer=ee.Reducer.mean().combine(ee.Reducer.max(), sharedInputs=True),
                geometry=poly_geom,
                scale=10,
                maxPixels=1e8,
            ),
            "opt": dndvi.reduceRegion(
                reducer=ee.Reducer.mean(),
                geometry=poly_geom,
                scale=10,
                maxPixels=1e8,
            ),
            "sar": dvv_abs.reduceRegion(
                reducer=ee.Reducer.mean().combine(ee.Reducer.max(), sharedInputs=True),
                geometry=poly_geom,
                scale=10,
                maxPixels=1e8,
            ),
            "sar_gt3_frac": dvv_abs.gt(3.0)
            .reduceRegion(ee.Reducer.mean(), poly_geom, 10, maxPixels=1e8)
            .get("dvv_abs"),
            "res_total_m2": res_m2.reduceRegion(
                ee.Reducer.sum(), poly_geom, 10, maxPixels=1e8
            ).get("res_m2"),
            "res_impact_m2": impact_res_m2.reduceRegion(
                ee.Reducer.sum(), poly_geom, 10, maxPixels=1e8
            ).get("impact_res_m2"),
        }
    ).getInfo()

    if int(raw["n_s2_pre"]) == 0 or int(raw["n_s2_post"]) == 0:
        raise ValueError("Sentinel-2 SR collection is empty for one or both periods.")
    if int(raw["n_s1_pre"]) == 0 or int(raw["n_s1_post"]) == 0:
        raise ValueError("Sentinel-1 GRD collection is empty for one or both co-event windows.")
    if int(raw["n_ghsl"]) == 0:
        raise ValueError("GHSL 10m built-up collection is empty for AOI.")

    area_ha = float(raw["poly_area_m2"]) / 10000.0
    hull_ha = float(raw["hull_area_m2"]) / 10000.0
    scar_ha = float(raw["scar_area_m2"] or 0.0) / 10000.0

    elev_d = raw["elev"]
    crown_m = float(elev_d["elevation_max"])
    toe_m = float(elev_d["elevation_min"])
    drop_m = crown_m - toe_m
    p95_p5_m = float(elev_d["elevation_p95"]) - float(elev_d["elevation_p5"])

    slope_mean = float(raw["slope"]["slope_mean"])
    slope_max = float(raw["slope"]["slope_max"])
    scarp_drop_m = 20.0 * math.tan(math.radians(slope_max))

    dndvi_mean = float(raw["opt"]["dndvi"])
    dvv_mean = float(raw["sar"]["dvv_abs_mean"])
    dvv_max = float(raw["sar"]["dvv_abs_max"])
    sar_pct = float(raw["sar_gt3_frac"] or 0.0) * 100.0

    wavelength_cm = 5.546576
    fringe_cm = wavelength_cm / 2.0
    nyquist_cm = wavelength_cm / 4.0
    core_dinsar_cm = 0.0

    res_total = float(raw["res_total_m2"] or 0.0)
    res_impact = float(raw["res_impact_m2"] or 0.0)
    households = max(1, round(res_impact / household_footprint_m2))

    blocks = [
        _fmt_result("landslide_total_area", f"{area_ha:.2f}", "ha"),
        _fmt_result("landslide_convex_hull_area", f"{hull_ha:.2f}", "ha"),
        _fmt_result("exposed_main_scarp_area", f"{scar_ha:.2f}", "ha"),
        _fmt_result("crown_elevation", f"{crown_m:.1f}", "m"),
        _fmt_result("toe_elevation", f"{toe_m:.1f}", "m"),
        _fmt_result("crown_to_toe_elevation_drop", f"{drop_m:.1f}", "m"),
        _fmt_result("p95_to_p5_elevation_drop", f"{p95_p5_m:.1f}", "m"),
        _fmt_result("estimated_main_scarp_vertical_drop", f"{scarp_drop_m:.1f}", "m"),
        _fmt_result("mean_hillslope_angle", f"{slope_mean:.2f}", "degrees"),
        _fmt_result("max_scarp_slope_angle", f"{slope_max:.2f}", "degrees"),
        _fmt_result("mean_ndvi_change", f"{dndvi_mean:.3f}", "dimensionless"),
        _fmt_result("coevent_s1_vv_abs_change_mean", f"{dvv_mean:.2f}", "dB"),
        _fmt_result("coevent_s1_vv_abs_change_max", f"{dvv_max:.2f}", "dB"),
        _fmt_result("s1_high_backscatter_disruption_fraction", f"{sar_pct:.1f}", "percentage"),
        _fmt_result("s1_cband_dinsar_core_displacement_captured", f"{core_dinsar_cm:.1f}", "cm"),
        _fmt_result("s1_cband_dinsar_nyquist_limit_per_pixel", f"{nyquist_cm:.2f}", "cm"),
        _fmt_result("s1_cband_dinsar_half_wavelength_fringe", f"{fringe_cm:.2f}", "cm"),
        _fmt_result("total_body_residential_built_surface", f"{res_total:.1f}", "m^2"),
        _fmt_result("impacted_residential_built_surface", f"{res_impact:.1f}", "m^2"),
        _fmt_result("destroyed_or_heavily_damaged_households", f"{households}", "households"),
    ]
    result_xml = "\n".join(blocks)

    m = geemap.Map(center=[(south + north) / 2.0, (west + east) / 2.0], zoom=16)
    m.addLayer(
        s2_post_comp.select(["B4", "B3", "B2"]),
        {"min": 0.02, "max": 0.25},
        "Post-Event Sentinel-2 RGB (Apr-Jun 2018)",
    )
    m.addLayer(
        dndvi,
        {"min": -0.35, "max": 0.15, "palette": ["#b91c1c", "#fca5a5", "#f8fafc", "#15803d"]},
        "NDVI Change (Post - Pre)",
    )
    m.addLayer(
        dvv_abs,
        {"min": 0.0, "max": 8.0, "palette": ["#0f172a", "#38bdf8", "#facc15", "#ef4444"]},
        "Co-event Sentinel-1 |dVV| (dB)",
    )
    m.addLayer(
        impact_res_m2.selfMask(),
        {"min": 1.0, "max": 80.0, "palette": ["#fb923c", "#dc2626"]},
        "Impacted GHSL Residential Built-up (m2/px)",
    )
    m.addLayer(
        ee.FeatureCollection([main_poly_feat]).style(
            color="#ef4444", fillColor="00000000", width=2
        ),
        {},
        "Delineated Stari put Landslide Polygon",
    )

    return result_xml, m
