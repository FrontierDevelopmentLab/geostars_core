import ee
import geemap


def _mask_s2_sr(img: ee.Image) -> ee.Image:
    scl = img.select("SCL")
    # Keep vegetated (4), bare soils (5), water (6), unclassified low-cloud (7) while excluding clouds/shadows/snow
    clear = (
        scl.neq(3)
        .And(scl.neq(8))
        .And(scl.neq(9))
        .And(scl.neq(10))
        .And(scl.neq(11))
    )
    qa = img.select("QA60")
    qa_clear = qa.bitwiseAnd(1 << 10).eq(0).And(qa.bitwiseAnd(1 << 11).eq(0))
    scaled = img.select(["B2", "B3", "B4", "B8"]).multiply(0.0001)
    return scaled.updateMask(clear.And(qa_clear)).copyProperties(
        img, ["system:time_start"]
    )


def gee_main(
    dndvi_body_thresh: float = -0.10,
    dred_body_thresh: float = 0.015,
    slope_min_deg: float = 6.0,
    toe_buffer_m: float = 40.0,
    house_area_m2: float = 135.0,
) -> tuple[str, geemap.Map]:
    # Kubarnovo brdo / Stari put hillslope AOI in Hrvatska Kostajnica, Croatia
    aoi = ee.Geometry.Rectangle([16.545, 45.222, 16.568, 45.236])
    proj_utm = ee.Projection("EPSG:32633")

    # 1. Static 30 m DEMs (Copernicus GLO-30 2024_1 & NASA SRTM)
    glo30 = (
        ee.ImageCollection("COPERNICUS/DEM/GLO30_2024_1")
        .filterBounds(aoi)
        .select("DEM")
        .mosaic()
        .setDefaultProjection(proj_utm, None, 30)
    )
    slope_deg = ee.Terrain.slope(glo30)
    srtm = ee.Image("USGS/SRTMGL1_003").select("elevation")

    # 2. Sentinel-2 L2A pre-event (May-Aug 2017) and matched spring (Apr-May 2017) vs post-event (late Mar-May 2018)
    s2_col = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(aoi)
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 45))
        .map(_mask_s2_sr)
    )

    s2_pre_grow = s2_col.filterDate("2017-05-01", "2017-08-31").median()
    s2_pre_spring = s2_col.filterDate("2017-04-01", "2017-05-25").median()
    s2_post_spring = s2_col.filterDate("2018-03-25", "2018-05-25").median()

    ndvi_pre_grow = s2_pre_grow.normalizedDifference(["B8", "B4"]).rename("ndvi_pre")
    ndvi_pre_spring = s2_pre_spring.normalizedDifference(["B8", "B4"]).rename(
        "ndvi_pre_sp"
    )
    ndvi_post = s2_post_spring.normalizedDifference(["B8", "B4"]).rename("ndvi_post")

    dndvi_grow = ndvi_post.subtract(ndvi_pre_grow)
    dred_grow = s2_post_spring.select("B4").subtract(s2_pre_grow.select("B4"))

    dndvi_spring = ndvi_post.subtract(ndvi_pre_spring)
    dred_spring = s2_post_spring.select("B4").subtract(s2_pre_spring.select("B4"))

    # Disturbed hillslope mask combining vegetation loss, red bare-soil brightening, and steep terrain
    raw_disturbed = (
        dndvi_grow.lt(dndvi_body_thresh)
        .And(dred_grow.gt(dred_body_thresh))
        .And(slope_deg.gte(slope_min_deg))
    )
    closed_disturbed = (
        raw_disturbed.focalMax(radius=10, units="meters")
        .focalMin(radius=10, units="meters")
        .reproject(crs=proj_utm, scale=10)
    )

    vectors = closed_disturbed.selfMask().reduceToVectors(
        geometry=aoi,
        crs=proj_utm,
        scale=10,
        geometryType="polygon",
        eightConnected=True,
        maxPixels=1e8,
    )
    if vectors.size().getInfo() == 0:
        raise ValueError("No landslide scar polygons detected in Hrvatska Kostajnica AOI.")

    def _add_area(feat: ee.Feature) -> ee.Feature:
        return feat.set("area_m2", feat.geometry().area(maxError=1))

    scar_feat = ee.Feature(vectors.map(_add_area).sort("area_m2", False).first())
    scar_geom = scar_feat.geometry()

    # Total disturbed landslide area (ha)
    total_area_m2 = (
        ee.Image.pixelArea()
        .updateMask(closed_disturbed.selfMask())
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=scar_geom,
            scale=10,
            maxPixels=1e8,
        )
        .get("area")
    )

    # Core bare-soil scarp from matched spring pair (phenology-controlled) within scar neighborhood
    bare_scarp_mask = (
        dndvi_spring.lt(-0.15)
        .And(dred_spring.gt(0.03))
        .And(slope_deg.gte(slope_min_deg))
    )
    bare_scarp_area_m2 = (
        ee.Image.pixelArea()
        .updateMask(bare_scarp_mask.selfMask())
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=scar_geom.buffer(30),
            scale=10,
            maxPixels=1e8,
        )
        .get("area")
    )

    # 3. Crown-to-toe elevation drop across delineated landslide scar (m)
    glo30_stats = glo30.reduceRegion(
        reducer=ee.Reducer.minMax(),
        geometry=scar_geom,
        scale=10,
        maxPixels=1e8,
    )
    srtm_stats = srtm.reduceRegion(
        reducer=ee.Reducer.minMax(),
        geometry=scar_geom,
        scale=10,
        maxPixels=1e8,
    )

    # 4. Sentinel-1 C-band GRD backscatter amplitude change (dB)
    s1_base = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(aoi)
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .select("VV")
    )
    s1_asc_pre = (
        s1_base.filter(ee.Filter.eq("orbitProperties_pass", "ASCENDING"))
        .filterDate("2018-01-01", "2018-03-12")
        .mean()
    )
    s1_asc_post = (
        s1_base.filter(ee.Filter.eq("orbitProperties_pass", "ASCENDING"))
        .filterDate("2018-03-14", "2018-05-15")
        .mean()
    )
    s1_desc_pre = (
        s1_base.filter(ee.Filter.eq("orbitProperties_pass", "DESCENDING"))
        .filterDate("2018-01-01", "2018-03-12")
        .mean()
    )
    s1_desc_post = (
        s1_base.filter(ee.Filter.eq("orbitProperties_pass", "DESCENDING"))
        .filterDate("2018-03-14", "2018-05-15")
        .mean()
    )

    abs_dvv_asc = s1_asc_post.subtract(s1_asc_pre).abs().rename("abs_dvv_asc")
    abs_dvv_desc = s1_desc_post.subtract(s1_desc_pre).abs().rename("abs_dvv_desc")

    s1_asc_stats = abs_dvv_asc.reduceRegion(
        reducer=ee.Reducer.mean().combine(ee.Reducer.max(), sharedInputs=True),
        geometry=scar_geom,
        scale=10,
        maxPixels=1e8,
    )
    s1_desc_mean = abs_dvv_desc.reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=scar_geom,
        scale=10,
        maxPixels=1e8,
    ).get("abs_dvv_desc")

    # 5. JRC GHSL 2018 10 m residential built-up surface and population in scar + toe buffer
    impact_zone = scar_geom.buffer(toe_buffer_m)
    ghs_built_img = ee.Image("JRC/GHSL/P2023A/GHS_BUILT_S_10m/2018")
    res_built = ghs_built_img.select("built_surface").updateMask(
        ghs_built_img.select("built_surface_nres").eq(0)
    )
    res_built_sum = res_built.reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=impact_zone,
        scale=10,
        maxPixels=1e8,
    ).get("built_surface")

    ghs_pop_img = (
        ee.ImageCollection("JRC/GHSL/P2023A/GHS_POP")
        .filterDate("2015-01-01", "2021-01-01")
        .first()
        .select("population_count")
    )
    # Fractional pixel-area weighting at 10 m relative to 100 m nominal grid cell (10,000 m^2)
    pop_density_10m = ghs_pop_img.divide(10000.0).multiply(ee.Image.pixelArea())
    pop_sum = pop_density_10m.reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=impact_zone,
        scale=10,
        maxPixels=1e8,
    ).get("population_count")

    vals = ee.Dictionary(
        {
            "total_area_m2": total_area_m2,
            "bare_scarp_area_m2": bare_scarp_area_m2,
            "glo30_min": glo30_stats.get("DEM_min"),
            "glo30_max": glo30_stats.get("DEM_max"),
            "srtm_min": srtm_stats.get("elevation_min"),
            "srtm_max": srtm_stats.get("elevation_max"),
            "s1_asc_mean": s1_asc_stats.get("abs_dvv_asc_mean"),
            "s1_asc_max": s1_asc_stats.get("abs_dvv_asc_max"),
            "s1_desc_mean": s1_desc_mean,
            "res_built_m2": res_built_sum,
            "pop_persons": pop_sum,
        }
    ).getInfo()

    for k, v in vals.items():
        if v is None:
            raise ValueError(f"Oracle GEE reduction returned None for {k}")

    landslide_total_area_ha = vals["total_area_m2"] / 10000.0
    landslide_bare_scarp_ha = vals["bare_scarp_area_m2"] / 10000.0
    elev_drop_glo30 = vals["glo30_max"] - vals["glo30_min"]
    elev_drop_srtm = vals["srtm_max"] - vals["srtm_min"]
    est_households = vals["res_built_m2"] / house_area_m2

    results = [
        ("landslide_total_area", f"{landslide_total_area_ha:.2f}", "ha"),
        ("landslide_bare_scarp_area", f"{landslide_bare_scarp_ha:.2f}", "ha"),
        ("elevation_drop_glo30", f"{elev_drop_glo30:.2f}", "m"),
        ("elevation_drop_srtm", f"{elev_drop_srtm:.2f}", "m"),
        ("sentinel1_grd_mean_abs_vv_change_asc", f"{vals['s1_asc_mean']:.2f}", "dB"),
        ("sentinel1_grd_mean_abs_vv_change_desc", f"{vals['s1_desc_mean']:.2f}", "dB"),
        ("sentinel1_grd_max_abs_vv_change_asc", f"{vals['s1_asc_max']:.2f}", "dB"),
        ("estimated_affected_households_ghsl", f"{est_households:.2f}", "households"),
        ("affected_residential_built_surface", f"{vals['res_built_m2']:.1f}", "m^2"),
        ("affected_gridded_population_ghsl", f"{vals['pop_persons']:.1f}", "persons"),
    ]

    result_xml = "\n".join(
        f"<RESULT>\n  <VARIABLE_NAME>{name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{unit}</UNITS>\n</RESULT>"
        for name, val, unit in results
    )

    m = geemap.Map()
    m.centerObject(scar_geom, 15)
    m.addLayer(
        s2_post_spring,
        {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.25},
        "Post-Event Sentinel-2 RGB (Spring 2018)",
    )
    m.addLayer(
        dndvi_grow,
        {"min": -0.4, "max": 0.2, "palette": ["b91c1c", "fde047", "15803d"]},
        "Sentinel-2 dNDVI (Post - Pre)",
    )
    m.addLayer(
        ee.FeatureCollection([scar_feat]).style(
            color="ef4444", fillColor="ef444433", width=2
        ),
        {},
        "Oracle Delineated Landslide Scar",
    )
    m.addLayer(
        res_built.selfMask(),
        {"min": 5, "max": 80, "palette": ["fed7aa", "ea580c", "7c2d12"]},
        "GHSL 2018 10m Residential Built Surface",
    )

    return result_xml, m
