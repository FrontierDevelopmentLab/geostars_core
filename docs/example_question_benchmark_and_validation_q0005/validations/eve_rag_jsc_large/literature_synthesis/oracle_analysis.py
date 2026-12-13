import ee
import geemap


def gee_main(
    ndvi_drop_threshold: float = -0.12,
    min_pre_ndvi: float = 0.45,
    min_slope_deg: float = 5.0,
) -> tuple[str, geemap.Map]:
    """Independent GEE empirical cross-check of the March 2018 Hrvatska Kostajnica landslide."""
    # Hrvatska Kostajnica & Kubarnovo brdo / Stari put corridor (~45.222-45.236 N, 16.525-16.565 E)
    aoi = ee.Geometry.Rectangle([16.525, 45.222, 16.565, 45.236])
    kubarnovo_focus = ee.Geometry.Rectangle([16.556, 45.2265, 16.5635, 45.2305])

    # 1. Copernicus GLO-30 DEM (2024_1 release, 30 m)
    dem_col = ee.ImageCollection("COPERNICUS/DEM/GLO30_2024_1").filterBounds(aoi).select("DEM")
    native_proj = dem_col.first().projection()
    dem = dem_col.mosaic().setDefaultProjection(native_proj)
    slope = ee.Terrain.slope(dem)

    # 2. Matched-phenology Sentinel-2 10 m optical composites (Summer 2017 pre vs Summer 2018 post)
    def prep_s2(img: ee.Image) -> ee.Image:
        qa = img.select("QA60")
        clear = qa.bitwiseAnd(1 << 10).eq(0).And(qa.bitwiseAnd(1 << 11).eq(0))
        rgb = img.select(["B4", "B3", "B2"]).multiply(0.0001)
        ndvi = img.normalizedDifference(["B8", "B4"]).rename("NDVI")
        return rgb.addBands(ndvi).updateMask(clear)

    s2_pre = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2017-06-01", "2017-08-31")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 20))
        .map(prep_s2)
        .median()
    )
    s2_post = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2018-06-01", "2018-08-31")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 20))
        .map(prep_s2)
        .median()
    )
    dndvi = s2_post.select("NDVI").subtract(s2_pre.select("NDVI")).rename("dNDVI")

    # Detect abrupt vegetation-stripped bare-earth landslide scar pixels on Kubarnovo brdo
    scar_mask = (
        dndvi.lte(ndvi_drop_threshold)
        .And(s2_pre.select("NDVI").gte(min_pre_ndvi))
        .And(slope.gte(min_slope_deg))
        .selfMask()
    )
    scar_vectors = scar_mask.reduceToVectors(
        geometry=kubarnovo_focus,
        scale=10,
        geometryType="polygon",
        eightConnected=True,
        maxPixels=1e8,
    )

    def keep_significant(feat: ee.Feature) -> ee.Feature:
        return feat.set("area_m2", feat.geometry().area(maxError=1))

    sig_scars = scar_vectors.map(keep_significant).filter(ee.Filter.gte("area_m2", 1500))
    sig_count = sig_scars.size().getInfo()
    if sig_count == 0:
        raise ValueError("No significant landslide scar polygons detected on Kubarnovo brdo.")

    scar_union = sig_scars.geometry()
    bare_scar_area_m2 = float(scar_union.area(maxError=1).getInfo())
    bare_scar_area_km2 = bare_scar_area_m2 / 1e6

    # Bounding envelope dimensions & area of the detected Kubarnovo brdo landslide scar cluster
    bbox = scar_union.bounds(maxError=1)
    coords = bbox.coordinates().getInfo()[0]
    west, south = coords[0][0], coords[0][1]
    east, north = coords[2][0], coords[2][1]
    width_m = float(
        ee.Geometry.Point([west, (south + north) / 2]).distance(
            ee.Geometry.Point([east, (south + north) / 2]), 1
        ).getInfo()
    )
    height_m = float(
        ee.Geometry.Point([(west + east) / 2, south]).distance(
            ee.Geometry.Point([(west + east) / 2, north]), 1
        ).getInfo()
    )
    linear_span_m = max(width_m, height_m)
    envelope_area_km2 = float(bbox.area(maxError=1).getInfo()) / 1e6

    # Crown-to-toe elevation drop across the Kubarnovo brdo scar cluster (buffered 30 m for 30 m DEM)
    dem_stats = dem.reduceRegion(
        reducer=ee.Reducer.minMax(),
        geometry=scar_union.buffer(30),
        scale=10,
        maxPixels=1e8,
    ).getInfo()
    crown_elev_m = float(dem_stats["DEM_max"])
    toe_elev_m = float(dem_stats["DEM_min"])
    elev_drop_m = crown_elev_m - toe_elev_m

    # 3. Sentinel-1 C-band GRD backscatter change over scar & physical half-wavelength limit
    # Note: GEE provides ground-range-detected amplitude (S1_GRD), not complex SLC phase;
    # C-band center frequency 5.405 GHz -> half-wavelength λ/2 = 2.77 cm LOS aliasing limit.
    s1_pre = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(aoi)
        .filterDate("2018-01-01", "2018-03-10")
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .select("VV")
        .mean()
    )
    s1_post = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(aoi)
        .filterDate("2018-03-14", "2018-05-15")
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .select("VV")
        .mean()
    )
    s1_dvv_stats = (
        s1_post.subtract(s1_pre)
        .rename("dVV")
        .reduceRegion(reducer=ee.Reducer.mean(), geometry=scar_union, scale=10, maxPixels=1e8)
        .getInfo()
    )
    s1_dvv_db = float(s1_dvv_stats.get("dVV") or 0.0)
    cband_half_wavelength_cm = (299792458.0 / 5.405e9) / 2.0 * 100.0

    # Interactive map centered on Kubarnovo brdo scar
    m = geemap.Map(center=[45.2285, 16.5600], zoom=15)
    m.addLayer(
        s2_pre.select(["B4", "B3", "B2"]),
        {"min": 0.02, "max": 0.20},
        "Sentinel-2 Pre-Slide RGB (Summer 2017)",
        False,
    )
    m.addLayer(
        s2_post.select(["B4", "B3", "B2"]),
        {"min": 0.02, "max": 0.20},
        "Sentinel-2 Post-Slide RGB (Summer 2018)",
        True,
    )
    m.addLayer(
        dndvi,
        {"min": -0.40, "max": 0.15, "palette": ["#b91c1c", "#f97316", "#fef08a", "#bbf7d0", "#15803d"]},
        "Sentinel-2 dNDVI (2018 - 2017)",
        True,
    )
    m.addLayer(scar_mask.clip(kubarnovo_focus), {"palette": ["#ef4444"]}, "Kubarnovo Brdo Bare-Earth Scar", True)

    result_xml = f"""<RESULT>
  <VARIABLE_NAME>scar_linear_span</VARIABLE_NAME>
  <VALUE>{linear_span_m:.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>scar_bounding_envelope_area</VARIABLE_NAME>
  <VALUE>{envelope_area_km2:.4f}</VALUE>
  <UNITS>km^2</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>optical_bare_earth_scar_area</VARIABLE_NAME>
  <VALUE>{bare_scar_area_km2:.4f}</VALUE>
  <UNITS>km^2</UNITS>
</RESULT>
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
  <VARIABLE_NAME>sentinel1_cband_half_wavelength</VARIABLE_NAME>
  <VALUE>{cband_half_wavelength_cm:.2f}</VALUE>
  <UNITS>cm</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>sentinel1_grd_vv_backscatter_change</VARIABLE_NAME>
  <VALUE>{s1_dvv_db:.2f}</VALUE>
  <UNITS>dB</UNITS>
</RESULT>"""
    return result_xml, m
