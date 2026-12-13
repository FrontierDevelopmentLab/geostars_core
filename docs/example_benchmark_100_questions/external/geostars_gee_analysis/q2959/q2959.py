import math
import ee
import geemap


def gee_main(
    baseline_start: str = "2017-01-01",
    baseline_end: str = "2020-01-01",
    post_start: str = "2020-01-01",
    post_end: str = "2023-01-01",
    adiabatic_alpha_cm3: float = 1.37e4,
    reduction_scale_m: int = 111320,
) -> tuple[str, geemap.Map]:
    """Compute 2020-2022 vs pre-2020 stratocumulus CDNC changes and SW radiative forcing."""
    # Standard marine stratocumulus deck boxes (NEP, SEA, SEP) and global domain (60S-60N)
    nep_geom = ee.Geometry.Rectangle([-130.0, 20.0, -120.0, 30.0], "EPSG:4326", False)
    sea_geom = ee.Geometry.Rectangle([-10.0, -20.0, 10.0, -10.0], "EPSG:4326", False)
    sep_geom = ee.Geometry.Rectangle([-90.0, -20.0, -80.0, -10.0], "EPSG:4326", False)
    global_geom = ee.Geometry.Rectangle([-179.9, -60.0, 179.9, 60.0], "EPSG:4326", False)

    regions_fc = ee.FeatureCollection([
        ee.Feature(nep_geom, {"region": "nep"}),
        ee.Feature(sea_geom, {"region": "sea"}),
        ee.Feature(sep_geom, {"region": "sep"}),
        ee.Feature(global_geom, {"region": "global"}),
    ])

    cloud_bands = [
        "Cloud_Optical_Thickness_Liquid_Mean_Mean",
        "Cloud_Effective_Radius_Liquid_Mean_Mean",
        "Cloud_Fraction_Mean_Mean",
    ]

    terra = ee.ImageCollection("MODIS/061/MOD08_M3").select(cloud_bands)
    aqua = ee.ImageCollection("MODIS/061/MYD08_M3").select(cloud_bands)

    def compute_cloud_microphysics(img: ee.Image) -> ee.Image:
        # Scale factors verified on MOD08_M3 / MYD08_M3: tau_c * 0.01, r_e * 0.01 (um), f_c * 0.0001
        tau = img.select("Cloud_Optical_Thickness_Liquid_Mean_Mean").multiply(0.01)
        re_um = img.select("Cloud_Effective_Radius_Liquid_Mean_Mean").multiply(0.01)
        cf = img.select("Cloud_Fraction_Mean_Mean").multiply(0.0001)

        valid = tau.gt(0.5).And(re_um.gt(2.0)).And(cf.gt(0.01))
        tau_v = tau.updateMask(valid)
        re_v = re_um.updateMask(valid)
        cf_v = cf.updateMask(valid)

        # Bennartz (2007) / Grosvenor et al. (2018) adiabatic CDNC (cm^-3):
        # N_d = alpha * tau^(1/2) * r_e^(-5/2)
        cdnc = tau_v.sqrt().multiply(re_v.pow(-2.5)).multiply(adiabatic_alpha_cm3).rename("cdnc")

        # Two-stream liquid cloud albedo A_c = tau / (tau + 13.3) for g = 0.85
        ac = tau_v.divide(tau_v.add(13.3)).rename("cloud_albedo")
        # Susceptibility factor f_c * (1/3) * A_c * (1 - A_c)
        susc = cf_v.multiply(ac).multiply(ee.Image(1.0).subtract(ac)).divide(3.0).rename("sw_susc")
        return ee.Image.cat([cdnc, susc, cf_v.rename("cf")])

    merged_pre = (
        terra.filterDate(baseline_start, baseline_end)
        .merge(aqua.filterDate(baseline_start, baseline_end))
        .map(compute_cloud_microphysics)
        .mean()
        .rename(["pre_cdnc", "pre_susc", "pre_cf"])
    )

    merged_post = (
        terra.filterDate(post_start, post_end)
        .merge(aqua.filterDate(post_start, post_end))
        .map(compute_cloud_microphysics)
        .mean()
        .rename(["post_cdnc", "post_susc", "post_cf"])
    )

    # Local Twomey shortwave radiative forcing pixel field (W m^-2):
    # dF_SW = - S0(lat) * T_a^2 * susc * ln(post_cdnc / pre_cdnc)
    # Using latitude-dependent annual mean TOA insolation S0(lat) ~ 415 * cos(lat) W/m^2 and T_a = 0.76
    lat_rad = ee.Image.pixelLonLat().select("latitude").multiply(math.pi / 180.0)
    insol_wm2 = lat_rad.cos().multiply(415.0)
    trans_sq = 0.76 * 0.76

    mean_susc = merged_pre.select("pre_susc").add(merged_post.select("post_susc")).multiply(0.5)
    dln_cdnc = merged_post.select("post_cdnc").divide(merged_pre.select("pre_cdnc")).log()
    sw_forcing = (
        insol_wm2.multiply(-trans_sq)
        .multiply(mean_susc)
        .multiply(dln_cdnc)
        .unmask(0.0)
        .rename("sw_forcing_wm2")
    )

    stack = ee.Image.cat([merged_pre, merged_post, sw_forcing])

    # Single server-side reduceRegions RPC (area-weighted mean in EPSG:4326)
    fc_info = stack.reduceRegions(
        collection=regions_fc,
        reducer=ee.Reducer.mean(),
        scale=reduction_scale_m,
    ).getInfo()

    by_reg: dict[str, dict[str, float]] = {}
    for feat in fc_info.get("features", []):
        props = feat.get("properties", {})
        by_reg[props["region"]] = props

    if len(by_reg) < 4:
        raise ValueError("Missing stratocumulus regional reductions from Earth Engine.")

    results_list: list[tuple[str, float, str]] = []
    region_labels = [
        ("nep", "northeastern_pacific"),
        ("sea", "southeastern_atlantic"),
        ("sep", "southeastern_pacific"),
    ]

    for short_key, full_name in region_labels:
        p = by_reg[short_key]
        pre_nd = float(p["pre_cdnc"])
        post_nd = float(p["post_cdnc"])
        delta_nd = post_nd - pre_nd
        pct_nd = ((post_nd - pre_nd) / pre_nd) * 100.0 if pre_nd > 0 else 0.0
        swf = float(p["sw_forcing_wm2"])

        results_list.extend([
            (f"{full_name}_cdnc_change", round(delta_nd, 2), "cm^-3"),
            (f"{full_name}_cdnc_relative_change", round(pct_nd, 2), "%"),
            (f"{full_name}_shortwave_radiative_forcing", round(swf, 3), "W m^-2"),
        ])

    global_swf = float(by_reg["global"]["sw_forcing_wm2"])
    results_list.append(("global_shortwave_radiative_forcing", round(global_swf, 3), "W m^-2"))

    xml_blocks = []
    for name, val, units in results_list:
        xml_blocks.append(
            f"<RESULT>\n  <VARIABLE_NAME>{name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        )
    result_xml = "\n".join(xml_blocks)

    m = geemap.Map(center=[0.0, -40.0], zoom=2)
    return result_xml, m
