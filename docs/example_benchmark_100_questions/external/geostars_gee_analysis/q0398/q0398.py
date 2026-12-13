import math
import ee
import geemap


def gee_main(
    start_date: str = "2019-06-11",
    end_date: str = "2019-06-13",
    inflow_end_utc: str = "2019-06-11T18:00:00",
    barrier_percentile: int = 95,
) -> tuple[str, geemap.Map]:
    """Quantify June 11-12, 2019 Italian Pre-Alps (Lecco/Sondrio) extreme orographic rainfall metrics."""
    # Geographic features in Lombardy Pre-Alps (Lecco and Sondrio provinces)
    premana_pt = ee.Geometry.Point([9.4231, 46.0525])
    premana_zone = premana_pt.buffer(5000)
    mt_legnone_pt = ee.Geometry.Point([9.4144, 46.0953])
    mt_legnone_summit_box = ee.Geometry.Rectangle([9.390, 46.080, 9.440, 46.110])
    mt_legnone_ridge_box = ee.Geometry.Rectangle([9.365, 46.070, 9.465, 46.115])

    # Lecco-Sondrio Pre-Alps target domain & synoptic Northern Italy inflow/jet domain
    prealps_aoi = ee.Geometry.Rectangle([9.15, 45.85, 10.15, 46.35])
    inflow_aoi = ee.Geometry.Rectangle([8.80, 45.20, 9.80, 46.05])
    jet_corridor_aoi = ee.Geometry.Rectangle([7.50, 44.50, 10.50, 46.50])

    # 1. Upper-level jet stream velocity at 300 hPa via log-pressure interpolation between 250 hPa & 500 hPa
    # from NASA/GSFC/MERRA/slv/2 (units: m/s; ECMWF/ERA5/HOURLY_PRESSURE_LEVELS starts 2026-06 in GEE)
    alpha_300 = (math.log(500.0) - math.log(300.0)) / (math.log(500.0) - math.log(250.0))
    merra_col = (
        ee.ImageCollection("NASA/GSFC/MERRA/slv/2")
        .filterDate(start_date, end_date)
        .select(["U250", "V250", "U500", "V500"])
    )
    if merra_col.size().getInfo() == 0:
        raise ValueError("NASA/GSFC/MERRA/slv/2 returned no images for 2019-06-11..13.")

    def compute_merra_winds(img: ee.Image) -> ee.Image:
        u300 = img.select("U500").multiply(1.0 - alpha_300).add(img.select("U250").multiply(alpha_300))
        v300 = img.select("V500").multiply(1.0 - alpha_300).add(img.select("V250").multiply(alpha_300))
        w300 = u300.hypot(v300).rename("wind_300hPa")
        w250 = img.select("U250").hypot(img.select("V250")).rename("wind_250hPa")
        return w300.addBands(w250).copyProperties(img, ["system:time_start"])

    merra_wind_max = merra_col.map(compute_merra_winds).max()

    jet_corridor_stats = merra_wind_max.reduceRegion(
        reducer=ee.Reducer.max(),
        geometry=jet_corridor_aoi,
        scale=55000,
        maxPixels=1e9,
        bestEffort=True,
    ).getInfo()
    prealps_wind_stats = merra_wind_max.reduceRegion(
        reducer=ee.Reducer.max(),
        geometry=prealps_aoi,
        scale=55000,
        maxPixels=1e9,
        bestEffort=True,
    ).getInfo()

    jet_vel_corridor = jet_corridor_stats.get("wind_300hPa")
    jet_vel_250_corridor = jet_corridor_stats.get("wind_250hPa")
    jet_vel_prealps = prealps_wind_stats.get("wind_300hPa")
    if jet_vel_corridor is None or jet_vel_prealps is None or jet_vel_250_corridor is None:
        raise ValueError("Failed to extract 300 hPa / 250 hPa wind velocity from MERRA-2.")

    # 2. Vertically Integrated Water Vapour Flux (WVF / IVT) & 500 hPa wind from ECMWF/ERA5/HOURLY
    era5_sfc = (
        ee.ImageCollection("ECMWF/ERA5/HOURLY")
        .filterDate(start_date, end_date)
        .select(
            [
                "vertical_integral_of_eastward_water_vapour_flux",
                "vertical_integral_of_northward_water_vapour_flux",
                "u_component_of_wind_500hPa",
                "v_component_of_wind_500hPa",
            ]
        )
    )
    if era5_sfc.size().getInfo() == 0:
        raise ValueError("ECMWF/ERA5/HOURLY returned no images for 2019-06-11..13.")

    def compute_era5_diag(img: ee.Image) -> ee.Image:
        qe = img.select("vertical_integral_of_eastward_water_vapour_flux")
        qn = img.select("vertical_integral_of_northward_water_vapour_flux")
        wvf = qe.hypot(qn).rename("wvf")
        w500 = (
            img.select("u_component_of_wind_500hPa")
            .hypot(img.select("v_component_of_wind_500hPa"))
            .rename("wind_500hPa")
        )
        return wvf.addBands(w500).copyProperties(img, ["system:time_start"])

    era5_diag_col = era5_sfc.map(compute_era5_diag)
    wvf_initial_mean_img = era5_diag_col.filterDate(start_date, inflow_end_utc).select("wvf").mean()
    wvf_initial_max_img = era5_diag_col.filterDate(start_date, inflow_end_utc).select("wvf").max()
    era5_event_max_img = era5_diag_col.max()

    wvf_init_mean = (
        wvf_initial_mean_img.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=inflow_aoi,
            scale=27830,
            maxPixels=1e9,
            bestEffort=True,
        )
        .get("wvf")
        .getInfo()
    )
    wvf_init_max = (
        wvf_initial_max_img.reduceRegion(
            reducer=ee.Reducer.max(),
            geometry=inflow_aoi,
            scale=27830,
            maxPixels=1e9,
            bestEffort=True,
        )
        .get("wvf")
        .getInfo()
    )
    era5_max_prealps = era5_event_max_img.reduceRegion(
        reducer=ee.Reducer.max(),
        geometry=prealps_aoi,
        scale=27830,
        maxPixels=1e9,
        bestEffort=True,
    ).getInfo()

    wvf_peak_event = era5_max_prealps.get("wvf")
    era5_wind_500 = era5_max_prealps.get("wind_500hPa")
    if wvf_init_mean is None or wvf_init_max is None or wvf_peak_event is None or era5_wind_500 is None:
        raise ValueError("Failed to compute Water Vapour Flux or 500 hPa wind from ERA5 Hourly.")

    # 3. Primary Orographic Barrier Elevation: Monte Legnone (COPERNICUS/DEM/GLO30_2024_1, units: m)
    cop_dem_col = (
        ee.ImageCollection("COPERNICUS/DEM/GLO30_2024_1")
        .filterBounds(mt_legnone_ridge_box)
        .select("DEM")
    )
    if cop_dem_col.size().getInfo() == 0:
        raise ValueError("COPERNICUS/DEM/GLO30_2024_1 returned no tiles over Monte Legnone.")

    dem_mosaic = cop_dem_col.mosaic()
    legnone_summit_elev = (
        dem_mosaic.reduceRegion(
            reducer=ee.Reducer.max(),
            geometry=mt_legnone_summit_box,
            scale=30,
            maxPixels=1e9,
            bestEffort=True,
        )
        .get("DEM")
        .getInfo()
    )
    high_ridge_dem = dem_mosaic.updateMask(dem_mosaic.gte(1500))
    legnone_eff_dict = high_ridge_dem.reduceRegion(
        reducer=ee.Reducer.percentile([barrier_percentile]),
        geometry=mt_legnone_ridge_box,
        scale=30,
        maxPixels=1e9,
        bestEffort=True,
    ).getInfo()
    legnone_eff_elev = legnone_eff_dict.get(f"DEM_p{barrier_percentile}", legnone_eff_dict.get("DEM"))
    if legnone_summit_elev is None or legnone_eff_elev is None:
        raise ValueError("Failed to extract Monte Legnone elevation from Copernicus DEM.")

    # 4. Rainfall Accumulation (June 11-12, 2019) from GPM IMERG V07 and ERA5-Land Hourly (units: mm)
    gpm_col = (
        ee.ImageCollection("NASA/GPM_L3/IMERG_V07")
        .filterDate(start_date, end_date)
        .select("precipitation")
    )
    if gpm_col.size().getInfo() == 0:
        raise ValueError("NASA/GPM_L3/IMERG_V07 returned no images for 2019-06-11..13.")

    gpm_accum_mm = gpm_col.map(lambda img: img.multiply(0.5)).sum().rename("precip_mm")

    premana_gpm_mm = (
        gpm_accum_mm.reduceRegion(
            reducer=ee.Reducer.max(),
            geometry=premana_zone,
            scale=11132,
            maxPixels=1e9,
            bestEffort=True,
        )
        .get("precip_mm")
        .getInfo()
    )
    prealps_max_gpm_mm = (
        gpm_accum_mm.reduceRegion(
            reducer=ee.Reducer.max(),
            geometry=prealps_aoi,
            scale=11132,
            maxPixels=1e9,
            bestEffort=True,
        )
        .get("precip_mm")
        .getInfo()
    )

    era5_land_col = (
        ee.ImageCollection("ECMWF/ERA5_LAND/HOURLY")
        .filterDate(start_date, end_date)
        .select("total_precipitation_hourly")
    )
    if era5_land_col.size().getInfo() == 0:
        raise ValueError("ECMWF/ERA5_LAND/HOURLY returned no images for 2019-06-11..13.")

    era5_land_accum_mm = era5_land_col.sum().multiply(1000.0).rename("era5_precip_mm")
    premana_era5_mm = (
        era5_land_accum_mm.reduceRegion(
            reducer=ee.Reducer.max(),
            geometry=premana_zone,
            scale=11132,
            maxPixels=1e9,
            bestEffort=True,
        )
        .get("era5_precip_mm")
        .getInfo()
    )
    prealps_max_era5_mm = (
        era5_land_accum_mm.reduceRegion(
            reducer=ee.Reducer.max(),
            geometry=prealps_aoi,
            scale=11132,
            maxPixels=1e9,
            bestEffort=True,
        )
        .get("era5_precip_mm")
        .getInfo()
    )
    if (
        premana_gpm_mm is None
        or prealps_max_gpm_mm is None
        or premana_era5_mm is None
        or prealps_max_era5_mm is None
    ):
        raise ValueError("Failed to compute rainfall accumulation from GPM IMERG V07 or ERA5-Land.")

    m = geemap.Map(center=[46.07, 9.45], zoom=9)
    m.addLayer(
        dem_mosaic.clip(prealps_aoi),
        {"min": 200, "max": 2700, "palette": ["2b83ba", "abdda4", "ffffbf", "fdae61", "d7191c"]},
        "Copernicus GLO-30 Elevation (m)",
    )
    m.addLayer(
        gpm_accum_mm.clip(prealps_aoi),
        {"min": 20, "max": 180, "palette": ["f7fbff", "6baed6", "08519c", "4a1486"]},
        "GPM IMERG 48h Rainfall (mm)",
    )
    m.addLayer(premana_pt, {"color": "red"}, "Premana")
    m.addLayer(mt_legnone_pt, {"color": "yellow"}, "Monte Legnone")

    results = [
        ("upper_level_jet_stream_velocity_300hpa", round(float(jet_vel_corridor), 2), "m/s"),
        ("local_prealps_wind_velocity_300hpa", round(float(jet_vel_prealps), 2), "m/s"),
        ("upper_level_jet_stream_velocity_250hpa", round(float(jet_vel_250_corridor), 2), "m/s"),
        ("era5_prealps_wind_velocity_500hpa", round(float(era5_wind_500), 2), "m/s"),
        ("initial_incoming_water_vapour_flux_max", round(float(wvf_init_max), 2), "kg/(m*s)"),
        ("initial_incoming_water_vapour_flux_mean", round(float(wvf_init_mean), 2), "kg/(m*s)"),
        ("peak_event_water_vapour_flux", round(float(wvf_peak_event), 2), "kg/(m*s)"),
        ("mt_legnone_summit_peak_elevation", round(float(legnone_summit_elev), 2), "m"),
        ("mt_legnone_effective_barrier_elevation_p95", round(float(legnone_eff_elev), 2), "m"),
        ("premana_gpm_imerg_rainfall_accumulation", round(float(premana_gpm_mm), 2), "mm"),
        ("prealps_max_gpm_imerg_rainfall_accumulation", round(float(prealps_max_gpm_mm), 2), "mm"),
        ("premana_era5_land_rainfall_accumulation", round(float(premana_era5_mm), 2), "mm"),
        ("prealps_max_era5_land_rainfall_accumulation", round(float(prealps_max_era5_mm), 2), "mm"),
    ]

    result_xml = "\n".join(
        f"<RESULT>\n  <VARIABLE_NAME>{name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        for name, val, units in results
    )
    return result_xml, m
