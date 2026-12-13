import ee
import geemap


def gee_main(
    dndvi_threshold: float = -0.08,
    s1_change_db_threshold: float = 1.5,
    min_slope_deg: float = 5.0,
) -> tuple[str, geemap.Map]:
    """Independent GEE empirical check of the March 13, 2018 Hrvatska Kostajnica landslide."""
    town_aoi = ee.Geometry.Rectangle([16.530, 45.224, 16.565, 45.235])
    landslide_sector = ee.Geometry.Rectangle([16.555, 45.2255, 16.5635, 45.2305])
    utm33 = ee.Projection("EPSG:32633")

    # 1. Copernicus GLO-30 DEM (30 m) terrain, slope, and aspect characterization
    dem_col = ee.ImageCollection("COPERNICUS/DEM/GLO30").filterBounds(town_aoi).select("DEM")
    if dem_col.size().getInfo() == 0:
        raise ValueError("No COPERNICUS/DEM/GLO30 tiles found over Hrvatska Kostajnica.")
    native_proj = dem_col.first().projection()
    dem = dem_col.mosaic().setDefaultProjection(native_proj)
    slope = ee.Terrain.slope(dem)
    aspect = ee.Terrain.aspect(dem)

    sector_dem_stats = dem.reduceRegion(
        reducer=ee.Reducer.minMax(),
        geometry=landslide_sector,
        scale=10,
        maxPixels=1e8,
    ).getInfo()
    kubarnovo_peak_m = float(sector_dem_stats["DEM_max"])
    una_valley_min_m = float(sector_dem_stats["DEM_min"])

    # 2. Sentinel-2 10 m optical pre- vs. post-landslide disturbance (Apr-Jul 2017 vs. Mar 20 - Jul 2018)
    def mask_s2_clouds(img: ee.Image) -> ee.Image:
        qa = img.select("QA60")
        clear = qa.bitwiseAnd(1 << 10).eq(0).And(qa.bitwiseAnd(1 << 11).eq(0))
        return (
            img.select(["B2", "B3", "B4", "B8", "B11"])
            .updateMask(clear)
            .divide(10000.0)
            .copyProperties(img, ["system:time_start"])
        )

    s2_pre_col = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(town_aoi)
        .filterDate("2017-04-15", "2017-07-31")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 35))
        .map(mask_s2_clouds)
    )
    s2_post_col = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(town_aoi)
        .filterDate("2018-03-20", "2018-07-31")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 35))
        .map(mask_s2_clouds)
    )
    if s2_pre_col.size().getInfo() == 0 or s2_post_col.size().getInfo() == 0:
        raise ValueError("Insufficient clear Sentinel-2 scenes over Hrvatska Kostajnica.")

    s2_pre = s2_pre_col.median().clip(town_aoi)
    s2_post = s2_post_col.median().clip(town_aoi)

    ndvi_pre = s2_pre.normalizedDifference(["B8", "B4"]).rename("NDVI_pre")
    ndvi_post = s2_post.normalizedDifference(["B8", "B4"]).rename("NDVI_post")
    dndvi = ndvi_post.subtract(ndvi_pre).rename("dNDVI")

    # 3. Speckle-filtered Sentinel-1 C-band IW SAR backscatter change bracketing March 13, 2018
    s1_base = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(town_aoi)
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VH"))
    )
    s1_pre = s1_base.filterDate("2018-02-01", "2018-03-12").select(["VV", "VH"]).mean().focal_mean(25, "circle", "meters")
    s1_post = s1_base.filterDate("2018-03-14", "2018-04-15").select(["VV", "VH"]).mean().focal_mean(25, "circle", "meters")

    s1_abs_dvv = s1_post.select("VV").subtract(s1_pre.select("VV")).abs().rename("abs_dVV")
    s1_abs_dvh = s1_post.select("VH").subtract(s1_pre.select("VH")).abs().rename("abs_dVH")

    # Southeastern flank of Kubarnovo brdo toward Stari put / Una River (aspect 75-215 deg, elev 112-180 m)
    se_hillslope = (
        slope.gte(min_slope_deg)
        .And(aspect.gte(75.0))
        .And(aspect.lte(215.0))
        .And(dem.gte(112.0))
        .And(dem.lte(180.0))
    )

    optical_scar_10m = (
        dndvi.lt(dndvi_threshold)
        .And(se_hillslope)
        .clip(landslide_sector)
        .selfMask()
        .reproject(crs=utm33, scale=10)
    )
    se_disturbed_10m = (
        dndvi.lt(dndvi_threshold)
        .Or(s1_abs_dvv.gt(s1_change_db_threshold))
        .Or(s1_abs_dvh.gt(s1_change_db_threshold))
        .And(se_hillslope)
        .clip(landslide_sector)
        .selfMask()
        .reproject(crs=utm33, scale=10)
    )
    se_slope_envelope_10m = se_hillslope.clip(landslide_sector).selfMask().reproject(crs=utm33, scale=10)

    opt_area_m2 = float(
        ee.Image.pixelArea()
        .updateMask(optical_scar_10m)
        .reduceRegion(reducer=ee.Reducer.sum(), geometry=landslide_sector, scale=10, maxPixels=1e8)
        .getInfo()
        .get("area")
        or 0.0
    )
    disturbed_area_m2 = float(
        ee.Image.pixelArea()
        .updateMask(se_disturbed_10m)
        .reduceRegion(reducer=ee.Reducer.sum(), geometry=landslide_sector, scale=10, maxPixels=1e8)
        .getInfo()
        .get("area")
        or 0.0
    )
    se_envelope_area_m2 = float(
        ee.Image.pixelArea()
        .updateMask(se_slope_envelope_10m)
        .reduceRegion(reducer=ee.Reducer.sum(), geometry=landslide_sector, scale=10, maxPixels=1e8)
        .getInfo()
        .get("area")
        or 0.0
    )

    elev_mask = optical_scar_10m if opt_area_m2 >= 5000.0 else se_slope_envelope_10m
    elev_stats = (
        dem.updateMask(elev_mask)
        .reduceRegion(reducer=ee.Reducer.minMax(), geometry=landslide_sector, scale=10, maxPixels=1e8)
        .getInfo()
    )
    crown_m = float(elev_stats["DEM_max"])
    toe_m = float(elev_stats["DEM_min"])
    drop_m = crown_m - toe_m

    s1_half_wavelength_cm = (299792458.0 / 5.405e9) * 100.0 / 2.0

    result_xml = "\n".join(
        [
            f"<RESULT><VARIABLE_NAME>se_hillslope_envelope_area</VARIABLE_NAME><VALUE>{se_envelope_area_m2:.1f}</VALUE><UNITS>m^2</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>se_disturbed_landslide_area</VARIABLE_NAME><VALUE>{disturbed_area_m2:.1f}</VALUE><UNITS>m^2</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>optical_bare_scarp_area</VARIABLE_NAME><VALUE>{opt_area_m2:.1f}</VALUE><UNITS>m^2</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>elevation_drop</VARIABLE_NAME><VALUE>{drop_m:.1f}</VALUE><UNITS>m</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>crown_elevation</VARIABLE_NAME><VALUE>{crown_m:.1f}</VALUE><UNITS>m</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>toe_elevation</VARIABLE_NAME><VALUE>{toe_m:.1f}</VALUE><UNITS>m</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>kubarnovo_brdo_peak_elevation</VARIABLE_NAME><VALUE>{kubarnovo_peak_m:.1f}</VALUE><UNITS>m</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>una_valley_base_elevation</VARIABLE_NAME><VALUE>{una_valley_min_m:.1f}</VALUE><UNITS>m</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>sentinel1_cband_half_wavelength</VARIABLE_NAME><VALUE>{s1_half_wavelength_cm:.2f}</VALUE><UNITS>cm</UNITS></RESULT>",
        ]
    )

    m = geemap.Map(center=[45.2280, 16.5595], zoom=16)
    m.addLayer(s2_pre, {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.22}, "Sentinel-2 Pre-Landslide RGB (2017)")
    m.addLayer(s2_post, {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.22}, "Sentinel-2 Post-Landslide RGB (2018)")
    m.addLayer(dem.clip(town_aoi), {"min": 100, "max": 200, "palette": ["#0284c7", "#84cc16", "#facc15", "#b91c1c"]}, "Copernicus GLO-30 DEM (m)", False)
    m.addLayer(dndvi, {"min": -0.4, "max": 0.2, "palette": ["#dc2626", "#fde047", "#f8fafc", "#16a34a"]}, "Sentinel-2 dNDVI (2018 - 2017)", False)
    m.addLayer(se_slope_envelope_10m, {"palette": ["#fde047"]}, "Kubarnovo Brdo SE Hillslope Envelope", False)
    m.addLayer(se_disturbed_10m, {"palette": ["#f97316"]}, "Speckle-Filtered S1+S2 Disturbed Zone (10 m)")
    m.addLayer(optical_scar_10m, {"palette": ["#dc2626"]}, "S2 Optical Bare Scarp/Toe (10 m)")
    return result_xml, m
