from collections import defaultdict
import math
import ee
import geemap


def _ols_slope(xs: list[float], ys: list[float]) -> float:
    n = len(xs)
    if n < 3:
        raise ValueError("Insufficient points for linear trend estimation.")
    mx = sum(xs) / n
    my = sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    den = sum((x - mx) ** 2 for x in xs)
    if den == 0.0:
        raise ValueError("Zero variance in time axis.")
    return num / den


def _theil_sen_slope(xs: list[float], ys: list[float]) -> float:
    n = len(xs)
    if n < 3:
        raise ValueError("Insufficient points for Theil-Sen slope.")
    slopes = []
    for i in range(n):
        for j in range(i + 1, n):
            dx = xs[j] - xs[i]
            if abs(dx) > 1e-9:
                slopes.append((ys[j] - ys[i]) / dx)
    slopes.sort()
    mid = len(slopes) // 2
    if len(slopes) % 2 == 1:
        return slopes[mid]
    return 0.5 * (slopes[mid - 1] + slopes[mid])


def gee_main(
    start_year: int = 2003,
    end_year: int = 2022,
    min_latitude_deg: float = 64.0,
) -> tuple[str, geemap.Map]:
    """Estimate 2003-2022 GWSA trends in Northern Sweden (sub-Arctic & Arctic) via two approaches."""
    start_date = f"{start_year}-01-01"
    end_date = f"{end_year + 1}-01-01"

    # 1. Northern Sweden sub-Arctic & Arctic boundary (Norrbotten & Vasterbotten, >= 64N)
    gaul = ee.FeatureCollection("FAO/GAUL_SIMPLIFIED_500m/2015/level1")
    sweden = gaul.filter(ee.Filter.eq("ADM0_NAME", "Sweden"))
    north_bbox = ee.Geometry.Rectangle([14.0, min_latitude_deg, 24.5, 69.2])
    aoi = sweden.geometry().intersection(north_bbox, ee.ErrorMargin(1000))

    # 2. GRACE / GRACE-FO CRI Mascon monthly TWSA (cm -> mm)
    grace_col = (
        ee.ImageCollection("NASA/GRACE/MASS_GRIDS_V04/MASCON_CRI")
        .filterDate(start_date, end_date)
        .select(["lwe_thickness"])
    )

    def _extract_grace(img: ee.Image) -> ee.Feature:
        dt = ee.Date(img.get("system:time_start"))
        twsa_cm = img.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=aoi,
            scale=55660,
            maxPixels=1e9,
            bestEffort=True,
        ).get("lwe_thickness")
        return ee.Feature(
            None,
            {
                "year": dt.get("year"),
                "month": dt.get("month"),
                "frac_year": dt.get("year").add(dt.get("month").subtract(0.5).divide(12.0)),
                "twsa_mm": ee.Algorithms.If(twsa_cm, ee.Number(twsa_cm).multiply(10.0), None),
            },
        )

    grace_feats = (
        grace_col.map(_extract_grace)
        .filter(ee.Filter.notNull(["twsa_mm"]))
        .getInfo()["features"]
    )
    if not grace_feats:
        raise ValueError("No valid GRACE/GRACE-FO observations retrieved for Northern Sweden.")

    # 3. ERA5-Land Monthly non-groundwater storage (soil moisture 0-289 cm + SWE + canopy water, in mm)
    era5_col = ee.ImageCollection("ECMWF/ERA5_LAND/MONTHLY_AGGR").filterDate(start_date, end_date)

    def _extract_era5(img: ee.Image) -> ee.Feature:
        dt = ee.Date(img.get("system:time_start"))
        sm_mm = (
            img.select("volumetric_soil_water_layer_1").multiply(70.0)
            .add(img.select("volumetric_soil_water_layer_2").multiply(210.0))
            .add(img.select("volumetric_soil_water_layer_3").multiply(720.0))
            .add(img.select("volumetric_soil_water_layer_4").multiply(1890.0))
        )
        swe_mm = img.select("snow_depth_water_equivalent").multiply(1000.0)
        cws_mm = img.select("skin_reservoir_content").multiply(1000.0)
        non_gw = sm_mm.add(swe_mm).add(cws_mm).rename("non_gw_mm")
        stats = non_gw.addBands(swe_mm.rename("swe_mm")).addBands(sm_mm.rename("sm_mm")).reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=aoi,
            scale=11132,
            maxPixels=1e9,
            bestEffort=True,
        )
        return ee.Feature(
            None,
            {
                "year": dt.get("year"),
                "month": dt.get("month"),
                "non_gw_mm": stats.get("non_gw_mm"),
                "swe_mm": stats.get("swe_mm"),
                "sm_mm": stats.get("sm_mm"),
            },
        )

    era5_feats = (
        era5_col.map(_extract_era5)
        .filter(ee.Filter.notNull(["non_gw_mm"]))
        .getInfo()["features"]
    )
    if not era5_feats:
        raise ValueError("No valid ERA5-Land monthly observations retrieved for Northern Sweden.")

    # 4. Approach 2: GLDAS-2.2 CLSM GRACE-DA direct groundwater storage (GWS_tavg in mm), annual means
    gldas_col = (
        ee.ImageCollection("NASA/GLDAS/V022/CLSM/G025/DA1D")
        .filterDate(start_date, end_date)
        .select(["GWS_tavg", "TWS_tavg"])
    )
    years_ee = ee.List.sequence(start_year, end_year)

    def _extract_gldas_year(y_obj: ee.ComputedObject) -> ee.Feature:
        y = ee.Number(y_obj)
        y_start = ee.Date.fromYMD(y, 1, 1)
        y_end = y_start.advance(1, "year")
        yr_mean = gldas_col.filterDate(y_start, y_end).mean()
        stats = yr_mean.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=aoi,
            scale=27830,
            maxPixels=1e9,
            bestEffort=True,
        )
        return ee.Feature(
            None,
            {
                "year": y,
                "gws_mm": stats.get("GWS_tavg"),
                "tws_mm": stats.get("TWS_tavg"),
            },
        )

    gldas_feats = (
        ee.FeatureCollection(years_ee.map(_extract_gldas_year))
        .filter(ee.Filter.notNull(["gws_mm"]))
        .getInfo()["features"]
    )
    if len(gldas_feats) < 10:
        raise ValueError("Insufficient annual GLDAS-2.2 CLSM-DA records retrieved.")

    # Build monthly lookup for ERA5-Land and GRACE (average duplicates if two GRACE solutions fall in one month)
    era5_by_ym: dict[tuple[int, int], float] = {}
    for f in era5_feats:
        p = f["properties"]
        era5_by_ym[(int(p["year"]), int(p["month"]))] = float(p["non_gw_mm"])

    grace_grouped: dict[tuple[int, int], list[float]] = defaultdict(list)
    for f in grace_feats:
        p = f["properties"]
        grace_grouped[(int(p["year"]), int(p["month"]))].append(float(p["twsa_mm"]))

    grace_by_ym = {ym: sum(vals) / len(vals) for ym, vals in grace_grouped.items()}

    # Compute 2004-2009 calendar-month climatology for deseasonalized anomaly alignment
    grace_clim_lists: dict[int, list[float]] = defaultdict(list)
    era5_clim_lists: dict[int, list[float]] = defaultdict(list)
    for (yr, mo), val in grace_by_ym.items():
        if 2004 <= yr <= 2009 and (yr, mo) in era5_by_ym:
            grace_clim_lists[mo].append(val)
            era5_clim_lists[mo].append(era5_by_ym[(yr, mo)])

    grace_clim = {mo: sum(v) / len(v) for mo, v in grace_clim_lists.items()}
    era5_clim = {mo: sum(v) / len(v) for mo, v in era5_clim_lists.items()}

    matched_t: list[float] = []
    twsa_deseas_mm: list[float] = []
    nongw_deseas_mm: list[float] = []
    gwsa_wb_mm: list[float] = []

    for (yr, mo) in sorted(grace_by_ym.keys()):
        if (yr, mo) in era5_by_ym and mo in grace_clim and mo in era5_clim:
            t_val = yr + (mo - 0.5) / 12.0
            twsa_a = grace_by_ym[(yr, mo)] - grace_clim[mo]
            nongw_a = era5_by_ym[(yr, mo)] - era5_clim[mo]
            matched_t.append(t_val)
            twsa_deseas_mm.append(twsa_a)
            nongw_deseas_mm.append(nongw_a)
            gwsa_wb_mm.append(twsa_a - nongw_a)

    # Approach 1 trends (GRACE/GRACE-FO - ERA5-Land water balance residual)
    twsa_slope_mm_yr = _ols_slope(matched_t, twsa_deseas_mm)
    nongw_slope_mm_yr = _ols_slope(matched_t, nongw_deseas_mm)
    gwsa_wb_ols_mm_yr = _ols_slope(matched_t, gwsa_wb_mm)
    gwsa_wb_sen_mm_yr = _theil_sen_slope(matched_t, gwsa_wb_mm)
    gwsa_wb_ols_cm_yr = gwsa_wb_ols_mm_yr / 10.0

    # Approach 2 trends (GLDAS-2.2 CLSM-DA direct GWS_tavg annual anomalies relative to 2004-2009)
    gldas_sorted = sorted(
        [(float(f["properties"]["year"]) + 0.5, float(f["properties"]["gws_mm"]), float(f["properties"]["tws_mm"]))
         for f in gldas_feats],
        key=lambda x: x[0],
    )
    gws_base_vals = [g for (t, g, _) in gldas_sorted if 2004.0 <= t < 2010.0]
    gws_base = sum(gws_base_vals) / len(gws_base_vals)
    gldas_t = [t for (t, _, _) in gldas_sorted]
    gldas_gwsa_mm = [g - gws_base for (_, g, _) in gldas_sorted]
    gldas_tws_vals = [tw for (_, _, tw) in gldas_sorted]

    gwsa_clsm_ols_mm_yr = _ols_slope(gldas_t, gldas_gwsa_mm)
    gwsa_clsm_sen_mm_yr = _theil_sen_slope(gldas_t, gldas_gwsa_mm)
    gwsa_clsm_ols_cm_yr = gwsa_clsm_ols_mm_yr / 10.0
    twsa_clsm_ols_mm_yr = _ols_slope(gldas_t, gldas_tws_vals)

    if math.isnan(gwsa_wb_ols_mm_yr) or math.isnan(gwsa_clsm_ols_mm_yr):
        raise ValueError("Computed GWSA trend is NaN.")

    # Visualization map
    m = geemap.Map(center=[66.5, 19.5], zoom=5)
    grace_diff = (
        grace_col.filterDate("2018-01-01", "2023-01-01").mean()
        .subtract(grace_col.filterDate("2003-01-01", "2008-01-01").mean())
        .multiply(10.0)
        .clip(aoi)
    )
    gldas_diff = (
        gldas_col.select("GWS_tavg").filterDate("2018-01-01", "2023-01-01").mean()
        .subtract(gldas_col.select("GWS_tavg").filterDate("2003-01-01", "2008-01-01").mean())
        .clip(aoi)
    )
    m.addLayer(
        grace_diff,
        {"min": -50, "max": 50, "palette": ["b2182b", "f7f7f7", "2166ac"]},
        "GRACE TWSA Change (2018-2022 minus 2003-2007, mm)",
    )
    m.addLayer(
        gldas_diff,
        {"min": -50, "max": 50, "palette": ["d6604d", "f7f7f7", "4393c3"]},
        "GLDAS-2.2 CLSM-DA GWSA Change (2018-2022 minus 2003-2007, mm)",
    )
    m.addLayer(ee.FeatureCollection([ee.Feature(aoi)]), {"color": "black"}, "Northern Sweden AOI (>=64N)")

    result_xml = (
        f"<RESULT>"
        f"<VARIABLE_NAME>gwsa_trend_grace_water_balance_ols</VARIABLE_NAME>"
        f"<VALUE>{gwsa_wb_ols_mm_yr:.4f}</VALUE>"
        f"<UNITS>mm/yr</UNITS>"
        f"</RESULT>\n"
        f"<RESULT>"
        f"<VARIABLE_NAME>gwsa_trend_grace_water_balance_cm_yr</VARIABLE_NAME>"
        f"<VALUE>{gwsa_wb_ols_cm_yr:.4f}</VALUE>"
        f"<UNITS>cm/yr</UNITS>"
        f"</RESULT>\n"
        f"<RESULT>"
        f"<VARIABLE_NAME>gwsa_trend_grace_water_balance_theil_sen</VARIABLE_NAME>"
        f"<VALUE>{gwsa_wb_sen_mm_yr:.4f}</VALUE>"
        f"<UNITS>mm/yr</UNITS>"
        f"</RESULT>\n"
        f"<RESULT>"
        f"<VARIABLE_NAME>gwsa_trend_gldas22_clsm_da_ols</VARIABLE_NAME>"
        f"<VALUE>{gwsa_clsm_ols_mm_yr:.4f}</VALUE>"
        f"<UNITS>mm/yr</UNITS>"
        f"</RESULT>\n"
        f"<RESULT>"
        f"<VARIABLE_NAME>gwsa_trend_gldas22_clsm_da_cm_yr</VARIABLE_NAME>"
        f"<VALUE>{gwsa_clsm_ols_cm_yr:.4f}</VALUE>"
        f"<UNITS>cm/yr</UNITS>"
        f"</RESULT>\n"
        f"<RESULT>"
        f"<VARIABLE_NAME>gwsa_trend_gldas22_clsm_da_theil_sen</VARIABLE_NAME>"
        f"<VALUE>{gwsa_clsm_sen_mm_yr:.4f}</VALUE>"
        f"<UNITS>mm/yr</UNITS>"
        f"</RESULT>\n"
        f"<RESULT>"
        f"<VARIABLE_NAME>grace_twsa_trend_ols</VARIABLE_NAME>"
        f"<VALUE>{twsa_slope_mm_yr:.4f}</VALUE>"
        f"<UNITS>mm/yr</UNITS>"
        f"</RESULT>\n"
        f"<RESULT>"
        f"<VARIABLE_NAME>era5_nongw_storage_trend_ols</VARIABLE_NAME>"
        f"<VALUE>{nongw_slope_mm_yr:.4f}</VALUE>"
        f"<UNITS>mm/yr</UNITS>"
        f"</RESULT>\n"
        f"<RESULT>"
        f"<VARIABLE_NAME>gldas22_twsa_trend_ols</VARIABLE_NAME>"
        f"<VALUE>{twsa_clsm_ols_mm_yr:.4f}</VALUE>"
        f"<UNITS>mm/yr</UNITS>"
        f"</RESULT>\n"
        f"<RESULT>"
        f"<VARIABLE_NAME>matched_grace_months_count</VARIABLE_NAME>"
        f"<VALUE>{len(matched_t)}</VALUE>"
        f"<UNITS>months</UNITS>"
        f"</RESULT>"
    )
    return result_xml, m
