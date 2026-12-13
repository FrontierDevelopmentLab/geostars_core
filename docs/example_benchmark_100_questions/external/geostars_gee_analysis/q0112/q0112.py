import ee
import geemap


def gee_main(
    source_slope_deg: float = 18.0,
    runout_buffer_m: float = 180.0,
    built_cell_threshold_m2: float = 15.0,
) -> tuple[str, geemap.Map]:
    """Quantify topographic relief, steep limestone escarpment geometry,
    10m gridded built-up surface exposure within the downslope toe/runout buffer,
    and winter/March 2014 hydro-meteorological and Landsat-8 conditions below the
    Ste-Germaine farm in Bar-sur-Aube (Aube Department, NE France).
    """
    study_aoi = ee.Geometry.Rectangle([4.692, 48.216, 4.714, 48.231])
    ste_germaine_focus = ee.Geometry.Rectangle([4.695, 48.219, 4.711, 48.229])

    # 1. Copernicus 30m DEM in UTM Zone 31N (EPSG:32631) for metric slope & distance
    dem_col = (
        ee.ImageCollection("COPERNICUS/DEM/GLO30_2024_1")
        .filterBounds(study_aoi)
        .select("DEM")
    )
    dem = (
        dem_col.mosaic()
        .setDefaultProjection(crs="EPSG:32631", scale=30)
        .clip(study_aoi)
    )
    slope = ee.Terrain.slope(dem)

    # Steep upper escarpment rockfall source mask (elev > 210 m and slope >= 18 deg)
    source_mask = dem.gt(210.0).And(slope.gte(source_slope_deg)).clip(ste_germaine_focus)
    dist_from_cliff_m = (
        source_mask.fastDistanceTransform(
            neighborhood=64, units="pixels", metric="squared_euclidean"
        )
        .sqrt()
        .multiply(30.0)
        .reproject(crs="EPSG:32631", scale=10)
    )
    dem_10m = dem.reproject(crs="EPSG:32631", scale=10)
    slope_10m = slope.reproject(crs="EPSG:32631", scale=10)
    runout_toe_mask = (
        dist_from_cliff_m.gt(0.0)
        .And(dist_from_cliff_m.lte(runout_buffer_m))
        .And(dem_10m.lt(240.0))
        .And(slope_10m.lt(source_slope_deg))
    )

    runout_area_ha_img = (
        ee.Image.pixelArea().divide(10000.0).updateMask(runout_toe_mask).rename("runout_ha")
    )

    # 2. JRC GHSL 10m Built-Up Surface (m^2 of built surface per 10m grid cell)
    ghsl_col = ee.ImageCollection("JRC/GHSL/P2023A/GHS_BUILT_S_10m").filterBounds(study_aoi)
    ghsl_img = ghsl_col.mosaic().clip(study_aoi)
    built_total_runout = ghsl_img.select("built_surface").updateMask(runout_toe_mask)
    built_nres_runout = ghsl_img.select("built_surface_nres").updateMask(runout_toe_mask)

    built_binary = (
        ghsl_img.select("built_surface")
        .gte(built_cell_threshold_m2)
        .And(runout_toe_mask)
        .selfMask()
        .reproject(crs="EPSG:32631", scale=10)
    )
    connected_labels = built_binary.connectedComponents(
        connectedness=ee.Kernel.plus(1), maxSize=128
    ).select("labels")

    # 3. ESA WorldCover 10m v200 built-up class (Map == 50)
    wc_col = ee.ImageCollection("ESA/WorldCover/v200").filterBounds(study_aoi)
    wc_built_m2_img = (
        ee.Image.pixelArea()
        .updateMask(wc_col.mosaic().select("Map").eq(50).And(runout_toe_mask))
        .rename("wc_built_m2")
    )

    # 4. Landsat 8 C2 L2 Surface Reflectance around Feb-Apr 2014 (scale 0.0000275, offset -0.2)
    def prep_l8(img: ee.Image) -> ee.Image:
        qa = img.select("QA_PIXEL")
        clear = (
            qa.bitwiseAnd(1 << 1).eq(0)
            .And(qa.bitwiseAnd(1 << 3).eq(0))
            .And(qa.bitwiseAnd(1 << 4).eq(0))
        )
        red = img.select("SR_B4").multiply(0.0000275).add(-0.2)
        nir = img.select("SR_B5").multiply(0.0000275).add(-0.2)
        ndvi = nir.subtract(red).divide(nir.add(red)).rename("NDVI")
        return ndvi.updateMask(clear)

    l8_spring2014 = (
        ee.ImageCollection("LANDSAT/LC08/C02/T1_L2")
        .filterBounds(study_aoi)
        .filterDate("2014-02-15", "2014-04-30")
        .map(prep_l8)
    )
    l8_ndvi_escarpment = l8_spring2014.median().updateMask(source_mask)

    # 5. ERA5-Land hydro-meteorological forcing (Jan 1 - Mar 31, 2014)
    era5_q1_2014 = (
        ee.ImageCollection("ECMWF/ERA5_LAND/DAILY_AGGR")
        .filterBounds(study_aoi)
        .filterDate("2014-01-01", "2014-04-01")
    )
    q1_rain_mm_img = (
        era5_q1_2014.select("total_precipitation_sum")
        .sum()
        .multiply(1000.0)
        .rename("q1_rain_mm")
    )
    mar_rain_mm_img = (
        era5_q1_2014.filterDate("2014-03-01", "2014-04-01")
        .select("total_precipitation_sum")
        .sum()
        .multiply(1000.0)
        .rename("mar_rain_mm")
    )
    frost_days_img = (
        era5_q1_2014.map(
            lambda img: img.select("temperature_2m_min").lt(273.15).rename("frost")
        )
        .sum()
        .rename("frost_days")
    )

    # Single batched server-side dictionary evaluation to avoid Restricted Mode 429 limits
    dem_stats = dem.reduceRegion(
        reducer=ee.Reducer.min().combine(ee.Reducer.max(), sharedInputs=True),
        geometry=ste_germaine_focus,
        scale=30,
        maxPixels=1e8,
    )
    max_slope_val = slope.reduceRegion(
        reducer=ee.Reducer.max(),
        geometry=ste_germaine_focus,
        scale=30,
        maxPixels=1e8,
    ).get("slope")
    toe_sums = (
        runout_area_ha_img.addBands(built_total_runout)
        .addBands(built_nres_runout)
        .addBands(wc_built_m2_img)
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=ste_germaine_focus,
            scale=10,
            maxPixels=1e8,
        )
    )
    cluster_count_val = connected_labels.reduceRegion(
        reducer=ee.Reducer.countDistinctNonNull(),
        geometry=ste_germaine_focus,
        scale=10,
        maxPixels=1e8,
    ).get("labels")
    l8_ndvi_val = l8_ndvi_escarpment.reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=ste_germaine_focus,
        scale=30,
        maxPixels=1e8,
    ).get("NDVI")

    pt_center = ste_germaine_focus.centroid(maxError=10)
    era5_stats = (
        q1_rain_mm_img.addBands(mar_rain_mm_img)
        .addBands(frost_days_img)
        .reduceRegion(reducer=ee.Reducer.mean(), geometry=pt_center, scale=9000)
    )

    summary = ee.Dictionary(
        {
            "dem_size": dem_col.size(),
            "ghsl_size": ghsl_col.size(),
            "l8_size": l8_spring2014.size(),
            "dem_min": dem_stats.get("DEM_min"),
            "dem_max": dem_stats.get("DEM_max"),
            "max_slope": max_slope_val,
            "runout_ha": toe_sums.get("runout_ha"),
            "ghsl_built_m2": toe_sums.get("built_surface"),
            "ghsl_nres_m2": toe_sums.get("built_surface_nres"),
            "wc_built_m2": toe_sums.get("wc_built_m2"),
            "cluster_count": cluster_count_val,
            "l8_ndvi": l8_ndvi_val,
            "q1_rain": era5_stats.get("q1_rain_mm"),
            "mar_rain": era5_stats.get("mar_rain_mm"),
            "frost_days": era5_stats.get("frost_days"),
        }
    ).getInfo()

    if int(summary.get("dem_size", 0)) == 0 or int(summary.get("ghsl_size", 0)) == 0:
        raise ValueError("Empty DEM or GHSL collection over Bar-sur-Aube.")
    if int(summary.get("l8_size", 0)) == 0:
        raise ValueError("Empty Landsat 8 collection for Feb-Apr 2014.")

    for k in [
        "dem_min",
        "dem_max",
        "max_slope",
        "runout_ha",
        "ghsl_built_m2",
        "ghsl_nres_m2",
        "cluster_count",
        "wc_built_m2",
        "l8_ndvi",
        "q1_rain",
        "mar_rain",
        "frost_days",
    ]:
        if summary.get(k) is None:
            raise ValueError(f"Metric '{k}' returned None.")

    relief_m = float(summary["dem_max"]) - float(summary["dem_min"])
    results = [
        ("ste_germaine_plateau_max_elevation_m", round(float(summary["dem_max"]), 1), "m"),
        ("bar_sur_aube_toe_min_elevation_m", round(float(summary["dem_min"]), 1), "m"),
        ("ste_germaine_escarpment_relief_m", round(relief_m, 1), "m"),
        ("max_escarpment_slope_30m_deg", round(float(summary["max_slope"]), 2), "degrees"),
        ("modeled_toe_runout_buffer_area_ha", round(float(summary["runout_ha"]), 2), "ha"),
        ("ghsl_built_surface_in_toe_buffer_m2", round(float(summary["ghsl_built_m2"]), 1), "m^2"),
        ("ghsl_nonres_built_surface_in_toe_buffer_m2", round(float(summary["ghsl_nres_m2"]), 1), "m^2"),
        ("ghsl_connected_built_clusters_in_toe_buffer", int(summary["cluster_count"]), "clusters"),
        ("worldcover_builtup_area_in_toe_buffer_m2", round(float(summary["wc_built_m2"]), 1), "m^2"),
        ("spring2014_landsat8_escarpment_ndvi", round(float(summary["l8_ndvi"]), 3), "dimensionless"),
        ("jan_mar_2014_era5land_precip_mm", round(float(summary["q1_rain"]), 2), "mm"),
        ("march_2014_era5land_precip_mm", round(float(summary["mar_rain"]), 2), "mm"),
        ("jan_mar_2014_frost_days", int(round(float(summary["frost_days"]))), "days"),
    ]

    xml_blocks = []
    for var_name, val, units in results:
        xml_blocks.append(
            f"<RESULT>\n"
            f"  <VARIABLE_NAME>{var_name}</VARIABLE_NAME>\n"
            f"  <VALUE>{val}</VALUE>\n"
            f"  <UNITS>{units}</UNITS>\n"
            f"</RESULT>"
        )
    result_xml = "\n".join(xml_blocks)

    m = geemap.Map(center=[48.2245, 4.7030], zoom=15)
    m.addLayer(
        built_total_runout,
        {"min": 1, "max": 80, "palette": ["fee0d2", "de2d26"]},
        "GHSL 10m Built Surface in Toe Buffer (m^2)",
    )
    return result_xml, m
