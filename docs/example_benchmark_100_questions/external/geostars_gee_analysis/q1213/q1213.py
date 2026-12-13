import math
import ee
import geemap


def _oriented_corridor(
    lon1: float,
    lat1: float,
    lon2: float,
    lat2: float,
    inland_m: float = 1800.0,
    offshore_m: float = 1800.0,
) -> ee.Geometry:
    """Build a shore-normal quadrilateral spanning from inland_m (SW) to offshore_m (NE)."""
    mean_lat_rad = math.radians(0.5 * (lat1 + lat2))
    m_per_deg_lon = 111320.0 * math.cos(mean_lat_rad)
    m_per_deg_lat = 111070.0

    dx = (lon2 - lon1) * m_per_deg_lon
    dy = (lat2 - lat1) * m_per_deg_lat
    length = math.hypot(dx, dy)
    if length <= 0:
        raise ValueError("Invalid alongshore endpoints with zero separation.")

    # Alongshore unit vector (NW -> SE) and seaward shore-normal unit vector (SW -> NE)
    tx, ty = dx / length, dy / length
    nx, ny = -ty, tx
    if nx < 0:
        nx, ny = -nx, -ny

    def shift(lon: float, lat: float, cross_m: float) -> list[float]:
        return [
            lon + (nx * cross_m) / m_per_deg_lon,
            lat + (ny * cross_m) / m_per_deg_lat,
        ]

    p1_in = shift(lon1, lat1, -inland_m)
    p2_in = shift(lon2, lat2, -inland_m)
    p2_out = shift(lon2, lat2, offshore_m)
    p1_out = shift(lon1, lat1, offshore_m)
    return ee.Geometry.Polygon([[p1_in, p2_in, p2_out, p1_out, p1_in]], None, False)


def _rank_elevation(elev_m: float) -> float:
    """Continuous 1-5 CVI vulnerability score for coastal elevation (lower = higher risk)."""
    # Gornitz / Adriatic low-coast thresholds: <1.5m -> 5, >12m -> 1
    score = 5.0 - 4.0 * ((elev_m - 1.5) / (12.0 - 1.5))
    return max(1.0, min(5.0, score))


def _rank_slope(tan_beta: float) -> float:
    """Continuous 1-5 CVI vulnerability score for foreshore slope (gentler = higher inundation risk)."""
    slope_pct = tan_beta * 100.0
    # <1.5% -> 5 (very high), >8.0% -> 1 (very low)
    score = 5.0 - 4.0 * ((slope_pct - 1.5) / (8.0 - 1.5))
    return max(1.0, min(5.0, score))


def _rank_shoreline_rate(rate_m_yr: float) -> float:
    """Continuous 1-5 CVI vulnerability score for shoreline change rate (erosion < 0 = higher risk)."""
    # <= -2.0 m/yr -> 5, -1 to +1 -> ~3, >= +2.0 m/yr -> 1
    score = 3.0 - 1.0 * rate_m_yr
    return max(1.0, min(5.0, score))


def _compute_cvi(elev_m: float, tan_beta: float, rate_m_yr: float, terrain_slope_deg: float) -> float:
    """Compute morphological Coastal Vulnerability Index from Gornitz/USGS formulation."""
    r_elev = _rank_elevation(elev_m)
    r_fslope = _rank_slope(tan_beta)
    r_tslope = _rank_slope(math.tan(math.radians(max(terrain_slope_deg, 0.1))))
    r_shore = _rank_shoreline_rate(rate_m_yr)
    return math.sqrt((r_elev * r_fslope * r_tslope * r_shore) / 4.0)


