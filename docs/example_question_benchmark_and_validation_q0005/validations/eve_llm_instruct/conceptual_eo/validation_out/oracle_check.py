import ee
import geemap


def gee_main(
    ndvi_drop_threshold: float = -0.18,
    post_ndvi_max: float = 0.40,
    cloud_max: float = 20.0,
) -> tuple[str, geemap.Map]:
    """Independent GEE empirical oracle over the March 13, 2018 Hrvatska Kostajnica landslide.

    Evaluates:
      1. Topographic relief / elevation drop on the Kubarnovo brdo - Stari put slope
         from COPERNICUS/DEM/GLO30 (meters above EGM2008).
      2. Newly exposed bare-earth landslide scar area (hectares) from 10 m Sentinel-2
         (COPERNICUS/S2_HARMONIZED) pre-event (2017 growing season) vs. post-event
         (2018 growing season) NDVI loss.
      3. Sentinel-1 C-band GRD (COPERNICUS/S1_GRD) scene count and VV backscatter change (dB)
         across March 13, 2018 (note: GEE hosts GRD amplitude only, not SLC phase for DInSAR).
    """
    # Stari put / Kubarnovo brdo active slope sector in Hrvatska Kostajnica, Croatia
    # Centered on Stari put (45.2274 N, 16.5607 E) and southeastern slope of Kubarnovo brdo
    slide_sector = ee.Geometry.Rectangle([16.5545, 45.2245, 16.5645, 45.2315])
    active_slope_box = ee.Geometry.Rectangle([16.5570, 45.2255, 16.5625, 45.2298])

    # 1. Copernicus GLO-30 DEM elevation statistics on the Kubarnovo brdo - Stari put slope
    dem_col = ee.ImageCollection("COPERNICUS/DEM/GLO30").filterBounds(slide_sector).select("DEM")
    if dem_col.size().getInfo() == 0:
        raise ValueError("No COPERNICUS/DEM/GLO30 tiles found over Hrvatska Kostajnica.")
    dem = dem_col.mosaic().clip(slide_sector)

    elev_stats = dem.reduceRegion(
        reducer=ee.Reducer.minMax().combine(
            reducer2=ee.Reducer.percentile([5, 95]), sharedInputs=True
        ),
        geometry=active_slope_box,
        scale=30,
        maxPixels=1e8,
    ).getInfo()

    dem_min = elev_stats.get("DEM_min")
    dem_max = elev_stats.get("DEM_max")
    if dem_min is None or dem_max is None:
        raise ValueError("DEM min/max reduction returned None.")
    slope_elev_drop_m = float(dem_max) - float(dem_min)

    # 2. Sentinel-2 10 m optical NDVI change (pre-event Apr-Aug 2017 vs post-event Apr-Aug 2018)
    def mask_s2_qa60(img: ee.Image) -> ee.Image:
        qa = img.select("QA60")
        cloud_bit_mask = 1 << 10
        cirrus_bit_mask = 1 << 11
        mask = qa.bitwiseAnd(cloud_bit_mask).eq(0).And(qa.bitwiseAnd(cirrus_bit_mask).eq(0))
        scaled = img.select(["B2", "B3", "B4", "B8"]).multiply(0.0001)
        ndvi = scaled.normalizedDifference(["B8", "B4"]).rename("NDVI")
        return scaled.addBands(ndvi).updateMask(mask)

    s2_pre_col = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(slide_sector)
        .filterDate("2017-04-15", "2017-08-31")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", cloud_max))
    )
    s2_post_col = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(slide_sector)
        .filterDate("2018-04-01", "2018-08-31")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", cloud_max))
    )

    if s2_pre_col.size().getInfo() == 0 or s2_post_col.size().getInfo() == 0:
        raise ValueError("Insufficient clear Sentinel-2 scenes in 2017 or 2018 window.")

    s2_pre = s2_pre_col.map(mask_s2_qa60).median().clip(slide_sector)
    s2_post = s2_post_col.map(mask_s2_qa60).median().clip(slide_sector)

    ndvi_diff = s2_post.select("NDVI").subtract(s2_pre.select("NDVI")).rename("dNDVI")
    # Mask steep terrestrial slope (above Una River floodplain > 108 m) where vegetation was stripped
    scar_mask = (
        ndvi_diff.lt(ndvi_drop_threshold)
        .And(s2_post.select("NDVI").lt(post_ndvi_max))
        .And(s2_pre.select("NDVI").gt(0.45))
        .And(dem.gt(108.0))
    )

    pixel_area_ha = ee.Image.pixelArea().divide(10000.0)
    scar_area_dict = (
        pixel_area_ha.updateMask(scar_mask)
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=slide_sector,
            scale=10,
            maxPixels=1e8,
        )
        .getInfo()
    )
    scar_area_ha = float(scar_area_dict.get("area") or 0.0)

    # 3. Sentinel-1 C-band GRD backscatter across the March 13, 2018 event
    s1_base = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(active_slope_box)
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
    )
    s1_pre_col = s1_base.filterDate("2018-02-01", "2018-03-12")
    s1_post_col = s1_base.filterDate("2018-03-14", "2018-04-30")
    s1_pre_n = int(s1_pre_col.size().getInfo())
    s1_post_n = int(s1_post_col.size().getInfo())
    if s1_pre_n == 0 or s1_post_n == 0:
        raise ValueError("Missing pre- or post-event Sentinel-1 GRD scenes.")

    s1_vv_diff = (
        s1_post_col.select("VV").mean().subtract(s1_pre_col.select("VV").mean()).rename("dVV")
    )
    s1_diff_stats = s1_vv_diff.reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=active_slope_box,
        scale=10,
        maxPixels=1e8,
    ).getInfo()
    s1_dvv_db = float(s1_diff_stats.get("dVV") or 0.0)

    # Build interactive geemap visualization
    m = geemap.Map(center=[45.2276, 16.5598], zoom=16)
    m.add_layer(
        dem,
        {"min": 100, "max": 190, "palette": ["#1d4ed8", "#10b981", "#facc15", "#dc2626"]},
        "Copernicus GLO-30 DEM (m)",
        True,
        0.65,
    )
    m.add_layer(
        s2_pre,
        {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.25},
        "Sentinel-2 Pre-Landslide RGB (2017)",
        False,
    )
    m.add_layer(
        s2_post,
        {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.25},
        "Sentinel-2 Post-Landslide RGB (2018)",
        True,
    )
    m.add_layer(
        ndvi_diff,
        {"min": -0.5, "max": 0.2, "palette": ["#b91c1c", "#f97316", "#f8fafc", "#15803d"]},
        "Sentinel-2 NDVI Change (2018 - 2017)",
        True,
        0.75,
    )
    m.add_layer(
        scar_mask.selfMask(),
        {"palette": ["#ef4444"]},
        "Detected Bare Landslide Scar (S2 10m)",
        True,
        0.85,
    )

    result_xml = f"""<RESULT>
  <VARIABLE_NAME>s2_landslide_scar_area</VARIABLE_NAME>
  <VALUE>{scar_area_ha:.2f}</VALUE>
  <UNITS>ha</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>kubarnovo_slope_elevation_drop</VARIABLE_NAME>
  <VALUE>{slope_elev_drop_m:.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>slope_max_elevation</VARIABLE_NAME>
  <VALUE>{float(dem_max):.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>slope_min_elevation</VARIABLE_NAME>
  <VALUE>{float(dem_min):.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>s1_vv_backscatter_change</VARIABLE_NAME>
  <VALUE>{s1_dvv_db:.2f}</VALUE>
  <UNITS>dB</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>s1_iw_scene_count_feb_apr_2018</VARIABLE_NAME>
  <VALUE>{s1_pre_n + s1_post_n}</VALUE>
  <UNITS>scenes</UNITS>
</RESULT>"""
    return result_xml, m
