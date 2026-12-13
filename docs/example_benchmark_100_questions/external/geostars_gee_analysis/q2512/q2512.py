import ee
import geemap


def gee_main(
    salar_max_elev_m: float = 2345.0,
    salar_max_slope_deg: float = 2.5,
    pond_mndwi_threshold: float = 0.05,
    sar_z_threshold: float = 1.5,
) -> tuple[str, geemap.Map]:
    """Quantify active lithium brine extraction footprints and EO observables in Salar de Atacama (2020-2023).

    Note: Google Earth Engine hosts Sentinel-1 GRD amplitude (COPERNICUS/S1_GRD) without
    Single Look Complex (SLC) interferometric phase, so mm/yr InSAR subsidence velocity
    cannot be inverted directly in GEE. We quantify:
      1) Salar de Atacama flat salt crust area from COPERNICUS/DEM/GLO30_2024_1 (km^2),
      2) Active lithium brine evaporation pond footprint in 2020 and 2023 and net expansion
         from COPERNICUS/S2_SR_HARMONIZED (km^2),
      3) Active southern wellfield SAR/SWIR surface disturbance footprint and VV backscatter
         rate (2020-2023) from COPERNICUS/S1_GRD + COPERNICUS/S2_SR_HARMONIZED,
      4) DEM-referenced, background-normalized spaceborne LiDAR vertical elevation rate
         over active non-pond wellfields from LARSE/GEDI/GEDI02_A_002_MONTHLY (mm/year).
    """
    basin_aoi = ee.Geometry.Rectangle([-68.60, -23.88, -68.02, -23.12])
    wellfield_zone = ee.Geometry.Rectangle([-68.50, -23.78, -68.14, -23.38])
    reference_zone = ee.Geometry.Rectangle([-68.40, -23.36, -68.16, -23.18])

    # 1. Delineate flat Salar de Atacama evaporite floor using Copernicus GLO-30 DEM (2024_1)
    dem_col = (
        ee.ImageCollection("COPERNICUS/DEM/GLO30_2024_1")
        .filterBounds(basin_aoi)
        .select("DEM")
    )
    dem = dem_col.mosaic().setDefaultProjection("EPSG:4326", None, 30).clip(basin_aoi)
    slope = ee.Terrain.slope(dem)
    salar_mask = dem.lte(salar_max_elev_m).And(slope.lte(salar_max_slope_deg))

    pixel_area_km2 = ee.Image.pixelArea().divide(1e6)

    # 2. Sentinel-2 Surface Reflectance (2020 vs 2023) for brine ponds & halite SWIR moisture change
    def mask_s2(img: ee.Image) -> ee.Image:
        qa = img.select("QA60")
        scl = img.select("SCL")
        clear = (
            qa.bitwiseAnd(1 << 10)
            .eq(0)
            .And(qa.bitwiseAnd(1 << 11).eq(0))
            .And(scl.neq(3))
            .And(scl.neq(8))
            .And(scl.neq(9))
            .And(scl.neq(10))
        )
        scaled = img.select(["B3", "B4", "B8", "B8A", "B11", "B12"]).multiply(0.0001)
        mndwi = scaled.normalizedDifference(["B3", "B11"]).rename("MNDWI")
        ndmi = scaled.normalizedDifference(["B8A", "B11"]).rename("NDMI")
        swir1 = scaled.select("B11").rename("SWIR1")
        return ee.Image.cat([mndwi, ndmi, swir1]).updateMask(clear).copyProperties(img, ["system:time_start"])

    s2_2020 = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(basin_aoi)
        .filterDate("2020-01-01", "2021-01-01")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 20))
        .map(mask_s2)
        .median()
    )
    s2_2023 = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(basin_aoi)
        .filterDate("2023-01-01", "2024-01-01")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 20))
        .map(mask_s2)
        .median()
    )

    ponds_2020 = (
        s2_2020.select("MNDWI")
        .gt(pond_mndwi_threshold)
        .And(s2_2020.select("SWIR1").lt(0.18))
        .And(salar_mask)
        .clip(wellfield_zone)
    )
    ponds_2023 = (
        s2_2023.select("MNDWI")
        .gt(pond_mndwi_threshold)
        .And(s2_2023.select("SWIR1").lt(0.18))
        .And(salar_mask)
        .clip(wellfield_zone)
    )
    any_pond = ponds_2020.Or(ponds_2023)
    non_pond_salar = salar_mask.And(any_pond.unmask(0, False).Not())

    ndmi_diff = s2_2023.select("NDMI").subtract(s2_2020.select("NDMI")).updateMask(non_pond_salar)

    # 3. Sentinel-1 C-band SAR GRD (2020-2023) annual VV composites in consistent orbit pass
    s1_iw = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(basin_aoi)
        .filterDate("2020-01-01", "2024-01-01")
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
    )
    desc_col = s1_iw.filter(ee.Filter.eq("orbitProperties_pass", "DESCENDING"))
    asc_col = s1_iw.filter(ee.Filter.eq("orbitProperties_pass", "ASCENDING"))
    desc_2023_n = desc_col.filterDate("2023-01-01", "2024-01-01").size()
    asc_2023_n = asc_col.filterDate("2023-01-01", "2024-01-01").size()
    s1_base = ee.ImageCollection(ee.Algorithms.If(desc_2023_n.gte(asc_2023_n), desc_col, asc_col)).select("VV")

    years = [2020, 2021, 2022, 2023]
    annual_s1_imgs = []
    for yr in years:
        yr_med = s1_base.filterDate(f"{yr}-01-01", f"{yr + 1}-01-01").median().rename("VV")
        t_band = ee.Image.constant(yr - 2020.0).toFloat().rename("t")
        annual_s1_imgs.append(ee.Image.cat([t_band, yr_med.toFloat()]))

    s1_annual_col = ee.ImageCollection(annual_s1_imgs)
    s1_fit = s1_annual_col.reduce(ee.Reducer.linearFit())
    s1_vv_slope = s1_fit.select("scale").updateMask(non_pond_salar).rename("vv_rate_db_yr")

    # RPC 1: Reference zone baseline statistics + dataset size checks
    prelim = ee.Dictionary(
        {
            "dem_size": dem_col.size(),
            "s1_2023_max": desc_2023_n.max(asc_2023_n),
            "ref": ee.Image.cat([s1_vv_slope, ndmi_diff.rename("ndmi_diff")]).reduceRegion(
                reducer=ee.Reducer.mean().combine(ee.Reducer.stdDev(), sharedInputs=True),
                geometry=reference_zone,
                scale=120,
                maxPixels=1e9,
                bestEffort=True,
            ),
        }
    ).getInfo()

    if prelim["dem_size"] == 0 or prelim["s1_2023_max"] == 0:
        raise ValueError(f"Missing DEM or Sentinel-1 imagery: {prelim}")
    ref_stats = prelim["ref"]
    if ref_stats.get("vv_rate_db_yr_mean") is None or ref_stats.get("ndmi_diff_mean") is None:
        raise ValueError(f"Reference zone statistics returned null: {ref_stats}")

    ref_vv_mean = float(ref_stats["vv_rate_db_yr_mean"])
    ref_vv_std = max(float(ref_stats["vv_rate_db_yr_stdDev"] or 0.05), 0.05)
    ref_ndmi_mean = float(ref_stats["ndmi_diff_mean"])
    ref_ndmi_std = max(float(ref_stats["ndmi_diff_stdDev"] or 0.005), 0.005)

    vv_z = s1_vv_slope.subtract(ref_vv_mean).abs().divide(ref_vv_std)
    ndmi_z = ndmi_diff.subtract(ref_ndmi_mean).abs().divide(ref_ndmi_std)

    wellfield_crust_disturbed = (
        vv_z.gt(sar_z_threshold)
        .Or(ndmi_z.gt(sar_z_threshold))
        .And(non_pond_salar)
        .clip(wellfield_zone)
    )
    total_active_extraction_footprint = (
        wellfield_crust_disturbed.unmask(0, False)
        .Or(any_pond.unmask(0, False))
        .And(salar_mask)
        .clip(wellfield_zone)
    )

    # 4. Spaceborne LiDAR vertical check: GEDI L2A (2020-2023) referenced to Copernicus DEM
    def prep_gedi(img: ee.Image) -> ee.Image:
        q = (
            img.select("quality_flag")
            .eq(1)
            .And(img.select("degrade_flag").eq(0))
            .And(img.select("sensitivity").gte(0.90))
        )
        dh = img.select("elev_lowestmode").subtract(dem).updateMask(q).updateMask(non_pond_salar).rename("dh")
        return dh.copyProperties(img, ["system:time_start"])

    gedi_col = (
        ee.ImageCollection("LARSE/GEDI/GEDI02_A_002_MONTHLY")
        .filterBounds(basin_aoi)
        .filterDate("2020-01-01", "2023-12-31")
        .map(prep_gedi)
    )

    gedi_early = gedi_col.filterDate("2020-01-01", "2021-07-01").mean()
    gedi_late = gedi_col.filterDate("2021-07-01", "2023-12-31").mean()

    area_stack = ee.Image.cat(
        [
            pixel_area_km2.updateMask(salar_mask).rename("salar_area_km2"),
            pixel_area_km2.updateMask(ponds_2020).rename("ponds_2020_km2"),
            pixel_area_km2.updateMask(ponds_2023).rename("ponds_2023_km2"),
            pixel_area_km2.updateMask(wellfield_crust_disturbed).rename("wellfield_crust_disturbed_km2"),
            pixel_area_km2.updateMask(total_active_extraction_footprint).rename("total_active_footprint_km2"),
        ]
    )

    # RPC 2: All final area, SAR rate, and GEDI elevation metrics
    info = ee.Dictionary(
        {
            "areas": area_stack.reduceRegion(
                reducer=ee.Reducer.sum(),
                geometry=basin_aoi,
                scale=60,
                maxPixels=1e10,
                bestEffort=True,
            ),
            "wf_vv_rate": s1_vv_slope.updateMask(wellfield_crust_disturbed)
            .reduceRegion(
                reducer=ee.Reducer.mean(),
                geometry=wellfield_zone,
                scale=90,
                maxPixels=1e9,
                bestEffort=True,
            )
            .get("vv_rate_db_yr"),
            "gedi_wf_early_dh": gedi_early.reduceRegion(
                reducer=ee.Reducer.mean(),
                geometry=wellfield_zone,
                scale=30,
                maxPixels=1e9,
                bestEffort=True,
            ).get("dh"),
            "gedi_wf_late_dh": gedi_late.reduceRegion(
                reducer=ee.Reducer.mean(),
                geometry=wellfield_zone,
                scale=30,
                maxPixels=1e9,
                bestEffort=True,
            ).get("dh"),
            "gedi_ref_early_dh": gedi_early.reduceRegion(
                reducer=ee.Reducer.mean(),
                geometry=reference_zone,
                scale=30,
                maxPixels=1e9,
                bestEffort=True,
            ).get("dh"),
            "gedi_ref_late_dh": gedi_late.reduceRegion(
                reducer=ee.Reducer.mean(),
                geometry=reference_zone,
                scale=30,
                maxPixels=1e9,
                bestEffort=True,
            ).get("dh"),
        }
    ).getInfo()

    areas = info["areas"]
    if areas is None or areas.get("salar_area_km2") is None:
        raise ValueError(f"Area reduction returned invalid values: {info}")

    salar_area_km2 = float(areas["salar_area_km2"])
    ponds_2020_km2 = float(areas["ponds_2020_km2"] or 0.0)
    ponds_2023_km2 = float(areas["ponds_2023_km2"] or 0.0)
    pond_expansion_km2 = ponds_2023_km2 - ponds_2020_km2
    wellfield_crust_km2 = float(areas["wellfield_crust_disturbed_km2"] or 0.0)
    total_footprint_km2 = float(areas["total_active_footprint_km2"] or 0.0)
    wf_vv_rate = float(info["wf_vv_rate"]) if info["wf_vv_rate"] is not None else 0.0

    dt_years = 1.65
    if (
        info["gedi_wf_early_dh"] is not None
        and info["gedi_wf_late_dh"] is not None
        and info["gedi_ref_early_dh"] is not None
        and info["gedi_ref_late_dh"] is not None
    ):
        wf_diff_m = float(info["gedi_wf_late_dh"]) - float(info["gedi_wf_early_dh"])
        ref_diff_m = float(info["gedi_ref_late_dh"]) - float(info["gedi_ref_early_dh"])
        gedi_rel_rate_mm_yr = ((wf_diff_m - ref_diff_m) / dt_years) * 1000.0
    else:
        raise ValueError(f"Insufficient GEDI L2A footprints over Salar de Atacama: {info}")

    result_xml = (
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>salar_salt_flat_area</VARIABLE_NAME>\n"
        f"  <VALUE>{salar_area_km2:.2f}</VALUE>\n"
        f"  <UNITS>km^2</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>active_brine_pond_footprint_2023</VARIABLE_NAME>\n"
        f"  <VALUE>{ponds_2023_km2:.2f}</VALUE>\n"
        f"  <UNITS>km^2</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>brine_pond_expansion_2020_2023</VARIABLE_NAME>\n"
        f"  <VALUE>{pond_expansion_km2:.2f}</VALUE>\n"
        f"  <UNITS>km^2</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>active_wellfield_crust_disturbance_footprint</VARIABLE_NAME>\n"
        f"  <VALUE>{wellfield_crust_km2:.2f}</VALUE>\n"
        f"  <UNITS>km^2</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>total_active_lithium_extraction_footprint</VARIABLE_NAME>\n"
        f"  <VALUE>{total_footprint_km2:.2f}</VALUE>\n"
        f"  <UNITS>km^2</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>wellfield_s1_vv_backscatter_rate</VARIABLE_NAME>\n"
        f"  <VALUE>{wf_vv_rate:.4f}</VALUE>\n"
        f"  <UNITS>dB/year</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>gedi_lidar_relative_vertical_rate_coarse</VARIABLE_NAME>\n"
        f"  <VALUE>{gedi_rel_rate_mm_yr:.2f}</VALUE>\n"
        f"  <UNITS>mm/year</UNITS>\n"
        f"</RESULT>"
    )

    m = geemap.Map(center=[-23.55, -68.32], zoom=10)
    return result_xml, m
