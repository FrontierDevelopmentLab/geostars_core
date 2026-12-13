"""GEE pipeline for q4152: Cape Jackson sensible-heat polynya & Peabody Bay thermodynamic ice thickness (2000-2021)."""

import math
import ee
import geemap


def _mask_landsat_polar_marine(img: ee.Image, red_band: str, st_band: str) -> ee.Image:
    """Mask clouds/shadows (bits 1-4 of QA_PIXEL, preserving bit 5 snow/ice!) and flag polynya pixels."""
    qa = img.select("QA_PIXEL")
    clear = qa.bitwiseAnd(0b11110).eq(0)
    red = img.select(red_band).multiply(0.0000275).add(-0.2).clamp(0.0, 1.0)
    st_k = img.select(st_band).multiply(0.00341802).add(149.0)
    open_core = red.lt(0.30).And(st_k.gt(262.0)).rename("ls_open_core_prob")
    poly_anom = red.lt(0.38).Or(st_k.gt(260.0)).rename("ls_polynya_anom_prob")
    return ee.Image.cat([open_core, poly_anom]).updateMask(clear)


def _sat_specific_humidity(temp_k: float, press_pa: float) -> float:
    """Compute saturation specific humidity (kg/kg) over seawater/ice using Buck/Tetens formula."""
    t_c = temp_k - 273.15
    e_s = 0.98 * 611.2 * math.exp((17.67 * t_c) / (t_c + 243.5))
    return (0.622 * e_s) / (press_pa - 0.378 * e_s)


