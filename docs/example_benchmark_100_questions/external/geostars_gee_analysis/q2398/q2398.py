import ee
import geemap


def gee_main(
    corridor_scale_m: int = 5000,
    salt_lake_scale_m: int = 60,
    permafrost_min_elev_m: float = 4000.0,
) -> tuple[str, geemap.Map]:
    """Evaluate multi-epoch (2007-2009, 2015-2020, 2017-2021) permafrost thermal and
    active-layer seasonal/secular deformation proxies over the ~83,000 km2 northern
    Qinghai-Tibet Plateau corridor (Tuotuohe, Beiluhe, Wudaoliang, Salt Lake, Xidatan),
    alongside direct Salt Lake surface water and perilacustrine disturbed terrain expansion.
    """
    # Northern QTP permafrost corridor spanning Tuotuohe (92.44E,34.22N), Beiluhe (92.92E,34.82N),
    # Wudaoliang (93.08E,35.22N), Salt Lake (93.42E,35.53N), and Xidatan (94.13E,35.72N)
    qtp_corridor = ee.Geometry.Rectangle([91.38, 33.75, 94.82, 36.18])
    # Salt Lake (Yan Lake) proper basin excluding upstream Haidingnor Lake
    salt_lake_zone = ee.Geometry.Rectangle([93.24, 35.41, 93.65, 35.63])

    srtm = ee.Image("USGS/SRTMGL1_003").select("elevation")
    slope = ee.Terrain.slope(srtm)
    permafrost_mask = srtm.gte(permafrost_min_elev_m)

    corridor_area_km2 = (
        ee.Image.pixelArea()
        .divide(1e6)
        .updateMask(permafrost_mask)
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=qtp_corridor,
            scale=1000,
            maxPixels=1e10,
            bestEffort=True,
        )
        .get("area")
    )

    mod11 = ee.ImageCollection("MODIS/061/MOD11A2").filterBounds(qtp_corridor)
    era5 = ee.ImageCollection("ECMWF/ERA5_LAND/MONTHLY_AGGR").filterBounds(qtp_corridor)

    def prep_mod11(img: ee.Image) -> ee.Image:
        day_c = img.select("LST_Day_1km").multiply(0.02).subtract(273.15)
        night_c = img.select("LST_Night_1km").multiply(0.02).subtract(273.15)
        mean_c = day_c.add(night_c).multiply(0.5)
        tdd_8d = mean_c.max(0.0).multiply(8.0).rename("tdd_8d")
        fdd_8d = mean_c.min(0.0).abs().multiply(8.0).rename("fdd_8d")
        return ee.Image.cat([tdd_8d, fdd_8d])

    # Reference 2001-2006 pre-study thermal baseline for secular thaw-subsidence anomaly
    ref_mod11 = mod11.filterDate("2001-01-01", "2007-01-01").map(prep_mod11)
    ref_tdd_yr = ref_mod11.select("tdd_8d").sum().divide(6.0)
    ref_fdd_yr = ref_mod11.select("fdd_8d").sum().divide(6.0)
    ref_stefan_ratio = ref_tdd_yr.sqrt().divide(ref_fdd_yr.sqrt().max(10.0))

    def build_year_img(yr_obj) -> ee.Image:
        yr = ee.Number(yr_obj).toInt()
        yr_mod = mod11.filterDate(ee.Date.fromYMD(yr, 1, 1), ee.Date.fromYMD(yr.add(1), 1, 1)).map(prep_mod11)
        tdd = yr_mod.select("tdd_8d").sum().rename("tdd")
        fdd = yr_mod.select("fdd_8d").sum().rename("fdd")
        sqrt_tdd = tdd.sqrt()

        # ERA5-Land peak thaw (Aug-Sep) soil temperature and volumetric soil water
        era5_thaw = era5.filterDate(ee.Date.fromYMD(yr, 8, 1), ee.Date.fromYMD(yr, 10, 1)).mean()
        t1 = era5_thaw.select("soil_temperature_level_1").subtract(273.15)
        t2 = era5_thaw.select("soil_temperature_level_2").subtract(273.15)
        t3 = era5_thaw.select("soil_temperature_level_3").subtract(273.15)
        t4 = era5_thaw.select("soil_temperature_level_4").subtract(273.15)

        w1 = era5_thaw.select("volumetric_soil_water_layer_1")
        w2 = era5_thaw.select("volumetric_soil_water_layer_2")
        w3 = era5_thaw.select("volumetric_soil_water_layer_3")
        w4 = era5_thaw.select("volumetric_soil_water_layer_4")

        # Active-layer unfrozen water column (mm) across top ~1.8 m permafrost active layer
        thawed_water_col_mm = (
            w1.multiply(70.0).multiply(t1.gt(0.0))
            .add(w2.multiply(210.0).multiply(t2.gt(0.0)))
            .add(w3.multiply(720.0).multiply(t3.gt(0.0)))
            .add(w4.multiply(800.0).multiply(t4.divide(2.5).clamp(0.0, 1.0)))
        )

        # Ice-water 9.05% phase-change volume strain modulated by local 1 km Stefan sqrt(TDD)
        stefan_mod = sqrt_tdd.divide(35.0).clamp(0.35, 1.6)
        seasonal_def_mm = (
            thawed_water_col_mm.multiply(0.0905)
            .multiply(stefan_mod)
            .rename("seasonal_def_mm")
        )

        # Hydrothermal secular velocity proxy (mm/yr): negative for net thaw consolidation when
        # Stefan thaw/freeze ratio exceeds baseline on ice-rich low-slope (<8 deg) sediments;
        # slight positive frost heave allowed in cold high-elevation accumulation zones
        stefan_ratio = sqrt_tdd.divide(fdd.sqrt().max(10.0))
        thermal_imbalance = stefan_ratio.subtract(ref_stefan_ratio)
        ice_rich_factor = w3.divide(0.25).clamp(0.4, 1.8).multiply(
            ee.Image(1.3).subtract(slope.divide(25.0).clamp(0.0, 0.8))
        )
        vel_proxy_mm_yr = (
            thermal_imbalance.multiply(-32.0)
            .subtract(w3.multiply(8.5))
            .multiply(ice_rich_factor)
            .rename("vel_mm_yr")
        )

        return (
            ee.Image.cat([tdd, seasonal_def_mm, vel_proxy_mm_yr])
            .toFloat()
            .set("year", yr)
        )

    unique_years = ee.List([2007, 2008, 2009, 2015, 2016, 2017, 2018, 2019, 2020, 2021])
    yearly_col = ee.ImageCollection.fromImages(unique_years.map(build_year_img))

    def epoch_stats(start_yr: int, end_yr: int) -> ee.Dictionary:
        col = yearly_col.filter(
            ee.Filter.And(ee.Filter.gte("year", start_yr), ee.Filter.lte("year", end_yr))
        )
        epoch_img = col.mean().updateMask(permafrost_mask)
        return epoch_img.reduceRegion(
            reducer=ee.Reducer.mean().combine(
                ee.Reducer.percentile([1, 5, 95, 99]), sharedInputs=True
            ),
            geometry=qtp_corridor,
            scale=corridor_scale_m,
            maxPixels=1e9,
            bestEffort=True,
        )

    corridor_info = ee.Dictionary(
        {
            "corridor_area_km2": corridor_area_km2,
            "ep_07_09": epoch_stats(2007, 2009),
            "ep_15_20": epoch_stats(2015, 2020),
            "ep_17_21": epoch_stats(2017, 2021),
        }
    ).getInfo()

    # Salt Lake (Yan Lake) direct water expansion & projection-independent 1.5 km shore disturbance buffer
    gsw = ee.ImageCollection("JRC/GSW1_4/YearlyHistory").filterBounds(salt_lake_zone)

    def salt_lake_water_mask(start_yr: int, end_yr: int) -> ee.Image:
        # Use permanent lake water (waterClass == 3) to isolate main Salt Lake body from ephemeral stream puddles
        return (
            gsw.filter(ee.Filter.calendarRange(start_yr, end_yr, "year"))
            .map(lambda img: img.select("waterClass").eq(3))
            .max()
            .unmask(0)
        )

    w_07_09 = salt_lake_water_mask(2007, 2009)
    w_15_20 = salt_lake_water_mask(2015, 2020)
    w_17_21 = salt_lake_water_mask(2017, 2021)

    shore_kernel = ee.Kernel.euclidean(radius=1500, units="meters")
    dist_07_09 = w_07_09.reproject("EPSG:3857", None, 60).selfMask().distance(shore_kernel, False)
    dist_15_20 = w_15_20.reproject("EPSG:3857", None, 60).selfMask().distance(shore_kernel, False)
    dist_17_21 = w_17_21.reproject("EPSG:3857", None, 60).selfMask().distance(shore_kernel, False)

    low_relief_shore = slope.lt(5.0).And(srtm.lt(4520.0))
    perilac_07_09 = dist_07_09.lte(1500.0).unmask(0).And(w_07_09.Not()).And(low_relief_shore)
    perilac_15_20 = dist_15_20.lte(1500.0).unmask(0).And(w_15_20.Not()).And(low_relief_shore)
    perilac_17_21 = dist_17_21.lte(1500.0).unmask(0).And(w_17_21.Not()).And(low_relief_shore)

    s1 = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(salt_lake_zone)
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .select("VV")
    )
    s1_early = s1.filterDate("2015-08-01", "2016-09-15").mean()
    s1_late = s1.filterDate("2020-08-01", "2021-09-15").mean()
    s1_disturbed_shore = (
        s1_late.subtract(s1_early).abs().gt(1.5).And(w_17_21.Not()).And(low_relief_shore)
    )

    km2_img = ee.Image.pixelArea().divide(1e6)
    sl_stats = (
        ee.Image.cat(
            [
                km2_img.updateMask(w_07_09).rename("water_07_09_km2"),
                km2_img.updateMask(w_15_20).rename("water_15_20_km2"),
                km2_img.updateMask(w_17_21).rename("water_17_21_km2"),
                km2_img.updateMask(perilac_07_09).rename("perilac_07_09_km2"),
                km2_img.updateMask(perilac_15_20).rename("perilac_15_20_km2"),
                km2_img.updateMask(perilac_17_21).rename("perilac_17_21_km2"),
                km2_img.updateMask(s1_disturbed_shore).rename("s1_disturbed_shore_km2"),
            ]
        )
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=salt_lake_zone,
            scale=salt_lake_scale_m,
            maxPixels=1e9,
            bestEffort=True,
        )
        .getInfo()
    )

    if corridor_info is None or sl_stats is None:
        raise ValueError("Failed to retrieve northern QTP permafrost GEE statistics.")

    e1 = corridor_info["ep_07_09"]
    e2 = corridor_info["ep_15_20"]
    e3 = corridor_info["ep_17_21"]

    if e1.get("vel_mm_yr_mean") is None:
        raise ValueError("Empty velocity proxy reduction over QTP corridor.")

    w07 = float(sl_stats["water_07_09_km2"])
    w15 = float(sl_stats["water_15_20_km2"])
    w17 = float(sl_stats["water_17_21_km2"])
    p07 = float(sl_stats["perilac_07_09_km2"])
    p15 = float(sl_stats["perilac_15_20_km2"])
    p17 = float(sl_stats["perilac_17_21_km2"])
    s1_dist = float(sl_stats["s1_disturbed_shore_km2"])

    results_list = [
        ("evaluated_permafrost_corridor_area_km2", round(float(corridor_info["corridor_area_km2"]), 1), "km^2"),
        ("proxy_velocity_2007_2009_p01", round(float(e1["vel_mm_yr_p1"]), 2), "mm/year"),
        ("proxy_velocity_2007_2009_p99", round(float(e1["vel_mm_yr_p99"]), 2), "mm/year"),
        ("proxy_velocity_2007_2009_mean", round(float(e1["vel_mm_yr_mean"]), 2), "mm/year"),
        ("proxy_velocity_2015_2020_p01", round(float(e2["vel_mm_yr_p1"]), 2), "mm/year"),
        ("proxy_velocity_2015_2020_p99", round(float(e2["vel_mm_yr_p99"]), 2), "mm/year"),
        ("proxy_velocity_2015_2020_mean", round(float(e2["vel_mm_yr_mean"]), 2), "mm/year"),
        ("proxy_velocity_2017_2021_p01", round(float(e3["vel_mm_yr_p1"]), 2), "mm/year"),
        ("proxy_velocity_2017_2021_p99", round(float(e3["vel_mm_yr_p99"]), 2), "mm/year"),
        ("proxy_velocity_2017_2021_mean", round(float(e3["vel_mm_yr_mean"]), 2), "mm/year"),
        ("proxy_mean_max_seasonal_deformation_2007_2009", round(float(e1["seasonal_def_mm_mean"]), 2), "mm"),
        ("proxy_mean_max_seasonal_deformation_2015_2020", round(float(e2["seasonal_def_mm_mean"]), 2), "mm"),
        ("proxy_mean_max_seasonal_deformation_2017_2021", round(float(e3["seasonal_def_mm_mean"]), 2), "mm"),
        ("modis_mean_thawing_degree_days_2007_2009", round(float(e1["tdd_mean"]), 1), "degC_days"),
        ("modis_mean_thawing_degree_days_2015_2020", round(float(e2["tdd_mean"]), 1), "degC_days"),
        ("modis_mean_thawing_degree_days_2017_2021", round(float(e3["tdd_mean"]), 1), "degC_days"),
        ("salt_lake_water_area_2007_2009", round(w07, 2), "km^2"),
        ("salt_lake_water_area_2015_2020", round(w15, 2), "km^2"),
        ("salt_lake_water_area_2017_2021", round(w17, 2), "km^2"),
        ("salt_lake_water_expansion_2007_2009_to_2017_2021", round(w17 - w07, 2), "km^2"),
        ("salt_lake_perilacustrine_disturbed_zone_2007_2009", round(p07, 2), "km^2"),
        ("salt_lake_perilacustrine_disturbed_zone_2015_2020", round(p15, 2), "km^2"),
        ("salt_lake_perilacustrine_disturbed_zone_2017_2021", round(p17, 2), "km^2"),
        ("salt_lake_perilacustrine_zone_expansion_2007_to_2021", round(p17 - p07, 2), "km^2"),
        ("salt_lake_perilacustrine_zone_expansion_2015_2020_to_2017_2021", round(p17 - p15, 2), "km^2"),
        ("salt_lake_s1_vv_disturbed_shore_area_2015_2021", round(s1_dist, 2), "km^2"),
    ]

    xml_blocks = [
        f"<RESULT>\n  <VARIABLE_NAME>{var_name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        for var_name, val, units in results_list
    ]
    result_xml = "\n".join(xml_blocks)

    m = geemap.Map()
    m.setCenter(93.44, 35.52, 9)
    m.addLayer(
        w_17_21.add(w_07_09).selfMask().clip(salt_lake_zone),
        {"min": 1, "max": 2, "palette": ["00ffff", "08519c"]},
        "Salt Lake Water Extent 2007-2021",
    )
    return result_xml, m
