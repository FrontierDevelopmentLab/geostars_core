import ee
import geemap


def _mask_s2_clouds(image: ee.Image) -> ee.Image:
    qa = image.select("QA60")
    cloud_bit_mask = 1 << 10
    cirrus_bit_mask = 1 << 11
    mask = (
        qa.bitwiseAnd(cloud_bit_mask)
        .eq(0)
        .And(qa.bitwiseAnd(cirrus_bit_mask).eq(0))
    )
    return image.updateMask(mask).select(["B2", "B3", "B4", "B8", "B11"]).multiply(0.0001)


def gee_main(
    dndvi_threshold: float = -0.15,
    min_slope_deg: float = 4.0,
) -> tuple[str, geemap.Map]:
    # Exact OpenStreetMap location of Stari put on the SE slope of Kubarnovo brdo, Hrvatska Kostajnica
    # OSM way 229981311: lat=45.22741, lon=16.56065, bbox=[45.22607..45.22908, 16.55950..16.56102]
    stari_put_center = ee.Geometry.Point([16.5603, 45.2276])
    search_aoi = ee.Geometry.Rectangle([16.554, 45.223, 16.567, 45.233])
    landslide_zone = stari_put_center.buffer(150, 1).bounds()  # ~300 x 300 m Stari put slope zone

    # 30 m Copernicus GLO-30 Digital Surface Model
    dem_col = ee.ImageCollection("COPERNICUS/DEM/GLO30").filterBounds(search_aoi).select("DEM")
    if dem_col.size().getInfo() == 0:
        raise ValueError("Empty COPERNICUS/DEM/GLO30 collection over Stari put, Hrvatska Kostajnica.")
    dem = dem_col.mosaic().setDefaultProjection("EPSG:32633", None, 30)
    slope = ee.Terrain.slope(dem)

    # Pre-event (Apr-Aug 2017) vs. immediate post-event (Mar 15 - Jul 31, 2018) 10 m Sentinel-2
    s2_pre_col = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(search_aoi)
        .filterDate("2017-04-01", "2017-08-31")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 35))
        .map(_mask_s2_clouds)
    )
    s2_post_col = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(search_aoi)
        .filterDate("2018-03-15", "2018-07-31")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 35))
        .map(_mask_s2_clouds)
    )
    if s2_pre_col.size().getInfo() == 0 or s2_post_col.size().getInfo() == 0:
        raise ValueError("Insufficient clear Sentinel-2 scenes for 2017/2018 comparison.")

    s2_pre = s2_pre_col.median()
    s2_post = s2_post_col.median()

    ndvi_pre = s2_pre.normalizedDifference(["B8", "B4"]).rename("ndvi_pre")
    ndvi_post = s2_post.normalizedDifference(["B8", "B4"]).rename("ndvi_post")
    dndvi = ndvi_post.subtract(ndvi_pre).rename("dndvi")

    # Landslide bare-soil / vegetation-loss scar within the Kubarnovo brdo / Stari put hillslope
    hillslope_aoi = stari_put_center.buffer(300, 1)
    scar_mask = (
        dndvi.lt(dndvi_threshold)
        .And(dem.gt(108.0))
        .And(slope.gt(min_slope_deg))
        .clip(hillslope_aoi)
        .selfMask()
    )

    # Total disturbed bare-earth scar area (m^2) within the Kubarnovo brdo / Stari put slope
    scar_area_dict = (
        ee.Image.pixelArea()
        .updateMask(scar_mask)
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=hillslope_aoi,
            crs="EPSG:32633",
            scale=10,
            maxPixels=1e7,
        )
        .getInfo()
    )
    scar_area_m2 = float(scar_area_dict.get("area") or 0.0)

    # Vectorize connected patches to inspect the primary Stari put scar polygon & span
    vectors = scar_mask.reduceToVectors(
        geometry=hillslope_aoi,
        crs="EPSG:32633",
        scale=10,
        geometryType="polygon",
        eightConnected=True,
        maxPixels=1e8,
    )

    def _add_stats(feat: ee.Feature) -> ee.Feature:
        geom = feat.geometry()
        bounds_coords = ee.List(geom.bounds(1, "EPSG:32633").coordinates().get(0))
        p0 = ee.List(bounds_coords.get(0))
        p2 = ee.List(bounds_coords.get(2))
        dx = ee.Number(p2.get(0)).subtract(ee.Number(p0.get(0))).abs()
        dy = ee.Number(p2.get(1)).subtract(ee.Number(p0.get(1))).abs()
        return feat.set({"area_m2": geom.area(1), "dx_m": dx, "dy_m": dy})

    enriched = vectors.map(_add_stats).sort("area_m2", False)
    top_info = enriched.toList(5).getInfo()

    # Crown-to-toe elevation profile across the ~300 x 300 m Stari put landslide zone
    zone_elev = dem.reduceRegion(
        reducer=ee.Reducer.minMax(),
        geometry=landslide_zone,
        crs="EPSG:32633",
        scale=10,
        maxPixels=1e7,
    ).getInfo()

    crown_elev_m = float(zone_elev["DEM_max"])
    toe_elev_m = float(zone_elev["DEM_min"])
    elev_drop_m = crown_elev_m - toe_elev_m
    zone_box_area_m2 = float(landslide_zone.area(1).getInfo())

    # Sentinel-1 C-band GRD amplitude change over the Stari put landslide zone (GEE provides GRD amplitude, not SLC DInSAR phase)
    s1_pre = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(landslide_zone)
        .filterDate("2018-01-01", "2018-03-12")
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .select("VV")
        .mean()
    )
    s1_post = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(landslide_zone)
        .filterDate("2018-03-14", "2018-05-31")
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .select("VV")
        .mean()
    )
    s1_dvv_db = float(
        s1_post.subtract(s1_pre)
        .reduceRegion(reducer=ee.Reducer.mean(), geometry=landslide_zone, scale=10, maxPixels=1e7)
        .get("VV")
        .getInfo()
    )

    m = geemap.Map()
    m.set_center(16.5603, 45.2276, 16)
    m.add_layer(dem.clip(search_aoi), {"min": 108, "max": 190, "palette": ["#0f766e", "#fde047", "#b45309", "#7f1d1d"]}, "Copernicus GLO-30 DEM (m)")
    m.add_layer(s2_pre.clip(search_aoi), {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.22}, "Sentinel-2 RGB Pre (Apr-Aug 2017)")
    m.add_layer(s2_post.clip(search_aoi), {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.22}, "Sentinel-2 RGB Post (Mar-Jul 2018)")
    m.add_layer(dndvi.clip(search_aoi), {"min": -0.45, "max": 0.25, "palette": ["#be123c", "#fbbf24", "#f8fafc", "#15803d"]}, "Sentinel-2 dNDVI (2018 - 2017)")
    m.add_layer(scar_mask, {"palette": ["#e11d48"]}, "Stari Put Landslide dNDVI Scar (< -0.15)")
    m.add_layer(ee.FeatureCollection([ee.Feature(landslide_zone)]), {"color": "#0284c7"}, "Stari Put 300 x 300 m Landslide Zone")

    top_str = "; ".join(
        f"area={f['properties']['area_m2']:.0f}m2 ({f['properties']['dx_m']:.0f}x{f['properties']['dy_m']:.0f}m)"
        for f in top_info
    )
    result_xml = f"""<!-- Stari put OSM center (16.5603E, 45.2276N) | Top S2 dNDVI patches: {top_str} | S1 GRD dVV: {s1_dvv_db:.2f} dB -->
<RESULT>
  <VARIABLE_NAME>crown_elevation</VARIABLE_NAME>
  <VALUE>{crown_elev_m:.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>toe_elevation</VARIABLE_NAME>
  <VALUE>{toe_elev_m:.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>elevation_drop</VARIABLE_NAME>
  <VALUE>{elev_drop_m:.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>landslide_zone_bounding_area</VARIABLE_NAME>
  <VALUE>{zone_box_area_m2:.1f}</VALUE>
  <UNITS>m^2</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>sentinel2_disturbed_scar_area</VARIABLE_NAME>
  <VALUE>{scar_area_m2:.1f}</VALUE>
  <UNITS>m^2</UNITS>
</RESULT>"""
    return result_xml, m
