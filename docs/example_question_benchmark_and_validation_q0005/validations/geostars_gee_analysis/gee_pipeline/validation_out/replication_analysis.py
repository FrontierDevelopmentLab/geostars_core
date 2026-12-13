"""Independent GEE replication of the Hrvatska Kostajnica March 2018 landslide DAG (q0005)."""

from __future__ import annotations

import ee
import geemap


def _screen_s2_sr(image: ee.Image) -> ee.Image:
    scl = image.select("SCL")
    clear_scl = scl.gte(4).And(scl.lte(7))
    qa60 = image.select("QA60")
    clear_qa = qa60.bitwiseAnd(1 << 10).eq(0).And(qa60.bitwiseAnd(1 << 11).eq(0))
    return image.updateMask(clear_scl.And(clear_qa)).select(["B2", "B3", "B4", "B8", "B11", "B12"])


def _screen_s2_toa(image: ee.Image) -> ee.Image:
    qa60 = image.select("QA60")
    clear_qa = qa60.bitwiseAnd(1 << 10).eq(0).And(qa60.bitwiseAnd(1 << 11).eq(0))
    return image.updateMask(clear_qa).select(["B2", "B3", "B4", "B8", "B11", "B12"])


def gee_main(
    dndvi_cutoff: float = -0.10,
    dred_cutoff: float = 0.015,
    slope_cutoff_deg: float = 6.0,
    morph_radius_m: float = 10.0,
    toe_buffer_m: float = 45.0,
    area_per_household_m2: float = 140.0,
) -> tuple[str, geemap.Map]:
    aoi = ee.Geometry.Rectangle([16.520, 45.220, 16.568, 45.240])

    # Digital Elevation Models (30 m Copernicus GLO-30 and NASA SRTM)
    glo30_ic = ee.ImageCollection("COPERNICUS/DEM/GLO30_2024_1").filterBounds(aoi).select("DEM")
    if glo30_ic.size().getInfo() == 0:
        raise ValueError("No COPERNICUS/DEM/GLO30_2024_1 tiles over study area.")
    dem_proj = glo30_ic.first().projection()
    glo30_dem = glo30_ic.mosaic().setDefaultProjection(dem_proj)
    hillslope_deg = ee.Terrain.slope(glo30_dem)
    srtm_dem = ee.Image("USGS/SRTMGL1_003").select("elevation")

    # April 2017 vs April 2018 anniversary TOA pair for bare-scarp cross-verification
    anniv_2017 = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2017-03-25", "2017-04-20")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 20))
        .map(_screen_s2_toa)
        .median()
    )
    anniv_2018 = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2018-04-01", "2018-04-30")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 20))
        .map(_screen_s2_toa)
        .median()
    )
    anniv_dndvi = anniv_2018.normalizedDifference(["B8", "B4"]).subtract(
        anniv_2017.normalizedDifference(["B8", "B4"])
    )
    anniv_dred = anniv_2018.select("B4").subtract(anniv_2017.select("B4")).multiply(0.0001)

    scarp_binary = (
        anniv_dndvi.lt(-0.08)
        .And(anniv_dred.gt(dred_cutoff))
        .And(hillslope_deg.gte(5.0))
        .focal_max(15.0, "circle", "meters")
        .focal_min(15.0, "circle", "meters")
        .selfMask()
    )
    scarp_polys = (
        scarp_binary.reduceToVectors(
            geometry=aoi,
            scale=10,
            geometryType="polygon",
            eightConnected=True,
            maxPixels=1e8,
        )
        .map(lambda feat: feat.set("area_ha", feat.geometry().area(1).divide(10000.0)))
        .sort("area_ha", False)
    )
    if scarp_polys.size().getInfo() == 0:
        raise ValueError("No anniversary bare-scarp polygon detected.")
    core_scarp_geom = ee.Feature(scarp_polys.first()).geometry()

    # Pre-event May-August 2017 vs Post-event April-early May 2018 Sentinel-2 L2A SR
    s2_pre = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2017-05-01", "2017-08-31")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 20))
        .map(_screen_s2_sr)
        .median()
    )
    s2_post = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2018-04-01", "2018-05-10")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 20))
        .map(_screen_s2_sr)
        .median()
    )
    sr_dndvi = s2_post.normalizedDifference(["B8", "B4"]).subtract(
        s2_pre.normalizedDifference(["B8", "B4"])
    )
    sr_dred = s2_post.select("B4").subtract(s2_pre.select("B4")).multiply(0.0001)

    slide_mask = (
        sr_dndvi.lt(dndvi_cutoff)
        .And(sr_dred.gt(dred_cutoff))
        .And(hillslope_deg.gte(slope_cutoff_deg))
        .focal_max(morph_radius_m, "circle", "meters")
        .focal_min(morph_radius_m, "circle", "meters")
        .selfMask()
    )
    slide_polys = (
        slide_mask.reduceToVectors(
            geometry=aoi,
            scale=10,
            geometryType="polygon",
            eightConnected=True,
            maxPixels=1e8,
        )
        .filterBounds(core_scarp_geom)
        .map(lambda feat: feat.set("area_ha", feat.geometry().area(1).divide(10000.0)))
        .sort("area_ha", False)
    )
    if slide_polys.size().getInfo() == 0:
        raise ValueError("No disturbed landslide body polygon intersected the core scarp.")
    slide_geom = ee.Feature(slide_polys.first()).geometry()

    total_area_ha = float(slide_geom.area(1).divide(10000.0).getInfo())
    scarp_area_ha = float(core_scarp_geom.area(1).divide(10000.0).getInfo())
    scarp_hull_ha = float(core_scarp_geom.convexHull(1).area(1).divide(10000.0).getInfo())

    # Crown-to-toe vertical relief
    glo30_minmax = glo30_dem.reduceRegion(
        reducer=ee.Reducer.minMax(), geometry=slide_geom, scale=10, maxPixels=1e8
    ).getInfo()
    srtm_minmax = srtm_dem.reduceRegion(
        reducer=ee.Reducer.minMax(), geometry=slide_geom, scale=10, maxPixels=1e8
    ).getInfo()
    drop_glo30 = float(glo30_minmax["DEM_max"]) - float(glo30_minmax["DEM_min"])
    drop_srtm = float(srtm_minmax["elevation_max"]) - float(srtm_minmax["elevation_min"])

    # Sentinel-1 IW GRD C-band backscatter amplitude change across March 2018
    s1_base = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(aoi)
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .select(["VV", "VH"])
    )
    s1_asc_pre = s1_base.filter(ee.Filter.eq("orbitProperties_pass", "ASCENDING")).filterDate(
        "2018-01-01", "2018-03-10"
    )
    s1_asc_post = s1_base.filter(ee.Filter.eq("orbitProperties_pass", "ASCENDING")).filterDate(
        "2018-03-15", "2018-05-15"
    )
    s1_desc_pre = s1_base.filter(ee.Filter.eq("orbitProperties_pass", "DESCENDING")).filterDate(
        "2018-01-01", "2018-03-10"
    )
    s1_desc_post = s1_base.filter(ee.Filter.eq("orbitProperties_pass", "DESCENDING")).filterDate(
        "2018-03-15", "2018-05-15"
    )

    abs_dvv_asc = s1_asc_post.mean().select("VV").subtract(s1_asc_pre.mean().select("VV")).abs().rename("asc_abs")
    abs_dvv_desc = s1_desc_post.mean().select("VV").subtract(s1_desc_pre.mean().select("VV")).abs().rename("desc_abs")

    s1_reduced = (
        ee.Image.cat([abs_dvv_asc, abs_dvv_desc])
        .reduceRegion(
            reducer=ee.Reducer.mean().combine(ee.Reducer.max(), sharedInputs=True),
            geometry=slide_geom,
            scale=10,
            maxPixels=1e8,
        )
        .getInfo()
    )
    mean_vv_asc = float(s1_reduced["asc_abs_mean"])
    mean_vv_desc = float(s1_reduced["desc_abs_mean"])
    max_vv_asc = float(s1_reduced["asc_abs_max"])

    # Residential exposure in slide body + 45 m downslope toe zone
    ghs_s_ic = ee.ImageCollection("JRC/GHSL/P2023A/GHS_BUILT_S_10m").filterBounds(aoi)
    ghs_s_proj = ghs_s_ic.first().projection()
    ghs_s = ghs_s_ic.mosaic().setDefaultProjection(ghs_s_proj)
    res_surface = ghs_s.select("built_surface").updateMask(ghs_s.select("built_surface_nres").eq(0))

    ghs_c_ic = ee.ImageCollection("JRC/GHSL/P2023A/GHS_BUILT_C").filterBounds(aoi)
    ghs_c_proj = ghs_c_ic.first().projection()
    ghs_c = ghs_c_ic.mosaic().setDefaultProjection(ghs_c_proj)
    res_classes = ghs_c.select("built_characteristics")
    res_mask = res_classes.gte(11).And(res_classes.lte(15)).selfMask()

    ghs_pop = (
        ee.ImageCollection("JRC/GHSL/P2023A/GHS_POP")
        .filterBounds(aoi)
        .filterDate("2015-01-01", "2016-01-01")
        .select("population_count")
        .first()
    )

    downslope_zone = slide_geom.buffer(toe_buffer_m)
    below_crown = glo30_dem.lte(float(glo30_minmax["DEM_max"]))

    built_m2 = float(
        res_surface.updateMask(below_crown)
        .reduceRegion(reducer=ee.Reducer.sum(), geometry=downslope_zone, scale=10, maxPixels=1e8)
        .get("built_surface")
        .getInfo()
    )
    households_est = round(built_m2 / area_per_household_m2, 1)
    clusters_cnt = int(
        res_mask.updateMask(below_crown)
        .reduceToVectors(
            geometry=downslope_zone,
            scale=10,
            geometryType="polygon",
            eightConnected=True,
            maxPixels=1e8,
        )
        .size()
        .getInfo()
    )
    pop_est = float(
        ghs_pop.reduceRegion(
            reducer=ee.Reducer.sum(), geometry=downslope_zone, scale=100, maxPixels=1e8
        )
        .get("population_count")
        .getInfo()
    )

    fmap = geemap.Map()
    fmap.centerObject(slide_geom, 15)
    fmap.addLayer(s2_post.clip(aoi), {"bands": ["B4", "B3", "B2"], "min": 200, "max": 2500}, "Post-Event S2 RGB")
    fmap.addLayer(sr_dndvi.clip(aoi), {"min": -0.5, "max": 0.3, "palette": ["d7191c", "ffffbf", "1a9641"]}, "S2 dNDVI")
    fmap.addLayer(
        ee.FeatureCollection([ee.Feature(slide_geom)]).style(color="ff0000", fillColor="00000000", width=3),
        {},
        "Replicated Landslide Polygon",
    )

    outputs = [
        ("landslide_total_area", f"{total_area_ha:.2f}", "ha"),
        ("landslide_bare_scarp_area", f"{scarp_area_ha:.2f}", "ha"),
        ("landslide_scarp_convex_hull_area", f"{scarp_hull_ha:.2f}", "ha"),
        ("elevation_drop_glo30", f"{drop_glo30:.2f}", "m"),
        ("elevation_drop_srtm", f"{drop_srtm:.2f}", "m"),
        ("sentinel1_grd_mean_abs_vv_change_asc", f"{mean_vv_asc:.2f}", "dB"),
        ("sentinel1_grd_mean_abs_vv_change_desc", f"{mean_vv_desc:.2f}", "dB"),
        ("sentinel1_grd_max_abs_vv_change_asc", f"{max_vv_asc:.2f}", "dB"),
        ("estimated_affected_households_ghsl", f"{households_est:.1f}", "households"),
        ("affected_residential_clusters_ghsl", f"{clusters_cnt}", "count"),
        ("affected_residential_built_surface", f"{built_m2:.1f}", "m^2"),
        ("affected_gridded_population_ghsl", f"{pop_est:.1f}", "persons"),
    ]
    xml_out = "\n".join(
        f"<RESULT>\n  <VARIABLE_NAME>{k}</VARIABLE_NAME>\n  <VALUE>{v}</VALUE>\n  <UNITS>{u}</UNITS>\n</RESULT>"
        for k, v, u in outputs
    )
    return xml_out, fmap
