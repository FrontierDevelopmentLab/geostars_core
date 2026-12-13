import ee
import geemap


def gee_main(
    dndvi_threshold: float = 0.12,
    red_post_min: float = 0.06,
    min_elev_m: float = 110.0,
) -> tuple[str, geemap.Map]:
    """Independent GEE empirical cross-check of the March 13, 2018 Hrvatska Kostajnica landslide.

    Computes the two GEE-measurable quantities asked in q0005 over the south-eastern slope
    of Kubarnovo brdo above Stari put (45.2286 N, 16.5599 E):
      1. Total disturbed landslide area (ha) from 10 m Sentinel-2 (COPERNICUS/S2_HARMONIZED)
         matched Apr-Jun 2017 vs. Mar 15-Jun 2018 vegetation/bare-soil change.
      2. Crown-to-toe elevation drop (m) across the landslide footprint from 30 m Copernicus
         DEM (COPERNICUS/DEM/GLO30).
    (Note: Sentinel-1 DInSAR LOS phase displacement requires complex SLC data unavailable in
    GEE's amplitude-only COPERNICUS/S1_GRD archive, and household damage counts require field/UAV survey.)
    """
    aoi = ee.Geometry.Rectangle([16.552, 45.223, 16.568, 45.235])

    def mask_s2_clouds(img: ee.Image) -> ee.Image:
        qa = img.select("QA60")
        cloud_bit = 1 << 10
        cirrus_bit = 1 << 11
        mask = qa.bitwiseAnd(cloud_bit).eq(0).And(qa.bitwiseAnd(cirrus_bit).eq(0))
        return img.updateMask(mask).select(["B2", "B3", "B4", "B8"]).multiply(0.0001)

    s2 = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(aoi)
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 30))
    )

    s2_pre_col = s2.filterDate("2017-04-01", "2017-06-30")
    s2_post_col = s2.filterDate("2018-03-15", "2018-06-30")

    if s2_pre_col.size().getInfo() == 0 or s2_post_col.size().getInfo() == 0:
        raise ValueError("Insufficient Sentinel-2 imagery over Hrvatska Kostajnica AOI")

    pre = s2_pre_col.map(mask_s2_clouds).median().clip(aoi)
    post = s2_post_col.map(mask_s2_clouds).median().clip(aoi)

    ndvi_pre = pre.normalizedDifference(["B8", "B4"]).rename("ndvi_pre")
    ndvi_post = post.normalizedDifference(["B8", "B4"]).rename("ndvi_post")
    dndvi = ndvi_pre.subtract(ndvi_post).rename("dndvi")

    dem_col = ee.ImageCollection("COPERNICUS/DEM/GLO30").filterBounds(aoi).select("DEM")
    if dem_col.size().getInfo() == 0:
        raise ValueError("Empty COPERNICUS/DEM/GLO30 collection over Hrvatska Kostajnica AOI")
    dem = dem_col.mosaic().setDefaultProjection("EPSG:32633", None, 30).clip(aoi)
    slope = ee.Terrain.slope(dem)

    # Disturbed landslide zone: vegetated pre-failure hillslope exhibiting vegetation loss and soil exposure
    scar_candidates = (
        ndvi_pre.gt(0.40)
        .And(dndvi.gt(dndvi_threshold))
        .And(post.select("B4").gt(red_post_min))
        .And(dem.gt(min_elev_m))
        .And(slope.gt(3.0))
        .selfMask()
    )

    proj_10m = ee.Projection("EPSG:32633").atScale(10)
    cc = scar_candidates.reproject(proj_10m).connectedComponents(
        connectedness=ee.Kernel.square(1), maxSize=1024
    )
    patch_sizes = cc.select("labels").connectedPixelCount(maxSize=1024, eightConnected=True)

    max_pixels_dict = patch_sizes.reduceRegion(
        reducer=ee.Reducer.max(),
        geometry=aoi,
        scale=10,
        maxPixels=1e8,
    ).getInfo()
    max_pixels = max_pixels_dict.get("labels")
    if max_pixels is None or max_pixels == 0:
        raise ValueError("No connected landslide disturbance detected in Hrvatska Kostajnica AOI")

    main_scar_mask = patch_sizes.eq(max_pixels).selfMask()

    scar_vec = main_scar_mask.reduceToVectors(
        geometry=aoi,
        crs="EPSG:32633",
        scale=10,
        geometryType="polygon",
        eightConnected=True,
        maxPixels=1e8,
    )
    scar_geom = scar_vec.geometry()
    # 15 m morphological closing buffer captures full scarp-to-toe landslide body including rafted blocks
    landslide_body = scar_geom.buffer(15).buffer(-5)

    disturbed_area_ha = float(landslide_body.area(1).getInfo()) / 10000.0

    elev_stats = dem.reduceRegion(
        reducer=ee.Reducer.minMax(),
        geometry=scar_geom.buffer(15),
        scale=10,
        maxPixels=1e8,
    ).getInfo()
    elev_min = elev_stats.get("DEM_min")
    elev_max = elev_stats.get("DEM_max")
    if elev_min is None or elev_max is None:
        raise ValueError(f"Failed to extract DEM min/max over landslide scar: {elev_stats}")
    elev_drop_m = float(elev_max) - float(elev_min)

    centroid_lonlat = scar_geom.centroid(1).coordinates().getInfo()

    result_xml = f"""<RESULT>
  <VARIABLE_NAME>landslide_disturbed_area</VARIABLE_NAME>
  <VALUE>{disturbed_area_ha:.2f}</VALUE>
  <UNITS>ha</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>elevation_drop</VARIABLE_NAME>
  <VALUE>{elev_drop_m:.2f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>"""

    m = geemap.Map()
    m.set_center(centroid_lonlat[0], centroid_lonlat[1], 16)
    m.add_layer(pre, {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.22}, "Sentinel-2 RGB Pre (Apr-Jun 2017)")
    m.add_layer(post, {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.22}, "Sentinel-2 RGB Post (Mar-Jun 2018)")
    m.add_layer(dndvi, {"min": -0.2, "max": 0.5, "palette": ["blue", "white", "orange", "red"]}, "dNDVI (2017 - 2018)")
    m.add_layer(dem, {"min": 95, "max": 200, "palette": ["2b83ba", "abdda4", "ffffbf", "fdae61", "d7191c"]}, "Copernicus DEM GLO-30 (m)", False)
    m.add_layer(main_scar_mask, {"palette": ["ff0055"]}, "Detected March 2018 Landslide Scar")

    return result_xml, m
