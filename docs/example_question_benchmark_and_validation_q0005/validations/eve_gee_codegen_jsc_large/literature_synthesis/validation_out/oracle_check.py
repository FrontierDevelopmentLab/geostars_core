import ee
import geemap


def gee_main(
    ndvi_drop_threshold: float = -0.18,
    post_ndvi_max: float = 0.55,
    min_slope_deg: float = 5.0,
) -> tuple[str, geemap.Map]:
    """Independent GEE empirical check of the 13 March 2018 Hrvatska Kostajnica landslide."""
    # Corridor spanning prompt window (~16.53-16.55 E, 45.225-45.235 N) and exact OSM-located
    # Kubarnovo brdo (45.22845 N, 16.55824 E) / Stari put (45.22741 N, 16.56065 E) failure slope
    corridor_aoi = ee.Geometry.Rectangle([16.53, 45.224, 16.564, 45.235])
    kubarnovo_aoi = ee.Geometry.Rectangle([16.554, 45.225, 16.563, 45.231])

    # 1. NASA NASADEM 30 m elevation and terrain slope
    dem = ee.Image("NASA/NASADEM_HGT/001").select("elevation")
    slope = ee.Terrain.slope(dem)

    # 2. Sentinel-2 Surface Reflectance (10 m) pre-slide (May-Sep 2017) vs post-slide (Mar 20 - Jul 15, 2018)
    def mask_s2_sr(img: ee.Image) -> ee.Image:
        scl = img.select("SCL")
        # Keep vegetated (4), bare soils (5), water (6), unclassified/low-prob (7) — mask cloud/shadow/snow (1,2,3,8,9,10,11)
        valid = scl.eq(4).Or(scl.eq(5)).Or(scl.eq(6)).Or(scl.eq(7))
        return img.select(["B2", "B3", "B4", "B8"]).updateMask(valid)

    s2_pre_col = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(corridor_aoi)
        .filterDate("2017-05-08", "2017-09-30")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 40))
        .map(mask_s2_sr)
    )
    s2_post_col = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(corridor_aoi)
        .filterDate("2018-03-20", "2018-07-15")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 40))
        .map(mask_s2_sr)
    )

    pre_n = s2_pre_col.size().getInfo()
    post_n = s2_post_col.size().getInfo()
    if pre_n == 0 or post_n == 0:
        raise ValueError(f"Insufficient Sentinel-2 SR scenes (pre={pre_n}, post={post_n}).")

    s2_pre = s2_pre_col.median()
    s2_post = s2_post_col.median()

    ndvi_pre = s2_pre.normalizedDifference(["B8", "B4"]).rename("ndvi_pre")
    ndvi_post = s2_post.normalizedDifference(["B8", "B4"]).rename("ndvi_post")
    dndvi = ndvi_post.subtract(ndvi_pre).rename("dndvi")

    # Diagnostic dNDVI percentiles on Kubarnovo brdo slope
    kub_stats = (
        dndvi.addBands(ndvi_pre)
        .addBands(ndvi_post)
        .addBands(dem)
        .reduceRegion(
            reducer=ee.Reducer.minMax().combine(ee.Reducer.percentile([1, 5, 10, 50, 95]), sharedInputs=True),
            geometry=kubarnovo_aoi,
            scale=10,
            maxPixels=1e8,
        )
        .getInfo()
    )

    # Detect newly exposed landslide scar on Kubarnovo brdo slope:
    # vegetated pre-event (ndvi_pre > 0.55), sharp NDVI drop (dndvi <= ndvi_drop_threshold),
    # lower post-event NDVI (ndvi_post <= post_ndvi_max), and sloping terrain (slope >= min_slope_deg)
    scar_mask = (
        ndvi_pre.gt(0.55)
        .And(dndvi.lte(ndvi_drop_threshold))
        .And(ndvi_post.lte(post_ndvi_max))
        .And(slope.gte(min_slope_deg))
        .selfMask()
    )
    cc = scar_mask.connectedPixelCount(maxSize=512, eightConnected=True)
    scar_clean = scar_mask.updateMask(cc.gte(6))

    scar_area_dict = (
        ee.Image.pixelArea()
        .updateMask(scar_clean)
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=kubarnovo_aoi,
            scale=10,
            maxPixels=1e8,
        )
        .getInfo()
    )
    landslide_area_ha = round(float(scar_area_dict.get("area") or 0.0) / 10000.0, 2)

    # Measure elevation drop across Kubarnovo brdo southeastern slope (crown ridge ~175-185 m to Stari put / Una toe ~110-115 m)
    # Use detected scar buffered by 45 m if present, plus report full Kubarnovo slope relief
    scar_vecs = scar_clean.reduceToVectors(
        geometry=kubarnovo_aoi,
        scale=10,
        geometryType="polygon",
        eightConnected=True,
        maxPixels=1e8,
    )
    vec_count = scar_vecs.size().getInfo()
    if vec_count > 0:
        with_area = scar_vecs.map(lambda f: f.set("area_ha", f.geometry().area(1).divide(10000.0)))
        main_poly = ee.Feature(with_area.sort("area_ha", False).first())
        main_poly_ha = round(float(main_poly.get("area_ha").getInfo()), 2)
        scar_elev = dem.reduceRegion(
            reducer=ee.Reducer.minMax(),
            geometry=main_poly.geometry().buffer(45),
            scale=10,
            maxPixels=1e8,
        ).getInfo()
        crown_m = float(scar_elev.get("elevation_max") or 0.0)
        toe_m = float(scar_elev.get("elevation_min") or 0.0)
    else:
        main_poly_ha = 0.0
        crown_m = float(kub_stats.get("elevation_p95") or 0.0)
        toe_m = float(kub_stats.get("elevation_p5") or 0.0)

    elevation_drop_m = round(crown_m - toe_m, 2)
    kub_full_drop_m = round(
        float(kub_stats.get("elevation_max") or 0.0) - float(kub_stats.get("elevation_min") or 0.0), 2
    )

    # 3. Sentinel-1 C-band GRD VV backscatter change across 13 March 2018 (amplitude only; GEE lacks SLC phase for DInSAR)
    s1_pre = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(kubarnovo_aoi)
        .filterDate("2018-02-01", "2018-03-12")
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .select("VV")
        .mean()
    )
    s1_post = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(kubarnovo_aoi)
        .filterDate("2018-03-14", "2018-04-30")
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .select("VV")
        .mean()
    )
    dvv_stats = (
        s1_post.subtract(s1_pre)
        .rename("dVV")
        .reduceRegion(reducer=ee.Reducer.mean(), geometry=kubarnovo_aoi, scale=10, maxPixels=1e8)
        .getInfo()
    )
    s1_dvv_db = round(float(dvv_stats.get("dVV") or 0.0), 2)

    m = geemap.Map()
    m.centerObject(kubarnovo_aoi, 15)
    m.addLayer(s2_pre.clip(corridor_aoi), {"bands": ["B4", "B3", "B2"], "min": 200, "max": 2000}, "Sentinel-2 SR Pre-Slide (2017)")
    m.addLayer(s2_post.clip(corridor_aoi), {"bands": ["B4", "B3", "B2"], "min": 200, "max": 2000}, "Sentinel-2 SR Post-Slide (Spring 2018)")
    m.addLayer(dndvi.clip(corridor_aoi), {"min": -0.5, "max": 0.2, "palette": ["d7191c", "fdae61", "ffffbf", "a6d96a", "1a9641"]}, "Sentinel-2 dNDVI (2018 - 2017)")
    m.addLayer(dem.clip(corridor_aoi), {"min": 100, "max": 210, "palette": ["1d4ed8", "22c55e", "eab308", "dc2626"]}, "NASADEM Elevation (m)")
    m.addLayer(scar_clean, {"palette": ["ff0055"]}, "Detected Kubarnovo Brdo Scar (10 m)")

    result_xml = (
        f"<RESULT>\n  <VARIABLE_NAME>landslide_area</VARIABLE_NAME>\n  <VALUE>{landslide_area_ha}</VALUE>\n  <UNITS>ha</UNITS>\n</RESULT>\n"
        f"<RESULT>\n  <VARIABLE_NAME>elevation_drop</VARIABLE_NAME>\n  <VALUE>{elevation_drop_m}</VALUE>\n  <UNITS>m</UNITS>\n</RESULT>\n"
        f"<RESULT>\n  <VARIABLE_NAME>main_scar_polygon_area</VARIABLE_NAME>\n  <VALUE>{main_poly_ha}</VALUE>\n  <UNITS>ha</UNITS>\n</RESULT>\n"
        f"<RESULT>\n  <VARIABLE_NAME>kubarnovo_slope_relief</VARIABLE_NAME>\n  <VALUE>{kub_full_drop_m}</VALUE>\n  <UNITS>m</UNITS>\n</RESULT>\n"
        f"<RESULT>\n  <VARIABLE_NAME>s1_grd_vv_change</VARIABLE_NAME>\n  <VALUE>{s1_dvv_db}</VALUE>\n  <UNITS>dB</UNITS>\n</RESULT>\n"
        f"<!-- vec_count={vec_count}, pre_n={pre_n}, post_n={post_n}, crown_m={crown_m}, toe_m={toe_m}, kub_stats={kub_stats} -->"
    )
    return result_xml, m
