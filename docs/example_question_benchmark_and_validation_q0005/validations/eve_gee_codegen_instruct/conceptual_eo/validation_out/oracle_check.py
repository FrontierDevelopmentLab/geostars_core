import ee
import geemap


def _mask_s2_sr(img: ee.Image) -> ee.Image:
    scl = img.select("SCL")
    valid = (
        scl.neq(3)
        .And(scl.neq(8))
        .And(scl.neq(9))
        .And(scl.neq(10))
        .And(scl.neq(11))
    )
    return img.updateMask(valid).select(["B2", "B3", "B4", "B8"])


def gee_main(
    dndvi_threshold: float = -0.20,
    min_pre_ndvi: float = 0.50,
    max_post_ndvi: float = 0.45,
    min_slope_deg: float = 5.0,
) -> tuple[str, geemap.Map]:
    # Actual Kubarnovo brdo / Stari put slope sector in Hrvatska Kostajnica, Croatia
    hillslope_aoi = ee.Geometry.Rectangle([16.554, 45.225, 16.564, 45.232])

    # Candidate script's hardcoded dummy polygon for comparison
    candidate_dummy_poly = ee.Geometry.Polygon(
        [[[16.52, 45.22], [16.54, 45.22], [16.54, 45.20], [16.52, 45.20]]]
    )

    # 1. Sentinel-2 pre-event (summer 2017) vs post-event (spring/summer 2018)
    s2_pre_col = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(hillslope_aoi)
        .filterDate("2017-06-01", "2017-09-15")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 35))
        .map(_mask_s2_sr)
    )
    s2_post_col = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(hillslope_aoi)
        .filterDate("2018-04-15", "2018-09-15")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 35))
        .map(_mask_s2_sr)
    )

    pre_count = s2_pre_col.size().getInfo()
    post_count = s2_post_col.size().getInfo()
    if pre_count == 0 or post_count == 0:
        raise ValueError(f"Insufficient Sentinel-2 imagery: pre={pre_count}, post={post_count}")

    s2_pre = s2_pre_col.median()
    s2_post = s2_post_col.median()

    ndvi_pre = s2_pre.normalizedDifference(["B8", "B4"]).rename("ndvi_pre")
    ndvi_post = s2_post.normalizedDifference(["B8", "B4"]).rename("ndvi_post")
    dndvi = ndvi_post.subtract(ndvi_pre).rename("dndvi")

    # 2. Copernicus GLO-30 (2024_1) DEM terrain & slope
    glo30_col = ee.ImageCollection("COPERNICUS/DEM/GLO30_2024_1").filterBounds(hillslope_aoi)
    native_proj = glo30_col.first().projection()
    dem = glo30_col.mosaic().setDefaultProjection(native_proj).select("DEM")
    slope = ee.Terrain.slope(dem)

    # Bare-earth landslide scar mask on Kubarnovo brdo hillslope
    scar_mask = (
        dndvi.lt(dndvi_threshold)
        .And(ndvi_pre.gt(min_pre_ndvi))
        .And(ndvi_post.lt(max_post_ndvi))
        .And(slope.gt(min_slope_deg))
    )

    scar_area_m2 = (
        ee.Image.pixelArea()
        .updateMask(scar_mask)
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=hillslope_aoi,
            scale=10,
            maxPixels=1e9,
        )
        .get("area")
        .getInfo()
    )
    if scar_area_m2 is None:
        raise ValueError("Failed to compute Sentinel-2 landslide scar area.")
    scar_area_ha = float(scar_area_m2) / 10000.0

    # Pre-event topographic relief across the Kubarnovo brdo -> Stari put slope / scar
    elev_stats = (
        dem.updateMask(scar_mask)
        .reduceRegion(
            reducer=ee.Reducer.minMax(),
            geometry=hillslope_aoi,
            scale=10,
            maxPixels=1e9,
        )
        .getInfo()
    )
    hillslope_elev_stats = (
        dem.reduceRegion(
            reducer=ee.Reducer.minMax(),
            geometry=ee.Geometry.Rectangle([16.557, 45.226, 16.562, 45.230]),
            scale=30,
            maxPixels=1e9,
        )
        .getInfo()
    )

    scar_min = elev_stats.get("DEM_min")
    scar_max = elev_stats.get("DEM_max")
    slope_min = float(hillslope_elev_stats["DEM_min"])
    slope_max = float(hillslope_elev_stats["DEM_max"])
    slope_relief_m = slope_max - slope_min
    scar_relief_m = (float(scar_max) - float(scar_min)) if (scar_min is not None and scar_max is not None) else slope_relief_m

    # 3. Candidate dummy box area and centroid offset from Stari put landslide site
    dummy_area_ha = float(candidate_dummy_poly.area(maxError=1).getInfo()) / 10000.0
    stari_put_pt = ee.Geometry.Point([16.560, 45.2275])
    offset_km = float(candidate_dummy_poly.centroid(maxError=1).distance(stari_put_pt, maxError=1).getInfo()) / 1000.0

    # 4. Check Sentinel-1 GRD band availability & backscatter change over March 2018
    s1_pre = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(hillslope_aoi)
        .filterDate("2018-01-15", "2018-03-12")
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
    )
    s1_post = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(hillslope_aoi)
        .filterDate("2018-03-14", "2018-04-30")
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
    )
    s1_bands = s1_pre.first().bandNames().getInfo()
    has_phase_band = int(any("phase" in b.lower() or "slc" in b.lower() for b in s1_bands))
    s1_vv_diff = (
        s1_post.select("VV").mean().subtract(s1_pre.select("VV").mean())
        .reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=ee.Geometry.Rectangle([16.557, 45.226, 16.562, 45.230]),
            scale=10,
            maxPixels=1e9,
        )
        .get("VV")
        .getInfo()
    )

    result_xml = "\n".join(
        [
            f"<RESULT><VARIABLE_NAME>oracle_s2_landslide_scar_area</VARIABLE_NAME><VALUE>{scar_area_ha:.2f}</VALUE><UNITS>ha</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>oracle_kubarnovo_slope_relief</VARIABLE_NAME><VALUE>{slope_relief_m:.2f}</VALUE><UNITS>m</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>oracle_scar_elevation_range</VARIABLE_NAME><VALUE>{scar_relief_m:.2f}</VALUE><UNITS>m</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>candidate_dummy_polygon_area</VARIABLE_NAME><VALUE>{dummy_area_ha:.2f}</VALUE><UNITS>ha</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>candidate_polygon_centroid_offset</VARIABLE_NAME><VALUE>{offset_km:.2f}</VALUE><UNITS>km</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>s1_grd_complex_phase_band_count</VARIABLE_NAME><VALUE>{has_phase_band}</VALUE><UNITS>dimensionless</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>oracle_s1_vv_backscatter_change</VARIABLE_NAME><VALUE>{float(s1_vv_diff):.2f}</VALUE><UNITS>dB</UNITS></RESULT>",
        ]
    )

    m = geemap.Map(center=[45.224, 16.548], zoom=14)
    rgb_vis = {"bands": ["B4", "B3", "B2"], "min": 200, "max": 2500}
    m.addLayer(s2_pre.clip(hillslope_aoi), rgb_vis, "S2 Pre-Landslide RGB (Summer 2017)")
    m.addLayer(s2_post.clip(hillslope_aoi), rgb_vis, "S2 Post-Landslide RGB (Summer 2018)")
    m.addLayer(
        dndvi.clip(hillslope_aoi),
        {"min": -0.5, "max": 0.3, "palette": ["#b91c1c", "#f97316", "#fef08a", "#dcfce7", "#15803d"]},
        "Sentinel-2 dNDVI (2018 - 2017)",
    )
    m.addLayer(
        scar_mask.selfMask().clip(hillslope_aoi),
        {"palette": ["#dc2626"]},
        "Detected S2 Bare-Earth Scar (Kubarnovo brdo)",
    )
    m.addLayer(
        ee.FeatureCollection([ee.Feature(hillslope_aoi)]).style(color="0284c7", fillColor="00000000", width=2),
        {},
        "Kubarnovo brdo / Stari put Oracle AOI",
    )
    m.addLayer(
        ee.FeatureCollection([ee.Feature(candidate_dummy_poly)]).style(color="9333ea", fillColor="9333ea22", width=2),
        {},
        "Candidate Misplaced Dummy Polygon (~349 ha)",
    )

    return result_xml, m
