import math
import ee
import geemap


def gee_main(
    epicenter_lon: float = 37.042,
    epicenter_lat: float = 37.166,
    lit_threshold_rad: float = 5.0,
    major_loss_frac: float = -0.50,
    mod_loss_frac: float = -0.30,
    scale_m: int = 500,
) -> tuple[str, geemap.Map]:
    """Quantify post-earthquake nighttime radiance changes (Dec 31, 2022 - Feb 12, 2023) and radial light-loss extent across SE Turkiye."""
    se_turkiye_aoi = ee.Geometry.Rectangle([35.1, 35.8, 41.3, 39.3])

    tur_l1 = (
        ee.FeatureCollection("FAO/GAUL_SIMPLIFIED_500m/2025/level1")
        .filter(ee.Filter.eq("ISO3_CODE", "TUR"))
        .filterBounds(se_turkiye_aoi)
    )

    # Point-in-polygon selection for earthquake-affected SE Turkiye provinces (immune to Turkish diacritic variants)
    prov_seeds = [
        (1, "hatay", 36.20, 36.25),
        (2, "gaziantep", 37.38, 37.06),
        (3, "kahramanmaras", 36.93, 37.58),
        (4, "malatya", 38.31, 38.35),
        (5, "adiyaman", 38.28, 37.76),
        (6, "adana", 35.33, 37.00),
        (7, "osmaniye", 36.25, 37.07),
        (8, "kilis", 37.12, 36.72),
        (9, "sanliurfa", 38.79, 37.16),
        (10, "diyarbakir", 40.23, 37.91),
        (11, "elazig", 39.22, 38.67),
    ]

    tagged_provs = []
    for pid, _, plon, plat in prov_seeds:
        fc_p = tur_l1.filterBounds(ee.Geometry.Point([plon, plat])).map(
            lambda f, p=pid: f.set("pid", p)
        )
        tagged_provs.append(fc_p)

    study_provs_fc = ee.FeatureCollection(tagged_provs).flatten()
    prov_id_img = study_provs_fc.reduceToImage(["pid"], ee.Reducer.first()).rename("prov_id")
    study_mask = prov_id_img.gt(0)

    vnp = ee.ImageCollection("NASA/VIIRS/002/VNP46A2").filterBounds(se_turkiye_aoi)

    def _prep_hq(img: ee.Image) -> ee.Image:
        mqf = img.select("Mandatory_Quality_Flag")
        qf_cld = img.select("QF_Cloud_Mask")
        # Bits 6-7 <= 1: Confident or Probably Clear; Mandatory_Quality_Flag <= 1: High-quality retrieval
        cld_conf = qf_cld.rightShift(6).bitwiseAnd(3)
        hq_mask = mqf.lte(1).And(cld_conf.lte(1))
        dnb = img.select("DNB_BRDF_Corrected_NTL").updateMask(hq_mask).rename("dnb_hq")
        gf = img.select("Gap_Filled_DNB_BRDF_Corrected_NTL").rename("dnb_gf")
        snow = img.select("Snow_Flag").eq(1).toFloat().rename("snow")
        return ee.Image.cat([dnb, gf, snow])

    # Pre-earthquake period: Dec 31, 2022 - Feb 5, 2023; Post-earthquake period: Feb 7 - Feb 12, 2023 (end exclusive -> Feb 13)
    pre_col = vnp.filterDate("2022-12-31", "2023-02-06").map(_prep_hq)
    post_col = vnp.filterDate("2023-02-07", "2023-02-13").map(_prep_hq)
    dec31_col = vnp.filterDate("2022-12-31", "2023-01-03").map(_prep_hq)
    feb12_col = vnp.filterDate("2023-02-10", "2023-02-13").map(_prep_hq)

    pre_mean = pre_col.mean()
    post_mean = post_col.mean()

    # Prefer direct high-quality clear-sky BRDF NTL, unmasking any persistently cloudy pockets with Gap-Filled BRDF NTL
    pre_ntl = pre_mean.select("dnb_hq").unmask(pre_mean.select("dnb_gf")).updateMask(study_mask)
    post_ntl = post_mean.select("dnb_hq").unmask(post_mean.select("dnb_gf")).updateMask(study_mask)

    dec31_gf = dec31_col.select("dnb_gf").mean().updateMask(study_mask)
    feb12_gf = feb12_col.select("dnb_gf").mean().updateMask(study_mask)

    pre_snow = pre_mean.select("snow").updateMask(study_mask)
    post_snow = post_mean.select("snow").updateMask(study_mask)

    # Illuminated urban/settlement mask (pre-earthquake radiance >= lit_threshold_rad nW cm^-2 sr^-1)
    lit_mask = study_mask.And(pre_ntl.gte(lit_threshold_rad))
    delta_ntl = post_ntl.subtract(pre_ntl)
    rel_change = delta_ntl.divide(pre_ntl.max(0.1))

    major_loss = lit_mask.And(rel_change.lte(major_loss_frac)).And(delta_ntl.lte(-3.0))
    mod_loss = lit_mask.And(rel_change.lte(mod_loss_frac)).And(delta_ntl.lte(-2.0))
    light_gain = lit_mask.And(rel_change.gte(0.30)).And(delta_ntl.gte(2.0))

    # Geodesic Haversine distance (km) from Feb 6, 2023 M7.8 Pazarcik epicenter (37.042E, 37.166N)
    deg2rad = math.pi / 180.0
    lonlat = ee.Image.pixelLonLat()
    lat1 = ee.Image.constant(epicenter_lat * deg2rad)
    lon1 = ee.Image.constant(epicenter_lon * deg2rad)
    lat2 = lonlat.select("latitude").multiply(deg2rad)
    lon2 = lonlat.select("longitude").multiply(deg2rad)
    dlat = lat2.subtract(lat1)
    dlon = lon2.subtract(lon1)
    a_hav = (
        dlat.divide(2.0).sin().pow(2.0)
        .add(lat1.cos().multiply(lat2.cos()).multiply(dlon.divide(2.0).sin().pow(2.0)))
    )
    dist_km = a_hav.sqrt().asin().multiply(2.0 * 6371.0088).updateMask(study_mask)

    pixel_area_km2 = ee.Image.pixelArea().divide(1e6).updateMask(study_mask)
    lit_area_km2 = pixel_area_km2.updateMask(lit_mask).unmask(0.0).updateMask(study_mask)

    # Aggregation 1: Provincial radiance, snow flag, light-loss, and light-gain totals across all 11 provinces
    prov_stack = ee.Image.cat(
        [
            pixel_area_km2.rename("prov_area"),
            lit_area_km2.rename("lit_area"),
            pre_ntl.multiply(pixel_area_km2).rename("pre_tot_rad"),
            post_ntl.multiply(pixel_area_km2).rename("post_tot_rad"),
            pre_ntl.updateMask(lit_mask).multiply(pixel_area_km2).unmask(0.0).updateMask(study_mask).rename("pre_lit_rad"),
            post_ntl.updateMask(lit_mask).multiply(pixel_area_km2).unmask(0.0).updateMask(study_mask).rename("post_lit_rad"),
            dec31_gf.updateMask(lit_mask).multiply(pixel_area_km2).unmask(0.0).updateMask(study_mask).rename("dec31_lit_rad"),
            feb12_gf.updateMask(lit_mask).multiply(pixel_area_km2).unmask(0.0).updateMask(study_mask).rename("feb12_lit_rad"),
            major_loss.multiply(pixel_area_km2).rename("major_loss_area"),
            mod_loss.multiply(pixel_area_km2).rename("mod_loss_area"),
            light_gain.multiply(pixel_area_km2).rename("light_gain_area"),
            pre_snow.multiply(pixel_area_km2).rename("pre_snow_area"),
            post_snow.multiply(pixel_area_km2).rename("post_snow_area"),
            prov_id_img,
        ]
    )

    prov_raw = prov_stack.reduceRegion(
        reducer=ee.Reducer.sum().repeat(13).group(groupField=13, groupName="prov_id"),
        geometry=se_turkiye_aoi,
        scale=scale_m,
        maxPixels=1e10,
        bestEffort=True,
    ).getInfo()

    if not prov_raw or not prov_raw.get("groups"):
        raise ValueError("Empty provincial VIIRS nighttime radiance reduction in SE Turkiye.")

    # Aggregation 2: Concentric 25-km distance rings from M7.8 epicenter (bins 1..14 -> 0-25 km .. 325-350 km)
    ring_id = dist_km.divide(25.0).floor().add(1).min(15).toInt().updateMask(study_mask).rename("ring_id")
    ring_stack = ee.Image.cat(
        [
            lit_area_km2.rename("lit_area"),
            major_loss.multiply(pixel_area_km2).rename("major_loss_area"),
            mod_loss.multiply(pixel_area_km2).rename("mod_loss_area"),
            major_loss.multiply(dist_km).multiply(pixel_area_km2).rename("major_loss_dist_w"),
            ring_id,
        ]
    )

    ring_raw = ring_stack.reduceRegion(
        reducer=ee.Reducer.sum().repeat(4).group(groupField=4, groupName="ring_id"),
        geometry=se_turkiye_aoi,
        scale=scale_m,
        maxPixels=1e10,
        bestEffort=True,
    ).getInfo()

    if not ring_raw or not ring_raw.get("groups"):
        raise ValueError("Empty radial epicenter distance reduction in SE Turkiye.")

    pid_to_name = {pid: name for pid, name, _, _ in prov_seeds}
    prov_stats: dict[str, dict[str, float]] = {}

    for g in prov_raw["groups"]:
        pid = int(g["prov_id"])
        if pid not in pid_to_name:
            continue
        pname = pid_to_name[pid]
        (
            p_area,
            l_area,
            pre_tot,
            post_tot,
            pre_lit,
            post_lit,
            d31_lit,
            f12_lit,
            maj_a,
            mod_a,
            gain_a,
            pre_sn,
            post_sn,
        ) = g["sum"]
        if p_area <= 0 or l_area <= 0:
            continue
        pre_lit_mean = pre_lit / l_area
        post_lit_mean = post_lit / l_area
        d31_mean = d31_lit / l_area
        f12_mean = f12_lit / l_area
        prov_stats[pname] = {
            "prov_area_km2": p_area,
            "lit_area_km2": l_area,
            "pre_prov_mean_rad": pre_tot / p_area,
            "post_prov_mean_rad": post_tot / p_area,
            "prov_pct_change": ((post_tot - pre_tot) / max(1e-6, pre_tot)) * 100.0,
            "pre_urban_rad": pre_lit_mean,
            "post_urban_rad": post_lit_mean,
            "urban_abs_change": post_lit_mean - pre_lit_mean,
            "urban_pct_change": ((post_lit_mean - pre_lit_mean) / max(1e-6, pre_lit_mean)) * 100.0,
            "dec31_to_feb12_gf_pct_change": ((f12_mean - d31_mean) / max(1e-6, d31_mean)) * 100.0,
            "major_loss_area_km2": maj_a,
            "major_loss_pct_of_lit": (maj_a / l_area) * 100.0,
            "mod_loss_area_km2": mod_a,
            "light_gain_area_km2": gain_a,
            "pre_snow_pct": (pre_sn / p_area) * 100.0,
            "post_snow_pct": (post_sn / p_area) * 100.0,
        }

    for req_p in ("hatay", "gaziantep", "kahramanmaras", "malatya"):
        if req_p not in prov_stats:
            raise ValueError(f"Missing target province '{req_p}' in reduction results.")

    results_blocks: list[str] = []

    def _emit(name: str, val: float, units: str) -> None:
        results_blocks.append(
            f"<RESULT>\n  <VARIABLE_NAME>{name}</VARIABLE_NAME>\n  <VALUE>{val:.4f}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        )

    for pname in ["hatay", "gaziantep", "kahramanmaras", "malatya"]:
        st = prov_stats[pname]
        _emit(f"{pname}_pre_urban_radiance", st["pre_urban_rad"], "nW_cm^-2_sr^-1")
        _emit(f"{pname}_post_urban_radiance", st["post_urban_rad"], "nW_cm^-2_sr^-1")
        _emit(f"{pname}_urban_radiance_abs_change", st["urban_abs_change"], "nW_cm^-2_sr^-1")
        _emit(f"{pname}_urban_radiance_pct_change", st["urban_pct_change"], "percentage")
        _emit(f"{pname}_provincial_total_radiance_pct_change", st["prov_pct_change"], "percentage")
        _emit(f"{pname}_dec31_to_feb12_gapfilled_pct_change", st["dec31_to_feb12_gf_pct_change"], "percentage")
        _emit(f"{pname}_major_light_loss_area", st["major_loss_area_km2"], "km^2")
        _emit(f"{pname}_moderate_or_major_light_loss_area", st["mod_loss_area_km2"], "km^2")
        _emit(f"{pname}_light_gain_area", st["light_gain_area_km2"], "km^2")
        _emit(f"{pname}_post_quake_snow_cover_pct", st["post_snow_pct"], "percentage")

    # Radial extent analysis across 25-km concentric rings from M7.8 epicenter
    rings_sorted = sorted(ring_raw["groups"], key=lambda x: int(x["ring_id"]))
    tot_major_loss = sum(g["sum"][1] for g in rings_sorted)
    tot_mod_loss = sum(g["sum"][2] for g in rings_sorted)
    tot_major_dist_w = sum(g["sum"][3] for g in rings_sorted)

    cum_major = 0.0
    p90_dist_km = 0.0
    p95_dist_km = 0.0
    max_cluster_extent_km = 0.0

    for g in rings_sorted:
        rid = int(g["ring_id"])
        r_start = (rid - 1) * 25.0
        r_end = rid * 25.0
        lit_a, maj_a, mod_a, _ = g["sum"]
        if rid <= 12:
            _emit(f"ring_{int(r_start)}_{int(r_end)}km_major_light_loss_area", maj_a, "km^2")
        if maj_a >= 2.0:
            max_cluster_extent_km = r_end
        prev_cum = cum_major
        cum_major += maj_a
        if tot_major_loss > 0:
            if prev_cum < 0.90 * tot_major_loss <= cum_major:
                frac = (0.90 * tot_major_loss - prev_cum) / max(1e-6, maj_a)
                p90_dist_km = r_start + frac * 25.0
            if prev_cum < 0.95 * tot_major_loss <= cum_major:
                frac = (0.95 * tot_major_loss - prev_cum) / max(1e-6, maj_a)
                p95_dist_km = r_start + frac * 25.0

    mean_major_loss_dist = tot_major_dist_w / max(1e-6, tot_major_loss)
    _emit("se_turkiye_total_major_light_loss_area", tot_major_loss, "km^2")
    _emit("se_turkiye_total_moderate_or_major_light_loss_area", tot_mod_loss, "km^2")
    _emit("major_light_loss_mean_distance_from_epicenter", mean_major_loss_dist, "km")
    _emit("major_light_loss_p90_distance_from_epicenter", p90_dist_km, "km")
    _emit("major_light_loss_p95_distance_from_epicenter", p95_dist_km, "km")
    _emit("major_light_loss_outer_extent_from_epicenter", max_cluster_extent_km, "km")

    m = geemap.Map()
    m.setCenter(37.2, 37.2, 7)
    m.addLayer(
        delta_ntl.updateMask(lit_mask),
        {"min": -25, "max": 25, "palette": ["#b2182b", "#f7f7f7", "#2166ac"]},
        "Post- minus Pre-Quake VIIRS NTL Change (nW cm^-2 sr^-1)",
    )

    result_xml = "\n".join(results_blocks)
    return result_xml, m
