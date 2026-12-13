"""Google Earth Engine analysis for the March 2018 Hrvatska Kostajnica landslide (q0005).

Quantifies:
1. Total disturbed landslide area and core exposed bare-soil scarp area (ha) from 10m Sentinel-2
   surface reflectance (COPERNICUS/S2_SR_HARMONIZED) anchored by an exact 1-year April anniversary
   Sentinel-2 pair (COPERNICUS/S2_HARMONIZED) to eliminate deciduous phenology artifacts.
2. Crown-to-toe vertical elevation drop (m) from 30m Copernicus DEM (COPERNICUS/DEM/GLO30_2024_1)
   cross-checked against 30m NASA SRTM (USGS/SRTMGL1_003).
3. Sentinel-1 C-band IW GRD backscatter change (dB) across March 2018 (COPERNICUS/S1_GRD), noting
   that GEE archives Ground Range Detected intensity rather than Single Look Complex (SLC) phase
   required for DInSAR line-of-sight displacement.
4. Estimated affected residential households/structures along the landslide body and immediate toe
   runout margin using 10m JRC GHSL built-up surface and residential settlement layers
   (JRC/GHSL/P2023A/GHS_BUILT_S_10m, JRC/GHSL/P2023A/GHS_BUILT_C, JRC/GHSL/P2023A/GHS_POP), as
   Google Open Buildings V3 does not cover Europe/Croatia.
"""

from __future__ import annotations

import ee
import geemap


def _mask_s2_sr(img: ee.Image) -> ee.Image:
    """Mask clouds, cloud shadows, and snow in Sentinel-2 L2A and select homogeneous optical bands."""
    scl = img.select("SCL")
    valid_scl = scl.eq(4).Or(scl.eq(5)).Or(scl.eq(6)).Or(scl.eq(7))
    qa = img.select("QA60")
    cloud_free = qa.bitwiseAnd(1 << 10).eq(0).And(qa.bitwiseAnd(1 << 11).eq(0))
    return img.updateMask(valid_scl.And(cloud_free)).select(
        ["B2", "B3", "B4", "B8", "B11", "B12"]
    )


def _mask_s2_l1c(img: ee.Image) -> ee.Image:
    """Mask opaque and cirrus clouds in Sentinel-2 L1C TOA imagery and select homogeneous bands."""
    qa = img.select("QA60")
    cloud_free = qa.bitwiseAnd(1 << 10).eq(0).And(qa.bitwiseAnd(1 << 11).eq(0))
    return img.updateMask(cloud_free).select(["B2", "B3", "B4", "B8", "B11", "B12"])


