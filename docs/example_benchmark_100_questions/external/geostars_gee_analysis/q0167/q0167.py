import ee
import geemap


def _mask_and_scale_lt05(img: ee.Image) -> ee.Image:
    """Apply Landsat 5 Collection 2 Level-2 QA masking and reflectance scaling."""
    qa = img.select("QA_PIXEL")
    clear_mask = (
        qa.bitwiseAnd(1 << 1).eq(0)
        .And(qa.bitwiseAnd(1 << 3).eq(0))
        .And(qa.bitwiseAnd(1 << 4).eq(0))
        .And(qa.bitwiseAnd(1 << 5).eq(0))
    )
    sr = (
        img.select(["SR_B2", "SR_B3", "SR_B4", "SR_B5"])
        .multiply(0.0000275)
        .add(-0.2)
    )
    ndvi = sr.normalizedDifference(["SR_B4", "SR_B3"]).rename("NDVI")
    ndsi = sr.normalizedDifference(["SR_B2", "SR_B5"]).rename("NDSI")
    red = sr.select("SR_B3").rename("RED")
    return ee.Image.cat([ndvi, ndsi, red]).updateMask(clear_mask)


def gee_main(
    max_icefree_elev_m: float = 2400.0,
    fan_max_elev_m: float = 1350.0,
    fan_min_elev_m: float = 1030.0,
    fan_max_slope_deg: float = 24.0,
    min_erosion_depth_m: float = 0.5,
    max_plausible_depth_m: float = 22.0,
) -> tuple[str, geemap.Map]:
    """Estimate total mobilized debris-flow volume and fan erosion share for the August 2005 Rotlauigraben event."""
    # Active Rotlauigraben thalweg & fan corridor from ice-free Griessfirn moraine (~2350 m) to Aare River (~1035 m)
    rotlaui_thalweg = ee.Geometry.LineString(
        [
            [8.2635, 46.6375],
            [8.2715, 46.6425],
            [8.2795, 46.6485],
            [8.2865, 46.6530],
            [8.2915, 46.6555],
        ]
    )
    rotlaui_fan_poly = ee.Geometry.Polygon(
        [
            [
                [8.2810, 46.6495],
                [8.2945, 46.6515],
                [8.2945, 46.6580],
                [8.2845, 46.6585],
                [8.2795, 46.6525],
                [8.2810, 46.6495],
            ]
        ]
    )
    rotlaui_corridor = rotlaui_thalweg.buffer(180).union(rotlaui_fan_poly, 1)
    ref_aoi = ee.Geometry.Rectangle([8.245, 46.625, 8.315, 46.670])

    # 1. Pre-event (2000 NASADEM) and Post-event (Copernicus GLO-30) 30m DEMs
    pre_dem = ee.Image("NASA/NASADEM_HGT/001").select("elevation")
    post_dem_col = (
        ee.ImageCollection("COPERNICUS/DEM/GLO30_2024_1")
        .filterBounds(ref_aoi)
        .select("DEM")
    )
    post_dem = post_dem_col.mosaic().setDefaultProjection(pre_dem.projection())
    slope_deg = ee.Terrain.slope(pre_dem)

    # 2. Pre- vs Post-August 2005 Landsat 5 TM summer composites
    lt05 = ee.ImageCollection("LANDSAT/LT05/C02/T1_L2").filterBounds(ref_aoi)
    pre_lt05 = (
        lt05.filterDate("2003-06-01", "2005-08-19")
        .filter(ee.Filter.calendarRange(6, 9, "month"))
        .map(_mask_and_scale_lt05)
    )
    post_lt05 = (
        lt05.filterDate("2005-08-24", "2006-09-30")
        .filter(ee.Filter.calendarRange(6, 9, "month"))
        .map(_mask_and_scale_lt05)
    )

    pre_opt = pre_lt05.median()
    post_opt = post_lt05.median()
    dndvi = post_opt.select("NDVI").subtract(pre_opt.select("NDVI")).rename("dNDVI")
    dred = post_opt.select("RED").subtract(pre_opt.select("RED")).rename("dRED")
    mean_ndsi = pre_opt.select("NDSI").add(post_opt.select("NDSI")).multiply(0.5)

    # 3. Server-side vertical DEM co-registration over stable moderate-slope valley terrain
    raw_dod = post_dem.subtract(pre_dem).rename("raw_dod")
    stable_mask = (
        slope_deg.lt(25.0)
        .And(pre_dem.lt(2000.0))
        .And(mean_ndsi.lt(0.2))
        .And(dndvi.abs().lt(0.06))
    )
    dz_bias_num = ee.Number(
        ee.Algorithms.If(
            raw_dod.updateMask(stable_mask)
            .reduceRegion(
                reducer=ee.Reducer.median(),
                geometry=ref_aoi,
                scale=30,
                maxPixels=1e8,
                bestEffort=True,
            )
            .get("raw_dod"),
            raw_dod.updateMask(stable_mask)
            .reduceRegion(
                reducer=ee.Reducer.median(),
                geometry=ref_aoi,
                scale=30,
                maxPixels=1e8,
                bestEffort=True,
            )
            .get("raw_dod"),
            0.0,
        )
    )
    dod = raw_dod.subtract(dz_bias_num).rename("dod_m")

    # 4. Active August 2005 debris-flow scar & fan erosion partitioning
    ice_and_layover_free = (
        pre_dem.lte(max_icefree_elev_m)
        .And(pre_dem.gte(fan_min_elev_m))
        .And(slope_deg.lte(42.0))
        .And(mean_ndsi.lt(0.30))
    )
    active_scar = ice_and_layover_free.And(dndvi.lt(-0.04).Or(dred.gt(0.015)))

    erosion_depth = (
        dod.multiply(-1.0)
        .updateMask(active_scar)
        .updateMask(dod.lt(-min_erosion_depth_m).And(dod.gte(-max_plausible_depth_m)))
    )
    px_area = ee.Image.pixelArea()
    total_eroded_vol_px = erosion_depth.multiply(px_area).rename("total_eroded_vol_m3")

    fan_mask = (
        pre_dem.gte(fan_min_elev_m)
        .And(pre_dem.lte(fan_max_elev_m))
        .And(slope_deg.lte(fan_max_slope_deg))
        .clip(rotlaui_fan_poly)
    )
    fan_eroded_vol_px = total_eroded_vol_px.updateMask(fan_mask).rename("fan_eroded_vol_m3")
    scar_area_px = px_area.updateMask(active_scar).rename("scar_area_m2")

    corridor_stats = ee.Image.cat(
        [total_eroded_vol_px, fan_eroded_vol_px, scar_area_px]
    ).reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=rotlaui_corridor,
        scale=30,
        maxPixels=1e8,
        bestEffort=True,
    )

    era5_storm = (
        ee.ImageCollection("ECMWF/ERA5_LAND/DAILY_AGGR")
        .filterDate("2005-08-19", "2005-08-24")
        .select("total_precipitation_sum")
        .sum()
        .multiply(1000.0)
        .rename("storm_precip_mm")
    )
    precip_stats = era5_storm.reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=rotlaui_corridor,
        scale=9000,
        maxPixels=1e8,
        bestEffort=True,
    )

    # Single consolidated server-side getInfo() call to minimize GEE concurrency usage
    summary = ee.Dictionary(
        {
            "dem_count": post_dem_col.size(),
            "pre_lt05_count": pre_lt05.size(),
            "post_lt05_count": post_lt05.size(),
            "total_vol_m3": corridor_stats.get("total_eroded_vol_m3"),
            "fan_vol_m3": corridor_stats.get("fan_eroded_vol_m3"),
            "scar_area_m2": corridor_stats.get("scar_area_m2"),
            "storm_precip_mm": precip_stats.get("storm_precip_mm"),
        }
    ).getInfo()

    if int(summary.get("dem_count") or 0) == 0:
        raise ValueError("No COPERNICUS/DEM/GLO30_2024_1 tiles found over Rotlauigraben.")
    if int(summary.get("pre_lt05_count") or 0) == 0 or int(summary.get("post_lt05_count") or 0) == 0:
        raise ValueError("Insufficient Landsat 5 imagery around August 2005.")

    total_vol_m3 = summary.get("total_vol_m3")
    fan_vol_m3 = summary.get("fan_vol_m3")
    if total_vol_m3 is None or fan_vol_m3 is None or float(total_vol_m3) <= 0.0:
        raise ValueError(f"Invalid volume reduction results: {summary}")

    total_vol_m3 = float(total_vol_m3)
    fan_vol_m3 = float(fan_vol_m3)
    fan_pct = (fan_vol_m3 / total_vol_m3) * 100.0
    scar_area_ha = float(summary.get("scar_area_m2") or 0.0) / 10000.0
    storm_precip_mm = float(summary.get("storm_precip_mm") or 0.0)

    result_xml = (
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>estimated_total_debris_flow_volume</VARIABLE_NAME>\n"
        f"  <VALUE>{total_vol_m3:.1f}</VALUE>\n"
        f"  <UNITS>m^3</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>fan_eroded_volume_percentage</VARIABLE_NAME>\n"
        f"  <VALUE>{fan_pct:.2f}</VALUE>\n"
        f"  <UNITS>percentage</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>fan_eroded_volume</VARIABLE_NAME>\n"
        f"  <VALUE>{fan_vol_m3:.1f}</VALUE>\n"
        f"  <UNITS>m^3</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>active_scar_area</VARIABLE_NAME>\n"
        f"  <VALUE>{scar_area_ha:.2f}</VALUE>\n"
        f"  <UNITS>ha</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>august_2005_storm_precipitation</VARIABLE_NAME>\n"
        f"  <VALUE>{storm_precip_mm:.1f}</VALUE>\n"
        f"  <UNITS>mm</UNITS>\n"
        f"</RESULT>"
    )

    m = geemap.Map(center=[46.648, 8.280], zoom=14)
    return result_xml, m
