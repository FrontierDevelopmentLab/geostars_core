import ee
import geemap


def _mask_s2_clouds(image: ee.Image) -> ee.Image:
    qa = image.select("QA60")
    cloud_bit_mask = 1 << 10
    cirrus_bit_mask = 1 << 11
    mask = qa.bitwiseAnd(cloud_bit_mask).eq(0).And(
        qa.bitwiseAnd(cirrus_bit_mask).eq(0)
    )
    scaled = image.select(["B2", "B3", "B4", "B8", "B11"]).multiply(0.0001)
    ndvi = scaled.normalizedDifference(["B8", "B4"]).rename("NDVI")
    bsi = (
        scaled.select("B11")
        .add(scaled.select("B4"))
        .subtract(scaled.select("B8").add(scaled.select("B2")))
        .divide(
            scaled.select("B11")
            .add(scaled.select("B4"))
            .add(scaled.select("B8"))
            .add(scaled.select("B2"))
        )
        .rename("BSI")
    )
    return scaled.addBands([ndvi, bsi]).updateMask(mask)


def gee_main(
    dndvi_threshold: float = -0.18,
    dbsi_threshold: float = 0.08,
    morph_radius_m: float = 35.0,
) -> tuple[str, geemap.Map]:
    # Southeastern slope of Kubarnovo brdo & Stari put in Hrvatska Kostajnica
    aoi = ee.Geometry.Rectangle([16.552, 45.223, 16.568, 45.234])

    s2_pre = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2017-05-15", "2017-09-15")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 25))
        .map(_mask_s2_clouds)
    )
    s2_post = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2018-03-20", "2018-07-31")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 25))
        .map(_mask_s2_clouds)
    )

    pre_count = s2_pre.size().getInfo()
    post_count = s2_post.size().getInfo()
    if not pre_count or not post_count:
        raise ValueError(
            f"Empty Sentinel-2 collection (pre={pre_count}, post={post_count})"
        )

    comp_pre = s2_pre.median().clip(aoi)
    comp_post = s2_post.median().clip(aoi)

    dndvi = comp_post.select("NDVI").subtract(comp_pre.select("NDVI")).rename("dNDVI")
    dbsi = comp_post.select("BSI").subtract(comp_pre.select("BSI")).rename("dBSI")

    dem = ee.Image("USGS/SRTMGL1_003").select("elevation").clip(aoi)
    slope = ee.Terrain.slope(dem)

    # Bare scarp, lateral shear, and disrupted earthflow/toe zones on Kubarnovo brdo slope above Una valley (>108 m asl)
    scar_pixels = (
        dndvi.lt(dndvi_threshold)
        .And(dbsi.gt(dbsi_threshold))
        .And(dem.gte(108.0))
        .And(dem.lte(188.0))
        .And(slope.gte(3.0))
    )

    # Morphological closing across coherent rotational blocks surrounded by bare headscarp & flanks
    landslide_envelope = (
        scar_pixels.focal_max(morph_radius_m, "circle", "meters")
        .focal_min(morph_radius_m * 0.75, "circle", "meters")
        .selfMask()
        .rename("scar")
    )

    vectors = landslide_envelope.reduceToVectors(
        geometry=aoi,
        scale=10,
        geometryType="polygon",
        eightConnected=True,
        maxPixels=1e8,
    )

    def _add_area(feat: ee.Feature) -> ee.Feature:
        hull = feat.geometry().convexHull(1)
        return feat.set(
            {
                "area_m2": feat.geometry().area(1),
                "hull_area_m2": hull.area(1),
            }
        )

    vectors_with_area = vectors.map(_add_area).sort("area_m2", False)
    vec_count = vectors_with_area.size().getInfo()
    if not vec_count:
        raise ValueError("No hillside landslide scar polygons detected on Kubarnovo brdo.")

    main_scar = ee.Feature(vectors_with_area.first())
    scar_geom = main_scar.geometry()
    hull_geom = scar_geom.convexHull(1)
    hull_area_m2 = float(main_scar.get("hull_area_m2").getInfo())

    # Sample SRTM 30m DEM over the convex landslide footprint (plus 15 m rim buffer)
    elev_stats = dem.reduceRegion(
        reducer=ee.Reducer.minMax().combine(ee.Reducer.mean(), sharedInputs=True),
        geometry=hull_geom.buffer(15),
        scale=10,
        maxPixels=1e8,
    ).getInfo()

    crown_elev_m = elev_stats.get("elevation_max")
    toe_elev_m = elev_stats.get("elevation_min")
    if crown_elev_m is None or toe_elev_m is None:
        raise ValueError(f"Missing DEM statistics over landslide hull: {elev_stats}")

    crown_elev_m = float(crown_elev_m)
    toe_elev_m = float(toe_elev_m)
    elev_drop_m = crown_elev_m - toe_elev_m

    m = geemap.Map()
    m.centerObject(hull_geom, 16)
    m.addLayer(
        comp_pre,
        {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.22},
        "Sentinel-2 RGB Pre-Landslide (Summer 2017)",
    )
    m.addLayer(
        comp_post,
        {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.22},
        "Sentinel-2 RGB Post-Landslide (Spring/Summer 2018)",
    )
    m.addLayer(
        dndvi,
        {"min": -0.5, "max": 0.2, "palette": ["#b91c1c", "#fca5a5", "#f8fafc", "#15803d"]},
        "Sentinel-2 dNDVI (2018 - 2017)",
    )
    m.addLayer(
        dem,
        {"min": 95, "max": 195, "palette": ["#0284c7", "#bef264", "#d97706", "#7c2d12"]},
        "SRTM 30m Elevation (m asl)",
        False,
    )
    m.addLayer(
        ee.FeatureCollection([ee.Feature(hull_geom)]),
        {"color": "#dc2626"},
        "Detected Landslide Optical Scar Hull",
    )

    result_xml = f"""<RESULT>
  <VARIABLE_NAME>landslide_optical_scar_area_m2</VARIABLE_NAME>
  <VALUE>{hull_area_m2:.1f}</VALUE>
  <UNITS>m²</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>elevation_drop_m</VARIABLE_NAME>
  <VALUE>{elev_drop_m:.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>crown_elevation_m</VARIABLE_NAME>
  <VALUE>{crown_elev_m:.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>toe_elevation_m</VARIABLE_NAME>
  <VALUE>{toe_elev_m:.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>"""
    return result_xml, m
