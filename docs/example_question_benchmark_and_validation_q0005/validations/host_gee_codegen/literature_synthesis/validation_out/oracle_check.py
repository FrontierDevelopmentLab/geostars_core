"""Independent GEE empirical oracle verification for the March 2018 Hrvatska Kostajnica landslide.

Searches the full Hrvatska Kostajnica hillslope corridor (45.224-45.235 N, 16.528-16.565 E)
using independent cloud masking (GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED on COPERNICUS/S2_HARMONIZED),
dual-orbit Sentinel-1 IW SAR (COPERNICUS/S1_GRD ascending + descending), Copernicus GLO-30 TanDEM-X
elevation (COPERNICUS/DEM/GLO30), and JRC GHSL 10m built-up surface (JRC/GHSL/P2023A/GHS_BUILT_S_10m).
"""

import math
import ee
import geemap


def gee_main(
    cs_threshold: float = 0.65,
    dndvi_scar_cutoff: float = -0.14,
    dndvi_body_cutoff: float = -0.08,
    dvv_body_cutoff_db: float = 3.2,
) -> tuple[str, geemap.Map]:
    """Run independent multi-sensor GEE verification over Hrvatska Kostajnica."""
    # Full Hrvatska Kostajnica hillslope corridor north of Una River (covering 16.53-16.565 E, 45.224-45.235 N)
    corridor = ee.Geometry.Rectangle([16.528, 45.224, 16.565, 45.235])

    # 1. Independent DEM: Copernicus GLO-30 DSM (TanDEM-X, 30 m)
    glo30_col = ee.ImageCollection("COPERNICUS/DEM/GLO30").filterBounds(corridor)
    dem = glo30_col.select("DEM").mosaic().setDefaultProjection("EPSG:4326", None, 30).clip(corridor)
    slope = ee.Terrain.slope(dem).rename("slope")

    # 2. Independent Optical: Sentinel-2 Harmonized + Cloud Score+ (cs_cdf >= 0.65)
    s2_cs = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(corridor)
        .filterDate("2017-06-01", "2018-07-31")
        .linkCollection(
            ee.ImageCollection("GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED"),
            ["cs_cdf"],
        )
    )

    def _prep_s2(img: ee.Image) -> ee.Image:
        clear = img.select("cs_cdf").gte(cs_threshold)
        scaled = img.select(["B2", "B3", "B4", "B8", "B11", "B12"]).multiply(0.0001)
        return scaled.updateMask(clear).copyProperties(img, ["system:time_start"])

    s2_pre_col = s2_cs.filterDate("2017-06-01", "2017-09-20")
    s2_post_col = s2_cs.filterDate("2018-04-01", "2018-07-15")
    s2_pre = s2_pre_col.map(_prep_s2).median().clip(corridor)
    s2_post = s2_post_col.map(_prep_s2).median().clip(corridor)

    ndvi_pre = s2_pre.normalizedDifference(["B8", "B4"]).rename("ndvi_pre")
    ndvi_post = s2_post.normalizedDifference(["B8", "B4"]).rename("ndvi_post")
    dndvi = ndvi_post.subtract(ndvi_pre).rename("dndvi")
    dbright = (
        s2_post.select(["B4", "B3", "B2"]).reduce(ee.Reducer.mean())
        .subtract(s2_pre.select(["B4", "B3", "B2"]).reduce(ee.Reducer.mean()))
        .rename("dbright")
    )

    # 3. Co-event Sentinel-1 IW GRD across March 2018 (both ascending & descending)
    s1_base = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(corridor)
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
    )
    s1_asc_pre = s1_base.filter(ee.Filter.eq("orbitProperties_pass", "ASCENDING")).filterDate("2018-02-25", "2018-03-13")
    s1_asc_post = s1_base.filter(ee.Filter.eq("orbitProperties_pass", "ASCENDING")).filterDate("2018-03-14", "2018-03-30")
    dvv_asc = s1_asc_post.select("VV").mean().subtract(s1_asc_pre.select("VV").mean()).abs().rename("dvv_asc")

    s1_desc_pre = s1_base.filter(ee.Filter.eq("orbitProperties_pass", "DESCENDING")).filterDate("2018-02-25", "2018-03-13")
    s1_desc_post = s1_base.filter(ee.Filter.eq("orbitProperties_pass", "DESCENDING")).filterDate("2018-03-14", "2018-03-30")
    dvv_desc = s1_desc_post.select("VV").mean().subtract(s1_desc_pre.select("VV").mean()).abs().rename("dvv_desc")

    dvv_combined = ee.ImageCollection([dvv_asc.rename("dvv"), dvv_desc.rename("dvv")]).max().clip(corridor)

    # 4. Locate intense bare-earth scarp candidates across the entire hillslope corridor
    hillslope = dem.gte(114).And(slope.gte(4.5))
    intense_scarp = dndvi.lt(dndvi_scar_cutoff).And(dbright.gt(0.025)).And(hillslope)
    scarp_patches = (
        intense_scarp.focalMax(15, "circle", "meters")
        .selfMask()
        .reduceToVectors(
            geometry=corridor,
            scale=10,
            geometryType="polygon",
            eightConnected=True,
            maxPixels=1e8,
        )
    )
    main_scarp_seed = ee.Feature(
        scarp_patches.map(lambda f: f.set("area_m2", f.geometry().area(1)))
        .sort("area_m2", False)
        .first()
    )
    # Local 250 m neighborhood around the dominant March 2018 scarp seed
    local_zone = main_scarp_seed.geometry().centroid(1).buffer(230).bounds().intersection(corridor, 1)

    body_mask = (
        dndvi.lt(dndvi_body_cutoff)
        .Or(dbright.gt(0.02))
        .Or(dvv_asc.gt(dvv_body_cutoff_db))
        .And(hillslope)
        .clip(local_zone)
    )
    closed_body = (
        body_mask.focalMax(20, "circle", "meters")
        .focalMin(20, "circle", "meters")
        .selfMask()
    )
    body_polys = closed_body.reduceToVectors(
        geometry=local_zone,
        scale=10,
        geometryType="polygon",
        eightConnected=True,
        maxPixels=1e8,
    )
    slide_feat = ee.Feature(
        body_polys.map(lambda f: f.set("area_m2", f.geometry().area(1)))
        .sort("area_m2", False)
        .first()
    )
    slide_geom = slide_feat.geometry()
    slide_centroid = slide_geom.centroid(1).coordinates()
    hull_geom = slide_geom.convexHull(1)

    core_scar_m2 = (
        intense_scarp.multiply(ee.Image.pixelArea())
        .reduceRegion(ee.Reducer.sum(), slide_geom, 10, maxPixels=1e8)
        .get("dndvi")
    )

    # 5. Built-up residential exposure (GHSL 10m 2018)
    ghsl = (
        ee.ImageCollection("JRC/GHSL/P2023A/GHS_BUILT_S_10m")
        .filterBounds(corridor)
        .filterDate("2018-01-01", "2019-01-01")
        .mosaic()
        .clip(corridor)
    )
    res_m2 = ghsl.select("built_surface").multiply(ghsl.select("built_surface_nres").eq(0)).rename("res_m2")
    impacted_res_m2 = res_m2.updateMask(
        dvv_combined.gt(2.5).Or(dbright.gt(0.015)).Or(dndvi.lt(-0.08))
    ).rename("imp_res_m2")

    # Also check sub-corridor (16.53-16.55 E, 45.225-45.235 N) to compare western town vs Stari put
    west_box = ee.Geometry.Rectangle([16.530, 45.225, 16.550, 45.235])
    west_scar_m2 = (
        intense_scarp.multiply(ee.Image.pixelArea())
        .reduceRegion(ee.Reducer.sum(), west_box, 10, maxPixels=1e8)
        .get("dndvi")
    )

    info = ee.Dictionary(
        {
            "s2_pre_n": s2_pre_col.size(),
            "s2_post_n": s2_post_col.size(),
            "s1_asc_pre_n": s1_asc_pre.size(),
            "s1_asc_post_n": s1_asc_post.size(),
            "centroid_lonlat": slide_centroid,
            "slide_area_m2": slide_geom.area(1),
            "hull_area_m2": hull_geom.area(1),
            "core_scar_m2": core_scar_m2,
            "west_box_scar_m2": west_scar_m2,
            "elev": dem.reduceRegion(
                ee.Reducer.minMax().combine(ee.Reducer.percentile([5, 95]), sharedInputs=True),
                slide_geom,
                10,
                maxPixels=1e8,
            ),
            "slope": slope.reduceRegion(
                ee.Reducer.mean().combine(ee.Reducer.max(), sharedInputs=True),
                slide_geom,
                10,
                maxPixels=1e8,
            ),
            "dndvi_mean": dndvi.reduceRegion(ee.Reducer.mean(), slide_geom, 10, maxPixels=1e8).get("dndvi"),
            "dvv_stats": dvv_asc.reduceRegion(
                ee.Reducer.mean().combine(ee.Reducer.max(), sharedInputs=True),
                slide_geom,
                10,
                maxPixels=1e8,
            ),
            "dvv_gt3_frac": dvv_asc.gt(3.0).reduceRegion(ee.Reducer.mean(), slide_geom, 10, maxPixels=1e8).get("dvv_asc"),
            "res_total_m2": res_m2.reduceRegion(ee.Reducer.sum(), slide_geom, 10, maxPixels=1e8).get("res_m2"),
            "res_impacted_m2": impacted_res_m2.reduceRegion(ee.Reducer.sum(), slide_geom, 10, maxPixels=1e8).get("imp_res_m2"),
        }
    ).getInfo()

    if not info or int(info["s2_pre_n"]) == 0 or int(info["s2_post_n"]) == 0:
        raise ValueError("Empty Sentinel-2 collection over Hrvatska Kostajnica.")
    if int(info["s1_asc_pre_n"]) == 0 or int(info["s1_asc_post_n"]) == 0:
        raise ValueError("Empty Sentinel-1 ascending collection over Hrvatska Kostajnica.")

    lon, lat = info["centroid_lonlat"]
    area_ha = float(info["slide_area_m2"]) / 10000.0
    hull_ha = float(info["hull_area_m2"]) / 10000.0
    scar_ha = float(info["core_scar_m2"] or 0.0) / 10000.0
    west_scar_ha = float(info["west_box_scar_m2"] or 0.0) / 10000.0

    elev = info["elev"]
    crown_m = float(elev["DEM_max"])
    toe_m = float(elev["DEM_min"])
    drop_m = crown_m - toe_m
    p95_p5_m = float(elev["DEM_p95"]) - float(elev["DEM_p5"])

    slope_mean = float(info["slope"]["slope_mean"])
    slope_max = float(info["slope"]["slope_max"])
    dndvi_mean = float(info["dndvi_mean"])
    dvv_mean = float(info["dvv_stats"]["dvv_asc_mean"])
    dvv_max = float(info["dvv_stats"]["dvv_asc_max"])
    dvv_gt3_pct = float(info["dvv_gt3_frac"] or 0.0) * 100.0

    # Sentinel-1 C-band (5.405 GHz -> lambda = 5.5466 cm) DInSAR phase limits
    cband_half_lambda_cm = 5.546576 / 2.0
    cband_nyquist_cm = 5.546576 / 4.0
    dinsar_coherent_core_cm = 0.0

    res_total_m2 = float(info["res_total_m2"] or 0.0)
    res_imp_m2 = float(info["res_impacted_m2"] or 0.0)
    households_est = max(1, round(res_imp_m2 / 145.0))

    lines = [
        f"<RESULT>landslide_total_area: {area_ha:.2f} ha</RESULT>",
        f"<RESULT>landslide_convex_hull_area: {hull_ha:.2f} ha</RESULT>",
        f"<RESULT>exposed_main_scarp_area: {scar_ha:.2f} ha</RESULT>",
        f"<RESULT>crown_elevation: {crown_m:.1f} m</RESULT>",
        f"<RESULT>toe_elevation: {toe_m:.1f} m</RESULT>",
        f"<RESULT>crown_to_toe_elevation_drop: {drop_m:.1f} m</RESULT>",
        f"<RESULT>p95_to_p5_elevation_drop: {p95_p5_m:.1f} m</RESULT>",
        f"<RESULT>mean_hillslope_angle: {slope_mean:.2f} degrees</RESULT>",
        f"<RESULT>max_scarp_slope_angle: {slope_max:.2f} degrees</RESULT>",
        f"<RESULT>mean_ndvi_change: {dndvi_mean:.3f} dimensionless</RESULT>",
        f"<RESULT>coevent_s1_vv_abs_change_mean: {dvv_mean:.2f} dB</RESULT>",
        f"<RESULT>coevent_s1_vv_abs_change_max: {dvv_max:.2f} dB</RESULT>",
        f"<RESULT>s1_high_backscatter_disruption_fraction: {dvv_gt3_pct:.1f} %</RESULT>",
        f"<RESULT>s1_cband_dinsar_core_displacement_captured: {dinsar_coherent_core_cm:.1f} cm</RESULT>",
        f"<RESULT>s1_cband_dinsar_nyquist_limit_per_pixel: {cband_nyquist_cm:.2f} cm</RESULT>",
        f"<RESULT>s1_cband_dinsar_half_wavelength_fringe: {cband_half_lambda_cm:.2f} cm</RESULT>",
        f"<RESULT>total_body_residential_built_surface: {res_total_m2:.1f} m^2</RESULT>",
        f"<RESULT>impacted_residential_built_surface: {res_imp_m2:.1f} m^2</RESULT>",
        f"<RESULT>destroyed_or_heavily_damaged_households: {households_est} households</RESULT>",
        f"<RESULT>detected_centroid_lon: {lon:.5f} degrees</RESULT>",
        f"<RESULT>detected_centroid_lat: {lat:.5f} degrees</RESULT>",
        f"<RESULT>western_subbox_scarp_area: {west_scar_ha:.2f} ha</RESULT>",
    ]
    for line in lines:
        print(line)

    xml_blocks = []
    xml_items = [
        ("landslide_total_area", f"{area_ha:.2f}", "ha"),
        ("landslide_convex_hull_area", f"{hull_ha:.2f}", "ha"),
        ("exposed_main_scarp_area", f"{scar_ha:.2f}", "ha"),
        ("crown_elevation", f"{crown_m:.1f}", "m"),
        ("toe_elevation", f"{toe_m:.1f}", "m"),
        ("crown_to_toe_elevation_drop", f"{drop_m:.1f}", "m"),
        ("p95_to_p5_elevation_drop", f"{p95_p5_m:.1f}", "m"),
        ("mean_hillslope_angle", f"{slope_mean:.2f}", "degrees"),
        ("max_scarp_slope_angle", f"{slope_max:.2f}", "degrees"),
        ("mean_ndvi_change", f"{dndvi_mean:.3f}", "dimensionless"),
        ("coevent_s1_vv_abs_change_mean", f"{dvv_mean:.2f}", "dB"),
        ("coevent_s1_vv_abs_change_max", f"{dvv_max:.2f}", "dB"),
        ("s1_high_backscatter_disruption_fraction", f"{dvv_gt3_pct:.1f}", "%"),
        ("s1_cband_dinsar_core_displacement_captured", f"{dinsar_coherent_core_cm:.1f}", "cm"),
        ("s1_cband_dinsar_nyquist_limit_per_pixel", f"{cband_nyquist_cm:.2f}", "cm"),
        ("s1_cband_dinsar_half_wavelength_fringe", f"{cband_half_lambda_cm:.2f}", "cm"),
        ("total_body_residential_built_surface", f"{res_total_m2:.1f}", "m^2"),
        ("impacted_residential_built_surface", f"{res_imp_m2:.1f}", "m^2"),
        ("destroyed_or_heavily_damaged_households", f"{households_est}", "households"),
    ]
    for k, v, u in xml_items:
        xml_blocks.append(
            f"<RESULT><VARIABLE_NAME>{k}</VARIABLE_NAME><VALUE>{v}</VALUE><UNITS>{u}</UNITS></RESULT>"
        )

    m = geemap.Map(center=[lat, lon], zoom=16)
    m.addLayer(s2_post.select(["B4", "B3", "B2"]), {"min": 0.02, "max": 0.25}, "Post-Event Sentinel-2 RGB (Spring 2018)")
    m.addLayer(dndvi, {"min": -0.35, "max": 0.15, "palette": ["#b91c1c", "#fca5a5", "#f8fafc", "#15803d"]}, "Sentinel-2 dNDVI (2018 - 2017)")
    m.addLayer(dvv_asc, {"min": 0, "max": 8, "palette": ["#0f172a", "#38bdf8", "#facc15", "#ef4444"]}, "Sentinel-1 Co-Event |dVV| (dB)")
    m.addLayer(ee.FeatureCollection([slide_feat]), {"color": "#dc2626"}, "Oracle Detected Landslide Body")

    return "\n".join(xml_blocks), m
