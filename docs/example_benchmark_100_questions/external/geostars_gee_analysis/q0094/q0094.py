import math
import ee
import geemap


def gee_main(
    steep_slope_deg: float = 15.0,
    ndvi_drop_threshold: float = -0.12,
    cband_wavelength_cm: float = 5.546576,
) -> tuple[str, geemap.Map]:
    """Quantify February 2019 hydro-geomorphic forcing, SAR viewing geometry,
    C-band interferometric vertical phase-aliasing limits, and surface disturbance
    across Limassol and Paphos districts, Cyprus.
    """
    # 1. Load Cyprus admin1 boundaries from FAO GAUL 2025 and extract Limassol & Paphos
    gaul1 = ee.FeatureCollection("FAO/GAUL_SIMPLIFIED_500m/2025/level1").filter(
        ee.Filter.eq("ISO3_CODE", "CYP")
    )
    limassol_fc = gaul1.filter(
        ee.Filter.inList("GAUL1_NAME", ["Limassol", "Lemesos", "Limassol District"])
    )
    paphos_fc = gaul1.filter(
        ee.Filter.inList("GAUL1_NAME", ["Paphos", "Pafos", "Paphos District"])
    )

    # Fallback spatial selection over SW Cyprus if romanization differs
    limassol_pt = ee.Geometry.Point([32.95, 34.78])
    paphos_pt = ee.Geometry.Point([32.52, 34.85])
    limassol_geom = ee.Algorithms.If(
        limassol_fc.size().gt(0),
        limassol_fc.geometry(),
        gaul1.filterBounds(limassol_pt).geometry(),
    )
    paphos_geom = ee.Algorithms.If(
        paphos_fc.size().gt(0),
        paphos_fc.geometry(),
        gaul1.filterBounds(paphos_pt).geometry(),
    )
    limassol_aoi = ee.Geometry(limassol_geom)
    paphos_aoi = ee.Geometry(paphos_geom)
    study_aoi = limassol_aoi.union(paphos_aoi, maxError=100)

    # 2. Copernicus 30m DEM terrain & steep landslide-prone hillslope mask
    dem_col = (
        ee.ImageCollection("COPERNICUS/DEM/GLO30_2024_1")
        .filterBounds(study_aoi)
        .select("DEM")
    )
    if dem_col.size().getInfo() == 0:
        raise ValueError("No Copernicus DEM tiles found over Limassol and Paphos.")
    dem = (
        dem_col.mosaic()
        .setDefaultProjection(crs="EPSG:32636", scale=30)
        .clip(study_aoi)
    )
    slope = ee.Terrain.slope(dem)
    steep_mask = slope.gte(steep_slope_deg)

    # 3. CHIRPS daily precipitation (mm/day): February 2019 & Dec 2018-Feb 2019 totals
    chirps_feb = (
        ee.ImageCollection("UCSB-CHG/CHIRPS/DAILY")
        .filterBounds(study_aoi)
        .filterDate("2019-02-01", "2019-03-01")
        .select("precipitation")
    )
    chirps_winter = (
        ee.ImageCollection("UCSB-CHG/CHIRPS/DAILY")
        .filterBounds(study_aoi)
        .filterDate("2018-12-01", "2019-03-01")
        .select("precipitation")
    )
    if chirps_feb.size().getInfo() == 0:
        raise ValueError("Empty CHIRPS collection for February 2019 in Cyprus.")

    feb_rain_img = chirps_feb.sum()
    winter_rain_img = chirps_winter.sum()

    # Feb climatological baseline (1989-2018) for anomaly context
    chirps_clim_feb = (
        ee.ImageCollection("UCSB-CHG/CHIRPS/DAILY")
        .filterBounds(study_aoi)
        .filterDate("1989-01-01", "2019-01-01")
        .filter(ee.Filter.calendarRange(2, 2, "month"))
        .select("precipitation")
        .sum()
        .divide(30.0)
    )

    # 4. Sentinel-1 IW GRD radar geometry & backscatter change across Feb 2019
    # Note: GEE hosts GRD backscatter intensity (dB), not SLC interferometric phase.
    s1_base = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(study_aoi)
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VH"))
    )
    s1_pre = s1_base.filterDate("2018-12-01", "2019-02-01")
    s1_feb = s1_base.filterDate("2019-02-01", "2019-03-01")
    s1_post = s1_base.filterDate("2019-03-01", "2019-04-15")

    s1_feb_count = s1_feb.size().getInfo()
    if s1_feb_count == 0:
        raise ValueError("No Sentinel-1 IW scenes found in February 2019 over SW Cyprus.")

    mean_angle_img = s1_feb.select("angle").mean()
    vv_abs_diff = (
        s1_post.select("VV").mean().subtract(s1_pre.select("VV").mean()).abs()
    ).updateMask(steep_mask)

    # 5. Sentinel-2 Level-2A SR (scale 0.0001) pre- vs post-Feb 2019 NDVI loss on steep slopes
    def mask_s2_sr(img: ee.Image) -> ee.Image:
        scl = img.select("SCL")
        valid = (
            scl.neq(3)
            .And(scl.neq(8))
            .And(scl.neq(9))
            .And(scl.neq(10))
            .And(scl.neq(11))
        )
        nir = img.select("B8").multiply(0.0001)
        red = img.select("B4").multiply(0.0001)
        ndvi = nir.subtract(red).divide(nir.add(red)).rename("NDVI")
        return ndvi.updateMask(valid)

    s2_pre = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(study_aoi)
        .filterDate("2018-10-01", "2019-01-31")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 50))
        .map(mask_s2_sr)
        .median()
    )
    s2_post = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(study_aoi)
        .filterDate("2019-03-01", "2019-05-15")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 50))
        .map(mask_s2_sr)
        .median()
    )
    ndvi_diff = s2_post.subtract(s2_pre).rename("ndvi_diff")
    # Candidate steep-slope bare-soil/landslide scar disturbance pixels
    disturbance_mask = (
        steep_mask.And(s2_pre.gt(0.25)).And(ndvi_diff.lt(ndvi_drop_threshold))
    )
    disturbance_area_ha_img = (
        ee.Image.pixelArea().divide(10000.0).updateMask(disturbance_mask).rename("dist_ha")
    )
    steep_area_km2_img = (
        ee.Image.pixelArea().divide(1e6).updateMask(steep_mask).rename("steep_km2")
    )

    # Server-side reductions
    rain_limassol = feb_rain_img.reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=limassol_aoi,
        scale=5566,
        maxPixels=1e9,
        bestEffort=True,
    ).get("precipitation")
    rain_paphos = feb_rain_img.reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=paphos_aoi,
        scale=5566,
        maxPixels=1e9,
        bestEffort=True,
    ).get("precipitation")
    rain_feb_study = feb_rain_img.reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=study_aoi,
        scale=5566,
        maxPixels=1e9,
        bestEffort=True,
    ).get("precipitation")
    rain_clim_feb_study = chirps_clim_feb.reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=study_aoi,
        scale=5566,
        maxPixels=1e9,
        bestEffort=True,
    ).get("precipitation")
    rain_winter_study = winter_rain_img.reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=study_aoi,
        scale=5566,
        maxPixels=1e9,
        bestEffort=True,
    ).get("precipitation")

    mean_slope_val = slope.reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=study_aoi,
        scale=90,
        maxPixels=1e9,
        bestEffort=True,
    ).get("slope")
    steep_km2_val = steep_area_km2_img.reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=study_aoi,
        scale=90,
        maxPixels=1e9,
        bestEffort=True,
    ).get("steep_km2")

    s1_angle_val = mean_angle_img.reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=study_aoi,
        scale=200,
        maxPixels=1e9,
        bestEffort=True,
    ).get("angle")
    vv_diff_val = vv_abs_diff.reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=study_aoi,
        scale=60,
        maxPixels=1e9,
        bestEffort=True,
    ).get("VV")
    dist_ha_val = disturbance_area_ha_img.reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=study_aoi,
        scale=30,
        maxPixels=1e9,
        bestEffort=True,
    ).get("dist_ha")

    summary = ee.Dictionary(
        {
            "rain_limassol": rain_limassol,
            "rain_paphos": rain_paphos,
            "rain_feb_study": rain_feb_study,
            "rain_clim_feb_study": rain_clim_feb_study,
            "rain_winter_study": rain_winter_study,
            "mean_slope": mean_slope_val,
            "steep_km2": steep_km2_val,
            "s1_angle": s1_angle_val,
            "vv_diff": vv_diff_val,
            "dist_ha": dist_ha_val,
        }
    ).getInfo()

    for k, v in summary.items():
        if v is None:
            raise ValueError(f"Reduction returned None for metric '{k}'.")

    inc_rad = math.radians(float(summary["s1_angle"]))
    cos_inc = math.cos(inc_rad)
    # C-band quarter-wavelength unambiguous step in LOS (lambda/4) projected to vertical
    cband_quarter_wave_vert_cm = (cband_wavelength_cm / 4.0) / cos_inc
    # Single 2*pi interferometric fringe vertical equivalent (lambda / (2 * cos(theta)))
    cband_fringe_vert_cm = (cband_wavelength_cm / 2.0) / cos_inc
    feb_rain_ratio_pct = (
        float(summary["rain_feb_study"]) / float(summary["rain_clim_feb_study"])
    ) * 100.0

    results = [
        ("feb2019_precip_limassol_mm", round(float(summary["rain_limassol"]), 2), "mm"),
        ("feb2019_precip_paphos_mm", round(float(summary["rain_paphos"]), 2), "mm"),
        ("feb2019_precip_anomaly_pct_of_normal", round(feb_rain_ratio_pct, 1), "percentage"),
        ("dec2018_feb2019_precip_sw_cyprus_mm", round(float(summary["rain_winter_study"]), 2), "mm"),
        ("mean_terrain_slope_deg", round(float(summary["mean_slope"]), 2), "degrees"),
        ("steep_hillslope_area_gt15deg_km2", round(float(summary["steep_km2"]), 2), "km^2"),
        ("feb2019_s1_iw_scene_count", int(s1_feb_count), "scenes"),
        ("mean_s1_incidence_angle_deg", round(float(summary["s1_angle"]), 2), "degrees"),
        ("cband_quarter_wave_vertical_aliasing_limit_cm", round(cband_quarter_wave_vert_cm, 2), "cm"),
        ("cband_single_fringe_vertical_ambiguity_cm", round(cband_fringe_vert_cm, 2), "cm"),
        ("mean_steep_slope_s1_vv_abs_change_db", round(float(summary["vv_diff"]), 3), "dB"),
        ("steep_slope_s2_ndvi_loss_area_ha", round(float(summary["dist_ha"]), 2), "ha"),
    ]

    xml_blocks = []
    for var_name, val, units in results:
        xml_blocks.append(
            f"<RESULT>\n"
            f"  <VARIABLE_NAME>{var_name}</VARIABLE_NAME>\n"
            f"  <VALUE>{val}</VALUE>\n"
            f"  <UNITS>{units}</UNITS>\n"
            f"</RESULT>"
        )
    result_xml = "\n".join(xml_blocks)

    m = geemap.Map(center=[34.82, 32.75], zoom=10)
    m.addLayer(study_aoi, {"color": "yellow"}, "Limassol & Paphos Districts")
    m.addLayer(
        slope.clip(study_aoi),
        {"min": 0, "max": 35, "palette": ["f7fcb9", "addd8e", "31a354", "006837"]},
        "Terrain Slope (deg)",
    )
    m.addLayer(
        feb_rain_img.clip(study_aoi),
        {"min": 80, "max": 220, "palette": ["deebf7", "6baed6", "08519c"]},
        "Feb 2019 CHIRPS Rainfall (mm)",
    )
    m.addLayer(
        vv_abs_diff.clip(study_aoi),
        {"min": 0, "max": 3.0, "palette": ["ffffff", "feb24c", "f03b20"]},
        "Steep-Slope S1 VV Abs Change (dB)",
    )
    return result_xml, m
