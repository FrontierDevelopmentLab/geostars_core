import ee
import geemap


def gee_main(
    dndvi_threshold: float = -0.18,
    post_ndvi_max: float = 0.50,
    min_slope_deg: float = 3.0,
) -> tuple[str, geemap.Map]:
    """Independent GEE empirical oracle check for the March 2018 Hrvatska Kostajnica landslide."""
    # Search window spanning Hrvatska Kostajnica (~45.225-45.235 N, 16.53-16.55 E)
    # through the SE slope of Kubarnovo brdo / Stari put (~45.227 N, 16.560 E)
    aoi = ee.Geometry.Rectangle([16.530, 45.222, 16.566, 45.236])

    def mask_s2(img: ee.Image) -> ee.Image:
        scl = img.select("SCL")
        clear = (
            scl.neq(3)
            .And(scl.neq(8))
            .And(scl.neq(9))
            .And(scl.neq(10))
            .And(scl.neq(11))
        )
        return img.updateMask(clear).select(["B2", "B3", "B4", "B8"])

    s2 = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(aoi)
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 35))
        .map(mask_s2)
    )

    pre_col = s2.filterDate("2017-05-01", "2017-09-30")
    post_col = s2.filterDate("2018-03-15", "2018-07-31")

    if pre_col.size().getInfo() == 0 or post_col.size().getInfo() == 0:
        raise ValueError("Empty pre- or post-event Sentinel-2 collection over Hrvatska Kostajnica.")

    pre_med = pre_col.median()
    post_med = post_col.median()

    ndvi_pre = pre_med.normalizedDifference(["B8", "B4"]).rename("ndvi_pre")
    ndvi_post = post_med.normalizedDifference(["B8", "B4"]).rename("ndvi_post")
    dndvi = ndvi_post.subtract(ndvi_pre).rename("dndvi")

    # Copernicus GLO-30 DEM (30 m) with explicit 30 m UTM 33N projection before slope calculation
    dem = (
        ee.ImageCollection("COPERNICUS/DEM/GLO30")
        .filterBounds(aoi)
        .mosaic()
        .select("DEM")
        .setDefaultProjection("EPSG:32633", None, 30)
    )
    slope = ee.Terrain.slope(dem)

    # Bare-earth landslide scar & runout pixels exposed between Summer 2017 and Spring/Summer 2018
    raw_scar = (
        dndvi.lt(dndvi_threshold)
        .And(ndvi_pre.gt(0.45))
        .And(ndvi_post.lt(post_ndvi_max))
        .And(slope.gt(min_slope_deg))
        .And(dem.gt(110))
        .reproject(crs="EPSG:32633", scale=10)
        .selfMask()
    )

    vectors = raw_scar.reduceToVectors(
        geometry=aoi,
        crs="EPSG:32633",
        scale=10,
        geometryType="polygon",
        eightConnected=True,
        maxPixels=1e8,
    )

    def add_area(feat: ee.Feature) -> ee.Feature:
        return feat.set("area_ha", feat.geometry().area(1).divide(10000.0))

    ranked = vectors.map(add_area).sort("area_ha", False)
    if ranked.size().getInfo() == 0:
        raise ValueError("No landslide scar candidate polygons detected in AOI.")

    # Locate main head-scarp centroid automatically, then isolate hillside scar patches on the
    # SE slope of Kubarnovo brdo (elevations 112-178 m within 250 m of the head scarp)
    head_scarp = ee.Feature(ranked.first())
    scarp_centroid = head_scarp.geometry().centroid(1)
    slope_Search = scarp_centroid.buffer(250)

    slope_patches = (
        vectors.filterBounds(slope_Search)
        .map(
            lambda f: f.set(
                "dem_max",
                dem.reduceRegion(ee.Reducer.max(), f.geometry(), 10).get("DEM"),
            ).set(
                "area_m2",
                f.geometry().area(1),
            )
        )
        .filter(ee.Filter.And(ee.Filter.lte("dem_max", 180), ee.Filter.gte("area_m2", 400)))
    )

    if slope_patches.size().getInfo() == 0:
        raise ValueError("No filtered Kubarnovo brdo slope patches found.")

    # Union of bare scarp/flank/toe exposures & convex hull enveloping the rotational landslide body
    scar_union = slope_patches.geometry()
    body_hull = scar_union.convexHull(1)

    bare_scar_ha = float(scar_union.area(1).divide(10000.0).getInfo())
    body_hull_ha = float(body_hull.area(1).divide(10000.0).getInfo())

    # Elevation extremes across the detected landslide body hull (crown vs. toe) and head scarp
    hull_dem = dem.reduceRegion(
        reducer=ee.Reducer.minMax(),
        geometry=body_hull,
        scale=10,
        maxPixels=1e8,
    ).getInfo()
    crown_elev_m = float(hull_dem["DEM_max"])
    toe_elev_m = float(hull_dem["DEM_min"])
    elev_drop_m = crown_elev_m - toe_elev_m

    scarp_dem = dem.reduceRegion(
        reducer=ee.Reducer.minMax(),
        geometry=head_scarp.geometry().buffer(10),
        scale=10,
        maxPixels=1e8,
    ).getInfo()
    scarp_drop_m = float(scarp_dem["DEM_max"]) - float(scarp_dem["DEM_min"])

    # Orthogonal span of the detected landslide body hull
    bounds_coords = body_hull.bounds(1).coordinates().get(0).getInfo()
    w_lon, s_lat = bounds_coords[0]
    e_lon, n_lat = bounds_coords[2]
    ew_span_m = float(
        ee.Geometry.Point([w_lon, (s_lat + n_lat) / 2]).distance(
            ee.Geometry.Point([e_lon, (s_lat + n_lat) / 2]), 1
        ).getInfo()
    )
    ns_span_m = float(
        ee.Geometry.Point([(w_lon + e_lon) / 2, s_lat]).distance(
            ee.Geometry.Point([(w_lon + e_lon) / 2, n_lat]), 1
        ).getInfo()
    )

    # Sentinel-1A/B IW GRD Ascending vs. Descending pass counts over 2014-12-01 to 2020-06-14
    s1 = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(scarp_centroid)
        .filterDate("2014-12-01", "2020-06-14")
        .filter(ee.Filter.eq("instrumentMode", "IW"))
    )
    orbit_pass_hist = s1.aggregate_histogram("orbitProperties_pass").getInfo()
    rel_orbit_hist = s1.aggregate_histogram("relativeOrbitNumber_start").getInfo()

    c_coords = scarp_centroid.coordinates().getInfo()
    m = geemap.Map(center=[c_coords[1], c_coords[0]], zoom=16)
    m.addLayer(
        pre_med.clip(aoi),
        {"bands": ["B4", "B3", "B2"], "min": 200, "max": 2200},
        "Sentinel-2 Pre-Landslide RGB (Summer 2017)",
        False,
    )
    m.addLayer(
        post_med.clip(aoi),
        {"bands": ["B4", "B3", "B2"], "min": 200, "max": 2200},
        "Sentinel-2 Post-Landslide RGB (Spring/Summer 2018)",
    )
    m.addLayer(
        dndvi.clip(aoi),
        {"min": -0.5, "max": 0.2, "palette": ["#b91c1c", "#f97316", "#fef08a", "#22c55e"]},
        "Sentinel-2 dNDVI (2018 minus 2017)",
    )
    m.addLayer(
        dem.clip(aoi),
        {"min": 100, "max": 200, "palette": ["#0284c7", "#bef264", "#d97706", "#7c2d12"]},
        "Copernicus GLO-30 DEM (m a.s.l.)",
        False,
    )
    m.addLayer(
        ee.FeatureCollection([ee.Feature(body_hull)]).style(
            color="#f59e0b", fillColor="#f59e0b33", width=2
        ),
        {},
        "Rotational Landslide Convex Hull Envelope",
    )
    m.addLayer(raw_scar.clip(slope_Search), {"palette": ["#ef4444"]}, "Exposed Bare Scarp & Toe Scar (10 m)")

    result_xml = f"""<!-- Centroid: {c_coords[1]:.5f}N, {c_coords[0]:.5f}E | Span: {ew_span_m:.1f}x{ns_span_m:.1f}m | Bare scar={bare_scar_ha:.2f} ha | S1 passes={orbit_pass_hist}, orbits={rel_orbit_hist} -->
<RESULT>
  <VARIABLE_NAME>landslide_convex_hull_area</VARIABLE_NAME>
  <VALUE>{body_hull_ha:.2f}</VALUE>
  <UNITS>ha</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>exposed_bare_scar_area</VARIABLE_NAME>
  <VALUE>{bare_scar_ha:.2f}</VALUE>
  <UNITS>ha</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>landslide_ew_span</VARIABLE_NAME>
  <VALUE>{ew_span_m:.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>crown_elevation_asl</VARIABLE_NAME>
  <VALUE>{crown_elev_m:.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>toe_elevation_asl</VARIABLE_NAME>
  <VALUE>{toe_elev_m:.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>elevation_drop</VARIABLE_NAME>
  <VALUE>{elev_drop_m:.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>head_scarp_relief</VARIABLE_NAME>
  <VALUE>{scarp_drop_m:.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>"""
    return result_xml, m