def gee_main(
    cloud_threshold: float = 30.0,
    coastal_buffer_m: float = 150.0,
    tidal_swash_range_m: float = 0.45,
    subpixel_index_span: float = 0.50,
) -> tuple[str, geemap.Map]:
    """Quantify 2019-2021 shoreline & foreshore slope changes and CVI on Molise beaches."""
    # Shore-normal corridors along the Molise Central Adriatic coast (Italy):
    # 1. Central sector of Campomarino beach (SE of Marina di Campomarino, NW of Nuova Cliternia)
    campomarino_aoi = _oriented_corridor(15.060, 41.960, 15.092, 41.943)
    # 2. Petacciato beach (Marina di Petacciato, NW of Termoli)
    petacciato_aoi = _oriented_corridor(14.854, 42.042, 14.886, 42.030)
    combined_aoi = ee.Geometry.BBox(14.83, 41.92, 15.12, 42.06)

    # Baseline permanent sea mask from JRC Global Surface Water (1984-2021)
    gsw = ee.Image("JRC/GSW1_4/GlobalSurfaceWater")
    baseline_sea = gsw.select("occurrence").gt(80).unmask(0)

    # Coastal strip within +/- coastal_buffer_m of the permanent Adriatic shoreline
    near_sea = baseline_sea.focalMax(radius=coastal_buffer_m, kernelType="circle", units="meters")
    deep_sea = baseline_sea.focalMin(radius=coastal_buffer_m, kernelType="circle", units="meters")
    dynamic_strip = near_sea.subtract(deep_sea).gt(0)

    # Narrow ~30 m shoreline ribbon to measure actual shoreline length inside each sector
    ribbon_out = baseline_sea.focalMax(radius=15.0, kernelType="circle", units="meters")
    ribbon_in = baseline_sea.focalMin(radius=15.0, kernelType="circle", units="meters")
    shore_ribbon = ribbon_out.subtract(ribbon_in).gt(0)

    # Backshore strip (30 m to 250 m inland of baseline sea) for elevation & terrain slope
    inland_250 = baseline_sea.focalMax(radius=250.0, kernelType="circle", units="meters")
    inland_30 = baseline_sea.focalMax(radius=30.0, kernelType="circle", units="meters")
    backshore_mask = inland_250.subtract(inland_30).gt(0).And(baseline_sea.eq(0))

    # Copernicus GLO-30 DEM (2024_1) elevation and per-tile terrain slope
    dem_col = ee.ImageCollection("COPERNICUS/DEM/GLO30_2024_1").filterBounds(combined_aoi)
    dem_elev = dem_col.select("DEM").mosaic()
    dem_slope = dem_col.map(lambda img: ee.Terrain.slope(img.select("DEM"))).mosaic()

    # Sentinel-2 L2A Harmonized cloud-masked coastal water index (NDWI + MNDWI average)
    def prep_s2(img: ee.Image) -> ee.Image:
        qa = img.select("QA60")
        qa_clear = qa.bitwiseAnd(1 << 10).eq(0).And(qa.bitwiseAnd(1 << 11).eq(0))
        scl = img.select("SCL")
        # Exclude cloud shadow (3), medium/high clouds (8, 9), cirrus (10), snow/ice (11)
        scl_clear = (
            scl.neq(3)
            .And(scl.neq(8))
            .And(scl.neq(9))
            .And(scl.neq(10))
            .And(scl.neq(11))
            .And(scl.neq(0))
        )
        mask = qa_clear.And(scl_clear)
        green = img.select("B3").multiply(0.0001)
        nir = img.select("B8").multiply(0.0001)
        swir1 = img.select("B11").multiply(0.0001)
        ndwi = green.subtract(nir).divide(green.add(nir))
        mndwi = green.subtract(swir1).divide(green.add(swir1))
        w_idx = ndwi.add(mndwi).multiply(0.5).rename("w_idx")
        return w_idx.updateMask(mask).copyProperties(img, ["system:time_start"])

    s2_raw = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(combined_aoi)
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", cloud_threshold))
    )

    s2_2019 = s2_raw.filterDate("2019-01-01", "2020-01-01").map(prep_s2)
    s2_2021 = s2_raw.filterDate("2021-01-01", "2022-01-01").map(prep_s2)

    # Annual median, 10th percentile (low-water), and 90th percentile (high-water) composites
    stats_2019 = s2_2019.reduce(ee.Reducer.percentile([10, 50, 90]))
    stats_2021 = s2_2021.reduce(ee.Reducer.percentile([10, 50, 90]))

    def subpixel_land_area(w_img: ee.Image) -> ee.Image:
        """Continuous sub-pixel dry-beach fraction integrated over pixel area inside dynamic_strip."""
        # w_idx < 0 is dry sand/land, w_idx > 0 is seawater; smooth ramp over subpixel_index_span
        land_frac = w_img.multiply(-1.0).divide(subpixel_index_span).add(0.5).clamp(0.0, 1.0)
        return land_frac.updateMask(dynamic_strip).multiply(ee.Image.pixelArea())

    stack = ee.Image.cat(
        [
            shore_ribbon.updateMask(shore_ribbon).multiply(ee.Image.pixelArea()).rename("ribbon_area"),
            subpixel_land_area(stats_2019.select("w_idx_p50")).rename("land_med_2019"),
            subpixel_land_area(stats_2021.select("w_idx_p50")).rename("land_med_2021"),
            subpixel_land_area(stats_2019.select("w_idx_p10")).rename("land_low_2019"),
            subpixel_land_area(stats_2019.select("w_idx_p90")).rename("land_high_2019"),
            subpixel_land_area(stats_2021.select("w_idx_p10")).rename("land_low_2021"),
            subpixel_land_area(stats_2021.select("w_idx_p90")).rename("land_high_2021"),
        ]
    )

    backshore_stack = ee.Image.cat(
        [
            dem_elev.updateMask(backshore_mask).rename("elev"),
            dem_slope.updateMask(backshore_mask).rename("tslope"),
        ]
    )

    payload = ee.Dictionary(
        {
            "n_2019": s2_2019.size(),
            "n_2021": s2_2021.size(),
            "campo_sums": stack.reduceRegion(
                reducer=ee.Reducer.sum(),
                geometry=campomarino_aoi,
                scale=10,
                maxPixels=1e10,
                bestEffort=True,
            ),
            "campo_means": backshore_stack.reduceRegion(
                reducer=ee.Reducer.mean(),
                geometry=campomarino_aoi,
                scale=30,
                maxPixels=1e10,
                bestEffort=True,
            ),
            "peta_sums": stack.reduceRegion(
                reducer=ee.Reducer.sum(),
                geometry=petacciato_aoi,
                scale=10,
                maxPixels=1e10,
                bestEffort=True,
            ),
            "peta_means": backshore_stack.reduceRegion(
                reducer=ee.Reducer.mean(),
                geometry=petacciato_aoi,
                scale=30,
                maxPixels=1e10,
                bestEffort=True,
            ),
        }
    ).getInfo()

    n_2019 = payload.get("n_2019", 0)
    n_2021 = payload.get("n_2021", 0)
    if not n_2019 or not n_2021:
        raise ValueError(f"Insufficient Sentinel-2 scenes: 2019={n_2019}, 2021={n_2021}")

    def parse_sector(sums: dict, means: dict, name: str) -> dict[str, float]:
        ribbon_area = sums.get("ribbon_area")
        if ribbon_area is None or ribbon_area <= 0:
            raise ValueError(f"Shoreline ribbon not detected inside {name} sector.")

        # Ribbon spans +/- 15 m around baseline shoreline -> total ribbon width = 30.0 m
        shore_len_m = float(ribbon_area) / 30.0

        # Mean net cross-shore shoreline displacement (m) from 2019 to 2021 (+ = accretion, - = erosion)
        net_change_m = (float(sums["land_med_2021"]) - float(sums["land_med_2019"])) / shore_len_m
        rate_m_yr = net_change_m / 2.0

        # Horizontal 10th-to-90th percentile waterline excursion width (m) and foreshore slope tan(beta)
        dx_2019 = max((float(sums["land_low_2019"]) - float(sums["land_high_2019"])) / shore_len_m, 1.0)
        dx_2021 = max((float(sums["land_low_2021"]) - float(sums["land_high_2021"])) / shore_len_m, 1.0)

        slope_2019 = tidal_swash_range_m / dx_2019
        slope_2021 = tidal_swash_range_m / dx_2021
        slope_change = slope_2021 - slope_2019
        slope_change_deg = math.degrees(math.atan(slope_2021)) - math.degrees(math.atan(slope_2019))
        slope_change_pct = (slope_change / slope_2019) * 100.0

        elev_m = float(means["elev"]) if means.get("elev") is not None else 2.0
        tslope_deg = float(means["tslope"]) if means.get("tslope") is not None else 1.5

        # Baseline 2019 CVI (neutral pre-change rate = 0) vs post-change 2019-2021 CVI
        cvi_2019 = _compute_cvi(elev_m, slope_2019, 0.0, tslope_deg)
        cvi_2021 = _compute_cvi(elev_m, slope_2021, rate_m_yr, tslope_deg)

        return {
            "shore_len_m": shore_len_m,
            "net_change_m": net_change_m,
            "rate_m_yr": rate_m_yr,
            "dx_2019": dx_2019,
            "dx_2021": dx_2021,
            "slope_2019": slope_2019,
            "slope_2021": slope_2021,
            "slope_change": slope_change,
            "slope_change_deg": slope_change_deg,
            "slope_change_pct": slope_change_pct,
            "elev_m": elev_m,
            "tslope_deg": tslope_deg,
            "cvi_2019": cvi_2019,
            "cvi_2021": cvi_2021,
            "cvi_change": cvi_2021 - cvi_2019,
        }

    campo = parse_sector(payload["campo_sums"], payload["campo_means"], "Campomarino")
    peta = parse_sector(payload["peta_sums"], payload["peta_means"], "Petacciato")
    cvi_diff_2021 = campo["cvi_2021"] - peta["cvi_2021"]

    results = [
        ("campomarino_net_shoreline_change_2019_2021", round(campo["net_change_m"], 3), "m"),
        ("campomarino_shoreline_change_rate_2019_2021", round(campo["rate_m_yr"], 3), "m/yr"),
        ("campomarino_foreshore_slope_2019", round(campo["slope_2019"], 5), "m/m"),
        ("campomarino_foreshore_slope_2021", round(campo["slope_2021"], 5), "m/m"),
        ("campomarino_foreshore_slope_change_2019_2021", round(campo["slope_change"], 5), "m/m"),
        ("campomarino_foreshore_slope_change_pct", round(campo["slope_change_pct"], 2), "percentage"),
        ("campomarino_foreshore_slope_change_deg", round(campo["slope_change_deg"], 4), "degrees"),
        ("petacciato_net_shoreline_change_2019_2021", round(peta["net_change_m"], 3), "m"),
        ("petacciato_shoreline_change_rate_2019_2021", round(peta["rate_m_yr"], 3), "m/yr"),
        ("petacciato_foreshore_slope_2019", round(peta["slope_2019"], 5), "m/m"),
        ("petacciato_foreshore_slope_2021", round(peta["slope_2021"], 5), "m/m"),
        ("petacciato_foreshore_slope_change_2019_2021", round(peta["slope_change"], 5), "m/m"),
        ("campomarino_backshore_elevation_mean", round(campo["elev_m"], 2), "m"),
        ("petacciato_backshore_elevation_mean", round(peta["elev_m"], 2), "m"),
        ("campomarino_coastal_vulnerability_index_2019", round(campo["cvi_2019"], 3), "dimensionless"),
        ("campomarino_coastal_vulnerability_index_2021", round(campo["cvi_2021"], 3), "dimensionless"),
        ("campomarino_coastal_vulnerability_change_2019_2021", round(campo["cvi_change"], 3), "dimensionless"),
        ("petacciato_coastal_vulnerability_index_2019", round(peta["cvi_2019"], 3), "dimensionless"),
        ("petacciato_coastal_vulnerability_index_2021", round(peta["cvi_2021"], 3), "dimensionless"),
        ("petacciato_coastal_vulnerability_change_2019_2021", round(peta["cvi_change"], 3), "dimensionless"),
        ("campomarino_minus_petacciato_cvi_difference_2021", round(cvi_diff_2021, 3), "dimensionless"),
    ]

    result_xml = "\n".join(
        f"<RESULT>\n  <VARIABLE_NAME>{name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{unit}</UNITS>\n</RESULT>"
        for name, val, unit in results
    )

    m = geemap.Map(center=[41.995, 14.975], zoom=11)

    return result_xml, m
