import math
import ee
import geemap


def _pearson_r_and_p(xs: list[float], ys: list[float]) -> tuple[float, float, float]:
    """Compute Pearson r, OLS slope (dy/dx), and two-tailed p-value."""
    n = len(xs)
    if n < 4 or len(ys) != n:
        raise ValueError("Insufficient paired samples for correlation analysis.")
    mx = sum(xs) / n
    my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    if sxx <= 0 or syy <= 0:
        return 0.0, 0.0, 1.0
    r = max(-1.0, min(1.0, sxy / math.sqrt(sxx * syy)))
    slope = sxy / sxx
    if abs(r) >= 0.999999:
        return r, slope, 0.0
    df = n - 2
    t_val = abs(r) * math.sqrt(df / (1.0 - r * r))
    z = t_val * (1.0 - 1.0 / (4.0 * df)) / math.sqrt(1.0 + (t_val * t_val) / (2.0 * df))
    p_two = math.erfc(z / math.sqrt(2.0))
    return r, slope, p_two


def _partial_r(y: list[float], x: list[float], z: list[float]) -> float:
    """Compute partial correlation r_{yx.z}."""
    ryx, _, _ = _pearson_r_and_p(x, y)
    ryz, _, _ = _pearson_r_and_p(z, y)
    rxz, _, _ = _pearson_r_and_p(z, x)
    denom = math.sqrt(max(1e-12, (1.0 - ryz * ryz) * (1.0 - rxz * rxz)))
    return max(-1.0, min(1.0, (ryx - ryz * rxz) / denom))


