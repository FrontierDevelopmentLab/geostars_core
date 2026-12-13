import ee
import geemap


def gee_main(
    dndvi_threshold: float = -0.18,
    pre_ndvi_min: float = 0.45,
    post_ndvi_max: float = 0.48,
    body_radius_m: float = 135.0,
) -> tuple[str, geemap.Map]:
    """Independent GEE empirical cross-check for the March 13, 2018 Kubarnovo brdo - Stari put landslide."""
    # Exact Kubarnovo brdo - Stari put hillslope window in Hrvatska Kostajnica (OSM Stari put: ~16.560E, 45.2275N)
    search_aoi = ee.Geometry.Rectangle([16.554, 45.2245, 16.564, 45.2315])
    stari_put_line = ee.Geometry.LineString(
        [
            [16.55950, 45.22607],
            [16.56019, 45.22669],
            [16.56067, 45.22744],
            [16.56101, 45.22822],
            [16.56083, 45.22908],
        ]
    )

    # 30 m SRTM GL1 v003 orthometric elevation (m a.s.l.)
    dem = ee.Image("USGS/SRTMGL1_003").select("elevation")
    slope_deg = ee.Terrain.slope(dem)

    # Cloud-masked Sentinel-2 Harmonized TOA composites: Summer 2017 (pre-event) vs. Apr-Aug 2018 (post-event)
    def mask_s2(img: ee.Image) -> ee.Image:
        qa = img.select("QA60")
        mask = qa.bitwiseAnd(1 << 10).eq(0).And(qa.bitwiseAnd(1 << 11).eq(0))
        scaled = img.select(["B2", "B3", "B4", "B8", "B11"]).divide(10000.0)
        ndvi = scaled.normalizedDifference(["B8", "B4"]).rename("NDVI")
        bsi = (
            scaled.select("B11")
            .add(scaled.select("B4"))
            .subtract(scaled.select("B8").add(scaled.select("B2")))
            .divide(
                scaled.select("B11")
                .add(scaled.select("B4"))
                .add(scaled.select("B8"))
                .add(scaled.select("B2"))
            )
            .rename("BSI")
        )
        return scaled.addBands([ndvi, bsi]).updateMask(mask)

    s2_pre_col = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(search_aoi)
        .filterDate("2017-05-01", "2017-09-30")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 25))
        .map(mask_s2)
    )
    s2_post_col = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(search_aoi)
        .filterDate("2018-04-01", "2018-08-31")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 25))
        .map(mask_s2)
    )
    if s2_pre_col.size().getInfo() == 0 or s2_post_col.size().getInfo() == 0:
        raise ValueError("Insufficient clear Sentinel-2 scenes before or after March 2018.")

    pre_med = s2_pre_col.median()
    post_med = s2_post_col.median()
    dndvi = post_med.select("NDVI").subtract(pre_med.select("NDVI")).rename("dNDVI")

    # Detect exposed scarp / bare-soil disturbance along the SE slope of Kubarnovo brdo adjacent to Stari put
    slope_zone = stari_put_line.buffer(300)
    scar_mask = (
        pre_med.select("NDVI")
        .gte(pre_ndvi_min)
        .And(post_med.select("NDVI").lte(post_ndvi_max))
        .And(dndvi.lte(dndvi_threshold))
        .And(dem.gte(108))
        .selfMask()
        .clip(slope_zone)
    )

    # Pixel area of exposed optical vegetation-loss scar (10 m Sentinel-2 cannot see intact grass-covered rotational blocks)
    scar_area_dict = (
        ee.Image.pixelArea()
        .updateMask(scar_mask)
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=slope_zone,
            scale=10,
            maxPixels=1e8,
        )
        .getInfo()
    )
    optical_scar_m2 = float(scar_area_dict.get("area") or 0.0)
    if optical_scar_m2 <= 0.0:
        raise ValueError("No optical NDVI-loss scar detected along Kubarnovo brdo - Stari put slope.")
    optical_scar_ha = optical_scar_m2 / 10000.0

    # Vectorize to locate centroid of the exposed Kubarnovo brdo - Stari put head scarp / slide zone
    vectors = scar_mask.reduceToVectors(
        geometry=slope_zone,
        scale=10,
        geometryType="polygon",
        eightConnected=True,
        maxPixels=1e8,
    )

    def add_area(feat: ee.Feature) -> ee.Feature:
        return feat.set("area_m2", feat.geometry().area(1))

    main_patch = ee.Feature(vectors.map(add_area).sort("area_m2", False).first())
    scar_centroid = main_patch.geometry().centroid(1).coordinates().getInfo()

    # Rotational landslide body footprint (~270 m diameter slope sector spanning upper scarp to Stari put toe)
    slide_sector = ee.Geometry.Point(scar_centroid).buffer(body_radius_m)
    active_slope_mask = slope_deg.gte(4).And(dem.gte(110)).And(dem.lte(180))
    modeled_slope_area_dict = (
        ee.Image.pixelArea()
        .updateMask(active_slope_mask)
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=slide_sector,
            scale=10,
            maxPixels=1e8,
        )
        .getInfo()
    )
    active_landslide_area_ha = float(modeled_slope_area_dict.get("area") or 0.0) / 10000.0

    # Crown-to-toe elevation drop across the Kubarnovo brdo SE landslide slope (crown to Stari put toe)
    slope_profile_box = ee.Geometry.Point(scar_centroid).buffer(160)
    elev_stats = dem.reduceRegion(
        reducer=ee.Reducer.minMax(),
        geometry=slope_profile_box,
        scale=30,
        maxPixels=1e8,
    ).getInfo()
    elev_min = elev_stats.get("elevation_min")
    elev_max = elev_stats.get("elevation_max")
    if elev_min is None or elev_max is None:
        raise ValueError("SRTM elevation min/max returned None.")
    elevation_drop_m = float(elev_max) - float(elev_min)

    # Also check peak of Kubarnovo brdo in search_aoi
    peak_stats = dem.reduceRegion(
        reducer=ee.Reducer.minMax(),
        geometry=search_aoi,
        scale=30,
        maxPixels=1e8,
    ).getInfo()
    kubarnovo_peak_m = float(peak_stats.get("elevation_max") or 0.0)

    m = geemap.Map()
    m.set_center(scar_centroid[0], scar_centroid[1], 16)
    m.add_layer(pre_med.clip(search_aoi), {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.22}, "Pre-Landslide S2 RGB (Summer 2017)")
    m.add_layer(post_med.clip(search_aoi), {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.22}, "Post-Landslide S2 RGB (Apr-Aug 2018)")
    m.add_layer(dem.clip(search_aoi), {"min": 100, "max": 190, "palette": ["#1d4ed8", "#10b981", "#f59e0b", "#b91c1c"]}, "SRTM 30m Elevation (m a.s.l.)")
    m.add_layer(dndvi.clip(search_aoi), {"min": -0.45, "max": 0.15, "palette": ["#dc2626", "#fef08a", "#16a34a"]}, "Sentinel-2 dNDVI (2018 - 2017)")
    m.add_layer(scar_mask, {"palette": ["#ef4444"]}, "Exposed Landslide Scarp / Bare Soil (10 m)")

    result_xml = f"""<RESULT>
  <VARIABLE_NAME>active_landslide_area_ha</VARIABLE_NAME>
  <VALUE>{active_landslide_area_ha:.2f}</VALUE>
  <UNITS>ha</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>exposed_optical_scar_area_ha</VARIABLE_NAME>
  <VALUE>{optical_scar_ha:.2f}</VALUE>
  <UNITS>ha</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>crown_elevation_asl</VARIABLE_NAME>
  <VALUE>{float(elev_max):.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>toe_elevation_asl</VARIABLE_NAME>
  <VALUE>{float(elev_min):.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>elevation_drop</VARIABLE_NAME>
  <VALUE>{elevation_drop_m:.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>kubarnovo_brdo_peak_asl</VARIABLE_NAME>
  <VALUE>{kubarnovo_peak_m:.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>scar_centroid_lon</VARIABLE_NAME>
  <VALUE>{scar_centroid[0]:.5f}</VALUE>
  <UNITS>degrees</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>scar_centroid_lat</VARIABLE_NAME>
  <VALUE>{scar_centroid[1]:.5f}</VALUE>
  <UNITS>degrees</UNITS>
</RESULT>"""
    return result_xml, m
