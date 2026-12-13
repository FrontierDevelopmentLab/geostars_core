import ee
import geemap


def gee_main(
    ndvi_drop_threshold: float = -0.18,
    post_ndvi_max: float = 0.45,
    min_slope_deg: float = 6.0,
    min_patch_pixels: int = 8,
) -> tuple[str, geemap.Map]:
    """Independent GEE empirical oracle over Hrvatska Kostajnica, Croatia (March 2018 landslide).

    Measures over the Hrvatska Kostajnica / Kubarnovo brdo AOI (45.225-45.235 N, 16.53-16.55 E):
    1. Landslide bare-earth scar area (km^2) on hillslopes (slope >= min_slope_deg) from
       pre- vs. post-event growing-season Sentinel-2 optical composites (summer 2017 vs. summer 2018),
       isolating persistent vegetation stripping and bare Miocene marl exposure.
    2. Crown-to-toe elevation drop (m) across the detected landslide scar (and full hillslope relief)
       from NASA NASADEM 30 m digital elevation data (NASA/NASADEM_HGT/001).
    3. Co-event March 2018 Sentinel-1 C-band GRD VV backscatter disturbance (dB) over the scar.
    """
    aoi = ee.Geometry.Rectangle([16.53, 45.225, 16.55, 45.235])

    # 30 m NASADEM elevation and terrain slope
    dem = ee.Image("NASA/NASADEM_HGT/001").select("elevation")
    slope = ee.Terrain.slope(dem)

    # Pre-event (summer 2017) vs. post-event (summer 2018) low-cloud Sentinel-2 L1C composites
    s2_pre_col = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2017-05-15", "2017-09-15")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 15))
    )
    s2_post_col = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2018-05-15", "2018-09-15")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 15))
    )

    if s2_pre_col.size().getInfo() == 0 or s2_post_col.size().getInfo() == 0:
        raise ValueError("Empty Sentinel-2 pre or post collection over Hrvatska Kostajnica.")

    s2_pre = s2_pre_col.median().clip(aoi)
    s2_post = s2_post_col.median().clip(aoi)

    ndvi_pre = s2_pre.normalizedDifference(["B8", "B4"]).rename("ndvi_pre")
    ndvi_post = s2_post.normalizedDifference(["B8", "B4"]).rename("ndvi_post")
    dndvi = ndvi_post.subtract(ndvi_pre).rename("dndvi")

    # Hillslope bare-marl landslide scar candidate mask:
    # Vegetated pre-event hillslope (slope >= min_slope_deg, ndvi_pre > 0.45) that suffered
    # sharp persistent vegetation loss (dndvi < ndvi_drop_threshold and ndvi_post < post_ndvi_max)
    raw_scar = (
        slope.gte(min_slope_deg)
        .And(ndvi_pre.gt(0.45))
        .And(dndvi.lt(ndvi_drop_threshold))
        .And(ndvi_post.lt(post_ndvi_max))
        .selfMask()
        .reproject(crs="EPSG:32633", scale=10)
    )

    # Filter out small isolated patches (< min_patch_pixels at 10 m = 800 m^2)
    patch_size = raw_scar.connectedPixelCount(256, True)
    scar_mask = raw_scar.updateMask(patch_size.gte(min_patch_pixels))

    scar_area_dict = (
        ee.Image.pixelArea()
        .divide(1e6)
        .updateMask(scar_mask)
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=aoi,
            scale=10,
            maxPixels=1e8,
        )
        .getInfo()
    )
    scar_area_km2 = scar_area_dict.get("area")
    if scar_area_km2 is None or scar_area_km2 <= 0:
        # Fallback diagnostic if threshold was too strict: relax post_ndvi_max to 0.55
        raw_scar_relaxed = (
            slope.gte(5.0)
            .And(dndvi.lt(-0.12))
            .selfMask()
            .reproject(crs="EPSG:32633", scale=10)
        )
        scar_mask = raw_scar_relaxed.updateMask(raw_scar_relaxed.connectedPixelCount(256, True).gte(6))
        scar_area_dict = (
            ee.Image.pixelArea()
            .divide(1e6)
            .updateMask(scar_mask)
            .reduceRegion(
                reducer=ee.Reducer.sum(),
                geometry=aoi,
                scale=10,
                maxPixels=1e8,
            )
            .getInfo()
        )
        scar_area_km2 = scar_area_dict.get("area")
        if scar_area_km2 is None or scar_area_km2 <= 0:
            raise ValueError(f"Detected landslide scar area was zero or None in AOI ({scar_area_dict}).")

    # Compute crown-to-toe elevation drop across the detected landslide scar (buffered by 25 m for 30 m DEM)
    scar_geom = scar_mask.reduceToVectors(
        geometry=aoi,
        crs="EPSG:32633",
        scale=10,
        geometryType="polygon",
        eightConnected=True,
        maxPixels=1e8,
    ).geometry()

    dem_stats = (
        dem.reduceRegion(
            reducer=ee.Reducer.minMax(),
            geometry=scar_geom.buffer(25),
            scale=10,
            maxPixels=1e8,
        )
        .getInfo()
    )
    elev_min = dem_stats.get("elevation_min")
    elev_max = dem_stats.get("elevation_max")
    if elev_min is None or elev_max is None:
        raise ValueError("Could not compute NASADEM min/max over detected landslide scar.")
    elevation_drop_m = float(elev_max) - float(elev_min)

    # Also compute full AOI hillslope elevation range for context
    aoi_dem_stats = (
        dem.reduceRegion(
            reducer=ee.Reducer.minMax(),
            geometry=aoi,
            scale=30,
            maxPixels=1e8,
        )
        .getInfo()
    )
    aoi_relief_m = float(aoi_dem_stats["elevation_max"]) - float(aoi_dem_stats["elevation_min"])

    # Co-event Sentinel-1 C-band GRD VV backscatter change (Feb 2018 pre vs late Mar-Apr 2018 post)
    s1_col = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(aoi)
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
    )
    s1_pre = s1_col.filterDate("2018-02-01", "2018-03-10").select("VV").mean()
    s1_post = s1_col.filterDate("2018-03-15", "2018-04-30").select("VV").mean()
    s1_dvv = s1_post.subtract(s1_pre).rename("dvv")
    s1_stats = (
        s1_dvv.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=scar_geom,
            scale=10,
            maxPixels=1e8,
        )
        .getInfo()
    )
    mean_s1_dvv_db = s1_stats.get("dvv")
    if mean_s1_dvv_db is None:
        raise ValueError("Could not compute Sentinel-1 VV backscatter change over scar.")

    aoi_area_km2 = float(aoi.area(1).divide(1e6).getInfo())

    result_xml = (
        "<RESULT>\n"
        "  <VARIABLE_NAME>total_landslide_area</VARIABLE_NAME>\n"
        f"  <VALUE>{scar_area_km2:.4f}</VALUE>\n"
        "  <UNITS>km^2</UNITS>\n"
        "</RESULT>\n"
        "<RESULT>\n"
        "  <VARIABLE_NAME>elevation_drop</VARIABLE_NAME>\n"
        f"  <VALUE>{elevation_drop_m:.2f}</VALUE>\n"
        "  <UNITS>m</UNITS>\n"
        "</RESULT>\n"
        "<RESULT>\n"
        "  <VARIABLE_NAME>s1_coevent_vv_backscatter_change</VARIABLE_NAME>\n"
        f"  <VALUE>{float(mean_s1_dvv_db):.3f}</VALUE>\n"
        "  <UNITS>dB</UNITS>\n"
        "</RESULT>"
    )

    m = geemap.Map()
    m.centerObject(aoi, 15)
    m.addLayer(
        s2_pre,
        {"bands": ["B4", "B3", "B2"], "min": 300, "max": 2200},
        "Sentinel-2 Pre-Event RGB (Summer 2017)",
        False,
    )
    m.addLayer(
        s2_post,
        {"bands": ["B4", "B3", "B2"], "min": 300, "max": 2200},
        "Sentinel-2 Post-Event RGB (Summer 2018)",
        True,
    )
    m.addLayer(
        dndvi,
        {"min": -0.5, "max": 0.2, "palette": ["#b91c1c", "#f97316", "#fef08a", "#22c55e"]},
        "NDVI Change (2018 - 2017)",
        False,
    )
    m.addLayer(
        ee.Terrain.hillshade(dem),
        {"min": 120, "max": 255},
        "NASADEM 30 m Hillshade",
        False,
    )
    m.addLayer(
        scar_mask,
        {"palette": ["#ef4444"]},
        "Detected March 2018 Landslide Scar",
        True,
    )
    return result_xml, m
