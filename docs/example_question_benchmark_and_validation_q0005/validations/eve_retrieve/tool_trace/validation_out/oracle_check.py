import math
import ee
import geemap


def _mask_s2_l1c(img: ee.Image) -> ee.Image:
    qa = img.select("QA60")
    cloud_bit = 1 << 10
    cirrus_bit = 1 << 11
    mask = qa.bitwiseAnd(cloud_bit).eq(0).And(qa.bitwiseAnd(cirrus_bit).eq(0))
    return img.updateMask(mask).select(["B2", "B3", "B4", "B8", "B11"]).multiply(0.0001)


def gee_main(
    dndvi_threshold: float = -0.10,
    dred_threshold: float = 0.018,
    min_elev_m: float = 108.0,
    max_elev_m: float = 185.0,
) -> tuple[str, geemap.Map]:
    # Exact geocoded AOI covering the south-eastern slope of Kubarnovo brdo (45.22845N, 16.55824E)
    # and Stari put Street (45.22741N, 16.56065E) in Hrvatska Kostajnica
    slope_aoi = ee.Geometry.Rectangle([16.5565, 45.2252, 16.5635, 45.2296])

    # 30 m NASADEM bare-earth-adjusted elevation (m a.s.l.)
    dem = ee.Image("NASA/NASADEM_HGT/001").select("elevation")
    slope = ee.Terrain.slope(dem)

    # Pre-failure (May-Sep 2017) vs Post-failure (Mar 20 - Jul 31 2018, immediately after 13 March 2018 slide)
    s2 = ee.ImageCollection("COPERNICUS/S2_HARMONIZED").filterBounds(slope_aoi)
    pre_col = s2.filterDate("2017-05-01", "2017-09-15").filter(
        ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 20)
    )
    post_col = s2.filterDate("2018-03-20", "2018-07-31").filter(
        ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 20)
    )
    if pre_col.size().getInfo() == 0 or post_col.size().getInfo() == 0:
        raise ValueError("Insufficient clear Sentinel-2 scenes over Kubarnovo brdo.")

    pre_med = pre_col.map(_mask_s2_l1c).median().clip(slope_aoi)
    post_med = post_col.map(_mask_s2_l1c).median().clip(slope_aoi)

    ndvi_pre = pre_med.normalizedDifference(["B8", "B4"]).rename("ndvi_pre")
    ndvi_post = post_med.normalizedDifference(["B8", "B4"]).rename("ndvi_post")
    dndvi = ndvi_post.subtract(ndvi_pre).rename("dndvi")
    dred = post_med.select("B4").subtract(pre_med.select("B4")).rename("dred")

    # Bare-soil / scarp / displaced-mass disturbance on the SE slope of Kubarnovo brdo
    hillslope_mask = (
        dem.gte(min_elev_m)
        .And(dem.lte(max_elev_m))
        .And(slope.gte(4.0))
    )
    disturbed = (
        hillslope_mask
        .And(dndvi.lte(dndvi_threshold).Or(dred.gte(dred_threshold)))
        .focal_max(radius=10, units="meters")
        .focal_min(radius=10, units="meters")
        .UpdateMask if False else None
    )
    disturbed_mask = (
        hillslope_mask
        .And(dndvi.lte(dndvi_threshold).Or(dred.gte(dred_threshold)))
        .focal_max(1, "circle", "pixels")
        .focal_min(1, "circle", "pixels")
        .updateMask(hillslope_mask)
        .selfMask()
    )

    patches = disturbed_mask.reduceToVectors(
        geometry=slope_aoi,
        scale=10,
        geometryType="polygon",
        eightConnected=True,
        maxPixels=1e8,
    )
    if patches.size().getInfo() == 0:
        raise ValueError("No disturbed landslide pixels detected on Kubarnovo brdo SE slope.")

    patches_with_area = patches.map(
        lambda f: f.set("area_m2", f.geometry().area(maxError=1))
    )
    main_scar = ee.Feature(patches_with_area.sort("area_m2", False).first())
    scar_geom = main_scar.geometry()
    main_patch_ha = float(main_scar.get("area_m2").getInfo()) / 10000.0

    # Total disturbed area across the active Stari put / Kubarnovo brdo SE slope zone
    active_zone = ee.Geometry.Point([16.5598, 45.2275]).buffer(190).intersection(slope_aoi, 1)
    total_disturbed_stats = (
        disturbed_mask.multiply(ee.Image.pixelArea())
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=active_zone,
            scale=10,
            maxPixels=1e8,
        )
        .getInfo()
    )
    disturbed_area_m2 = float(list(total_disturbed_stats.values())[0] or 0.0)
    disturbed_area_ha = disturbed_area_m2 / 10000.0

    # Crown-to-toe elevation drop across the disturbed landslide zone (+25 m margin for 30 m DEM pixels)
    scar_zone = scar_geom.buffer(25).intersection(active_zone, 1)
    elev_stats = dem.reduceRegion(
        reducer=ee.Reducer.minMax(),
        geometry=scar_zone,
        scale=10,
        maxPixels=1e8,
    ).getInfo()
    elev_min = elev_stats.get("elevation_min")
    elev_max = elev_stats.get("elevation_max")
    if elev_min is None or elev_max is None:
        raise ValueError("Failed to compute NASADEM min/max over Kubarnovo brdo landslide zone.")

    elev_drop_m = float(elev_max) - float(elev_min)

    # Kubarnovo brdo summit check
    peak_stats = dem.reduceRegion(
        reducer=ee.Reducer.max(),
        geometry=ee.Geometry.Point([16.55824, 45.22845]).buffer(90),
        scale=10,
        maxPixels=1e8,
    ).getInfo()
    peak_elev_m = float(peak_stats.get("elevation") or 0.0)

    bounds_coords = scar_zone.bounds(maxError=1).coordinates().get(0).getInfo()
    lon_min = min(pt[0] for pt in bounds_coords)
    lon_max = max(pt[0] for pt in bounds_coords)
    lat_min = min(pt[1] for pt in bounds_coords)
    lat_max = max(pt[1] for pt in bounds_coords)
    mean_lat_rad = math.radians(0.5 * (lat_min + lat_max))
    width_ew_m = (lon_max - lon_min) * 111320.0 * math.cos(mean_lat_rad)
    length_ns_m = (lat_max - lat_min) * 110574.0
    char_span_m = 0.5 * (width_ew_m + length_ns_m)

    result_xml = (
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>elevation_drop_m</VARIABLE_NAME>\n"
        f"  <VALUE>{elev_drop_m:.2f}</VALUE>\n"
        f"  <UNITS>m</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>landslide_characteristic_span_m</VARIABLE_NAME>\n"
        f"  <VALUE>{char_span_m:.2f}</VALUE>\n"
        f"  <UNITS>m</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>optical_disturbed_area_ha</VARIABLE_NAME>\n"
        f"  <VALUE>{disturbed_area_ha:.2f}</VALUE>\n"
        f"  <UNITS>ha</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>main_scar_patch_area_ha</VARIABLE_NAME>\n"
        f"  <VALUE>{main_patch_ha:.2f}</VALUE>\n"
        f"  <UNITS>ha</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>crown_elevation_m_asl</VARIABLE_NAME>\n"
        f"  <VALUE>{float(elev_max):.2f}</VALUE>\n"
        f"  <UNITS>m</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>toe_elevation_m_asl</VARIABLE_NAME>\n"
        f"  <VALUE>{float(elev_min):.2f}</VALUE>\n"
        f"  <UNITS>m</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>kubarnovo_peak_elevation_m_asl</VARIABLE_NAME>\n"
        f"  <VALUE>{peak_elev_m:.2f}</VALUE>\n"
        f"  <UNITS>m</UNITS>\n"
        f"</RESULT>"
    )

    m = geemap.Map(center=[45.2275, 16.5598], zoom=16)
    m.addLayer(
        pre_med,
        {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.22},
        "Sentinel-2 Pre-Event RGB (May-Sep 2017)",
    )
    m.addLayer(
        post_med,
        {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.22},
        "Sentinel-2 Post-Event RGB (Mar-Jul 2018)",
    )
    m.addLayer(
        dndvi,
        {"min": -0.45, "max": 0.15, "palette": ["b91c1c", "f97316", "fef08a", "dcfce7", "15803d"]},
        "Sentinel-2 dNDVI (Post - Pre)",
    )
    m.addLayer(
        ee.Terrain.hillshade(dem).clip(slope_aoi),
        {"min": 100, "max": 255},
        "NASADEM 30m Hillshade",
        False,
    )
    m.addLayer(
        ee.FeatureCollection([main_scar]).style(color="ef4444", fillColor="ef444444", width=2),
        {},
        "Kubarnovo Brdo Landslide Optical Scar",
    )
    return result_xml, m
