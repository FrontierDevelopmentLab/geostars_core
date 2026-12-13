import ee
import geemap


def gee_main(
    cliff_slope_min_deg: float = 15.0,
    ndvi_cliff_top_threshold: float = 0.35,
    max_coastal_dist_m: float = 350.0,
) -> tuple[str, geemap.Map]:
    """Compute 1978-2021 maximum coastal cliff-top retreat (Net Shoreline Movement)
    and 2012-2021 maximum surface elevation loss in the Trave sector of Conero
    Regional Park (Ancona, Italy).
    """
    crs_utm = "EPSG:32633"

    # Wider Ancona-Conero region for stable inland co-registration and dark-water reference
    wide_aoi = ee.Geometry.Rectangle([13.48, 43.53, 13.63, 43.63])
    sea_ref_aoi = ee.Geometry.Rectangle([13.595, 43.585, 13.625, 43.615])
    land_ref_aoi = ee.Geometry.Rectangle([13.520, 43.555, 13.565, 43.580])

    # Northernmost sector (Trave / Scoglio del Trave - Falesia del Trave) of Conero Regional Park
    trave_aoi = ee.Geometry.Polygon(
        [
            [
                [13.552, 43.593],
                [13.552, 43.577],
                [13.580, 43.577],
                [13.580, 43.593],
                [13.552, 43.593],
            ]
        ]
    )

    # 1. Load Copernicus 30m DEM (COPERNICUS/DEM/GLO30_2024_1, ~2012 TanDEM-X epoch)
    glo30_col = ee.ImageCollection("COPERNICUS/DEM/GLO30_2024_1").filterBounds(wide_aoi)
    if glo30_col.size().getInfo() == 0:
        raise ValueError("No COPERNICUS/DEM/GLO30_2024_1 tiles found over Conero AOI.")
    dem_2012 = glo30_col.select("DEM").mosaic().setDefaultProjection(crs_utm, None, 30)
    slope_deg = ee.Terrain.slope(dem_2012)

    # 2. Load 2021 Sentinel-2 Surface Reflectance (COPERNICUS/S2_SR_HARMONIZED)
    def mask_s2(img: ee.Image) -> ee.Image:
        qa = img.select("QA60")
        scl = img.select("SCL")
        clear_qa = qa.bitwiseAnd(1 << 10).eq(0).And(qa.bitwiseAnd(1 << 11).eq(0))
        clear_scl = (
            scl.neq(3).And(scl.neq(8)).And(scl.neq(9)).And(scl.neq(10)).And(scl.neq(11))
        )
        scaled = img.select(["B3", "B4", "B8"]).multiply(0.0001)
        return scaled.updateMask(clear_qa.And(clear_scl))

    s2_2021_col = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(wide_aoi)
        .filterDate("2021-05-01", "2021-09-30")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 20))
    )
    if s2_2021_col.size().getInfo() == 0:
        raise ValueError("No clear 2021 Sentinel-2 scenes found over Conero AOI.")

    s2_2021 = s2_2021_col.map(mask_s2).median()
    ndvi_2021 = s2_2021.normalizedDifference(["B8", "B4"]).rename("ndvi_2021")
    ndwi_2021 = s2_2021.normalizedDifference(["B3", "B8"]).rename("ndwi_2021")

    # Identify sea mask and coastal cliff zone within Trave
    sea_mask_2021 = ndwi_2021.gt(0.05)
    dist_to_sea_m = (
        sea_mask_2021.fastDistanceTransform(256)
        .sqrt()
        .multiply(10.0)
        .reproject(crs=crs_utm, scale=10)
    )
    coastal_cliff_zone = (
        dist_to_sea_m.lte(max_coastal_dist_m)
        .And(dem_2012.gt(5.0))
        .And(slope_deg.gte(cliff_slope_min_deg))
    )

    # 3. Load 1978 Landsat 2 MSS scenes (LANDSAT/LM02/C02/T2) and radiometrically normalize
    def mask_mss(img: ee.Image) -> ee.Image:
        qa = img.select("QA_PIXEL")
        # Bit 3: cloud, Bit 4: cloud shadow
        clear = qa.bitwiseAnd((1 << 3) | (1 << 4)).eq(0)
        return img.select(["B4", "B5", "B6", "B7"]).toFloat().updateMask(clear)

    mss_1978_col = (
        ee.ImageCollection("LANDSAT/LM02/C02/T2")
        .filterBounds(wide_aoi)
        .filterDate("1978-04-01", "1978-10-31")
        .filter(ee.Filter.lt("CLOUD_COVER", 30))
    )
    if mss_1978_col.size().getInfo() == 0:
        mss_1978_col = (
            ee.ImageCollection("LANDSAT/LM02/C02/T2")
            .filterBounds(wide_aoi)
            .filterDate("1978-01-01", "1978-12-31")
            .filter(ee.Filter.lt("CLOUD_COVER", 40))
        )
    if mss_1978_col.size().getInfo() == 0:
        raise ValueError("No 1978 Landsat 2 MSS scenes available over Conero AOI.")

    mss_1978_raw = mss_1978_col.map(mask_mss).median()

    # Dark-object (open Adriatic Sea) subtraction and empirical pseudo-reflectance calibration
    # against 2021 Sentinel-2 over stable inland plateau + sea
    sea_dark = mss_1978_raw.reduceRegion(
        reducer=ee.Reducer.percentile([10]),
        geometry=sea_ref_aoi,
        scale=60,
        maxPixels=1e8,
        bestEffort=True,
    )
    land_bright = mss_1978_raw.reduceRegion(
        reducer=ee.Reducer.percentile([90]),
        geometry=land_ref_aoi,
        scale=60,
        maxPixels=1e8,
        bestEffort=True,
    )
    s2_land_bright = s2_2021.reduceRegion(
        reducer=ee.Reducer.percentile([90]),
        geometry=land_ref_aoi,
        scale=30,
        maxPixels=1e8,
        bestEffort=True,
    )

    def calibrate_band(mss_band: str, s2_band: str) -> ee.Image:
        dark = ee.Number(sea_dark.get(mss_band))
        bright = ee.Number(land_bright.get(mss_band))
        target_ref = ee.Number(s2_land_bright.get(s2_band))
        span = bright.subtract(dark).max(1.0)
        return (
            mss_1978_raw.select(mss_band)
            .subtract(dark)
            .max(0.0)
            .divide(span)
            .multiply(target_ref)
        )

    mss_green = calibrate_band("B4", "B3").rename("green")
    mss_red = calibrate_band("B5", "B4").rename("red")
    mss_nir = calibrate_band("B7", "B8").rename("nir")
    mss_cal = (
        ee.Image.cat([mss_green, mss_red, mss_nir])
        .clip(wide_aoi)
        .setDefaultProjection(crs_utm, None, 60)
        .resample("bicubic")
    )
    s2_ref_nir = s2_2021.select("B8").clip(wide_aoi).setDefaultProjection(crs_utm, None, 10)

    # Co-register 1978 MSS composite to 2021 Sentinel-2 NIR reference over Ancona-Conero
    disp = mss_cal.select("nir").displacement(
        referenceImage=s2_ref_nir,
        maxOffset=250.0,
        patchWidth=1000.0,
    )
    mss_reg = mss_cal.displace(disp)

    ndvi_1978 = mss_reg.normalizedDifference(["nir", "red"]).rename("ndvi_1978")

    # 4. DSAS-style shore-normal transect Net Shoreline / Cliff-Top Movement (1978-2021)
    # Trave coastline trends NW-SE (~132 deg); shore-normal seaward azimuth is ~42 deg NE
    import math

    az_rad = math.radians(42.0)
    ux = math.sin(az_rad)
    uy = math.cos(az_rad)
    tx = math.cos(az_rad)
    ty = -math.sin(az_rad)

    coords = ee.Image.pixelCoordinates(crs_utm)
    # Cross-shore coordinate (increases seaward to NE in meters)
    cross_shore_m = (
        coords.select("x").multiply(ux).add(coords.select("y").multiply(uy)).rename("cross_m")
    )
    # Along-shore coordinate (increases NW to SE in meters), binned into 20m shore-normal strips
    along_shore_bin = (
        coords.select("x")
        .multiply(tx)
        .add(coords.select("y").multiply(ty))
        .divide(20.0)
        .floor()
        .toInt()
        .rename("transect_id")
    )

    # Vegetated cliff-top plateau edge immediately landward of/within the coastal cliff zone
    plateau_buffer_mask = (
        dist_to_sea_m.lte(max_coastal_dist_m)
        .And(dist_to_sea_m.gte(15.0))
        .And(dem_2012.gte(20.0))
    )
    cliff_top_1978 = plateau_buffer_mask.And(ndvi_1978.gte(ndvi_cliff_top_threshold))
    cliff_top_2021 = plateau_buffer_mask.And(ndvi_2021.gte(ndvi_cliff_top_threshold))

    pos_1978_img = cross_shore_m.updateMask(cliff_top_1978).rename("pos_1978")
    pos_2021_img = cross_shore_m.updateMask(cliff_top_2021).rename("pos_2021")

    # Group by shore-normal transect_id inside Trave AOI to get max seaward cliff-top position
    transect_stack = ee.Image.cat([pos_1978_img, pos_2021_img, along_shore_bin])
    grouped = transect_stack.reduceRegion(
        reducer=ee.Reducer.max().repeat(2).group(groupField=2, groupName="transect_id"),
        geometry=trave_aoi,
        crs=crs_utm,
        scale=10,
        maxPixels=1e9,
        bestEffort=True,
    )
    groups = grouped.get("groups").getInfo()
    if not groups:
        raise ValueError("No shore-normal cliff-top transects extracted in Trave AOI.")

    retreats_m = []
    for g in groups:
        maxs = g.get("max", [None, None])
        if len(maxs) == 2 and maxs[0] is not None and maxs[1] is not None:
            diff_m = float(maxs[0]) - float(maxs[1])
            if diff_m > 0.0:
                retreats_m.append(diff_m)

    if not retreats_m:
        raise ValueError("No positive cliff-top retreat transects detected between 1978 and 2021.")
    max_retreat_m = max(retreats_m)

    # 5. 2012-2021 Maximum Surface Elevation Loss using GEDI L2A (2020-2021) vs TanDEM-X (~2012)
    # Both `digital_elevation_model` (TanDEM-X ~2012 DSM) and `elev_highestreturn` / `elev_lowestmode`
    # are referenced to the WGS84 ellipsoid in LARSE/GEDI/GEDI02_A_002_MONTHLY.
    def prep_gedi(img: ee.Image) -> ee.Image:
        q = img.select("quality_flag").eq(1)
        deg = img.select("degrade_flag").eq(0)
        bias = img.select("elevation_bias_flag").eq(0)
        tdx_2012 = img.select("digital_elevation_model")
        gedi_surf = img.select("elev_highestreturn")
        gedi_gnd = img.select("elev_lowestmode")
        # Compare 2012 TanDEM-X DSM surface to 2020-2021 GEDI top surface on sparse-canopy/cliff terrain
        canopy_h = gedi_surf.subtract(gedi_gnd)
        valid_cliff = (
            q.And(deg)
            .And(bias)
            .And(coastal_cliff_zone)
            .And(canopy_h.lt(6.0))
            .And(gedi_gnd.gt(2.0))
        )
        elev_loss = tdx_2012.subtract(gedi_surf).rename("elev_loss_m")
        return elev_loss.updateMask(valid_cliff)

    gedi_col = (
        ee.ImageCollection("LARSE/GEDI/GEDI02_A_002_MONTHLY")
        .filterBounds(trave_aoi)
        .filterDate("2020-01-01", "2021-12-31")
    )
    if gedi_col.size().getInfo() == 0:
        raise ValueError("No GEDI L2A monthly rasters found over Trave AOI for 2020-2021.")

    elev_loss_img = gedi_col.map(prep_gedi).max()
    loss_stats = elev_loss_img.reduceRegion(
        reducer=ee.Reducer.max().combine(ee.Reducer.count(), sharedInputs=True),
        geometry=trave_aoi,
        crs=crs_utm,
        scale=25,
        maxPixels=1e8,
        bestEffort=True,
    ).getInfo()

    gedi_count = loss_stats.get("elev_loss_m_count", 0)
    max_elev_loss_m = loss_stats.get("elev_loss_m_max")

    # Fallback: widen GEDI window to full 2019-2021 mission and all coastal slopes >=10 deg if sparse
    if not gedi_count or max_elev_loss_m is None:
        def prep_gedi_broad(img: ee.Image) -> ee.Image:
            q = img.select("quality_flag").eq(1)
            deg = img.select("degrade_flag").eq(0)
            tdx_2012 = img.select("digital_elevation_model")
            gedi_surf = img.select("elev_highestreturn")
            gedi_gnd = img.select("elev_lowestmode")
            broad_cliff = (
                q.And(deg)
                .And(dist_to_sea_m.lte(500.0))
                .And(slope_deg.gte(10.0))
                .And(gedi_gnd.gt(1.0))
            )
            return tdx_2012.subtract(gedi_surf).rename("elev_loss_m").updateMask(broad_cliff)

        gedi_col_all = (
            ee.ImageCollection("LARSE/GEDI/GEDI02_A_002_MONTHLY")
            .filterBounds(trave_aoi)
            .filterDate("2019-04-01", "2021-12-31")
        )
        elev_loss_img = gedi_col_all.map(prep_gedi_broad).max()
        loss_stats = elev_loss_img.reduceRegion(
            reducer=ee.Reducer.max().combine(ee.Reducer.count(), sharedInputs=True),
            geometry=trave_aoi,
            crs=crs_utm,
            scale=25,
            maxPixels=1e8,
            bestEffort=True,
        ).getInfo()
        max_elev_loss_m = loss_stats.get("elev_loss_m_max")

    if max_elev_loss_m is None:
        raise ValueError("No valid quality-filtered GEDI cliff shots found in Trave AOI.")

    max_elev_loss_val = float(max_elev_loss_m)

    # Construct visualization map
    m = geemap.Map()
    m.centerObject(trave_aoi, 15)
    m.addLayer(
        s2_2021.clip(trave_aoi),
        {"bands": ["B8", "B4", "B3"], "min": 0.02, "max": 0.35},
        "2021 Sentinel-2 False Color (Trave)",
    )
    m.addLayer(
        ndvi_1978.clip(trave_aoi),
        {"min": 0.0, "max": 0.7, "palette": ["blue", "beige", "green"]},
        "1978 Co-registered MSS NDVI",
    )
    m.addLayer(
        coastal_cliff_zone.selfMask().clip(trave_aoi),
        {"palette": ["orange"]},
        "Trave Coastal Cliff Zone",
    )
    m.addLayer(
        elev_loss_img.clip(trave_aoi),
        {"min": 0.0, "max": 20.0, "palette": ["yellow", "red", "purple"]},
        "2012-2021 Surface Elevation Loss (m)",
    )

    result_xml = (
        "<RESULT>\n"
        "  <VARIABLE_NAME>max_coastal_cliff_top_retreat_1978_2021</VARIABLE_NAME>\n"
        f"  <VALUE>{max_retreat_m:.2f}</VALUE>\n"
        "  <UNITS>m</UNITS>\n"
        "</RESULT>\n"
        "<RESULT>\n"
        "  <VARIABLE_NAME>max_surface_elevation_loss_2012_2021</VARIABLE_NAME>\n"
        f"  <VALUE>{max_elev_loss_val:.2f}</VALUE>\n"
        "  <UNITS>m</UNITS>\n"
        "</RESULT>"
    )
    return result_xml, m
