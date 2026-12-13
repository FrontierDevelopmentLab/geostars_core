import ee
import geemap


def _ols_trend(years: list[float], values: list[float]) -> tuple[float, float, float]:
    """Compute ordinary least squares slope, fitted start-year value, and fitted end-year value."""
    n = len(years)
    if n < 2:
        raise ValueError("Need at least two annual observations for linear regression.")
    mean_x = sum(years) / n
    mean_y = sum(values) / n
    sxx = sum((x - mean_x) ** 2 for x in years)
    if sxx == 0.0:
        raise ValueError("Zero variance in year predictor.")
    sxy = sum((x - mean_x) * (y - mean_y) for x, y in zip(years, values))
    slope = sxy / sxx
    intercept = mean_y - slope * mean_x
    val_start = intercept + slope * years[0]
    val_end = intercept + slope * years[-1]
    return slope, val_start, val_end


def gee_main(
    start_year: int = 1979,
    end_year: int = 2011,
    year_step: int = 4,
    min_latitude: float = 60.0,
    reduction_scale_m: int = 111320,
) -> tuple[str, geemap.Map]:
    """Quantify 1979-2011 Arctic Ocean (>60N) TOA planetary albedo decline and resulting solar heating."""
    # Planar rectangle in EPSG:4326 with geodesic=False forms the exact 60N-90N polar cap
    arctic_cap = ee.Geometry.Rectangle([-180.0, min_latitude, 180.0, 90.0], "EPSG:4326", False)
    nh_geom = ee.Geometry.Rectangle([-180.0, 0.0, 180.0, 90.0], "EPSG:4326", False)

    # Static ocean mask from ERA5 land_sea_mask (<=0.5 water) and lake_cover (<0.5 non-inland lake)
    ref_img = ee.Image("ECMWF/ERA5/HOURLY/20000615T00")
    ocean_mask = ref_img.select("land_sea_mask").lte(0.5).And(
        ref_img.select("lake_cover").lt(0.5)
    )

    pixel_area = ee.Image.pixelArea()
    ocean_pixel_area = pixel_area.updateMask(ocean_mask).rename("ocean_area")

    rad_bands = [
        "mean_top_downward_short_wave_radiation_flux",
        "mean_top_net_short_wave_radiation_flux",
        "mean_top_net_short_wave_radiation_flux_clear_sky",
        "sea_ice_cover",
    ]
    synoptic_hours = [0, 6, 12, 18]

    sampled_years = list(range(start_year, end_year + 1, year_step))
    if sampled_years[-1] != end_year:
        sampled_years.append(end_year)

    def build_year_dict(yr: int) -> ee.Dictionary:
        imgs = [
            ee.Image(f"ECMWF/ERA5/HOURLY/{yr:04d}{mo:02d}15T{hr:02d}").select(rad_bands)
            for mo in range(1, 13)
            for hr in synoptic_hours
        ]
        yr_mean = ee.ImageCollection.fromImages(imgs).mean()
        weighted = yr_mean.multiply(ocean_pixel_area)
        sums = weighted.reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=arctic_cap,
            scale=reduction_scale_m,
            maxPixels=1e9,
            bestEffort=True,
        )
        return ee.Dictionary(
            {
                "year": yr,
                "p_down_w": sums.get("mean_top_downward_short_wave_radiation_flux"),
                "p_net_w": sums.get("mean_top_net_short_wave_radiation_flux"),
                "p_net_clr_w": sums.get("mean_top_net_short_wave_radiation_flux_clear_sky"),
                "ice_area_m2": sums.get("sea_ice_cover"),
            }
        )

    # Combine all area and time-series reductions into ONE single server-side compute call
    payload = ee.Dictionary(
        {
            "ao_area": ocean_pixel_area.reduceRegion(
                reducer=ee.Reducer.sum(),
                geometry=arctic_cap,
                scale=reduction_scale_m,
                maxPixels=1e9,
                bestEffort=True,
            ).get("ocean_area"),
            "cap_area": pixel_area.rename("cap_area")
            .reduceRegion(
                reducer=ee.Reducer.sum(),
                geometry=arctic_cap,
                scale=reduction_scale_m,
                maxPixels=1e9,
                bestEffort=True,
            )
            .get("cap_area"),
            "nh_area": pixel_area.rename("nh_area")
            .reduceRegion(
                reducer=ee.Reducer.sum(),
                geometry=nh_geom,
                scale=reduction_scale_m,
                maxPixels=1e9,
                bestEffort=True,
            )
            .get("nh_area"),
            "series": ee.List([build_year_dict(y) for y in sampled_years]),
        }
    ).getInfo()

    ao_area_m2 = float(payload["ao_area"])
    cap_area_m2 = float(payload["cap_area"])
    nh_area_m2 = float(payload["nh_area"])
    global_area_m2 = 2.0 * nh_area_m2
    rows = payload["series"]

    if ao_area_m2 <= 0.0 or nh_area_m2 <= 0.0 or not rows:
        raise ValueError("Invalid area or empty time-series reduction for Arctic Ocean.")

    years_list: list[float] = []
    albedo_allsky_list: list[float] = []
    albedo_clrsky_list: list[float] = []
    sw_down_list: list[float] = []
    sw_net_list: list[float] = []
    ice_frac_list: list[float] = []

    for props in sorted(rows, key=lambda d: d["year"]):
        if props.get("p_down_w") is None or props.get("p_net_w") is None:
            raise ValueError(f"Missing TOA radiation values for year {props.get('year')}")
        yr_val = float(props["year"])
        sw_down = float(props["p_down_w"]) / ao_area_m2
        sw_net = float(props["p_net_w"]) / ao_area_m2
        sw_net_clr = float(props["p_net_clr_w"]) / ao_area_m2
        ice_frac = float(props["ice_area_m2"]) / ao_area_m2

        if sw_down <= 0.0:
            raise ValueError(f"Non-positive annual TOA incident solar flux in {yr_val}")

        # Annual effective (insolation-weighted) TOA planetary albedo = 1 - (annual F_net / annual F_down)
        alb_all = 1.0 - (sw_net / sw_down)
        alb_clr = 1.0 - (sw_net_clr / sw_down)

        years_list.append(yr_val)
        albedo_allsky_list.append(alb_all)
        albedo_clrsky_list.append(alb_clr)
        sw_down_list.append(sw_down)
        sw_net_list.append(sw_net)
        ice_frac_list.append(ice_frac)

    mean_sw_down = sum(sw_down_list) / len(sw_down_list)

    _, alb_1979, alb_2011 = _ols_trend(years_list, albedo_allsky_list)
    _, alb_clr_1979, alb_clr_2011 = _ols_trend(years_list, albedo_clrsky_list)
    _, swnet_1979, swnet_2011 = _ols_trend(years_list, sw_net_list)
    _, ice_1979, ice_2011 = _ols_trend(years_list, ice_frac_list)

    # Decline defined as positive reduction (1979 minus 2011) and signed change (2011 minus 1979)
    albedo_change_signed = alb_2011 - alb_1979
    albedo_decline = alb_1979 - alb_2011
    albedo_decline_pct_pts = albedo_decline * 100.0
    clearsky_albedo_decline = alb_clr_1979 - alb_clr_2011
    sea_ice_decline = ice_1979 - ice_2011

    # Resulting solar radiative heating increase over the Arctic Ocean (>60N) from planetary albedo decline
    arctic_ocean_heating_w_m2 = -mean_sw_down * albedo_change_signed
    arctic_net_sw_trend_w_m2 = swnet_2011 - swnet_1979

    # Area-weighted radiative heating increases at 60-90N polar cap, Northern Hemisphere, and global scales
    ao_to_cap_ratio = ao_area_m2 / cap_area_m2
    ao_to_nh_ratio = ao_area_m2 / nh_area_m2
    ao_to_global_ratio = ao_area_m2 / global_area_m2

    arctic_cap_heating_w_m2 = arctic_ocean_heating_w_m2 * ao_to_cap_ratio
    nh_heating_w_m2 = arctic_ocean_heating_w_m2 * ao_to_nh_ratio
    global_heating_w_m2 = arctic_ocean_heating_w_m2 * ao_to_global_ratio

    # Construct interactive visualization map of June solstice sea-ice / ocean mask over >60N
    m = geemap.Map(center=[75.0, 0.0], zoom=3)
    solstice_diff = (
        ee.Image("ECMWF/ERA5/HOURLY/20110615T12")
        .select("sea_ice_cover")
        .subtract(ee.Image("ECMWF/ERA5/HOURLY/19790615T12").select("sea_ice_cover"))
        .updateMask(ocean_mask)
        .clip(arctic_cap)
    )
    m.addLayer(
        solstice_diff,
        {"min": -0.5, "max": 0.2, "palette": ["b2182b", "f4a582", "f7f7f7", "92c5de", "2166ac"]},
        "Arctic Ocean June Sea-Ice Change (2011 minus 1979)",
    )

    results = [
        ("arctic_ocean_toa_albedo_1979", round(alb_1979, 4), "dimensionless"),
        ("arctic_ocean_toa_albedo_2011", round(alb_2011, 4), "dimensionless"),
        ("arctic_ocean_toa_albedo_decline_1979_2011", round(albedo_decline, 4), "dimensionless"),
        ("arctic_ocean_toa_albedo_decline_percentage_points", round(albedo_decline_pct_pts, 2), "percentage_points"),
        ("arctic_ocean_clearsky_toa_albedo_decline_1979_2011", round(clearsky_albedo_decline, 4), "dimensionless"),
        ("arctic_ocean_mean_toa_incident_solar_flux", round(mean_sw_down, 2), "W/m^2"),
        ("arctic_ocean_solar_radiative_heating_increase", round(arctic_ocean_heating_w_m2, 2), "W/m^2"),
        ("arctic_ocean_net_toa_solar_flux_trend_1979_2011", round(arctic_net_sw_trend_w_m2, 2), "W/m^2"),
        ("arctic_polar_cap_60_90N_solar_heating_increase", round(arctic_cap_heating_w_m2, 2), "W/m^2"),
        ("northern_hemisphere_solar_radiative_heating_increase", round(nh_heating_w_m2, 3), "W/m^2"),
        ("global_solar_radiative_heating_increase", round(global_heating_w_m2, 3), "W/m^2"),
        ("arctic_ocean_area_north_of_60N", round(ao_area_m2 / 1e12, 3), "10^6_km^2"),
        ("arctic_ocean_fraction_of_global_area", round(ao_to_global_ratio * 100.0, 3), "percentage"),
        ("arctic_ocean_sea_ice_cover_decline_1979_2011", round(sea_ice_decline, 4), "dimensionless"),
    ]
    result_xml = "\n".join(
        f"<RESULT>\n  <VARIABLE_NAME>{name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        for name, val, units in results
    )
    return result_xml, m
