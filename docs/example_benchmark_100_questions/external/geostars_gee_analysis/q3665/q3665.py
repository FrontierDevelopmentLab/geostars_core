import math
import ee
import geemap


def _ols_slope_per_year(pairs: list[list[float]]) -> float:
    """Compute ordinary least-squares slope (units/year) from [decimal_year, value] pairs."""
    valid = [(float(x), float(y)) for x, y in pairs if x is not None and y is not None]
    n = len(valid)
    if n < 2:
        raise ValueError(f"Insufficient points ({n}) for linear regression.")
    mean_x = sum(x for x, _ in valid) / n
    mean_y = sum(y for _, y in valid) / n
    num = sum((x - mean_x) * (y - mean_y) for x, y in valid)
    den = sum((x - mean_x) ** 2 for x, _ in valid)
    if den == 0.0:
        raise ValueError("Zero variance in time coordinates.")
    return num / den


def gee_main(
    early_start: str = "2007-01-01",
    early_end: str = "2011-01-01",
    late_start: str = "2018-01-01",
    late_end: str = "2022-01-01",
    fissure_buffer_m: float = 300.0,
) -> tuple[str, geemap.Map]:
    """Analyze Su-Xi-Chang aquifer storage transition (2007-2010 vs 2018-2021) and Guangming Village SAR metrics."""
    # 1. Define Su-Xi-Chang plain AOI (Suzhou-Wuxi-Changzhou, southern Jiangsu, China)
    suxichang_aoi = ee.Geometry.Rectangle([119.80, 31.10, 121.10, 32.00], None, False)

    # Guangming Village ground fissure zone in Xishan District, Wuxi (~31.685N, 120.453E, NE-SW strike)
    nw_wall = ee.Geometry.Point([120.450, 31.687]).buffer(fissure_buffer_m)
    se_wall = ee.Geometry.Point([120.456, 31.683]).buffer(fissure_buffer_m)
    fissure_aoi = nw_wall.union(se_wall, ee.ErrorMargin(10)).bounds()

    # 2. GRACE / GRACE-FO monthly LWE thickness anomalies (cm -> mm by * 10.0)
    grace = ee.ImageCollection("NASA/GRACE/MASS_GRIDS_V04/MASCON_CRI").select("lwe_thickness")

    def extract_grace_series(start_d: str, end_d: str) -> ee.FeatureCollection:
        col = grace.filterDate(start_d, end_d)

        def to_feat(img: ee.Image) -> ee.Feature:
            date = ee.Date(img.get("system:time_start"))
            dec_yr = date.get("year").add(date.getFraction("year"))
            val_cm = img.reduceRegion(
                reducer=ee.Reducer.mean(),
                geometry=suxichang_aoi,
                scale=27830,
                maxPixels=1e9,
                bestEffort=True,
            ).get("lwe_thickness")
            return ee.Feature(None, {"dec_yr": dec_yr, "tws_mm": ee.Number(val_cm).multiply(10.0)})

        return col.map(to_feat).filter(ee.Filter.notNull(["tws_mm"]))

    grace_early_fc = extract_grace_series(early_start, early_end)
    grace_late_fc = extract_grace_series(late_start, late_end)

    # 3. GLDAS-2.2 GRACE-DA mid-month Groundwater Storage (GWS_tavg, mm) via fast single-pass calendar filter
    gldas_midmonth = (
        ee.ImageCollection("NASA/GLDAS/V022/CLSM/G025/DA1D")
        .filter(ee.Filter.calendarRange(15, 15, "day_of_month"))
        .select("GWS_tavg")
    )

    def extract_gldas_series(start_d: str, end_d: str) -> ee.FeatureCollection:
        col = gldas_midmonth.filterDate(start_d, end_d)

        def to_feat(img: ee.Image) -> ee.Feature:
            date = ee.Date(img.get("system:time_start"))
            dec_yr = date.get("year").add(date.getFraction("year"))
            gws_val = img.reduceRegion(
                reducer=ee.Reducer.mean(),
                geometry=suxichang_aoi,
                scale=27830,
                maxPixels=1e9,
                bestEffort=True,
            ).get("GWS_tavg")
            return ee.Feature(None, {"dec_yr": dec_yr, "gws_mm": gws_val})

        return col.map(to_feat).filter(ee.Filter.notNull(["gws_mm"]))

    gldas_early_fc = extract_gldas_series(early_start, early_end)
    gldas_late_fc = extract_gldas_series(late_start, late_end)

    # 4. SAR backscatter across Guangming Village fault walls:
    # 2007-2010 ALOS PALSAR Yearly Mosaic (HH DN -> gamma0 dB = 10 * log10(DN^2) - 83.0)
    alos_early = (
        ee.ImageCollection("JAXA/ALOS/PALSAR/YEARLY/SAR")
        .filterDate(early_start, early_end)
        .select("HH")
    )

    def alos_to_db(img: ee.Image) -> ee.Image:
        dn = img.select("HH").toFloat()
        valid = dn.gt(0)
        return dn.pow(2).log10().multiply(10.0).subtract(83.0).updateMask(valid).rename("hh_db")

    alos_mean_db = alos_early.map(alos_to_db).mean()
    alos_nw = alos_mean_db.reduceRegion(ee.Reducer.mean(), nw_wall, 25, maxPixels=1e8).get("hh_db")
    alos_se = alos_mean_db.reduceRegion(ee.Reducer.mean(), se_wall, 25, maxPixels=1e8).get("hh_db")

    # 2018-2021 Sentinel-1 IW GRD VV backscatter (dB) filtered strictly to Guangming Village AOI
    s1_late = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(fissure_aoi)
        .filterDate(late_start, late_end)
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .select("VV")
    )
    s1_mean_vv = s1_late.mean()
    s1_nw = s1_mean_vv.reduceRegion(ee.Reducer.mean(), nw_wall, 10, maxPixels=1e8).get("VV")
    s1_se = s1_mean_vv.reduceRegion(ee.Reducer.mean(), se_wall, 10, maxPixels=1e8).get("VV")

    payload = ee.Dictionary(
        {
            "grace_early": grace_early_fc.reduceColumns(ee.Reducer.toList(2), ["dec_yr", "tws_mm"]).get("list"),
            "grace_late": grace_late_fc.reduceColumns(ee.Reducer.toList(2), ["dec_yr", "tws_mm"]).get("list"),
            "gldas_early": gldas_early_fc.reduceColumns(ee.Reducer.toList(2), ["dec_yr", "gws_mm"]).get("list"),
            "gldas_late": gldas_late_fc.reduceColumns(ee.Reducer.toList(2), ["dec_yr", "gws_mm"]).get("list"),
            "alos_nw_db": alos_nw,
            "alos_se_db": alos_se,
            "s1_nw_db": s1_nw,
            "s1_se_db": s1_se,
        }
    ).getInfo()

    grace_early_pts = payload["grace_early"]
    grace_late_pts = payload["grace_late"]
    gldas_early_pts = payload["gldas_early"]
    gldas_late_pts = payload["gldas_late"]

    if not grace_early_pts or not grace_late_pts or not gldas_early_pts or not gldas_late_pts:
        raise ValueError("Empty GRACE or GLDAS time series for Su-Xi-Chang.")

    grace_slope_early = _ols_slope_per_year(grace_early_pts)
    grace_slope_late = _ols_slope_per_year(grace_late_pts)
    grace_mean_early = sum(y for _, y in grace_early_pts) / len(grace_early_pts)
    grace_mean_late = sum(y for _, y in grace_late_pts) / len(grace_late_pts)
    grace_net_change = grace_mean_late - grace_mean_early

    gws_slope_early = _ols_slope_per_year(gldas_early_pts)
    gws_slope_late = _ols_slope_per_year(gldas_late_pts)
    gws_mean_early = sum(y for _, y in gldas_early_pts) / len(gldas_early_pts)
    gws_mean_late = sum(y for _, y in gldas_late_pts) / len(gldas_late_pts)
    gws_net_rebound = gws_mean_late - gws_mean_early

    alos_diff_db = float(payload["alos_nw_db"]) - float(payload["alos_se_db"])
    s1_diff_db = float(payload["s1_nw_db"]) - float(payload["s1_se_db"])
    if math.isnan(alos_diff_db) or math.isnan(s1_diff_db):
        raise ValueError("NaN encountered in SAR fault-wall backscatter reduction.")

    result_xml = (
        f"<RESULT><VARIABLE_NAME>suxichang_grace_tws_rate_2007_2010</VARIABLE_NAME><VALUE>{grace_slope_early:.2f}</VALUE><UNITS>mm/yr</UNITS></RESULT>\n"
        f"<RESULT><VARIABLE_NAME>suxichang_grace_tws_rate_2018_2021</VARIABLE_NAME><VALUE>{grace_slope_late:.2f}</VALUE><UNITS>mm/yr</UNITS></RESULT>\n"
        f"<RESULT><VARIABLE_NAME>suxichang_grace_tws_epoch_change_2007_2010_to_2018_2021</VARIABLE_NAME><VALUE>{grace_net_change:.2f}</VALUE><UNITS>mm</UNITS></RESULT>\n"
        f"<RESULT><VARIABLE_NAME>suxichang_gldas_groundwater_storage_rate_2007_2010</VARIABLE_NAME><VALUE>{gws_slope_early:.2f}</VALUE><UNITS>mm/yr</UNITS></RESULT>\n"
        f"<RESULT><VARIABLE_NAME>suxichang_gldas_groundwater_storage_rate_2018_2021</VARIABLE_NAME><VALUE>{gws_slope_late:.2f}</VALUE><UNITS>mm/yr</UNITS></RESULT>\n"
        f"<RESULT><VARIABLE_NAME>suxichang_gldas_groundwater_storage_net_change</VARIABLE_NAME><VALUE>{gws_net_rebound:.2f}</VALUE><UNITS>mm</UNITS></RESULT>\n"
        f"<RESULT><VARIABLE_NAME>guangming_fissure_wall_alos_hh_contrast_2007_2010</VARIABLE_NAME><VALUE>{alos_diff_db:.2f}</VALUE><UNITS>dB</UNITS></RESULT>\n"
        f"<RESULT><VARIABLE_NAME>guangming_fissure_wall_s1_vv_contrast_2018_2021</VARIABLE_NAME><VALUE>{s1_diff_db:.2f}</VALUE><UNITS>dB</UNITS></RESULT>"
    )

    m = geemap.Map(center=[31.58, 120.45], zoom=9)
    return result_xml, m
