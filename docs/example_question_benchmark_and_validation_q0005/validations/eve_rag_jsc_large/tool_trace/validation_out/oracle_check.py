import ee
import geemap


def mask_s2_clouds(image: ee.Image) -> ee.Image:
    qa = image.select("QA60")
    cloud_bit_mask = 1 << 10
    cirrus_bit_mask = 1 << 11
    mask = qa.bitwiseAnd(cloud_bit_mask).eq(0).And(qa.bitwiseAnd(cirrus_bit_mask).eq(0))
    return image.updateMask(mask).divide(10000.0)


def gee_main(
    dndvi_threshold: float = -0.18,
    min_slope_deg: float = 5.0,
) -> tuple[str, geemap.Map]:
    # Stari put / Kubarnovo brdo SE slope in Hrvatska Kostajnica, Croatia
    # Centered on Stari put residential slope above Seliska Cesta / Una River (~45.2274 N, 16.5607 E)
    search_aoi = ee.Geometry.Rectangle([16.552, 45.223, 16.567, 45.233])
    slope_aoi = ee.Geometry.Rectangle([16.5565, 45.2252, 16.5635, 45.2302])

    # 30 m Copernicus DEM GLO-30 & NASA SRTM 30 m
    cop_col = ee.ImageCollection("COPERNICUS/DEM/GLO30").filterBounds(search_aoi)
    if cop_col.size().getInfo() == 0:
        raise ValueError("Empty COPERNICUS/DEM/GLO30 collection over Hrvatska Kostajnica.")
    dem_proj = cop_col.first().select("DEM").projection()
    dem = cop_col.select("DEM").mosaic().setDefaultProjection(dem_proj)
    slope_deg = ee.Terrain.slope(dem)

    # Pre-event (May-Sep 2017) vs Post-event (Apr-Sep 2018) 10 m Sentinel-2 optical composites
    s2_pre_col = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(search_aoi)
        .filterDate("2017-05-15", "2017-09-30")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 25))
        .map(mask_s2_clouds)
    )
    s2_post_col = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(search_aoi)
        .filterDate("2018-04-15", "2018-09-30")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 25))
        .map(mask_s2_clouds)
    )

    if s2_pre_col.size().getInfo() == 0 or s2_post_col.size().getInfo() == 0:
        raise ValueError("Insufficient clear Sentinel-2 scenes before or after March 2018.")

    s2_pre = s2_pre_col.median()
    s2_post = s2_post_col.median()

    ndvi_pre = s2_pre.normalizedDifference(["B8", "B4"]).rename("ndvi_pre")
    ndvi_post = s2_post.normalizedDifference(["B8", "B4"]).rename("ndvi_post")
    dndvi = ndvi_post.subtract(ndvi_pre).rename("dndvi")

    # Identify bare-soil / scarp vegetation loss on sloped terrain within Stari put / Kubarnovo brdo
    disturbance_raw = (
        dndvi.lt(dndvi_threshold)
        .And(ndvi_pre.gt(0.40))
        .And(slope_deg.gte(min_slope_deg))
        .clip(slope_aoi)
    )
    # Remove isolated 1-2 pixel speckle using connectedPixelCount (10 m pixels; >= 15 pixels = 1500 m2)
    connected = disturbance_raw.selfMask().connectedPixelCount(256, True)
    scar_mask = disturbance_raw.And(connected.gte(15)).selfMask()

    area_img = ee.Image.pixelArea().divide(1e6).updateMask(scar_mask)
    scar_area_val = (
        area_img.reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=slope_aoi,
            scale=10,
            maxPixels=1e8,
        )
        .get("area")
        .getInfo()
    )
    if scar_area_val is None:
        raise ValueError("Failed to compute landslide scar area.")

    # Elevation bounds across the Kubarnovo brdo / Stari put slope unit (and over scar + 30 m buffer)
    elev_stats_slope = dem.reduceRegion(
        reducer=ee.Reducer.minMax(),
        geometry=slope_aoi,
        scale=30,
        maxPixels=1e8,
    ).getInfo()

    # Also compute elevation min/max specifically over the detected optical disturbance zone (dilated by 45 m to capture crown & toe at 30 m DEM scale)
    scar_dilated = scar_mask.focal_max(radius=45, units="meters")
    elev_stats_scar = dem.updateMask(scar_dilated).reduceRegion(
        reducer=ee.Reducer.minMax(),
        geometry=slope_aoi,
        scale=10,
        maxPixels=1e8,
    ).getInfo()

    crown_elev = elev_stats_scar.get("DEM_max")
    toe_elev = elev_stats_scar.get("DEM_min")
    if crown_elev is None or toe_elev is None:
        crown_elev = elev_stats_slope.get("DEM_max")
        toe_elev = elev_stats_slope.get("DEM_min")
    if crown_elev is None or toe_elev is None:
        raise ValueError("Failed to extract DEM elevation min/max.")

    elev_drop = float(crown_elev) - float(toe_elev)

    # Sentinel-1 C-band GRD backscatter change (Feb 2018 vs late Mar-Apr 2018) for amplitude context
    s1_pre = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(slope_aoi)
        .filterDate("2017-10-01", "2018-03-10")
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .select("VV")
        .mean()
    )
    s1_post = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(slope_aoi)
        .filterDate("2018-03-15", "2018-06-30")
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .select("VV")
        .mean()
    )
    s1_dvv = s1_post.subtract(s1_pre).rename("dVV")

    m = geemap.Map(center=[45.2275, 16.5602], zoom=16)
    m.addLayer(
        dem.clip(search_aoi),
        {"min": 105, "max": 210, "palette": ["#1d4ed8", "#22c55e", "#eab308", "#b91c1c"]},
        "Copernicus DEM GLO-30 (m)",
    )
    m.addLayer(
        s2_pre.clip(search_aoi),
        {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.22},
        "Sentinel-2 Pre-Failure RGB (Summer 2017)",
    )
    m.addLayer(
        s2_post.clip(search_aoi),
        {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.22},
        "Sentinel-2 Post-Failure RGB (Summer 2018)",
    )
    m.addLayer(
        dndvi.clip(search_aoi),
        {"min": -0.45, "max": 0.25, "palette": ["#b91c1c", "#f97316", "#f8fafc", "#15803d"]},
        "Sentinel-2 dNDVI (2018 - 2017)",
    )
    m.addLayer(
        scar_mask,
        {"palette": ["#dc2626"]},
        "Detected Landslide Disturbance Scar",
    )
    m.addLayer(slope_aoi, {"color": "#2563eb"}, "Kubarnovo Brdo / Stari Put Slope AOI", False)

    result_xml = f"""<RESULT>
  <VARIABLE_NAME>landslide_scar_area</VARIABLE_NAME>
  <VALUE>{scar_area_val:.4f}</VALUE>
  <UNITS>km^2</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>elevation_drop</VARIABLE_NAME>
  <VALUE>{elev_drop:.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>crown_elevation</VARIABLE_NAME>
  <VALUE>{float(crown_elev):.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>toe_elevation</VARIABLE_NAME>
  <VALUE>{float(toe_elev):.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>"""
    return result_xml, m
