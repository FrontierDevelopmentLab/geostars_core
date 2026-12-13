import ee
import geemap


def _mask_s2_qa60(img: ee.Image) -> ee.Image:
    qa = img.select("QA60")
    cloud_bit_mask = 1 << 10
    cirrus_bit_mask = 1 << 11
    mask = qa.bitwiseAnd(cloud_bit_mask).eq(0).And(qa.bitwiseAnd(cirrus_bit_mask).eq(0))
    return img.updateMask(mask).select(["B2", "B3", "B4", "B8"]).multiply(0.0001)


def gee_main(
    dndvi_bare_threshold: float = -0.15,
    dndvi_disturbed_threshold: float = -0.08,
    closing_radius_m: float = 25.0,
    min_slope_deg: float = 3.0,
) -> tuple[str, geemap.Map]:
    # Stari put / SE Kubarnovo brdo hillslope AOI in Hrvatska Kostajnica (OSM: 45.2274N, 16.5607E)
    aoi = ee.Geometry.Rectangle([16.553, 45.224, 16.566, 45.233])

    s2_pre_col = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2017-04-15", "2017-07-15")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 25))
        .map(_mask_s2_qa60)
    )
    s2_post_col = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2018-03-20", "2018-06-30")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 25))
        .map(_mask_s2_qa60)
    )

    pre_count = s2_pre_col.size().getInfo()
    post_count = s2_post_col.size().getInfo()
    if not pre_count or not post_count:
        raise ValueError(f"Empty Sentinel-2 collection: pre={pre_count}, post={post_count}")

    s2_pre = s2_pre_col.median()
    s2_post = s2_post_col.median()

    ndvi_pre = s2_pre.normalizedDifference(["B8", "B4"]).rename("ndvi_pre")
    ndvi_post = s2_post.normalizedDifference(["B8", "B4"]).rename("ndvi_post")
    dndvi = ndvi_post.subtract(ndvi_pre).rename("dndvi")

    # 30 m SRTM static DEM for pre-failure hillslope topography (crown-to-toe relief)
    srtm = ee.Image("USGS/SRTMGL1_003").select("elevation")
    slope = ee.Terrain.slope(srtm)

    # Bare scarp + disturbed rotational hillslope canopy loss, morphologically closed over rafted blocks
    bare_scarp = dndvi.lt(dndvi_bare_threshold).And(ndvi_post.lt(0.52)).And(slope.gte(min_slope_deg)).And(srtm.gte(108))
    disturbed_slope = (
        dndvi.lt(dndvi_disturbed_threshold)
        .And(ndvi_pre.gt(0.45))
        .And(slope.gte(min_slope_deg))
        .And(srtm.gte(108))
        .And(srtm.lte(185))
    )
    closed_body = (
        disturbed_slope.focal_max(closing_radius_m, "circle", "meters")
        .focal_min(closing_radius_m, "circle", "meters")
        .selfMask()
    )

    vectors = closed_body.reduceToVectors(
        geometry=aoi,
        scale=10,
        geometryType="polygon",
        eightConnected=True,
        maxPixels=1e8,
    )
    vec_count = vectors.size().getInfo()
    if not vec_count:
        raise ValueError("No connected landslide disturbance polygons detected over Stari put AOI.")

    def _add_area(feat: ee.Feature) -> ee.Feature:
        return feat.set("area_m2", feat.geometry().area(maxError=1))

    vectors_with_area = vectors.map(_add_area).sort("area_m2", False)
    main_body = ee.Feature(vectors_with_area.first())
    main_geom = main_body.geometry()

    disturbed_area_ha = float(main_body.get("area_m2").getInfo()) / 10000.0
    bare_scarp_dict = (
        bare_scarp.selfMask()
        .multiply(ee.Image.pixelArea())
        .reduceRegion(reducer=ee.Reducer.sum(), geometry=main_geom.buffer(20), scale=10, maxPixels=1e8)
        .getInfo()
    )
    bare_scarp_ha = float(list(bare_scarp_dict.values())[0] or 0.0) / 10000.0
    centroid_coords = main_geom.centroid(maxError=1).coordinates().getInfo()

    # Crown-to-toe topographic elevation difference across the landslide body
    elev_stats = srtm.reduceRegion(
        reducer=ee.Reducer.minMax(),
        geometry=main_geom.buffer(15),
        scale=10,
        maxPixels=1e8,
    ).getInfo()
    elev_min = elev_stats.get("elevation_min")
    elev_max = elev_stats.get("elevation_max")
    if elev_min is None or elev_max is None:
        raise ValueError(f"Failed to extract DEM min/max over landslide body: {elev_stats}")
    elev_drop_m = float(elev_max) - float(elev_min)

    m = geemap.Map()
    m.setCenter(centroid_coords[0], centroid_coords[1], 16)
    m.addLayer(s2_pre, {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.22}, "S2 Pre-Landslide RGB (Spring/Summer 2017)")
    m.addLayer(s2_post, {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.22}, "S2 Post-Landslide RGB (Spring 2018)")
    m.addLayer(dndvi.clip(aoi), {"min": -0.5, "max": 0.2, "palette": ["d7191c", "fdae61", "ffffbf", "a6d96a", "1a9641"]}, "Sentinel-2 dNDVI (2018 - 2017)")
    m.addLayer(closed_body, {"palette": ["ff8800"]}, "Disturbed Rotational Slide Footprint (10 m)")
    m.addLayer(bare_scarp.selfMask(), {"palette": ["ff0000"]}, "Exposed Bare-Earth Scarp Core (10 m)")

    # Emit only the two directly GEE-observable target quantities (area in hectares, crown-to-toe drop in m)
    # Note: GEE lacks Sentinel-1 SLC phase for DInSAR cm LOS and sub-meter post-event DEMs/building damage counts.
    result_xml = f"""<RESULT>
  <VARIABLE_NAME>optical_disturbed_landslide_area_ha</VARIABLE_NAME>
  <VALUE>{disturbed_area_ha:.2f}</VALUE>
  <UNITS>hectares</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>crown_to_toe_elevation_drop_m</VARIABLE_NAME>
  <VALUE>{elev_drop_m:.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<!--bare_scarp_core_ha={bare_scarp_ha:.2f},crown_elev_m={float(elev_max):.1f},toe_elev_m={float(elev_min):.1f},lon={centroid_coords[0]:.5f},lat={centroid_coords[1]:.5f}-->"""
    return result_xml, m
