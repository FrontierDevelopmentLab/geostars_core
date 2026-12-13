import math
import ee
import geemap


def gee_main(
    max_offset_m: float = 4.0,
    patch_width_m: float = 320.0,
    stiffness: float = 4.0,
    min_confidence: float = 0.01,
    afterslip_depth_km: float = 8.0,
    shear_modulus_gpa: float = 30.0,
) -> tuple[str, geemap.Map]:
    """Estimate coseismic horizontal offsets, fault strike, and 31-day postseismic
    deformation metrics along the Masbate segment of the Philippine Fault (18 Aug 2020 Mw 6.6)
    using co-orbital 10m Sentinel-1 SAR GRD, Sentinel-2 SR, and SRTM 30m DEM in GEE.
    """
    # Southeastern Masbate Island along the Masbate segment of the Philippine Fault:
    # Onshore trace from Dimasalang/Palanas (~123.865E, 12.155N) through Cataingan
    # (~123.988E, 12.002N) to Pio V. Corpuz (~124.038E, 11.890N).
    aoi = ee.Geometry.Rectangle([123.80, 11.84, 124.10, 12.20])
    nw_end = [123.865, 12.155]
    mid_pt = [123.988, 12.002]
    se_end = [124.038, 11.890]
    fault_trace = ee.Geometry.LineString([nw_end, mid_pt, se_end])
    fault_corridor = fault_trace.buffer(2200)
    scarp_zone = fault_trace.buffer(500)

    utm_crs = "EPSG:32651"

    # 1. Load SRTM 30m DEM (USGS/SRTMGL1_003) for land masking and fault-scarp strike
    dem = ee.Image("USGS/SRTMGL1_003").select("elevation")
    land_mask = dem.gt(2)
    terrain = ee.Terrain.products(dem)
    slope = terrain.select("slope")
    aspect = terrain.select("aspect")

    scarp_mask = land_mask.And(slope.gt(6.0))
    strike_rad_2x = aspect.add(90.0).multiply(math.pi / 180.0).multiply(2.0)
    scarp_trig = (
        strike_rad_2x.cos()
        .rename("cos2")
        .addBands(strike_rad_2x.sin().rename("sin2"))
        .updateMask(scarp_mask)
        .reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=scarp_zone,
            scale=30,
            maxPixels=1e8,
            bestEffort=True,
        )
    )

    dx_deg = (se_end[0] - nw_end[0]) * math.cos(math.radians(12.02))
    dy_deg = se_end[1] - nw_end[1]
    trace_azimuth_se = (math.degrees(math.atan2(dx_deg, dy_deg)) + 360.0) % 360.0

    # 2. Load Sentinel-2 SR (COPERNICUS/S2_SR_HARMONIZED) for cloud-screened land/vegetation context
    def mask_s2_sr(img: ee.Image) -> ee.Image:
        scl = img.select("SCL")
        valid = (
            scl.neq(3)
            .And(scl.neq(6))
            .And(scl.neq(8))
            .And(scl.neq(9))
            .And(scl.neq(10))
            .And(scl.neq(11))
        )
        nir = img.select("B8").multiply(0.0001).rename("nir")
        return nir.updateMask(valid).copyProperties(img, ["system:time_start"])

    s2_col = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(fault_corridor)
        .filterDate("2020-07-01", "2020-09-25")
        .map(mask_s2_sr)
    )

    # 3. Load Sentinel-1 IW GRD (COPERNICUS/S1_GRD) with full-swath co-orbital matching
    s1_base = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(fault_corridor)
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
    )

    # Pick orbit track that intersects the central Cataingan midpoint immediately prior to Aug 18
    pre_mid = (
        s1_base.filterBounds(ee.Geometry.Point(mid_pt))
        .filterDate("2020-08-06", "2020-08-18")
        .sort("system:time_start", False)
    )

    ref_scene = ee.Image(pre_mid.first())
    ref_orbit = ref_scene.get("relativeOrbitNumber_start")
    ref_pass = ref_scene.get("orbitProperties_pass")

    s1_track = (
        s1_base.filter(ee.Filter.eq("relativeOrbitNumber_start", ref_orbit))
        .filter(ee.Filter.eq("orbitProperties_pass", ref_pass))
    )

    def to_linear_vv(img: ee.Image) -> ee.Image:
        # Linear amplitude 10^(VV_dB / 20)
        vv_lin = ee.Image(10.0).pow(img.select("VV").divide(20.0)).rename("amp")
        return vv_lin.copyProperties(img, ["system:time_start"])

    # Do NOT truncate with .limit() so adjacent 25-s frame slices along the same pass mosaic seamlessly
    pre_col = s1_track.filterDate("2020-08-06", "2020-08-18").map(to_linear_vv)
    coseis_col = s1_track.filterDate("2020-08-18", "2020-08-30").map(to_linear_vv)
    post31_col = s1_track.filterDate("2020-09-11", "2020-09-24").map(to_linear_vv)

    meta = ee.Dictionary({
        "s2": s2_col.size(),
        "pre_mid": pre_mid.size(),
        "pre": pre_col.size(),
        "coseis": coseis_col.size(),
        "post31": post31_col.size(),
        "cos2": scarp_trig.get("cos2"),
        "sin2": scarp_trig.get("sin2"),
        "trace_len_m": fault_trace.length(10),
    }).getInfo()

    if meta["s2"] == 0 or meta["pre_mid"] == 0 or meta["pre"] == 0 or meta["coseis"] == 0 or meta["post31"] == 0:
        raise ValueError(f"Missing Sentinel-2 or co-orbital S1 passes: {meta}")

    scarp_mod180 = (0.5 * math.degrees(math.atan2(meta["sin2"], meta["cos2"])) + 180.0) % 180.0
    nw_trace_strike = (trace_azimuth_se + 180.0) % 360.0
    nw_scarp_strike = scarp_mod180 + 180.0
    rupture_strike_deg = 0.75 * nw_trace_strike + 0.25 * nw_scarp_strike
    se_strike_deg = rupture_strike_deg - 180.0
    se_rad = math.radians(se_strike_deg)

    ux_se = math.sin(se_rad)
    uy_se = math.cos(se_rad)
    nx_ne = -uy_se
    ny_ne = ux_se

    # Mosaic co-orbital slices and reproject at 10 m in UTM Zone 51N
    pre_img = pre_col.mean().clip(fault_corridor).reproject(crs=utm_crs, scale=10)
    coseis_img = coseis_col.mean().clip(fault_corridor).reproject(crs=utm_crs, scale=10)
    post31_img = post31_col.mean().clip(fault_corridor).reproject(crs=utm_crs, scale=10)

    disp_coseis = coseis_img.displacement(
        referenceImage=pre_img,
        maxOffset=max_offset_m,
        patchWidth=patch_width_m,
        stiffness=stiffness,
    )
    disp_post31 = post31_img.displacement(
        referenceImage=coseis_img,
        maxOffset=max_offset_m,
        patchWidth=patch_width_m,
        stiffness=stiffness,
    )

    valid_co = land_mask.And(disp_coseis.select("confidence").gte(min_confidence))
    valid_po = land_mask.And(disp_post31.select("confidence").gte(min_confidence))

    u_par_coseis = (
        disp_coseis.select("dx")
        .multiply(ux_se)
        .add(disp_coseis.select("dy").multiply(uy_se))
        .updateMask(valid_co)
        .rename("co")
    )
    u_par_post31 = (
        disp_post31.select("dx")
        .multiply(ux_se)
        .add(disp_post31.select("dy").multiply(uy_se))
        .updateMask(valid_po)
        .rename("po")
    )
    comb_disp = u_par_coseis.addBands(u_par_post31)

    # 4. Sample paired NE vs SW fault-straddling blocks along 12 strike segments
    n_transects = 12
    ne_feats = []
    sw_feats = []
    deg_per_m_lon = 1.0 / (111320.0 * math.cos(math.radians(12.02)))
    deg_per_m_lat = 1.0 / 110620.0

    for i in range(n_transects):
        frac = (i + 0.5) / n_transects
        if frac <= 0.5:
            t = frac / 0.5
            lon0 = nw_end[0] + t * (mid_pt[0] - nw_end[0])
            lat0 = nw_end[1] + t * (mid_pt[1] - nw_end[1])
        else:
            t = (frac - 0.5) / 0.5
            lon0 = mid_pt[0] + t * (se_end[0] - mid_pt[0])
            lat0 = mid_pt[1] + t * (se_end[1] - mid_pt[1])

        ne_geom = ee.Geometry.Point([
            lon0 + 500.0 * nx_ne * deg_per_m_lon,
            lat0 + 500.0 * ny_ne * deg_per_m_lat,
        ]).buffer(420)
        sw_geom = ee.Geometry.Point([
            lon0 - 500.0 * nx_ne * deg_per_m_lon,
            lat0 - 500.0 * ny_ne * deg_per_m_lat,
        ]).buffer(420)
        ne_feats.append(ee.Feature(ne_geom, {"idx": i}))
        sw_feats.append(ee.Feature(sw_geom, {"idx": i}))

    ne_fc = comb_disp.reduceRegions(ee.FeatureCollection(ne_feats), ee.Reducer.mean(), scale=20)
    sw_fc = comb_disp.reduceRegions(ee.FeatureCollection(sw_feats), ee.Reducer.mean(), scale=20)

    transect_data = ee.Dictionary({
        "ne": ne_fc.toList(n_transects).map(lambda f: ee.Feature(f).toDictionary()),
        "sw": sw_fc.toList(n_transects).map(lambda f: ee.Feature(f).toDictionary()),
    }).getInfo()

    ne_by_idx = {int(d["idx"]): d for d in transect_data["ne"]}
    sw_by_idx = {int(d["idx"]): d for d in transect_data["sw"]}

    coseis_steps = []
    post31_steps = []
    for i in range(n_transects):
        ne_d = ne_by_idx.get(i, {})
        sw_d = sw_by_idx.get(i, {})
        if ne_d.get("co") is not None and sw_d.get("co") is not None:
            coseis_steps.append(abs(float(sw_d["co"]) - float(ne_d["co"])))
        if ne_d.get("po") is not None and sw_d.get("po") is not None:
            post31_steps.append(abs(float(sw_d["po"]) - float(ne_d["po"])))

    if not coseis_steps or not post31_steps:
        raise ValueError(f"Insufficient valid across-fault displacement transects: {transect_data}")

    peak_coseis_m = max(coseis_steps)
    avg_coseis_m = sum(coseis_steps) / len(coseis_steps)
    avg_post31_m = sum(post31_steps) / len(post31_steps)

    rupture_len_m = float(meta["trace_len_m"])
    m0_post_nm = max(
        shear_modulus_gpa * 1e9 * rupture_len_m * (afterslip_depth_km * 1e3) * avg_post31_m,
        1.0,
    )
    mw_post = (2.0 / 3.0) * math.log10(m0_post_nm) - 6.07

    results = [
        ("peak_coseismic_horizontal_offset", f"{peak_coseis_m:.3f}", "m"),
        ("average_coseismic_horizontal_offset", f"{avg_coseis_m:.3f}", "m"),
        ("rupture_strike", f"{rupture_strike_deg:.1f}", "degrees"),
        ("rupture_strike_se_azimuth", f"{se_strike_deg:.1f}", "degrees"),
        ("onshore_fault_trace_length", f"{rupture_len_m / 1000.0:.2f}", "km"),
        ("postseismic_31day_sinistral_afterslip", f"{avg_post31_m:.3f}", "m"),
        ("postseismic_31day_equivalent_moment_magnitude", f"{mw_post:.2f}", "Mw"),
    ]

    result_xml = "\n".join(
        f"<RESULT><VARIABLE_NAME>{k}</VARIABLE_NAME><VALUE>{v}</VALUE><UNITS>{u}</UNITS></RESULT>"
        for k, v, u in results
    )

    m = geemap.Map(center=[12.01, 123.97], zoom=11)
    m.addLayer(u_par_coseis, {"min": -2.0, "max": 2.0, "palette": ["2b83ba", "ffffbf", "d7191c"]}, "Coseismic Fault-Parallel Offset (m)")

    return result_xml, m
