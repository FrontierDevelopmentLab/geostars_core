import math
import time
import ee
import geemap
import numpy as np


def _ols_slope_and_rel_pct(years: np.ndarray, values: np.ndarray) -> tuple[float, float]:
    """Return OLS linear slope (units/yr) and relative trend (%/yr relative to mean)."""
    if len(years) < 3 or np.any(np.isnan(values)):
        raise ValueError("Insufficient or NaN annual series for OLS trend calculation.")
    x = years - np.mean(years)
    y = values - np.mean(values)
    denom = float(np.sum(x * x))
    if denom <= 0.0:
        raise ValueError("Zero variance in year predictor.")
    slope = float(np.sum(x * y) / denom)
    mean_val = float(np.mean(values))
    rel_pct = float((slope / mean_val) * 100.0) if mean_val != 0.0 else 0.0
    return slope, rel_pct


def _r2_univariate(x: np.ndarray, y: np.ndarray) -> float:
    """Return univariate Pearson R^2 between predictor x and target y."""
    if len(x) != len(y) or len(x) < 3:
        raise ValueError("Invalid series length for univariate R^2.")
    xm = x - np.mean(x)
    ym = y - np.mean(y)
    denom = float(np.sum(xm * xm) * np.sum(ym * ym))
    if denom <= 0.0:
        return 0.0
    r = float(np.sum(xm * ym) / math.sqrt(denom))
    return max(0.0, min(1.0, r * r))


def _r2_multivariate(X: np.ndarray, y: np.ndarray) -> float:
    """Return multivariate OLS coefficient of determination R^2 for y ~ [1, X]."""
    n = len(y)
    if X.shape[0] != n or n < 5:
        raise ValueError("Invalid design matrix shape for multivariate R^2.")
    design = np.column_stack([np.ones(n), X])
    beta, _, _, _ = np.linalg.lstsq(design, y, rcond=None)
    y_hat = design @ beta
    ss_res = float(np.sum((y - y_hat) ** 2))
    ss_tot = float(np.sum((y - np.mean(y)) ** 2))
    if ss_tot <= 0.0:
        return 0.0
    return max(0.0, min(1.0, 1.0 - ss_res / ss_tot))


