"""GEE permafrost terrain, active-layer hydro-thermal, and SAR freeze-thaw analysis for Tanggula Mountains (2017-2020)."""

from __future__ import annotations

import ee
import geemap


def gee_main(
    start_date: str = "2017-01-01",
    end_date: str = "2021-01-01",
    scale_m: int = 2000,
) -> tuple[str, geemap.Map]:
    """Analyze observable EO permafrost metrics across the ~400 km x 230 km Fenghuoshan-Amdo region."""
    # ~400 km (NNE-SSW along QTEC from Fenghuoshan ~34.8N,93.1E to Amdo ~32.1N,91.5E) x ~230 km swath
    tanggula_roi = ee.Geometry.Polygon(
        [
            [
                [90.55, 32.35],
                [92.75, 31.65],
                [94.25, 34.65],
                [92.05, 35.35],
                [90.55, 32.35],
            ]
        ]
    )

    # 1. Topography & geomorphology from NASADEM (elevation in m, slope in deg, water mask)
    nasadem = ee.Image("NASA/NASADEM_HGT/001")
    elev = nasadem.select("elevation")
    swb = nasadem.select("swb")
    slope = ee.Terrain.slope(elev)
    land_mask = swb.eq(0).And(elev.gt(4300)).And(elev.lt(5600))

    # 2. ERA5-Land monthly soil temperature (K -> degC) & volumetric water content (m^3/m^3), 2017-2020
    era5_col = ee.ImageCollection("ECMWF/ERA5_LAND/MONTHLY_AGGR").filterDate(
        start_date, end_date
    )

    # Mean annual ground surface temperature (layer 1: 0-7 cm, layer 3: 28-100 cm, layer 4: 100-289 cm)
    st1_mean_c = era5_col.select("soil_temperature_level_1").mean().subtract(273.15)
    st4_mean_c = era5_col.select("soil_temperature_level_4").mean().subtract(273.15)

    # Summer thaw (Jul-Sep) vs Winter freeze (Jan-Mar) soil temp & moisture
    summer_era = era5_col.filter(ee.Filter.calendarRange(7, 9, "month")).mean()
    winter_era = era5_col.filter(ee.Filter.calendarRange(1, 3, "month")).mean()

    seasonal_st1_amp_c = (
        summer_era.select("soil_temperature_level_1")
        .subtract(winter_era.select("soil_temperature_level_1"))
        .rename("st1_amp_c")
    )

    # Physical Stefan/pore-ice 9% volume expansion seasonal vertical oscillation proxy (mm) across top 2.0 m active layer:
    # Layer thicknesses: L1=70 mm, L2=210 mm, L3=720 mm, L4_active~1000 mm; thawed water fraction * 0.09 phase expansion
    vwc_summer = (
        summer_era.select("volumetric_soil_water_layer_1")
        .multiply(70.0)
        .add(summer_era.select("volumetric_soil_water_layer_2").multiply(210.0))
        .add(summer_era.select("volumetric_soil_water_layer_3").multiply(720.0))
        .add(summer_era.select("volumetric_soil_water_layer_4").multiply(800.0))
    )
    seasonal_frost_heave_proxy_mm = vwc_summer.multiply(0.09).rename(
        "seasonal_heave_mm"
    )

    # 3. Sentinel-1 C-band SAR GRD (2017-2020, consistent ascending pass): summer thaw (Aug) minus winter freeze (Jan) VV dielectric contrast
    s1_col = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(tanggula_roi)
        .filterDate(start_date, end_date)
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.eq("orbitProperties_pass", "ASCENDING"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .select("VV")
    )
    s1_summer = s1_col.filter(ee.Filter.calendarRange(8, 8, "month")).mean()
    s1_winter = s1_col.filter(ee.Filter.calendarRange(1, 1, "month")).mean()
    s1_thaw_freeze_db = s1_summer.subtract(s1_winter).rename("s1_diff_db")

    # Terrain-hydro-thermal susceptibility zoning over permafrost domain:
    # Moderate thaw-susceptible terrain: gentle basin/valley slopes (<6 deg) with warm permafrost & high SAR thaw contrast (>1.5 dB)
    # Severe thaw-susceptible hotspots: flat ice-rich thermokarst basins (<2.5 deg) with strong SAR dielectric contrast (>2.8 dB)
    # Piedmont alluvial-fan zones: mountain-front slopes (2.5-7.5 deg) at 4650-5000 m elevation
    permafrost_mask = land_mask.And(st4_mean_c.lt(1.5))
    mod_suscept = (
        slope.lt(6.0)
        .And(s1_thaw_freeze_db.gt(1.5))
        .And(s1_thaw_freeze_db.lte(2.8))
        .rename("mod_frac")
    )
    sev_suscept = (
        slope.lt(2.5).And(s1_thaw_freeze_db.gt(2.8)).rename("sev_frac")
    )
    alluvial_fan_zone = (
        slope.gte(2.5)
        .And(slope.lte(7.5))
        .And(elev.gte(4650))
        .And(elev.lte(5000))
        .rename("fan_frac")
    )

    # 2017 vs 2020 soil temperature warming rate (degC/yr) in upper permafrost (level 3: 28-100 cm)
    st3_2017 = (
        era5_col.filterDate("2017-01-01", "2018-01-01")
        .select("soil_temperature_level_3")
        .mean()
    )
    st3_2020 = (
        era5_col.filterDate("2020-01-01", "2021-01-01")
        .select("soil_temperature_level_3")
        .mean()
    )
    st3_warming_rate = st3_2020.subtract(st3_2017).divide(3.0).rename("st3_rate_c_yr")

    stack = (
        ee.Image.cat(
            [
                elev.rename("elev_m"),
                slope.rename("slope_deg"),
                st1_mean_c.rename("st1_c"),
                seasonal_st1_amp_c,
                seasonal_frost_heave_proxy_mm,
                s1_thaw_freeze_db,
                mod_suscept,
                sev_suscept,
                alluvial_fan_zone,
                st3_warming_rate,
            ]
        )
        .updateMask(permafrost_mask)
    )

    stats = stack.reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=tanggula_roi,
        crs="EPSG:32646",
        scale=scale_m,
        maxPixels=1e8,
        bestEffort=True,
    )

    roi_area_km2 = tanggula_roi.area(100).divide(1e6)

    bundle = ee.Dictionary(
        {
            "stats": stats,
            "s1_scenes": s1_col.size(),
            "roi_area_km2": roi_area_km2,
        }
    ).getInfo()

    st = bundle.get("stats", {})
    if st.get("elev_m") is None or st.get("s1_diff_db") is None:
        raise ValueError("Empty reduction over Tanggula Mountain permafrost ROI.")

    area_km2 = float(bundle["roi_area_km2"])
    s1_count = int(bundle["s1_scenes"])
    mean_elev_m = float(st["elev_m"])
    mean_st1_c = float(st["st1_c"])
    st1_amp_c = float(st["st1_amp_c"])
    heave_proxy_mm = float(st["seasonal_heave_mm"])
    s1_diff_db = float(st["s1_diff_db"])
    mod_pct = float(st["mod_frac"]) * 100.0
    sev_pct = float(st["sev_frac"]) * 100.0
    fan_pct = float(st["fan_frac"]) * 100.0
    st3_rate = float(st["st3_rate_c_yr"])

    m = geemap.Map(center=[33.5, 92.4], zoom=7)
    m.addLayer(
        s1_thaw_freeze_db.clip(tanggula_roi),
        {"min": -1.0, "max": 4.5, "palette": ["2c7bb6", "abd9e9", "ffffbf", "fdae61", "d7191c"]},
        "S1 Summer-Winter Freeze-Thaw Backscatter Contrast (dB)",
    )

    result_xml = "\n".join(
        [
            f"<RESULT><VARIABLE_NAME>study_corridor_area</VARIABLE_NAME><VALUE>{area_km2:.1f}</VALUE><UNITS>km^2</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>sentinel1_iw_scene_count_2017_2020</VARIABLE_NAME><VALUE>{s1_count}</VALUE><UNITS>scenes</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>mean_permafrost_corridor_elevation</VARIABLE_NAME><VALUE>{mean_elev_m:.1f}</VALUE><UNITS>m</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>mean_ground_surface_temperature_2017_2020</VARIABLE_NAME><VALUE>{mean_st1_c:.2f}</VALUE><UNITS>degC</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>subsurface_soil_warming_rate_2017_2020</VARIABLE_NAME><VALUE>{st3_rate:.3f}</VALUE><UNITS>degC/yr</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>seasonal_ground_temperature_amplitude</VARIABLE_NAME><VALUE>{st1_amp_c:.2f}</VALUE><UNITS>degC</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>pore_ice_seasonal_deformation_proxy</VARIABLE_NAME><VALUE>{heave_proxy_mm:.1f}</VALUE><UNITS>mm</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>sar_thaw_minus_freeze_backscatter_contrast</VARIABLE_NAME><VALUE>{s1_diff_db:.2f}</VALUE><UNITS>dB</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>moderate_thaw_susceptible_basin_proportion</VARIABLE_NAME><VALUE>{mod_pct:.2f}</VALUE><UNITS>percentage</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>severe_thaw_susceptible_hotspot_proportion</VARIABLE_NAME><VALUE>{sev_pct:.2f}</VALUE><UNITS>percentage</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>piedmont_alluvial_fan_zone_proportion</VARIABLE_NAME><VALUE>{fan_pct:.2f}</VALUE><UNITS>percentage</UNITS></RESULT>",
        ]
    )
    return result_xml, m
