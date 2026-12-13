"""GEE analysis for q4362: Spring 2020 solar irradiance extremes, diffuse fraction, and cloud vs aerosol contributions."""

import ee
import geemap


def gee_main(
    west_lon: float = -5.0,
    south_lat: float = 45.0,
    east_lon: float = 15.0,
    north_lat: float = 55.0,
    cabauw_lon: float = 4.926,
    cabauw_lat: float = 51.970,
) -> tuple[str, geemap.Map]:
    """Quantify Spring 2020 Western Europe and Cabauw irradiance extremes, diffuse fraction, and cloud vs aerosol drivers."""
    weur_aoi = ee.Geometry.Rectangle([west_lon, south_lat, east_lon, north_lat])
    cabauw_pt = ee.Geometry.Point([cabauw_lon, cabauw_lat])

    # MAM has 31 + 30 + 31 = 92 days = 7,948,800 seconds in every calendar year
    mam_seconds = 92.0 * 86400.0

    # 1. Long-term MAM historical series (1950-2020) from ERA5-Land Monthly Aggregated (11.1 km)
    era5_land_mam = (
        ee.ImageCollection("ECMWF/ERA5_LAND/MONTHLY_AGGR")
        .filterDate("1950-03-01", "2020-06-01")
        .filter(ee.Filter.calendarRange(3, 5, "month"))
        .select("surface_solar_radiation_downwards_sum")
    )

    years = ee.List.sequence(1950, 2020)

    def calc_annual_mam(yr):
        yr_num = ee.Number(yr).toInt()
        start = ee.Date.fromYMD(yr_num, 3, 1)
        end = ee.Date.fromYMD(yr_num, 6, 1)
        # Sum J/m^2 over March, April, May and convert to mean W/m^2
        mam_sum_j = era5_land_mam.filterDate(start, end).sum()
        mam_wm2 = mam_sum_j.divide(mam_seconds).rename("sw_wm2")
        cab_val = mam_wm2.reduceRegion(
            reducer=ee.Reducer.first(),
            geometry=cabauw_pt,
            scale=11132,
        ).get("sw_wm2")
        weur_val = mam_wm2.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=weur_aoi,
            scale=25000,
            maxPixels=1e9,
            bestEffort=True,
        ).get("sw_wm2")
        return ee.Feature(
            None,
            {
                "year": yr_num,
                "cabauw_wm2": cab_val,
                "weur_wm2": weur_val,
            },
        )

    annual_fc = ee.FeatureCollection(years.map(calc_annual_mam))

    # 2. Diffuse irradiance fraction from ERA5 Hourly (W/m^2) for full MAM 2020 vs 2010-2019 MAM climatology
    # To execute inside a single GEE computeValue call within restricted-mode memory & concurrency limits,
    # full 92-day hourly MAM 2020 (2,208 images) is paired with astronomically centered mid-month hourly
    # windows across all 10 baseline years 2010-2019 (Mar 15-17, Apr 14-17, May 15-17; 2,400 images),
    # while ERA5-Land Monthly Aggregated above provides exact full-month 1950-2020 and 2010-2019 totals.
    era5_bands = [
        "mean_surface_downward_short_wave_radiation_flux",
        "mean_surface_direct_short_wave_radiation_flux",
        "mean_surface_downward_short_wave_radiation_flux_clear_sky",
        "total_cloud_cover",
    ]
    era5_col = ee.ImageCollection("ECMWF/ERA5/HOURLY")
    era5_2020 = era5_col.filterDate("2020-03-01", "2020-06-01").select(era5_bands).mean()

    def build_centered_baseline_mean(col: ee.ImageCollection, bands: list[str]) -> ee.Image:
        mar_col = col.filterDate("2010-03-15", "2010-03-18").select(bands)
        apr_col = col.filterDate("2010-04-14", "2010-04-18").select(bands)
        may_col = col.filterDate("2010-05-15", "2010-05-18").select(bands)
        for y in range(2011, 2020):
            mar_col = mar_col.merge(col.filterDate(f"{y}-03-15", f"{y}-03-18").select(bands))
            apr_col = apr_col.merge(col.filterDate(f"{y}-04-14", f"{y}-04-18").select(bands))
            may_col = may_col.merge(col.filterDate(f"{y}-05-15", f"{y}-05-18").select(bands))
        return (
            mar_col.mean()
            .multiply(31.0 / 92.0)
            .add(apr_col.mean().multiply(30.0 / 92.0))
            .add(may_col.mean().multiply(31.0 / 92.0))
        )

    era5_2010_2019 = build_centered_baseline_mean(era5_col, era5_bands)

    # 3. Cloud vs Aerosol shortwave radiative decomposition from MERRA-2 M2T1NXRAD (W/m^2)
    merra_bands = [
        "SWGDN",
        "SWGDNCLR",
        "SWGNT",
        "SWGNTCLR",
        "SWGNTCLN",
        "SWGNTCLRCLN",
        "CLDTOT",
    ]
    merra_col = ee.ImageCollection("NASA/GSFC/MERRA/rad/2")
    merra_2020 = merra_col.filterDate("2020-03-01", "2020-06-01").select(merra_bands).mean()
    merra_2010_2019 = build_centered_baseline_mean(merra_col, merra_bands)

    # Single unified server-side getInfo() call to avoid restricted-mode concurrency 429s
    payload = ee.Dictionary(
        {
            "annual_years": annual_fc.aggregate_array("year"),
            "annual_cabauw": annual_fc.aggregate_array("cabauw_wm2"),
            "annual_weur": annual_fc.aggregate_array("weur_wm2"),
            "era5_2020_cab": era5_2020.reduceRegion(
                ee.Reducer.first(), cabauw_pt, scale=31000
            ),
            "era5_base_cab": era5_2010_2019.reduceRegion(
                ee.Reducer.first(), cabauw_pt, scale=31000
            ),
            "era5_2020_weur": era5_2020.reduceRegion(
                ee.Reducer.mean(), weur_aoi, scale=31000, maxPixels=1e9, tileScale=4
            ),
            "era5_base_weur": era5_2010_2019.reduceRegion(
                ee.Reducer.mean(), weur_aoi, scale=31000, maxPixels=1e9, tileScale=4
            ),
            "merra_2020_cab": merra_2020.reduceRegion(
                ee.Reducer.first(), cabauw_pt, scale=55000
            ),
            "merra_base_cab": merra_2010_2019.reduceRegion(
                ee.Reducer.first(), cabauw_pt, scale=55000
            ),
            "merra_2020_weur": merra_2020.reduceRegion(
                ee.Reducer.mean(), weur_aoi, scale=55000, maxPixels=1e9, tileScale=4
            ),
            "merra_base_weur": merra_2010_2019.reduceRegion(
                ee.Reducer.mean(), weur_aoi, scale=55000, maxPixels=1e9, tileScale=4
            ),
        }
    ).getInfo()

    yr_list = payload["annual_years"]
    cab_list = payload["annual_cabauw"]
    weur_list = payload["annual_weur"]
    if not yr_list or len(yr_list) < 70:
        raise ValueError("Incomplete ERA5-Land MAM time series returned.")

    cab_by_yr = {int(y): float(v) for y, v in zip(yr_list, cab_list) if v is not None}
    weur_by_yr = {int(y): float(v) for y, v in zip(yr_list, weur_list) if v is not None}

    cab_2020 = cab_by_yr[2020]
    weur_2020 = weur_by_yr[2020]

    prev_cab_yr = max((y for y in cab_by_yr if y < 2020), key=lambda y: cab_by_yr[y])
    prev_cab_max = cab_by_yr[prev_cab_yr]
    cab_exceed_wm2 = cab_2020 - prev_cab_max
    cab_exceed_pct = 100.0 * cab_exceed_wm2 / prev_cab_max
    cab_2020_total_mj_m2 = cab_2020 * mam_seconds / 1e6
    cab_exceed_mj_m2 = cab_exceed_wm2 * mam_seconds / 1e6

    prev_weur_yr = max((y for y in weur_by_yr if y < 2020), key=lambda y: weur_by_yr[y])
    prev_weur_max = weur_by_yr[prev_weur_yr]
    weur_exceed_wm2 = weur_2020 - prev_weur_max
    weur_exceed_pct = 100.0 * weur_exceed_wm2 / prev_weur_max

    # ERA5 Hourly diffuse fraction: (total - direct) / total
    e20_c = payload["era5_2020_cab"]
    eb_c = payload["era5_base_cab"]
    e20_w = payload["era5_2020_weur"]
    eb_w = payload["era5_base_weur"]

    g_tot_b = "mean_surface_downward_short_wave_radiation_flux"
    g_dir_b = "mean_surface_direct_short_wave_radiation_flux"
    g_clr_b = "mean_surface_downward_short_wave_radiation_flux_clear_sky"

    cab_df_2020 = (float(e20_c[g_tot_b]) - float(e20_c[g_dir_b])) / float(e20_c[g_tot_b])
    cab_df_base = (float(eb_c[g_tot_b]) - float(eb_c[g_dir_b])) / float(eb_c[g_tot_b])
    weur_df_2020 = (float(e20_w[g_tot_b]) - float(e20_w[g_dir_b])) / float(e20_w[g_tot_b])
    weur_df_base = (float(eb_w[g_tot_b]) - float(eb_w[g_dir_b])) / float(eb_w[g_tot_b])

    # ERA5 cloud vs clear-sky decomposition (2020 minus 2010-2019)
    era5_cab_tot_inc = float(e20_c[g_tot_b]) - float(eb_c[g_tot_b])
    era5_cab_clr_inc = float(e20_c[g_clr_b]) - float(eb_c[g_clr_b])
    era5_cab_cloud_inc = era5_cab_tot_inc - era5_cab_clr_inc

    era5_weur_tot_inc = float(e20_w[g_tot_b]) - float(eb_w[g_tot_b])
    era5_weur_clr_inc = float(e20_w[g_clr_b]) - float(eb_w[g_clr_b])
    era5_weur_cloud_inc = era5_weur_tot_inc - era5_weur_clr_inc

    # MERRA-2 explicit cloud vs aerosol decomposition (2020 minus 2010-2019)
    def decompose_merra(d20: dict, db: dict) -> dict[str, float]:
        tot_inc = float(d20["SWGDN"]) - float(db["SWGDN"])
        clr_inc = float(d20["SWGDNCLR"]) - float(db["SWGDNCLR"])
        cloud_inc = tot_inc - clr_inc
        # Effective co-albedo (1 - alpha) = SWGNT / SWGDN to convert net aerosol forcing to downward irradiance
        coalbedo_all = 0.5 * (
            float(d20["SWGNT"]) / float(d20["SWGDN"])
            + float(db["SWGNT"]) / float(db["SWGDN"])
        )
        coalbedo_clr = 0.5 * (
            float(d20["SWGNTCLR"]) / float(d20["SWGDNCLR"])
            + float(db["SWGNTCLR"]) / float(db["SWGDNCLR"])
        )
        aer_all_net_20 = float(d20["SWGNT"]) - float(d20["SWGNTCLN"])
        aer_all_net_b = float(db["SWGNT"]) - float(db["SWGNTCLN"])
        aer_all_inc = (aer_all_net_20 - aer_all_net_b) / coalbedo_all

        aer_clr_net_20 = float(d20["SWGNTCLR"]) - float(d20["SWGNTCLRCLN"])
        aer_clr_net_b = float(db["SWGNTCLR"]) - float(db["SWGNTCLRCLN"])
        aer_clr_inc = (aer_clr_net_20 - aer_clr_net_b) / coalbedo_clr
        cld_frac_diff_pct = (float(d20["CLDTOT"]) - float(db["CLDTOT"])) * 100.0
        return {
            "tot_inc": tot_inc,
            "cloud_inc": cloud_inc,
            "aer_all_inc": aer_all_inc,
            "aer_clr_inc": aer_clr_inc,
            "cld_frac_diff_pct": cld_frac_diff_pct,
        }

    m_weur = decompose_merra(payload["merra_2020_weur"], payload["merra_base_weur"])
    m_cab = decompose_merra(payload["merra_2020_cab"], payload["merra_base_cab"])

    results_list = [
        ("cabauw_spring2020_mean_irradiance", f"{cab_2020:.2f}", "W/m^2"),
        ("cabauw_spring2020_total_irradiation", f"{cab_2020_total_mj_m2:.2f}", "MJ/m^2"),
        ("cabauw_pre2020_max_irradiance_1950_2019", f"{prev_cab_max:.2f}", "W/m^2"),
        ("cabauw_exceedance_over_pre2020_max_wm2", f"{cab_exceed_wm2:.2f}", "W/m^2"),
        ("cabauw_exceedance_over_pre2020_max_mj_m2", f"{cab_exceed_mj_m2:.2f}", "MJ/m^2"),
        ("cabauw_exceedance_over_pre2020_max_pct", f"{cab_exceed_pct:.2f}", "percentage"),
        ("western_europe_spring2020_mean_irradiance", f"{weur_2020:.2f}", "W/m^2"),
        ("western_europe_pre2020_max_irradiance_1950_2019", f"{prev_weur_max:.2f}", "W/m^2"),
        ("western_europe_exceedance_over_pre2020_max_wm2", f"{weur_exceed_wm2:.2f}", "W/m^2"),
        ("western_europe_exceedance_over_pre2020_max_pct", f"{weur_exceed_pct:.2f}", "percentage"),
        ("cabauw_spring2020_diffuse_irradiance_fraction", f"{cab_df_2020:.4f}", "dimensionless"),
        ("cabauw_spring2020_diffuse_irradiance_percentage", f"{cab_df_2020 * 100.0:.2f}", "percentage"),
        ("cabauw_2010_2019_diffuse_irradiance_fraction", f"{cab_df_base:.4f}", "dimensionless"),
        ("western_europe_spring2020_diffuse_irradiance_fraction", f"{weur_df_2020:.4f}", "dimensionless"),
        ("era5_cabauw_total_irradiance_increase_vs_2010_2019", f"{era5_cab_tot_inc:.2f}", "W/m^2"),
        ("era5_cabauw_cloud_reduction_irradiance_increase", f"{era5_cab_cloud_inc:.2f}", "W/m^2"),
        ("era5_cabauw_clearsky_aerosol_wv_irradiance_increase", f"{era5_cab_clr_inc:.2f}", "W/m^2"),
        ("era5_western_europe_total_irradiance_increase_vs_2010_2019", f"{era5_weur_tot_inc:.2f}", "W/m^2"),
        ("era5_western_europe_cloud_reduction_irradiance_increase", f"{era5_weur_cloud_inc:.2f}", "W/m^2"),
        ("merra2_western_europe_cloud_reduction_irradiance_increase", f"{m_weur['cloud_inc']:.2f}", "W/m^2"),
        ("merra2_western_europe_aerosol_decrease_allsky_irradiance_increase", f"{m_weur['aer_all_inc']:.2f}", "W/m^2"),
        ("merra2_western_europe_aerosol_decrease_clearsky_irradiance_increase", f"{m_weur['aer_clr_inc']:.2f}", "W/m^2"),
        ("merra2_cabauw_cloud_reduction_irradiance_increase", f"{m_cab['cloud_inc']:.2f}", "W/m^2"),
        ("merra2_cabauw_aerosol_decrease_allsky_irradiance_increase", f"{m_cab['aer_all_inc']:.2f}", "W/m^2"),
        ("merra2_cabauw_aerosol_decrease_clearsky_irradiance_increase", f"{m_cab['aer_clr_inc']:.2f}", "W/m^2"),
    ]

    xml_blocks = [
        f"<RESULT>\n  <VARIABLE_NAME>{k}</VARIABLE_NAME>\n  <VALUE>{v}</VALUE>\n  <UNITS>{u}</UNITS>\n</RESULT>"
        for k, v, u in results_list
    ]
    result_xml = "\n".join(xml_blocks)

    m = geemap.Map()
    m.setCenter(5.0, 50.5, 5)
    mam_2020_wm2 = (
        era5_land_mam.filterDate("2020-03-01", "2020-06-01").sum().divide(mam_seconds)
    )
    mam_base_wm2 = (
        era5_land_mam.filterDate("2010-03-01", "2019-06-01")
        .sum()
        .divide(10.0 * mam_seconds)
    )
    sw_anom = mam_2020_wm2.subtract(mam_base_wm2).clip(weur_aoi)
    m.addLayer(
        sw_anom,
        {"min": -10, "max": 50, "palette": ["2c7bb6", "abd9e9", "ffffbf", "fdae61", "d7191c"]},
        "Spring 2020 Solar Irradiance Anomaly vs 2010-2019 (W/m^2)",
    )
    m.addLayer(cabauw_pt, {"color": "000000"}, "Cabauw BSRN Observatory (51.970N, 4.926E)")

    return result_xml, m
