"""GEE pipeline for q4025: Mongolian Plateau vegetation greenness vs drought severity (2000-2010)."""

import math
import ee
import geemap


def _pearson_r(xs: list[float], ys: list[float]) -> float:
    """Compute Pearson correlation coefficient between two equal-length series."""
    n = len(xs)
    if n < 3 or len(ys) != n:
        raise ValueError(f"Insufficient paired observations for correlation (n={n}).")
    mx = sum(xs) / n
    my = sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    den_x = sum((x - mx) ** 2 for x in xs)
    den_y = sum((y - my) ** 2 for y in ys)
    if den_x <= 0.0 or den_y <= 0.0:
        raise ValueError("Zero variance encountered when computing correlation.")
    return num / math.sqrt(den_x * den_y)


def _zscores(xs: list[float]) -> list[float]:
    """Compute sample standardized anomalies (Z-scores, ddof=1)."""
    n = len(xs)
    if n < 2:
        raise ValueError("At least two observations required for Z-scores.")
    mean_x = sum(xs) / n
    std_x = math.sqrt(sum((x - mean_x) ** 2 for x in xs) / (n - 1))
    if std_x <= 0.0:
        raise ValueError("Zero standard deviation in vegetation series.")
    return [(x - mean_x) / std_x for x in xs]


