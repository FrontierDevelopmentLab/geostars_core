import ee
import geemap


def gee_main(
    wui_buffer_m: float = 200.0,
    large_fire_min_ha: float = 100.0,
    firecci_min_conf: float = 50.0,
) -> tuple[str, geemap.Map]:
    """Compare WUI proportion, fuel fragmentation, large wildland fire (>=100 ha) spatial extent,
    maximum fire patch size, and recurrence between Bouches-du-Rhone (west) and Var (east).
    """
    # 1. Load French administrative boundaries (Bouches-du-Rhone and Var)
    gaul2 = ee.FeatureCollection("FAO/GAUL_SIMPLIFIED_500m/2025/level2").filter(
        ee.Filter.eq("ISO3_CODE", "FRA")
    )

    bdr_fc = gaul2.filter(
        ee.Filter.Or(
            ee.Filter.stringContains("GAUL2_NAME", "Bouches"),
            ee.Filter.stringContains("DISP_EN", "Bouches"),
        )
    )
    var_fc = gaul2.filter(ee.Filter.eq("GAUL2_NAME", "Var"))

    if bdr_fc.size().getInfo() == 0 or var_fc.size().getInfo() == 0:
        se_france = gaul2.filterBounds(ee.Geometry.Rectangle([4.2, 43.0, 6.95, 43.95]))
        bdr_fc = se_france.filter(ee.Filter.stringContains("DISP_EN", "Bouches"))
        var_fc = se_france.filter(ee.Filter.stringContains("DISP_EN", "Var"))
        if bdr_fc.size().getInfo() == 0 or var_fc.size().getInfo() == 0:
            raise ValueError("Could not locate Bouches-du-Rhone or Var in GAUL2.")

    bdr_geom = bdr_fc.geometry()
    var_geom = var_fc.geometry()
    combined_geom = bdr_geom.union(var_geom, maxError=100)

    # 2. CORINE Land Cover (100m): 1990 baseline and 2018 end-of-period
    clc_col = ee.ImageCollection("COPERNICUS/CORINE/V20/100m")
    clc_1990 = clc_col.filterDate("1986-01-01", "1998-12-31").first().select("landcover")
    clc_2018 = clc_col.filterDate("2017-01-01", "2018-12-31").first().select("landcover")

    # Wildland fuel envelope (forests 311..313, garrigue/maquis shrublands 321..324, sparse/burnt 333..334)
    # Excludes Camargue wetlands/marshes (411..423) and irrigated rice/croplands (211..244)
    wildland_1990 = clc_1990.gte(311).And(clc_1990.lte(324)).Or(
        clc_1990.gte(333).And(clc_1990.lte(334))
    )
    wildland_2018 = clc_2018.gte(311).And(clc_2018.lte(324)).Or(
        clc_2018.gte(333).And(clc_2018.lte(334))
    )
    wildland_envelope = wildland_1990.Or(wildland_2018)

    def build_landscape_layers(clc_img: ee.Image) -> ee.Image:
        artificial = clc_img.gte(111).And(clc_img.lte(142))
        wildland = clc_img.gte(311).And(clc_img.lte(324)).Or(
            clc_img.gte(333).And(clc_img.lte(334))
        )
        near_artificial = artificial.focalMax(
            radius=wui_buffer_m, kernelType="circle", units="meters"
        )
        near_wildland = wildland.focalMax(
            radius=wui_buffer_m, kernelType="circle", units="meters"
        )
        wui_zone = (wildland.And(near_artificial)).Or(artificial.And(near_wildland))

        # Core unfragmented wildland (> 500 m from non-wildland urban/agricultural fuel breaks)
        non_wildland = wildland.Not()
        near_non_wildland = non_wildland.focalMax(
            radius=500.0, kernelType="circle", units="meters"
        )
        core_wildland = wildland.And(near_non_wildland.Not())

        # Fragmented wildland edge (100m wildland pixels bordering non-wildland breaks)
        wildland_edge = wildland.And(
            non_wildland.focalMax(radius=100.0, kernelType="square", units="meters")
        )

        ha = ee.Image.pixelArea().divide(10000.0)
        return ee.Image.cat(
            [
                ha.rename("total_ha"),
                artificial.multiply(ha).rename("artificial_ha"),
                wildland.multiply(ha).rename("wildland_ha"),
                wui_zone.multiply(ha).rename("wui_ha"),
                core_wildland.multiply(ha).rename("core_wildland_ha"),
                wildland_edge.multiply(ha).rename("edge_wildland_ha"),
            ]
        )

    ls_1990 = build_landscape_layers(clc_1990)
    ls_2018 = build_landscape_layers(clc_2018)

    # 3. Annual Wildland Burned Area, Large Fires (>= 100 ha), Max Patch Extent, and Recurrence (2001-2017)
    firecci = (
        ee.ImageCollection("ESA/CCI/FireCCI/5_1")
        .filterDate("2001-01-01", "2018-01-01")
        .filterBounds(combined_geom)
    )
    mcd64 = (
        ee.ImageCollection("MODIS/061/MCD64A1")
        .filterDate("2001-01-01", "2018-01-01")
        .filterBounds(combined_geom)
    )

    years = ee.List.sequence(2001, 2017)
    proj_250m = ee.Projection("EPSG:3035").atScale(250)

    def annual_fire_layers(yr):
        yr = ee.Number(yr)
        start = ee.Date.fromYMD(yr, 1, 1)
        end = start.advance(1, "year")

        monthly_cci = firecci.filterDate(start, end).map(
            lambda img: img.select("BurnDate")
            .gt(0)
            .And(img.select("ConfidenceLevel").gte(firecci_min_conf))
        )
        burned_cci = ee.Image(
            ee.Algorithms.If(
                monthly_cci.size().gt(0),
                monthly_cci.max().unmask(0),
                ee.Image.constant(0),
            )
        ).gt(0)

        # Restrict to Mediterranean forest & shrubland wildland envelope (excludes Camargue rice/marsh fires)
        wild_burn_cci = burned_cci.And(wildland_envelope).reproject(proj_250m)

        # Connected patch size at 250m (1024 pixels = 6,400 ha max tracked at 250m)
        conn_px_250 = wild_burn_cci.selfMask().connectedPixelCount(1024, True).unmask(0)
        patch_ha_250 = conn_px_250.multiply(ee.Image.pixelArea().divide(10000.0))
        large_fire_cci = patch_ha_250.gte(large_fire_min_ha)

        # Also compute 500m connected patch size (1024 pixels = 25,600 ha) to capture multi-thousand-ha massifs
        proj_500m = ee.Projection("EPSG:3035").atScale(500)
        wild_burn_500 = wild_burn_cci.reproject(proj_500m)
        conn_px_500 = wild_burn_500.selfMask().connectedPixelCount(1024, True).unmask(0)
        patch_ha_500 = conn_px_500.multiply(25.0)

        # MCD64A1 wildland burned cross-check
        monthly_mcd = mcd64.filterDate(start, end).map(
            lambda img: img.select("BurnDate").gt(0)
        )
        burned_mcd = (
            ee.Image(
                ee.Algorithms.If(
                    monthly_mcd.size().gt(0),
                    monthly_mcd.max().unmask(0),
                    ee.Image.constant(0),
                )
            )
            .gt(0)
            .And(wildland_envelope)
        )

        return ee.Image.cat(
            [
                wild_burn_cci.rename("wild_burned_yr"),
                large_fire_cci.rename("large_fire_yr"),
                patch_ha_500.rename("patch_ha_500"),
                burned_mcd.rename("wild_mcd64_yr"),
            ]
        ).set("year", yr)

    annual_ic = ee.ImageCollection.fromImages(years.map(annual_fire_layers))

    ha_img = ee.Image.pixelArea().divide(10000.0)
    burn_count_cci = annual_ic.select("wild_burned_yr").sum()
    large_fire_count_cci = annual_ic.select("large_fire_yr").sum()
    max_patch_ha_img = annual_ic.select("patch_ha_500").max()
    burn_count_mcd = annual_ic.select("wild_mcd64_yr").sum()

    fire_summary_img = ee.Image.cat(
        [
            burn_count_cci.multiply(ha_img).rename("cum_burned_ha_cci"),
            large_fire_count_cci.multiply(ha_img).rename("cum_large_fire_ha_cci"),
            large_fire_count_cci.gt(0).multiply(ha_img).rename("footprint_large_fire_ha_cci"),
            burn_count_cci.gte(2).multiply(ha_img).rename("recurrent_burned_ha_cci"),
            large_fire_count_cci.gte(2).multiply(ha_img).rename("recurrent_large_fire_ha_cci"),
            burn_count_mcd.multiply(ha_img).rename("cum_burned_ha_mcd64"),
        ]
    )

    def summarize_region(geom: ee.Geometry) -> dict:
        s1990 = ls_1990.reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=geom,
            scale=100,
            maxPixels=1e10,
            bestEffort=True,
        )
        s2018 = ls_2018.reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=geom,
            scale=100,
            maxPixels=1e10,
            bestEffort=True,
        )
        sfire = fire_summary_img.reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=geom,
            scale=250,
            maxPixels=1e10,
            bestEffort=True,
        )
        smax = ee.Image.cat(
            [
                burn_count_cci.rename("max_rec"),
                max_patch_ha_img.rename("max_patch_ha"),
            ]
        ).reduceRegion(
            reducer=ee.Reducer.max(),
            geometry=geom,
            scale=500,
            maxPixels=1e10,
            bestEffort=True,
        )
        return ee.Dictionary(
            {
                "s1990": s1990,
                "s2018": s2018,
                "sfire": sfire,
                "smax": smax,
            }
        ).getInfo()

    bdr_stats = summarize_region(bdr_geom)
    var_stats = summarize_region(var_geom)

    if bdr_stats is None or var_stats is None:
        raise ValueError("Failed to compute regional statistics for Bouches-du-Rhone or Var.")

    def derive_metrics(st: dict) -> dict:
        s90 = st["s1990"]
        s18 = st["s2018"]
        sf = st["sfire"]
        sm = st["smax"]
        tot_ha = float(s18["total_ha"])
        wild_ha = float(s18["wildland_ha"])
        art_ha = float(s18["artificial_ha"])
        wui_ha = float(s18["wui_ha"])
        wui90_ha = float(s90["wui_ha"])
        core_ha = float(s18["core_wildland_ha"])
        edge_ha = float(s18["edge_wildland_ha"])

        return {
            "artificial_pct_2018": 100.0 * art_ha / tot_ha,
            "wildland_pct_2018": 100.0 * wild_ha / tot_ha,
            "wui_pct_1990": 100.0 * wui90_ha / float(s90["total_ha"]),
            "wui_pct_2018": 100.0 * wui_ha / tot_ha,
            "wui_to_wildland_ratio_pct": 100.0 * wui_ha / max(wild_ha, 1.0),
            "core_unfragmented_wildland_pct": 100.0 * core_ha / max(wild_ha, 1.0),
            "fragmented_edge_wildland_pct": 100.0 * edge_ha / max(wild_ha, 1.0),
            "cum_wildland_burned_ha": float(sf["cum_burned_ha_cci"]),
            "cum_large_fire_ha": float(sf["cum_large_fire_ha_cci"]),
            "max_single_fire_patch_ha": float(sm.get("max_patch_ha") or 0.0),
            "recurrent_wildland_burned_ha": float(sf["recurrent_burned_ha_cci"]),
            "recurrent_large_fire_ha": float(sf["recurrent_large_fire_ha_cci"]),
            "cum_wildland_mcd64_ha": float(sf["cum_burned_ha_mcd64"]),
            "max_recurrence_count": int(sm.get("max_rec") or 0),
        }

    m_bdr = derive_metrics(bdr_stats)
    m_var = derive_metrics(var_stats)

    results = [
        ("bouches_du_rhone_artificial_cover_2018", round(m_bdr["artificial_pct_2018"], 2), "percentage"),
        ("var_artificial_cover_2018", round(m_var["artificial_pct_2018"], 2), "percentage"),
        ("bouches_du_rhone_wildland_cover_2018", round(m_bdr["wildland_pct_2018"], 2), "percentage"),
        ("var_wildland_cover_2018", round(m_var["wildland_pct_2018"], 2), "percentage"),
        ("bouches_du_rhone_wui_proportion_1990", round(m_bdr["wui_pct_1990"], 2), "percentage"),
        ("bouches_du_rhone_wui_proportion_2018", round(m_bdr["wui_pct_2018"], 2), "percentage"),
        ("var_wui_proportion_1990", round(m_var["wui_pct_1990"], 2), "percentage"),
        ("var_wui_proportion_2018", round(m_var["wui_pct_2018"], 2), "percentage"),
        ("bouches_du_rhone_wui_to_wildland_ratio", round(m_bdr["wui_to_wildland_ratio_pct"], 2), "percentage"),
        ("var_wui_to_wildland_ratio", round(m_var["wui_to_wildland_ratio_pct"], 2), "percentage"),
        ("bouches_du_rhone_core_unfragmented_wildland_share", round(m_bdr["core_unfragmented_wildland_pct"], 2), "percentage"),
        ("var_core_unfragmented_wildland_share", round(m_var["core_unfragmented_wildland_pct"], 2), "percentage"),
        ("bouches_du_rhone_fragmented_edge_wildland_share", round(m_bdr["fragmented_edge_wildland_pct"], 2), "percentage"),
        ("var_fragmented_edge_wildland_share", round(m_var["fragmented_edge_wildland_pct"], 2), "percentage"),
        ("bouches_du_rhone_large_wildland_fire_burned_area_2001_2017", round(m_bdr["cum_large_fire_ha"], 1), "ha"),
        ("var_large_wildland_fire_burned_area_2001_2017", round(m_var["cum_large_fire_ha"], 1), "ha"),
        ("bouches_du_rhone_max_single_fire_patch_area_2001_2017", round(m_bdr["max_single_fire_patch_ha"], 1), "ha"),
        ("var_max_single_fire_patch_area_2001_2017", round(m_var["max_single_fire_patch_ha"], 1), "ha"),
        ("bouches_du_rhone_total_wildland_burned_area_firecci_2001_2017", round(m_bdr["cum_wildland_burned_ha"], 1), "ha"),
        ("var_total_wildland_burned_area_firecci_2001_2017", round(m_var["cum_wildland_burned_ha"], 1), "ha"),
        ("bouches_du_rhone_total_wildland_burned_area_mcd64_2001_2017", round(m_bdr["cum_wildland_mcd64_ha"], 1), "ha"),
        ("var_total_wildland_burned_area_mcd64_2001_2017", round(m_var["cum_wildland_mcd64_ha"], 1), "ha"),
        ("bouches_du_rhone_recurrent_large_wildland_fire_area_2001_2017", round(m_bdr["recurrent_large_fire_ha"], 1), "ha"),
        ("var_recurrent_large_wildland_fire_area_2001_2017", round(m_var["recurrent_large_fire_ha"], 1), "ha"),
    ]

    xml_blocks = [
        f"<RESULT>\n  <VARIABLE_NAME>{k}</VARIABLE_NAME>\n  <VALUE>{v}</VALUE>\n  <UNITS>{u}</UNITS>\n</RESULT>"
        for k, v, u in results
    ]
    result_xml = "\n".join(xml_blocks)

    m = geemap.Map()
    m.centerObject(combined_geom, 8)
    m.addLayer(clc_2018.clip(combined_geom), {"min": 111, "max": 334}, "CORINE 2018 Land Cover")
    m.addLayer(
        burn_count_cci.clip(combined_geom).selfMask(),
        {"min": 1, "max": 3, "palette": ["orange", "red", "purple"]},
        "Wildland FireCCI51 Burn Recurrence (2001-2017)",
    )
    m.addLayer(bdr_fc, {"color": "blue"}, "Bouches-du-Rhone (West)")
    m.addLayer(var_fc, {"color": "yellow"}, "Var (East)")

    return result_xml, m
