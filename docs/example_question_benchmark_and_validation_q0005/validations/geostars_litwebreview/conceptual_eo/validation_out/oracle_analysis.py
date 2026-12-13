import ee
import geemap


def mask_s2_clouds(img: ee.Image) -> ee.Image:
    qa = img.select("QA60")
    cloud_bit_mask = 1 << 10
    cirrus_bit_mask = 1 << 11
    mask = qa.bitwiseAnd(cloud_bit_mask).eq(0).And(qa.bitwiseAnd(cirrus_bit_mask).eq(0))
    return img.updateMask(mask).divide(10000.0).copyProperties(img, ["system:time_start"])


def gee_main(
    ndvi_drop_threshold: float = -0.12,
    min_slope_deg: float = 4.0,
) -> tuple[str, geemap.Map]:
    # Exact SE slope from Kubarnovo brdo peak (45.22845N, 16.55824E) across Stari put (45.22758N, 16.56026E)
    hillslope_aoi = ee.Geometry.Rectangle([16.5570, 45.2260, 16.5615, 45.2292])

    # 30 m NASADEM & Copernicus GLO-30 DEM
    nasadem = ee.Image("NASA/NASADEM_HGT/001").select("elevation")
    cop_col = ee.ImageCollection("COPERNICUS/DEM/GLO30").filterBounds(hillslope_aoi)
    cop_proj = cop_col.first().projection()
    cop_dem = cop_col.select("DEM").mosaic().setDefaultProjection(cop_proj)
    slope = ee.Terrain.slope(cop_dem)

    # Pre-event summer 2017 vs. post-failure spring/summer 2018 (failure: 13 March 2018) in 10 m Sentinel-2
    s2 = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(hillslope_aoi)
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 20))
    )
    pre_col = s2.filterDate("2017-05-01", "2017-09-15").map(mask_s2_clouds)
    post_col = s2.filterDate("2018-03-20", "2018-09-15").map(mask_s2_clouds)

    if pre_col.size().getInfo() == 0 or post_col.size().getInfo() == 0:
        raise ValueError("Empty Sentinel-2 pre- or post-event collection over Kubarnovo brdo - Stari put.")

    pre_med = pre_col.median().clip(hillslope_aoi)
    post_med = post_col.median().clip(hillslope_aoi)

    pre_ndvi = pre_med.normalizedDifference(["B8", "B4"]).rename("pre_ndvi")
    post_ndvi = post_med.normalizedDifference(["B8", "B4"]).rename("post_ndvi")
    dndvi = post_ndvi.subtract(pre_ndvi).rename("dndvi")

    # Bare soil / marl exposure: NDVI drop OR visible red brightening on sloped hillslope pixels
    dred = post_med.select("B4").subtract(pre_med.select("B4")).rename("dred")
    disturbed = (
        dndvi.lt(ndvi_drop_threshold)
        .Or(dred.gt(0.025))
        .And(slope.gte(min_slope_deg))
        .selfMask()
        .rename("scar")
    )

    area_dict = (
        disturbed.multiply(ee.Image.pixelArea())
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=hillslope_aoi,
            scale=10,
            maxPixels=1e8,
        )
        .getInfo()
    )
    scar_area_m2 = float(area_dict.get("scar") or 0.0)
    scar_area_ha = scar_area_m2 / 10000.0
    scar_area_km2 = scar_area_m2 / 1e6

    # Measure crown-to-toe elevation drop across the disturbed Kubarnovo brdo -> Stari put slope
    # (using 30 m buffers on disturbed footprint and full Kubarnovo brdo SE hillslope transect)
    scar_elev_cop = (
        cop_dem.updateMask(disturbed.unmask(0).focal_max(30, "circle", "meters").gt(0))
        .reduceRegion(
            reducer=ee.Reducer.minMax(),
            geometry=hillslope_aoi,
            scale=10,
            maxPixels=1e8,
        )
        .getInfo()
    )
    scar_elev_nasa = (
        nasadem.updateMask(disturbed.unmask(0).focal_max(30, "circle", "meters").gt(0))
        .reduceRegion(
            reducer=ee.Reducer.minMax(),
            geometry=hillslope_aoi,
            scale=10,
            maxPixels=1e8,
        )
        .getInfo()
    )

    crown_cop_m = float(scar_elev_cop["DEM_max"])
    toe_cop_m = float(scar_elev_cop["DEM_min"])
    drop_cop_m = crown_cop_m - toe_cop_m

    crown_nasa_m = float(scar_elev_nasa["elevation_max"])
    toe_nasa_m = float(scar_elev_nasa["elevation_min"])
    drop_nasa_m = crown_nasa_m - toe_nasa_m

    m = geemap.Map()
    m.setCenter(16.5593, 45.2277, 16)
    m.addLayer(
        pre_med,
        {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.22},
        "Sentinel-2 RGB Pre-Event (May-Sep 2017)",
    )
    m.addLayer(
        post_med,
        {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.22},
        "Sentinel-2 RGB Post-Event (Mar-Sep 2018)",
    )
    m.addLayer(
        dndvi,
        {"min": -0.5, "max": 0.2, "palette": ["b91c1c", "f97316", "fef08a", "dcfce7", "15803d"]},
        "Sentinel-2 dNDVI (2018 - 2017)",
    )
    m.addLayer(
        cop_dem.clip(hillslope_aoi),
        {"min": 108, "max": 185, "palette": ["1e3a8a", "38bdf8", "bef264", "f59e0b", "7c2d12"]},
        "Copernicus GLO-30 DSM (m)",
        False,
    )
    m.addLayer(disturbed, {"palette": ["ef4444"]}, "Detected Kubarnovo Brdo - Stari Put Scar (10 m)")

    result_xml = f"""<RESULT>
  <VARIABLE_NAME>landslide_area_ha</VARIABLE_NAME>
  <VALUE>{scar_area_ha:.2f}</VALUE>
  <UNITS>ha</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>landslide_area_km2</VARIABLE_NAME>
  <VALUE>{scar_area_km2:.4f}</VALUE>
  <UNITS>km^2</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>crown_elevation_copernicus_m</VARIABLE_NAME>
  <VALUE>{crown_cop_m:.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>toe_elevation_copernicus_m</VARIABLE_NAME>
  <VALUE>{toe_cop_m:.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>elevation_drop_copernicus_m</VARIABLE_NAME>
  <VALUE>{drop_cop_m:.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>elevation_drop_nasadem_m</VARIABLE_NAME>
  <VALUE>{drop_nasa_m:.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>"""
    return result_xml, m