def gee_main(
    start_year: int = 2000,
    end_year: int = 2010,
    gs_start_month: int = 5,
    gs_end_month: int = 9,
    reduction_scale_m: int = 10000,
) -> tuple[str, geemap.Map]:
    """Quantify NDVI-drought correlations and standardized NDVI anomaly peaks across Mongolian Plateau biomes."""
    plateau_bbox = ee.Geometry.Rectangle([87.5, 37.0, 126.5, 52.5])

    # 1. Load Outer Mongolia (Mongolia ADM0) and Inner Mongolia (China ADM1)
    gaul0 = ee.FeatureCollection("FAO/GAUL_SIMPLIFIED_500m/2015/level0")
    outer_mongolia_fc = gaul0.filter(ee.Filter.eq("ADM0_NAME", "Mongolia"))

    gaul1 = ee.FeatureCollection("FAO/GAUL_SIMPLIFIED_500m/2025/level1")
    inner_mongolia_fc = gaul1.filter(ee.Filter.eq("ISO3_CODE", "CHN")).filter(
        ee.Filter.Or(
            ee.Filter.stringContains("GAUL1_NAME", "Mongol"),
            ee.Filter.stringContains("DISP_EN", "Mongol"),
        )
    )

    # 2. Load terrestrial grassland (BIOME_NUM=8) and desert (BIOME_NUM=13) biomes
    ecoregions = ee.FeatureCollection("RESOLVE/ECOREGIONS/2017").filterBounds(plateau_bbox)
    grassland_fc = ecoregions.filter(ee.Filter.eq("BIOME_NUM", 8))
    desert_fc = ecoregions.filter(ee.Filter.eq("BIOME_NUM", 13))

    # Rasterize region (1=Outer Mongolia, 2=Inner Mongolia) and biome (1=Grassland, 2=Desert)
    region_img = (
        ee.Image(0)
        .byte()
        .paint(outer_mongolia_fc, 1)
        .paint(inner_mongolia_fc, 2)
    )
    biome_img = (
        ee.Image(0)
        .byte()
        .paint(grassland_fc, 1)
        .paint(desert_fc, 2)
    )
    valid_mask = region_img.gt(0).And(biome_img.gt(0))
    # Stratum codes: 11=OM Grassland, 12=OM Desert, 21=IM Grassland, 22=IM Desert
    stratum_img = region_img.multiply(10).add(biome_img).updateMask(valid_mask).rename("stratum")

    # 3. Load MODIS monthly 1 km NDVI (0.0001 scale, SummaryQA <= 1) and SPEI-06 drought index
    mod13 = (
        ee.ImageCollection("MODIS/061/MOD13A3")
        .filterDate(f"{start_year}-01-01", f"{end_year + 1}-01-01")
        .filterBounds(plateau_bbox)
    )
    spei_col = (
        ee.ImageCollection("CSIC/SPEI/2_11")
        .filterDate(f"{start_year}-01-01", f"{end_year + 1}-01-01")
    )

    ym_list = [
        (y, m_idx)
        for y in range(start_year, end_year + 1)
        for m_idx in range(gs_start_month, gs_end_month + 1)
    ]

    # Stack all 55 growing-season NDVI bands + 55 SPEI-06 bands + 1 area band + 1 stratum band
    # so GEE executes a SINGLE grouped reduceRegion call (avoiding concurrent aggregation limits).
    band_images = []
    for y, m_idx in ym_list:
        start_d = f"{y}-{m_idx:02d}-01"
        end_d = f"{y}-{m_idx + 1:02d}-01" if m_idx < 12 else f"{y + 1}-01-01"

        ndvi_raw = mod13.filterDate(start_d, end_d).first()
        qa = ndvi_raw.select("SummaryQA")
        ndvi = (
            ndvi_raw.select("NDVI")
            .multiply(0.0001)
            .updateMask(qa.lte(1))
            .rename(f"ndvi_{y}_{m_idx:02d}")
        )
        spei_img = (
            spei_col.filterDate(start_d, end_d)
            .first()
            .select(["SPEI_06_month"], [f"spei_{y}_{m_idx:02d}"])
        )
        band_images.append(ndvi)
        band_images.append(spei_img)

    num_ts_bands = len(band_images)  # 110 bands
    area_band = ee.Image.pixelArea().divide(1e6).rename("pixel_area_km2")
    full_stack = ee.Image.cat(band_images + [area_band, stratum_img])

    combined_reducer = (
        ee.Reducer.mean()
        .repeat(num_ts_bands)
        .combine(ee.Reducer.sum(), sharedInputs=False)
        .group(groupField=num_ts_bands + 1, groupName="stratum")
    )

    reduced = full_stack.reduceRegion(
        reducer=combined_reducer,
        geometry=plateau_bbox,
        scale=reduction_scale_m,
        maxPixels=1e10,
        bestEffort=True,
    ).getInfo()

    groups = reduced.get("groups", [])
    if not groups:
        raise ValueError("No grouped statistics returned from single-pass GEE reduction.")

    stratum_areas: dict[int, float] = {}
    monthly_data: dict[tuple[int, int], dict[int, tuple[float, float]]] = {ym: {} for ym in ym_list}

    for g in groups:
        code = int(g["stratum"])
        stratum_areas[code] = float(g["sum"])
        means = g["mean"]
        for idx_ym, ym in enumerate(ym_list):
            n_val = means[2 * idx_ym]
            s_val = means[2 * idx_ym + 1]
            if n_val is not None and s_val is not None:
                monthly_data[ym][code] = (float(n_val), float(s_val))

    for code in (11, 12, 21, 22):
        if stratum_areas.get(code, 0.0) <= 0.0:
            raise ValueError(f"Empty stratum {code}; check administrative/biome masks.")

    years = list(range(start_year, end_year + 1))
    strata_codes = {
        "om_grassland": 11,
        "om_desert": 12,
        "im_grassland": 21,
        "im_desert": 22,
    }

    # Annual growing-season series per stratum
    annual_ndvi: dict[str, list[float]] = {k: [] for k in strata_codes}
    annual_spei: dict[str, list[float]] = {k: [] for k in strata_codes}
    plateau_annual_ndvi: list[float] = []
    plateau_annual_spei: list[float] = []
    im_annual_ndvi: list[float] = []
    om_annual_ndvi: list[float] = []

    for y in years:
        for name, code in strata_codes.items():
            vals_n = [
                monthly_data[(y, m_idx)][code][0]
                for m_idx in range(gs_start_month, gs_end_month + 1)
                if code in monthly_data.get((y, m_idx), {})
            ]
            vals_s = [
                monthly_data[(y, m_idx)][code][1]
                for m_idx in range(gs_start_month, gs_end_month + 1)
                if code in monthly_data.get((y, m_idx), {})
            ]
            if not vals_n:
                raise ValueError(f"Missing growing-season data for {name} in {y}.")
            annual_ndvi[name].append(sum(vals_n) / len(vals_n))
            annual_spei[name].append(sum(vals_s) / len(vals_s))

        idx = len(plateau_annual_ndvi)
        tot_area = sum(stratum_areas[c] for c in (11, 12, 21, 22))
        plat_n = (
            annual_ndvi["om_grassland"][idx] * stratum_areas[11]
            + annual_ndvi["om_desert"][idx] * stratum_areas[12]
            + annual_ndvi["im_grassland"][idx] * stratum_areas[21]
            + annual_ndvi["im_desert"][idx] * stratum_areas[22]
        ) / tot_area
        plat_s = (
            annual_spei["om_grassland"][idx] * stratum_areas[11]
            + annual_spei["om_desert"][idx] * stratum_areas[12]
            + annual_spei["im_grassland"][idx] * stratum_areas[21]
            + annual_spei["im_desert"][idx] * stratum_areas[22]
        ) / tot_area
        plateau_annual_ndvi.append(plat_n)
        plateau_annual_spei.append(plat_s)

        im_area = stratum_areas[21] + stratum_areas[22]
        om_area = stratum_areas[11] + stratum_areas[12]
        im_annual_ndvi.append(
            (annual_ndvi["im_grassland"][idx] * stratum_areas[21] + annual_ndvi["im_desert"][idx] * stratum_areas[22])
            / im_area
        )
        om_annual_ndvi.append(
            (annual_ndvi["om_grassland"][idx] * stratum_areas[11] + annual_ndvi["om_desert"][idx] * stratum_areas[12])
            / om_area
        )

    # Monthly deseasonalized standardized NDVI anomalies (SVI) vs monthly SPEI-06 across 55 growing-season months
    monthly_svi_by_stratum: dict[str, list[float]] = {k: [] for k in strata_codes}
    monthly_spei_by_stratum: dict[str, list[float]] = {k: [] for k in strata_codes}
    plateau_monthly_svi: list[float] = []

    for name, code in strata_codes.items():
        m_stats: dict[int, tuple[float, float]] = {}
        for m_idx in range(gs_start_month, gs_end_month + 1):
            m_vals = [monthly_data[(y, m_idx)][code][0] for y in years]
            mu = sum(m_vals) / len(m_vals)
            sd = math.sqrt(sum((v - mu) ** 2 for v in m_vals) / (len(m_vals) - 1))
            m_stats[m_idx] = (mu, sd)
        for y, m_idx in ym_list:
            n_val, s_val = monthly_data[(y, m_idx)][code]
            mu, sd = m_stats[m_idx]
            monthly_svi_by_stratum[name].append((n_val - mu) / sd)
            monthly_spei_by_stratum[name].append(s_val)

    tot_area = sum(stratum_areas[c] for c in (11, 12, 21, 22))
    for m_idx in range(gs_start_month, gs_end_month + 1):
        plat_m_vals = []
        for y in years:
            val = sum(monthly_data[(y, m_idx)][c][0] * stratum_areas[c] for c in (11, 12, 21, 22)) / tot_area
            plat_m_vals.append(val)
        mu = sum(plat_m_vals) / len(plat_m_vals)
        sd = math.sqrt(sum((v - mu) ** 2 for v in plat_m_vals) / (len(plat_m_vals) - 1))
        for v in plat_m_vals:
            plateau_monthly_svi.append((v - mu) / sd)

    # Annual growing-season correlations (NDVI vs SPEI moisture index; note drought severity = -SPEI)
    r_im_grass = _pearson_r(annual_ndvi["im_grassland"], annual_spei["im_grassland"])
    r_im_desert = _pearson_r(annual_ndvi["im_desert"], annual_spei["im_desert"])
    r_om_grass = _pearson_r(annual_ndvi["om_grassland"], annual_spei["om_grassland"])
    r_om_desert = _pearson_r(annual_ndvi["om_desert"], annual_spei["om_desert"])
    r_plateau = _pearson_r(plateau_annual_ndvi, plateau_annual_spei)

    # Monthly growing-season correlations (n=55 months, SVI vs SPEI-06)
    r_im_grass_mo = _pearson_r(monthly_svi_by_stratum["im_grassland"], monthly_spei_by_stratum["im_grassland"])
    r_im_desert_mo = _pearson_r(monthly_svi_by_stratum["im_desert"], monthly_spei_by_stratum["im_desert"])
    r_om_grass_mo = _pearson_r(monthly_svi_by_stratum["om_grassland"], monthly_spei_by_stratum["om_grassland"])
    r_om_desert_mo = _pearson_r(monthly_svi_by_stratum["om_desert"], monthly_spei_by_stratum["om_desert"])

    # Standardized vegetation anomaly (Z-score) peaks during extreme dry vs wet years
    plat_z = _zscores(plateau_annual_ndvi)
    im_z = _zscores(im_annual_ndvi)
    om_z = _zscores(om_annual_ndvi)
    im_grass_z = _zscores(annual_ndvi["im_grassland"])
    im_desert_z = _zscores(annual_ndvi["im_desert"])
    om_grass_z = _zscores(annual_ndvi["om_grassland"])
    om_desert_z = _zscores(annual_ndvi["om_desert"])

    dry_idx = min(range(len(years)), key=lambda i: plat_z[i])
    wet_idx = max(range(len(years)), key=lambda i: plat_z[i])
    extreme_dry_year = years[dry_idx]
    extreme_wet_year = years[wet_idx]

    results = [
        ("inner_mongolia_grassland_ndvi_spei_r", round(r_im_grass, 4), "dimensionless"),
        ("inner_mongolia_desert_ndvi_spei_r", round(r_im_desert, 4), "dimensionless"),
        ("outer_mongolia_grassland_ndvi_spei_r", round(r_om_grass, 4), "dimensionless"),
        ("outer_mongolia_desert_ndvi_spei_r", round(r_om_desert, 4), "dimensionless"),
        ("mongolian_plateau_overall_ndvi_spei_r", round(r_plateau, 4), "dimensionless"),
        ("inner_mongolia_grassland_monthly_svi_spei_r", round(r_im_grass_mo, 4), "dimensionless"),
        ("inner_mongolia_desert_monthly_svi_spei_r", round(r_im_desert_mo, 4), "dimensionless"),
        ("outer_mongolia_grassland_monthly_svi_spei_r", round(r_om_grass_mo, 4), "dimensionless"),
        ("outer_mongolia_desert_monthly_svi_spei_r", round(r_om_desert_mo, 4), "dimensionless"),
        ("extreme_dry_year", extreme_dry_year, "year"),
        ("extreme_wet_year", extreme_wet_year, "year"),
        ("extreme_dry_year_plateau_svi_peak", round(min(plat_z), 4), "standard_deviations"),
        ("extreme_wet_year_plateau_svi_peak", round(max(plat_z), 4), "standard_deviations"),
        ("inner_mongolia_dry_year_svi_peak", round(min(im_z), 4), "standard_deviations"),
        ("inner_mongolia_wet_year_svi_peak", round(max(im_z), 4), "standard_deviations"),
        ("outer_mongolia_dry_year_svi_peak", round(min(om_z), 4), "standard_deviations"),
        ("outer_mongolia_wet_year_svi_peak", round(max(om_z), 4), "standard_deviations"),
        ("inner_mongolia_grassland_dry_svi_peak", round(min(im_grass_z), 4), "standard_deviations"),
        ("inner_mongolia_grassland_wet_svi_peak", round(max(im_grass_z), 4), "standard_deviations"),
        ("outer_mongolia_grassland_dry_svi_peak", round(min(om_grass_z), 4), "standard_deviations"),
        ("outer_mongolia_grassland_wet_svi_peak", round(max(om_grass_z), 4), "standard_deviations"),
        ("inner_mongolia_desert_dry_svi_peak", round(min(im_desert_z), 4), "standard_deviations"),
        ("inner_mongolia_desert_wet_svi_peak", round(max(im_desert_z), 4), "standard_deviations"),
        ("outer_mongolia_desert_dry_svi_peak", round(min(om_desert_z), 4), "standard_deviations"),
        ("outer_mongolia_desert_wet_svi_peak", round(max(om_desert_z), 4), "standard_deviations"),
        ("extreme_dry_monthly_plateau_svi_peak", round(min(plateau_monthly_svi), 4), "standard_deviations"),
        ("extreme_wet_monthly_plateau_svi_peak", round(max(plateau_monthly_svi), 4), "standard_deviations"),
    ]

    xml_blocks = []
    for var_name, val, units in results:
        xml_blocks.append(
            f"<RESULT>\n  <VARIABLE_NAME>{var_name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        )
    result_xml = "\n".join(xml_blocks)

    m = geemap.Map()
    m.centerObject(plateau_bbox, 4)
    mean_ndvi_vis = (
        mod13.filter(ee.Filter.calendarRange(gs_start_month, gs_end_month, "month"))
        .select("NDVI")
        .mean()
        .multiply(0.0001)
        .updateMask(valid_mask)
    )
    m.addLayer(
        stratum_img,
        {"min": 11, "max": 22, "palette": ["2ca25f", "feb24c", "006d2c", "bd0026"]},
        "Mongolian Plateau Region-Biome Strata",
    )
    m.addLayer(
        mean_ndvi_vis,
        {"min": 0.05, "max": 0.65, "palette": ["f7fcb9", "addd8e", "31a354", "006837"]},
        "Mean Growing-Season NDVI (2000-2010)",
    )

    return result_xml, m
