import ee
import geemap


def gee_main(
    storm_daily_threshold_mm: float = 8.0,
    sparse_crop_ndvi_cutoff: float = 0.38,
    ndvi_bare_soil: float = 0.15,
    ndvi_full_canopy: float = 0.85,
) -> tuple[str, geemap.Map]:
    """Analyze May 2016 mudflow storm dates, hourly rainfall intensity, and arable source soil cover near Reinhardtsdorf-Schona."""
    # Reinhardtsdorf-Schona loess-sandstone plateau (south-east of Bad Schandau, Saxony, Germany)
    plateau_aoi = ee.Geometry.Rectangle([14.170, 50.875, 14.245, 50.912])
    # 0.1-degree hydrometeorological envelope around Reinhardtsdorf-Schona
    weather_aoi = ee.Geometry.Rectangle([14.12, 50.85, 14.28, 50.94])

    may_start = ee.Date("2016-05-01")
    may_end = ee.Date("2016-06-01")

    imerg_col = (
        ee.ImageCollection("NASA/GPM_L3/IMERG_V07")
        .filterDate(may_start, may_end)
        .select("precipitation")
    )
    gsmap_col = (
        ee.ImageCollection("JAXA/GPM_L3/GSMaP/v8/operational")
        .filterDate(may_start, may_end)
        .select(["hourlyPrecipRateGC", "hourlyPrecipRate"])
    )
    era5_col = (
        ee.ImageCollection("ECMWF/ERA5_LAND/HOURLY")
        .filterDate(may_start, may_end)
        .select("total_precipitation_hourly")
    )

    # 1. Compute daily precipitation total (mm) and peak hourly/half-hourly rate (mm/hr) for all 31 days of May 2016
    def summarize_day(day_offset):
        d_start = may_start.advance(day_offset, "day")
        d_end = d_start.advance(1, "day")
        date_str = d_start.format("YYYY-MM-dd")

        imerg_day = imerg_col.filterDate(d_start, d_end)
        imerg_tot = imerg_day.sum().multiply(0.5).rename("imerg_daily_mm")
        imerg_max = imerg_day.max().rename("imerg_max_mm_hr")

        gsmap_day = gsmap_col.filterDate(d_start, d_end)
        gsmap_tot = gsmap_day.select("hourlyPrecipRateGC").sum().rename("gsmap_daily_mm")
        gsmap_max_gc = gsmap_day.select("hourlyPrecipRateGC").max().rename("gsmap_gc_max_mm_hr")
        gsmap_max_raw = gsmap_day.select("hourlyPrecipRate").max().rename("gsmap_raw_max_mm_hr")

        era5_day = era5_col.filterDate(d_start, d_end)
        era5_tot = era5_day.sum().multiply(1000.0).rename("era5_daily_mm")
        era5_max = era5_day.max().multiply(1000.0).rename("era5_max_mm_hr")

        day_img = ee.Image.cat(
            [imerg_tot, imerg_max, gsmap_tot, gsmap_max_gc, gsmap_max_raw, era5_tot, era5_max]
        )
        vals = day_img.reduceRegion(
            reducer=ee.Reducer.max(),
            geometry=weather_aoi,
            scale=9000,
            maxPixels=1e8,
        )
        return ee.Feature(None, vals).set("date", date_str)

    daily_fc = ee.FeatureCollection(ee.List.sequence(0, 30).map(summarize_day)).getInfo()
    if not daily_fc or not daily_fc.get("features"):
        raise ValueError("Failed to retrieve May 2016 precipitation records over Reinhardtsdorf-Schona.")

    daily_rows = []
    for feat in daily_fc["features"]:
        p = feat["properties"]
        im_d = float(p.get("imerg_daily_mm") or 0.0)
        im_m = float(p.get("imerg_max_mm_hr") or 0.0)
        gs_d = float(p.get("gsmap_daily_mm") or 0.0)
        gs_m = max(float(p.get("gsmap_gc_max_mm_hr") or 0.0), float(p.get("gsmap_raw_max_mm_hr") or 0.0))
        er_d = float(p.get("era5_daily_mm") or 0.0)
        er_m = float(p.get("era5_max_mm_hr") or 0.0)
        peak_rate = max(im_m, gs_m, er_m)
        max_daily = max(im_d, gs_d, er_d)
        daily_rows.append(
            {
                "date": p["date"],
                "imerg_daily": im_d,
                "imerg_max": im_m,
                "gsmap_daily": gs_d,
                "gsmap_max": gs_m,
                "era5_daily": er_d,
                "era5_max": er_m,
                "peak_rate": peak_rate,
                "max_daily": max_daily,
            }
        )

    # Identify significant May 2016 storm event dates and most severe event
    storm_days = [
        r for r in daily_rows if (r["max_daily"] >= storm_daily_threshold_mm or r["peak_rate"] >= 4.0)
    ]
    if not storm_days:
        storm_days = sorted(daily_rows, key=lambda r: r["peak_rate"], reverse=True)[:3]

    most_severe = max(daily_rows, key=lambda r: r["peak_rate"])
    event_dates_str = ", ".join(r["date"] for r in storm_days)

    # 2. Primary erosion source area vegetation status & soil cover on Reinhardtsdorf-Schona plateau
    corine = (
        ee.ImageCollection("COPERNICUS/CORINE/V20/100m")
        .filterDate("2011-01-01", "2019-01-01")
        .sort("system:time_start", False)
        .first()
        .select("landcover")
    )
    # CORINE class 211 = Non-irrigated arable land; 242/243 = heterogeneous cultivated parcels
    arable_mask = corine.eq(211).Or(corine.eq(242)).Or(corine.eq(243))

    srtm = ee.Image("USGS/SRTMGL1_003").select("elevation")
    slope_deg = ee.Terrain.slope(srtm)
    # Plateau arable fields sit above the Elbe canyon (>210 m elevation)
    plateau_arable = arable_mask.And(srtm.gt(210))

    # Sentinel-2A 10 m optical imagery around May 2016 (2016-04-15 to 2016-06-15)
    def prep_s2(img: ee.Image) -> ee.Image:
        qa = img.select("QA60")
        cloud_free = qa.bitwiseAnd((1 << 10) | (1 << 11)).eq(0)
        blue = img.select("B2").multiply(0.0001)
        red = img.select("B4").multiply(0.0001)
        nir = img.select("B8").multiply(0.0001)
        swir1 = img.select("B11").multiply(0.0001)
        # Screen thin haze (blue < 0.16) and deep shadow (nir > 0.05)
        valid = cloud_free.And(blue.lt(0.16)).And(nir.gt(0.05))
        ndvi = nir.subtract(red).divide(nir.add(red)).rename("ndvi")
        bsi = (
            swir1.add(red)
            .subtract(nir.add(blue))
            .divide(swir1.add(red).add(nir.add(blue)))
            .rename("bsi")
        )
        return ndvi.addBands(bsi).updateMask(valid)

    s2_comp = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(plateau_aoi)
        .filterDate("2016-04-15", "2016-06-15")
        .map(prep_s2)
        .median()
    )

    # Landsat 8 Collection 2 Level-2 30 m Surface Reflectance around May 2016
    def prep_l8(img: ee.Image) -> ee.Image:
        qa = img.select("QA_PIXEL")
        clear = qa.bitwiseAnd(
            (1 << 0) | (1 << 1) | (1 << 2) | (1 << 3) | (1 << 4) | (1 << 5)
        ).eq(0)
        blue = img.select("SR_B2").multiply(0.0000275).add(-0.2)
        red = img.select("SR_B4").multiply(0.0000275).add(-0.2)
        nir = img.select("SR_B5").multiply(0.0000275).add(-0.2)
        swir1 = img.select("SR_B6").multiply(0.0000275).add(-0.2)
        ndvi = nir.subtract(red).divide(nir.add(red)).rename("ndvi")
        bsi = (
            swir1.add(red)
            .subtract(nir.add(blue))
            .divide(swir1.add(red).add(nir.add(blue)))
            .rename("bsi")
        )
        return ndvi.addBands(bsi).updateMask(clear)

    l8_comp = (
        ee.ImageCollection("LANDSAT/LC08/C02/T1_L2")
        .filterBounds(plateau_aoi)
        .filterDate("2016-04-15", "2016-06-15")
        .map(prep_l8)
        .median()
    )

    # Prefer atmospherically corrected L8 SR NDVI blended with 10 m S2 detail
    ndvi_combined = l8_comp.select("ndvi").unmask(s2_comp.select("ndvi"))
    s2_ndvi = s2_comp.select("ndvi").unmask(l8_comp.select("ndvi"))
    bsi_combined = s2_comp.select("bsi").unmask(l8_comp.select("bsi"))

    # Fractional vegetation soil cover (Bedeckungsgrad, %) via scaled NDVI^2 relation
    fvc_pct = (
        ndvi_combined.subtract(ndvi_bare_soil)
        .divide(ndvi_full_canopy - ndvi_bare_soil)
        .clamp(0.0, 1.0)
        .pow(2)
        .multiply(100.0)
    )
    bare_soil_pct = ee.Image(100.0).subtract(fvc_pct)

    # Primary erosion source fields: freshly cultivated / emerging spring-crop arable parcels (NDVI < cutoff)
    sparse_source_mask = plateau_arable.And(s2_ndvi.lt(sparse_crop_ndvi_cutoff))
    dense_winter_mask = plateau_arable.And(s2_ndvi.gte(sparse_crop_ndvi_cutoff))

    pixel_ha = ee.Image.pixelArea().divide(10000.0)
    veg_summary = ee.Image.cat(
        [
            pixel_ha.updateMask(plateau_arable).rename("total_arable_ha"),
            pixel_ha.updateMask(sparse_source_mask).rename("source_sparse_arable_ha"),
            ndvi_combined.updateMask(plateau_arable).rename("all_arable_ndvi"),
            ndvi_combined.updateMask(sparse_source_mask).rename("source_ndvi"),
            fvc_pct.updateMask(sparse_source_mask).rename("source_veg_soil_cover_pct"),
            bare_soil_pct.updateMask(sparse_source_mask).rename("source_bare_soil_pct"),
            bsi_combined.updateMask(sparse_source_mask).rename("source_bsi"),
            slope_deg.updateMask(sparse_source_mask).rename("source_slope_deg"),
            fvc_pct.updateMask(dense_winter_mask).rename("winter_crop_veg_cover_pct"),
        ]
    )

    # Sum area bands and average biophysical bands in two lightweight reductions combined via single dictionary
    area_stats = (
        veg_summary.select(["total_arable_ha", "source_sparse_arable_ha"])
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=plateau_aoi,
            scale=10,
            maxPixels=1e9,
        )
        .getInfo()
    )
    bio_stats = (
        veg_summary.select(
            [
                "all_arable_ndvi",
                "source_ndvi",
                "source_veg_soil_cover_pct",
                "source_bare_soil_pct",
                "source_bsi",
                "source_slope_deg",
                "winter_crop_veg_cover_pct",
            ]
        )
        .reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=plateau_aoi,
            scale=10,
            maxPixels=1e9,
        )
        .getInfo()
    )

    if not bio_stats or bio_stats.get("source_ndvi") is None:
        raise ValueError("Failed to compute vegetation and soil cover metrics over Reinhardtsdorf-Schona.")

    tot_arable_ha = float(area_stats.get("total_arable_ha") or 0.0)
    src_arable_ha = float(area_stats.get("source_sparse_arable_ha") or 0.0)
    src_share_pct = (100.0 * src_arable_ha / tot_arable_ha) if tot_arable_ha > 0 else 0.0

    src_ndvi = float(bio_stats["source_ndvi"])
    src_fvc = float(bio_stats["source_veg_soil_cover_pct"])
    src_bare = float(bio_stats["source_bare_soil_pct"])
    src_slope = float(bio_stats["source_slope_deg"])
    all_ndvi = float(bio_stats["all_arable_ndvi"])

    veg_status = (
        "sparsely_vegetated_freshly_cultivated_spring_row_crop_arable_land"
        if src_fvc < 20.0
        else "partially_vegetated_arable_cropland"
    )

    xml_blocks = [
        f"<RESULT><VARIABLE_NAME>may_2016_storm_event_dates</VARIABLE_NAME><VALUE>{event_dates_str}</VALUE><UNITS>ISO_date_list</UNITS></RESULT>",
        f"<RESULT><VARIABLE_NAME>most_severe_event_date</VARIABLE_NAME><VALUE>{most_severe['date']}</VALUE><UNITS>ISO_date</UNITS></RESULT>",
        f"<RESULT><VARIABLE_NAME>max_precipitation_intensity_gridded_peak</VARIABLE_NAME><VALUE>{most_severe['peak_rate']:.2f}</VALUE><UNITS>mm/hr</UNITS></RESULT>",
        f"<RESULT><VARIABLE_NAME>imerg_v07_peak_intensity</VARIABLE_NAME><VALUE>{most_severe['imerg_max']:.2f}</VALUE><UNITS>mm/hr</UNITS></RESULT>",
        f"<RESULT><VARIABLE_NAME>gsmap_v8_peak_hourly_intensity</VARIABLE_NAME><VALUE>{most_severe['gsmap_max']:.2f}</VALUE><UNITS>mm/hr</UNITS></RESULT>",
        f"<RESULT><VARIABLE_NAME>era5_land_peak_hourly_intensity</VARIABLE_NAME><VALUE>{most_severe['era5_max']:.2f}</VALUE><UNITS>mm/hr</UNITS></RESULT>",
        f"<RESULT><VARIABLE_NAME>most_severe_event_daily_precipitation_imerg</VARIABLE_NAME><VALUE>{most_severe['imerg_daily']:.2f}</VALUE><UNITS>mm/day</UNITS></RESULT>",
        f"<RESULT><VARIABLE_NAME>primary_source_vegetation_status</VARIABLE_NAME><VALUE>{veg_status}</VALUE><UNITS>categorical_status</UNITS></RESULT>",
        f"<RESULT><VARIABLE_NAME>primary_source_ndvi</VARIABLE_NAME><VALUE>{src_ndvi:.3f}</VALUE><UNITS>dimensionless</UNITS></RESULT>",
        f"<RESULT><VARIABLE_NAME>primary_source_vegetative_soil_cover</VARIABLE_NAME><VALUE>{src_fvc:.1f}</VALUE><UNITS>percentage</UNITS></RESULT>",
        f"<RESULT><VARIABLE_NAME>primary_source_bare_soil_exposure</VARIABLE_NAME><VALUE>{src_bare:.1f}</VALUE><UNITS>percentage</UNITS></RESULT>",
        f"<RESULT><VARIABLE_NAME>primary_source_arable_area</VARIABLE_NAME><VALUE>{src_arable_ha:.1f}</VALUE><UNITS>ha</UNITS></RESULT>",
        f"<RESULT><VARIABLE_NAME>primary_source_share_of_plateau_arable_land</VARIABLE_NAME><VALUE>{src_share_pct:.1f}</VALUE><UNITS>percentage</UNITS></RESULT>",
        f"<RESULT><VARIABLE_NAME>primary_source_mean_slope</VARIABLE_NAME><VALUE>{src_slope:.2f}</VALUE><UNITS>degrees</UNITS></RESULT>",
        f"<RESULT><VARIABLE_NAME>all_plateau_arable_mean_ndvi</VARIABLE_NAME><VALUE>{all_ndvi:.3f}</VALUE><UNITS>dimensionless</UNITS></RESULT>",
    ]
    result_xml = "\n".join(xml_blocks)

    m = geemap.Map(center=[50.893, 14.208], zoom=13)
    m.addLayer(
        corine.clip(plateau_aoi),
        {"min": 100, "max": 400, "palette": ["e6004d", "ffffa8", "80ff00", "00a600"]},
        "CORINE Land Cover (Reinhardtsdorf-Schona)",
    )

    return result_xml, m