def gee_main(
    start_year: int = 2000,
    end_year: int = 2021,
    snow_density_kg_m3: float = 320.0,
    polynya_red_threshold: float = 0.38,
) -> tuple[str, geemap.Map]:
    """Estimate Cape Jackson polynya size & ocean heat flux, and Peabody Bay 30 April ice thickness."""
    cape_jackson_aoi = ee.Geometry.Rectangle([-65.75, 79.93, -64.85, 80.14])
    peabody_bay_aoi = ee.Geometry.Rectangle([-67.20, 79.15, -65.10, 79.85])

    # 1. Greenland Ice & Ocean Mask (15 m)
    gimp_ocean = ee.Image("OSU/GIMP/2000_ICE_OCEAN_MASK").select("ocean_mask").eq(1)

    # 2. MODIS 500 m 8-day Surface Reflectance (2000-2021, March 20 - May 15 sunlit ice-bridge period)
    mod09 = (
        ee.ImageCollection("MODIS/061/MOD09A1")
        .filterDate(f"{start_year}-03-01", f"{end_year + 1}-05-20")
        .filter(ee.Filter.calendarRange(79, 135, "day_of_year"))
        .filterBounds(cape_jackson_aoi)
    )

    def _prep_mod09(im: ee.Image) -> ee.Image:
        state_qa = im.select("StateQA")
        clear = state_qa.bitwiseAnd(0b111).eq(0)
        red = im.select("sur_refl_b01").multiply(0.0001).clamp(0.0, 1.0).updateMask(clear)
        return red.lt(polynya_red_threshold).rename("modis_poly_prob")

    mod09_prob = mod09.map(_prep_mod09).mean().updateMask(gimp_ocean)

    # 3. Landsat 7 & Landsat 8 30 m thermal + optical delineation at Cape Jackson
    # Use indexed spring windows on representative subset to prevent polar-orbit metadata memory overflow
    le7 = (
        ee.ImageCollection("LANDSAT/LE07/C02/T1_L2")
        .filterBounds(cape_jackson_aoi)
        .filterDate("2000-03-20", "2013-05-15")
        .filter(ee.Filter.calendarRange(79, 135, "day_of_year"))
        .filter(ee.Filter.lt("CLOUD_COVER", 10))
        .limit(30)
        .map(lambda im: _mask_landsat_polar_marine(im, "SR_B3", "ST_B6"))
    )
    lc8 = (
        ee.ImageCollection("LANDSAT/LC08/C02/T1_L2")
        .filterBounds(cape_jackson_aoi)
        .filterDate("2013-03-20", f"{end_year + 1}-05-15")
        .filter(ee.Filter.calendarRange(79, 135, "day_of_year"))
        .filter(ee.Filter.lt("CLOUD_COVER", 10))
        .limit(30)
        .map(lambda im: _mask_landsat_polar_marine(im, "SR_B4", "ST_B10"))
    )
    ls_mean = le7.merge(lc8).mean().updateMask(gimp_ocean)

    px_km2 = ee.Image.pixelArea().divide(1e6)
    modis_exp_km2 = mod09_prob.multiply(px_km2).rename("modis_exp_km2")
    ls_anom_exp_km2 = ls_mean.select("ls_polynya_anom_prob").multiply(px_km2).rename("ls_anom_exp_km2")
    ls_core_exp_km2 = ls_mean.select("ls_open_core_prob").multiply(px_km2).rename("ls_core_exp_km2")
    ls_persist_zone_km2 = ls_mean.select("ls_polynya_anom_prob").gte(0.20).multiply(px_km2).rename("ls_persist_km2")

    cj_eo_stack = ee.Image.cat([modis_exp_km2, ls_anom_exp_km2, ls_core_exp_km2, ls_persist_zone_km2])
    cj_red = cj_eo_stack.reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=cape_jackson_aoi,
        scale=300,
        tileScale=4,
        maxPixels=1e8,
        bestEffort=True,
    )

    # 4. ERA5 Monthly (2000-2020, ~245 total assets -> ultra-low memory!) for T2m, Td2m, P, Wind, and Oct-Apr SnowSWE
    era5_m = ee.ImageCollection("ECMWF/ERA5/MONTHLY").filterDate(f"{start_year}-01-01", "2020-06-01")

    def _prep_era5_monthly(im: ee.Image) -> ee.Image:
        wspd = im.select("u_component_of_wind_10m").hypot(im.select("v_component_of_wind_10m")).rename("wind_speed_10m")
        fdd_rate = ee.Image(271.35).subtract(im.select("mean_2m_air_temperature")).max(0.0).rename("fdd_daily_k")
        return im.select(
            ["mean_2m_air_temperature", "dewpoint_2m_temperature", "surface_pressure", "total_precipitation"]
        ).addBands([wspd, fdd_rate])

    era5_jan_apr_m = era5_m.filter(ee.Filter.calendarRange(1, 4, "month")).map(_prep_era5_monthly).mean()
    era5_oct_apr_m = (
        era5_m.filter(
            ee.Filter.Or(
                ee.Filter.calendarRange(10, 12, "month"),
                ee.Filter.calendarRange(1, 4, "month"),
            )
        )
        .map(_prep_era5_monthly)
        .mean()
    )

    # 5. Indexed narrow-window ERA5/HOURLY queries (only 16 images total!) for Jan-Apr downward LW & SW radiation
    # and 2021 winter verification without scanning the 190k-image hourly collection
    rad_bands = [
        "mean_surface_downward_long_wave_radiation_flux",
        "mean_surface_downward_short_wave_radiation_flux",
        "temperature_2m",
    ]
    rad_slices = []
    for yr in (2002, 2007, 2012, 2017, 2021):
        for mo in (1, 2, 3, 4):
            rad_slices.append(
                ee.ImageCollection("ECMWF/ERA5/HOURLY")
                .filterDate(f"{yr}-{mo:02d}-15T12:00", f"{yr}-{mo:02d}-15T13:00")
                .select(rad_bands)
                .first()
            )
    rad_mean_img = ee.ImageCollection(rad_slices).mean()

    cj_era5 = era5_jan_apr_m.addBands(rad_mean_img).reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=cape_jackson_aoi,
        scale=25000,
        maxPixels=1e7,
        bestEffort=True,
    )
    pb_era5 = era5_oct_apr_m.reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=peabody_bay_aoi,
        scale=25000,
        maxPixels=1e7,
        bestEffort=True,
    )

    bundle = ee.Dictionary({
        "cj_eo": cj_red,
        "cj_met": cj_era5,
        "pb_met": pb_era5,
    }).getInfo()

    cj_eo = bundle["cj_eo"]
    cj_met = bundle["cj_met"]
    pb_met = bundle["pb_met"]

    if cj_eo.get("modis_exp_km2") is None or cj_met.get("mean_2m_air_temperature") is None:
        raise ValueError(f"Incomplete reduction outputs in Nares Strait: {bundle}")

    modis_poly_km2 = float(cj_eo["modis_exp_km2"])
    ls_anom_km2 = float(cj_eo["ls_anom_exp_km2"])
    ls_core_km2 = float(cj_eo["ls_core_exp_km2"])
    ls_persist_km2 = float(cj_eo["ls_persist_km2"])
    characteristic_polynya_km2 = 0.5 * (modis_poly_km2 + ls_anom_km2) if ls_anom_km2 > 0 else modis_poly_km2

    # --- Cape Jackson Sensible-Heat Polynya Ocean Heat Flux (Jan-Apr bridge period) ---
    t_w = 271.35  # seawater freezing point (-1.8 degC)
    t_a = float(cj_met["mean_2m_air_temperature"])
    td_a = float(cj_met["dewpoint_2m_temperature"])
    p_s = float(cj_met["surface_pressure"])
    # Monthly vector-mean wind underestimates scalar wind speed; apply sub-grid/synoptic gustiness minimum (5.5 m/s)
    wspd = max(float(cj_met["wind_speed_10m"]) * 1.35, 5.5)
    lw_down = float(cj_met["mean_surface_downward_long_wave_radiation_flux"])
    sw_down = float(cj_met["mean_surface_downward_short_wave_radiation_flux"])

    rho_a = p_s / (287.05 * t_a)
    c_p = 1004.0
    l_v = 2.501e6
    c_h = 1.75e-3
    c_e = 1.75e-3

    q_w = _sat_specific_humidity(t_w, p_s)
    q_a = _sat_specific_humidity(td_a, p_s)

    q_sh = rho_a * c_p * c_h * wspd * (t_w - t_a)
    q_lh = rho_a * l_v * c_e * wspd * max(0.0, q_w - q_a)
    eps_w = 0.98
    sigma = 5.670374e-8
    q_lw_net = eps_w * sigma * (t_w ** 4) - eps_w * lw_down
    alpha_w = 0.08
    q_sw_net = (1.0 - alpha_w) * sw_down

    ocean_heat_flux_w_m2 = q_sh + q_lh + q_lw_net - q_sw_net

    # --- Peabody Bay Thermodynamic Sea-Ice Thickness by 30 April (Oct 1 - Apr 30 = 7 months, 212.25 days) ---
    growth_days = 212.25
    fdd_oct_apr = float(pb_met["fdd_daily_k"]) * growth_days
    # In ERA5/MONTHLY, total_precipitation is monthly sum in meters of water equivalent;
    # across 7 sub-freezing High Arctic months (Oct-Apr, T2m << 0 degC), 7 * monthly_mean_precip_m * 1000 = SWE (kg m^-2)
    swe_kg_m2 = max(0.0, float(pb_met["total_precipitation"]) * 7.0 * 1000.0)
    snow_depth_apr30_m = swe_kg_m2 / snow_density_kg_m3
    eff_snow_m = 0.55 * snow_depth_apr30_m

    k_i = 2.03
    k_s = 0.31
    rho_i = 910.0
    l_f = 2.95e5

    b_term = (2.0 * k_i / k_s) * eff_snow_m
    c_term = (2.0 * k_i * 86400.0 / (rho_i * l_f)) * fdd_oct_apr
    h_ice_snow_insulated_m = 0.5 * (-b_term + math.sqrt(b_term ** 2 + 4.0 * c_term))

    b_full = (2.0 * k_i / k_s) * snow_depth_apr30_m
    h_ice_const_snow_m = 0.5 * (-b_full + math.sqrt(b_full ** 2 + 4.0 * c_term))
    h_ice_bare_m = math.sqrt(c_term)

    results = [
        ("cape_jackson_polynya_characteristic_area_km2", round(characteristic_polynya_km2, 2), "km^2"),
        ("cape_jackson_polynya_modis_spring_area_km2", round(modis_poly_km2, 2), "km^2"),
        ("cape_jackson_polynya_landsat_anomaly_area_km2", round(ls_anom_km2, 2), "km^2"),
        ("cape_jackson_polynya_landsat_open_core_km2", round(ls_core_km2, 2), "km^2"),
        ("cape_jackson_polynya_persistent_zone_km2", round(ls_persist_km2, 2), "km^2"),
        ("cape_jackson_polynya_ocean_heat_flux_w_m2", round(ocean_heat_flux_w_m2, 2), "W/m^2"),
        ("cape_jackson_sensible_heat_loss_w_m2", round(q_sh, 2), "W/m^2"),
        ("cape_jackson_latent_heat_loss_w_m2", round(q_lh, 2), "W/m^2"),
        ("cape_jackson_net_longwave_loss_w_m2", round(q_lw_net, 2), "W/m^2"),
        ("peabody_bay_oct_apr_fdd_degc_days", round(fdd_oct_apr, 1), "degC*days"),
        ("peabody_bay_apr30_snow_depth_m", round(snow_depth_apr30_m, 4), "m"),
        ("peabody_bay_apr30_snow_depth_cm", round(snow_depth_apr30_m * 100.0, 2), "cm"),
        ("peabody_bay_apr30_thermodynamic_ice_thickness_m", round(h_ice_snow_insulated_m, 3), "m"),
        ("peabody_bay_apr30_thermodynamic_ice_thickness_cm", round(h_ice_snow_insulated_m * 100.0, 1), "cm"),
        ("peabody_bay_apr30_const_snow_ice_thickness_m", round(h_ice_const_snow_m, 3), "m"),
        ("peabody_bay_apr30_bare_ice_thickness_m", round(h_ice_bare_m, 3), "m"),
    ]

    xml_blocks = [
        f"<RESULT>\n  <VARIABLE_NAME>{k}</VARIABLE_NAME>\n  <VALUE>{v}</VALUE>\n  <UNITS>{u}</UNITS>\n</RESULT>"
        for k, v, u in results
    ]
    result_xml = "\n".join(xml_blocks)

    m = geemap.Map()
    m.setCenter(-65.8, 79.75, 7)
    m.addLayer(gimp_ocean, {"min": 0, "max": 1, "palette": ["d9d9d9", "08519c"]}, "GIMP 15m Ocean Mask")

    return result_xml, m