def gee_main(
    min_elev_m: float = 500.0,
    west_central_lon: float = 80.8,
    central_east_lon: float = 88.1,
    t_crit: float = 2.093,
    scale_regional_m: int = 5000,
    scale_wh_trend_m: int = 2000,
) -> tuple[str, geemap.Map]:
    """Quantify winter (Dec-Mar, 2004-2024) snow cover areas, climate relationships, and elevation trends across the Himalayas."""
    himalaya_corridor = ee.Geometry.Polygon(
        [
            [
                [72.5, 34.0],
                [74.5, 35.8],
                [78.5, 34.2],
                [81.0, 31.2],
                [85.0, 29.5],
                [88.2, 28.6],
                [92.5, 28.8],
                [97.5, 29.8],
                [97.5, 26.2],
                [88.2, 26.4],
                [80.8, 27.0],
                [75.0, 30.2],
                [72.5, 32.5],
                [72.5, 34.0],
            ]
        ]
    )
    wh_bbox = ee.Geometry.Rectangle([72.5, 29.5, 81.0, 35.9])

    # Load Himalayan terrestrial ecoregions (avoiding global 1M-vertex Rock & Ice multipolygon via >=3000m nival union)
    himalaya_ecos = (
        ee.FeatureCollection("RESOLVE/ECOREGIONS/2017")
        .filterBounds(himalaya_corridor)
        .filter(ee.Filter.stringContains("ECO_NAME", "Himalaya"))
    )
    eco_raster = himalaya_ecos.reduceToImage(["ECO_ID"], ee.Reducer.first()).gt(0).unmask(0)

    dem = ee.Image("USGS/SRTMGL1_003").select("elevation")
    corridor_mask = ee.Image.constant(1).clip(himalaya_corridor)
    himalaya_mask = (
        corridor_mask.gt(0)
        .And(dem.gte(min_elev_m))
        .And(eco_raster.Or(dem.gte(3000)))
    )

    lon = ee.Image.pixelLonLat().select("longitude")
    # 1 = Western Himalayas, 2 = Central Himalayas, 3 = Eastern Himalayas
    region_id = (
        ee.Image(0)
        .where(lon.lt(west_central_lon), 1)
        .where(lon.gte(west_central_lon).And(lon.lt(central_east_lon)), 2)
        .where(lon.gte(central_east_lon), 3)
        .updateMask(himalaya_mask)
        .rename("region_id")
    )

    pixel_area_km2 = ee.Image.pixelArea().divide(1e6)

    mod10a2 = (
        ee.ImageCollection("MODIS/061/MOD10A2")
        .filterDate("2003-11-25", "2024-04-05")
        .select("Maximum_Snow_Extent")
    )
    era5 = (
        ee.ImageCollection("ECMWF/ERA5_LAND/MONTHLY_AGGR")
        .filterDate("2003-12-01", "2024-04-01")
        .select(["temperature_2m", "total_precipitation_sum"])
    )

    def _prep_modis(img: ee.Image) -> ee.Image:
        mse = img.select("Maximum_Snow_Extent")
        snow = mse.eq(200).rename("snow")
        valid = mse.gte(25).And(mse.neq(50)).And(mse.neq(254)).rename("valid")
        return snow.addBands(valid)

    py_years = list(range(2004, 2025))
    regional_bands: list[ee.Image] = [pixel_area_km2.updateMask(himalaya_mask).rename("reg_area")]
    ols_stat_images: list[ee.Image] = []

    for y in py_years:
        start = f"{y - 1}-12-01"
        end = f"{y}-04-01"
        w_mod = mod10a2.filterDate(start, end).map(_prep_modis).sum()
        valid_cnt = w_mod.select("valid")
        scf = (
            w_mod.select("snow")
            .divide(valid_cnt)
            .updateMask(valid_cnt.gt(0))
            .updateMask(himalaya_mask)
        )

        w_era = era5.filterDate(start, end)
        # Convert Kelvin to degC and meters to mm
        t2m_c = w_era.select("temperature_2m").mean().subtract(273.15)
        pr_mm = w_era.select("total_precipitation_sum").sum().multiply(1000.0)

        regional_bands.extend(
            [
                scf.multiply(pixel_area_km2).rename(f"sca_{y}"),
                pixel_area_km2.updateMask(scf.mask()).rename(f"val_{y}"),
                t2m_c.multiply(pixel_area_km2).updateMask(himalaya_mask).rename(f"t_{y}"),
                pr_mm.multiply(pixel_area_km2).updateMask(himalaya_mask).rename(f"p_{y}"),
            ]
        )

        # Single-pass sufficient statistics for pixel-wise OLS over Western Himalayas (x = y - 2014, u = scf_pct - 50)
        x_val = float(y - 2014)
        u_img = scf.multiply(100.0).subtract(50.0)
        m_img = scf.mask()
        x_img = ee.Image.constant(x_val).toDouble().updateMask(m_img)
        one_img = ee.Image.constant(1.0).toDouble().updateMask(m_img)
        ols_stat_images.append(
            ee.Image.cat(
                [
                    one_img.rename("n"),
                    x_img.rename("sx"),
                    x_img.multiply(x_img).rename("sxx"),
                    u_img.toDouble().rename("su"),
                    u_img.toDouble().multiply(u_img).rename("suu"),
                    x_img.multiply(u_img).rename("sxu"),
                ]
            )
        )

    num_val_bands = len(regional_bands)
    regional_stack = ee.Image.cat(regional_bands + [region_id])

    # Aggregation 1 (single reduceRegion call for all 21 winters x 3 regions)
    reg_raw = regional_stack.reduceRegion(
        reducer=ee.Reducer.sum().repeat(num_val_bands).group(
            groupField=num_val_bands, groupName="region_id"
        ),
        geometry=himalaya_corridor,
        scale=scale_regional_m,
        maxPixels=1e10,
        bestEffort=True,
    ).getInfo()

    if not reg_raw or not reg_raw.get("groups"):
        raise ValueError("Empty regional winter snow/climate reduction returned from GEE.")

    # Pixel-wise OLS slope and two-tailed t-test over Western Himalayas (single pass)
    wh_mask = region_id.eq(1)
    ols_sums = ee.ImageCollection(ols_stat_images).sum().updateMask(wh_mask)
    n_obs = ols_sums.select("n")
    sx = ols_sums.select("sx")
    su = ols_sums.select("su")
    s_xx = ols_sums.select("sxx").subtract(sx.multiply(sx).divide(n_obs))
    s_yy = ols_sums.select("suu").subtract(su.multiply(su).divide(n_obs))
    s_xy = ols_sums.select("sxu").subtract(sx.multiply(su).divide(n_obs))
    y_bar = su.divide(n_obs).add(50.0)

    valid_trend = wh_mask.And(n_obs.gte(15)).And(s_xx.gt(0))
    slope_pct_yr = s_xy.divide(s_xx).updateMask(valid_trend).rename("slope_pct_yr")
    rss = s_yy.subtract(slope_pct_yr.multiply(s_xy)).max(0.0)
    se_slope = rss.divide(n_obs.subtract(2).multiply(s_xx)).sqrt().max(1e-6)
    t_stat = slope_pct_yr.divide(se_slope).updateMask(valid_trend)

    sig_neg = t_stat.lte(-t_crit).And(slope_pct_yr.lt(-1e-4)).updateMask(valid_trend)
    sig_pos = t_stat.gte(t_crit).And(slope_pct_yr.gt(1e-4)).updateMask(valid_trend)

    elev_zone = (
        ee.Image(0)
        .where(dem.gte(min_elev_m).And(dem.lt(2000)), 1)
        .where(dem.gte(2000).And(dem.lt(3000)), 2)
        .where(dem.gte(3000).And(dem.lt(4000)), 3)
        .where(dem.gte(4000).And(dem.lt(5000)), 4)
        .where(dem.gte(5000).And(dem.lt(6000)), 5)
        .where(dem.gte(6000), 6)
        .updateMask(valid_trend)
        .rename("elev_zone")
    )

    wh_stack = ee.Image.cat(
        [
            pixel_area_km2.updateMask(valid_trend).rename("zone_area"),
            y_bar.multiply(pixel_area_km2).updateMask(valid_trend).rename("scf_area"),
            slope_pct_yr.multiply(pixel_area_km2).updateMask(valid_trend).rename("slope_area"),
            sig_neg.multiply(pixel_area_km2).rename("signeg_area"),
            sig_pos.multiply(pixel_area_km2).rename("sigpos_area"),
            sig_neg.multiply(dem).multiply(pixel_area_km2).rename("signeg_elev_area"),
            sig_pos.multiply(dem).multiply(pixel_area_km2).rename("sigpos_elev_area"),
            elev_zone,
        ]
    )

    # Aggregation 2 (single reduceRegion call for Western Himalayas elevation zones)
    wh_raw = wh_stack.reduceRegion(
        reducer=ee.Reducer.sum().repeat(7).group(groupField=7, groupName="elev_zone"),
        geometry=wh_bbox,
        scale=scale_wh_trend_m,
        maxPixels=1e10,
        bestEffort=True,
    ).getInfo()

    if not wh_raw or not wh_raw.get("groups"):
        raise ValueError("Empty Western Himalayas elevation-trend reduction returned from GEE.")

    reg_names = {1: "western", 2: "central", 3: "eastern"}
    series = {
        k: {"year": py_years, "sca_km2": [], "scf_pct": [], "reg_area_km2": 0.0, "t2m_c": [], "pr_mm": []}
        for k in reg_names.values()
    }

    for g in reg_raw["groups"]:
        rid = int(g["region_id"])
        if rid not in reg_names:
            continue
        rname = reg_names[rid]
        sums = g["sum"]
        reg_area = sums[0]
        if reg_area <= 0:
            raise ValueError(f"Zero region area for {rname} Himalayas.")
        series[rname]["reg_area_km2"] = reg_area
        for idx, y in enumerate(py_years):
            base = 1 + idx * 4
            sca_raw = sums[base]
            val_a = sums[base + 1]
            t_a = sums[base + 2]
            p_a = sums[base + 3]
            if val_a <= 0:
                raise ValueError(f"Zero valid snow observations in {rname} Himalayas for {y}.")
            scf_frac = sca_raw / val_a
            series[rname]["sca_km2"].append(scf_frac * reg_area)
            series[rname]["scf_pct"].append(scf_frac * 100.0)
            series[rname]["t2m_c"].append(t_a / reg_area)
            series[rname]["pr_mm"].append(p_a / reg_area)

    results_blocks: list[str] = []

    def _emit(name: str, val: float | int, units: str) -> None:
        v_str = str(val) if isinstance(val, int) else f"{val:.4f}"
        results_blocks.append(
            f"<RESULT>\n  <VARIABLE_NAME>{name}</VARIABLE_NAME>\n  <VALUE>{v_str}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        )

    for rname in ["western", "central", "eastern"]:
        s = series[rname]
        scas = s["sca_km2"]
        scfs = s["scf_pct"]
        yrs = s["year"]
        t2ms = s["t2m_c"]
        prs = s["pr_mm"]
        if len(scas) != 21:
            raise ValueError(f"Incomplete winter series for {rname} Himalayas.")

        mean_sca = sum(scas) / 21.0
        mean_scf = sum(scfs) / 21.0
        max_idx = max(range(21), key=lambda i: scas[i])
        min_idx = min(range(21), key=lambda i: scas[i])

        r_pr, _, p_pr = _pearson_r_and_p(prs, scas)
        r_t2m, _, p_t2m = _pearson_r_and_p(t2ms, scas)
        pr_partial = _partial_r(scas, prs, t2ms)
        t2m_partial = _partial_r(scas, t2ms, prs)

        _emit(f"{rname}_himalayas_total_area", s["reg_area_km2"], "km^2")
        _emit(f"{rname}_himalayas_winter_mean_sca", mean_sca, "km^2")
        _emit(f"{rname}_himalayas_winter_mean_snow_fraction", mean_scf, "percentage")
        _emit(f"{rname}_himalayas_winter_max_sca", scas[max_idx], "km^2")
        _emit(f"{rname}_himalayas_winter_max_sca_year", yrs[max_idx], "year")
        _emit(f"{rname}_himalayas_winter_min_sca", scas[min_idx], "km^2")
        _emit(f"{rname}_himalayas_winter_min_sca_year", yrs[min_idx], "year")
        _emit(f"{rname}_himalayas_sca_precip_corr_r", r_pr, "dimensionless")
        _emit(f"{rname}_himalayas_sca_precip_pvalue", p_pr, "dimensionless")
        _emit(f"{rname}_himalayas_sca_precip_partial_r", pr_partial, "dimensionless")
        _emit(f"{rname}_himalayas_sca_temp_corr_r", r_t2m, "dimensionless")
        _emit(f"{rname}_himalayas_sca_temp_pvalue", p_t2m, "dimensionless")
        _emit(f"{rname}_himalayas_sca_temp_partial_r", t2m_partial, "dimensionless")

    tot_scas = [
        series["western"]["sca_km2"][i] + series["central"]["sca_km2"][i] + series["eastern"]["sca_km2"][i]
        for i in range(21)
    ]
    tot_max_i = max(range(21), key=lambda i: tot_scas[i])
    tot_min_i = min(range(21), key=lambda i: tot_scas[i])
    _emit("total_himalayas_winter_mean_sca", sum(tot_scas) / 21.0, "km^2")
    _emit("total_himalayas_winter_max_sca", tot_scas[tot_max_i], "km^2")
    _emit("total_himalayas_winter_max_sca_year", py_years[tot_max_i], "year")
    _emit("total_himalayas_winter_min_sca", tot_scas[tot_min_i], "km^2")
    _emit("total_himalayas_winter_min_sca_year", py_years[tot_min_i], "year")

    zone_labels = {
        1: "elev_500_2000m",
        2: "elev_2000_3000m",
        3: "elev_3000_4000m",
        4: "elev_4000_5000m",
        5: "elev_5000_6000m",
        6: "elev_gt_6000m",
    }
    total_wh_area = 0.0
    total_signeg_area = 0.0
    total_sigpos_area = 0.0
    total_signeg_elev_w = 0.0
    total_sigpos_elev_w = 0.0

    zone_parsed: dict[int, list[float]] = {}
    for g in wh_raw["groups"]:
        zid = int(g["elev_zone"])
        if zid not in zone_labels:
            continue
        vals = g["sum"]
        zone_parsed[zid] = vals
        z_area, _, _, sneg_a, spos_a, sneg_el, spos_el = vals
        total_wh_area += z_area
        total_signeg_area += sneg_a
        total_sigpos_area += spos_a
        total_signeg_elev_w += sneg_el
        total_sigpos_elev_w += spos_el

    for zid in sorted(zone_labels.keys()):
        if zid not in zone_parsed:
            continue
        zlabel = zone_labels[zid]
        z_area, scf_a, slp_a, sneg_a, spos_a, _, _ = zone_parsed[zid]
        if z_area <= 0:
            continue
        _emit(f"wh_{zlabel}_mean_scf", scf_a / z_area, "percentage")
        _emit(f"wh_{zlabel}_mean_trend_slope", slp_a / z_area, "pct_per_year")
        _emit(f"wh_{zlabel}_sig_decreasing_area", sneg_a, "km^2")
        _emit(f"wh_{zlabel}_sig_decreasing_pct_of_zone", (sneg_a / z_area) * 100.0, "percentage")
        _emit(
            f"wh_{zlabel}_share_of_all_wh_sig_decreasing",
            (sneg_a / max(1e-6, total_signeg_area)) * 100.0,
            "percentage",
        )
        _emit(f"wh_{zlabel}_sig_increasing_area", spos_a, "km^2")
        _emit(f"wh_{zlabel}_sig_increasing_pct_of_zone", (spos_a / z_area) * 100.0, "percentage")
        _emit(
            f"wh_{zlabel}_share_of_all_wh_sig_increasing",
            (spos_a / max(1e-6, total_sigpos_area)) * 100.0,
            "percentage",
        )

    _emit("wh_total_sig_decreasing_area", total_signeg_area, "km^2")
    _emit("wh_total_sig_decreasing_pct", (total_signeg_area / max(1e-6, total_wh_area)) * 100.0, "percentage")
    _emit(
        "wh_sig_decreasing_mean_elevation",
        total_signeg_elev_w / max(1e-6, total_signeg_area),
        "m",
    )
    _emit("wh_total_sig_increasing_area", total_sigpos_area, "km^2")
    _emit("wh_total_sig_increasing_pct", (total_sigpos_area / max(1e-6, total_wh_area)) * 100.0, "percentage")
    _emit(
        "wh_sig_increasing_mean_elevation",
        total_sigpos_elev_w / max(1e-6, total_sigpos_area),
        "m",
    )

    m = geemap.Map()
    m.setCenter(83.0, 30.0, 5)
    m.addLayer(region_id, {"min": 1, "max": 3, "palette": ["#1f77b4", "#2ca02c", "#ff7f0e"]}, "Himalayan Subregions")
    m.addLayer(y_bar, {"min": 0, "max": 100, "palette": ["#2b2b2b", "#6baed6", "#ffffff"]}, "WH Mean Winter SCF (%)")
    m.addLayer(
        slope_pct_yr,
        {"min": -1.5, "max": 1.5, "palette": ["#b2182b", "#f7f7f7", "#2166ac"]},
        "WH Winter SCF Trend (%/yr)",
    )

    result_xml = "\n".join(results_blocks)
    return result_xml, m
