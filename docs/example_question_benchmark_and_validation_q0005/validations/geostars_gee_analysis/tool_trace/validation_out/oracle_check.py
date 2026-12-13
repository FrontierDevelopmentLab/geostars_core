import ee
import geemap


def gee_main(
    dndvi_body_thresh: float = -0.10,
    dred_body_thresh: float = 0.015,
    min_slope_deg: float = 6.0,
    toe_buffer_m: float = 45.0,
    sqm_per_household: float = 140.0,
) -> tuple[str, geemap.Map]:
    """Independent GEE oracle verification for the March 2018 Hrvatska Kostajnica landslide."""
    center = ee.Geometry.Point([16.560, 45.229])
    search_aoi = center.buffer(550).bounds()

    # 1. Elevation & slope from Copernicus DEM GLO-30 (preserving native 30 m projection) and NASA SRTM
    glo30_col = ee.ImageCollection("COPERNICUS/DEM/GLO30_2024_1").filterBounds(search_aoi).select("DEM")
    if glo30_col.size().getInfo() == 0:
        raise ValueError("Empty COPERNICUS/DEM/GLO30_2024_1 collection over Hrvatska Kostajnica.")
    glo30_proj = glo30_col.first().projection()
    glo30 = glo30_col.mosaic().setDefaultProjection(glo30_proj)
    slope = ee.Terrain.slope(glo30)
    srtm = ee.Image("USGS/SRTMGL1_003").select("elevation")

    # 2. Cloud Score+ helper
    cs_plus = ee.ImageCollection("GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED")

    def prep_s2_l1c(start_date: str, end_date: str) -> ee.Image:
        col = (
            ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
            .filterBounds(search_aoi)
            .filterDate(start_date, end_date)
            .linkCollection(cs_plus, ["cs_cdf"])
            .map(lambda img: img.updateMask(img.select("cs_cdf").gte(0.65)))
        )
        if col.size().getInfo() == 0:
            raise ValueError(f"No clear S2 L1C scenes in {start_date}..{end_date}")
        med = col.select(["B4", "B8", "B3", "B2"]).median().multiply(0.0001)
        ndvi = med.normalizedDifference(["B8", "B4"]).rename("NDVI")
        return med.addBands(ndvi)

    def prep_s2_sr(start_date: str, end_date: str) -> ee.Image:
        col = (
            ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
            .filterBounds(search_aoi)
            .filterDate(start_date, end_date)
            .linkCollection(cs_plus, ["cs_cdf"])
            .map(lambda img: img.updateMask(img.select("cs_cdf").gte(0.65)))
        )
        if col.size().getInfo() == 0:
            raise ValueError(f"No clear S2 SR scenes in {start_date}..{end_date}")
        med = col.select(["B4", "B8", "B3", "B2"]).median().multiply(0.0001)
        ndvi = med.normalizedDifference(["B8", "B4"]).rename("NDVI")
        return med.addBands(ndvi)

    # Core bare-soil main scarp from April 2017 vs April 2018 L1C anniversary pair
    l1c_pre = prep_s2_l1c("2017-04-01", "2017-05-05")
    l1c_post = prep_s2_l1c("2018-04-01", "2018-05-05")
    dndvi_l1c = l1c_post.select("NDVI").subtract(l1c_pre.select("NDVI"))
    dred_l1c = l1c_post.select("B4").subtract(l1c_pre.select("B4"))

    raw_scarp = (
        dndvi_l1c.lt(-0.18)
        .And(dred_l1c.gt(0.025))
        .And(l1c_post.select("NDVI").lt(0.38))
        .And(slope.gte(min_slope_deg))
        .clip(search_aoi)
    )

    scarp_vecs = raw_scarp.selfMask().reduceToVectors(
        geometry=center.buffer(350),
        scale=10,
        geometryType="polygon",
        eightConnected=True,
        maxPixels=1e8,
    )
    if scarp_vecs.size().getInfo() == 0:
        raise ValueError("Failed to detect bare-soil main scarp polygon near Hrvatska Kostajnica.")
    scarp_with_area = scarp_vecs.map(lambda f: f.set("area_m2", f.geometry().area(1)))
    main_scarp_feat = ee.Feature(scarp_with_area.sort("area_m2", False).first())
    main_scarp_geom = main_scarp_feat.geometry()
    bare_scarp_ha = float(main_scarp_geom.area(1).divide(10000.0).getInfo())
    scarp_hull_ha = float(main_scarp_geom.convexHull(1).area(1).divide(10000.0).getInfo())

    # Full disturbed hillslope body from S2 L2A SR (May-Aug 2017 vs April-May 2018)
    sr_pre = prep_s2_sr("2017-05-01", "2017-08-31")
    sr_post = prep_s2_sr("2018-04-01", "2018-05-20")
    dndvi_sr = sr_post.select("NDVI").subtract(sr_pre.select("NDVI"))
    dred_sr = sr_post.select("B4").subtract(sr_pre.select("B4"))

    hillslope_zone = main_scarp_geom.buffer(220).intersection(search_aoi, 1)
    body_raw = (
        dndvi_sr.lt(dndvi_body_thresh)
        .And(dred_sr.gt(dred_body_thresh))
        .And(slope.gte(min_slope_deg))
        .Or(raw_scarp)
    )
    body_closed = (
        body_raw.focal_max(radius=10, units="meters")
        .focal_min(radius=10, units="meters")
        .clip(hillslope_zone)
    )
    body_vecs = body_closed.selfMask().reduceToVectors(
        geometry=hillslope_zone,
        scale=10,
        geometryType="polygon",
        eightConnected=True,
        maxPixels=1e8,
    )
    scarp_prox = main_scarp_geom.buffer(60)
    slide_polys = body_vecs.filterBounds(scarp_prox)
    if slide_polys.size().getInfo() == 0:
        raise ValueError("Failed to delineate disturbed landslide body.")
    slide_geom = slide_polys.geometry()

    pixel_area_ha = ee.Image.pixelArea().divide(10000.0)
    slide_mask = body_closed.clip(slide_geom).selfMask()
    total_area_ha = float(
        pixel_area_ha.updateMask(slide_mask)
        .reduceRegion(ee.Reducer.sum(), slide_geom, scale=10, maxPixels=1e8)
        .get("area")
        .getInfo()
    )

    # 3. Crown-to-toe elevation drop on GLO-30 and SRTM across slide + toe zone
    elev_zone = slide_geom.buffer(20)
    glo30_stats = glo30.reduceRegion(
        reducer=ee.Reducer.minMax(), geometry=elev_zone, scale=30, maxPixels=1e8
    ).getInfo()
    srtm_stats = srtm.reduceRegion(
        reducer=ee.Reducer.minMax(), geometry=elev_zone, scale=30, maxPixels=1e8
    ).getInfo()
    if glo30_stats.get("DEM_max") is None or srtm_stats.get("elevation_max") is None:
        raise ValueError("Missing DEM min/max stats.")
    elev_drop_glo30 = float(glo30_stats["DEM_max"] - glo30_stats["DEM_min"])
    elev_drop_srtm = float(srtm_stats["elevation_max"] - srtm_stats["elevation_min"])

    # 4. Sentinel-1 GRD VV backscatter disruption (pre vs post March 13, 2018)
    def s1_abs_vv_diff(orbit_pass: str) -> tuple[float, float]:
        s1_base = (
            ee.ImageCollection("COPERNICUS/S1_GRD")
            .filterBounds(search_aoi)
            .filter(ee.Filter.eq("instrumentMode", "IW"))
            .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
            .filter(ee.Filter.eq("orbitProperties_pass", orbit_pass))
            .select("VV")
        )
        pre_c = s1_base.filterDate("2018-01-15", "2018-03-12")
        post_c = s1_base.filterDate("2018-03-14", "2018-04-30")
        if pre_c.size().getInfo() == 0 or post_c.size().getInfo() == 0:
            raise ValueError(f"Empty Sentinel-1 {orbit_pass} pre/post collection.")
        abs_diff = post_c.mean().subtract(pre_c.mean()).abs().rename("abs_vv")
        stats = abs_diff.reduceRegion(
            reducer=ee.Reducer.mean().combine(ee.Reducer.max(), sharedInputs=True),
            geometry=slide_geom,
            scale=10,
            maxPixels=1e8,
        ).getInfo()
        return float(stats["abs_vv_mean"]), float(stats["abs_vv_max"])

    s1_asc_mean, s1_asc_max = s1_abs_vv_diff("ASCENDING")
    s1_desc_mean, _ = s1_abs_vv_diff("DESCENDING")

    # 5. Exposed residential built-up footprint, clusters & gridded population (GHSL, 2018/2020)
    impact_zone = slide_geom.buffer(toe_buffer_m)
    ghs_built = (
        ee.ImageCollection("JRC/GHSL/P2023A/GHS_BUILT_S_10m")
        .filterBounds(search_aoi)
        .first()
    )
    res_built_m2_img = (
        ghs_built.select("built_surface")
        .subtract(ghs_built.select("built_surface_nres"))
        .max(0)
        .rename("res_m2")
    )
    res_built_sum = float(
        res_built_m2_img.reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=impact_zone,
            scale=10,
            maxPixels=1e8,
        )
        .get("res_m2")
        .getInfo()
    )
    est_households = res_built_sum / sqm_per_household

    res_clusters = (
        res_built_m2_img.gt(5.0)
        .selfMask()
        .reduceToVectors(
            geometry=impact_zone,
            scale=10,
            geometryType="polygon",
            eightConnected=True,
            maxPixels=1e8,
        )
    )
    cluster_count = int(res_clusters.size().getInfo())

    ghs_pop = (
        ee.ImageCollection("JRC/GHSL/P2023A/GHS_POP")
        .filterDate("2015-01-01", "2021-01-01")
        .first()
        .select("population_count")
    )
    pop_sum = float(
        ghs_pop.reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=impact_zone,
            scale=100,
            maxPixels=1e8,
        )
        .get("population_count")
        .getInfo()
    )

    # Build geemap visualization
    m = geemap.Map(center=[45.229, 16.560], zoom=15)
    m.addLayer(
        sr_post.select(["B4", "B3", "B2"]),
        {"min": 0.02, "max": 0.25},
        "Post-Event Sentinel-2 RGB (Apr-May 2018)",
    )
    m.addLayer(
        glo30.clip(search_aoi),
        {"min": 105, "max": 200, "palette": ["#1d4ed8", "#10b981", "#f59e0b", "#b91c1c"]},
        "Copernicus DEM GLO-30 (m)",
        False,
    )
    m.addLayer(slide_mask, {"palette": ["#f97316"]}, "Oracle Disturbed Landslide Body")
    m.addLayer(
        raw_scarp.clip(main_scarp_geom).selfMask(),
        {"palette": ["#dc2626"]},
        "Oracle Core Bare Scarp",
    )

    result_xml = f"""<RESULT>
  <VARIABLE_NAME>landslide_total_area</VARIABLE_NAME>
  <VALUE>{total_area_ha:.2f}</VALUE>
  <UNITS>ha</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>landslide_bare_scarp_area</VARIABLE_NAME>
  <VALUE>{bare_scarp_ha:.2f}</VALUE>
  <UNITS>ha</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>landslide_scarp_convex_hull_area</VARIABLE_NAME>
  <VALUE>{scarp_hull_ha:.2f}</VALUE>
  <UNITS>ha</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>elevation_drop_glo30</VARIABLE_NAME>
  <VALUE>{elev_drop_glo30:.2f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>elevation_drop_srtm</VARIABLE_NAME>
  <VALUE>{elev_drop_srtm:.2f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>sentinel1_grd_mean_abs_vv_change_asc</VARIABLE_NAME>
  <VALUE>{s1_asc_mean:.2f}</VALUE>
  <UNITS>dB</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>sentinel1_grd_mean_abs_vv_change_desc</VARIABLE_NAME>
  <VALUE>{s1_desc_mean:.2f}</VALUE>
  <UNITS>dB</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>sentinel1_grd_max_abs_vv_change_asc</VARIABLE_NAME>
  <VALUE>{s1_asc_max:.2f}</VALUE>
  <UNITS>dB</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>estimated_affected_households_ghsl</VARIABLE_NAME>
  <VALUE>{est_households:.1f}</VALUE>
  <UNITS>households</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>affected_residential_clusters_ghsl</VARIABLE_NAME>
  <VALUE>{cluster_count}</VALUE>
  <UNITS>count</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>affected_residential_built_surface</VARIABLE_NAME>
  <VALUE>{res_built_sum:.1f}</VALUE>
  <UNITS>m^2</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>affected_gridded_population_ghsl</VARIABLE_NAME>
  <VALUE>{pop_sum:.1f}</VALUE>
  <UNITS>persons</UNITS>
</RESULT>"""
    return result_xml, m
