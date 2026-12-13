import ee
import geemap


MIDDLE_EAST_COUNTRIES = {
    "Iran",
    "Saudi Arabia",
    "Iraq",
    "United Arab Emirates",
    "Kuwait",
    "Qatar",
    "Bahrain",
    "Oman",
    "Yemen",
    "Syria",
    "Jordan",
    "Lebanon",
    "Israel",
    "West Bank",
    "Gaza Strip",
    "Turkey",
    "Egypt",
    "Cyprus",
}


def gee_main(
    min_column_mol_m2: float = 5.0e-5,
    min_enhancement_mol_m2: float = 1.5e-5,
    grid_scale_m: int = 25000,
) -> tuple[str, geemap.Map]:
    """Quantify July 2018 - June 2020 global and Middle East TROPOMI NO2 plumes."""
    lsib = ee.FeatureCollection("USDOS/LSIB_SIMPLE/2017").filter(
        ee.Filter.neq("wld_rgn", "Antarctica")
    )
    global_bbox = ee.Geometry.Rectangle([-179.5, -58.0, 179.5, 72.0], "EPSG:4326", False)

    # Fossil-fuel power plants (Coal, Gas, Oil, Petcoke) from WRI/GPPD/power_plants
    gppd_ff = ee.FeatureCollection("WRI/GPPD/power_plants").filter(
        ee.Filter.inList("fuel1", ["Coal", "Gas", "Oil", "Petcoke"])
    )
    ff_plant_mask = (
        ee.Image(0)
        .byte()
        .paint(gppd_ff, 1)
        .focal_max(1, "square", "pixels")
        .reproject(crs="EPSG:4326", scale=grid_scale_m)
    )

    s5p = ee.ImageCollection("COPERNICUS/S5P/OFFL/L3_NO2").select(
        "tropospheric_NO2_column_number_density"
    )
    mcd64 = ee.ImageCollection("MODIS/061/MCD64A1").select("BurnDate")

    # 8 quarterly windows spanning July 2018 through June 2020
    quarters = [
        ("2018-07-01", "2018-10-01"),
        ("2018-10-01", "2019-01-01"),
        ("2019-01-01", "2019-04-01"),
        ("2019-04-01", "2019-07-01"),
        ("2019-07-01", "2019-10-01"),
        ("2019-10-01", "2020-01-01"),
        ("2020-01-01", "2020-04-01"),
        ("2020-04-01", "2020-07-01"),
    ]

    total_plume_imgs = []
    ff_plume_imgs = []

    for q_start, q_end in quarters:
        no2_q = (
            s5p.filterDate(q_start, q_end)
            .mean()
            .reproject(crs="EPSG:4326", scale=grid_scale_m)
        )
        bg_q = no2_q.focal_mean(3, "circle", "pixels")
        enh_q = no2_q.subtract(bg_q)
        local_max_q = enh_q.focal_max(1, "square", "pixels")

        is_plume_q = (
            no2_q.gte(min_column_mol_m2)
            .And(enh_q.gte(min_enhancement_mol_m2))
            .And(enh_q.gte(local_max_q.subtract(1.0e-12)))
            .unmask(0)
        )

        # Biomass-burning mask from MODIS MCD64A1 burned area in same quarter
        burned_q = (
            mcd64.filterDate(q_start, q_end)
            .max()
            .gt(0)
            .unmask(0)
            .reproject(crs="EPSG:4326", scale=grid_scale_m)
        )
        # Fossil-fuel combustion plume: no active wildfire burn OR co-located with fossil power plant
        is_ff_q = is_plume_q.And(burned_q.eq(0).Or(ff_plant_mask.gt(0))).unmask(0)

        total_plume_imgs.append(is_plume_q.toInt())
        ff_plume_imgs.append(is_ff_q.toInt())

    total_plumes_sum = ee.ImageCollection(total_plume_imgs).sum().rename("total_plumes")
    ff_plumes_sum = ee.ImageCollection(ff_plume_imgs).sum().rename("ff_plumes")
    plume_stack = ee.Image.cat([total_plumes_sum, ff_plumes_sum])

    # Combine global bounding box and LSIB countries into ONE single reduceRegions RPC
    global_feat = ee.FeatureCollection([ee.Feature(global_bbox, {"country_na": "__GLOBAL__"})])
    target_fc = global_feat.merge(lsib.select(["country_na"]))

    stats_info = (
        plume_stack.reduceRegions(
            collection=target_fc,
            reducer=ee.Reducer.sum().unweighted(),
            scale=grid_scale_m,
            crs="EPSG:4326",
            tileScale=4,
        )
        .select(["country_na", "total_plumes", "ff_plumes"], None, False)
        .getInfo()
    )

    country_ff: dict[str, int] = {}
    country_tot: dict[str, int] = {}
    global_tot_bbox = 0
    global_ff_bbox = 0

    for feat in stats_info.get("features", []):
        props = feat.get("properties", {})
        cname = props.get("country_na", "")
        tot_v = int(round(float(props.get("total_plumes") or 0.0)))
        ff_v = int(round(float(props.get("ff_plumes") or 0.0)))
        if cname == "__GLOBAL__":
            global_tot_bbox = tot_v
            global_ff_bbox = ff_v
        elif cname:
            country_tot[cname] = country_tot.get(cname, 0) + tot_v
            country_ff[cname] = country_ff.get(cname, 0) + ff_v

    sum_country_tot = sum(country_tot.values())
    sum_country_ff = sum(country_ff.values())
    worldwide_total_plumes = max(global_tot_bbox, sum_country_tot)
    worldwide_ff_plumes = max(global_ff_bbox, sum_country_ff)

    if worldwide_total_plumes <= 0 or worldwide_ff_plumes <= 0:
        raise ValueError("Zero worldwide NO2 plumes detected; check thresholds.")

    # Rank countries by fossil-fuel combustion NO2 plume count (descending, 1-indexed)
    ranked_countries = sorted(country_ff.items(), key=lambda kv: (-kv[1], kv[0]))
    rank_map = {cname: idx + 1 for idx, (cname, _) in enumerate(ranked_countries)}

    me_ff_plumes = sum(country_ff.get(c, 0) for c in MIDDLE_EAST_COUNTRIES)
    me_ff_share_pct = (me_ff_plumes / worldwide_ff_plumes) * 100.0

    iran_ff = country_ff.get("Iran", 0)
    saudi_ff = country_ff.get("Saudi Arabia", 0)
    iraq_ff = country_ff.get("Iraq", 0)

    iran_share = (iran_ff / worldwide_ff_plumes) * 100.0
    saudi_share = (saudi_ff / worldwide_ff_plumes) * 100.0
    iraq_share = (iraq_ff / worldwide_ff_plumes) * 100.0

    iran_rank = rank_map.get("Iran", len(ranked_countries))
    saudi_rank = rank_map.get("Saudi Arabia", len(ranked_countries))
    iraq_rank = rank_map.get("Iraq", len(ranked_countries))

    results_list = [
        ("worldwide_tropospheric_no2_plumes", worldwide_total_plumes, "plumes"),
        ("worldwide_fossil_fuel_no2_plumes", worldwide_ff_plumes, "plumes"),
        ("middle_east_fossil_fuel_no2_plume_share", round(me_ff_share_pct, 2), "%"),
        ("iran_fossil_fuel_no2_plume_count", iran_ff, "plumes"),
        ("iran_global_fossil_fuel_plume_share", round(iran_share, 2), "%"),
        ("iran_global_plume_ranking", iran_rank, "rank"),
        ("saudi_arabia_fossil_fuel_no2_plume_count", saudi_ff, "plumes"),
        ("saudi_arabia_global_fossil_fuel_plume_share", round(saudi_share, 2), "%"),
        ("saudi_arabia_global_plume_ranking", saudi_rank, "rank"),
        ("iraq_fossil_fuel_no2_plume_count", iraq_ff, "plumes"),
        ("iraq_global_fossil_fuel_plume_share", round(iraq_share, 2), "%"),
        ("iraq_global_plume_ranking", iraq_rank, "rank"),
    ]

    xml_blocks = []
    for name, val, units in results_list:
        xml_blocks.append(
            f"<RESULT>\n  <VARIABLE_NAME>{name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        )
    result_xml = "\n".join(xml_blocks)

    m = geemap.Map(center=[29.0, 48.0], zoom=4)
    return result_xml, m
