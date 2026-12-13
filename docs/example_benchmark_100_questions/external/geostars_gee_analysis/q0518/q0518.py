import math
import ee
import geemap


def gee_main(
    start_date: str = "2021-12-01",
    end_date: str = "2022-05-01",
    water_occurrence_min: int = 80,
) -> tuple[str, geemap.Map]:
    """Evaluate Sentinel-2 MSI and Sentinel-3 OLCI TSM optical proxies across four Italian lakes (Dec 2021 - Apr 2022)."""
    # Pelagic / open-water ROIs for the four Italian lakes: Trasimeno, Maggiore, Varese, and Mantova
    lakes = {
        "trasimeno": ee.Geometry.Rectangle([12.06, 43.11, 12.14, 43.16]),
        "maggiore": ee.Geometry.Rectangle([8.58, 45.91, 8.65, 45.98]),
        "varese": ee.Geometry.Rectangle([8.72, 45.80, 8.78, 45.825]),
        "mantova": ee.Geometry.Rectangle([10.75, 45.155, 10.82, 45.175]),
    }

    # 1. Permanent open-water mask from JRC Global Surface Water v1.4
    gsw = ee.Image("JRC/GSW1_4/GlobalSurfaceWater").select("occurrence")
    pure_water_mask = gsw.gte(water_occurrence_min)

    # 2. Harmonized Sentinel-2 Surface Reflectance (COPERNICUS/S2_SR_HARMONIZED) Dec 2021 - Apr 2022
    # Nechad et al. (2010) water-leaving reflectance TSM model [g/m^3 == mg/L]:
    # 665 nm (B4): A_p = 355.85 g/m^3, C_p = 0.1728
    # 705 nm (B5): A_p = 493.65 g/m^3, C_p = 0.1875
    def prep_s2_tsm(img: ee.Image) -> ee.Image:
        scl = img.select("SCL")
        qa60 = img.select("QA60")
        cloud_free = (
            qa60.bitwiseAnd(1 << 10)
            .eq(0)
            .And(qa60.bitwiseAnd(1 << 11).eq(0))
            .And(scl.neq(3))
            .And(scl.neq(8))
            .And(scl.neq(9))
            .And(scl.neq(10))
            .And(scl.neq(11))
        )
        sr = img.select(["B3", "B4", "B5", "B11"]).multiply(0.0001)
        b11_glint = sr.select("B11").max(0.0)
        rho_w_665 = sr.select("B4").subtract(b11_glint).clamp(0.0001, 0.15)
        rho_w_705 = sr.select("B5").subtract(b11_glint).clamp(0.0001, 0.16)

        tsm_red_665 = (
            rho_w_665.multiply(355.85)
            .divide(ee.Image(1.0).subtract(rho_w_665.divide(0.1728)))
            .rename("tsm_s2_red665")
        )
        tsm_re_705 = (
            rho_w_705.multiply(493.65)
            .divide(ee.Image(1.0).subtract(rho_w_705.divide(0.1875)))
            .rename("tsm_s2_re705")
        )
        mask = cloud_free.And(pure_water_mask).And(sr.select("B11").lt(0.05))
        return tsm_red_665.addBands(tsm_re_705).updateMask(mask)

    # 3. Sentinel-3 OLCI EFR 300 m (COPERNICUS/S3/OLCI) Red/Red-Edge radiance over winter-spring clear window
    def prep_s3(img: ee.Image) -> ee.Image:
        qf = img.select("quality_flags")
        bright = qf.bitwiseAnd(1 << 27).neq(0)
        r665 = img.select("Oa08_radiance")
        r709 = img.select("Oa11_radiance")
        re_red_ratio = r709.divide(r665.max(0.001)).rename("olci_709_665_ratio")
        return re_red_ratio.updateMask(bright.Not().And(pure_water_mask))

    rpc_entries = {}
    for lake_name, geom in lakes.items():
        s2_lake = (
            ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
            .filterDate(start_date, end_date)
            .filterBounds(geom)
            .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 35))
            .map(prep_s2_tsm)
        )
        s3_lake = (
            ee.ImageCollection("COPERNICUS/S3/OLCI")
            .filterDate("2022-02-01", "2022-03-15")
            .filterBounds(geom)
            .select(["Oa08_radiance", "Oa11_radiance", "quality_flags"])
            .map(prep_s3)
        )
        s2_med = s2_lake.median().reduceRegion(
            reducer=ee.Reducer.median(),
            geometry=geom,
            scale=20,
            maxPixels=1e7,
            bestEffort=True,
        )
        s3_cnt = s3_lake.median().reduceRegion(
            reducer=ee.Reducer.count(),
            geometry=geom,
            scale=300,
            maxPixels=1e7,
            bestEffort=True,
        )
        rpc_entries[f"{lake_name}_s2_n"] = s2_lake.size()
        rpc_entries[f"{lake_name}_red665"] = s2_med.get("tsm_s2_red665")
        rpc_entries[f"{lake_name}_re705"] = s2_med.get("tsm_s2_re705")
        rpc_entries[f"{lake_name}_s3_px"] = s3_cnt.get("olci_709_665_ratio")

    batch_payload = ee.Dictionary(rpc_entries).getInfo()

    results = []
    for lake_name in ["trasimeno", "maggiore", "varese", "mantova"]:
        if int(batch_payload.get(f"{lake_name}_s2_n") or 0) == 0:
            raise ValueError(f"Zero Sentinel-2 scenes found for lake {lake_name}.")
        red_val = batch_payload.get(f"{lake_name}_red665")
        re_val = batch_payload.get(f"{lake_name}_re705")
        if red_val is None or re_val is None or math.isnan(float(red_val)):
            raise ValueError(f"Missing Sentinel-2 TSM estimate for lake {lake_name}.")
        s3_px = int(batch_payload.get(f"{lake_name}_s3_px") or 0)
        results.append((f"{lake_name}_s2_tsm_red665_median", round(float(red_val), 2), "g/m^3"))
        results.append((f"{lake_name}_s2_tsm_rededge705_median", round(float(re_val), 2), "g/m^3"))
        results.append((f"{lake_name}_s3_olci_300m_pure_water_pixels", s3_px, "count"))

    m = geemap.Map(center=[45.2, 10.2], zoom=7)

    result_xml = "\n".join(
        f"<RESULT>\n  <VARIABLE_NAME>{name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        for name, val, units in results
    )
    return result_xml, m
