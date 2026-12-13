import math
import ee
import geemap


def gee_main(
    west: float = 16.554,
    south: float = 45.220,
    east: float = 16.568,
    north: float = 45.232,
    ndvi_drop_threshold: float = -0.12,
    red_increase_threshold: float = 0.015,
    min_slope_deg: float = 4.0,
) -> tuple[str, geemap.Map]:
    """Independent GEE empirical cross-check for the March 13, 2018 Hrvatska Kostajnica landslide.

    Empirically measures satellite-observable quantities over Kubarnovo brdo / Stari put
    (~45.2255-45.2305 N, 16.5565-16.5640 E) in Hrvatska Kostajnica, Croatia:
    1. Sentinel-2 10 m bare-soil / vegetation-loss scar area (ha) and bounding linear span (m)
       comparing pre-failure (Apr-Jul 2017) vs. post-failure (Mar 20-Jul 15, 2018).
    2. Copernicus GLO-30 DEM crown-to-toe elevation drop (m) across the detected landslide scar.
    3. Distance (m) from the landslide toe to the Una River channel (Sentinel-2 water mask).
    4. Sentinel-1 C-band IW GRD VV backscatter change (dB) over the scar across March 13, 2018
       (GEE hosts GRD amplitude rather than complex SLC phase; C-band half-wavelength is 2.77 cm).
    """
    aoi = ee.Geometry.Rectangle([west, south, east, north])
    slope_focus = ee.Geometry.Rectangle([16.5565, 45.2255, 16.5640, 45.2305])

    # 1. Copernicus GLO-30 DEM topography (m above EGM2008)
    dem_col = ee.ImageCollection("COPERNICUS/DEM/GLO30").filterBounds(aoi).select("DEM")
    native_proj = dem_col.first().projection()
    dem = dem_col.mosaic().setDefaultProjection(native_proj)
    slope = ee.Terrain.slope(dem)

    # 2. Cloud-masked Sentinel-2 L2A pre-event (Apr-Jul 2017) vs post-event (Mar 20-Jul 15, 2018)
    def mask_s2_sr(img: ee.Image) -> ee.Image:
        scl = img.select("SCL")
        valid = scl.eq(4).Or(scl.eq(5)).Or(scl.eq(6)).Or(scl.eq(7))
        qa = img.select("QA60")
        cloud_free = qa.bitwiseAnd(1 << 10).eq(0).And(qa.bitwiseAnd(1 << 11).eq(0))
        return img.updateMask(valid.And(cloud_free)).select(["B2", "B3", "B4", "B8"])

    s2_pre = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2017-04-01", "2017-07-15")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 45))
        .map(mask_s2_sr)
    )
    s2_post = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(aoi)
        .filterDate("2018-03-20", "2018-07-15")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 45))
        .map(mask_s2_sr)
    )

    if not s2_pre.size().getInfo() or not s2_post.size().getInfo():
        raise ValueError("Insufficient Sentinel-2 scenes over Hrvatska Kostajnica")

    comp_pre = s2_pre.median()
    comp_post = s2_post.median()

    ndvi_pre = comp_pre.normalizedDifference(["B8", "B4"]).rename("ndvi_pre")
    ndvi_post = comp_post.normalizedDifference(["B8", "B4"]).rename("ndvi_post")
    dndvi = ndvi_post.subtract(ndvi_pre).rename("dndvi")
    dred = comp_post.select("B4").subtract(comp_pre.select("B4")).multiply(0.0001).rename("dred")

    raw_scar = (
        dndvi.lt(ndvi_drop_threshold)
        .And(dred.gt(red_increase_threshold))
        .And(dem.gte(110.0))
        .And(dem.lte(185.0))
        .And(slope.gte(min_slope_deg))
        .clip(slope_focus)
        .selfMask()
    )

    connected = raw_scar.connectedPixelCount(maxSize=512, eightConnected=True)
    scar_mask = raw_scar.updateMask(connected.gte(10)).rename("scar")

    # Optical scar area (ha) and bounding-box linear span (m)
    lonlat = ee.Image.pixelLonLat().updateMask(scar_mask)
    scar_stats = (
        scar_mask.multiply(ee.Image.pixelArea())
        .rename("area_m2")
        .addBands(dem.updateMask(scar_mask).rename("elev"))
        .addBands(lonlat)
        .reduceRegion(
            reducer=ee.Reducer.sum().forEachBand(ee.Image(0))
            if False
            else ee.Reducer.minMax(),
            geometry=slope_focus,
            scale=10,
            maxPixels=1e9,
        )
    )
    # Separate sum for area and minMax for elevation & coordinates
    area_val = (
        scar_mask.multiply(ee.Image.pixelArea())
        .rename("area_m2")
        .reduceRegion(reducer=ee.Reducer.sum(), geometry=slope_focus, scale=10, maxPixels=1e9)
        .getInfo()
        .get("area_m2")
    )
    if not area_val or float(area_val) <= 0.0:
        raise ValueError("No optical landslide scar pixels detected")
    scar_area_ha = float(area_val) / 10000.0

    bounds_info = (
        dem.rename("elev")
        .addBands(ee.Image.pixelLonLat())
        .updateMask(scar_mask)
        .reduceRegion(reducer=ee.Reducer.minMax(), geometry=slope_focus, scale=10, maxPixels=1e9)
        .getInfo()
    )
    elev_min = float(bounds_info["elev_min"])
    elev_max = float(bounds_info["elev_max"])
    elevation_drop_m = elev_max - elev_min

    lon_min = float(bounds_info["longitude_min"])
    lon_max = float(bounds_info["longitude_max"])
    lat_min = float(bounds_info["latitude_min"])
    lat_max = float(bounds_info["latitude_max"])
    mean_lat_rad = math.radians((lat_min + lat_max) / 2.0)
    ew_span_m = (lon_max - lon_min) * 111320.0 * math.cos(mean_lat_rad)
    ns_span_m = (lat_max - lat_min) * 111132.0
    footprint_span_m = 0.5 * (ew_span_m + ns_span_m)

    # Distance from landslide toe (southernmost scar edge) to Una River channel (NDWI > 0.1)
    ndwi_post = comp_post.normalizedDifference(["B3", "B8"]).rename("ndwi")
    una_water = ndwi_post.gt(0.1).And(dem.lt(112.0)).selfMask()
    dist_to_una = una_water.fastDistanceTransform(256).sqrt().multiply(10.0).rename("dist_m")
    toe_zone = scar_mask.updateMask(dem.lte(elev_min + 8.0))
    una_dist_info = dist_to_una.updateMask(toe_zone).reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=slope_focus,
        scale=10,
        maxPixels=1e9,
    ).getInfo()
    una_toe_distance_m = float(una_dist_info.get("dist_m") or 0.0)

    # 3. Sentinel-1 C-band IW GRD VV backscatter change across March 13, 2018
    s1_base = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(aoi)
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VH"))
    )
    s1_pre = s1_base.filterDate("2018-01-15", "2018-03-12").select(["VV", "VH"]).mean()
    s1_post = s1_base.filterDate("2018-03-14", "2018-04-30").select(["VV", "VH"]).mean()
    s1_dvv = s1_post.select("VV").subtract(s1_pre.select("VV")).rename("dvv_db")
    s1_scar_info = s1_dvv.updateMask(scar_mask).reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=slope_focus,
        scale=10,
        maxPixels=1e9,
    ).getInfo()
    mean_dvv_db = float(s1_scar_info.get("dvv_db") or 0.0)

    # Interactive visualization map
    m = geemap.Map()
    m.setCenter(16.5602, 45.2275, 15)
    m.addLayer(
        comp_pre.select(["B4", "B3", "B2"]).multiply(0.0001),
        {"min": 0.02, "max": 0.22},
        "Sentinel-2 Pre-Landslide RGB (Apr-Jul 2017)",
    )
    m.addLayer(
        comp_post.select(["B4", "B3", "B2"]).multiply(0.0001),
        {"min": 0.02, "max": 0.22},
        "Sentinel-2 Post-Landslide RGB (Mar-Jul 2018)",
    )
    m.addLayer(
        dem,
        {"min": 100, "max": 190, "palette": ["#1d4ed8", "#10b981", "#facc15", "#ea580c", "#7f1d1d"]},
        "Copernicus GLO-30 DEM (m)",
        False,
    )
    m.addLayer(
        dndvi,
        {"min": -0.45, "max": 0.2, "palette": ["#b91c1c", "#f97316", "#fef08a", "#dcfce7", "#15803d"]},
        "Sentinel-2 dNDVI (2018 - 2017)",
    )
    m.addLayer(
        una_water,
        {"palette": ["#0284c7"]},
        "Una River Channel (Sentinel-2 NDWI > 0.1)",
    )
    m.addLayer(
        scar_mask,
        {"palette": ["#ef4444"]},
        "Detected Landslide Bare-Soil Scar (Kubarnovo brdo / Stari put)",
    )

    result_xml = f"""<RESULT>
  <VARIABLE_NAME>optical_scar_area_ha</VARIABLE_NAME>
  <VALUE>{scar_area_ha:.2f}</VALUE>
  <UNITS>ha</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>scar_footprint_span_m</VARIABLE_NAME>
  <VALUE>{footprint_span_m:.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>elevation_drop_m</VARIABLE_NAME>
  <VALUE>{elevation_drop_m:.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>una_river_toe_distance_m</VARIABLE_NAME>
  <VALUE>{una_toe_distance_m:.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>s1_grd_scar_dvv_db</VARIABLE_NAME>
  <VALUE>{mean_dvv_db:.2f}</VALUE>
  <UNITS>dB</UNITS>
</RESULT>"""
    return result_xml, m
