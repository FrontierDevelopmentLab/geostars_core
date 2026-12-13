import ee
import geemap


def gee_main(
    min_landslide_slope_deg: float = 15.0,
    bare_scarp_ndvi_max: float = 0.48,
) -> tuple[str, geemap.Map]:
    """Quantify the elevation range of the Urbas landslide above Koroska Bela
    (Karavanke Mountains, NW Slovenia), total accumulated precipitation during
    the 7 November - 25 December 2019 heavy rain period, and Sentinel-1/2
    observational metrics in its lower vs. upper sections (7 Nov 2019 - 14 Jul 2020).
    """
    # Upper Bela catchment sector above Koroska Bela (Jesenice, NW Slovenia)
    urbas_sector = ee.Geometry.Rectangle([14.126, 46.427, 14.146, 46.441])
    # Urbas landslide footprint from the channelized lower toe along the Bela/Urbas
    # torrent (~1140-1160 m) up to the main bare scarp crown (~1375-1390 m)
    urbas_core_aoi = ee.Geometry.Polygon(
        [
            [
                [14.1315, 46.4302],
                [14.1372, 46.4298],
                [14.1412, 46.4355],
                [14.1355, 46.4366],
                [14.1315, 46.4302],
            ]
        ]
    )

    # 1. Copernicus 30m DEM in metric UTM Zone 33N (EPSG:32633)
    dem_col = (
        ee.ImageCollection("COPERNICUS/DEM/GLO30_2024_1")
        .filterBounds(urbas_sector)
        .select("DEM")
    )
    dem = (
        dem_col.mosaic()
        .setDefaultProjection(crs="EPSG:32633", scale=30)
        .clip(urbas_sector)
    )
    slope = ee.Terrain.slope(dem)

    # 2. Snow-free summer Sentinel-2 L2A composite (2019-2020) for bare main-scarp detection
    def prep_s2(img: ee.Image) -> ee.Image:
        scl = img.select("SCL")
        valid = (
            scl.neq(3)
            .And(scl.neq(8))
            .And(scl.neq(9))
            .And(scl.neq(10))
            .And(scl.neq(11))
        )
        red = img.select("B4").multiply(0.0001)
        nir = img.select("B8").multiply(0.0001)
        swir1 = img.select("B11").multiply(0.0001)
        ndvi = nir.subtract(red).divide(nir.add(red)).rename("NDVI")
        return ee.Image.cat([swir1.rename("swir1"), ndvi]).updateMask(valid)

    s2_summer = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(urbas_sector)
        .filterDate("2019-06-15", "2020-09-15")
        .filter(ee.Filter.calendarRange(6, 9, "month"))
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 40))
        .map(prep_s2)
        .median()
    )

    # Landslide body mask (both forested lower sliding mass and bare upper main scarp)
    landslide_mask = slope.gte(min_landslide_slope_deg)
    dem_landslide = dem.updateMask(landslide_mask).clip(urbas_core_aoi)

    # Exposed bare main scarp mask inside the landslide zone
    bare_scarp_mask = (
        landslide_mask.And(s2_summer.select("NDVI").lt(bare_scarp_ndvi_max))
        .And(s2_summer.select("swir1").gt(0.08))
    )
    bare_scarp_area_ha = (
        ee.Image.pixelArea().divide(10000.0).updateMask(bare_scarp_mask).rename("scarp_ha")
    )

    elev_stats = dem_landslide.reduceRegion(
        reducer=ee.Reducer.min()
        .combine(ee.Reducer.max(), sharedInputs=True)
        .combine(ee.Reducer.percentile([50]), sharedInputs=True),
        geometry=urbas_core_aoi,
        scale=10,
        maxPixels=1e8,
        bestEffort=True,
    )
    median_elev = ee.Number(elev_stats.get("DEM_p50"))
    lower_section_mask = landslide_mask.And(dem.lt(median_elev))
    upper_section_mask = landslide_mask.And(dem.gte(median_elev))

    # 3. Total accumulated rainfall during 7 November - 25 December 2019 (inclusive)
    rain_start = "2019-11-07"
    rain_end_excl = "2019-12-26"

    era5_col = (
        ee.ImageCollection("ECMWF/ERA5_LAND/DAILY_AGGR")
        .filterBounds(urbas_core_aoi)
        .filterDate(rain_start, rain_end_excl)
        .select("total_precipitation_sum")
    )
    era5_total_mm_img = era5_col.sum().multiply(1000.0).rename("era5_mm")

    imerg_col = (
        ee.ImageCollection("NASA/GPM_L3/IMERG_V07")
        .filterBounds(urbas_core_aoi)
        .filterDate(rain_start, rain_end_excl)
        .select("precipitation")
    )
    imerg_total_mm_img = imerg_col.sum().multiply(0.5).rename("imerg_mm")

    chirps_col = (
        ee.ImageCollection("UCSB-CHG/CHIRPS/DAILY")
        .filterBounds(urbas_core_aoi)
        .filterDate(rain_start, rain_end_excl)
        .select("precipitation")
    )
    chirps_total_mm_img = chirps_col.sum().rename("chirps_mm")

    era5_full_mm_img = (
        ee.ImageCollection("ECMWF/ERA5_LAND/DAILY_AGGR")
        .filterBounds(urbas_core_aoi)
        .filterDate("2019-11-07", "2020-07-15")
        .select("total_precipitation_sum")
        .sum()
        .multiply(1000.0)
        .rename("era5_full_mm")
    )

    # 4. Sentinel-1 IW GRD monitoring (7 Nov 2019 - 14 Jul 2020) over lower vs upper section
    s1_mon = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(urbas_core_aoi)
        .filterDate("2019-11-07", "2020-07-15")
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
    )
    s1_vv_std = s1_mon.select("VV").reduce(ee.Reducer.stdDev())

    urbas_centroid = urbas_core_aoi.centroid(maxError=10)
    # Single batched .getInfo() call to minimize GEE concurrency requests
    metrics = ee.Dictionary(
        {
            "dem_size": dem_col.size(),
            "era5_size": era5_col.size(),
            "imerg_size": imerg_col.size(),
            "chirps_size": chirps_col.size(),
            "s1_count": s1_mon.size(),
            "dem_min": elev_stats.get("DEM_min"),
            "dem_max": elev_stats.get("DEM_max"),
            "scarp_ha": bare_scarp_area_ha.reduceRegion(
                reducer=ee.Reducer.sum(), geometry=urbas_core_aoi, scale=10, maxPixels=1e8
            ).get("scarp_ha"),
            "era5_mm": era5_total_mm_img.reduceRegion(
                reducer=ee.Reducer.mean(), geometry=urbas_centroid, scale=9000
            ).get("era5_mm"),
            "imerg_mm": imerg_total_mm_img.reduceRegion(
                reducer=ee.Reducer.mean(), geometry=urbas_centroid, scale=11132
            ).get("imerg_mm"),
            "chirps_mm": chirps_total_mm_img.reduceRegion(
                reducer=ee.Reducer.mean(), geometry=urbas_centroid, scale=5566
            ).get("chirps_mm"),
            "era5_full_mm": era5_full_mm_img.reduceRegion(
                reducer=ee.Reducer.mean(), geometry=urbas_centroid, scale=9000
            ).get("era5_full_mm"),
            "mean_slope_lower_deg": slope.updateMask(lower_section_mask)
            .reduceRegion(
                reducer=ee.Reducer.mean(), geometry=urbas_core_aoi, scale=10, maxPixels=1e8
            )
            .get("slope"),
            "lower_vv_std": s1_vv_std.updateMask(lower_section_mask)
            .reduceRegion(
                reducer=ee.Reducer.mean(), geometry=urbas_core_aoi, scale=10, maxPixels=1e8
            )
            .get("VV_stdDev"),
            "upper_vv_std": s1_vv_std.updateMask(upper_section_mask)
            .reduceRegion(
                reducer=ee.Reducer.mean(), geometry=urbas_core_aoi, scale=10, maxPixels=1e8
            )
            .get("VV_stdDev"),
        }
    ).getInfo()

    if (
        int(metrics.get("dem_size", 0)) == 0
        or int(metrics.get("era5_size", 0)) == 0
        or int(metrics.get("imerg_size", 0)) == 0
        or int(metrics.get("chirps_size", 0)) == 0
        or int(metrics.get("s1_count", 0)) == 0
    ):
        raise ValueError("One or more GEE collections returned 0 images over Urbas.")

    for k in [
        "dem_min",
        "dem_max",
        "scarp_ha",
        "era5_mm",
        "imerg_mm",
        "chirps_mm",
        "era5_full_mm",
        "mean_slope_lower_deg",
        "lower_vv_std",
        "upper_vv_std",
    ]:
        if metrics.get(k) is None:
            raise ValueError(f"Metric '{k}' returned None.")

    min_elev_m = float(metrics["dem_min"])
    max_elev_m = float(metrics["dem_max"])
    elev_range_m = max_elev_m - min_elev_m

    results = [
        ("urbas_min_elevation_m", round(min_elev_m, 1), "m"),
        ("urbas_max_elevation_m", round(max_elev_m, 1), "m"),
        ("urbas_elevation_range_m", round(elev_range_m, 1), "m"),
        ("urbas_bare_scarp_area_ha", round(float(metrics["scarp_ha"]), 2), "ha"),
        ("accumulated_rainfall_20191107_20191225_era5land_mm", round(float(metrics["era5_mm"]), 2), "mm"),
        ("accumulated_rainfall_20191107_20191225_imerg_mm", round(float(metrics["imerg_mm"]), 2), "mm"),
        ("accumulated_rainfall_20191107_20191225_chirps_mm", round(float(metrics["chirps_mm"]), 2), "mm"),
        ("accumulated_rainfall_20191107_20200714_era5land_mm", round(float(metrics["era5_full_mm"]), 2), "mm"),
        ("lower_section_mean_slope_deg", round(float(metrics["mean_slope_lower_deg"]), 2), "degrees"),
        ("s1_iw_scene_count_20191107_20200714", int(metrics["s1_count"]), "scenes"),
        ("lower_section_s1_vv_temporal_stddev_db", round(float(metrics["lower_vv_std"]), 3), "dB"),
        ("upper_section_s1_vv_temporal_stddev_db", round(float(metrics["upper_vv_std"]), 3), "dB"),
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

    m = geemap.Map(center=[46.4335, 14.1365], zoom=14)
    m.addLayer(
        dem_landslide,
        {"min": 1000, "max": 1450, "palette": ["2b83ba", "abdda4", "ffffbf", "fdae61", "d7191c"]},
        "Urbas Landslide Copernicus GLO-30 Elevation (m)",
    )
    return result_xml, m
