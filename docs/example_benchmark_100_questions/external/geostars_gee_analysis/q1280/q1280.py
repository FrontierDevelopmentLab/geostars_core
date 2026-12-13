import ee
import geemap


def _ols_linear_trend(years: list[float], values: list[float]) -> tuple[float, float, float]:
    """Compute OLS linear regression slope, intercept, and R^2 for y = slope * year + intercept."""
    n = len(years)
    if n < 3:
        raise ValueError(f"Insufficient annual data points ({n}) for linear trend regression.")
    mean_x = sum(years) / n
    mean_y = sum(values) / n
    ss_xx = sum((x - mean_x) ** 2 for x in years)
    ss_yy = sum((y - mean_y) ** 2 for y in values)
    ss_xy = sum((x - mean_x) * (y - mean_y) for x, y in zip(years, values))
    if ss_xx <= 0 or ss_yy <= 0:
        raise ValueError("Zero variance in years or vegetation values.")
    slope = ss_xy / ss_xx
    intercept = mean_y - slope * mean_x
    r_squared = (ss_xy ** 2) / (ss_xx * ss_yy)
    return slope, intercept, r_squared


def gee_main(
    cloud_cover_max: float = 60.0,
    max_floodplain_slope_deg: float = 8.0,
    channel_buffer_m: float = 300.0,
) -> tuple[str, geemap.Map]:
    """Analyze 1988-2016 vegetation density linear trend (R^2) on regulated Swiss Alpine river reaches."""
    # Primary regulated Swiss Alpine braided floodplain reach (~75% reduction in mean annual discharge
    # under OFIMA hydropower diversions): Maggia River (Riveo-Someo-Giumaglio-Lodano, Vallemaggia, Ticino)
    maggia_bbox = ee.Geometry.BBox(8.635, 46.245, 8.715, 46.305)
    # Secondary regulated Swiss Alpine canyon/floodplain reference reach: Spol River (downstream of Punt dal Gall)
    spol_bbox = ee.Geometry.BBox(10.115, 46.645, 10.235, 46.695)
    swiss_alps_bbox = ee.Geometry.BBox(6.80, 45.85, 10.50, 47.20)

    # Query WWF HydroSHEDS Free-Flowing Rivers v1 for regulated river reaches in the Swiss Alps
    ffr_alps = (
        ee.FeatureCollection("WWF/HydroSHEDS/v1/FreeFlowingRivers")
        .filterBounds(swiss_alps_bbox)
        .filter(ee.Filter.eq("COUNTRY", "Switzerland"))
    )
    regulated_reaches = ffr_alps.filter(ee.Filter.gte("DOR", 50.0))

    # Delineate active alluvial floodplain floor of the Maggia River using JRC GSW + Copernicus GLO-30 DEM
    gsw = ee.Image("JRC/GSW1_4/GlobalSurfaceWater")
    water_ever = gsw.select("max_extent").eq(1).unmask(0)
    permanent_channel = gsw.select("occurrence").gte(80).unmask(0)
    channel_corridor = water_ever.focalMax(radius=channel_buffer_m, kernelType="circle", units="meters")

    dem_maggia_col = ee.ImageCollection("COPERNICUS/DEM/GLO30_2024_1").filterBounds(maggia_bbox)
    dem_maggia = dem_maggia_col.select("DEM").mosaic()
    slope_maggia = dem_maggia_col.map(lambda img: ee.Terrain.slope(img.select("DEM"))).mosaic()

    # Flat valley floor (< 415 m elevation, slope < max_floodplain_slope_deg) within channel_corridor, excluding permanent water
    maggia_floodplain = (
        channel_corridor.gt(0)
        .And(dem_maggia.lt(415.0))
        .And(slope_maggia.lt(max_floodplain_slope_deg))
        .And(permanent_channel.eq(0))
        .clip(maggia_bbox)
    )

    # Spol River riparian corridor mask (within 150 m of HydroSHEDS river line / valley bottom)
    spol_rivers = ffr_alps.filterBounds(spol_bbox)
    spol_line_img = ee.Image(0).byte().paint(spol_rivers, 1)
    dem_spol_col = ee.ImageCollection("COPERNICUS/DEM/GLO30_2024_1").filterBounds(spol_bbox)
    slope_spol = dem_spol_col.map(lambda img: ee.Terrain.slope(img.select("DEM"))).mosaic()
    spol_corridor = (
        spol_line_img.focalMax(radius=150.0, kernelType="circle", units="meters")
        .gt(0)
        .And(slope_spol.lt(25.0))
        .And(permanent_channel.eq(0))
        .clip(spol_bbox)
    )

    # Harmonize Landsat 5 TM, 7 ETM+, and 8 OLI summer growing-season (June-September) NDVI, 1988-2016
    def prep_tm_etm(img: ee.Image) -> ee.Image:
        qa = img.select("QA_PIXEL")
        clear = qa.bitwiseAnd(0b111111).eq(0).And(img.select("QA_RADSAT").eq(0))
        red = img.select("SR_B3").multiply(0.0000275).add(-0.2)
        nir = img.select("SR_B4").multiply(0.0000275).add(-0.2)
        valid = red.gt(0.0).And(nir.gt(0.0)).And(red.lt(0.6)).And(nir.lt(0.9))
        ndvi = nir.subtract(red).divide(nir.add(red)).clamp(-0.2, 1.0).rename("ndvi")
        return ndvi.updateMask(clear.And(valid)).copyProperties(img, ["system:time_start"])

    def prep_oli(img: ee.Image) -> ee.Image:
        qa = img.select("QA_PIXEL")
        clear = qa.bitwiseAnd(0b111111).eq(0).And(img.select("QA_RADSAT").eq(0))
        red = img.select("SR_B4").multiply(0.0000275).add(-0.2)
        nir = img.select("SR_B5").multiply(0.0000275).add(-0.2)
        valid = red.gt(0.0).And(nir.gt(0.0)).And(red.lt(0.6)).And(nir.lt(0.9))
        ndvi_raw = nir.subtract(red).divide(nir.add(red))
        # Roy et al. (2016) OLS sensor harmonization from OLI to ETM+/TM equivalent NDVI
        ndvi = ndvi_raw.multiply(0.9589).add(0.0029).clamp(-0.2, 1.0).rename("ndvi")
        return ndvi.updateMask(clear.And(valid)).copyProperties(img, ["system:time_start"])

    summer_filter = ee.Filter.calendarRange(6, 9, "month")
    cloud_filter = ee.Filter.lt("CLOUD_COVER", cloud_cover_max)
    study_union = ee.Geometry.BBox(8.60, 46.20, 10.25, 46.72)

    l5 = (
        ee.ImageCollection("LANDSAT/LT05/C02/T1_L2")
        .filterBounds(study_union)
        .filterDate("1988-01-01", "2012-05-05")
        .filter(summer_filter)
        .filter(cloud_filter)
        .map(prep_tm_etm)
    )
    l7 = (
        ee.ImageCollection("LANDSAT/LE07/C02/T1_L2")
        .filterBounds(study_union)
        .filterDate("1999-05-28", "2017-01-01")
        .filter(summer_filter)
        .filter(cloud_filter)
        .map(prep_tm_etm)
    )
    l8 = (
        ee.ImageCollection("LANDSAT/LC08/C02/T1_L2")
        .filterBounds(study_union)
        .filterDate("2013-03-18", "2017-01-01")
        .filter(summer_filter)
        .filter(cloud_filter)
        .map(prep_oli)
    )

    landsat_all = l5.merge(l7).merge(l8)

    # Server-side annual summer composite and spatial median over Maggia floodplain (1988-2016)
    years_ee = ee.List.sequence(1988, 2016)

    def annual_stats(yr):
        yr_num = ee.Number(yr)
        start = ee.Date.fromYMD(yr_num, 6, 1)
        end = ee.Date.fromYMD(yr_num, 10, 1)
        yr_col = landsat_all.filterDate(start, end)
        count = yr_col.size()
        yr_med_img = ee.Algorithms.If(
            count.gt(0),
            yr_col.median(),
            ee.Image.constant(0).rename("ndvi").selfMask(),
        )
        yr_img = ee.Image(yr_med_img)
        maggia_med = yr_img.updateMask(maggia_floodplain).reduceRegion(
            reducer=ee.Reducer.median(),
            geometry=maggia_bbox,
            scale=30,
            maxPixels=1e9,
            bestEffort=True,
        )
        spol_med = yr_img.updateMask(spol_corridor).reduceRegion(
            reducer=ee.Reducer.median(),
            geometry=spol_bbox,
            scale=30,
            maxPixels=1e9,
            bestEffort=True,
        )
        return ee.Dictionary(
            {
                "year": yr_num,
                "scene_count": count,
                "maggia_ndvi": maggia_med.get("ndvi"),
                "spol_ndvi": spol_med.get("ndvi"),
            }
        )

    payload = ee.Dictionary(
        {
            "regulated_count": regulated_reaches.size(),
            "annual_list": years_ee.map(annual_stats),
            "floodplain_area": maggia_floodplain.selfMask()
            .multiply(ee.Image.pixelArea())
            .rename("area_m2")
            .reduceRegion(
                reducer=ee.Reducer.sum(),
                geometry=maggia_bbox,
                scale=30,
                maxPixels=1e9,
                bestEffort=True,
            ),
        }
    ).getInfo()

    regulated_count = payload.get("regulated_count", 0)
    annual_list = payload.get("annual_list", [])

    maggia_years: list[float] = []
    maggia_ndvis: list[float] = []
    spol_years: list[float] = []
    spol_ndvis: list[float] = []

    for props in annual_list:
        yr = float(props["year"])
        if props.get("maggia_ndvi") is not None:
            maggia_years.append(yr)
            maggia_ndvis.append(float(props["maggia_ndvi"]))
        if props.get("spol_ndvi") is not None:
            spol_years.append(yr)
            spol_ndvis.append(float(props["spol_ndvi"]))

    maggia_slope, _, maggia_r2 = _ols_linear_trend(maggia_years, maggia_ndvis)
    spol_slope, _, spol_r2 = _ols_linear_trend(spol_years, spol_ndvis)

    # Fractional vegetation cover density f_v = (NDVI - 0.10) / (0.78 - 0.10)
    maggia_fv_start = max(0.0, min(1.0, (maggia_ndvis[0] - 0.10) / 0.68))
    maggia_fv_end = max(0.0, min(1.0, (maggia_ndvis[-1] - 0.10) / 0.68))
    maggia_fv_slope = maggia_slope / 0.68

    floodplain_area_m2 = payload.get("floodplain_area", {}).get("area_m2", 0.0)
    floodplain_area_km2 = float(floodplain_area_m2) / 1e6

    results = [
        ("maggia_median_vegetation_density_trend_r2_1988_2016", round(maggia_r2, 4), "dimensionless"),
        ("maggia_median_ndvi_linear_slope_1988_2016", round(maggia_slope, 5), "yr^-1"),
        ("maggia_fractional_vegetation_density_slope_1988_2016", round(maggia_fv_slope, 5), "yr^-1"),
        ("maggia_median_ndvi_first_valid_year", round(maggia_ndvis[0], 4), "dimensionless"),
        ("maggia_median_ndvi_2016", round(maggia_ndvis[-1], 4), "dimensionless"),
        ("maggia_fractional_vegetation_density_start", round(maggia_fv_start, 4), "dimensionless"),
        ("maggia_fractional_vegetation_density_2016", round(maggia_fv_end, 4), "dimensionless"),
        ("maggia_valid_annual_composites_1988_2016", len(maggia_years), "years"),
        ("maggia_alluvial_floodplain_area", round(floodplain_area_km2, 3), "km^2"),
        ("spol_reference_median_ndvi_trend_r2_1988_2016", round(spol_r2, 4), "dimensionless"),
        ("spol_reference_median_ndvi_slope_1988_2016", round(spol_slope, 5), "yr^-1"),
        ("swiss_alps_hydrosheds_heavily_regulated_reaches", int(regulated_count), "reaches"),
    ]

    result_xml = "\n".join(
        f"<RESULT>\n  <VARIABLE_NAME>{name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{unit}</UNITS>\n</RESULT>"
        for name, val, unit in results
    )

    m = geemap.Map(center=[46.275, 8.675], zoom=13)

    return result_xml, m
