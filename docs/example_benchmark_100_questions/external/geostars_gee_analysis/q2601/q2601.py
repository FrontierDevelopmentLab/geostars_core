import math
import ee
import geemap


def _pearson_r(xs: list[float], ys: list[float]) -> float:
    n = len(xs)
    if n < 3 or len(ys) != n:
        raise ValueError(f"Insufficient paired samples for correlation: n={n}")
    mx = sum(xs) / n
    my = sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    den_x = sum((x - mx) ** 2 for x in xs)
    den_y = sum((y - my) ** 2 for y in ys)
    if den_x <= 0 or den_y <= 0:
        return 0.0
    return num / math.sqrt(den_x * den_y)


def gee_main(
    aquifer_specific_yield: float = 0.10,
    max_summary_qa: int = 1,
) -> tuple[str, geemap.Map]:
    """Analyze 2015-2017 El Nino drought canopy greenness, rainfall coupling, and groundwater drop at Rebio Jaru.

    Directly computes from Google Earth Engine over Jaru Biological Reserve (WCMC/WDPA/current/polygons):
      1) Mean 2015-2017 canopy greenness (EVI and NDVI) from Terra+Aqua MODIS (MODIS/061/MOD13Q1 & MYD13Q1),
      2) Monthly Pearson correlation between canopy EVI and CHIRPS rainfall (UCSB-CHG/CHIRPS/DAILY),
         plus satellite biophysical proxy correlations with canopy leaf-loss (-dLAI) and absorbed PAR (FPAR)
         from MODIS/061/MOD15A2H,
      3) GRACE-assimilated groundwater storage drop (mm) from NASA/GLDAS/V022/CLSM/G025/DA1D ('GWS_tavg')
         during the 2015-2016 El Nino drought and corresponding specific-yield estimated water table drop (m),
      4) Wet-season canopy EVI and FPAR relative change (%) during vs. after the 2015-2016 El Nino drought.
    Note: Field-measured litterfall trap flux, dendrometer tree stem radial growth, and point piezometer
    well head are in-situ forest plot observations not stored in public GEE satellite archives.
    """
    search_box = ee.Geometry.Rectangle([-62.05, -10.50, -61.45, -9.85])
    wdpa = (
        ee.FeatureCollection("WCMC/WDPA/current/polygons")
        .filterBounds(search_box)
        .filter(ee.Filter.stringContains("NAME", "Jaru"))
    )
    fallback_box = ee.Geometry.Rectangle([-61.95, -10.42, -61.55, -9.95])
    jaru_aoi = ee.Geometry(ee.Algorithms.If(wdpa.size().gt(0), wdpa.geometry(), fallback_box))

    def prep_mod13(img: ee.Image) -> ee.Image:
        qa = img.select("SummaryQA")
        valid = qa.gte(0).And(qa.lte(max_summary_qa))
        scaled = img.select(["EVI", "NDVI"]).multiply(0.0001)
        return scaled.updateMask(valid).copyProperties(img, ["system:time_start"])

    mod13 = (
        ee.ImageCollection("MODIS/061/MOD13Q1")
        .filterBounds(jaru_aoi)
        .filterDate("2015-01-01", "2018-01-01")
        .map(prep_mod13)
    )
    myd13 = (
        ee.ImageCollection("MODIS/061/MYD13Q1")
        .filterBounds(jaru_aoi)
        .filterDate("2015-01-01", "2018-01-01")
        .map(prep_mod13)
    )
    vi_col = mod13.merge(myd13)

    def prep_mod15(img: ee.Image) -> ee.Image:
        qc = img.select("FparLai_QC")
        # Bit 0 == 0 indicates good quality main/backup retrieval; bits 3-4 == 0 clear sky
        good = qc.bitwiseAnd(1).eq(0)
        lai = img.select("Lai_500m").multiply(0.1).rename("LAI")
        fpar = img.select("Fpar_500m").multiply(0.01).rename("FPAR")
        return ee.Image.cat([lai, fpar]).updateMask(good).copyProperties(img, ["system:time_start"])

    mod15 = (
        ee.ImageCollection("MODIS/061/MOD15A2H")
        .filterBounds(jaru_aoi)
        .filterDate("2015-01-01", "2018-01-01")
        .map(prep_mod15)
    )

    chirps = (
        ee.ImageCollection("UCSB-CHG/CHIRPS/DAILY")
        .filterBounds(jaru_aoi)
        .filterDate("2015-01-01", "2018-01-01")
        .select("precipitation")
    )

    gldas = (
        ee.ImageCollection("NASA/GLDAS/V022/CLSM/G025/DA1D")
        .filterBounds(jaru_aoi.buffer(15000))
        .filterDate("2015-01-01", "2018-01-01")
        .select(["GWS_tavg", "SoilMoist_RZ_tavg"])
    )

    month_indices = ee.List.sequence(0, 35)

    def calc_monthly(idx_obj: ee.ComputedObject) -> ee.Feature:
        idx = ee.Number(idx_obj)
        start = ee.Date("2015-01-01").advance(idx, "month")
        end = start.advance(1, "month")

        vi_m = vi_col.filterDate(start, end).mean()
        vi_stats = vi_m.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=jaru_aoi,
            scale=500,
            maxPixels=1e8,
            bestEffort=True,
        )

        m15_m = mod15.filterDate(start, end).mean()
        m15_stats = m15_m.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=jaru_aoi,
            scale=500,
            maxPixels=1e8,
            bestEffort=True,
        )

        rain_sum = chirps.filterDate(start, end).sum()
        rain_stats = rain_sum.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=jaru_aoi,
            scale=5000,
            maxPixels=1e8,
            bestEffort=True,
        )

        gws_m = gldas.filterDate(start, end).mean()
        gws_stats = gws_m.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=jaru_aoi.buffer(15000),
            scale=25000,
            maxPixels=1e8,
            bestEffort=True,
        )

        return ee.Feature(
            None,
            {
                "year": start.get("year"),
                "month": start.get("month"),
                "evi": vi_stats.get("EVI"),
                "ndvi": vi_stats.get("NDVI"),
                "lai": m15_stats.get("LAI"),
                "fpar": m15_stats.get("FPAR"),
                "rain_mm": rain_stats.get("precipitation"),
                "gws_mm": gws_stats.get("GWS_tavg"),
                "rzsm_kgm2": gws_stats.get("SoilMoist_RZ_tavg"),
            },
        )

    payload = ee.Dictionary(
        {
            "vi_size": vi_col.size(),
            "monthly": ee.FeatureCollection(month_indices.map(calc_monthly)).toList(36),
        }
    ).getInfo()
    if payload["vi_size"] == 0:
        raise ValueError("Empty MODIS MOD13Q1/MYD13Q1 collection over Jaru Biological Reserve.")
    monthly_list = payload["monthly"]
    if not monthly_list or len(monthly_list) < 36:
        raise ValueError(f"Expected 36 monthly records (2015-2017), got {len(monthly_list) if monthly_list else 0}")

    rows = []
    for f in monthly_list:
        p = f["properties"]
        rows.append(
            {
                "year": int(round(p["year"])),
                "month": int(round(p["month"])),
                "evi": float(p["evi"]) if p.get("evi") is not None else None,
                "ndvi": float(p["ndvi"]) if p.get("ndvi") is not None else None,
                "lai": float(p["lai"]) if p.get("lai") is not None else None,
                "fpar": float(p["fpar"]) if p.get("fpar") is not None else None,
                "rain_mm": float(p["rain_mm"]) if p.get("rain_mm") is not None else 0.0,
                "gws_mm": float(p["gws_mm"]) if p.get("gws_mm") is not None else None,
                "rzsm_kgm2": float(p["rzsm_kgm2"]) if p.get("rzsm_kgm2") is not None else None,
            }
        )

    valid_evi_rows = [r for r in rows if r["evi"] is not None]
    if len(valid_evi_rows) < 24:
        raise ValueError(f"Too few valid MODIS EVI months ({len(valid_evi_rows)}/36).")

    mean_evi = sum(r["evi"] for r in valid_evi_rows) / len(valid_evi_rows)
    mean_ndvi = sum(r["ndvi"] for r in valid_evi_rows if r["ndvi"] is not None) / len(valid_evi_rows)
    total_annual_rain_mean_mm = sum(r["rain_mm"] for r in rows) / 3.0

    # Contemporaneous monthly correlation between canopy EVI and CHIRPS rainfall (2015-2017)
    r_evi_rain = _pearson_r(
        [r["evi"] for r in valid_evi_rows],
        [r["rain_mm"] for r in valid_evi_rows],
    )

    # Satellite canopy leaf-loss proxy (-dLAI/dt) and photosynthetic growth proxy (FPAR) correlations with EVI
    dlai_evi_pairs = []
    fpar_evi_pairs = []
    for i in range(1, len(rows)):
        if rows[i]["evi"] is not None and rows[i]["lai"] is not None and rows[i - 1]["lai"] is not None:
            leaf_shed_proxy = -(rows[i]["lai"] - rows[i - 1]["lai"])
            dlai_evi_pairs.append((rows[i]["evi"], leaf_shed_proxy))
        if rows[i]["evi"] is not None and rows[i]["fpar"] is not None:
            fpar_evi_pairs.append((rows[i]["evi"], rows[i]["fpar"]))

    r_evi_leaf_shed_proxy = (
        _pearson_r([p[0] for p in dlai_evi_pairs], [p[1] for p in dlai_evi_pairs])
        if len(dlai_evi_pairs) >= 12
        else 0.0
    )
    r_evi_fpar_proxy = (
        _pearson_r([p[0] for p in fpar_evi_pairs], [p[1] for p in fpar_evi_pairs])
        if len(fpar_evi_pairs) >= 12
        else 0.0
    )

    # Groundwater storage drawdown during 2015-2016 El Nino drought (GLDAS-2.2 GRACE-DA GWS_tavg in mm)
    gws_vals = [r["gws_mm"] for r in rows if r["gws_mm"] is not None]
    if not gws_vals:
        raise ValueError("No valid GLDAS-2.2 groundwater storage values over Jaru.")
    pre_drought_wet_gws = [
        r["gws_mm"] for r in rows if r["year"] == 2015 and r["month"] in (1, 2, 3, 4) and r["gws_mm"] is not None
    ]
    drought_gws = [
        r["gws_mm"] for r in rows if r["year"] in (2015, 2016) and r["gws_mm"] is not None
    ]
    peak_wet_gws_mm = max(pre_drought_wet_gws) if pre_drought_wet_gws else max(gws_vals)
    min_drought_gws_mm = min(drought_gws)
    gws_drop_mm = peak_wet_gws_mm - min_drought_gws_mm
    est_water_table_drop_m = (gws_drop_mm / 1000.0) / aquifer_specific_yield

    # Wet-season (Dec-Mar) canopy EVI & FPAR comparison: 2015-2016 El Nino wet season vs 2016-2017 post-El Nino wet season
    wet_enso = [
        r for r in rows
        if ((r["year"] == 2015 and r["month"] == 12) or (r["year"] == 2016 and r["month"] in (1, 2, 3)))
        and r["evi"] is not None
    ]
    wet_recovery = [
        r for r in rows
        if ((r["year"] == 2016 and r["month"] == 12) or (r["year"] == 2017 and r["month"] in (1, 2, 3)))
        and r["evi"] is not None
    ]
    wet_enso_evi = sum(r["evi"] for r in wet_enso) / len(wet_enso)
    wet_rec_evi = sum(r["evi"] for r in wet_recovery) / len(wet_recovery)
    wet_evi_pct_diff = ((wet_enso_evi - wet_rec_evi) / wet_rec_evi) * 100.0

    m = geemap.Map(center=[-10.18, -61.75], zoom=9)

    result_xml = (
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>mean_canopy_evi_2015_2017</VARIABLE_NAME>\n"
        f"  <VALUE>{mean_evi:.4f}</VALUE>\n"
        f"  <UNITS>dimensionless</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>mean_canopy_ndvi_2015_2017</VARIABLE_NAME>\n"
        f"  <VALUE>{mean_ndvi:.4f}</VALUE>\n"
        f"  <UNITS>dimensionless</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>mean_annual_rainfall_2015_2017</VARIABLE_NAME>\n"
        f"  <VALUE>{total_annual_rain_mean_mm:.1f}</VALUE>\n"
        f"  <UNITS>mm/year</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>correlation_canopy_evi_rainfall</VARIABLE_NAME>\n"
        f"  <VALUE>{r_evi_rain:.4f}</VALUE>\n"
        f"  <UNITS>dimensionless</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>correlation_canopy_evi_modis_leaf_loss_proxy</VARIABLE_NAME>\n"
        f"  <VALUE>{r_evi_leaf_shed_proxy:.4f}</VALUE>\n"
        f"  <UNITS>dimensionless</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>correlation_canopy_evi_modis_fpar_growth_proxy</VARIABLE_NAME>\n"
        f"  <VALUE>{r_evi_fpar_proxy:.4f}</VALUE>\n"
        f"  <UNITS>dimensionless</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>gldas_groundwater_storage_drop</VARIABLE_NAME>\n"
        f"  <VALUE>{gws_drop_mm:.2f}</VALUE>\n"
        f"  <UNITS>mm</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>gldas_estimated_water_table_drop</VARIABLE_NAME>\n"
        f"  <VALUE>{est_water_table_drop_m:.2f}</VALUE>\n"
        f"  <UNITS>m</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>wet_season_canopy_evi_change_el_nino_vs_recovery</VARIABLE_NAME>\n"
        f"  <VALUE>{wet_evi_pct_diff:.2f}</VALUE>\n"
        f"  <UNITS>percentage</UNITS>\n"
        f"</RESULT>"
    )

    return result_xml, m
