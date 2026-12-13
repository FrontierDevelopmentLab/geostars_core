"""GEE analysis for q4332: Global solar PV facilities, capacity growth, and pre-existing land cover."""

import ee
import geemap


def gee_main(
    min_capacity_mw: float = 0.01,
    baseline_lc_year: int = 2008,
) -> tuple[str, geemap.Map]:
    """Quantify global solar power facilities, capacity growth, and 2008 pre-existing land-cover shares."""
    # 1. Load Global Power Plant Database (June 2018 release) and filter to Solar facilities > 10 kW (0.01 MW)
    gppd = ee.FeatureCollection("WRI/GPPD/power_plants")
    solar_fc = gppd.filter(ee.Filter.eq("fuel1", "Solar")).filter(
        ee.Filter.gte("capacitymw", min_capacity_mw)
    )

    # 2. Load pre-existing (2008, pre-2009 expansion) MODIS IGBP 500m global land cover
    lc_col = (
        ee.ImageCollection("MODIS/061/MCD12Q1")
        .filterDate(f"{baseline_lc_year}-01-01", f"{baseline_lc_year + 1}-01-01")
        .select("LC_Type1")
    )
    lc_img = lc_col.first()

    # 3. Sample pre-existing land cover at each solar facility point
    sampled = lc_img.reduceRegions(
        collection=solar_fc.select(["capacitymw", "comm_year"]),
        reducer=ee.Reducer.first(),
        scale=500,
    )
    valid_sampled = sampled.filter(ee.Filter.notNull(["first"]))

    # Group counts and capacities by IGBP land-cover class on the server
    count_by_lc = valid_sampled.reduceColumns(
        reducer=ee.Reducer.count().group(groupField=0, groupName="lc_class"),
        selectors=["first", "capacitymw"],
    )
    cap_by_lc = valid_sampled.reduceColumns(
        reducer=ee.Reducer.sum().group(groupField=0, groupName="lc_class"),
        selectors=["first", "capacitymw"],
    )

    # Group capacities by comm_year string to evaluate post-2009 annual growth where dated
    cap_by_year = solar_fc.reduceColumns(
        reducer=ee.Reducer.sum().group(groupField=0, groupName="comm_year"),
        selectors=["comm_year", "capacitymw"],
    )

    stats = ee.Dictionary(
        {
            "total_facilities": solar_fc.size(),
            "total_capacity_mw": solar_fc.aggregate_sum("capacitymw"),
            "valid_lc_facilities": valid_sampled.size(),
            "count_groups": count_by_lc.get("groups"),
            "cap_groups": cap_by_lc.get("groups"),
            "year_groups": cap_by_year.get("groups"),
        }
    ).getInfo()

    if not stats or stats.get("total_facilities", 0) == 0:
        raise ValueError("No solar facilities found in WRI/GPPD/power_plants.")

    total_facilities = int(stats["total_facilities"])
    total_capacity_mw = float(stats["total_capacity_mw"])
    total_capacity_gw = total_capacity_mw / 1000.0
    valid_lc_n = int(stats["valid_lc_facilities"])
    if valid_lc_n == 0:
        raise ValueError("No valid MODIS land-cover samples extracted at solar facilities.")

    # Aggregate into major pre-existing land-cover macro-classes matching global PV literature
    # IGBP codes:
    # Croplands: 12 (Croplands), 14 (Cropland/Natural Vegetation Mosaics)
    # Grasslands: 10 (Grasslands)
    # Shrublands: 6 (Closed Shrublands), 7 (Open Shrublands)
    # Barren/Arid: 16 (Barren or Sparsely Vegetated)
    # Urban/Built-up: 13 (Urban and Built-up Lands)
    # Savannas: 8 (Woody Savannas), 9 (Savannas)
    # Forests: 1, 2, 3, 4, 5
    # Water/Wetlands/Snow: 11, 15, 17
    macro_map = {
        1: "forest",
        2: "forest",
        3: "forest",
        4: "forest",
        5: "forest",
        6: "shrubland",
        7: "shrubland",
        8: "savanna",
        9: "savanna",
        10: "grassland",
        11: "wetland_water",
        12: "cropland",
        13: "urban_built_up",
        14: "cropland",
        15: "wetland_water",
        16: "barren_sparsely_vegetated",
        17: "wetland_water",
    }

    macro_counts: dict[str, int] = {}
    for g in stats["count_groups"]:
        cls_id = int(round(float(g["lc_class"])))
        cat = macro_map.get(cls_id, "other")
        macro_counts[cat] = macro_counts.get(cat, 0) + int(g["count"])

    macro_caps: dict[str, float] = {}
    total_valid_cap_mw = 0.0
    for g in stats["cap_groups"]:
        cls_id = int(round(float(g["lc_class"])))
        cat = macro_map.get(cls_id, "other")
        val = float(g["sum"])
        macro_caps[cat] = macro_caps.get(cat, 0.0) + val
        total_valid_cap_mw += val

    # Compute post-2009 CAGR among facilities with reported commissioning years
    yearly_added_mw: dict[int, float] = {}
    dated_capacity_mw = 0.0
    for g in stats["year_groups"]:
        yr_raw = str(g.get("comm_year", "")).strip()
        if yr_raw:
            try:
                yr = int(round(float(yr_raw)))
                if 1980 <= yr <= 2018:
                    cap_val = float(g["sum"])
                    yearly_added_mw[yr] = yearly_added_mw.get(yr, 0.0) + cap_val
                    dated_capacity_mw += cap_val
            except ValueError:
                pass

    cum_2009_mw = sum(v for y, v in yearly_added_mw.items() if y <= 2009)
    cum_2017_mw = sum(v for y, v in yearly_added_mw.items() if y <= 2017)
    cum_2018_mw = sum(v for y, v in yearly_added_mw.items() if y <= 2018)
    # 2009 to 2017 (8 full years in June 2018 snapshot) compound annual growth rate
    if cum_2009_mw > 0 and cum_2017_mw > cum_2009_mw:
        cagr_2009_2017_pct = ((cum_2017_mw / cum_2009_mw) ** (1.0 / 8.0) - 1.0) * 100.0
    else:
        cagr_2009_2017_pct = 0.0

    def pct_count(cat: str) -> float:
        return 100.0 * macro_counts.get(cat, 0) / valid_lc_n

    def pct_cap(cat: str) -> float:
        return 100.0 * macro_caps.get(cat, 0.0) / total_valid_cap_mw if total_valid_cap_mw > 0 else 0.0

    results_list = [
        ("gppd_operating_solar_facilities_count", f"{total_facilities}", "facilities"),
        ("gppd_total_solar_capacity_gw", f"{total_capacity_gw:.4f}", "GW"),
        ("gppd_total_solar_capacity_mw", f"{total_capacity_mw:.2f}", "MW"),
        ("gppd_dated_solar_capacity_share", f"{100.0 * dated_capacity_mw / total_capacity_mw:.2f}", "percentage"),
        ("gppd_post2009_annual_capacity_cagr_2009_2017", f"{cagr_2009_2017_pct:.2f}", "percentage_per_year"),
        ("preexisting_cropland_facility_share", f"{pct_count('cropland'):.2f}", "percentage"),
        ("preexisting_cropland_capacity_share", f"{pct_cap('cropland'):.2f}", "percentage"),
        ("preexisting_grassland_facility_share", f"{pct_count('grassland'):.2f}", "percentage"),
        ("preexisting_grassland_capacity_share", f"{pct_cap('grassland'):.2f}", "percentage"),
        ("preexisting_urban_builtup_facility_share", f"{pct_count('urban_built_up'):.2f}", "percentage"),
        ("preexisting_urban_builtup_capacity_share", f"{pct_cap('urban_built_up'):.2f}", "percentage"),
        ("preexisting_shrubland_facility_share", f"{pct_count('shrubland'):.2f}", "percentage"),
        ("preexisting_shrubland_capacity_share", f"{pct_cap('shrubland'):.2f}", "percentage"),
        ("preexisting_barren_facility_share", f"{pct_count('barren_sparsely_vegetated'):.2f}", "percentage"),
        ("preexisting_barren_capacity_share", f"{pct_cap('barren_sparsely_vegetated'):.2f}", "percentage"),
        ("preexisting_savanna_facility_share", f"{pct_count('savanna'):.2f}", "percentage"),
        ("preexisting_forest_facility_share", f"{pct_count('forest'):.2f}", "percentage"),
    ]

    xml_blocks = []
    for var_name, val_str, units in results_list:
        xml_blocks.append(
            f"<RESULT>\n  <VARIABLE_NAME>{var_name}</VARIABLE_NAME>\n  <VALUE>{val_str}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        )
    result_xml = "\n".join(xml_blocks)

    m = geemap.Map()
    m.setCenter(10.0, 25.0, 2)
    lc_vis = {
        "min": 1,
        "max": 17,
        "palette": [
            "05450a", "086a10", "54a708", "78d203", "009900",
            "c6b044", "dcd159", "dade48", "fbff13", "b6ff05",
            "27ff87", "c24f44", "a5a5a5", "ff6d4c", "69fff8",
            "f9ffa4", "1c0dff",
        ],
    }
    m.addLayer(lc_img, lc_vis, "MODIS 2008 Pre-existing Land Cover (IGBP)")
    m.addLayer(solar_fc, {"color": "ff7f00"}, "WRI GPPD Solar Facilities")

    return result_xml, m
