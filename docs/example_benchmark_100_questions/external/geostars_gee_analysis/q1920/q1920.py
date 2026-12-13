import ee
import geemap


def gee_main(
    reed_ndvi_min: float = 0.45,
    reed_ndmi_min: float = 0.10,
    littoral_elev_offset_m: float = 3.0,
    max_littoral_buffer_m: float = 500.0,
) -> tuple[str, geemap.Map]:
    """Compute Lake Dojran catchment area, Belasica max elevation, 2004 lake area, and 2011 littoral reed fringe width."""
    # Regions of interest: Lake Dojran (North Macedonia / Greece border) and NE Belasica Mountain range
    lake_aoi = ee.Geometry.Rectangle([22.68, 41.16, 22.81, 41.27])
    belasica_aoi = ee.Geometry.Rectangle([22.60, 41.27, 23.25, 41.40])

    # 1. Total catchment area of Lake Dojran (km^2) from MERIT Hydro upstream drainage area (upa)
    gsw_max = ee.Image("JRC/GSW1_4/GlobalSurfaceWater").select("max_extent").eq(1)
    merit_upa = ee.Image("MERIT/Hydro/v1_0_1").select("upa")
    catchment_area_km2 = (
        merit_upa.updateMask(gsw_max)
        .reduceRegion(
            reducer=ee.Reducer.max(),
            geometry=lake_aoi,
            scale=90,
            maxPixels=1e9,
            bestEffort=True,
        )
        .get("upa")
    )

    # 2. Maximum elevation of the northeastern Belasica Mountain range (m) from Copernicus GLO-30 DEM
    glo30_belasica = (
        ee.ImageCollection("COPERNICUS/DEM/GLO30_2024_1")
        .filterBounds(belasica_aoi)
        .select("DEM")
        .mosaic()
    )
    belasica_max_elev_m = glo30_belasica.reduceRegion(
        reducer=ee.Reducer.max(),
        geometry=belasica_aoi,
        scale=30,
        maxPixels=1e9,
        bestEffort=True,
    ).get("DEM")

    # 3. Lake Dojran surface area in 2004 (km^2) from JRC GSW YearlyHistory (seasonal + permanent water)
    #    cross-checked against cloud-masked 2004 Landsat 5 TM C2 L2 MNDWI
    gsw_2004 = (
        ee.ImageCollection("JRC/GSW1_4/YearlyHistory")
        .filter(ee.Filter.eq("year", 2004))
        .first()
        .select("waterClass")
    )
    water_2004_gsw = gsw_2004.gte(2)
    lake_area_2004_km2 = (
        water_2004_gsw.multiply(ee.Image.pixelArea())
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=lake_aoi,
            scale=30,
            maxPixels=1e9,
            bestEffort=True,
        )
        .get("waterClass")
    )

    def mask_scale_l5(img: ee.Image) -> ee.Image:
        qa = img.select("QA_PIXEL")
        # Mask dilated cloud (bit 1), cloud (bit 3), cloud shadow (bit 4), snow (bit 5)
        clear = (
            qa.bitwiseAnd(1 << 1).eq(0)
            .And(qa.bitwiseAnd(1 << 3).eq(0))
            .And(qa.bitwiseAnd(1 << 4).eq(0))
            .And(qa.bitwiseAnd(1 << 5).eq(0))
        )
        sr = (
            img.select(["SR_B1", "SR_B2", "SR_B3", "SR_B4", "SR_B5", "SR_B7"])
            .multiply(0.0000275)
            .add(-0.2)
        )
        return sr.updateMask(clear)

    l5_2004_col = (
        ee.ImageCollection("LANDSAT/LT05/C02/T1_L2")
        .filterBounds(lake_aoi)
        .filterDate("2004-04-01", "2004-10-31")
        .map(mask_scale_l5)
    )
    l5_2004_med = l5_2004_col.median()
    water_2004_l5 = l5_2004_med.normalizedDifference(["SR_B2", "SR_B5"]).gt(0.0)
    lake_area_2004_l5_m2 = (
        water_2004_l5.multiply(ee.Image.pixelArea())
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=lake_aoi,
            scale=30,
            maxPixels=1e9,
            bestEffort=True,
        )
        .get("nd")
    )

    # 4. Width of the littoral reed bed fringe in summer 2011 (m) using Landsat 5 TM + GLO-30 DEM + JRC max_extent
    l5_2011_col = (
        ee.ImageCollection("LANDSAT/LT05/C02/T1_L2")
        .filterBounds(lake_aoi)
        .filterDate("2011-06-01", "2011-09-15")
        .map(mask_scale_l5)
    )
    l5_2011_med = l5_2011_col.median()
    mndwi_2011 = l5_2011_med.normalizedDifference(["SR_B2", "SR_B5"])
    ndvi_2011 = l5_2011_med.normalizedDifference(["SR_B4", "SR_B3"])
    ndmi_2011 = l5_2011_med.normalizedDifference(["SR_B4", "SR_B5"])

    open_water_2011 = mndwi_2011.gt(0.0)
    glo30_lake = (
        ee.ImageCollection("COPERNICUS/DEM/GLO30_2024_1")
        .filterBounds(lake_aoi)
        .select("DEM")
        .mosaic()
    )
    lake_level_m = (
        glo30_lake.updateMask(open_water_2011)
        .reduceRegion(
            reducer=ee.Reducer.median(),
            geometry=lake_aoi,
            scale=30,
            maxPixels=1e9,
            bestEffort=True,
        )
        .get("DEM")
    )

    # Euclidean distance (m) outward from 2011 open-water shoreline in UTM Zone 34N (EPSG:32634, 30 m)
    water_utm = open_water_2011.reproject(crs="EPSG:32634", scale=30)
    dist_from_water_m = water_utm.fastDistanceTransform(64).sqrt().multiply(30.0).rename("dist_m")

    # Emergent littoral Phragmites reed bed zone: non-open-water pixels on the historical/low-lying lakeshore
    # adjacent to 2011 open water with dense vigorous emergent vegetation (high summer NDVI and moist canopy NDMI)
    littoral_zone = gsw_max.Or(glo30_lake.lte(ee.Number(lake_level_m).add(littoral_elev_offset_m)))
    reed_fringe_2011 = (
        open_water_2011.Not()
        .And(littoral_zone)
        .And(dist_from_water_m.lte(max_littoral_buffer_m))
        .And(ndvi_2011.gt(reed_ndvi_min))
        .And(ndmi_2011.gt(reed_ndmi_min))
    )

    reed_area_2011_m2 = (
        reed_fringe_2011.multiply(ee.Image.pixelArea())
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=lake_aoi,
            scale=30,
            maxPixels=1e9,
            bestEffort=True,
        )
        .get("nd")
    )

    water_vectors = open_water_2011.selfMask().reduceToVectors(
        geometry=lake_aoi,
        scale=30,
        maxPixels=1e8,
        eightConnected=True,
    )
    main_lake_poly = (
        water_vectors.map(lambda f: f.set("area_m2", f.geometry().area(1)))
        .sort("area_m2", False)
        .first()
    )
    shoreline_perim_m = main_lake_poly.geometry().perimeter(1)

    reed_dist_stats = dist_from_water_m.updateMask(reed_fringe_2011).reduceRegion(
        reducer=ee.Reducer.mean()
        .combine(ee.Reducer.percentile([50, 95]), sharedInputs=True)
        .combine(ee.Reducer.max(), sharedInputs=True),
        geometry=lake_aoi,
        scale=30,
        maxPixels=1e9,
        bestEffort=True,
    )

    # Single consolidated server-side evaluation to prevent rate limiting
    vals = ee.Dictionary(
        {
            "catchment_area_km2": catchment_area_km2,
            "belasica_max_elev_m": belasica_max_elev_m,
            "lake_area_2004_m2": lake_area_2004_km2,
            "lake_area_2004_l5_m2": lake_area_2004_l5_m2,
            "reed_area_2011_m2": reed_area_2011_m2,
            "shoreline_perim_m": shoreline_perim_m,
            "reed_dist_stats": reed_dist_stats,
        }
    ).getInfo()

    if vals.get("catchment_area_km2") is None or vals.get("belasica_max_elev_m") is None:
        raise ValueError("Failed to compute catchment area or Belasica maximum elevation.")
    if vals.get("lake_area_2004_m2") is None or vals.get("reed_area_2011_m2") is None:
        raise ValueError("Failed to compute 2004 lake surface area or 2011 littoral reed area.")

    catch_km2 = float(vals["catchment_area_km2"])
    elev_max_m = float(vals["belasica_max_elev_m"])
    area_2004_gsw_km2 = float(vals["lake_area_2004_m2"]) / 1e6
    area_2004_l5_km2 = float(vals["lake_area_2004_l5_m2"]) / 1e6
    reed_area_m2 = float(vals["reed_area_2011_m2"])
    perim_m = float(vals["shoreline_perim_m"])
    if perim_m <= 0:
        raise ValueError("Invalid Lake Dojran shoreline perimeter.")

    mean_width_m = reed_area_m2 / perim_m
    dstats = vals["reed_dist_stats"]
    p95_width_m = float(dstats["dist_m_p95"])
    max_width_m = float(dstats["dist_m_max"])

    result_xml = "\n".join(
        [
            f"<RESULT><VARIABLE_NAME>total_catchment_area</VARIABLE_NAME><VALUE>{catch_km2:.2f}</VALUE><UNITS>km^2</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>belasica_max_elevation</VARIABLE_NAME><VALUE>{elev_max_m:.2f}</VALUE><UNITS>m</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>lake_surface_area_2004</VARIABLE_NAME><VALUE>{area_2004_gsw_km2:.2f}</VALUE><UNITS>km^2</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>lake_surface_area_2004_landsat5</VARIABLE_NAME><VALUE>{area_2004_l5_km2:.2f}</VALUE><UNITS>km^2</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>littoral_reed_fringe_mean_width_2011</VARIABLE_NAME><VALUE>{mean_width_m:.2f}</VALUE><UNITS>m</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>littoral_reed_fringe_p95_width_2011</VARIABLE_NAME><VALUE>{p95_width_m:.2f}</VALUE><UNITS>m</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>littoral_reed_fringe_max_width_2011</VARIABLE_NAME><VALUE>{max_width_m:.2f}</VALUE><UNITS>m</UNITS></RESULT>",
        ]
    )

    m = geemap.Map(center=[41.22, 22.76], zoom=11)

    return result_xml, m
