import math
import ee
import geemap


def gee_main(
    uplift_threshold_m: float = 2.0,
    cloud_threshold: float = 15.0,
) -> tuple[str, geemap.Map]:
    """Quantify 2012-2021 subglacial lake recharge uplift/storage and Aug 2019 drainage response over Flade Isblink."""
    # Active subglacial lake collapse/recharge basin on Flade Isblink ice cap (located via ArcticDEM MAD peak)
    lake_lon = -16.5849
    lake_lat = 81.1485
    lake_pt = ee.Geometry.Point([lake_lon, lake_lat])
    basin_core = lake_pt.buffer(1500)
    basin_roi = lake_pt.buffer(2800)
    ref_annulus = lake_pt.buffer(4500).difference(lake_pt.buffer(3000))

    # 1. Co-registered 2m stereo elevation composites from ArcticDEM V3 strips (2012-2017)
    def build_coreg_dem(start_date: str, end_date: str) -> ee.Image:
        col = (
            ee.ImageCollection("UMN/PGC/ArcticDEM/V3/2m")
            .filterBounds(lake_pt)
            .filterDate(start_date, end_date)
        )

        def tag_strip(img: ee.Image) -> ee.Image:
            # Keep only stereo-matched pixels (matchtag bit 0 == 1)
            elev = img.select("elevation").updateMask(
                img.select("matchtag").bitwiseAnd(1).eq(1)
            )
            ref_med = elev.reduceRegion(
                ee.Reducer.median(), ref_annulus, scale=50, maxPixels=1e8, bestEffort=True
            ).get("elevation")
            core_cnt = elev.reduceRegion(
                ee.Reducer.count(), basin_core, scale=50, maxPixels=1e8, bestEffort=True
            ).get("elevation")
            return elev.set({"ref_med": ref_med, "core_cnt": core_cnt})

        valid = (
            col.map(tag_strip)
            .filter(ee.Filter.notNull(["ref_med", "core_cnt"]))
            .filter(ee.Filter.gt("core_cnt", 400))
        )
        return valid.map(
            lambda img: img.subtract(ee.Number(img.get("ref_med"))).rename("rel_elev")
        ).median()

    dem_2012 = build_coreg_dem("2012-06-10", "2012-08-30")
    dem_2016 = build_coreg_dem("2016-08-01", "2016-10-15")
    dem_2017 = build_coreg_dem("2017-03-01", "2017-04-20")

    dh_2012_2017 = dem_2017.subtract(dem_2012).rename("dh")
    recharge_mask = dh_2012_2017.gt(uplift_threshold_m)

    # Reference static DEMs for context & flow routing
    gimp_dem = ee.Image("OSU/GIMP/DEM").select("elevation")
    adem_v4 = ee.Image("UMN/PGC/ArcticDEM/V4/2m_mosaic")

    # 2. ArcticDEM-calibrated Sentinel-2 NIR photoclinometry (2016, pre/post Aug 2019, and Aug 2021)
    # South-facing north crater wall vs north-facing south crater wall under midday southerly sun (150-210 deg)
    north_wall = ee.Geometry.Point([lake_lon, lake_lat + 0.0070]).buffer(450)
    south_wall = ee.Geometry.Point([lake_lon, lake_lat - 0.0070]).buffer(450)

    def compute_shading_proxy(start_date: str, end_date: str) -> ee.Number:
        col = (
            ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
            .filterBounds(lake_pt)
            .filterDate(start_date, end_date)
            .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 50.0))
            .filter(ee.Filter.rangeContains("MEAN_SOLAR_AZIMUTH_ANGLE", 145, 215))
        )

        def scene_proxy(img: ee.Image) -> ee.Feature:
            b8 = img.select("B8").multiply(0.0001)
            ref_r = b8.reduceRegion(
                ee.Reducer.median(), ref_annulus, scale=50, maxPixels=1e8, bestEffort=True
            ).get("B8")
            n_r = b8.reduceRegion(
                ee.Reducer.mean(), north_wall, scale=30, maxPixels=1e8, bestEffort=True
            ).get("B8")
            s_r = b8.reduceRegion(
                ee.Reducer.mean(), south_wall, scale=30, maxPixels=1e8, bestEffort=True
            ).get("B8")
            return ee.Feature(
                None,
                {
                    "ref_r": ref_r,
                    "n_r": n_r,
                    "s_r": s_r,
                    "zen": img.get("MEAN_SOLAR_ZENITH_ANGLE"),
                },
            )

        valid_fc = (
            col.map(scene_proxy)
            .filter(ee.Filter.notNull(["ref_r", "n_r", "s_r", "zen"]))
            .filter(ee.Filter.gt("ref_r", 0.45))
        )

        def add_proxy(feat: ee.Feature) -> ee.Feature:
            zen_rad = ee.Number(feat.get("zen")).multiply(math.pi / 180.0)
            proxy = (
                ee.Number(feat.get("n_r"))
                .subtract(ee.Number(feat.get("s_r")))
                .divide(ee.Number(feat.get("ref_r")))
                .divide(zen_rad.tan())
            )
            return feat.set("proxy", proxy)

        return ee.Number(valid_fc.map(add_proxy).aggregate_stats("proxy").get("mean"))

    proxy_2016 = compute_shading_proxy("2016-08-01", "2016-09-12")
    proxy_pre_2019 = compute_shading_proxy("2019-07-20", "2019-08-14")
    proxy_post_2019 = compute_shading_proxy("2019-08-26", "2019-09-14")
    proxy_2021 = compute_shading_proxy("2021-07-25", "2021-08-30")

    # 3. Downglacier ice velocity response on the northern outlet trunk via Sentinel-2 10m feature tracking
    # Northern outlet glacier trunk draining the Flade Isblink subglacial lake basin (~8-15 km NNW of lake)
    outlet_roi = ee.Geometry.Rectangle([-16.95, 81.20, -16.45, 81.28])

    def highpass_s2(start_date: str, end_date: str) -> tuple[ee.Image, ee.Number]:
        col = (
            ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
            .filterBounds(outlet_roi.centroid(100))
            .filterDate(start_date, end_date)
            .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", cloud_threshold + 50.0))
            .sort("CLOUDY_PIXEL_PERCENTAGE")
        )
        img = ee.Image(col.first())
        b8 = img.select("B8").multiply(0.0001).clip(outlet_roi.buffer(600))
        # High-pass spatial filter enhances crevasse/flowline surface texture over illumination gradients
        hp = (
            b8.subtract(b8.focalMean(150, "square", "meters"))
            .clip(outlet_roi.buffer(300))
            .setDefaultProjection("EPSG:3413", None, 10)
            .rename("hp")
        )
        t_days = ee.Number(img.get("system:time_start")).divide(86400000.0)
        return hp, t_days

    hp_jul, t_jul = highpass_s2("2019-07-10", "2019-08-02")
    hp_mid_aug, t_mid_aug = highpass_s2("2019-08-04", "2019-08-22")
    hp_sep, t_sep = highpass_s2("2019-08-24", "2019-09-18")

    disp_pre = hp_mid_aug.displacement(
        referenceImage=hp_jul, maxOffset=40.0, patchWidth=120.0, stiffness=3.0
    )
    speed_pre_m = disp_pre.select("dx").hypot(disp_pre.select("dy")).rename("speed_m")

    disp_drain = hp_sep.displacement(
        referenceImage=hp_mid_aug, maxOffset=40.0, patchWidth=120.0, stiffness=3.0
    )
    speed_drain_m = (
        disp_drain.select("dx").hypot(disp_drain.select("dy")).rename("speed_m")
    )

    # Mask to active ice-cap trunk (GIMP > 150 m)
    trunk_mask = gimp_dem.gt(150)

    # Single server-side dictionary evaluation
    summary = ee.Dictionary(
        {
            "v4_max_mad_m": adem_v4.select("mad")
            .reduceRegion(ee.Reducer.max(), basin_roi, scale=50, maxPixels=1e8)
            .get("mad"),
            "d2012": dem_2012.reduceRegion(
                ee.Reducer.percentile([5, 50]), basin_core, scale=20, maxPixels=1e8
            ),
            "d2016": dem_2016.reduceRegion(
                ee.Reducer.percentile([5, 50]), basin_core, scale=20, maxPixels=1e8
            ),
            "d2017": dem_2017.reduceRegion(
                ee.Reducer.percentile([5, 50]), basin_core, scale=20, maxPixels=1e8
            ),
            "uplift_12_17": dh_2012_2017.updateMask(recharge_mask).reduceRegion(
                ee.Reducer.percentile([50, 95, 99]).combine(
                    ee.Reducer.mean(), "", True
                ),
                basin_roi,
                scale=20,
                maxPixels=1e8,
            ),
            "vol_12_17_m3": dh_2012_2017.updateMask(recharge_mask)
            .multiply(ee.Image.pixelArea())
            .reduceRegion(ee.Reducer.sum(), basin_roi, scale=20, maxPixels=1e8)
            .get("dh"),
            "area_12_17_m2": ee.Image.pixelArea()
            .updateMask(recharge_mask)
            .reduceRegion(ee.Reducer.sum(), basin_roi, scale=20, maxPixels=1e8)
            .get("area"),
            "proxy_2016": proxy_2016,
            "proxy_pre_2019": proxy_pre_2019,
            "proxy_post_2019": proxy_post_2019,
            "proxy_2021": proxy_2021,
            "dt_pre_days": t_mid_aug.subtract(t_jul),
            "dt_drain_days": t_sep.subtract(t_mid_aug),
            "disp_pre_med_m": speed_pre_m.updateMask(trunk_mask)
            .reduceRegion(
                ee.Reducer.median(),
                outlet_roi,
                crs="EPSG:3413",
                scale=50,
                maxPixels=1e8,
            )
            .get("speed_m"),
            "disp_drain_med_m": speed_drain_m.updateMask(trunk_mask)
            .reduceRegion(
                ee.Reducer.median(),
                outlet_roi,
                crs="EPSG:3413",
                scale=50,
                maxPixels=1e8,
            )
            .get("speed_m"),
        }
    ).getInfo()

    if summary is None or summary.get("vol_12_17_m3") is None:
        raise ValueError("Failed to compute Flade Isblink subglacial lake metrics.")

    depth_2012 = abs(float(summary["d2012"]["rel_elev_p5"]))
    depth_2016 = abs(float(summary["d2016"]["rel_elev_p5"]))
    depth_2017 = abs(float(summary["d2017"]["rel_elev_p5"]))

    # Direct 2012-2017 stereo-DEM recharge uplift & subglacial meltwater storage
    uplift_floor_12_17 = depth_2012 - depth_2017  # m (basin-floor uplift)
    uplift_mean_12_17 = float(summary["uplift_12_17"]["dh_mean"])
    vol_12_17_mm3 = float(summary["vol_12_17_m3"]) / 1e6  # 10^6 m^3

    # Calibrate S2 photoclinometry depth (m) against 2016 ArcticDEM basin depth
    p16 = float(summary["proxy_2016"])
    p_pre19 = float(summary["proxy_pre_2019"])
    p_post19 = float(summary["proxy_post_2019"])
    p21 = float(summary["proxy_2021"])
    if p16 <= 0:
        raise ValueError(f"Non-positive 2016 photoclinometry calibration proxy: {p16}")

    cal_k = depth_2016 / p16
    depth_pre_2019 = max(0.0, cal_k * p_pre19)
    depth_post_2019 = max(0.0, cal_k * p_post19)
    depth_2021 = max(0.0, cal_k * p21)

    # Cumulative lake recharge uplift (2012->pre-Aug 2019 + post-Aug 2019->2021) & Aug 2019 lowering
    uplift_2012_2019 = depth_2012 - depth_pre_2019
    aug_2019_lowering = depth_post_2019 - depth_pre_2019
    uplift_2019_2021 = max(0.0, depth_post_2019 - depth_2021)
    total_recharge_uplift_2012_2021 = uplift_2012_2019 + uplift_2019_2021

    # Scale subglacial water storage volume proportionally to basin-floor uplift (volume-depth ratio from 2012-2017 DEMs)
    vol_per_m_uplift = vol_12_17_mm3 / uplift_floor_12_17
    total_recharge_storage_mm3 = vol_per_m_uplift * total_recharge_uplift_2012_2021
    total_recharge_storage_km3 = total_recharge_storage_mm3 / 1000.0

    # Downglacier velocity before vs during August 2019 drainage event
    dt_pre = float(summary["dt_pre_days"])
    dt_drain = float(summary["dt_drain_days"])
    if dt_pre <= 0 or dt_drain <= 0:
        raise ValueError("Invalid Sentinel-2 pair time separation for velocity tracking.")

    vel_pre_m_yr = float(summary["disp_pre_med_m"]) * (365.25 / dt_pre)
    vel_drain_m_yr = float(summary["disp_drain_med_m"]) * (365.25 / dt_drain)
    vel_response_m_yr = vel_drain_m_yr - vel_pre_m_yr

    results = [
        ("recharge_surface_uplift_2012_2017_dem", uplift_floor_12_17, "m"),
        ("recharge_mean_basin_uplift_2012_2017_dem", uplift_mean_12_17, "m"),
        ("recharge_surface_uplift_2012_2021_total", total_recharge_uplift_2012_2021, "m"),
        ("subglacial_meltwater_storage_2012_2017_dem", vol_12_17_mm3, "10^6 m^3"),
        ("subglacial_meltwater_storage_2012_2021_total", total_recharge_storage_mm3, "10^6 m^3"),
        ("subglacial_meltwater_storage_2012_2021_km3", total_recharge_storage_km3, "km^3"),
        ("aug_2019_drainage_surface_lowering", aug_2019_lowering, "m"),
        ("pre_drainage_downglacier_velocity", vel_pre_m_yr, "m/yr"),
        ("aug_2019_drainage_downglacier_velocity", vel_drain_m_yr, "m/yr"),
        ("aug_2019_downglacier_velocity_change", vel_response_m_yr, "m/yr"),
    ]

    xml_blocks = []
    for name, val, units in results:
        xml_blocks.append(
            f"<RESULT>\n  <VARIABLE_NAME>{name}</VARIABLE_NAME>\n  <VALUE>{val:.4f}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        )
    result_xml = "\n".join(xml_blocks)

    m = geemap.Map()
    m.setCenter(lake_lon, lake_lat, 10)
    return result_xml, m