def gee_main(
    start_year: int = 2000,
    num_years: int = 15,
    solar_village_lon: float = 46.397,
    solar_village_lat: float = 24.907,
    aod_scale_factor: float = 0.001,
    reduction_scale_m: int = 55660,
) -> tuple[str, geemap.Map]:
    """Compute March 2000 - February 2015 annual 550 nm AOD trends and meteorological R^2."""
    lsib = ee.FeatureCollection("USDOS/LSIB_SIMPLE/2017")
    saudi_geom = lsib.filter(ee.Filter.eq("country_na", "Saudi Arabia")).geometry()
    iraq_geom = lsib.filter(ee.Filter.eq("country_na", "Iraq")).geometry()
    iran_geom = lsib.filter(ee.Filter.eq("country_na", "Iran")).geometry()
    solar_village_geom = ee.Geometry.Point([solar_village_lon, solar_village_lat])

    regions_fc = ee.FeatureCollection([
        ee.Feature(saudi_geom, {"region": "saudi_arabia"}),
        ee.Feature(iraq_geom, {"region": "iraq"}),
        ee.Feature(iran_geom, {"region": "iran"}),
        ee.Feature(solar_village_geom, {"region": "solar_village"}),
    ])

    # MODIS Terra Monthly Atmosphere Product (MODIS/061/MOD08_M3)
    mod08 = (
        ee.ImageCollection("MODIS/061/MOD08_M3")
        .filterDate(f"{start_year}-03-01", f"{start_year + num_years}-03-01")
        .select(
            [
                "AOD_550_Dark_Target_Deep_Blue_Combined_Mean_Mean",
                "Deep_Blue_Aerosol_Optical_Depth_550_Land_Mean_Mean",
            ]
        )
    )

    def prepare_mod08_monthly(img: ee.Image) -> ee.Image:
        comb = img.select("AOD_550_Dark_Target_Deep_Blue_Combined_Mean_Mean")
        db = img.select("Deep_Blue_Aerosol_Optical_Depth_550_Land_Mean_Mean")
        aod = comb.unmask(db).multiply(aod_scale_factor).rename("aod_550")
        return aod.copyProperties(img, ["system:time_start"])

    mod08_prep = mod08.map(prepare_mod08_monthly)

    # ERA5-Land Monthly Aggregated (ECMWF/ERA5_LAND/MONTHLY_AGGR)
    era5 = (
        ee.ImageCollection("ECMWF/ERA5_LAND/MONTHLY_AGGR")
        .filterDate(f"{start_year}-03-01", f"{start_year + num_years}-03-01")
        .select(
            [
                "volumetric_soil_water_layer_1",
                "total_precipitation_sum",
                "u_component_of_wind_10m",
                "v_component_of_wind_10m",
            ]
        )
    )

    def prepare_era5_monthly(img: ee.Image) -> ee.Image:
        sm = img.select("volumetric_soil_water_layer_1").rename("soil_moisture")
        pr = img.select("total_precipitation_sum").multiply(1000.0).rename("precip_mm")
        u = img.select("u_component_of_wind_10m")
        v = img.select("v_component_of_wind_10m")
        wspd = u.hypot(v).rename("wind_speed")
        return ee.Image.cat([sm, pr, wspd]).copyProperties(img, ["system:time_start"])

    era5_prep = era5.map(prepare_era5_monthly)

    # Build a single combined 60-band annual image (15 March-to-February years x 4 variables)
    # so the entire GEE query runs in ONE single server-side reduceRegions RPC.
    annual_bands = []
    for k in range(num_years):
        yr = start_year + k
        t_start = f"{yr}-03-01"
        t_end = f"{yr + 1}-03-01"
        aod_yr = mod08_prep.filterDate(t_start, t_end).mean().rename(f"y{k}_aod_550")
        sm_ws_yr = (
            era5_prep.filterDate(t_start, t_end)
            .select(["soil_moisture", "wind_speed"])
            .mean()
            .rename([f"y{k}_soil_moisture", f"y{k}_wind_speed"])
        )
        pr_yr = (
            era5_prep.filterDate(t_start, t_end)
            .select("precip_mm")
            .sum()
            .rename(f"y{k}_precip_mm")
        )
        annual_bands.extend([aod_yr, sm_ws_yr, pr_yr])

    combined_stack = ee.Image.cat(annual_bands)

    fc_info = combined_stack.reduceRegions(
        collection=regions_fc,
        reducer=ee.Reducer.mean(),
        scale=reduction_scale_m,
        tileScale=2,
    ).getInfo()

    by_reg: dict[str, dict[str, float]] = {}
    for feat in fc_info.get("features", []):
        props = feat.get("properties", {})
        by_reg[props["region"]] = props

    if len(by_reg) < 4:
        raise ValueError("Incomplete regional statistics returned from Earth Engine.")

    years = np.array([start_year + k for k in range(num_years)], dtype=float)

    def get_series(reg: str, var: str) -> np.ndarray:
        vals = []
        for k in range(num_years):
            v = by_reg.get(reg, {}).get(f"y{k}_{var}")
            if v is None:
                raise ValueError(f"Missing y{k}_{var} for {reg}")
            vals.append(float(v))
        return np.array(vals, dtype=float)

    sa_aod = get_series("saudi_arabia", "aod_550")
    sv_aod = get_series("solar_village", "aod_550")

    sa_slope, sa_rel_pct = _ols_slope_and_rel_pct(years, sa_aod)
    sv_slope, sv_rel_pct = _ols_slope_and_rel_pct(years, sv_aod)

    results_list: list[tuple[str, float, str]] = [
        ("saudi_arabia_aod_550_annual_trend", round(sa_slope, 5), "AOD yr^-1"),
        ("saudi_arabia_aod_550_relative_annual_trend", round(sa_rel_pct, 3), "% yr^-1"),
        ("solar_village_aod_550_annual_trend", round(sv_slope, 5), "AOD yr^-1"),
        ("solar_village_aod_550_relative_annual_trend", round(sv_rel_pct, 3), "% yr^-1"),
    ]

    for country in ["saudi_arabia", "iraq", "iran"]:
        y_aod = get_series(country, "aod_550")
        x_sm = get_series(country, "soil_moisture")
        x_pr = get_series(country, "precip_mm")
        x_ws = get_series(country, "wind_speed")

        r2_sm = _r2_univariate(x_sm, y_aod)
        r2_pr = _r2_univariate(x_pr, y_aod)
        r2_ws = _r2_univariate(x_ws, y_aod)
        r2_comb = _r2_multivariate(np.column_stack([x_sm, x_pr, x_ws]), y_aod)

        results_list.extend(
            [
                (f"{country}_soil_moisture_r2", round(r2_sm, 4), "R^2 (fraction of variance)"),
                (f"{country}_precipitation_r2", round(r2_pr, 4), "R^2 (fraction of variance)"),
                (f"{country}_wind_speed_r2", round(r2_ws, 4), "R^2 (fraction of variance)"),
                (f"{country}_combined_multivariate_r2", round(r2_comb, 4), "R^2 (fraction of variance)"),
            ]
        )

    xml_blocks = []
    for name, val, units in results_list:
        xml_blocks.append(
            f"<RESULT>\n  <VARIABLE_NAME>{name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        )
    result_xml = "\n".join(xml_blocks)

    m = geemap.Map(center=[27.0, 48.0], zoom=5)
    return result_xml, m
