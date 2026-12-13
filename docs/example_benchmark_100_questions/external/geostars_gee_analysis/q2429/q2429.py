import math
import ee
import geemap


def gee_main(
    min_elev_m: float = 1000.0,
    max_elev_m: float = 1500.0,
    snow_albedo_threshold: float = 0.55,
    dark_zone_albedo_threshold: float = 0.451,
    high_impurity_albedo_threshold: float = 0.38,
    min_ice_albedo: float = 0.22,
    dry_cell_mass_ng: float = 0.56,
    scale_m: int = 300,
) -> tuple[str, geemap.Map]:
    """Retrieve late-August 2020 snow/ice grain radii and glacier algae mass mixing ratios across SW Greenland dark-zone impurity levels."""
    # South-west Greenland Ice Sheet ablation dark-zone sector (Kangerlussuaq / K-transect / S6 corridor, 66.5N-68.4N)
    sw_gis_aoi = ee.Geometry.Rectangle([-50.6, 66.5, -47.5, 68.4])

    gimp_mask = ee.Image("OSU/GIMP/2000_ICE_OCEAN_MASK")
    is_ice = gimp_mask.select("ice_mask").eq(1).And(gimp_mask.select("ocean_mask").eq(0))
    gimp_dem = ee.Image("OSU/GIMP/DEM").select("elevation")
    study_mask = is_ice.And(gimp_dem.gte(min_elev_m)).And(gimp_dem.lte(max_elev_m))

    s2_col = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(sw_gis_aoi)
        .filterDate("2020-08-18", "2020-09-01")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 50))
    )

    def _prep_s2(img: ee.Image) -> ee.Image:
        qa = img.select("QA60")
        qa_clear = qa.bitwiseAnd(1 << 10).eq(0).And(qa.bitwiseAnd(1 << 11).eq(0))
        scl = img.select("SCL")
        scl_clear = (
            scl.neq(1)
            .And(scl.neq(3))
            .And(scl.neq(8))
            .And(scl.neq(9))
            .And(scl.neq(10))
        )
        cld_clear = img.select("MSK_CLDPRB").lt(20)
        clear_mask = qa_clear.And(scl_clear).And(cld_clear)

        refl = img.select(["B2", "B3", "B4", "B5", "B7", "B8A", "B11", "B12"]).multiply(0.0001)
        sza_deg = ee.Number(img.get("MEAN_SOLAR_ZENITH_ANGLE"))
        mu0 = ee.Image.constant(sza_deg.multiply(math.pi / 180.0).cos()).toFloat().rename("mu0")
        return refl.addBands(mu0).updateMask(clear_mask)

    comp = s2_col.map(_prep_s2).median().updateMask(study_mask)

    b2 = comp.select("B2")
    b3 = comp.select("B3")
    b4 = comp.select("B4")
    b5 = comp.select("B5")
    b7 = comp.select("B7")
    b8a = comp.select("B8A")
    b11 = comp.select("B11")
    b12 = comp.select("B12")
    mu0 = comp.select("mu0")

    ndsi = b3.subtract(b11).divide(b3.add(b11).max(1e-4))
    # Supraglacial water index NDWI_ice = (B2 - B4) / (B2 + B4) (Yang & Smith 2013): exclude meltwater lakes/streams (>0.25)
    ndwi_ice = b2.subtract(b4).divide(b2.add(b4).max(1e-4))
    # Narrow-to-broadband shortwave albedo (Liang 2001; Ryan et al. 2019; Tedstone et al. 2017)
    albedo = (
        b2.multiply(0.356)
        .add(b4.multiply(0.130))
        .add(b8a.multiply(0.373))
        .add(b11.multiply(0.085))
        .add(b12.multiply(0.072))
        .subtract(0.0018)
    )

    valid_cryo = (
        study_mask.And(albedo.gte(min_ice_albedo))
        .And(b8a.gt(0.05))
        .And(b7.gt(b8a))
        .And(ndsi.gt(0.35))
        .And(ndwi_ice.lt(0.25))
    )

    # Surface classes stratified by broadband albedo (Tedstone et al. 2017; Ryan et al. 2019; Cook et al. 2020):
    # 1 = Low-impurity / clean bare ice (0.451 <= albedo <= 0.55)
    # 2 = Moderate-impurity dark-zone bare ice (0.38 <= albedo < 0.451)
    # 3 = High-impurity heavy dark-zone bare ice (0.22 <= albedo < 0.38)
    # 4 = Snow cover surface (albedo > 0.55)
    surf_class = (
        ee.Image(0)
        .where(albedo.gte(dark_zone_albedo_threshold).And(albedo.lte(snow_albedo_threshold)), 1)
        .where(albedo.gte(high_impurity_albedo_threshold).And(albedo.lt(dark_zone_albedo_threshold)), 2)
        .where(albedo.gte(min_ice_albedo).And(albedo.lt(high_impurity_albedo_threshold)), 3)
        .where(albedo.gt(snow_albedo_threshold), 4)
        .updateMask(valid_cryo)
        .rename("surf_class")
    )

    # Optical effective grain radius r_eff (um) via 2-band NIR Asymptotic Radiative Transfer (Kokhanovsky & Zege 2004)
    u_mu0 = mu0.multiply(2.0).add(1.0).multiply(3.0 / 7.0)
    u_muv = 1.2823
    art_k = u_mu0.multiply(u_muv * 5.9628 * 0.5942)
    log_nir_ratio = b7.divide(b8a).log().max(0.0)
    r_eff_um = (
        log_nir_ratio.divide(art_k)
        .pow(2.0)
        .multiply(1e6)
        .clamp(50.0, 5000.0)
        .updateMask(valid_cryo)
        .rename("r_eff_um")
    )

    # Visible surface impurity loading index: 490nm blue absorption depression below clean bare-ice reference (0.70 - B2)
    imp_idx = ee.Image.constant(0.70).subtract(b2).max(0.0).updateMask(valid_cryo)

    # Red-edge 2BDA = B5 (705 nm) / B4 (665 nm) glacier algae retrieval (Wang et al. 2018; Cook et al. 2020)
    two_bda = b5.divide(b4)
    algae_cells_ml = (
        two_bda.multiply(1.09e5)
        .subtract(9.82e4)
        .max(0.0)
        .where(two_bda.lt(0.94), 0.0)
        .where(surf_class.eq(4).And(two_bda.lt(1.0)), 0.0)
        .updateMask(valid_cryo)
    )
    algae_mmr_ng_g = algae_cells_ml.multiply(dry_cell_mass_ng).rename("algae_mmr_ng_g")

    pixel_area_km2 = ee.Image.pixelArea().divide(1e6).updateMask(valid_cryo)

    stack = ee.Image.cat(
        [
            pixel_area_km2.rename("area_km2"),
            r_eff_um.multiply(pixel_area_km2).rename("reff_w"),
            r_eff_um.pow(2.0).multiply(pixel_area_km2).rename("reff2_w"),
            algae_cells_ml.multiply(pixel_area_km2).rename("cells_w"),
            algae_mmr_ng_g.multiply(pixel_area_km2).rename("mmr_w"),
            algae_mmr_ng_g.pow(2.0).multiply(pixel_area_km2).rename("mmr2_w"),
            two_bda.multiply(pixel_area_km2).rename("twobda_w"),
            albedo.multiply(pixel_area_km2).rename("alb_w"),
            imp_idx.multiply(pixel_area_km2).rename("imp_w"),
            imp_idx.pow(2.0).multiply(pixel_area_km2).rename("imp2_w"),
            imp_idx.multiply(algae_mmr_ng_g).multiply(pixel_area_km2).rename("imp_mmr_w"),
            surf_class,
        ]
    )

    raw = stack.reduceRegion(
        reducer=ee.Reducer.sum().repeat(11).group(groupField=11, groupName="surf_class"),
        geometry=sw_gis_aoi,
        scale=scale_m,
        maxPixels=1e10,
        bestEffort=True,
    ).getInfo()

    if not raw or not raw.get("groups"):
        raise ValueError("No valid late-August 2020 Sentinel-2 pixels retrieved in SW Greenland 1000-1500m ice zone.")

    groups: dict[int, list[float]] = {}
    for g in raw["groups"]:
        cid = int(g["surf_class"])
        if cid in (1, 2, 3, 4):
            groups[cid] = g["sum"]

    if not any(cid in groups for cid in (1, 2, 3)):
        raise ValueError("No bare-ice pixels found in SW Greenland 1000-1500m dark zone.")

    def _agg_classes(cids: list[int]) -> dict[str, float]:
        tot = [0.0] * 11
        for c in cids:
            if c in groups:
                for i in range(11):
                    tot[i] += groups[c][i]
        area = tot[0]
        if area <= 0:
            return {
                "area_km2": 0.0,
                "reff_um": 0.0,
                "reff_std_um": 0.0,
                "cells_ml": 0.0,
                "mmr_ng_g": 0.0,
                "mmr_std_ng_g": 0.0,
                "twobda": 0.0,
                "albedo": 0.0,
                "imp_idx": 0.0,
                "r_imp_mmr": 0.0,
            }
        mean_reff = tot[1] / area
        var_reff = max(0.0, (tot[2] / area) - mean_reff * mean_reff)
        mean_cells = tot[3] / area
        mean_mmr = tot[4] / area
        var_mmr = max(0.0, (tot[5] / area) - mean_mmr * mean_mmr)
        mean_2bda = tot[6] / area
        mean_alb = tot[7] / area
        mean_imp = tot[8] / area
        var_imp = max(0.0, (tot[9] / area) - mean_imp * mean_imp)
        cov_imp_mmr = (tot[10] / area) - (mean_imp * mean_mmr)
        denom = math.sqrt(max(1e-12, var_imp * var_mmr))
        r_corr = max(-1.0, min(1.0, cov_imp_mmr / denom)) if var_imp > 0 and var_mmr > 0 else 0.0
        return {
            "area_km2": area,
            "reff_um": mean_reff,
            "reff_std_um": math.sqrt(var_reff),
            "cells_ml": mean_cells,
            "mmr_ng_g": mean_mmr,
            "mmr_std_ng_g": math.sqrt(var_mmr),
            "twobda": mean_2bda,
            "albedo": mean_alb,
            "imp_idx": mean_imp,
            "r_imp_mmr": r_corr,
        }

    snow_stats = _agg_classes([4])
    bare_all = _agg_classes([1, 2, 3])
    dark_zone = _agg_classes([2, 3])
    low_imp = _agg_classes([1])
    mod_imp = _agg_classes([2])
    high_imp = _agg_classes([3])

    results_blocks: list[str] = []

    def _emit(name: str, val: float, units: str) -> None:
        results_blocks.append(
            f"<RESULT>\n  <VARIABLE_NAME>{name}</VARIABLE_NAME>\n  <VALUE>{val:.4f}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        )

    _emit("sw_greenland_1000_1500m_snow_area", snow_stats["area_km2"], "km^2")
    _emit("sw_greenland_snow_grain_radius_mean", snow_stats["reff_um"], "um")
    _emit("sw_greenland_snow_grain_radius_std", snow_stats["reff_std_um"], "um")
    _emit("sw_greenland_snow_grain_radius_mean_mm", snow_stats["reff_um"] / 1000.0, "mm")

    _emit("sw_greenland_1000_1500m_bare_ice_area", bare_all["area_km2"], "km^2")
    _emit("sw_greenland_bare_ice_grain_radius_mean", bare_all["reff_um"], "um")
    _emit("sw_greenland_bare_ice_grain_radius_std", bare_all["reff_std_um"], "um")
    _emit("sw_greenland_bare_ice_grain_radius_mean_mm", bare_all["reff_um"] / 1000.0, "mm")

    _emit("sw_greenland_dark_zone_area", dark_zone["area_km2"], "km^2")
    _emit("sw_greenland_dark_zone_ice_grain_radius_mean", dark_zone["reff_um"], "um")
    _emit("sw_greenland_dark_zone_ice_grain_radius_std", dark_zone["reff_std_um"], "um")
    _emit("sw_greenland_dark_zone_albedo_mean", dark_zone["albedo"], "dimensionless")

    _emit("sw_greenland_bare_ice_algae_mmr_mean", bare_all["mmr_ng_g"], "ng/g")
    _emit("sw_greenland_bare_ice_algae_mmr_ppm", bare_all["mmr_ng_g"] / 1000.0, "ppm")
    _emit("sw_greenland_bare_ice_algae_cells_mean", bare_all["cells_ml"], "cells/mL")

    _emit("sw_greenland_dark_zone_algae_mmr_mean", dark_zone["mmr_ng_g"], "ng/g")
    _emit("sw_greenland_dark_zone_algae_mmr_std", dark_zone["mmr_std_ng_g"], "ng/g")
    _emit("sw_greenland_dark_zone_algae_mmr_ppm", dark_zone["mmr_ng_g"] / 1000.0, "ppm")
    _emit("sw_greenland_dark_zone_algae_cells_mean", dark_zone["cells_ml"], "cells/mL")

    for label, st in [("low_impurity", low_imp), ("moderate_impurity", mod_imp), ("high_impurity", high_imp)]:
        _emit(f"{label}_bare_ice_area", st["area_km2"], "km^2")
        _emit(f"{label}_albedo_mean", st["albedo"], "dimensionless")
        _emit(f"{label}_ice_grain_radius_mean", st["reff_um"], "um")
        _emit(f"{label}_algae_2bda_mean", st["twobda"], "dimensionless")
        _emit(f"{label}_algae_cells_mean", st["cells_ml"], "cells/mL")
        _emit(f"{label}_algae_mmr_mean", st["mmr_ng_g"], "ng/g")
        _emit(f"{label}_algae_mmr_ppm", st["mmr_ng_g"] / 1000.0, "ppm")

    high_to_low_ratio = high_imp["mmr_ng_g"] / max(1e-3, low_imp["mmr_ng_g"])
    _emit("high_vs_low_impurity_algae_mmr_ratio", high_to_low_ratio, "dimensionless")
    _emit("bare_ice_impurity_algae_spatial_corr_r", bare_all["r_imp_mmr"], "dimensionless")

    m = geemap.Map()
    m.setCenter(-49.2, 67.3, 7)
    m.addLayer(
        algae_mmr_ng_g,
        {"min": 0, "max": 18000, "palette": ["#ffffcc", "#fd8d3c", "#800026"]},
        "Glacier Algae Mass Mixing Ratio (ng/g)",
    )

    result_xml = "\n".join(results_blocks)
    return result_xml, m
