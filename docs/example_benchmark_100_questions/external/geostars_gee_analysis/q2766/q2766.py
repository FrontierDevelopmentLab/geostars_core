import ee
import geemap


def gee_main(
    bloom_chla_threshold_mg_m3: float = 5.0,
    bloom_nflh_threshold: float = 0.05,
) -> tuple[str, geemap.Map]:
    """Analyze Hurricane Ian (Sept 2022) watershed runoff forcing, shelf upwelling SST cooling, and Karenia brevis red tide response."""
    watershed_aoi = ee.Geometry.BBox(-82.35, 26.45, -81.15, 28.15)
    shelf_bloom_aoi = ee.Geometry.BBox(-83.05, 26.00, -81.95, 27.35)

    # 1. ERA5-Land precipitation, freshwater runoff, and 10m wind stress during Hurricane Ian & 2-week aftermath
    era5 = ee.ImageCollection("ECMWF/ERA5_LAND/DAILY_AGGR")
    ian_2wk = era5.filterDate("2022-09-27", "2022-10-11")
    clim_2wk = (
        era5.filterDate("2019-09-27", "2019-10-11")
        .merge(era5.filterDate("2020-09-27", "2020-10-11"))
        .merge(era5.filterDate("2021-09-27", "2021-10-11"))
    )

    ian_precip_mm = ian_2wk.select("total_precipitation_sum").sum().multiply(1000.0).rename("precip_mm")
    ian_runoff_m = ian_2wk.select("runoff_sum").sum().rename("runoff_m")
    ian_surf_runoff_m = ian_2wk.select("surface_runoff_sum").sum().rename("surf_runoff_m")
    clim_runoff_m = clim_2wk.select("runoff_sum").sum().divide(3.0).rename("clim_runoff_m")

    pixel_m2 = ee.Image.pixelArea()
    watershed_dict = ee.Image.cat(
        [
            ian_precip_mm,
            ian_runoff_m.multiply(pixel_m2).divide(1e9).rename("runoff_km3"),
            ian_surf_runoff_m.multiply(pixel_m2).divide(1e9).rename("surf_runoff_km3"),
            clim_runoff_m.multiply(pixel_m2).divide(1e9).rename("clim_runoff_km3"),
        ]
    ).reduceRegion(
        reducer=ee.Reducer.mean().combine(ee.Reducer.sum(), sharedInputs=True),
        geometry=watershed_aoi,
        scale=10000,
        maxPixels=1e8,
        bestEffort=True,
    )

    ian_wind_dict = (
        era5.filterDate("2022-09-27", "2022-10-03")
        .select(["u_component_of_wind_10m", "v_component_of_wind_10m"])
        .mean()
        .reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=watershed_aoi,
            scale=10000,
            maxPixels=1e8,
            bestEffort=True,
        )
    )

    # 2. NOAA OISST v2.1 shelf cooling across West Florida Shelf (scale factor 0.01 degC)
    oisst = ee.ImageCollection("NOAA/CDR/OISST/V2_1")
    sst_pre = oisst.filterDate("2022-09-10", "2022-09-26").select("sst").mean().multiply(0.01)
    sst_post = oisst.filterDate("2022-09-29", "2022-10-07").select("sst").mean().multiply(0.01)
    sst_dict = ee.Image.cat(
        [
            sst_pre.rename("sst_pre"),
            sst_post.rename("sst_post"),
            sst_post.subtract(sst_pre).rename("sst_delta"),
        ]
    ).reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=shelf_bloom_aoi,
        scale=15000,
        maxPixels=1e8,
        bestEffort=True,
    )

    # 3. MODIS-Aqua Ocean Color (chlor_a in mg/m^3, nflh in mW cm^-2 um^-1 sr^-1) & JAXA GCOM-C SGLI CHLA
    modisa = ee.ImageCollection("NASA/OCEANDATA/MODIS-Aqua/L3SMI").filterBounds(shelf_bloom_aoi)
    pre_ian_oc = modisa.filterDate("2022-08-15", "2022-09-26").select(["chlor_a", "nflh"])
    post_ian_oc = modisa.filterDate("2022-10-01", "2023-04-30").select(["chlor_a", "nflh"])
    ref_nonstorm_oc = modisa.filterDate("2019-10-01", "2020-04-30").select(["chlor_a", "nflh"])

    pre_med = pre_ian_oc.median()
    post_p95 = post_ian_oc.reduce(ee.Reducer.percentile([95]))
    ref_p95 = ref_nonstorm_oc.reduce(ee.Reducer.percentile([95]))

    # Cloud-adjusted bloom duration fraction across the 212-day Oct 1 - Apr 30 red tide season
    def flag_bloom_obs(img: ee.Image) -> ee.Image:
        chla = img.select("chlor_a")
        nflh = img.select("nflh")
        valid = chla.mask().Or(nflh.mask())
        active = chla.unmask(0).gte(bloom_chla_threshold_mg_m3).Or(nflh.unmask(0).gte(bloom_nflh_threshold))
        return active.updateMask(valid).rename("bloom_frac")

    post_bloom_frac = post_ian_oc.map(flag_bloom_obs).mean()
    ref_bloom_frac = ref_nonstorm_oc.map(flag_bloom_obs).mean()

    oc_dict = ee.Image.cat(
        [
            pre_med.select("chlor_a").rename("pre_chla"),
            pre_med.select("nflh").rename("pre_nflh"),
            post_p95.select("chlor_a_p95").rename("post_chla_p95"),
            post_p95.select("nflh_p95").rename("post_nflh_p95"),
            ref_p95.select("chlor_a_p95").rename("ref_chla_p95"),
            ref_p95.select("nflh_p95").rename("ref_nflh_p95"),
            post_bloom_frac.rename("post_bfrac"),
            ref_bloom_frac.rename("ref_bfrac"),
        ]
    ).reduceRegion(
        reducer=ee.Reducer.mean()
        .combine(ee.Reducer.max(), sharedInputs=True)
        .combine(ee.Reducer.percentile([90]), sharedInputs=True),
        geometry=shelf_bloom_aoi,
        scale=4616,
        maxPixels=1e8,
        bestEffort=True,
    )

    jaxa_col = (
        ee.ImageCollection("JAXA/GCOM-C/L3/OCEAN/CHLA/V3")
        .filterBounds(shelf_bloom_aoi)
        .filter(ee.Filter.eq("SATELLITE_DIRECTION", "D"))
    )
    jaxa_pre = jaxa_col.filterDate("2022-08-15", "2022-09-26").select("CHLA_AVE").median().multiply(0.0016)
    jaxa_post_p95 = (
        jaxa_col.filterDate("2022-10-01", "2023-04-30")
        .select("CHLA_AVE")
        .reduce(ee.Reducer.percentile([95]))
        .multiply(0.0016)
    )
    jaxa_dict = ee.Image.cat([jaxa_pre.rename("jaxa_pre"), jaxa_post_p95.rename("jaxa_post_p95")]).reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=shelf_bloom_aoi,
        scale=4638,
        maxPixels=1e8,
        bestEffort=True,
    )

    # Single consolidated server-side evaluation to minimize Earth Engine QPS/concurrency
    all_out = ee.Dictionary(
        {
            "ws": watershed_dict,
            "wind": ian_wind_dict,
            "sst": sst_dict,
            "oc": oc_dict,
            "jaxa": jaxa_dict,
        }
    ).getInfo()

    ws = all_out.get("ws") or {}
    wind = all_out.get("wind") or {}
    sst = all_out.get("sst") or {}
    oc = all_out.get("oc") or {}
    jaxa = all_out.get("jaxa") or {}

    ian_precip_mean_mm = float(ws.get("precip_mm_mean") or 0.0)
    ian_runoff_km3 = float(ws.get("runoff_km3_sum") or 0.0)
    ian_surf_runoff_km3 = float(ws.get("surf_runoff_km3_sum") or 0.0)
    clim_runoff_km3 = float(ws.get("clim_runoff_km3_sum") or 0.0)
    runoff_amp_ratio = ian_runoff_km3 / max(clim_runoff_km3, 1e-4)

    u10_ms = float(wind.get("u_component_of_wind_10m") or 0.0)
    v10_ms = float(wind.get("v_component_of_wind_10m") or 0.0)

    sst_pre_c = float(sst.get("sst_pre") or 0.0)
    sst_post_c = float(sst.get("sst_post") or 0.0)
    sst_delta_c = float(sst.get("sst_delta") or 0.0)

    pre_chla = float(oc.get("pre_chla_mean") or 0.0)
    post_chla_p95_mean = float(oc.get("post_chla_p95_mean") or 0.0)
    post_chla_hotspot_max = float(oc.get("post_chla_p95_max") or 0.0)
    ref_chla_p95_mean = float(oc.get("ref_chla_p95_mean") or 0.0)

    pre_nflh = float(oc.get("pre_nflh_mean") or 0.0)
    post_nflh_p95_mean = float(oc.get("post_nflh_p95_mean") or 0.0)
    post_nflh_hotspot_max = float(oc.get("post_nflh_p95_max") or 0.0)
    ref_nflh_p95_mean = float(oc.get("ref_nflh_p95_mean") or 0.0)

    # 90th-percentile coastal plume bloom persistence over the 212-day Oct-Apr season
    post_bfrac_p90 = float(oc.get("post_bfrac_p90") or 0.0)
    ref_bfrac_p90 = float(oc.get("ref_bfrac_p90") or 0.0)
    bloom_duration_days = round(post_bfrac_p90 * 212.0)
    ref_bloom_duration_days = round(ref_bfrac_p90 * 212.0)

    jaxa_pre_chla = float(jaxa.get("jaxa_pre") or 0.0)
    jaxa_post_chla = float(jaxa.get("jaxa_post_p95") or 0.0)

    if post_chla_p95_mean <= 0 or pre_chla <= 0:
        raise ValueError("Invalid MODIS-Aqua chlorophyll-a values over West Florida Shelf.")

    chla_amp_vs_pre = post_chla_p95_mean / pre_chla
    chla_amp_vs_ref = post_chla_p95_mean / max(ref_chla_p95_mean, 0.1)
    nflh_amp_vs_pre = post_nflh_p95_mean / max(pre_nflh, 0.005)
    nflh_amp_vs_ref = post_nflh_p95_mean / max(ref_nflh_p95_mean, 0.005)

    result_xml = f"""<RESULT>
  <VARIABLE_NAME>watershed_two_week_precipitation_mm</VARIABLE_NAME>
  <VALUE>{ian_precip_mean_mm:.1f}</VALUE>
  <UNITS>mm</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>watershed_two_week_total_runoff_km3</VARIABLE_NAME>
  <VALUE>{ian_runoff_km3:.3f}</VALUE>
  <UNITS>km^3</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>watershed_two_week_surface_runoff_km3</VARIABLE_NAME>
  <VALUE>{ian_surf_runoff_km3:.3f}</VALUE>
  <UNITS>km^3</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>watershed_runoff_amplification_vs_climatology</VARIABLE_NAME>
  <VALUE>{runoff_amp_ratio:.2f}</VALUE>
  <UNITS>dimensionless</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>storm_mean_u10_wind_ms</VARIABLE_NAME>
  <VALUE>{u10_ms:.2f}</VALUE>
  <UNITS>m/s</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>storm_mean_v10_wind_ms</VARIABLE_NAME>
  <VALUE>{v10_ms:.2f}</VALUE>
  <UNITS>m/s</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>shelf_sst_pre_ian_degc</VARIABLE_NAME>
  <VALUE>{sst_pre_c:.2f}</VALUE>
  <UNITS>degC</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>shelf_sst_post_ian_degc</VARIABLE_NAME>
  <VALUE>{sst_post_c:.2f}</VALUE>
  <UNITS>degC</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>shelf_sst_storm_cooling_degc</VARIABLE_NAME>
  <VALUE>{sst_delta_c:.2f}</VALUE>
  <UNITS>degC</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>pre_ian_shelf_chla_mg_m3</VARIABLE_NAME>
  <VALUE>{pre_chla:.2f}</VALUE>
  <UNITS>mg/m^3</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>post_ian_shelf_p95_chla_mg_m3</VARIABLE_NAME>
  <VALUE>{post_chla_p95_mean:.2f}</VALUE>
  <UNITS>mg/m^3</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>post_ian_coastal_hotspot_peak_chla_mg_m3</VARIABLE_NAME>
  <VALUE>{post_chla_hotspot_max:.2f}</VALUE>
  <UNITS>mg/m^3</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>jaxa_sgli_post_ian_p95_chla_mg_m3</VARIABLE_NAME>
  <VALUE>{jaxa_post_chla:.2f}</VALUE>
  <UNITS>mg/m^3</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>jaxa_sgli_pre_ian_chla_mg_m3</VARIABLE_NAME>
  <VALUE>{jaxa_pre_chla:.2f}</VALUE>
  <UNITS>mg/m^3</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>chla_amplification_factor_vs_prestorm</VARIABLE_NAME>
  <VALUE>{chla_amp_vs_pre:.2f}</VALUE>
  <UNITS>dimensionless</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>chla_amplification_factor_vs_nonstorm_year</VARIABLE_NAME>
  <VALUE>{chla_amp_vs_ref:.2f}</VALUE>
  <UNITS>dimensionless</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>post_ian_p95_nflh_mw_cm2_um_sr</VARIABLE_NAME>
  <VALUE>{post_nflh_p95_mean:.4f}</VALUE>
  <UNITS>mW cm^-2 um^-1 sr^-1</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>post_ian_hotspot_peak_nflh_mw_cm2_um_sr</VARIABLE_NAME>
  <VALUE>{post_nflh_hotspot_max:.4f}</VALUE>
  <UNITS>mW cm^-2 um^-1 sr^-1</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>nflh_amplification_factor_vs_prestorm</VARIABLE_NAME>
  <VALUE>{nflh_amp_vs_pre:.2f}</VALUE>
  <UNITS>dimensionless</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>nflh_amplification_factor_vs_nonstorm_year</VARIABLE_NAME>
  <VALUE>{nflh_amp_vs_ref:.2f}</VALUE>
  <UNITS>dimensionless</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>post_ian_bloom_duration_days</VARIABLE_NAME>
  <VALUE>{bloom_duration_days}</VALUE>
  <UNITS>days</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>reference_nonstorm_bloom_duration_days</VARIABLE_NAME>
  <VALUE>{ref_bloom_duration_days}</VALUE>
  <UNITS>days</UNITS>
</RESULT>"""

    m = geemap.Map()
    m.setCenter(-82.45, 26.65, 8)
    m.addLayer(
        post_p95.select("chlor_a_p95").clip(shelf_bloom_aoi),
        {"min": 0.5, "max": 25.0, "palette": ["000080", "00ffff", "ffff00", "ff0000"]},
        "Post-Ian 95th Percentile Chl-a (mg/m^3)",
    )
    return result_xml, m
