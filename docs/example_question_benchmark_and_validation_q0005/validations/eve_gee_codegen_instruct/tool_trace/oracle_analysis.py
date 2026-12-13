import ee
import geemap


def mask_s2_clouds(image: ee.Image) -> ee.Image:
    qa = image.select("QA60")
    cloud_bit_mask = 1 << 10
    cirrus_bit_mask = 1 << 11
    mask = qa.bitwiseAnd(cloud_bit_mask).eq(0).And(
        qa.bitwiseAnd(cirrus_bit_mask).eq(0)
    )
    return image.updateMask(mask)


def add_spectral_indices(image: ee.Image) -> ee.Image:
    ndvi = image.normalizedDifference(["B8", "B4"]).rename("ndvi")
    # Bare Soil Index: ((SWIR1 + Red) - (NIR + Blue)) / ((SWIR1 + Red) + (NIR + Blue))
    num = image.select("B11").add(image.select("B4")).subtract(
        image.select("B8").add(image.select("B2"))
    )
    den = image.select("B11").add(image.select("B4")).add(
        image.select("B8").add(image.select("B2"))
    )
    bsi = num.divide(den).rename("bsi")
    return image.addBands([ndvi, bsi])


def gee_main(
    dndvi_cutoff: float = -0.15,
    dbsi_cutoff: float = 0.08,
    min_elev_m: float = 108.0,
    min_slope_deg: float = 4.0,
) -> tuple[str, geemap.Map]:
    # Hrvatska Kostajnica / Kubarnovo brdo search AOI (north of Una River)
    kostajnica_aoi = ee.Geometry.Rectangle([16.520, 45.220, 16.575, 45.242])

    # Candidate's hardcoded placeholder polygon from answer.txt (0.02 x 0.02 deg south of 45.22N)
    candidate_poly = ee.Geometry.Polygon(
        [[[16.52, 45.22], [16.54, 45.22], [16.54, 45.20], [16.52, 45.20]]]
    )
    candidate_poly_area_ha = candidate_poly.area(maxError=1).divide(10000)

    # SRTM 30m DEM (non-deprecated global 1-arcsecond DEM) for terrain & crown-to-toe relief
    dem = ee.Image("USGS/SRTMGL1_003").select("elevation")
    slope = ee.Terrain.slope(dem)

    # Sentinel-2 Harmonized pre-event (May-Aug 2017) vs immediate post-event (Mar 15 - Jul 31, 2018)
    s2 = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(kostajnica_aoi)
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 25))
        .map(mask_s2_clouds)
        .map(add_spectral_indices)
    )
    pre_col = s2.filterDate("2017-05-01", "2017-08-31")
    post_col = s2.filterDate("2018-03-15", "2018-07-31")

    pre_count = pre_col.size().getInfo()
    post_count = post_col.size().getInfo()
    if pre_count == 0 or post_count == 0:
        raise ValueError(f"Empty Sentinel-2 collection (pre={pre_count}, post={post_count})")

    pre_med = pre_col.median().clip(kostajnica_aoi)
    post_med = post_col.median().clip(kostajnica_aoi)

    dndvi = post_med.select("ndvi").subtract(pre_med.select("ndvi")).rename("dndvi")
    dbsi = post_med.select("bsi").subtract(pre_med.select("bsi")).rename("dbsi")

    # Bare-earth landslide scar across both upper forest scarp and lower Stari put residential/orchard slope
    scar_mask = (
        dndvi.lt(dndvi_cutoff)
        .And(dbsi.gt(dbsi_cutoff))
        .And(pre_med.select("ndvi").gt(0.30))
        .And(dem.gte(min_elev_m))
        .And(slope.gte(min_slope_deg))
    )
    connected = scar_mask.selfMask().connectedPixelCount(maxSize=512, eightConnected=True)
    clean_scar = scar_mask.And(connected.gte(12)).selfMask().rename("scar")

    vectors = clean_scar.reduceToVectors(
        geometry=kostajnica_aoi,
        scale=10,
        geometryType="polygon",
        eightConnected=True,
        maxPixels=1e8,
    )

    def add_area(feat: ee.Feature) -> ee.Feature:
        area_ha = feat.geometry().area(maxError=1).divide(10000)
        return feat.set("area_ha", area_ha)

    vectors_with_area = vectors.map(add_area).sort("area_ha", False)
    vec_count = vectors_with_area.size().getInfo()
    if vec_count == 0:
        raise ValueError("No hillslope landslide scar polygons detected under current thresholds.")

    main_scar = ee.Feature(vectors_with_area.first())
    main_scar_geom = main_scar.geometry()
    centroid_coords = main_scar_geom.centroid(maxError=1).coordinates().getInfo()

    # Aggregate disturbed bare-soil patches across the ~300 x 300 m Kubarnovo brdo landslide complex
    landslide_complex = vectors_with_area.filterBounds(main_scar_geom.buffer(150))
    complex_geom = landslide_complex.geometry()
    bare_scar_area_ha = float(complex_geom.area(maxError=1).divide(10000).getInfo())
    convex_hull_area_ha = float(
        complex_geom.convexHull(maxError=1).area(maxError=1).divide(10000).getInfo()
    )

    # Crown-to-toe elevation drop across the landslide envelope (+45 m buffer for 30 m DEM crown/toe cells)
    elev_stats = dem.reduceRegion(
        reducer=ee.Reducer.minMax(),
        geometry=complex_geom.convexHull(maxError=1).buffer(45),
        scale=30,
        maxPixels=1e8,
    ).getInfo()
    dem_min = elev_stats.get("elevation_min")
    dem_max = elev_stats.get("elevation_max")
    if dem_min is None or dem_max is None:
        raise ValueError("Failed to extract SRTM elevation min/max over landslide envelope.")
    elev_drop_m = float(dem_max) - float(dem_min)

    # Verify Sentinel-1 GRD scene count in March 2018 (amplitude-only in GEE; no complex SLC phase)
    s1_col = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(kostajnica_aoi)
        .filterDate("2018-03-01", "2018-03-31")
        .filter(ee.Filter.eq("instrumentMode", "IW"))
    )
    s1_count = int(s1_col.size().getInfo())
    cand_area_val = float(candidate_poly_area_ha.getInfo())

    result_xml = "\n".join(
        [
            f"<RESULT><VARIABLE_NAME>landslide_area</VARIABLE_NAME><VALUE>{convex_hull_area_ha:.2f}</VALUE><UNITS>ha</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>exposed_bare_scar_area</VARIABLE_NAME><VALUE>{bare_scar_area_ha:.2f}</VALUE><UNITS>ha</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>elevation_drop</VARIABLE_NAME><VALUE>{elev_drop_m:.1f}</VALUE><UNITS>m</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>scar_crown_elevation</VARIABLE_NAME><VALUE>{float(dem_max):.1f}</VALUE><UNITS>m</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>scar_toe_elevation</VARIABLE_NAME><VALUE>{float(dem_min):.1f}</VALUE><UNITS>m</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>scar_centroid_lon</VARIABLE_NAME><VALUE>{centroid_coords[0]:.5f}</VALUE><UNITS>deg</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>scar_centroid_lat</VARIABLE_NAME><VALUE>{centroid_coords[1]:.5f}</VALUE><UNITS>deg</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>candidate_placeholder_polygon_area</VARIABLE_NAME><VALUE>{cand_area_val:.2f}</VALUE><UNITS>ha</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>s1_grd_march2018_scenes_no_phase</VARIABLE_NAME><VALUE>{s1_count}</VALUE><UNITS>count</UNITS></RESULT>",
        ]
    )

    m = geemap.Map(center=[centroid_coords[1], centroid_coords[0]], zoom=14)
    rgb_vis = {"bands": ["B4", "B3", "B2"], "min": 300, "max": 2500}
    m.addLayer(pre_med, rgb_vis, "Sentinel-2 Pre-Landslide RGB (May-Aug 2017)")
    m.addLayer(post_med, rgb_vis, "Sentinel-2 Post-Landslide RGB (Mar-Jul 2018)")
    m.addLayer(
        dndvi,
        {"min": -0.5, "max": 0.3, "palette": ["#b91c1c", "#f97316", "#fef08a", "#16a34a"]},
        "Sentinel-2 dNDVI (Post - Pre)",
    )
    m.addLayer(
        clean_scar,
        {"palette": ["#ef4444"]},
        "Detected March 2018 Bare-Soil Landslide Scar (10 m)",
    )
    m.addLayer(
        ee.FeatureCollection([ee.Feature(complex_geom.convexHull(maxError=1))]).style(
            color="f59e0b", fillColor="00000000", width=2
        ),
        {},
        "Kubarnovo Brdo Landslide Envelope",
    )
    m.addLayer(
        ee.FeatureCollection([ee.Feature(candidate_poly)]).style(
            color="2563eb", fillColor="00000000", width=2
        ),
        {},
        "Candidate Hardcoded Dummy Polygon (348.4 ha, in BiH)",
    )

    return result_xml, m
