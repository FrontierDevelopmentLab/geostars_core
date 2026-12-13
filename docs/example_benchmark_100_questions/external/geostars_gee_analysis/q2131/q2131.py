import ee
import geemap


def gee_main(
    dnbr_low_min: float = 0.10,
    dnbr_mod_min: float = 0.27,
    dnbr_high_min: float = 0.66,
) -> tuple[str, geemap.Map]:
    """Quantify timing, spatial extent, and burn severity of the July 2017 Metaponto coastal pine forest wildfire."""
    # Coastal corridor adjacent to the Metaponto archaeological site (Lido di Metaponto / Pineta di Metaponto,
    # between Basento and Bradano river mouths along the Ionian coast of Basilicata, southern Italy)
    aoi = ee.Geometry.Rectangle([16.815, 40.350, 16.875, 40.405])

    # 1. Wildfire timing from MODIS MCD64A1 BurnDate (day of year in 2017)
    mcd_2017 = (
        ee.ImageCollection("MODIS/061/MCD64A1")
        .filterBounds(aoi)
        .filterDate("2017-01-01", "2017-12-31")
        .select("BurnDate")
        .max()
    )
    mcd_burn_doy = (
        mcd_2017.updateMask(mcd_2017.gt(0))
        .reduceRegion(
            reducer=ee.Reducer.median(),
            geometry=aoi,
            scale=500,
            maxPixels=1e8,
            bestEffort=True,
        )
        .get("BurnDate")
    )

    # 2. Pre-fire and post-fire Sentinel-2 Surface Reflectance (COPERNICUS/S2_SR_HARMONIZED)
    # Last clear unburned S2 scenes: 2017-07-04 & 2017-07-09 (DOY 190)
    # Active/smoldering S2 scene: 2017-07-14 (DOY 195); clear post-fire S2 scenes: 2017-07-19 & 2017-07-29
    def prep_s2(img: ee.Image) -> ee.Image:
        scl = img.select("SCL")
        # Exclude cloud shadow (3), water (6), medium/high cloud (8, 9), cirrus (10), snow (11)
        valid_land = (
            scl.neq(3)
            .And(scl.neq(6))
            .And(scl.neq(8))
            .And(scl.neq(9))
            .And(scl.neq(10))
            .And(scl.neq(11))
        )
        sr = img.select(["B4", "B8", "B11", "B12"]).multiply(0.0001)
        return sr.updateMask(valid_land)

    s2_col = ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED").filterBounds(aoi)
    s2_pre = s2_col.filterDate("2017-07-01", "2017-07-11").map(prep_s2).median()
    s2_post = s2_col.filterDate("2017-07-18", "2017-07-31").map(prep_s2).median()

    nbr_pre = s2_pre.normalizedDifference(["B8", "B12"]).rename("nbr_pre")
    nbr_post = s2_post.normalizedDifference(["B8", "B12"]).rename("nbr_post")
    dnbr = nbr_pre.subtract(nbr_post).rename("dnbr")
    ndvi_pre = s2_pre.normalizedDifference(["B8", "B4"]).rename("ndvi_pre")

    # 3. Pre-fire 2012 CORINE Land Cover (COPERNICUS/CORINE/V20/100m)
    # 312 = Coniferous forest (coastal pine forest)
    # 300..499 = Forests, Mediterranean sclerophyllous maquis/scrub, coastal dunes, and coastal wetlands (natural landscape)
    clc_2012 = (
        ee.ImageCollection("COPERNICUS/CORINE/V20/100m")
        .filter(ee.Filter.eq("system:index", "2012"))
        .first()
        .select("landcover")
    )
    is_pine_forest = clc_2012.eq(312)
    is_natural_landscape = clc_2012.gte(300).And(clc_2012.lt(500))
    is_surrounding_non_pine_natural = is_natural_landscape.And(is_pine_forest.Not())

    # Exclude non-wildfire harvested agricultural stubble (CORINE 200-299 with low pre-fire NDVI)
    wildfire_eligible = clc_2012.lt(200).Or(clc_2012.gte(300)).Or(ndvi_pre.gt(0.35))

    # Isolate the main contiguous Metaponto coastal wildfire patch (connected pixels with dNBR >= dnbr_low_min)
    raw_burned = dnbr.gte(dnbr_low_min).And(wildfire_eligible)
    burn_vectors = raw_burned.selfMask().reduceToVectors(
        geometry=aoi,
        scale=20,
        maxPixels=1e8,
        eightConnected=True,
    )
    main_fire_feature = (
        burn_vectors.map(lambda f: f.set("area_m2", f.geometry().area(1)))
        .sort("area_m2", False)
        .first()
    )
    fire_geom = main_fire_feature.geometry()

    # USGS / Key & Benson (2006) dNBR severity classes within the AOI & natural landscape
    burned_all = dnbr.gte(dnbr_low_min).And(wildfire_eligible)
    low_sev = dnbr.gte(dnbr_low_min).And(dnbr.lt(dnbr_mod_min)).And(wildfire_eligible)
    mod_sev = dnbr.gte(dnbr_mod_min).And(dnbr.lt(dnbr_high_min)).And(wildfire_eligible)
    high_sev = dnbr.gte(dnbr_high_min).And(wildfire_eligible)

    px_ha = ee.Image.pixelArea().divide(1e4)

    area_stack = ee.Image.cat(
        [
            burned_all.multiply(px_ha).rename("total_burned_ha"),
            burned_all.clip(fire_geom).multiply(px_ha).rename("main_scar_ha"),
            burned_all.And(is_pine_forest).multiply(px_ha).rename("pine_burned_ha"),
            is_natural_landscape.multiply(px_ha).rename("natural_total_ha"),
            burned_all.And(is_natural_landscape).multiply(px_ha).rename("natural_burned_ha"),
            low_sev.And(is_natural_landscape).multiply(px_ha).rename("natural_low_ha"),
            mod_sev.And(is_natural_landscape).multiply(px_ha).rename("natural_mod_ha"),
            high_sev.And(is_natural_landscape).multiply(px_ha).rename("natural_high_ha"),
            low_sev.And(is_surrounding_non_pine_natural).multiply(px_ha).rename("surr_nonpine_low_ha"),
            mod_sev.And(is_surrounding_non_pine_natural).multiply(px_ha).rename("surr_nonpine_mod_ha"),
            high_sev.And(is_surrounding_non_pine_natural).multiply(px_ha).rename("surr_nonpine_high_ha"),
        ]
    )

    stats = area_stack.reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=aoi,
        scale=20,
        maxPixels=1e9,
        bestEffort=True,
    )

    vals = ee.Dictionary(
        {
            "mcd_burn_doy": mcd_burn_doy,
            "areas": stats,
        }
    ).getInfo()

    if vals.get("mcd_burn_doy") is None or vals.get("areas") is None:
        raise ValueError("Failed to compute wildfire burn timing or burned area statistics.")

    burn_doy = int(round(float(vals["mcd_burn_doy"])))
    # Convert 2017 non-leap DOY to month and day (DOY 195 -> July 14, 2017; ignited July 13-14, 2017)
    import datetime

    burn_dt = datetime.date(2017, 1, 1) + datetime.timedelta(days=burn_doy - 1)
    areas = vals["areas"]

    main_scar_ha = float(areas["main_scar_ha"])
    total_burned_ha = float(areas["total_burned_ha"])
    pine_burned_ha = float(areas["pine_burned_ha"])
    natural_total_ha = float(areas["natural_total_ha"])
    natural_burned_ha = float(areas["natural_burned_ha"])
    natural_low_ha = float(areas["natural_low_ha"])
    natural_mod_ha = float(areas["natural_mod_ha"])
    natural_high_ha = float(areas["natural_high_ha"])
    surr_nonpine_low_ha = float(areas["surr_nonpine_low_ha"])
    surr_nonpine_high_ha = float(areas["surr_nonpine_high_ha"])

    nat_high_pct = (100.0 * natural_high_ha / natural_total_ha) if natural_total_ha > 0 else 0.0
    nat_low_pct = (100.0 * natural_low_ha / natural_total_ha) if natural_total_ha > 0 else 0.0

    result_xml = "\n".join(
        [
            f"<RESULT><VARIABLE_NAME>wildfire_year</VARIABLE_NAME><VALUE>{burn_dt.year}</VALUE><UNITS>year</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>wildfire_month</VARIABLE_NAME><VALUE>{burn_dt.month}</VALUE><UNITS>month</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>wildfire_day_of_month</VARIABLE_NAME><VALUE>{burn_dt.day}</VALUE><UNITS>day</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>wildfire_burn_day_of_year</VARIABLE_NAME><VALUE>{burn_doy}</VALUE><UNITS>day_of_year</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>contiguous_wildfire_extent_ha</VARIABLE_NAME><VALUE>{main_scar_ha:.2f}</VALUE><UNITS>ha</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>total_coastal_burned_area_ha</VARIABLE_NAME><VALUE>{total_burned_ha:.2f}</VALUE><UNITS>ha</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>coastal_pine_forest_burned_area_ha</VARIABLE_NAME><VALUE>{pine_burned_ha:.2f}</VALUE><UNITS>ha</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>natural_landscape_total_burned_area_ha</VARIABLE_NAME><VALUE>{natural_burned_ha:.2f}</VALUE><UNITS>ha</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>natural_landscape_high_severity_burn_ha</VARIABLE_NAME><VALUE>{natural_high_ha:.2f}</VALUE><UNITS>ha</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>natural_landscape_moderate_severity_burn_ha</VARIABLE_NAME><VALUE>{natural_mod_ha:.2f}</VALUE><UNITS>ha</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>natural_landscape_low_severity_burn_ha</VARIABLE_NAME><VALUE>{natural_low_ha:.2f}</VALUE><UNITS>ha</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>natural_landscape_high_severity_percentage</VARIABLE_NAME><VALUE>{nat_high_pct:.2f}</VALUE><UNITS>percentage</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>natural_landscape_low_severity_percentage</VARIABLE_NAME><VALUE>{nat_low_pct:.2f}</VALUE><UNITS>percentage</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>surrounding_maquis_high_severity_burn_ha</VARIABLE_NAME><VALUE>{surr_nonpine_high_ha:.2f}</VALUE><UNITS>ha</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>surrounding_maquis_low_severity_burn_ha</VARIABLE_NAME><VALUE>{surr_nonpine_low_ha:.2f}</VALUE><UNITS>ha</UNITS></RESULT>",
        ]
    )

    m = geemap.Map(center=[40.378, 16.845], zoom=13)
    return result_xml, m
