"""Independent Google Earth Engine oracle verification for q0005 (Hrvatska Kostajnica March 2018 landslide).

Uses an independent sensor/masking stack to cross-check geostars_gee_analysis's quantitative claims:
- Optical cloud screening via GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED (cs_cdf >= 0.65) paired with
  COPERNICUS/S2_SR_HARMONIZED for both the April 2017 vs April 2018 anniversary bare-scarp anchor
  and the summer 2017 vs spring 2018 disturbed hillslope body.
- Independent 30m terrain slope and vertical relief from NASA/NASADEM_HGT/001 alongside
  COPERNICUS/DEM/GLO30_2024_1 and USGS/SRTMGL1_003 across Hrvatska Kostajnica (45.222-45.238 N,
  16.525-16.568 E, encompassing both western town center 16.53-16.55 E and Kubarnovo brdo-Stari put).
- Sentinel-1 C-band IW GRD (COPERNICUS/S1_GRD) Dec 2017-Mar 12, 2018 vs Mar 14-May 31, 2018
  ascending and descending VV backscatter disruption (dB).
- JRC GHSL 2018 10m residential built-up footprint, settlement clusters, and gridded population.
"""

from __future__ import annotations

import ee
import geemap


def gee_main(
    cs_threshold: float = 0.65,
    dndvi_body_cutoff: float = -0.10,
    dred_cutoff: float = 0.015,
    min_slope_deg: float = 6.0,
    toe_buffer_m: float = 45.0,
    house_footprint_m2: float = 140.0,
) -> tuple[str, geemap.Map]:
    """Execute independent GEE empirical verification over Hrvatska Kostajnica, Croatia."""
    aoi = ee.Geometry.Rectangle([16.525, 45.222, 16.568, 45.238])

    # 1. Independent terrain model: NASA NASADEM 30m + GLO-30 + SRTM
    nasadem = ee.Image("NASA/NASADEM_HGT/001").select("elevation")
    nasadem_proj = nasadem.projection()
    slope_nasadem = ee.Terrain.slope(nasadem.setDefaultProjection(nasadem_proj))

    glo30_col = ee.ImageCollection("COPERNICUS/DEM/GLO30_2024_1").filterBounds(aoi).select("DEM")
    if glo30_col.size().getInfo() == 0:
        raise ValueError("No COPERNICUS/DEM/GLO30_2024_1 coverage over Hrvatska Kostajnica.")
    dem_glo30 = glo30_col.mosaic().setDefaultProjection(glo30_col.first().projection())
    dem_srtm = ee.Image("USGS/SRTMGL1_003").select("elevation")

    # 2. Cloud Score+ harmonized Sentinel-2 L2A Surface Reflectance
    s2_cs = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(aoi)
        .linkCollection(
            ee.ImageCollection("GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED"),
            ["cs_cdf"],
        )
        .map(
            lambda img: img.updateMask(img.select("cs_cdf").gte(cs_threshold)).select(
                ["B2", "B3", "B4", "B8", "B11", "B12"]
            )
        )
    )

    anniv_pre_col = s2_cs.filterDate("2017-03-28", "2017-04-20")
    anniv_post_col = s2_cs.filterDate("2018-04-01", "2018-04-30")
    if anniv_pre_col.size().getInfo() == 0 or anniv_post_col.size().getInfo() == 0:
        raise ValueError("Empty Cloud Score+ Sentinel-2 SR April anniversary collection.")

    anniv_pre = anniv_pre_col.median()
    anniv_post = anniv_post_col.median()
    dndvi_anniv = anniv_post.normalizedDifference(["B8", "B4"]).subtract(
        anniv_pre.normalizedDifference(["B8", "B4"])
    )
    dred_anniv = anniv_post.select("B4").subtract(anniv_pre.select("B4")).multiply(0.0001)

    scarp_mask = (
        dndvi_anniv.lt(-0.08)
        .And(dred_anniv.gt(dred_cutoff))
        .And(slope_nasadem.gte(5.0))
        .focal_max(15.0, "circle", "meters")
        .focal_min(15.0, "circle", "meters")
        .selfMask()
    )
    scarp_fc = (
        scarp_mask.reduceToVectors(
            geometry=aoi,
            scale=10,
            geometryType="polygon",
            eightConnected=True,
            maxPixels=1e8,
        )
        .map(lambda f: f.set("area_ha", f.geometry().area(1).divide(10000.0)))
        .sort("area_ha", False)
    )
    if scarp_fc.size().getInfo() == 0:
        raise ValueError("No bare-soil landslide scarp detected in April anniversary S2_SR pair.")

    scarp_geom = ee.Feature(scarp_fc.first()).geometry()

    # 3. Full disturbed hillslope body (June-Aug 2017 vs late March-early May 2018)
    body_pre_col = s2_cs.filterDate("2017-06-01", "2017-09-01")
    body_post_col = s2_cs.filterDate("2018-03-25", "2018-05-10")
    if body_pre_col.size().getInfo() == 0 or body_post_col.size().getInfo() == 0:
        raise ValueError("Empty Cloud Score+ Sentinel-2 SR pre/post growing-season collection.")

    body_pre = body_pre_col.median()
    body_post = body_post_col.median()
    dndvi_body = body_post.normalizedDifference(["B8", "B4"]).subtract(
        body_pre.normalizedDifference(["B8", "B4"])
    )
    dred_body = body_post.select("B4").subtract(body_pre.select("B4")).multiply(0.0001)

    body_mask = (
        dndvi_body.lt(dndvi_body_cutoff)
        .And(dred_body.gt(dred_cutoff))
        .And(slope_nasadem.gte(min_slope_deg))
        .focal_max(10.0, "circle", "meters")
        .focal_min(10.0, "circle", "meters")
        .selfMask()
    )
    body_fc = (
        body_mask.reduceToVectors(
            geometry=aoi,
            scale=10,
            geometryType="polygon",
            eightConnected=True,
            maxPixels=1e8,
        )
        .filterBounds(scarp_geom)
        .map(lambda f: f.set("area_ha", f.geometry().area(1).divide(10000.0)))
        .sort("area_ha", False)
    )
    if body_fc.size().getInfo() == 0:
        raise ValueError("No disturbed landslide body polygon intersected the main scarp.")

    landslide_geom = ee.Feature(body_fc.first()).geometry()
    centroid_coords = landslide_geom.centroid(1).coordinates().getInfo()

    total_area_ha = float(landslide_geom.area(1).divide(10000.0).getInfo())
    bare_scarp_ha = float(scarp_geom.area(1).divide(10000.0).getInfo())
    scarp_hull_ha = float(scarp_geom.convexHull(1).area(1).divide(10000.0).getInfo())

    # 4. Elevation drop across GLO-30, SRTM, and NASADEM (units: m)
    elev_stats = (
        ee.Image.cat(
            [
                dem_glo30.rename("glo30"),
                dem_srtm.rename("srtm"),
                nasadem.rename("nasadem"),
            ]
        )
        .reduceRegion(
            reducer=ee.Reducer.minMax(),
            geometry=landslide_geom,
            scale=10,
            maxPixels=1e8,
        )
        .getInfo()
    )
    if elev_stats.get("glo30_max") is None:
        raise ValueError("DEM reduction returned None over oracle landslide geometry.")

    drop_glo30_m = float(elev_stats["glo30_max"]) - float(elev_stats["glo30_min"])
    drop_srtm_m = float(elev_stats["srtm_max"]) - float(elev_stats["srtm_min"])
    drop_nasadem_m = float(elev_stats["nasadem_max"]) - float(elev_stats["nasadem_min"])

    # 5. Sentinel-1 C-band IW GRD backscatter disruption (Dec 2017-Mar 12 2018 vs Mar 14-May 31 2018)
    s1_base = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(aoi)
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .select(["VV"])
    )
    s1_asc_pre = s1_base.filterDate("2017-12-01", "2018-03-12").filter(
        ee.Filter.eq("orbitProperties_pass", "ASCENDING")
    )
    s1_asc_post = s1_base.filterDate("2018-03-14", "2018-05-31").filter(
        ee.Filter.eq("orbitProperties_pass", "ASCENDING")
    )
    s1_desc_pre = s1_base.filterDate("2017-12-01", "2018-03-12").filter(
        ee.Filter.eq("orbitProperties_pass", "DESCENDING")
    )
    s1_desc_post = s1_base.filterDate("2018-03-14", "2018-05-31").filter(
        ee.Filter.eq("orbitProperties_pass", "DESCENDING")
    )
    if s1_asc_pre.size().getInfo() == 0 or s1_asc_post.size().getInfo() == 0:
        raise ValueError("Empty Sentinel-1 IW GRD collection over Hrvatska Kostajnica.")

    abs_vv_asc = s1_asc_post.mean().subtract(s1_asc_pre.mean()).abs().rename("abs_vv_asc")
    abs_vv_desc = s1_desc_post.mean().subtract(s1_desc_pre.mean()).abs().rename("abs_vv_desc")

    s1_stats = (
        ee.Image.cat([abs_vv_asc, abs_vv_desc])
        .reduceRegion(
            reducer=ee.Reducer.mean().combine(ee.Reducer.max(), sharedInputs=True),
            geometry=landslide_geom,
            scale=10,
            maxPixels=1e8,
        )
        .getInfo()
    )
    s1_asc_mean_db = float(s1_stats["abs_vv_asc_mean"])
    s1_desc_mean_db = float(s1_stats["abs_vv_desc_mean"])
    s1_asc_max_db = float(s1_stats["abs_vv_asc_max"])

    # 6. Residential household exposure via JRC GHSL 2018 10m & 100m layers
    built_s_col = (
        ee.ImageCollection("JRC/GHSL/P2023A/GHS_BUILT_S_10m")
        .filterBounds(aoi)
        .select(["built_surface", "built_surface_nres"])
    )
    built_s = built_s_col.mosaic().setDefaultProjection(built_s_col.first().projection())
    res_surface = built_s.select("built_surface").updateMask(
        built_s.select("built_surface_nres").eq(0)
    )

    built_c_col = (
        ee.ImageCollection("JRC/GHSL/P2023A/GHS_BUILT_C")
        .filterBounds(aoi)
        .select("built_characteristics")
    )
    built_c = built_c_col.mosaic().setDefaultProjection(built_c_col.first().projection())
    res_clusters_mask = built_c.gte(11).And(built_c.lte(15)).selfMask()

    pop_img = (
        ee.ImageCollection("JRC/GHSL/P2023A/GHS_POP")
        .filterBounds(aoi)
        .filterDate("2015-01-01", "2016-01-01")
        .select("population_count")
        .first()
    )

    downslope = dem_glo30.lte(float(elev_stats["glo30_max"]))
    impact_geom = landslide_geom.buffer(toe_buffer_m)

    res_m2_val = (
        res_surface.updateMask(downslope)
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=impact_geom,
            scale=10,
            maxPixels=1e8,
        )
        .get("built_surface")
        .getInfo()
    )
    if res_m2_val is None:
        raise ValueError("GHSL residential built_surface returned None.")
    res_m2 = float(res_m2_val)
    households_est = round(res_m2 / house_footprint_m2, 1)

    cluster_cnt = int(
        res_clusters_mask.updateMask(downslope)
        .reduceToVectors(
            geometry=impact_geom,
            scale=10,
            geometryType="polygon",
            eightConnected=True,
            maxPixels=1e8,
        )
        .size()
        .getInfo()
    )
    pop_val = (
        pop_img.reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=impact_geom,
            scale=100,
            maxPixels=1e8,
        )
        .get("population_count")
        .getInfo()
    )
    pop_persons = float(pop_val) if pop_val is not None else 0.0

    # 7. Interactive Oracle Map
    m = geemap.Map()
    m.centerObject(landslide_geom, 15)
    m.addLayer(
        body_post.clip(aoi),
        {"bands": ["B4", "B3", "B2"], "min": 200, "max": 2500},
        "Oracle S2 SR Post-Landslide RGB (Cloud Score+)",
    )
    m.addLayer(
        dndvi_body.clip(aoi),
        {"min": -0.5, "max": 0.3, "palette": ["d7191c", "fdae61", "ffffbf", "a6d96a", "1a9641"]},
        "Oracle S2 dNDVI (Post - Pre)",
    )
    m.addLayer(
        ee.FeatureCollection([ee.Feature(landslide_geom)]).style(
            color="00ffff", fillColor="00000000", width=3
        ),
        {},
        f"Oracle Landslide Body ({centroid_coords[1]:.4f}N, {centroid_coords[0]:.4f}E)",
    )

    blocks = [
        ("landslide_total_area", f"{total_area_ha:.2f}", "ha"),
        ("landslide_bare_scarp_area", f"{bare_scarp_ha:.2f}", "ha"),
        ("landslide_scarp_convex_hull_area", f"{scarp_hull_ha:.2f}", "ha"),
        ("elevation_drop_glo30", f"{drop_glo30_m:.2f}", "m"),
        ("elevation_drop_srtm", f"{drop_srtm_m:.2f}", "m"),
        ("elevation_drop_nasadem", f"{drop_nasadem_m:.2f}", "m"),
        ("sentinel1_grd_mean_abs_vv_change_asc", f"{s1_asc_mean_db:.2f}", "dB"),
        ("sentinel1_grd_mean_abs_vv_change_desc", f"{s1_desc_mean_db:.2f}", "dB"),
        ("sentinel1_grd_max_abs_vv_change_asc", f"{s1_asc_max_db:.2f}", "dB"),
        ("estimated_affected_households_ghsl", f"{households_est:.1f}", "households"),
        ("affected_residential_clusters_ghsl", f"{cluster_cnt}", "count"),
        ("affected_residential_built_surface", f"{res_m2:.1f}", "m^2"),
        ("affected_gridded_population_ghsl", f"{pop_persons:.1f}", "persons"),
    ]
    xml_out = "\n".join(
        f"<RESULT>\n  <VARIABLE_NAME>{k}</VARIABLE_NAME>\n  <VALUE>{v}</VALUE>\n  <UNITS>{u}</UNITS>\n</RESULT>"
        for k, v, u in blocks
    )
    return xml_out, m
