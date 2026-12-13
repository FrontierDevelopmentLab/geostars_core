import ee
import geemap


def gee_main(
    landsat_ndsi_threshold: float = 0.40,
    modis_ndsi_threshold: float = 35.0,
    min_elevation_m: float = 1000.0,
    temporal_window_days: int = 4,
) -> tuple[str, geemap.Map]:
    """Evaluate 2013-2016 MODIS Terra+Aqua snow cover reconstruction accuracy over the French Alps against Landsat-8."""
    # Core French Alps massif (Vanoise, Maurienne, Tarentaise, Belledonne, Ecrins)
    aoi = ee.Geometry.Rectangle([6.25, 44.95, 6.85, 45.50])

    dem = ee.Image("USGS/SRTMGL1_003").select("elevation")
    alpine_mask = dem.gte(min_elevation_m)

    l8_base = (
        ee.ImageCollection("LANDSAT/LC08/C02/T1_L2")
        .filterBounds(aoi)
        .filterDate("2013-03-18", "2017-01-01")
    )
    # Sample balanced snow-season (Oct-Jun) and late-melt (Jul-Sep) low-cloud scenes across 2013-2016
    l8_snow_season = (
        l8_base.filter(ee.Filter.calendarRange(10, 6, "month"))
        .filter(ee.Filter.lt("CLOUD_COVER", 35))
        .limit(6, "CLOUD_COVER")
    )
    l8_summer = (
        l8_base.filter(ee.Filter.calendarRange(7, 9, "month"))
        .filter(ee.Filter.lt("CLOUD_COVER", 25))
        .limit(2, "CLOUD_COVER")
    )
    l8_eval = l8_snow_season.merge(l8_summer)

    mod10 = ee.ImageCollection("MODIS/061/MOD10A1").filterDate("2013-03-01", "2017-01-15").select(["NDSI_Snow_Cover"])
    myd10 = ee.ImageCollection("MODIS/061/MYD10A1").filterDate("2013-03-01", "2017-01-15").select(["NDSI_Snow_Cover"])

    def _evaluate_scene(l8_img: ee.Image) -> ee.Feature:
        t0 = ee.Date(l8_img.get("system:time_start")).update(hour=0, minute=0, second=0)
        t1 = t0.advance(1, "day")
        t_pre = t0.advance(-temporal_window_days, "day")
        t_post = t0.advance(temporal_window_days + 1, "day")

        # Landsat-8 C2 L2 clear mask (bits 1-4: dilated cloud, cirrus, cloud, shadow == 0) and reflectance scale
        qa = l8_img.select("QA_PIXEL")
        l8_clear = qa.bitwiseAnd(30).eq(0)
        green = l8_img.select("SR_B3").multiply(0.0000275).add(-0.2)
        swir1 = l8_img.select("SR_B6").multiply(0.0000275).add(-0.2)
        l8_ndsi = green.subtract(swir1).divide(green.add(swir1))
        ref_snow = (
            l8_ndsi.gte(landsat_ndsi_threshold)
            .And(green.gte(0.10))
            .updateMask(l8_clear)
            .updateMask(alpine_mask)
        )

        # Full spatio-temporal MODIS reconstruction: Terra d0 -> Aqua d0 -> +/-5d Terra+Aqua temporal mean
        terra_d0 = mod10.filterDate(t0, t1).mean()
        aqua_d0 = myd10.filterDate(t0, t1).mean()
        win_mean = mod10.filterDate(t_pre, t_post).merge(myd10.filterDate(t_pre, t_post)).mean()
        recon_ndsi = terra_d0.unmask(aqua_d0).unmask(win_mean)
        recon_snow = recon_ndsi.gte(modis_ndsi_threshold)

        # Simulated cloud-holdout reconstruction (withholding same-day Terra d0 completely)
        holdout_mean = (
            mod10.filterDate(t_pre, t0)
            .merge(mod10.filterDate(t1, t_post))
            .merge(myd10.filterDate(t_pre, t_post))
            .mean()
        )
        holdout_snow = holdout_mean.gte(modis_ndsi_threshold)

        valid_both = ref_snow.mask().And(recon_snow.mask())
        tp = ref_snow.eq(1).And(recon_snow.eq(1)).updateMask(valid_both).rename("tp")
        tn = ref_snow.eq(0).And(recon_snow.eq(0)).updateMask(valid_both).rename("tn")
        fp = ref_snow.eq(0).And(recon_snow.eq(1)).updateMask(valid_both).rename("fp")
        fn = ref_snow.eq(1).And(recon_snow.eq(0)).updateMask(valid_both).rename("fn")

        valid_hold = ref_snow.mask().And(holdout_snow.mask())
        h_tp = ref_snow.eq(1).And(holdout_snow.eq(1)).updateMask(valid_hold).rename("h_tp")
        h_tn = ref_snow.eq(0).And(holdout_snow.eq(0)).updateMask(valid_hold).rename("h_tn")
        h_fp = ref_snow.eq(0).And(holdout_snow.eq(1)).updateMask(valid_hold).rename("h_fp")
        h_fn = ref_snow.eq(1).And(holdout_snow.eq(0)).updateMask(valid_hold).rename("h_fn")

        # Also measure raw daily Terra completeness vs reconstructed completeness over alpine domain
        alpine_ones = ee.Image.constant(1).updateMask(alpine_mask).rename("alp_tot")
        terra_cov = terra_d0.mask().gt(0).updateMask(alpine_mask).rename("terra_cov")
        recon_cov = recon_ndsi.mask().gt(0).updateMask(alpine_mask).rename("recon_cov")

        stack = ee.Image.cat([tp, tn, fp, fn, h_tp, h_tn, h_fp, h_fn, alpine_ones, terra_cov, recon_cov])
        sums = stack.reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=aoi,
            scale=500,
            maxPixels=1e8,
            bestEffort=True,
        )
        return ee.Feature(None, sums)

    feats = l8_eval.map(_evaluate_scene).getInfo()["features"]
    if not feats:
        raise ValueError("No Landsat-8 validation scenes evaluated over the French Alps (2013-2016).")

    tot_tp = sum(float(f["properties"].get("tp") or 0.0) for f in feats)
    tot_tn = sum(float(f["properties"].get("tn") or 0.0) for f in feats)
    tot_fp = sum(float(f["properties"].get("fp") or 0.0) for f in feats)
    tot_fn = sum(float(f["properties"].get("fn") or 0.0) for f in feats)
    n_tot = tot_tp + tot_tn + tot_fp + tot_fn
    if n_tot <= 0:
        raise ValueError("Zero valid paired MODIS-Landsat pixels found over French Alps.")

    h_tp = sum(float(f["properties"].get("h_tp") or 0.0) for f in feats)
    h_tn = sum(float(f["properties"].get("h_tn") or 0.0) for f in feats)
    h_fp = sum(float(f["properties"].get("h_fp") or 0.0) for f in feats)
    h_fn = sum(float(f["properties"].get("h_fn") or 0.0) for f in feats)
    h_tot = h_tp + h_tn + h_fp + h_fn
    if h_tot <= 0:
        raise ValueError("Zero valid cloud-holdout validation pixels found.")

    alp_tot = sum(float(f["properties"].get("alp_tot") or 0.0) for f in feats)
    terra_cov = sum(float(f["properties"].get("terra_cov") or 0.0) for f in feats)
    recon_cov = sum(float(f["properties"].get("recon_cov") or 0.0) for f in feats)

    overall_acc_pct = 100.0 * (tot_tp + tot_tn) / n_tot
    holdout_acc_pct = 100.0 * (h_tp + h_tn) / h_tot
    f1_recon = (2.0 * tot_tp) / max(1.0, (2.0 * tot_tp + tot_fp + tot_fn))
    f1_holdout = (2.0 * h_tp) / max(1.0, (2.0 * h_tp + h_fp + h_fn))

    # Cohen's kappa for full reconstruction
    p_o = (tot_tp + tot_tn) / n_tot
    p_yes = ((tot_tp + tot_fn) / n_tot) * ((tot_tp + tot_fp) / n_tot)
    p_no = ((tot_tn + tot_fp) / n_tot) * ((tot_tn + tot_fn) / n_tot)
    p_e = p_yes + p_no
    kappa_recon = (p_o - p_e) / max(1e-9, (1.0 - p_e))

    recon_completeness_pct = 100.0 * recon_cov / max(1.0, alp_tot)
    raw_terra_completeness_pct = 100.0 * terra_cov / max(1.0, alp_tot)

    m = geemap.Map(center=[45.22, 6.58], zoom=9)
    m.addLayer(
        dem.clip(aoi),
        {"min": 500, "max": 3800, "palette": ["1a9850", "ffffbf", "d73027", "ffffff"]},
        "French Alps SRTM Elevation (m)",
    )

    result_xml = (
        f"<RESULT>"
        f"<VARIABLE_NAME>snow_reconstruction_overall_accuracy</VARIABLE_NAME>"
        f"<VALUE>{overall_acc_pct:.2f}</VALUE>"
        f"<UNITS>percentage</UNITS>"
        f"</RESULT>\n"
        f"<RESULT>"
        f"<VARIABLE_NAME>snow_reconstruction_cloud_holdout_accuracy</VARIABLE_NAME>"
        f"<VALUE>{holdout_acc_pct:.2f}</VALUE>"
        f"<UNITS>percentage</UNITS>"
        f"</RESULT>\n"
        f"<RESULT>"
        f"<VARIABLE_NAME>snow_reconstruction_f1_score</VARIABLE_NAME>"
        f"<VALUE>{f1_recon:.4f}</VALUE>"
        f"<UNITS>dimensionless</UNITS>"
        f"</RESULT>\n"
        f"<RESULT>"
        f"<VARIABLE_NAME>snow_reconstruction_cloud_holdout_f1_score</VARIABLE_NAME>"
        f"<VALUE>{f1_holdout:.4f}</VALUE>"
        f"<UNITS>dimensionless</UNITS>"
        f"</RESULT>\n"
        f"<RESULT>"
        f"<VARIABLE_NAME>snow_reconstruction_cohens_kappa</VARIABLE_NAME>"
        f"<VALUE>{kappa_recon:.4f}</VALUE>"
        f"<UNITS>dimensionless</UNITS>"
        f"</RESULT>\n"
        f"<RESULT>"
        f"<VARIABLE_NAME>reconstructed_spatial_completeness</VARIABLE_NAME>"
        f"<VALUE>{recon_completeness_pct:.2f}</VALUE>"
        f"<UNITS>percentage</UNITS>"
        f"</RESULT>\n"
        f"<RESULT>"
        f"<VARIABLE_NAME>raw_terra_clear_completeness</VARIABLE_NAME>"
        f"<VALUE>{raw_terra_completeness_pct:.2f}</VALUE>"
        f"<UNITS>percentage</UNITS>"
        f"</RESULT>\n"
        f"<RESULT>"
        f"<VARIABLE_NAME>evaluated_landsat8_scenes_count</VARIABLE_NAME>"
        f"<VALUE>{len(feats)}</VALUE>"
        f"<UNITS>scenes</UNITS>"
        f"</RESULT>"
    )
    return result_xml, m
