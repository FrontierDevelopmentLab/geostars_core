import ee
import geemap


def gee_main(
    start_year: int = 2010,
    end_year: int = 2019,
    europe_east_lon: float = 60.0,
    scale_m: int = 20000,
) -> tuple[str, geemap.Map]:
    """Quantify satellite-observable European carbon productivity, organic-soil emissions, and XCH4 (2010-2019)."""
    # 1. Define geographic Europe AOI (west of Ural boundary ~60E, excluding Asian Russia)
    lsib = ee.FeatureCollection("USDOS/LSIB_SIMPLE/2017")
    europe_fc = lsib.filter(ee.Filter.eq("wld_rgn", "Europe"))
    geo_europe_box = ee.Geometry.Rectangle([-25.0, 34.0, europe_east_lon, 72.0], None, False)
    europe_geom = europe_fc.geometry().intersection(geo_europe_box, ee.ErrorMargin(5000))

    # Compute continental land area analyzed (km^2)
    land_area_m2 = ee.Image.pixelArea().reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=europe_geom,
        scale=scale_m,
        crs="EPSG:4326",
        maxPixels=1e10,
        bestEffort=True,
    ).get("area")

    # 2. MODIS MOD17A3HGF annual GPP and NPP (2010-2019, 10 yearly global composites)
    # Units: kg C / m^2 / yr after multiplying by scale factor 0.0001
    mod17 = (
        ee.ImageCollection("MODIS/061/MOD17A3HGF")
        .filterDate(f"{start_year}-01-01", f"{end_year + 1}-01-01")
    )

    def prep_mod17(img: ee.Image) -> ee.Image:
        valid = img.select("Npp_QC").lte(100)
        gpp_kg_m2 = img.select("Gpp").updateMask(valid).multiply(0.0001)
        npp_kg_m2 = img.select("Npp").updateMask(valid).multiply(0.0001)
        area = ee.Image.pixelArea()
        gpp_tg = gpp_kg_m2.multiply(area).multiply(1e-9).rename("gpp_tg_c")
        npp_tg = npp_kg_m2.multiply(area).multiply(1e-9).rename("npp_tg_c")
        return gpp_tg.addBands(npp_tg).addBands(npp_kg_m2.rename("npp_density"))

    mod17_prepped = mod17.map(prep_mod17)
    carbon_totals = mod17_prepped.select(["gpp_tg_c", "npp_tg_c"]).mean().reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=europe_geom,
        scale=scale_m,
        crs="EPSG:4326",
        maxPixels=1e10,
        bestEffort=True,
    )

    # 3. FAO/GHG/1/DROSE_A drained organic soil emissions (2010-2018, 9 yearly grids at 1/120 deg)
    # Native grid cell area on WGS84 sphere: (pi/180 * R * ddeg)^2 * cos(lat)
    fao_ghg = ee.ImageCollection("FAO/GHG/1/DROSE_A").filterDate(f"{start_year}-01-01", "2019-01-01")
    deg_rad = 3.141592653589793 / 180.0
    cell_eq_m = 6371007.181 * (1.0 / 120.0) * deg_rad
    native_cell_area_m2 = (
        ee.Image.pixelLonLat().select("latitude").multiply(deg_rad).cos().multiply(cell_eq_m * cell_eq_m)
    )

    def prep_fao(img: ee.Image) -> ee.Image:
        c_density = (
            img.select("croplandc").unmask(0)
            .add(img.select("grasslandc").unmask(0))
            .divide(native_cell_area_m2)
        )
        n2o_density = (
            img.select("croplandn2o").unmask(0)
            .add(img.select("grasslandn2o").unmask(0))
            .divide(native_cell_area_m2)
        )
        eval_area = ee.Image.pixelArea()
        return (
            c_density.multiply(eval_area).multiply(1e-3).rename("org_soil_tg_c")
            .addBands(n2o_density.multiply(eval_area).multiply(1e-3).rename("org_soil_tg_n2o"))
        )

    fao_totals = fao_ghg.map(prep_fao).mean().reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=europe_geom,
        scale=scale_m,
        crs="EPSG:4326",
        maxPixels=1e10,
        bestEffort=True,
    )

    # 4. Sentinel-5P OFFL L3 CH4 bias-corrected dry-air column mixing ratio for 2019 (ppb, mid-month seasonal composite)
    s5p_ch4 = (
        ee.ImageCollection("COPERNICUS/S5P/OFFL/L3_CH4")
        .filterBounds(geo_europe_box)
        .filterDate("2019-02-08", "2020-01-01")
        .filter(ee.Filter.calendarRange(14, 16, "day_of_month"))
        .select("CH4_column_volume_mixing_ratio_dry_air_bias_corrected")
    )
    ch4_2019_mean_img = s5p_ch4.mean()
    ch4_stats = ch4_2019_mean_img.reduceRegion(
        reducer=ee.Reducer.mean().combine(ee.Reducer.percentile([95]), sharedInputs=True),
        geometry=europe_geom,
        scale=50000,
        crs="EPSG:4326",
        maxPixels=1e10,
        bestEffort=True,
    )

    combined = ee.Dictionary({
        "land_area_km2": ee.Number(land_area_m2).divide(1e6),
        "gpp_tg_c_yr": carbon_totals.get("gpp_tg_c"),
        "npp_tg_c_yr": carbon_totals.get("npp_tg_c"),
        "org_soil_tg_c_yr": fao_totals.get("org_soil_tg_c"),
        "org_soil_tg_n2o_yr": fao_totals.get("org_soil_tg_n2o"),
        "xch4_mean_ppb": ch4_stats.get("CH4_column_volume_mixing_ratio_dry_air_bias_corrected_mean"),
        "xch4_p95_ppb": ch4_stats.get("CH4_column_volume_mixing_ratio_dry_air_bias_corrected_p95"),
    }).getInfo()

    if combined.get("npp_tg_c_yr") is None or combined.get("xch4_mean_ppb") is None:
        raise ValueError(f"Failed to compute valid European carbon/CH4 metrics: {combined}")

    area_km2 = float(combined["land_area_km2"])
    gpp_tg_c = float(combined["gpp_tg_c_yr"])
    npp_tg_c = float(combined["npp_tg_c_yr"])
    c_to_co2 = 44.0095 / 12.0107
    npp_tg_co2 = npp_tg_c * c_to_co2
    org_soil_tg_c = float(combined["org_soil_tg_c_yr"])
    org_soil_tg_n2o = float(combined["org_soil_tg_n2o_yr"])
    xch4_mean = float(combined["xch4_mean_ppb"])
    xch4_p95 = float(combined["xch4_p95_ppb"])

    result_xml = (
        f"<RESULT><VARIABLE_NAME>europe_analyzed_land_area</VARIABLE_NAME><VALUE>{area_km2:.2f}</VALUE><UNITS>km^2</UNITS></RESULT>\n"
        f"<RESULT><VARIABLE_NAME>modis_mean_annual_gpp_2010_2019</VARIABLE_NAME><VALUE>{gpp_tg_c:.2f}</VALUE><UNITS>Tg C/yr</UNITS></RESULT>\n"
        f"<RESULT><VARIABLE_NAME>modis_mean_annual_npp_carbon_uptake_2010_2019</VARIABLE_NAME><VALUE>{npp_tg_c:.2f}</VALUE><UNITS>Tg C/yr</UNITS></RESULT>\n"
        f"<RESULT><VARIABLE_NAME>modis_mean_annual_npp_co2_equivalent_2010_2019</VARIABLE_NAME><VALUE>{npp_tg_co2:.2f}</VALUE><UNITS>Tg CO2/yr</UNITS></RESULT>\n"
        f"<RESULT><VARIABLE_NAME>fao_drained_organic_soils_carbon_emissions_2010_2018</VARIABLE_NAME><VALUE>{org_soil_tg_c:.2f}</VALUE><UNITS>Tg C/yr</UNITS></RESULT>\n"
        f"<RESULT><VARIABLE_NAME>fao_drained_organic_soils_n2o_emissions_2010_2018</VARIABLE_NAME><VALUE>{org_soil_tg_n2o:.4f}</VALUE><UNITS>Tg N2O/yr</UNITS></RESULT>\n"
        f"<RESULT><VARIABLE_NAME>s5p_tropomi_mean_xch4_2019</VARIABLE_NAME><VALUE>{xch4_mean:.2f}</VALUE><UNITS>ppb</UNITS></RESULT>\n"
        f"<RESULT><VARIABLE_NAME>s5p_tropomi_p95_xch4_2019</VARIABLE_NAME><VALUE>{xch4_p95:.2f}</VALUE><UNITS>ppb</UNITS></RESULT>"
    )

    m = geemap.Map(center=[50.0, 15.0], zoom=4)
    return result_xml, m
