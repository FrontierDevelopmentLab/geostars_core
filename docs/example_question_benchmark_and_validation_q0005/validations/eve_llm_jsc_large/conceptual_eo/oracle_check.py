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
    return image.updateMask(mask).select(["B2", "B3", "B4", "B8"]).divide(10000.0)


def gee_main(
    dndvi_threshold: float = -0.22,
    pre_ndvi_min: float = 0.45,
) -> tuple[str, geemap.Map]:
    """Independent GEE empirical cross-check of the 13 March 2018 Hrvatska Kostajnica landslide.

    Detects the bare head-scarp / vegetation-loss scar on the SE slope of Kubarnovo brdo
    above Stari put Street from 10 m Sentinel-2 dNDVI (Summer 2017 vs. Spring/Summer 2018),
    and measures the crown elevation, toe elevation, and total elevation drop (in m a.s.l.)
    across the detected slope envelope using 30 m NASA NASADEM (EGM96 geoid).
    Note: Total geotechnical rotational block-slide area (~5 ha including intact vegetated/built
    parcels), C-band SLC interferometric phase (~2 cm LOS), and individual household damage
    counts cannot be directly resolved from 10 m optical NDVI or GEE S1_GRD amplitude alone.
    """
    aoi = ee.Geometry.Rectangle([16.552, 45.224, 16.564, 45.232])

    s2_pre = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2017-05-01", "2017-09-15")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 25))
        .map(_mask_s2_clouds)
    )
    s2_post = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2018-04-01", "2018-07-15")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 25))
        .map(_mask_s2_clouds)
    )

    pre_count = s2_pre.size().getInfo()
    post_count = s2_post.size().getInfo()
    if not pre_count or not post_count:
        raise ValueError(f"Insufficient Sentinel-2 imagery: pre={pre_count}, post={post_count}")

    pre_med = s2_pre.median().clip(aoi)
    post_med = s2_post.median().clip(aoi)

    ndvi_pre = pre_med.normalizedDifference(["B8", "B4"]).rename("ndvi_pre")
    ndvi_post = post_med.normalizedDifference(["B8", "B4"]).rename("ndvi_post")
    dndvi = ndvi_post.subtract(ndvi_pre).rename("dndvi")

    # 30 m NASADEM orthometric height relative to EGM96 geoid (m a.s.l.)
    dem = ee.Image("NASA/NASADEM_HGT/001").select("elevation").clip(aoi)

    scar_raw = (
        dndvi.lt(dndvi_threshold)
        .And(ndvi_pre.gt(pre_ndvi_min))
        .And(dem.gt(110.0))
        .selfMask()
    )
    connected = scar_raw.connectedPixelCount(maxSize=256, eightConnected=True)
    scar_clean = scar_raw.updateMask(connected.gte(15))

    scar_vectors = scar_clean.reduceToVectors(
        geometry=aoi,
        scale=10,
        geometryType="polygon",
        eightConnected=True,
        maxPixels=1e8,
    )
    if scar_vectors.size().getInfo() == 0:
        raise ValueError("No contiguous landslide scar polygon detected in Sentinel-2 dNDVI.")

    scar_envelope = scar_vectors.geometry().buffer(15)
    elev_stats = dem.reduceRegion(
        reducer=ee.Reducer.minMax(),
        geometry=scar_envelope,
        scale=30,
        maxPixels=1e8,
    ).getInfo()

    crown_elev_m = elev_stats.get("elevation_max")
    toe_elev_m = elev_stats.get("elevation_min")
    if crown_elev_m is None or toe_elev_m is None:
        raise ValueError(f"NASADEM elevation reduction returned None: {elev_stats}")

    crown_elev_m = float(crown_elev_m)
    toe_elev_m = float(toe_elev_m)
    elevation_drop_m = crown_elev_m - toe_elev_m

    m = geemap.Map()
    m.centerObject(aoi, 15)
    m.addLayer(pre_med, {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.25}, "Sentinel-2 Pre (Summer 2017)")
    m.addLayer(post_med, {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.25}, "Sentinel-2 Post (Spring/Summer 2018)")
    m.addLayer(dndvi, {"min": -0.5, "max": 0.2, "palette": ["d7191c", "fdae61", "ffffbf", "a6d96a", "1a9641"]}, "Sentinel-2 dNDVI (2018 - 2017)")
    m.addLayer(dem, {"min": 105, "max": 200, "palette": ["2b83ba", "abdda4", "ffffbf", "fdae61", "d7191c"]}, "NASADEM Elevation (m a.s.l.)")
    m.addLayer(scar_clean, {"palette": ["ff00ff"]}, "Detected March 2018 Bare Landslide Scarp")

    result_xml = (
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>elevation_drop</VARIABLE_NAME>\n"
        f"  <VALUE>{elevation_drop_m:.2f}</VALUE>\n"
        f"  <UNITS>m</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>crown_elevation</VARIABLE_NAME>\n"
        f"  <VALUE>{crown_elev_m:.2f}</VALUE>\n"
        f"  <UNITS>m</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>toe_elevation</VARIABLE_NAME>\n"
        f"  <VALUE>{toe_elev_m:.2f}</VALUE>\n"
        f"  <UNITS>m</UNITS>\n"
        f"</RESULT>"
    )
    return result_xml, m
