"""Antarctic frazil/marginal sea ice contrast (18 Mar - 3 Jul 2017) and southward MIZ wave evolution (10 Jun 2017)."""

import math
import ee
import geemap


def gee_main(
    frazil_sic_min: float = 0.01,
    frazil_sic_max: float = 0.30,
    freezing_skin_k: float = 273.15,
) -> tuple[str, geemap.Map]:
    """Quantify frazil/marginal sea-ice vs open-water contrasts and 10 June 2017 southward MIZ wave evolution."""
    # Planar circumpolar Southern Ocean bounding box south of 55S
    aoi_south55 = ee.Geometry.Rectangle([-180.0, -78.0, 180.0, -55.0], "EPSG:4326", False)
    # Atlantic-Indian Southern Ocean MIZ sector (King Haakon VII / Lazarev / Weddell East, 55S-67S) for S1 SAR & storm transect
    aoi_s1_sector = ee.Geometry.Rectangle([-20.0, -67.0, 40.0, -55.0], "EPSG:4326", False)

    era5_bands = [
        "sea_ice_cover",
        "sea_surface_temperature",
        "skin_temperature",
        "temperature_2m",
        "u_component_of_wind_10m",
        "v_component_of_wind_10m",
        "mean_surface_sensible_heat_flux",
        "mean_surface_latent_heat_flux",
        "significant_height_of_combined_wind_waves_and_swell",
        "significant_height_of_wind_waves",
        "significant_height_of_total_swell",
        "mean_wave_period",
        "peak_wave_period",
        "wave_spectral_directional_width",
    ]

    # 1. Autumn-winter ice advance period: 18 March to 3 July 2017 (inclusive -> end 2017-07-04)
    # Sample daily 12:00 UTC synoptic fields across the 108-day campaign window
    era5_period = (
        ee.ImageCollection("ECMWF/ERA5/HOURLY")
        .filterDate("2017-03-18", "2017-07-04")
        .filter(ee.Filter.calendarRange(12, 12, "hour"))
        .select(era5_bands)
    )
    if era5_period.size().getInfo() == 0:
        raise ValueError("Empty ERA5 Hourly collection for 2017-03-18 to 2017-07-04")

    def prep_synoptic(img: ee.Image) -> ee.Image:
        ocean_mask = img.select("sea_surface_temperature").mask()
        sic = img.select("sea_ice_cover")
        skin_c = img.select("skin_temperature").subtract(273.15).rename("skin_c")
        t2m_c = img.select("temperature_2m").subtract(273.15).rename("t2m_c")
        sst_c = img.select("sea_surface_temperature").subtract(273.15).rename("sst_c")
        wspd = img.select("u_component_of_wind_10m").hypot(
            img.select("v_component_of_wind_10m")
        ).rename("wspd_10m")
        # ECMWF downward fluxes are positive; negate so positive = upward ocean-to-air turbulent heat loss (W/m^2)
        upward_turb_flux = (
            img.select("mean_surface_sensible_heat_flux")
            .add(img.select("mean_surface_latent_heat_flux"))
            .multiply(-1.0)
            .rename("upward_turb_flux")
        )
        swh = img.select("significant_height_of_combined_wind_waves_and_swell").rename("swh")
        mwp = img.select("mean_wave_period").rename("mwp")

        open_mask = ocean_mask.And(sic.lt(frazil_sic_min))
        frazil_mask = (
            ocean_mask.And(sic.gte(frazil_sic_min))
            .And(sic.lte(frazil_sic_max))
            .And(img.select("skin_temperature").lte(freezing_skin_k))
        )
        pack_mask = ocean_mask.And(sic.gt(0.80))

        base = ee.Image.cat([skin_c, t2m_c, sst_c, wspd, upward_turb_flux, swh, mwp])
        open_img = base.updateMask(open_mask).regexpRename("^(.*)$", "ow_$1")
        frazil_img = base.updateMask(frazil_mask).regexpRename("^(.*)$", "fz_$1")
        pack_skin = skin_c.updateMask(pack_mask).rename("pk_skin_c")
        pack_flux = upward_turb_flux.updateMask(pack_mask).rename("pk_upward_turb_flux")
        return ee.Image.cat([open_img, frazil_img, pack_skin, pack_flux])

    period_mean = era5_period.map(prep_synoptic).mean()
    period_stats = period_mean.reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=aoi_south55,
        scale=27830,
        maxPixels=1e10,
        bestEffort=True,
    ).getInfo()

    if period_stats.get("ow_skin_c") is None or period_stats.get("fz_skin_c") is None:
        raise ValueError(f"Missing open-water or frazil-regime stats: {period_stats}")

    # 2. Sentinel-1 C-band EW HH SAR contrast (18 March - 3 July 2017) paired with June-mean SIC regimes
    s1_col = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(aoi_s1_sector)
        .filterDate("2017-03-18", "2017-07-04")
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "HH"))
        .select(["HH", "angle"])
    )
    s1_count = s1_col.size().getInfo()
    if s1_count == 0:
        raise ValueError("No Sentinel-1 HH scenes found in Southern Ocean MIZ sector")

    # Mask extreme near/far range incidence edge artifacts
    def clean_s1(img: ee.Image) -> ee.Image:
        ang = img.select("angle")
        return img.select("HH").updateMask(ang.gt(20.0).And(ang.lt(46.0)))

    s1_mean_hh = s1_col.map(clean_s1).mean()
    sic_period_mean = era5_period.select("sea_ice_cover").mean()
    ocean_period_mask = era5_period.select("sea_surface_temperature").mean().mask()

    s1_ow_mask = ocean_period_mask.And(sic_period_mean.lt(frazil_sic_min))
    s1_fz_mask = ocean_period_mask.And(sic_period_mean.gte(frazil_sic_min)).And(
        sic_period_mean.lte(frazil_sic_max)
    )
    s1_contrast_img = ee.Image.cat(
        [
            s1_mean_hh.updateMask(s1_ow_mask).rename("s1_hh_ow"),
            s1_mean_hh.updateMask(s1_fz_mask).rename("s1_hh_fz"),
        ]
    )
    s1_stats = s1_contrast_img.reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=aoi_s1_sector,
        scale=1000,
        maxPixels=1e10,
        bestEffort=True,
    ).getInfo()
    if s1_stats.get("s1_hh_ow") is None or s1_stats.get("s1_hh_fz") is None:
        raise ValueError(f"Missing S1 HH backscatter stats: {s1_stats}")

    # 3. 10 June 2017 (full 24-hour UTC composite): Southward wave evolution across the Antarctic MIZ
    era5_jun10 = (
        ee.ImageCollection("ECMWF/ERA5/HOURLY")
        .filterDate("2017-06-10", "2017-06-11")
        .select(era5_bands)
    )
    if era5_jun10.size().getInfo() == 0:
        raise ValueError("Empty ERA5 Hourly collection on 2017-06-10")

    jun10_mean = era5_jun10.mean()
    jun10_ocean = jun10_mean.select("sea_surface_temperature").mask()
    jun10_sic = jun10_mean.select("sea_ice_cover").updateMask(jun10_ocean)
    jun10_swh = jun10_mean.select("significant_height_of_combined_wind_waves_and_swell")
    jun10_ww = jun10_mean.select("significant_height_of_wind_waves")
    jun10_sw = jun10_mean.select("significant_height_of_total_swell")
    jun10_mwp = jun10_mean.select("mean_wave_period")
    jun10_pwp = jun10_mean.select("peak_wave_period")
    jun10_spr_deg = jun10_mean.select("wave_spectral_directional_width").multiply(180.0 / math.pi)
    # Swell energy dominance fraction = H_swell^2 / H_total^2
    jun10_swell_frac = jun10_sw.pow(2).divide(jun10_swh.pow(2)).rename("swell_energy_frac")

    wave_stack = ee.Image.cat(
        [
            jun10_sic.rename("sic"),
            jun10_swh.rename("swh"),
            jun10_ww.rename("swh_wind"),
            jun10_sw.rename("swh_swell"),
            jun10_mwp.rename("mwp"),
            jun10_pwp.rename("pwp"),
            jun10_spr_deg.rename("dir_spread_deg"),
            jun10_swell_frac,
        ]
    )

    # Meridional bands from open Southern Ocean (55-58S) southward across the ice edge & MIZ (58-61S, 61-64S, 64-67S)
    lat_bands = [
        ("55_58s", -58.0, -55.0),
        ("58_61s", -61.0, -58.0),
        ("61_64s", -64.0, -61.0),
        ("64_67s", -67.0, -64.0),
    ]
    meridional_stats = {}
    for label, lat_s, lat_n in lat_bands:
        band_geom = ee.Geometry.Rectangle([-180.0, lat_s, 180.0, lat_n], "EPSG:4326", False)
        st = wave_stack.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=band_geom,
            scale=27830,
            maxPixels=1e10,
            bestEffort=True,
        ).getInfo()
        meridional_stats[label] = st

    # Also compare ice-edge open ocean (59-64S, SIC < 0.01) vs resolved outer MIZ (0.01 <= SIC <= 0.30) on 10 June 2017
    miz_belt_geom = ee.Geometry.Rectangle([-180.0, -66.0, 180.0, -58.0], "EPSG:4326", False)
    jun10_edge_ow = wave_stack.updateMask(jun10_sic.lt(0.01)).reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=miz_belt_geom,
        scale=27830,
        maxPixels=1e10,
        bestEffort=True,
    ).getInfo()
    jun10_outer_miz = wave_stack.updateMask(
        jun10_sic.gte(0.01).And(jun10_sic.lte(0.30))
    ).reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=miz_belt_geom,
        scale=27830,
        maxPixels=1e10,
        bestEffort=True,
    ).getInfo()

    if jun10_edge_ow.get("swh") is None or jun10_outer_miz.get("swh") is None:
        raise ValueError("Missing 10 June 2017 ice-edge or outer-MIZ wave statistics")

    # Derived contrasts
    skin_diff_c = period_stats["fz_skin_c"] - period_stats["ow_skin_c"]
    t2m_diff_c = period_stats["fz_t2m_c"] - period_stats["ow_t2m_c"]
    flux_diff_wm2 = period_stats["fz_upward_turb_flux"] - period_stats["ow_upward_turb_flux"]
    swh_diff_period_m = period_stats["fz_swh"] - period_stats["ow_swh"]
    s1_hh_diff_db = s1_stats["s1_hh_fz"] - s1_stats["s1_hh_ow"]

    swh_55_58 = meridional_stats["55_58s"]["swh"]
    swh_64_67 = meridional_stats["64_67s"]["swh"]
    swh_atten_pct_55_to_67 = ((swh_64_67 - swh_55_58) / swh_55_58) * 100.0
    mwp_shift_55_to_67 = meridional_stats["64_67s"]["mwp"] - meridional_stats["55_58s"]["mwp"]

    jun10_miz_swh_atten_pct = (
        (jun10_outer_miz["swh"] - jun10_edge_ow["swh"]) / jun10_edge_ow["swh"]
    ) * 100.0
    jun10_miz_mwp_shift_s = jun10_outer_miz["mwp"] - jun10_edge_ow["mwp"]

    outputs = [
        ("open_water_skin_temp_mar18_jul03_2017", round(period_stats["ow_skin_c"], 3), "degC"),
        ("frazil_miz_skin_temp_mar18_jul03_2017", round(period_stats["fz_skin_c"], 3), "degC"),
        ("frazil_minus_open_water_skin_temp", round(skin_diff_c, 3), "degC"),
        ("open_water_air_temp_2m_mar18_jul03_2017", round(period_stats["ow_t2m_c"], 3), "degC"),
        ("frazil_miz_air_temp_2m_mar18_jul03_2017", round(period_stats["fz_t2m_c"], 3), "degC"),
        ("frazil_minus_open_water_air_temp_2m", round(t2m_diff_c, 3), "degC"),
        ("open_water_upward_turbulent_heat_flux", round(period_stats["ow_upward_turb_flux"], 2), "W/m^2"),
        ("frazil_miz_upward_turbulent_heat_flux", round(period_stats["fz_upward_turb_flux"], 2), "W/m^2"),
        ("pack_ice_upward_turbulent_heat_flux", round(period_stats["pk_upward_turb_flux"], 2), "W/m^2"),
        ("frazil_minus_open_water_turbulent_heat_flux", round(flux_diff_wm2, 2), "W/m^2"),
        ("open_water_swh_mar18_jul03_2017", round(period_stats["ow_swh"], 3), "m"),
        ("frazil_miz_swh_mar18_jul03_2017", round(period_stats["fz_swh"], 3), "m"),
        ("frazil_minus_open_water_swh_mar18_jul03_2017", round(swh_diff_period_m, 3), "m"),
        ("s1_sar_hh_open_water_mar18_jul03_2017", round(s1_stats["s1_hh_ow"], 3), "dB"),
        ("s1_sar_hh_frazil_miz_mar18_jul03_2017", round(s1_stats["s1_hh_fz"], 3), "dB"),
        ("s1_sar_hh_frazil_minus_open_water", round(s1_hh_diff_db, 3), "dB"),
        ("jun10_2017_swh_55_to_58s", round(meridional_stats["55_58s"]["swh"], 3), "m"),
        ("jun10_2017_swh_58_to_61s", round(meridional_stats["58_61s"]["swh"], 3), "m"),
        ("jun10_2017_swh_61_to_64s", round(meridional_stats["61_64s"]["swh"], 3), "m"),
        ("jun10_2017_swh_64_to_67s", round(meridional_stats["64_67s"]["swh"], 3), "m"),
        ("jun10_2017_swh_southward_change_55_to_67s", round(swh_atten_pct_55_to_67, 2), "percentage"),
        ("jun10_2017_mean_wave_period_55_to_58s", round(meridional_stats["55_58s"]["mwp"], 3), "s"),
        ("jun10_2017_mean_wave_period_64_to_67s", round(meridional_stats["64_67s"]["mwp"], 3), "s"),
        ("jun10_2017_mean_wave_period_southward_shift", round(mwp_shift_55_to_67, 3), "s"),
        ("jun10_2017_swell_energy_fraction_55_to_58s", round(meridional_stats["55_58s"]["swell_energy_frac"], 4), "dimensionless"),
        ("jun10_2017_swell_energy_fraction_64_to_67s", round(meridional_stats["64_67s"]["swell_energy_frac"], 4), "dimensionless"),
        ("jun10_2017_directional_spread_55_to_58s", round(meridional_stats["55_58s"]["dir_spread_deg"], 2), "deg"),
        ("jun10_2017_directional_spread_64_to_67s", round(meridional_stats["64_67s"]["dir_spread_deg"], 2), "deg"),
        ("jun10_2017_ice_edge_open_water_swh", round(jun10_edge_ow["swh"], 3), "m"),
        ("jun10_2017_outer_miz_swh", round(jun10_outer_miz["swh"], 3), "m"),
        ("jun10_2017_outer_miz_vs_open_water_swh_change", round(jun10_miz_swh_atten_pct, 2), "percentage"),
        ("jun10_2017_outer_miz_vs_open_water_period_shift", round(jun10_miz_mwp_shift_s, 3), "s"),
    ]

    xml_blocks = []
    for var_name, val, units in outputs:
        xml_blocks.append(
            f"<RESULT>\n  <VARIABLE_NAME>{var_name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        )
    result_xml = "\n".join(xml_blocks)

    m = geemap.Map()
    m.setCenter(10.0, -61.0, 3)
    m.addLayer(
        jun10_sic,
        {"min": 0.0, "max": 1.0, "palette": ["081d58", "225ea8", "41b6c4", "c7e9b4", "ffffd9"]},
        "ERA5 Sea Ice Cover (10 June 2017)",
    )
    m.addLayer(
        jun10_swh,
        {"min": 0.5, "max": 7.0, "palette": ["2c7bb6", "abd9e9", "ffffbf", "fdae61", "d7191c"]},
        "ERA5 Significant Wave Height m (10 June 2017)",
    )
    m.addLayer(
        s1_mean_hh,
        {"min": -25.0, "max": -5.0, "palette": ["000000", "555555", "aaaaaa", "ffffff"]},
        "Sentinel-1 Mean HH Backscatter dB (Mar-Jul 2017)",
    )

    return result_xml, m
