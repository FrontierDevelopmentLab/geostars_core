import ee
import geemap


def gee_main(
    local_radius_km: float = 25.0,
    regional_radius_km: float = 60.0,
    leipzig_elev_m: float = 125.0,
) -> tuple[str, geemap.Map]:
    """Analyze August 21-22, 2017 Canadian wildfire smoke event over Leipzig, Germany
    using MODIS MAIAC 1km 550 nm AOD (MODIS/061/MCD19A2_GRANULES), hourly MERRA-2 550 nm
    AOT (NASA/GSFC/MERRA/aer/2), and 3-hourly 72-level MERRA-2 vertical aerosol profiles
    (NASA/GSFC/MERRA/aer_nv/2).
    """
    # Leipzig TROPOS / AERONET coordinates (51.352 N, 12.434 E)
    leipzig_pt = ee.Geometry.Point([12.434, 51.352])
    local_aoi = leipzig_pt.buffer(local_radius_km * 1000.0)
    regional_aoi = leipzig_pt.buffer(regional_radius_km * 1000.0)

    start_date = "2017-08-21"
    end_date = "2017-08-23"  # exclusive end covers full UTC days Aug 21 and Aug 22, 2017

    # 1. MODIS MAIAC 1km 550 nm AOT (scale factor = 0.001)
    maiac_col = (
        ee.ImageCollection("MODIS/061/MCD19A2_GRANULES")
        .filterDate(start_date, end_date)
        .filterBounds(regional_aoi)
    )
    if maiac_col.size().getInfo() == 0:
        raise ValueError("No MODIS MCD19A2 granules found over Leipzig for Aug 21-22, 2017.")

    def prep_maiac(img: ee.Image) -> ee.Image:
        qa = img.select("AOD_QA")
        # Bits 8-11: QA for AOD (0=best, 3=1 neighbor cloud, 4=>1 neighbor cloud, 11=research quality thick smoke)
        qa_aod = qa.rightShift(8).bitwiseAnd(15)
        best_mask = qa_aod.eq(0)
        valid_smoke_mask = (
            qa_aod.eq(0).Or(qa_aod.eq(3)).Or(qa_aod.eq(4)).Or(qa_aod.eq(11))
        )
        aot550 = img.select("Optical_Depth_055").multiply(0.001)
        valid_pos = aot550.gt(0)
        return ee.Image.cat(
            [
                aot550.updateMask(valid_pos.And(best_mask)).rename("aot550_best"),
                aot550.updateMask(valid_pos.And(valid_smoke_mask)).rename("aot550_all_valid"),
            ]
        ).copyProperties(img, ["system:time_start"])

    maiac_prep = maiac_col.map(prep_maiac)
    maiac_max_img = maiac_prep.max()
    maiac_mean_img = maiac_prep.mean()

    maiac_aug22_max = (
        maiac_prep.filterDate("2017-08-22", "2017-08-23").max()
    )

    local_maiac = maiac_max_img.reduceRegion(
        reducer=ee.Reducer.max(),
        geometry=local_aoi,
        scale=1000,
        maxPixels=1e9,
        bestEffort=True,
    )
    local_maiac_mean = maiac_mean_img.reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=local_aoi,
        scale=1000,
        maxPixels=1e9,
        bestEffort=True,
    )
    regional_maiac = maiac_max_img.reduceRegion(
        reducer=ee.Reducer.max(),
        geometry=regional_aoi,
        scale=1000,
        maxPixels=1e9,
        bestEffort=True,
    )
    local_aug22 = maiac_aug22_max.reduceRegion(
        reducer=ee.Reducer.max(),
        geometry=local_aoi,
        scale=1000,
        maxPixels=1e9,
        bestEffort=True,
    )

    # 2. Hourly MERRA-2 550 nm Aerosol Optical Thickness diagnostics over Leipzig
    merra_aer = (
        ee.ImageCollection("NASA/GSFC/MERRA/aer/2")
        .filterDate(start_date, end_date)
        .filterBounds(local_aoi)
        .select(["TOTEXTTAU", "OCEXTTAU", "BCEXTTAU"])
    )
    if merra_aer.size().getInfo() == 0:
        raise ValueError("No MERRA-2 aerosol diagnostics found for Aug 21-22, 2017.")

    merra_aer_max = merra_aer.max().reduceRegion(
        reducer=ee.Reducer.max(),
        geometry=local_aoi,
        scale=50000,
        maxPixels=1e8,
    )

    # 3. 3-hourly 72-level MERRA-2 vertical aerosol profile at Leipzig point
    merra_nv = (
        ee.ImageCollection("NASA/GSFC/MERRA/aer_nv/2")
        .filterDate(start_date, end_date)
        .filterBounds(leipzig_pt)
    )
    if merra_nv.size().getInfo() == 0:
        raise ValueError("No MERRA-2 72-level aerosol data found for Aug 21-22, 2017.")

    # Select needed bands for all 72 levels
    needed_bands = []
    for k in range(1, 73):
        needed_bands.extend(
            [
                f"DELP_{k}",
                f"AIRDENS_{k}",
                f"OCPHILIC_{k}",
                f"OCPHOBIC_{k}",
                f"BCPHILIC_{k}",
                f"BCPHOBIC_{k}",
            ]
        )

    def sample_leipzig_profile(img: ee.Image) -> ee.Feature:
        vals = img.select(needed_bands).reduceRegion(
            reducer=ee.Reducer.first(),
            geometry=leipzig_pt,
            scale=50000,
        )
        return ee.Feature(None, vals).set(
            "time_utc", ee.Date(img.get("system:time_start")).format("YYYY-MM-dd HH:mm")
        )

    all_info = ee.Dictionary(
        {
            "local_maiac": local_maiac,
            "local_maiac_mean": local_maiac_mean,
            "regional_maiac": regional_maiac,
            "local_aug22": local_aug22,
            "merra_aer_max": merra_aer_max,
            "profiles": merra_nv.map(sample_leipzig_profile).getInfo(),
        }
    ).getInfo()

    loc_m = all_info["local_maiac"]
    loc_m_mean = all_info["local_maiac_mean"]
    reg_m = all_info["regional_maiac"]
    aug22_m = all_info["local_aug22"]
    merra_m = all_info["merra_aer_max"]
    prof_feats = all_info["profiles"]["features"]

    if not prof_feats:
        raise ValueError("Empty vertical profile features extracted over Leipzig.")

    maiac_local_all = loc_m.get("aot550_all_valid")
    maiac_local_best = loc_m.get("aot550_best")
    maiac_reg_all = reg_m.get("aot550_all_valid")
    maiac_reg_best = reg_m.get("aot550_best")

    if maiac_local_all is None and maiac_reg_all is None:
        raise ValueError("No valid MAIAC 550 nm AOD pixels retrieved over Leipzig.")

    merra_tot_aot_max = float(merra_m["TOTEXTTAU"])
    merra_smoke_aot_max = float(merra_m["OCEXTTAU"]) + float(merra_m["BCEXTTAU"])

    # Reconstruct hydrostatic geometric altitude z (km ASL) from k=72 (surface) to k=1 (TOA)
    g0 = 9.80665
    max_total_ext_mm1 = 0.0
    max_strat_ext_mm1 = 0.0
    best_strat_profile = []

    for feat in prof_feats:
        p = feat["properties"]
        z_bot = leipzig_elev_m  # meters ASL
        layers = []
        col_smoke_od_unscaled = 0.0
        for k in range(72, 0, -1):
            delp = float(p[f"DELP_{k}"])
            rho = float(p[f"AIRDENS_{k}"])
            oc = float(p[f"OCPHILIC_{k}"]) + float(p[f"OCPHOBIC_{k}"])
            bc = float(p[f"BCPHILIC_{k}"]) + float(p[f"BCPHOBIC_{k}"])
            dz = delp / max(rho * g0, 1e-9)  # layer thickness in meters
            z_top = z_bot + dz
            z_mid_km = 0.5 * (z_bot + z_top) / 1000.0
            # Aged biomass-burning 550 nm mass extinction efficiency: ~4.5 m^2/g OC, ~10.0 m^2/g BC
            # Convert kg/m^3 * (m^2/kg) -> m^-1, then * 1e6 -> Mm^-1
            # 4.5 m^2/g = 4500 m^2/kg; 10.0 m^2/g = 10000 m^2/kg
            b_ext_m1 = rho * (4500.0 * oc + 10000.0 * bc)
            b_ext_mm1 = b_ext_m1 * 1e6
            col_smoke_od_unscaled += b_ext_m1 * dz
            layers.append(
                {
                    "k": k,
                    "z_bot_km": z_bot / 1000.0,
                    "z_top_km": z_top / 1000.0,
                    "z_mid_km": z_mid_km,
                    "b_ext_mm1": b_ext_mm1,
                    "smoke_ug_m3": rho * (oc + bc) * 1e9,
                }
            )
            z_bot = z_top

        for lyr in layers:
            if lyr["b_ext_mm1"] > max_total_ext_mm1:
                max_total_ext_mm1 = lyr["b_ext_mm1"]
            if lyr["z_mid_km"] >= 11.0 and lyr["b_ext_mm1"] > max_strat_ext_mm1:
                max_strat_ext_mm1 = lyr["b_ext_mm1"]
                best_strat_profile = layers

    # Determine UTLS / lower-stratospheric smoke layer bounds (z >= 10 km where extinction >= 25% of stratospheric peak)
    strat_layers = [
        lyr
        for lyr in best_strat_profile
        if lyr["z_mid_km"] >= 10.0 and lyr["b_ext_mm1"] >= 0.25 * max_strat_ext_mm1
    ]
    if strat_layers:
        merra_strat_base_km = min(lyr["z_bot_km"] for lyr in strat_layers)
        merra_strat_top_km = max(lyr["z_top_km"] for lyr in strat_layers)
        merra_strat_peak_km = max(strat_layers, key=lambda x: x["b_ext_mm1"])["z_mid_km"]
    else:
        merra_strat_base_km = 0.0
        merra_strat_top_km = 0.0
        merra_strat_peak_km = 0.0

    results = [
        (
            "leipzig_local_25km_max_aot_550nm_maiac_all_valid",
            round(float(maiac_local_all if maiac_local_all is not None else maiac_reg_all), 3),
            "dimensionless",
        ),
        (
            "leipzig_local_25km_max_aot_550nm_maiac_best_qa",
            round(float(maiac_local_best if maiac_local_best is not None else maiac_local_all), 3),
            "dimensionless",
        ),
        (
            "leipzig_local_25km_mean_aot_550nm_maiac",
            round(float(loc_m_mean.get("aot550_all_valid") or 0.0), 3),
            "dimensionless",
        ),
        (
            "leipzig_local_25km_aug22_max_aot_550nm_maiac",
            round(float(aug22_m.get("aot550_all_valid") or maiac_local_all), 3),
            "dimensionless",
        ),
        (
            "leipzig_regional_60km_max_aot_550nm_maiac_all_valid",
            round(float(maiac_reg_all), 3),
            "dimensionless",
        ),
        (
            "leipzig_merra2_max_total_aot_550nm",
            round(merra_tot_aot_max, 3),
            "dimensionless",
        ),
        (
            "leipzig_merra2_max_carbonaceous_smoke_aot_550nm",
            round(merra_smoke_aot_max, 3),
            "dimensionless",
        ),
        (
            "leipzig_merra2_modeled_max_column_smoke_extinction_550nm",
            round(max_total_ext_mm1, 2),
            "Mm^-1",
        ),
        (
            "leipzig_merra2_modeled_max_stratospheric_smoke_extinction_550nm",
            round(max_strat_ext_mm1, 2),
            "Mm^-1",
        ),
        (
            "leipzig_merra2_modeled_utls_smoke_layer_base_altitude",
            round(merra_strat_base_km, 2),
            "km",
        ),
        (
            "leipzig_merra2_modeled_utls_smoke_layer_top_altitude",
            round(merra_strat_top_km, 2),
            "km",
        ),
        (
            "leipzig_merra2_modeled_utls_smoke_peak_altitude",
            round(merra_strat_peak_km, 2),
            "km",
        ),
    ]

    xml_blocks = [
        f"<RESULT>\n  <VARIABLE_NAME>{k}</VARIABLE_NAME>\n  <VALUE>{v}</VALUE>\n  <UNITS>{u}</UNITS>\n</RESULT>"
        for k, v, u in results
    ]
    result_xml = "\n".join(xml_blocks)

    m = geemap.Map()
    m.centerObject(leipzig_pt, 8)
    m.addLayer(
        maiac_max_img.select("aot550_all_valid").clip(regional_aoi),
        {"min": 0.0, "max": 1.5, "palette": ["blue", "cyan", "yellow", "orange", "red", "maroon"]},
        "MAIAC Max 550 nm AOT (Aug 21-22, 2017)",
    )
    m.addLayer(local_aoi, {"color": "white"}, "Leipzig 25 km AOI")
    m.addLayer(regional_aoi, {"color": "gray"}, "Leipzig 60 km Regional AOI")

    return result_xml, m
