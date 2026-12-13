import ee
import geemap


def gee_main(
    west: float = -1.5,
    south: float = 43.0,
    east: float = 3.0,
    north: float = 45.0,
    error_threshold_vol_pct: float = 10.0,
) -> tuple[str, geemap.Map]:
    """Compute soil moisture RMSD and bias (vol. %) in Southwestern France (2016-01-01 to 2017-06-30)."""
    aoi = ee.Geometry.Rectangle([west, south, east, north])
    start_date = "2016-01-01"
    end_date = "2017-07-01"  # exclusive end date covering through 2017-06-30

    # 1. SMAP L3 Enhanced 9 km daily passive radiometer (reference AM pass + PM pass)
    smap_l3_raw = (
        ee.ImageCollection("NASA/SMAP/SPL3SMP_E/005")
        .filterDate(start_date, end_date)
        .select(
            [
                "soil_moisture_am",
                "retrieval_qual_flag_am",
                "soil_moisture_pm",
                "retrieval_qual_flag_pm",
            ]
        )
    )

    def prep_smap_l3(img: ee.Image) -> ee.Image:
        clipped = img.clip(aoi)
        qa_am = clipped.select("retrieval_qual_flag_am").toInt().bitwiseAnd(1).eq(0)
        qa_pm = clipped.select("retrieval_qual_flag_pm").toInt().bitwiseAnd(1).eq(0)
        # Convert volume fraction (m^3/m^3) to volumetric percentage (vol. %)
        sm_am = clipped.select("soil_moisture_am").updateMask(qa_am).multiply(100.0).rename("ref_am")
        sm_pm = clipped.select("soil_moisture_pm").updateMask(qa_pm).multiply(100.0).rename("est")
        return sm_am.addBands(sm_pm).set("date_str", img.date().format("YYYY-MM-dd"))

    smap_l3 = smap_l3_raw.map(prep_smap_l3)
    ref_col = smap_l3.select("ref_am")

    n_days = ref_col.size().getInfo()
    if not n_days or n_days == 0:
        raise ValueError("SMAP L3 reference collection is empty for Southwestern France.")

    def eval_pairwise(est_col: ee.ImageCollection, prefix: str) -> ee.Image:
        date_filter = ee.Filter.equals(leftField="date_str", rightField="date_str")
        joined = ee.ImageCollection(
            ee.Join.saveFirst("match").apply(ref_col, est_col, date_filter)
        )

        def calc_diff(ref_img: ee.Image) -> ee.Image:
            est_img = ee.Image(ref_img.get("match")).select("est")
            ref_band = ref_img.select("ref_am")
            mask = ref_band.mask().And(est_img.mask())
            diff = est_img.subtract(ref_band).updateMask(mask).rename("diff")
            sq_diff = diff.pow(2).rename("sq_diff")
            return diff.addBands(sq_diff)

        mean_d = joined.map(calc_diff).mean()
        bias = mean_d.select("diff").rename(f"{prefix}_bias")
        rmsd = mean_d.select("sq_diff").sqrt().rename(f"{prefix}_rmsd")
        ubrmsd = (
            mean_d.select("sq_diff")
            .subtract(bias.pow(2))
            .max(0.0)
            .sqrt()
            .rename(f"{prefix}_ubrmsd")
        )
        return ee.Image.cat([bias, rmsd, ubrmsd])

    # Evaluate SMAP L3 PM directly from smap_l3 without any collection join
    def calc_pm_diff(img: ee.Image) -> ee.Image:
        ref_b = img.select("ref_am")
        est_b = img.select("est")
        mask = ref_b.mask().And(est_b.mask())
        diff = est_b.subtract(ref_b).updateMask(mask).rename("diff")
        return diff.addBands(diff.pow(2).rename("sq_diff"))

    pm_mean_d = smap_l3.map(calc_pm_diff).mean()
    pm_bias = pm_mean_d.select("diff").rename("smap_l3_pm_bias")
    pm_rmsd = pm_mean_d.select("sq_diff").sqrt().rename("smap_l3_pm_rmsd")
    pm_ubrmsd = (
        pm_mean_d.select("sq_diff")
        .subtract(pm_bias.pow(2))
        .max(0.0)
        .sqrt()
        .rename("smap_l3_pm_ubrmsd")
    )
    pm_metrics = ee.Image.cat([pm_bias, pm_rmsd, pm_ubrmsd])

    # 2. SMAP L4 9 km surface soil moisture (0-5 cm) at 04:30 UTC (~06:00 local solar time)
    smap_l4 = (
        ee.ImageCollection("NASA/SMAP/SPL4SMGP/008")
        .filterDate(start_date, end_date)
        .filter(ee.Filter.calendarRange(4, 5, "hour"))
        .select("sm_surface")
        .map(
            lambda img: img.clip(aoi)
            .multiply(100.0)
            .rename("est")
            .set("date_str", img.date().format("YYYY-MM-dd"))
        )
    )

    # 3. ERA5-Land Daily Aggregated volumetric soil water layer 1 (0-7 cm)
    era5_land = (
        ee.ImageCollection("ECMWF/ERA5_LAND/DAILY_AGGR")
        .filterDate(start_date, end_date)
        .select("volumetric_soil_water_layer_1")
        .map(
            lambda img: img.clip(aoi)
            .multiply(100.0)
            .rename("est")
            .set("date_str", img.date().format("YYYY-MM-dd"))
        )
    )

    # 4. GLDAS-2.1 Noah 0-10 cm soil moisture at 06:00 UTC (kg/m^2 over 100 mm == vol. %)
    gldas = (
        ee.ImageCollection("NASA/GLDAS/V021/NOAH/G025/T3H")
        .filterDate(start_date, end_date)
        .filter(ee.Filter.calendarRange(6, 6, "hour"))
        .select("SoilMoi0_10cm_inst")
        .map(
            lambda img: img.clip(aoi)
            .multiply(1.0)
            .rename("est")
            .set("date_str", img.date().format("YYYY-MM-dd"))
        )
    )

    l4_metrics = eval_pairwise(smap_l4, "smap_l4")
    era5_metrics = eval_pairwise(era5_land, "era5_land")
    gldas_metrics = eval_pairwise(gldas, "gldas_noah")
    ref_mean_img = ref_col.mean().rename("ref_am_mean")

    summary_img = ee.Image.cat([ref_mean_img, l4_metrics, era5_metrics, gldas_metrics, pm_metrics])

    stats = summary_img.reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=aoi,
        scale=9000,
        maxPixels=1e10,
        bestEffort=True,
        tileScale=4,
    ).getInfo()

    if not stats or stats.get("era5_land_rmsd") is None:
        raise ValueError("Failed to reduce soil moisture error metrics over Southwestern France.")

    products = ["smap_l4", "era5_land", "gldas_noah", "smap_l3_pm"]
    product_labels = {
        "smap_l4": "SMAP_L4_SPL4SMGP",
        "era5_land": "ERA5_Land_Layer1",
        "gldas_noah": "GLDAS_2_1_Noah_0_10cm",
        "smap_l3_pm": "SMAP_L3_PM",
    }

    exceeding = [
        product_labels[p]
        for p in products
        if float(stats[f"{p}_rmsd"]) > error_threshold_vol_pct
    ]
    exceeding_str = ", ".join(exceeding) if exceeding else "None"

    xml_blocks = [
        f"<RESULT><VARIABLE_NAME>smap_l3_am_observation_days</VARIABLE_NAME><VALUE>{int(n_days)}</VALUE><UNITS>days</UNITS></RESULT>",
        f"<RESULT><VARIABLE_NAME>smap_l3_am_mean_soil_moisture</VARIABLE_NAME><VALUE>{float(stats['ref_am_mean']):.2f}</VALUE><UNITS>vol. %</UNITS></RESULT>",
    ]

    for prod in products:
        rmsd_val = float(stats[f"{prod}_rmsd"])
        bias_val = float(stats[f"{prod}_bias"])
        ubrmsd_val = float(stats[f"{prod}_ubrmsd"])
        xml_blocks.append(
            f"<RESULT><VARIABLE_NAME>{prod}_rmsd</VARIABLE_NAME><VALUE>{rmsd_val:.2f}</VALUE><UNITS>vol. %</UNITS></RESULT>"
        )
        xml_blocks.append(
            f"<RESULT><VARIABLE_NAME>{prod}_bias</VARIABLE_NAME><VALUE>{bias_val:.2f}</VALUE><UNITS>vol. %</UNITS></RESULT>"
        )
        xml_blocks.append(
            f"<RESULT><VARIABLE_NAME>{prod}_ubrmsd</VARIABLE_NAME><VALUE>{ubrmsd_val:.2f}</VALUE><UNITS>vol. %</UNITS></RESULT>"
        )

    xml_blocks.append(
        f"<RESULT><VARIABLE_NAME>products_exceeding_10_vol_pct_threshold</VARIABLE_NAME><VALUE>{exceeding_str}</VALUE><UNITS>product_identifier</UNITS></RESULT>"
    )

    result_xml = "\n".join(xml_blocks)

    m = geemap.Map()
    m.centerObject(aoi, 7)
    m.addLayer(
        ref_mean_img,
        {"min": 5, "max": 45, "palette": ["d7191c", "fdae61", "ffffbf", "abd9e9", "2c7bb6"]},
        "SMAP L3 AM Mean Soil Moisture (vol. %)",
    )
    m.addLayer(
        era5_metrics.select("era5_land_rmsd"),
        {"min": 0, "max": 20, "palette": ["ffffcc", "fd8d3c", "bd0026"]},
        "ERA5-Land RMSD vs SMAP L3 AM (vol. %)",
    )
    m.addLayer(aoi, {"color": "black"}, "Southwestern France AOI")

    return result_xml, m