def gee_main(
    cloud_threshold: float = 20.0,
    dndvi_threshold: float = -0.10,
    dred_threshold: float = 0.015,
    min_slope_deg: float = 6.0,
    closing_radius_m: float = 10.0,
    toe_buffer_m: float = 45.0,
    house_footprint_m2: float = 140.0,
) -> tuple[str, geemap.Map]:
    """Execute the Hrvatska Kostajnica March 2018 landslide multi-sensor GEE analysis."""
    # Study area covering Hrvatska Kostajnica hillslopes north of the Una River, Croatia
    aoi = ee.Geometry.Rectangle([16.520, 45.220, 16.568, 45.240])

    # 1. Load 30m DEMs preserving native projection before terrain slope computation
    glo30_col = (
        ee.ImageCollection("COPERNICUS/DEM/GLO30_2024_1")
        .filterBounds(aoi)
        .select("DEM")
    )
    if glo30_col.size().getInfo() == 0:
        raise ValueError("COPERNICUS/DEM/GLO30_2024_1 returned no tiles over Hrvatska Kostajnica.")
    glo30_proj = glo30_col.first().projection()
    dem_glo30 = glo30_col.mosaic().setDefaultProjection(glo30_proj)
    slope_deg = ee.Terrain.slope(dem_glo30)

    dem_srtm = ee.Image("USGS/SRTMGL1_003").select("elevation")

    # 2. Exact 1-year April anniversary Sentinel-2 TOA pair (late March/early April 2017 vs April 2018)
    #    Eliminates spring deciduous forest phenology differences to anchor the true March 2018 scarp.
    s2_anniv_pre_col = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2017-03-25", "2017-04-15")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", cloud_threshold))
    )
    s2_anniv_post_col = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2018-04-01", "2018-04-30")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", cloud_threshold))
    )
    if s2_anniv_pre_col.size().getInfo() == 0 or s2_anniv_post_col.size().getInfo() == 0:
        raise ValueError("Empty Sentinel-2 L1C anniversary collection over Hrvatska Kostajnica.")

    s2_anniv_pre = s2_anniv_pre_col.map(_mask_s2_l1c).median()
    s2_anniv_post = s2_anniv_post_col.map(_mask_s2_l1c).median()
    dndvi_anniv = s2_anniv_post.normalizedDifference(["B8", "B4"]).subtract(
        s2_anniv_pre.normalizedDifference(["B8", "B4"])
    )
    dred_anniv = (
        s2_anniv_post.select("B4")
        .subtract(s2_anniv_pre.select("B4"))
        .multiply(0.0001)
    )

    bare_scarp_mask = (
        dndvi_anniv.lt(-0.08)
        .And(dred_anniv.gt(dred_threshold))
        .And(slope_deg.gte(5.0))
        .focal_max(15.0, "circle", "meters")
        .focal_min(15.0, "circle", "meters")
        .selfMask()
    )
    scarp_vectors = bare_scarp_mask.reduceToVectors(
        geometry=aoi,
        scale=10,
        geometryType="polygon",
        eightConnected=True,
        maxPixels=1e8,
    )
    scarp_with_area = scarp_vectors.map(
        lambda f: f.set("area_ha", f.geometry().area(1).divide(10000.0))
    ).sort("area_ha", False)
    if scarp_with_area.size().getInfo() == 0:
        raise ValueError("No bare-soil scarp polygon detected in April anniversary Sentinel-2 pair.")

    main_scarp_feat = ee.Feature(scarp_with_area.first())
    main_scarp_geom = main_scarp_feat.geometry()

    # 3. Sentinel-2 L2A Surface Reflectance pre-event growing season vs immediate post-event April 2018
    #    Captures the full displaced hillslope body (crown scarp + rafted turf blocks + disturbed toe).
    s2_sr_pre_col = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2017-05-15", "2017-08-31")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", cloud_threshold))
    )
    s2_sr_post_col = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2018-04-01", "2018-05-05")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", cloud_threshold))
    )
    if s2_sr_pre_col.size().getInfo() == 0 or s2_sr_post_col.size().getInfo() == 0:
        raise ValueError("Empty Sentinel-2 L2A SR collection for pre- or post-landslide period.")

    s2_sr_pre = s2_sr_pre_col.map(_mask_s2_sr).median()
    s2_sr_post = s2_sr_post_col.map(_mask_s2_sr).median()
    ndvi_pre = s2_sr_pre.normalizedDifference(["B8", "B4"]).rename("ndvi_pre")
    ndvi_post = s2_sr_post.normalizedDifference(["B8", "B4"]).rename("ndvi_post")
    dndvi_sr = ndvi_post.subtract(ndvi_pre).rename("dndvi")
    dred_sr = (
        s2_sr_post.select("B4")
        .subtract(s2_sr_pre.select("B4"))
        .multiply(0.0001)
        .rename("dred")
    )

    disturbed_body_mask = (
        dndvi_sr.lt(dndvi_threshold)
        .And(dred_sr.gt(dred_threshold))
        .And(slope_deg.gte(min_slope_deg))
        .focal_max(closing_radius_m, "circle", "meters")
        .focal_min(closing_radius_m, "circle", "meters")
        .selfMask()
    )
    body_vectors = (
        disturbed_body_mask.reduceToVectors(
            geometry=aoi,
            scale=10,
            geometryType="polygon",
            eightConnected=True,
            maxPixels=1e8,
        )
        .filterBounds(main_scarp_geom)
        .map(lambda f: f.set("area_ha", f.geometry().area(1).divide(10000.0)))
        .sort("area_ha", False)
    )
    if body_vectors.size().getInfo() == 0:
        raise ValueError("No Sentinel-2 L2A disturbed hillslope polygon intersected the main scarp.")

    landslide_feat = ee.Feature(body_vectors.first())
    landslide_geom = landslide_feat.geometry()

    # Area metrics (units: hectares, ha; 1 ha = 10,000 m^2)
    landslide_total_area_ha = landslide_geom.area(1).divide(10000.0).getInfo()
    bare_scarp_area_ha = main_scarp_geom.area(1).divide(10000.0).getInfo()
    scarp_convex_hull_area_ha = main_scarp_geom.convexHull(1).area(1).divide(10000.0).getInfo()
    if landslide_total_area_ha is None or bare_scarp_area_ha is None:
        raise ValueError("Failed to compute landslide area metrics.")

    # 4. Crown-to-toe vertical elevation drop (units: meters, m)
    glo30_stats = dem_glo30.reduceRegion(
        reducer=ee.Reducer.minMax(),
        geometry=landslide_geom,
        scale=10,
        maxPixels=1e8,
    ).getInfo()
    srtm_stats = dem_srtm.reduceRegion(
        reducer=ee.Reducer.minMax(),
        geometry=landslide_geom,
        scale=10,
        maxPixels=1e8,
    ).getInfo()
    if glo30_stats.get("DEM_max") is None or glo30_stats.get("DEM_min") is None:
        raise ValueError("GLO-30 DEM reduction returned None over landslide geometry.")

    elevation_drop_glo30_m = float(glo30_stats["DEM_max"]) - float(glo30_stats["DEM_min"])
    elevation_drop_srtm_m = float(srtm_stats["elevation_max"]) - float(srtm_stats["elevation_min"])

    # 5. Sentinel-1 C-band IW GRD backscatter change across March 2018 (units: decibels, dB)
    #    Note: GEE provides log-scaled GRD intensity (VV, VH) only, not SLC complex phase for DInSAR.
    s1_asc_pre = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(aoi)
        .filterDate("2018-01-01", "2018-03-10")
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.eq("orbitProperties_pass", "ASCENDING"))
        .select(["VV", "VH"])
    )
    s1_asc_post = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(aoi)
        .filterDate("2018-03-16", "2018-05-15")
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.eq("orbitProperties_pass", "ASCENDING"))
        .select(["VV", "VH"])
    )
    s1_desc_pre = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(aoi)
        .filterDate("2018-01-01", "2018-03-10")
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.eq("orbitProperties_pass", "DESCENDING"))
        .select(["VV", "VH"])
    )
    s1_desc_post = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(aoi)
        .filterDate("2018-03-16", "2018-05-15")
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.eq("orbitProperties_pass", "DESCENDING"))
        .select(["VV", "VH"])
    )
    if s1_asc_pre.size().getInfo() == 0 or s1_asc_post.size().getInfo() == 0:
        raise ValueError("Empty Sentinel-1 ascending IW GRD collection over Hrvatska Kostajnica.")

    s1_vv_diff_asc = s1_asc_post.mean().select("VV").subtract(s1_asc_pre.mean().select("VV"))
    s1_vv_abs_asc = s1_vv_diff_asc.abs().rename("abs_vv_asc")
    s1_vv_abs_desc = (
        s1_desc_post.mean()
        .select("VV")
        .subtract(s1_desc_pre.mean().select("VV"))
        .abs()
        .rename("abs_vv_desc")
    )

    s1_stats = (
        ee.Image.cat([s1_vv_abs_asc, s1_vv_abs_desc, s1_vv_diff_asc.rename("vv_diff_asc")])
        .reduceRegion(
            reducer=ee.Reducer.mean().combine(ee.Reducer.minMax(), sharedInputs=True),
            geometry=landslide_geom,
            scale=10,
            maxPixels=1e8,
        )
        .getInfo()
    )
    s1_abs_vv_asc_db = float(s1_stats["abs_vv_asc_mean"])
    s1_abs_vv_desc_db = float(s1_stats["abs_vv_desc_mean"])
    s1_max_vv_change_db = float(s1_stats["abs_vv_asc_max"])

    # 6. Residential built-up exposure and estimated affected households (JRC GHSL 10m & 100m)
    built_s_col = (
        ee.ImageCollection("JRC/GHSL/P2023A/GHS_BUILT_S_10m")
        .filterBounds(aoi)
        .select(["built_surface", "built_surface_nres"])
    )
    built_s_proj = built_s_col.first().projection()
    built_s_img = built_s_col.mosaic().setDefaultProjection(built_s_proj)
    res_built_surface = built_s_img.select("built_surface").updateMask(
        built_s_img.select("built_surface_nres").eq(0)
    )

    built_c_col = (
        ee.ImageCollection("JRC/GHSL/P2023A/GHS_BUILT_C")
        .filterBounds(aoi)
        .select("built_characteristics")
    )
    built_c_proj = built_c_col.first().projection()
    built_c_img = built_c_col.mosaic().setDefaultProjection(built_c_proj)
    res_settlement_mask = built_c_img.gte(11).And(built_c_img.lte(15)).selfMask()

    pop_2015_img = (
        ee.ImageCollection("JRC/GHSL/P2023A/GHS_POP")
        .filterBounds(aoi)
        .filterDate("2015-01-01", "2016-01-01")
        .select("population_count")
        .first()
    )

    # Roofs have low NDVI both before and after failure, so the dNDVI vegetation-loss boundary
    # terminates at the garden edge; buffering by one residential parcel depth (toe_buffer_m)
    # constrained at or below the headscarp elevation captures buildings on the slide body & toe road.
    crown_elev_m = float(glo30_stats["DEM_max"])
    downslope_mask = dem_glo30.lte(crown_elev_m)
    impact_zone = landslide_geom.buffer(toe_buffer_m)

    res_built_m2_raw = (
        res_built_surface.updateMask(downslope_mask)
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=impact_zone,
            scale=10,
            maxPixels=1e8,
        )
        .get("built_surface")
        .getInfo()
    )
    if res_built_m2_raw is None:
        raise ValueError("GHSL residential built-up surface reduction returned None.")

    res_built_m2 = float(res_built_m2_raw)
    estimated_households = round(res_built_m2 / house_footprint_m2, 1)

    res_cluster_count = int(
        res_settlement_mask.updateMask(downslope_mask)
        .reduceToVectors(
            geometry=impact_zone,
            scale=10,
            geometryType="polygon",
            eightConnected=True,
            maxPixels=1e8,
        )
        .size()
        .getInfo()
    )
    affected_pop_raw = (
        pop_2015_img.reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=impact_zone,
            scale=100,
            maxPixels=1e8,
        )
        .get("population_count")
        .getInfo()
    )
    affected_population = float(affected_pop_raw) if affected_pop_raw is not None else 0.0

    # 7. Construct interactive geemap visualization
    m = geemap.Map()
    m.centerObject(landslide_geom, 15)
    m.addLayer(
        s2_sr_pre.clip(aoi),
        {"bands": ["B4", "B3", "B2"], "min": 200, "max": 2500},
        "Sentinel-2 Pre-Landslide RGB (Summer 2017)",
    )
    m.addLayer(
        s2_sr_post.clip(aoi),
        {"bands": ["B4", "B3", "B2"], "min": 200, "max": 2500},
        "Sentinel-2 Post-Landslide RGB (April 2018)",
    )
    m.addLayer(
        dndvi_sr.clip(aoi),
        {"min": -0.5, "max": 0.3, "palette": ["d7191c", "fdae61", "ffffbf", "a6d96a", "1a9641"]},
        "Sentinel-2 dNDVI (Post - Pre)",
    )
    m.addLayer(
        dem_glo30.clip(aoi),
        {"min": 105, "max": 240, "palette": ["2b83ba", "abdda4", "ffffbf", "fdae61", "d7191c"]},
        "Copernicus GLO-30 DEM (m)",
        False,
    )
    m.addLayer(
        s1_vv_abs_asc.clip(aoi),
        {"min": 0, "max": 6, "palette": ["000004", "51127c", "b73779", "fc8961", "fcfdbf"]},
        "Sentinel-1 Ascending |dVV| Backscatter Change (dB)",
        False,
    )
    m.addLayer(
        res_built_surface.clip(aoi),
        {"min": 5, "max": 100, "palette": ["fee0d2", "de2d26"]},
        "GHSL 2018 Residential Built-Up Surface (m^2/cell)",
    )
    m.addLayer(
        ee.FeatureCollection([ee.Feature(landslide_geom)]).style(
            color="ff0000", fillColor="00000000", width=3
        ),
        {},
        "Delineated March 2018 Landslide Body",
    )
    m.addLayer(
        ee.FeatureCollection([ee.Feature(main_scarp_geom)]).style(
            color="ffff00", fillColor="00000000", width=2
        ),
        {},
        "Anniversary Bare-Soil Main Scarp",
    )

    # Emit standardized <RESULT> blocks with explicit physical units
    result_blocks = [
        ("landslide_total_area", f"{landslide_total_area_ha:.2f}", "ha"),
        ("landslide_bare_scarp_area", f"{bare_scarp_area_ha:.2f}", "ha"),
        ("landslide_scarp_convex_hull_area", f"{scarp_convex_hull_area_ha:.2f}", "ha"),
        ("elevation_drop_glo30", f"{elevation_drop_glo30_m:.2f}", "m"),
        ("elevation_drop_srtm", f"{elevation_drop_srtm_m:.2f}", "m"),
        ("sentinel1_grd_mean_abs_vv_change_asc", f"{s1_abs_vv_asc_db:.2f}", "dB"),
        ("sentinel1_grd_mean_abs_vv_change_desc", f"{s1_abs_vv_desc_db:.2f}", "dB"),
        ("sentinel1_grd_max_abs_vv_change_asc", f"{s1_max_vv_change_db:.2f}", "dB"),
        ("estimated_affected_households_ghsl", f"{estimated_households:.1f}", "households"),
        ("affected_residential_clusters_ghsl", f"{res_cluster_count}", "count"),
        ("affected_residential_built_surface", f"{res_built_m2:.1f}", "m^2"),
        ("affected_gridded_population_ghsl", f"{affected_population:.1f}", "persons"),
    ]
    result_xml = "\n".join(
        f"<RESULT>\n  <VARIABLE_NAME>{name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        for name, val, units in result_blocks
    )
    return result_xml, m
