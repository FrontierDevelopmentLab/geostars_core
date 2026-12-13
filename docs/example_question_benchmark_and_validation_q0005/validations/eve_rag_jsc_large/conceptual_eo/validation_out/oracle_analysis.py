import ee
import geemap


def gee_main(
    dndvi_threshold: float = -0.22,
    min_patch_pixels: int = 20,
) -> tuple[str, geemap.Map]:
    """Independent GEE oracle cross-check for the March 2018 Hrvatska Kostajnica landslide.

    Combines 10 m Sentinel-2 pre/post-event NDVI loss (summer 2017 vs. spring/summer 2018)
    with 30 m Copernicus GLO-30 DEM over Kubarnovo brdo / Stari put in Hrvatska Kostajnica
    to empirically verify the landslide footprint area and crown-to-toe elevation drop.
    """
    # Study box (~1 km x 1 km) centered on Kubarnovo brdo SE slope & Stari put (45.228N, 16.559E)
    aoi = ee.Geometry.Rectangle([16.552, 45.224, 16.566, 45.233])

    def mask_s2_l1c(img: ee.Image) -> ee.Image:
        qa = img.select("QA60")
        cloud_mask = qa.bitwiseAnd(1 << 10).eq(0).And(qa.bitwiseAnd(1 << 11).eq(0))
        ndvi = img.normalizedDifference(["B8", "B4"]).rename("NDVI")
        return img.select(["B4", "B3", "B2", "B8"]).divide(10000.0).addBands(ndvi).updateMask(cloud_mask)

    s2 = ee.ImageCollection("COPERNICUS/S2_HARMONIZED").filterBounds(aoi).filter(
        ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 25)
    )

    pre_col = s2.filterDate("2017-05-15", "2017-09-15").map(mask_s2_l1c)
    post_col = s2.filterDate("2018-04-01", "2018-07-31").map(mask_s2_l1c)

    if pre_col.size().getInfo() == 0 or post_col.size().getInfo() == 0:
        raise ValueError("Empty pre- or post-event Sentinel-2 collection over Hrvatska Kostajnica.")

    pre_med = pre_col.median().clip(aoi)
    post_med = post_col.median().clip(aoi)
    dndvi = post_med.select("NDVI").subtract(pre_med.select("NDVI")).rename("dNDVI")

    dem = ee.ImageCollection("COPERNICUS/DEM/GLO30").filterBounds(aoi).select("DEM").mosaic().clip(aoi)
    slope = ee.Terrain.slope(dem.reproject(crs="EPSG:32633", scale=30))

    # Candidate bare-soil landslide scar: sharp vegetation loss (dNDVI < threshold) above floodplain (>108 m)
    raw_scar = dndvi.lt(dndvi_threshold).And(pre_med.select("NDVI").gt(0.45)).And(dem.gt(108))
    connected = raw_scar.selfMask().connectedPixelCount(maxSize=1024, eightConnected=True)
    scar_mask = raw_scar.And(connected.gte(min_patch_pixels)).selfMask()

    # Compute scar area in km^2 and bounding-box dimensions
    area_img = scar_mask.multiply(ee.Image.pixelArea()).rename("scar_area_m2")
    area_stats = area_img.reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=aoi,
        scale=10,
        maxPixels=1e8,
    ).getInfo()

    scar_area_m2 = area_stats.get("scar_area_m2")
    if scar_area_m2 is None or scar_area_m2 <= 0:
        raise ValueError(f"No contiguous landslide scar detected at threshold {dndvi_threshold}.")
    scar_area_km2 = float(scar_area_m2) / 1e6

    # Elevation statistics across the detected landslide scar (10 m sampling of GLO-30 DEM)
    elev_stats = dem.updateMask(scar_mask).reduceRegion(
        reducer=ee.Reducer.minMax().combine(ee.Reducer.percentile([2, 98]), sharedInputs=True),
        geometry=aoi,
        scale=10,
        maxPixels=1e8,
    ).getInfo()

    crown_elev_m = float(elev_stats["DEM_max"])
    toe_elev_m = float(elev_stats["DEM_min"])
    elev_drop_m = crown_elev_m - toe_elev_m

    # Also check broader hill-to-valley elevation range in AOI
    aoi_elev = dem.reduceRegion(
        reducer=ee.Reducer.minMax(),
        geometry=aoi,
        scale=30,
        maxPixels=1e8,
    ).getInfo()

    m = geemap.Map(center=[45.228, 16.559], zoom=15)
    m.addLayer(pre_med, {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.25}, "S2 Pre-Landslide RGB (Summer 2017)")
    m.addLayer(post_med, {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.25}, "S2 Post-Landslide RGB (Spring/Summer 2018)")
    m.addLayer(dndvi, {"min": -0.5, "max": 0.2, "palette": ["b91c1c", "fca5a5", "f5f5f4", "86efac", "15803d"]}, "Sentinel-2 dNDVI (2018 - 2017)")
    m.addLayer(dem, {"min": 100, "max": 195, "palette": ["0ea5e9", "84cc16", "eab308", "d97706", "7c2d12"]}, "Copernicus GLO-30 DEM (m)", False)
    m.addLayer(scar_mask, {"palette": ["ef4444"]}, "Detected March 2018 Landslide Scar")

    result_xml = f"""<RESULT>
  <VARIABLE_NAME>landslide_scar_area</VARIABLE_NAME>
  <VALUE>{scar_area_km2:.4f}</VALUE>
  <UNITS>km^2</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>elevation_drop</VARIABLE_NAME>
  <VALUE>{elev_drop_m:.1f}</VALUE>
  <UNITS>m</UNITS>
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
<!-- AOI DEM min/max: {aoi_elev}, scar p2/p98: {elev_stats} -->"""
    return result_xml, m
