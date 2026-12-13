import math
import ee
import geemap


def _pearson_r(x: list[float], y: list[float]) -> float:
    n = len(x)
    if n < 2:
        raise ValueError("Need at least 2 observations for correlation.")
    mx = sum(x) / n
    my = sum(y) / n
    cov = sum((xi - mx) * (yi - my) for xi, yi in zip(x, y))
    vx = sum((xi - mx) ** 2 for xi in x)
    vy = sum((yi - my) ** 2 for yi in y)
    if vx <= 0 or vy <= 0:
        return 0.0
    return cov / math.sqrt(vx * vy)


def _std(x: list[float]) -> float:
    n = len(x)
    if n < 2:
        raise ValueError("Need at least 2 observations for standard deviation.")
    mx = sum(x) / n
    return math.sqrt(sum((xi - mx) ** 2 for xi in x) / (n - 1))


def gee_main(
    overpass_hour_utc: int = 17,
    vapor_scale_height_m: float = 2000.0,
) -> tuple[str, geemap.Map]:
    """Quantify Corvara landslide EO geometry and compare tropospheric delay corrections (Jul 22 - Nov 1, 2017)."""
    # Corvara landslide AOI in Alta Badia, South Tyrol, Italian Alps
    corvara_aoi = ee.Geometry.Rectangle([11.872, 46.536, 11.912, 46.552])
    corvara_pt = ee.Geometry.Point([11.892, 46.544])

    start_date = "2017-07-22"
    end_date = "2017-11-02"  # exclusive upper bound covering through Nov 1, 2017

    # 1. Copernicus 30m DEM projected to UTM Zone 32N (EPSG:32632)
    dem_col = ee.ImageCollection("COPERNICUS/DEM/GLO30_2024_1").filterBounds(corvara_aoi)
    if dem_col.size().getInfo() == 0:
        raise ValueError("No Copernicus DEM data found over Corvara landslide.")
    dem = dem_col.select("DEM").mosaic().setDefaultProjection("EPSG:32632", None, 30)
    slope = ee.Terrain.slope(dem).rename("slope")

    topo_stats = ee.Image.cat([dem.rename("elev"), slope]).reduceRegion(
        reducer=ee.Reducer.mean().combine(ee.Reducer.minMax(), sharedInputs=True),
        geometry=corvara_aoi,
        crs="EPSG:32632",
        scale=30,
        maxPixels=1e9,
        bestEffort=True,
    ).getInfo()

    if topo_stats.get("elev_min") is None or topo_stats.get("elev_max") is None:
        raise ValueError("Failed to compute elevation relief at Corvara landslide.")

    elev_min_m = float(topo_stats["elev_min"])
    elev_max_m = float(topo_stats["elev_max"])
    elev_mean_m = float(topo_stats["elev_mean"])
    relief_m = elev_max_m - elev_min_m
    mean_slope_deg = float(topo_stats["slope_mean"])

    # 2. Sentinel-1 C-band IW GRD acquisitions (Jul 22 - Nov 1, 2017)
    s1_col = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(corvara_aoi)
        .filterDate(start_date, end_date)
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
    )
    s1_count = int(s1_col.size().getInfo())
    if s1_count == 0:
        raise ValueError("No Sentinel-1 IW scenes found over Corvara for Jul 22 - Nov 1, 2017.")

    s1_asc_count = int(s1_col.filter(ee.Filter.eq("orbitProperties_pass", "ASCENDING")).size().getInfo())
    s1_desc_count = int(s1_col.filter(ee.Filter.eq("orbitProperties_pass", "DESCENDING")).size().getInfo())

    s1_geom_stats = ee.Image.cat([
        s1_col.select("angle").mean().rename("inc_angle"),
        s1_col.select("VV").reduce(ee.Reducer.stdDev()).rename("vv_std_db"),
    ]).reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=corvara_aoi,
        crs="EPSG:32632",
        scale=20,
        maxPixels=1e9,
        bestEffort=True,
    ).getInfo()

    inc_angle_deg = float(s1_geom_stats["inc_angle"])
    vv_std_db = float(s1_geom_stats["vv_std_db"])
    cos_inc = math.cos(math.radians(inc_angle_deg))

    # 3. Hourly ERA5 (TCWV + pressure + T2m) and ERA5-Land (9km surface P, T2m, Td2m) at S1 overpass hour
    era5_col = (
        ee.ImageCollection("ECMWF/ERA5/HOURLY")
        .filterBounds(corvara_pt)
        .filterDate(start_date, end_date)
        .filter(ee.Filter.calendarRange(overpass_hour_utc, overpass_hour_utc, "hour"))
        .select(["surface_pressure", "temperature_2m", "total_column_water_vapour"])
    )
    era5_land_col = (
        ee.ImageCollection("ECMWF/ERA5_LAND/HOURLY")
        .filterBounds(corvara_pt)
        .filterDate(start_date, end_date)
        .filter(ee.Filter.calendarRange(overpass_hour_utc, overpass_hour_utc, "hour"))
        .select(["surface_pressure", "temperature_2m", "dewpoint_temperature_2m"])
    )

    era5_rows = era5_col.getRegion(corvara_pt, 9000).getInfo()
    era5l_rows = era5_land_col.getRegion(corvara_pt, 9000).getInfo()

    if len(era5_rows) < 10 or len(era5l_rows) < 10:
        raise ValueError("Insufficient ERA5 / ERA5-Land hourly records retrieved over Corvara.")

    e5_hdr = era5_rows[0]
    e5_idx = {k: i for i, k in enumerate(e5_hdr)}
    e5_by_time = {
        r[e5_idx["time"]]: (
            float(r[e5_idx["surface_pressure"]]),
            float(r[e5_idx["temperature_2m"]]),
            float(r[e5_idx["total_column_water_vapour"]]),
        )
        for r in era5_rows[1:]
        if r[e5_idx["surface_pressure"]] is not None and r[e5_idx["total_column_water_vapour"]] is not None
    }

    el_hdr = era5l_rows[0]
    el_idx = {k: i for i, k in enumerate(el_hdr)}
    el_by_time = {
        r[el_idx["time"]]: (
            float(r[el_idx["surface_pressure"]]),
            float(r[el_idx["temperature_2m"]]),
            float(r[el_idx["dewpoint_temperature_2m"]]),
        )
        for r in era5l_rows[1:]
        if r[el_idx["surface_pressure"]] is not None and r[el_idx["dewpoint_temperature_2m"]] is not None
    }

    common_times = sorted(set(e5_by_time.keys()) & set(el_by_time.keys()))
    if len(common_times) < 10:
        raise ValueError("Fewer than 10 matched timestamps between ERA5 and ERA5-Land.")

    lat_rad = math.radians(46.544)
    h_km = elev_mean_m / 1000.0
    saast_grav = 1.0 - 0.00266 * math.cos(2.0 * lat_rad) - 0.00028 * h_km

    # Differential scaling factors across Corvara toe-to-crown relief (delta_h = relief_m)
    hydro_diff_frac = 1.0 - math.exp(-relief_m / 8400.0)
    wet_diff_frac = 1.0 - math.exp(-relief_m / vapor_scale_height_m)

    los_total_era5_mm = []
    los_hydro_only_mm = []
    los_wet_tcwv_mm = []
    los_surf_meteo_mm = []
    diff_los_total_mm = []
    diff_los_surf_mm = []
    diff_los_hydro_mm = []

    for t in common_times:
        p_pa, t2m_k, tcwv_kgm2 = e5_by_time[t]
        pl_pa, tl_k, td_k = el_by_time[t]

        # Model 1: Vertically integrated ERA5 Saastamoinen ZHD + Bevis TCWV ZWD (mm)
        p_hpa = p_pa / 100.0
        zhd_mm = 2.2768 * p_hpa / saast_grav
        tm_k = 70.2 + 0.72 * t2m_k
        # Bevis et al. (1992): ZWD/PWV = 1e-6 * rho_w * R_v * (k3 / Tm + k2') ~ 6.3-6.5 mm per kg/m^2
        # With R_v = 4.615e-3 hPa*m^3/(g*K), rho_w = 1e6 g/m^3 -> 1e-6 * 1e6 * 4.615e-3 * (...) = 4.615e-3 * (...)
        zwd_per_pwv = 4.615e-3 * (3.739e5 / tm_k + 22.1)
        zwd_tcwv_mm = tcwv_kgm2 * zwd_per_pwv

        # Model 2: Surface-meteorology Askne & Nordius (1987) / Saastamoinen delay from ERA5-Land (9km P, T, Td)
        # Using alpine moisture lapse parameter lambda_w = 3.0 (Askne & Nordius: ZWD = 1e-6*(k2'+k3/Tm)*Rd*e / ((lambda+1)*g))
        pl_hpa = pl_pa / 100.0
        zhd_l_mm = 2.2768 * pl_hpa / saast_grav
        td_c = td_k - 273.15
        e_hpa = 6.112 * math.exp((17.67 * td_c) / (td_c + 243.5))
        tm_l_k = 70.2 + 0.72 * tl_k
        # Askne & Nordius (1987) with Rd = 287.05 J/(kg*K), g_m = 9.80665 m/s^2, lambda_w = 3.0 -> factor in mm/hPa:
        # ZWD [m] = 1e-6 * (22.1 + 3.739e5 / Tm) * (287.05 * 100) / ((3.0 + 1.0) * 9.80665) * (e_hpa / 100)
        zwd_surf_mm = 1e-3 * (22.1 + 3.739e5 / tm_l_k) * 287.05 / (4.0 * 9.80665) * e_hpa

        # Slant LOS delays (mm)
        los_h = zhd_mm / cos_inc
        los_w = zwd_tcwv_mm / cos_inc
        los_tot = los_h + los_w
        los_surf = (zhd_l_mm + zwd_surf_mm) / cos_inc

        los_total_era5_mm.append(los_tot)
        los_hydro_only_mm.append(los_h)
        los_wet_tcwv_mm.append(los_w)
        los_surf_meteo_mm.append(los_surf)

        # Differential toe-to-crown stratified LOS delay across Corvara landslide relief (mm)
        d_tot = los_h * hydro_diff_frac + los_w * wet_diff_frac
        d_surf = (zhd_l_mm / cos_inc) * hydro_diff_frac + (zwd_surf_mm / cos_inc) * wet_diff_frac
        d_hyd = los_h * hydro_diff_frac
        diff_los_total_mm.append(d_tot)
        diff_los_surf_mm.append(d_surf)
        diff_los_hydro_mm.append(d_hyd)

    # Compare atmospheric delay components against total uncorrected atmospheric LOS signal
    raw_los_std = _std(los_total_era5_mm)
    raw_diff_std = _std(diff_los_total_mm)

    # Residual std after applying (A) Hydrostatic-only correction vs (B) Surface-meteorology (P,T,Td) correction
    res_after_hydro = [tot - hyd for tot, hyd in zip(los_total_era5_mm, los_hydro_only_mm)]
    res_after_surf = [tot - srf for tot, srf in zip(los_total_era5_mm, los_surf_meteo_mm)]
    diff_res_after_hydro = [tot - hyd for tot, hyd in zip(diff_los_total_mm, diff_los_hydro_mm)]
    diff_res_after_surf = [tot - srf for tot, srf in zip(diff_los_total_mm, diff_los_surf_mm)]

    r_hydro_vs_total = _pearson_r(los_hydro_only_mm, los_total_era5_mm)
    r_surf_vs_total = _pearson_r(los_surf_meteo_mm, los_total_era5_mm)
    r_wet_vs_total = _pearson_r(los_wet_tcwv_mm, los_total_era5_mm)
    r_diff_surf_vs_total = _pearson_r(diff_los_surf_mm, diff_los_total_mm)

    pct_red_hydro = 100.0 * (raw_los_std - _std(res_after_hydro)) / raw_los_std
    pct_red_surf = 100.0 * (raw_los_std - _std(res_after_surf)) / raw_los_std
    pct_red_diff_hydro = 100.0 * (raw_diff_std - _std(diff_res_after_hydro)) / raw_diff_std
    pct_red_diff_surf = 100.0 * (raw_diff_std - _std(diff_res_after_surf)) / raw_diff_std

    results = [
        ("corvara_elevation_relief", round(relief_m, 1), "m"),
        ("corvara_mean_slope", round(mean_slope_deg, 2), "degrees"),
        ("sentinel1_iw_scene_count", s1_count, "count"),
        ("sentinel1_ascending_scene_count", s1_asc_count, "count"),
        ("sentinel1_descending_scene_count", s1_desc_count, "count"),
        ("sentinel1_mean_incidence_angle", round(inc_angle_deg, 2), "degrees"),
        ("sentinel1_vv_backscatter_temporal_std", round(vv_std_db, 3), "dB"),
        ("era5_total_los_delay_std", round(raw_los_std, 2), "mm"),
        ("era5_toe_to_crown_differential_los_std", round(raw_diff_std, 2), "mm"),
        ("wet_delay_vs_total_los_correlation", round(r_wet_vs_total, 4), "dimensionless"),
        ("surface_meteo_vs_total_los_correlation", round(r_surf_vs_total, 4), "dimensionless"),
        ("hydrostatic_vs_total_los_correlation", round(r_hydro_vs_total, 4), "dimensionless"),
        ("toe_to_crown_surface_meteo_correlation", round(r_diff_surf_vs_total, 4), "dimensionless"),
        ("surface_meteo_correction_std_reduction", round(pct_red_surf, 2), "percentage"),
        ("toe_to_crown_surface_meteo_std_reduction", round(pct_red_diff_surf, 2), "percentage"),
        ("hydrostatic_only_correction_std_reduction", round(pct_red_hydro, 2), "percentage"),
        ("toe_to_crown_hydrostatic_std_reduction", round(pct_red_diff_hydro, 2), "percentage"),
    ]

    result_xml = "\n".join(
        f"<RESULT>\n  <VARIABLE_NAME>{name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        for name, val, units in results
    )

    m = geemap.Map(center=[46.544, 11.892], zoom=14)
    m.addLayer(dem, {"min": 1500, "max": 2200, "palette": ["2b83ba", "abdda4", "ffffbf", "fdae61", "d7191c"]}, "Corvara DEM (m)")
    m.addLayer(slope, {"min": 0, "max": 35, "palette": ["ffffcc", "fd8d3c", "bd0026"]}, "Slope (deg)")
    m.addLayer(s1_col.select("VV").mean().clip(corvara_aoi), {"min": -18, "max": -2}, "Sentinel-1 Mean VV (dB)")
    m.addLayer(corvara_aoi, {"color": "00ffff"}, "Corvara Landslide AOI", False)

    return result_xml, m
