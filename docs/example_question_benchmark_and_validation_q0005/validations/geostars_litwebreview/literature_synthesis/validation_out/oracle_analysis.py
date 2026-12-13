import ee
import geemap


def gee_main(
    dndvi_scar_threshold: float = -0.18,
    dndvi_disturbed_threshold: float = -0.08,
    slope_min_deg: float = 5.0,
) -> tuple[str, geemap.Map]:
    """Independent GEE empirical cross-check over the Kubarnovo brdo - Stari put landslide (Hrvatska Kostajnica)."""
    # Exact OpenStreetMap street corridor of Ulica Stari put (lon ~16.5595-16.5610, lat ~45.2261-45.2291)
    # and the immediately upslope southeastern flank of Kubarnovo brdo down to the Una River valley
    stari_put_line = ee.Geometry.LineString([
        [16.55950, 45.22607],
        [16.56019, 45.22669],
        [16.56067, 45.22744],
        [16.56101, 45.22822],
        [16.56083, 45.22908],
    ])
    # 500 x 500 m detailed study window around Kubarnovo brdo - Stari put (matching Podolszki et al. 2022)
    study_window = ee.Geometry.Rectangle([16.5555, 45.2245, 16.5635, 45.2305])
    # Active slope unit extending from Kubarnovo brdo upper SE flank (~280 m NW of Stari put) across Stari put toe
    slope_unit = ee.Geometry.Polygon([[
        [16.5568, 45.2296],
        [16.5606, 45.2298],
        [16.5618, 45.2274],
        [16.5598, 45.2257],
        [16.5568, 45.2272],
        [16.5568, 45.2296],
    ]])

    # Non-deprecated 30 m SRTM DEM (USGS/SRTMGL1_003) for terrain elevation and slope
    dem = ee.Image("USGS/SRTMGL1_003").select("elevation")
    slope = ee.Terrain.slope(dem)

    # Sentinel-2 Surface Reflectance (10 m B4, B8) pre-event (May-Sep 2017) vs post-event (Apr-Aug 2018)
    def mask_s2(img: ee.Image) -> ee.Image:
        scl = img.select("SCL")
        valid = scl.neq(3).And(scl.neq(8)).And(scl.neq(9)).And(scl.neq(10)).And(scl.neq(11))
        ndvi = img.normalizedDifference(["B8", "B4"]).rename("NDVI")
        return img.select(["B4", "B3", "B2", "B8"]).multiply(0.0001).addBands(ndvi).updateMask(valid)

    s2_pre = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(study_window)
        .filterDate("2017-05-01", "2017-09-30")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 25))
    )
    s2_post = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(study_window)
        .filterDate("2018-04-01", "2018-08-31")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 25))
    )
    if s2_pre.size().getInfo() == 0 or s2_post.size().getInfo() == 0:
        raise ValueError("Empty pre- or post-event Sentinel-2 collection over Stari put.")

    pre_comp = s2_pre.map(mask_s2).median()
    post_comp = s2_post.map(mask_s2).median()
    dndvi = post_comp.select("NDVI").subtract(pre_comp.select("NDVI")).rename("dNDVI")

    # 1) Core denuded optical scar (bare marl scarp + demolished/stripped corridor, dNDVI < -0.18)
    bare_scar = dndvi.lt(dndvi_scar_threshold).And(slope.gt(slope_min_deg))
    # 2) Broader disturbed active landslide slope area (dNDVI < -0.08 on sloped Kubarnovo brdo - Stari put flank)
    disturbed_body = dndvi.lt(dndvi_disturbed_threshold).And(slope.gt(slope_min_deg))

    pixel_area_ha = ee.Image.pixelArea().divide(10000.0)
    bare_scar_ha = float(
        pixel_area_ha.updateMask(bare_scar)
        .reduceRegion(ee.Reducer.sum(), geometry=slope_unit, scale=10, maxPixels=1e8)
        .get("area")
        .getInfo()
        or 0.0
    )
    disturbed_area_ha = float(
        pixel_area_ha.updateMask(disturbed_body)
        .reduceRegion(ee.Reducer.sum(), geometry=slope_unit, scale=10, maxPixels=1e8)
        .get("area")
        .getInfo()
        or 0.0
    )

    # Elevation statistics across the active Kubarnovo brdo - Stari put landslide slope unit
    slide_elev = dem.reduceRegion(
        reducer=ee.Reducer.minMax(),
        geometry=slope_unit,
        scale=30,
        maxPixels=1e8,
    ).getInfo()
    crown_elev_m = float(slide_elev["elevation_max"])
    toe_elev_m = float(slide_elev["elevation_min"])
    elev_drop_m = crown_elev_m - toe_elev_m

    # Broader study window peak (Kubarnovo brdo summit) and Una River valley floor (~400 m south/east)
    window_elev = dem.reduceRegion(
        reducer=ee.Reducer.minMax(),
        geometry=study_window.buffer(250),
        scale=30,
        maxPixels=1e8,
    ).getInfo()
    kubarnovo_peak_m = float(window_elev["elevation_max"])
    una_valley_m = float(window_elev["elevation_min"])

    # Check Sentinel-1 IW scene counts per relative orbit over Stari put (Dec 1, 2014 - Jun 13, 2020)
    s1_col = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(stari_put_line.centroid(1))
        .filterDate("2014-12-01", "2020-06-14")
        .filter(ee.Filter.eq("instrumentMode", "IW"))
    )
    orbit_hist = s1_col.aggregate_histogram("relativeOrbitNumber_start").getInfo()
    if not orbit_hist:
        raise ValueError("No Sentinel-1 IW scenes found over Hrvatska Kostajnica.")
    # Podolszki et al. (2022) processed a single consistent Sentinel-1 track (~150 scenes); report per-orbit range
    orbit_counts = sorted(int(v) for v in orbit_hist.values())
    min_orbit_scenes = orbit_counts[0]
    max_orbit_scenes = orbit_counts[-1]

    # Build interactive geemap visualization centered on Stari put
    m = geemap.Map(center=[45.2276, 16.5596], zoom=16)
    m.addLayer(
        pre_comp.clip(study_window.buffer(300)),
        {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.20},
        "Sentinel-2 Pre-Landslide RGB (May-Sep 2017)",
    )
    m.addLayer(
        post_comp.clip(study_window.buffer(300)),
        {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.24},
        "Sentinel-2 Post-Landslide RGB (Apr-Aug 2018)",
    )
    m.addLayer(
        dem.clip(study_window.buffer(300)),
        {"min": 98, "max": 195, "palette": ["#0284c7", "#22c55e", "#eab308", "#dc2626"]},
        "SRTM 30m Elevation (m a.s.l.)",
        False,
    )
    m.addLayer(
        dndvi.clip(study_window.buffer(300)),
        {"min": -0.45, "max": 0.25, "palette": ["#991b1b", "#fca5a5", "#f8fafc", "#15803d"]},
        "Sentinel-2 dNDVI (Post 2018 minus Pre 2017)",
    )
    m.addLayer(
        disturbed_body.selfMask().clip(slope_unit),
        {"palette": ["#f59e0b"]},
        "Disturbed Slope Body (dNDVI < -0.08)",
    )
    m.addLayer(
        bare_scar.selfMask().clip(slope_unit),
        {"palette": ["#ef4444"]},
        "Denuded Bare Marl Scar (dNDVI < -0.18)",
    )
    m.addLayer(stari_put_line, {"color": "#38bdf8"}, "Ulica Stari put (OSM)")

    result_xml = f"""<RESULT>
  <VARIABLE_NAME>active_landslide_disturbed_area</VARIABLE_NAME>
  <VALUE>{disturbed_area_ha:.2f}</VALUE>
  <UNITS>ha</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>bare_optical_scar_area</VARIABLE_NAME>
  <VALUE>{bare_scar_ha:.2f}</VALUE>
  <UNITS>ha</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>crown_to_toe_elevation_drop</VARIABLE_NAME>
  <VALUE>{elev_drop_m:.1f}</VALUE>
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
  <VARIABLE_NAME>kubarnovo_brdo_peak_elevation</VARIABLE_NAME>
  <VALUE>{kubarnovo_peak_m:.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>una_river_valley_elevation</VARIABLE_NAME>
  <VALUE>{una_valley_m:.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>s1_min_single_orbit_scenes</VARIABLE_NAME>
  <VALUE>{min_orbit_scenes}</VALUE>
  <UNITS>scenes</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>s1_max_single_orbit_scenes</VARIABLE_NAME>
  <VALUE>{max_orbit_scenes}</VALUE>
  <UNITS>scenes</UNITS>
</RESULT>"""
    return result_xml, m
