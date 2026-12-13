"""Evaluate temporal_shift, spatial_shift, and dataset_substitution perturbation axes on GEE."""

from __future__ import annotations

import ee
import geemap


def _mask_sr(img: ee.Image) -> ee.Image:
    scl = img.select("SCL")
    valid = scl.gte(4).And(scl.lte(7))
    qa = img.select("QA60")
    clear = qa.bitwiseAnd(1 << 10).eq(0).And(qa.bitwiseAnd(1 << 11).eq(0))
    return img.updateMask(valid.And(clear)).select(["B2", "B3", "B4", "B8"])


def _mask_l1c(img: ee.Image) -> ee.Image:
    qa = img.select("QA60")
    clear = qa.bitwiseAnd(1 << 10).eq(0).And(qa.bitwiseAnd(1 << 11).eq(0))
    return img.updateMask(clear).select(["B2", "B3", "B4", "B8"])


def _compute_area(
    aoi_coords: list[float],
    post_end: str,
    use_srtm_slope: bool,
) -> float:
    aoi = ee.Geometry.Rectangle(aoi_coords)
    if use_srtm_slope:
        dem = ee.Image("USGS/SRTMGL1_003").select("elevation")
        slope_deg = ee.Terrain.slope(dem)
    else:
        glo30_col = ee.ImageCollection("COPERNICUS/DEM/GLO30_2024_1").filterBounds(aoi).select("DEM")
        proj = glo30_col.first().projection()
        dem = glo30_col.mosaic().setDefaultProjection(proj)
        slope_deg = ee.Terrain.slope(dem)

    anniv_pre = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2017-03-25", "2017-04-15")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 20.0))
        .map(_mask_l1c)
        .median()
    )
    anniv_post = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2018-04-01", "2018-04-30")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 20.0))
        .map(_mask_l1c)
        .median()
    )
    dndvi_anniv = anniv_post.normalizedDifference(["B8", "B4"]).subtract(
        anniv_pre.normalizedDifference(["B8", "B4"])
    )
    dred_anniv = anniv_post.select("B4").subtract(anniv_pre.select("B4")).multiply(0.0001)
    scarp_mask = (
        dndvi_anniv.lt(-0.08)
        .And(dred_anniv.gt(0.015))
        .And(slope_deg.gte(5.0))
        .focal_max(15.0, "circle", "meters")
        .focal_min(15.0, "circle", "meters")
        .selfMask()
    )
    scarp_vecs = (
        scarp_mask.reduceToVectors(geometry=aoi, scale=10, geometryType="polygon", eightConnected=True, maxPixels=1e8)
        .map(lambda f: f.set("area_ha", f.geometry().area(1).divide(10000.0)))
        .sort("area_ha", False)
    )
    scarp_geom = ee.Feature(scarp_vecs.first()).geometry()

    sr_pre = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2017-05-15", "2017-08-31")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 20.0))
        .map(_mask_sr)
        .median()
    )
    sr_post = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2018-04-01", post_end)
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 20.0))
        .map(_mask_sr)
        .median()
    )
    dndvi_sr = sr_post.normalizedDifference(["B8", "B4"]).subtract(
        sr_pre.normalizedDifference(["B8", "B4"])
    )
    dred_sr = sr_post.select("B4").subtract(sr_pre.select("B4")).multiply(0.0001)
    body_mask = (
        dndvi_sr.lt(-0.10)
        .And(dred_sr.gt(0.015))
        .And(slope_deg.gte(6.0))
        .focal_max(10.0, "circle", "meters")
        .focal_min(10.0, "circle", "meters")
        .selfMask()
    )
    body_vecs = (
        body_mask.reduceToVectors(geometry=aoi, scale=10, geometryType="polygon", eightConnected=True, maxPixels=1e8)
        .filterBounds(scarp_geom)
        .map(lambda f: f.set("area_ha", f.geometry().area(1).divide(10000.0)))
        .sort("area_ha", False)
    )
    return float(ee.Feature(body_vecs.first()).geometry().area(1).divide(10000.0).getInfo())


def gee_main() -> tuple[str, geemap.Map]:
    area_temp_early = _compute_area([16.520, 45.220, 16.568, 45.240], "2018-04-28", False)
    area_temp_late = _compute_area([16.520, 45.220, 16.568, 45.240], "2018-05-10", False)
    area_spat_expand = _compute_area([16.515, 45.215, 16.573, 45.245], "2018-05-05", False)
    area_spat_tight = _compute_area([16.525, 45.223, 16.565, 45.237], "2018-05-05", False)
    area_srtm_sub = _compute_area([16.520, 45.220, 16.568, 45.240], "2018-05-05", True)

    rows = [
        ("temporal_shift_early", f"{area_temp_early:.2f}", "ha"),
        ("temporal_shift_late", f"{area_temp_late:.2f}", "ha"),
        ("spatial_shift_expand", f"{area_spat_expand:.2f}", "ha"),
        ("spatial_shift_tight", f"{area_spat_tight:.2f}", "ha"),
        ("dataset_sub_srtm", f"{area_srtm_sub:.2f}", "ha"),
    ]
    xml = "\n".join(
        f"<RESULT>\n  <VARIABLE_NAME>{k}</VARIABLE_NAME>\n  <VALUE>{v}</VALUE>\n  <UNITS>{u}</UNITS>\n</RESULT>"
        for k, v, u in rows
    )
    return xml, geemap.Map()
