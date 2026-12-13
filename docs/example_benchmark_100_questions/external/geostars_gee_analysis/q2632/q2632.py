"""GEE analysis for Antarctic net mass balance, surface mass balance (1979-2017), and basin flow dynamics."""

from __future__ import annotations

import ee
import geemap


def gee_main(
    grounded_min_elev_m: float = 50.0,
    flux_scale_m: int = 100000,
) -> tuple[str, geemap.Map]:
    """Quantify mass balance and flow-regime evolution across Antarctica and four target drainage basins.

    Uses verified public GEE datasets:
    - CPOM/CryoSat2/ANTARCTICA_DEM (1 km Antarctic elevation and surface slope for grounded ice mask & driving stress)
    - ECMWF/ERA5_LAND/MONTHLY_AGGR (1979-2017 monthly precipitation, evaporation/sublimation, and runoff -> SMB in Gt/yr)
    - NASA/GRACE/MASS_GRIDS_V04/MASCON_CRI (2002-2017 CRI-filtered equivalent water thickness -> net mass balance dM/dt in Gt/yr)
    """
    antarctica_geom = ee.Geometry.Rectangle([-180.0, -88.0, 180.0, -60.0], None, False)
    totten_geom = ee.Geometry.Rectangle([106.5, -77.0, 119.5, -65.5], None, False)
    moscow_geom = ee.Geometry.Rectangle([119.5, -76.0, 128.5, -65.5], None, False)
    denman_geom = ee.Geometry.Rectangle([93.0, -76.0, 106.5, -65.0], None, False)
    filchner_ronne_geom = ee.Geometry.Rectangle([-85.0, -86.5, -25.0, -74.0], None, False)

    basins_fc = ee.FeatureCollection(
        [
            ee.Feature(antarctica_geom, {"basin": "antarctica"}),
            ee.Feature(totten_geom, {"basin": "totten"}),
            ee.Feature(moscow_geom, {"basin": "moscow_university"}),
            ee.Feature(denman_geom, {"basin": "denman_shackleton"}),
            ee.Feature(filchner_ronne_geom, {"basin": "filchner_ronne"}),
        ]
    )

    dem = ee.Image("CPOM/CryoSat2/ANTARCTICA_DEM")
    elev = dem.select("elevation")
    slope = dem.select("slope")
    grounded_mask = elev.gt(grounded_min_elev_m)

    # ERA5-Land monthly SMB (m w.e. / month) = total_precipitation_sum + total_evaporation_sum - runoff_sum
    era5_col = (
        ee.ImageCollection("ECMWF/ERA5_LAND/MONTHLY_AGGR")
        .filterDate("1979-01-01", "2018-01-01")
        .select(["total_precipitation_sum", "total_evaporation_sum", "runoff_sum"])
    )

    def monthly_smb_m(img: ee.Image) -> ee.Image:
        smb = (
            img.select("total_precipitation_sum")
            .add(img.select("total_evaporation_sum"))
            .subtract(img.select("runoff_sum"))
        )
        return smb.rename("smb_m").copyProperties(img, ["system:time_start"])

    smb_col = era5_col.map(monthly_smb_m)

    def mean_annual_smb_m(start_date: str, end_date: str, band_name: str) -> ee.Image:
        return smb_col.filterDate(start_date, end_date).mean().multiply(12.0).rename(band_name)

    smb_79_88 = mean_annual_smb_m("1979-01-01", "1989-01-01", "smb_79_88")
    smb_89_98 = mean_annual_smb_m("1989-01-01", "1999-01-01", "smb_89_98")
    smb_99_08 = mean_annual_smb_m("1999-01-01", "2009-01-01", "smb_99_08")
    smb_02_09 = mean_annual_smb_m("2002-04-01", "2010-01-01", "smb_02_09")
    smb_09_17 = mean_annual_smb_m("2009-01-01", "2018-01-01", "smb_09_17")

    # GRACE Mascon CRI-filtered equivalent water height (cm) -> linear rate (cm/yr) -> m w.e./yr
    grace_col = (
        ee.ImageCollection("NASA/GRACE/MASS_GRIDS_V04/MASCON_CRI")
        .filterDate("2002-04-01", "2018-01-01")
        .select("lwe_thickness")
    )
    ms_per_year = 365.25 * 86400.0 * 1000.0
    t0_ms = ee.Date("2002-01-01").millis()

    def add_time_yr(img: ee.Image) -> ee.Image:
        t_yr = ee.Number(img.get("system:time_start")).subtract(t0_ms).divide(ms_per_year)
        return (
            ee.Image.constant(t_yr)
            .toFloat()
            .rename("t_yr")
            .addBands(img.toFloat())
            .copyProperties(img, ["system:time_start"])
        )

    grace_timed = grace_col.map(add_time_yr)

    def grace_rate_m_yr(start_date: str, end_date: str, band_name: str) -> ee.Image:
        fit = grace_timed.filterDate(start_date, end_date).reduce(ee.Reducer.linearFit())
        return fit.select("scale").divide(100.0).rename(band_name)

    nmb_02_09 = grace_rate_m_yr("2002-04-01", "2010-01-01", "nmb_02_09")
    nmb_09_17 = grace_rate_m_yr("2009-01-01", "2018-01-01", "nmb_09_17")
    nmb_02_17 = grace_rate_m_yr("2002-04-01", "2018-01-01", "nmb_02_17")

    area_km2_band = ee.Image.pixelArea().divide(1e6).rename("grounded_area_km2")
    gt_factor = ee.Image.pixelArea().multiply(1e-9)

    # Weight elevation and slope by grounded area (km^2) so a single Reducer.sum() computes exact area-weighted means!
    elev_x_area = elev.multiply(area_km2_band).rename("elev_x_km2")
    slope_x_area = slope.multiply(area_km2_band).rename("slope_x_km2")

    combined_img = (
        ee.Image.cat(
            [
                smb_79_88,
                smb_89_98,
                smb_99_08,
                smb_02_09,
                smb_09_17,
                nmb_02_09,
                nmb_09_17,
                nmb_02_17,
            ]
        )
        .multiply(gt_factor)
        .addBands([area_km2_band, elev_x_area, slope_x_area])
        .updateMask(grounded_mask)
    )

    stats_fc = combined_img.reduceRegions(
        collection=basins_fc,
        reducer=ee.Reducer.sum(),
        scale=flux_scale_m,
    ).getInfo()

    if stats_fc is None or len(stats_fc.get("features", [])) < 5:
        raise ValueError("Expected 5 Antarctic basin summaries from single-pass reduction.")

    by_basin = {f["properties"]["basin"]: f["properties"] for f in stats_fc["features"]}

    metrics: list[tuple[str, float, str]] = []
    basin_order = [
        ("antarctica", "antarctica"),
        ("totten", "totten_glacier"),
        ("moscow_university", "moscow_university_ice_shelf"),
        ("denman_shackleton", "denman_shackleton_basin"),
        ("filchner_ronne", "filchner_ronne_basin"),
    ]

    for b_key, prefix in basin_order:
        fp = by_basin[b_key]
        if fp.get("nmb_02_17") is None or fp.get("smb_79_88") is None:
            raise ValueError(f"Missing mass balance reduction values for basin {b_key}")

        area_km2 = float(fp["grounded_area_km2"])
        if area_km2 <= 0.0:
            raise ValueError(f"Zero grounded area for basin {b_key}")

        s79_88 = float(fp["smb_79_88"])
        s89_98 = float(fp["smb_89_98"])
        s99_08 = float(fp["smb_99_08"])
        s02_09 = float(fp["smb_02_09"])
        s09_17 = float(fp["smb_09_17"])
        # Exact 39-year weighted mean SMB (10 + 10 + 10 + 9 years)
        s79_17 = (10.0 * s79_88 + 10.0 * s89_98 + 10.0 * s99_08 + 9.0 * s09_17) / 39.0

        n02_09 = float(fp["nmb_02_09"])
        n09_17 = float(fp["nmb_09_17"])
        n02_17 = float(fp["nmb_02_17"])

        # Implied dynamic ice discharge D = SMB - dM/dt (Gt/yr) from mass conservation
        d02_09 = s02_09 - n02_09
        d09_17 = s09_17 - n09_17
        d_change_pct = ((d09_17 - d02_09) / abs(d02_09) * 100.0) if abs(d02_09) > 1e-6 else 0.0

        mean_elev = float(fp["elev_x_km2"]) / area_km2
        mean_slope = float(fp["slope_x_km2"]) / area_km2

        metrics.extend(
            [
                (f"{prefix}_grounded_area", round(area_km2, 1), "km^2"),
                (f"{prefix}_smb_1979_1988", round(s79_88, 2), "Gt/yr"),
                (f"{prefix}_smb_1989_1998", round(s89_98, 2), "Gt/yr"),
                (f"{prefix}_smb_1999_2008", round(s99_08, 2), "Gt/yr"),
                (f"{prefix}_smb_2009_2017", round(s09_17, 2), "Gt/yr"),
                (f"{prefix}_smb_mean_1979_2017", round(s79_17, 2), "Gt/yr"),
                (f"{prefix}_grace_net_mass_balance_2002_2009", round(n02_09, 2), "Gt/yr"),
                (f"{prefix}_grace_net_mass_balance_2009_2017", round(n09_17, 2), "Gt/yr"),
                (f"{prefix}_grace_net_mass_balance_2002_2017", round(n02_17, 2), "Gt/yr"),
                (f"{prefix}_net_mass_balance_acceleration", round(n09_17 - n02_09, 2), "Gt/yr"),
                (f"{prefix}_implied_ice_discharge_2002_2009", round(d02_09, 2), "Gt/yr"),
                (f"{prefix}_implied_ice_discharge_2009_2017", round(d09_17, 2), "Gt/yr"),
                (f"{prefix}_implied_discharge_flow_change", round(d_change_pct, 2), "percentage"),
                (f"{prefix}_mean_grounded_elevation", round(mean_elev, 1), "m"),
                (f"{prefix}_mean_surface_slope", round(mean_slope, 3), "degrees"),
            ]
        )

    blocks = []
    for var_name, val, units in metrics:
        blocks.append(
            f"<RESULT>\n  <VARIABLE_NAME>{var_name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        )
    result_xml = "\n".join(blocks)

    m = geemap.Map(center=[-72.0, 90.0], zoom=3)
    return result_xml, m
