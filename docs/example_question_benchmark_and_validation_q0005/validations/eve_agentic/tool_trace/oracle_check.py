import ee
import geemap


def _mask_s2_clouds(img: ee.Image) -> ee.Image:
    qa = img.select("QA60")
    cloud_bit_mask = 1 << 10
    cirrus_bit_mask = 1 << 11
    mask = (
        qa.bitwiseAnd(cloud_bit_mask).eq(0)
        .And(qa.bitwiseAnd(cirrus_bit_mask).eq(0))
    )
    return img.updateMask(mask).select(["B2", "B3", "B4", "B8", "B11"]).multiply(0.0001)


def gee_main(
    pre_ndvi_min: float = 0.45,
    post_ndvi_max: float = 0.35,
    dndvi_threshold: float = -0.20,
    min_hillslope_deg: float = 4.0,
) -> tuple[str, geemap.Map]:
    """Independent GEE empirical cross-check for the March 2018 Hrvatska Kostajnica landslide.

    Step 1: Blindly locates the fresh bare-marl main head scarp across Hrvatska Kostajnica
            using pre- vs. post-failure Sentinel-2 10 m NDVI loss (2017 vs. 2018).
    Step 2: Because rotational landslides strip vegetation completely at the steep main scarp
            while displacing vegetated slump blocks downslope to the slope break, delineates
            the affected SE-facing hillslope failure zone extending downslope (SE aspect)
            from the detected head-scarp crown to the slope-foot break (slope >= min_hillslope_deg)
            above the Una River terrace, and extracts total hillslope failure area, crown
            elevation, toe elevation, and total elevation drop from Copernicus GLO-30 DEM.
    """
    # Town-scale search AOI covering Hrvatska Kostajnica hillslopes
    search_aoi = ee.Geometry.Rectangle([16.515, 45.218, 16.565, 45.238])

    # Copernicus GLO-30 DEM (30 m orthometric height above EGM2008 geoid)
    dem_col = ee.ImageCollection("COPERNICUS/DEM/GLO30").filterBounds(search_aoi)
    native_proj = dem_col.first().projection()
    dem = dem_col.select("DEM").mosaic().setDefaultProjection(native_proj)
    terrain = ee.Terrain.products(dem)
    slope = terrain.select("slope")
    aspect = terrain.select("aspect")

    # Pre-event (Apr-Jul 2017) vs. Post-event (Apr-Jul 2018) Sentinel-2 10 m composites
    s2_pre_col = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(search_aoi)
        .filterDate("2017-04-15", "2017-07-15")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 35))
        .map(_mask_s2_clouds)
    )
    s2_post_col = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(search_aoi)
        .filterDate("2018-04-15", "2018-07-15")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 35))
        .map(_mask_s2_clouds)
    )

    if s2_pre_col.size().getInfo() == 0 or s2_post_col.size().getInfo() == 0:
        raise ValueError("Empty Sentinel-2 pre- or post-event collection.")

    s2_pre = s2_pre_col.median().clip(search_aoi)
    s2_post = s2_post_col.median().clip(search_aoi)

    ndvi_pre = s2_pre.normalizedDifference(["B8", "B4"]).rename("ndvi_pre")
    ndvi_post = s2_post.normalizedDifference(["B8", "B4"]).rename("ndvi_post")
    dndvi = ndvi_post.subtract(ndvi_pre).rename("dndvi")

    # Step 1: Detect the bare-earth main head scarp via abrupt NDVI drop on sloped terrain
    head_scarp_mask = (
        ndvi_pre.gt(pre_ndvi_min)
        .And(ndvi_post.lt(post_ndvi_max))
        .And(dndvi.lt(dndvi_threshold))
        .And(slope.gt(5.0))
        .And(dem.gt(108.0))
    ).selfMask()

    scarp_vectors = head_scarp_mask.reduceToVectors(
        geometry=search_aoi,
        scale=10,
        geometryType="polygon",
        eightConnected=True,
        maxPixels=1e8,
    )

    def _add_scarp_props(feat: ee.Feature) -> ee.Feature:
        geom = feat.geometry()
        elev = dem.reduceRegion(ee.Reducer.minMax(), geom, scale=10, maxPixels=1e7)
        return feat.set(
            {
                "area_m2": geom.area(1),
                "scarp_max_m": elev.get("DEM_max"),
                "scarp_min_m": elev.get("DEM_min"),
            }
        )

    ranked_scarps = scarp_vectors.map(_add_scarp_props).sort("area_m2", False)
    if ranked_scarps.size().getInfo() == 0:
        raise ValueError("No head-scarp vegetation-loss polygon detected.")

    main_scarp = ee.Feature(ranked_scarps.first())
    scarp_geom = main_scarp.geometry()
    scarp_info = main_scarp.toDictionary().getInfo()
    scarp_crown_m = float(scarp_info["scarp_max_m"])
    scarp_bare_area_m2 = float(scarp_info["area_m2"])
    scarp_centroid = scarp_geom.centroid(1).coordinates().getInfo()

    # Step 2: Delineate the rotational hillslope failure zone downslope (SE aspect: 60-210 deg)
    # from the detected head-scarp crown (<= scarp_crown_m + 2 m) down to the slope-foot break
    # (slope >= min_hillslope_deg and elevation >= 110 m above the ~100 m Una River floodplain)
    # within the local hillslope corridor surrounding the detected scarp.
    local_corridor = scarp_geom.buffer(220)
    hillslope_unit_mask = (
        slope.gte(min_hillslope_deg)
        .And(aspect.gte(60).And(aspect.lte(210)))
        .And(dem.lte(scarp_crown_m + 2.0))
        .And(dem.gte(110.0))
    ).clip(local_corridor).selfMask()

    unit_vectors = hillslope_unit_mask.reduceToVectors(
        geometry=local_corridor,
        scale=10,
        geometryType="polygon",
        eightConnected=True,
        maxPixels=1e8,
    ).filterBounds(scarp_geom)

    def _add_unit_props(feat: ee.Feature) -> ee.Feature:
        geom = feat.geometry()
        elev = dem.reduceRegion(ee.Reducer.minMax(), geom, scale=10, maxPixels=1e7)
        return feat.set(
            {
                "area_m2": geom.area(1),
                "crown_m": elev.get("DEM_max"),
                "toe_m": elev.get("DEM_min"),
            }
        )

    ranked_units = unit_vectors.map(_add_unit_props).sort("area_m2", False)
    if ranked_units.size().getInfo() == 0:
        raise ValueError("No connected SE hillslope unit intersecting head scarp.")

    landslide_unit = ee.Feature(ranked_units.first())
    unit_info = landslide_unit.toDictionary().getInfo()

    total_area_m2 = float(unit_info["area_m2"])
    crown_elev_m = max(scarp_crown_m, float(unit_info["crown_m"]))
    toe_elev_m = float(unit_info["toe_m"])
    elev_drop_m = crown_elev_m - toe_elev_m

    m = geemap.Map(center=[float(scarp_centroid[1]), float(scarp_centroid[0])], zoom=16)
    m.addLayer(s2_pre, {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.22}, "Sentinel-2 RGB Pre-Event (2017)")
    m.addLayer(s2_post, {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.22}, "Sentinel-2 RGB Post-Event (2018)")
    m.addLayer(
        dndvi,
        {"min": -0.5, "max": 0.2, "palette": ["#991b1b", "#fca5a5", "#f8fafc", "#86efac", "#166534"]},
        "Sentinel-2 dNDVI (2018 - 2017)",
    )
    m.addLayer(
        dem.clip(search_aoi),
        {"min": 100, "max": 195, "palette": ["#0284c7", "#22c55e", "#eab308", "#dc2626", "#fef2f2"]},
        "Copernicus GLO-30 DEM (m)",
        False,
    )
    m.addLayer(
        ee.FeatureCollection([landslide_unit]),
        {"color": "#f59e0b"},
        "SE Hillslope Rotational Failure Zone",
    )
    m.addLayer(
        ee.FeatureCollection([main_scarp]),
        {"color": "#dc2626"},
        f"Bare-Marl Main Head Scarp ({scarp_bare_area_m2:.0f} m^2)",
    )

    result_xml = (
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>landslide_total_area</VARIABLE_NAME>\n"
        f"  <VALUE>{total_area_m2:.1f}</VALUE>\n"
        f"  <UNITS>m^2</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>elevation_drop</VARIABLE_NAME>\n"
        f"  <VALUE>{elev_drop_m:.1f}</VALUE>\n"
        f"  <UNITS>m</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>crown_elevation</VARIABLE_NAME>\n"
        f"  <VALUE>{crown_elev_m:.1f}</VALUE>\n"
        f"  <UNITS>m</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>toe_elevation</VARIABLE_NAME>\n"
        f"  <VALUE>{toe_elev_m:.1f}</VALUE>\n"
        f"  <UNITS>m</UNITS>\n"
        f"</RESULT>"
    )
    return result_xml, m
