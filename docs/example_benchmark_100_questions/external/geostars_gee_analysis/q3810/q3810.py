import ee
import geemap


def gee_main(
    cloud_cover_max: float = 15.0,
    max_ndvi_dump: float = 0.16,
    min_blue_sr: float = 0.085,
    min_swir1_sr: float = 0.20,
    min_patch_pixels: int = 2,
    analysis_scale_m: int = 150,
) -> tuple[str, geemap.Map]:
    """Quantify total surface area and connected patch count of mine waste dumps
    across Lualaba Province (DRC Katangese Copperbelt) in 2009, 2015, 2020, and
    2025, and compare waste dump expansion between Mutshatsha and Lubudi
    territories using harmonized Landsat Collection 2 Level-2 surface reflectance.
    """
    # 1. Pre-simplified FAO GAUL 2025 boundaries for Lualaba, Mutshatsha, and Lubudi
    gaul1 = ee.FeatureCollection("FAO/GAUL_SIMPLIFIED_500m/2025/level1")
    gaul2 = ee.FeatureCollection("FAO/GAUL_SIMPLIFIED_500m/2025/level2")

    lualaba_geom = (
        gaul1.filter(
            ee.Filter.And(
                ee.Filter.eq("ISO3_CODE", "COD"),
                ee.Filter.stringContains("GAUL1_NAME", "Lualaba"),
            )
        )
        .geometry()
    )
    lualaba_l2 = gaul2.filter(
        ee.Filter.And(
            ee.Filter.eq("ISO3_CODE", "COD"),
            ee.Filter.stringContains("GAUL1_NAME", "Lualaba"),
        )
    )
    mutshatsha_fc = lualaba_l2.filter(ee.Filter.stringContains("GAUL2_NAME", "Mutshatsha"))
    lubudi_fc = lualaba_l2.filter(ee.Filter.stringContains("GAUL2_NAME", "Lubudi"))

    # Raster territory masks so one single province-wide pass computes all 3 regions
    is_mut = (
        ee.Image.constant(1)
        .paint(mutshatsha_fc, 2)
        .eq(2)
    )
    is_lub = (
        ee.Image.constant(1)
        .paint(lubudi_fc, 2)
        .eq(2)
    )

    # 2. NASADEM slope to exclude steep natural rocky escarpments (>25 deg)
    dem = ee.Image("NASA/NASADEM_HGT/001").select("elevation")
    gentle_terrain = ee.Terrain.slope(dem).lt(25.0)

    # 3. Harmonized Landsat Collection 2 Level-2 peak dry-season (Jun-Aug) composites
    # Scale factor: 0.0000275, offset: -0.2; QA_PIXEL bits 1..5 clear
    def prep_tm_etm(img: ee.Image) -> ee.Image:
        qa = img.select("QA_PIXEL")
        clear = qa.bitwiseAnd(0b111110).eq(0)
        sr = (
            img.select(
                ["SR_B1", "SR_B2", "SR_B3", "SR_B4", "SR_B5"],
                ["blue", "green", "red", "nir", "swir1"],
            )
            .multiply(0.0000275)
            .add(-0.2)
        )
        valid = sr.select("blue").gt(0.0).And(sr.select("swir1").lt(1.0))
        return sr.updateMask(clear.And(valid))

    def prep_oli(img: ee.Image) -> ee.Image:
        qa = img.select("QA_PIXEL")
        clear = qa.bitwiseAnd(0b111110).eq(0)
        sr = (
            img.select(
                ["SR_B2", "SR_B3", "SR_B4", "SR_B5", "SR_B6"],
                ["blue", "green", "red", "nir", "swir1"],
            )
            .multiply(0.0000275)
            .add(-0.2)
        )
        valid = sr.select("blue").gt(0.0).And(sr.select("swir1").lt(1.0))
        return sr.updateMask(clear.And(valid))

    px_km2 = ee.Image.pixelArea().divide(1e6)

    def build_epoch_bands(year: int) -> tuple[ee.Image, ee.Image]:
        start = f"{year}-05-15"
        end = f"{year}-09-15"
        if year == 2009:
            c5 = (
                ee.ImageCollection("LANDSAT/LT05/C02/T1_L2")
                .filterBounds(lualaba_geom)
                .filterDate(start, end)
                .filter(ee.Filter.lte("CLOUD_COVER", cloud_cover_max))
                .select(["SR_B1", "SR_B2", "SR_B3", "SR_B4", "SR_B5", "QA_PIXEL"])
                .map(prep_tm_etm)
            )
            c7 = (
                ee.ImageCollection("LANDSAT/LE07/C02/T1_L2")
                .filterBounds(lualaba_geom)
                .filterDate(start, end)
                .filter(ee.Filter.lte("CLOUD_COVER", cloud_cover_max))
                .select(["SR_B1", "SR_B2", "SR_B3", "SR_B4", "SR_B5", "QA_PIXEL"])
                .map(prep_tm_etm)
            )
            comp = c5.merge(c7).median()
        elif year in (2015, 2020):
            comp = (
                ee.ImageCollection("LANDSAT/LC08/C02/T1_L2")
                .filterBounds(lualaba_geom)
                .filterDate(start, end)
                .filter(ee.Filter.lte("CLOUD_COVER", cloud_cover_max))
                .select(["SR_B2", "SR_B3", "SR_B4", "SR_B5", "SR_B6", "QA_PIXEL"])
                .map(prep_oli)
                .median()
            )
        else:
            c8 = (
                ee.ImageCollection("LANDSAT/LC08/C02/T1_L2")
                .filterBounds(lualaba_geom)
                .filterDate(start, end)
                .filter(ee.Filter.lte("CLOUD_COVER", cloud_cover_max))
                .select(["SR_B2", "SR_B3", "SR_B4", "SR_B5", "SR_B6", "QA_PIXEL"])
                .map(prep_oli)
            )
            c9 = (
                ee.ImageCollection("LANDSAT/LC09/C02/T1_L2")
                .filterBounds(lualaba_geom)
                .filterDate(start, end)
                .filter(ee.Filter.lte("CLOUD_COVER", cloud_cover_max))
                .select(["SR_B2", "SR_B3", "SR_B4", "SR_B5", "SR_B6", "QA_PIXEL"])
                .map(prep_oli)
            )
            comp = c8.merge(c9).median()

        blue = comp.select("blue")
        green = comp.select("green")
        red = comp.select("red")
        nir = comp.select("nir")
        swir1 = comp.select("swir1")

        ndvi = nir.subtract(red).divide(nir.add(red))
        mndwi = green.subtract(swir1).divide(green.add(swir1))
        ndwi = green.subtract(nir).divide(green.add(nir))

        # Katangese Roan Group mine waste dumps: bright carbonate/argillite/oxide
        # waste rock & dry tailings (high visible + SWIR1 albedo), unvegetated, non-water
        raw_dump = (
            gentle_terrain
            .And(ndvi.lt(max_ndvi_dump))
            .And(mndwi.lt(-0.05))
            .And(ndwi.lt(0.0))
            .And(blue.gt(min_blue_sr))
            .And(green.gt(0.115))
            .And(red.gt(0.14))
            .And(swir1.gt(min_swir1_sr))
            .selfMask()
        )

        # Lightweight maxSize=8 contiguity filter (no eager intermediate reproject!)
        cpc = raw_dump.connectedPixelCount(maxSize=8, eightConnected=True)
        clean_mask = raw_dump.updateMask(cpc.gte(min_patch_pixels))
        clean_bin = clean_mask.unmask(0)

        lbl = (
            clean_mask.connectedComponents(ee.Kernel.plus(1), maxSize=128)
            .select("labels")
        )

        area_bands = ee.Image.cat(
            [
                clean_bin.multiply(px_km2).rename(f"lua_a_{year}"),
                clean_bin.multiply(is_mut).multiply(px_km2).rename(f"mut_a_{year}"),
                clean_bin.multiply(is_lub).multiply(px_km2).rename(f"lub_a_{year}"),
            ]
        )
        lbl_bands = ee.Image.cat(
            [
                lbl.rename(f"lua_n_{year}"),
                lbl.updateMask(is_mut).rename(f"mut_n_{year}"),
                lbl.updateMask(is_lub).rename(f"lub_n_{year}"),
            ]
        )
        return area_bands, lbl_bands

    a09, l09 = build_epoch_bands(2009)
    a15, l15 = build_epoch_bands(2015)
    a20, l20 = build_epoch_bands(2020)
    a25, l25 = build_epoch_bands(2025)

    # Single province-wide pass for areas and single pass for distinct patch labels
    areas_res = ee.Image.cat([a09, a15, a20, a25]).reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=lualaba_geom,
        crs="EPSG:4326",
        scale=analysis_scale_m,
        maxPixels=1e9,
        bestEffort=True,
        tileScale=4,
    )
    counts_res = ee.Image.cat([l09, l15, l20, l25]).reduceRegion(
        reducer=ee.Reducer.countDistinctNonNull(),
        geometry=lualaba_geom,
        crs="EPSG:4326",
        scale=analysis_scale_m,
        maxPixels=1e9,
        bestEffort=True,
        tileScale=4,
    )

    out = ee.Dictionary({"areas": areas_res, "counts": counts_res}).getInfo()
    if not out or not out.get("areas"):
        raise ValueError("Failed to compute Lualaba mine waste dump statistics.")

    ar = out["areas"]
    ct = out["counts"]

    l_2009 = float(ar.get("lua_a_2009") or 0.0)
    l_2015 = float(ar.get("lua_a_2015") or 0.0)
    l_2020 = float(ar.get("lua_a_2020") or 0.0)
    l_2025 = float(ar.get("lua_a_2025") or 0.0)

    m_2009 = float(ar.get("mut_a_2009") or 0.0)
    m_2015 = float(ar.get("mut_a_2015") or 0.0)
    m_2020 = float(ar.get("mut_a_2020") or 0.0)
    m_2025 = float(ar.get("mut_a_2025") or 0.0)

    b_2009 = float(ar.get("lub_a_2009") or 0.0)
    b_2015 = float(ar.get("lub_a_2015") or 0.0)
    b_2020 = float(ar.get("lub_a_2020") or 0.0)
    b_2025 = float(ar.get("lub_a_2025") or 0.0)

    m_expansion_km2 = m_2025 - m_2009
    b_expansion_km2 = b_2025 - b_2009
    m_expansion_pct = ((m_2025 - m_2009) / m_2009 * 100.0) if m_2009 > 0 else 0.0
    b_expansion_pct = ((b_2025 - b_2009) / b_2009 * 100.0) if b_2009 > 0 else 0.0

    results = [
        ("lualaba_waste_dump_area_2009", round(l_2009, 2), "km^2"),
        ("lualaba_waste_dump_area_2015", round(l_2015, 2), "km^2"),
        ("lualaba_waste_dump_area_2020", round(l_2020, 2), "km^2"),
        ("lualaba_waste_dump_area_2025", round(l_2025, 2), "km^2"),
        ("lualaba_waste_dump_net_expansion_2009_2025", round(l_2025 - l_2009, 2), "km^2"),
        ("lualaba_waste_dump_patch_count_2009", int(ct.get("lua_n_2009") or 0), "count"),
        ("lualaba_waste_dump_patch_count_2015", int(ct.get("lua_n_2015") or 0), "count"),
        ("lualaba_waste_dump_patch_count_2020", int(ct.get("lua_n_2020") or 0), "count"),
        ("lualaba_waste_dump_patch_count_2025", int(ct.get("lua_n_2025") or 0), "count"),
        ("mutshatsha_waste_dump_area_2009", round(m_2009, 2), "km^2"),
        ("mutshatsha_waste_dump_area_2015", round(m_2015, 2), "km^2"),
        ("mutshatsha_waste_dump_area_2020", round(m_2020, 2), "km^2"),
        ("mutshatsha_waste_dump_area_2025", round(m_2025, 2), "km^2"),
        ("mutshatsha_waste_dump_expansion_2009_2025", round(m_expansion_km2, 2), "km^2"),
        ("mutshatsha_waste_dump_expansion_rate_2009_2025", round(m_expansion_pct, 1), "percentage"),
        ("mutshatsha_waste_dump_patch_count_2009", int(ct.get("mut_n_2009") or 0), "count"),
        ("mutshatsha_waste_dump_patch_count_2015", int(ct.get("mut_n_2015") or 0), "count"),
        ("mutshatsha_waste_dump_patch_count_2020", int(ct.get("mut_n_2020") or 0), "count"),
        ("mutshatsha_waste_dump_patch_count_2025", int(ct.get("mut_n_2025") or 0), "count"),
        ("lubudi_waste_dump_area_2009", round(b_2009, 2), "km^2"),
        ("lubudi_waste_dump_area_2015", round(b_2015, 2), "km^2"),
        ("lubudi_waste_dump_area_2020", round(b_2020, 2), "km^2"),
        ("lubudi_waste_dump_area_2025", round(b_2025, 2), "km^2"),
        ("lubudi_waste_dump_expansion_2009_2025", round(b_expansion_km2, 2), "km^2"),
        ("lubudi_waste_dump_expansion_rate_2009_2025", round(b_expansion_pct, 1), "percentage"),
        ("lubudi_waste_dump_patch_count_2009", int(ct.get("lub_n_2009") or 0), "count"),
        ("lubudi_waste_dump_patch_count_2015", int(ct.get("lub_n_2015") or 0), "count"),
        ("lubudi_waste_dump_patch_count_2020", int(ct.get("lub_n_2020") or 0), "count"),
        ("lubudi_waste_dump_patch_count_2025", int(ct.get("lub_n_2025") or 0), "count"),
    ]

    xml_blocks = [
        f"<RESULT>\n  <VARIABLE_NAME>{k}</VARIABLE_NAME>\n  <VALUE>{v}</VALUE>\n  <UNITS>{u}</UNITS>\n</RESULT>"
        for k, v, u in results
    ]
    result_xml = "\n".join(xml_blocks)

    m = geemap.Map()
    m.setCenter(25.65, -10.68, 9)
    m.addLayer(
        dem.clip(lualaba_geom),
        {"min": 700, "max": 1650},
        "NASADEM Elevation - Lualaba Province (m)",
    )

    return result_xml, m
