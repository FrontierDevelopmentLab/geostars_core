import ee
import geemap


def _mask_lt05_sr(img: ee.Image) -> ee.Image:
    qa = img.select("QA_PIXEL")
    mask = (
        qa.bitwiseAnd(1 << 1).eq(0)
        .And(qa.bitwiseAnd(1 << 3).eq(0))
        .And(qa.bitwiseAnd(1 << 4).eq(0))
        .And(qa.bitwiseAnd(1 << 5).eq(0))
    )
    sr = (
        img.select(["SR_B1", "SR_B2", "SR_B3", "SR_B4", "SR_B5", "SR_B7"])
        .multiply(0.0000275)
        .add(-0.2)
        .rename(["blue", "green", "red", "nir", "swir1", "swir2"])
    )
    valid = sr.select("blue").gt(0).And(sr.select("nir").gt(0)).And(sr.select("swir1").lt(1.0))
    return sr.updateMask(mask).updateMask(valid)


def _mask_lc08_sr(img: ee.Image) -> ee.Image:
    qa = img.select("QA_PIXEL")
    mask = (
        qa.bitwiseAnd(1 << 1).eq(0)
        .And(qa.bitwiseAnd(1 << 2).eq(0))
        .And(qa.bitwiseAnd(1 << 3).eq(0))
        .And(qa.bitwiseAnd(1 << 4).eq(0))
        .And(qa.bitwiseAnd(1 << 5).eq(0))
    )
    sr = (
        img.select(["SR_B2", "SR_B3", "SR_B4", "SR_B5", "SR_B6", "SR_B7"])
        .multiply(0.0000275)
        .add(-0.2)
        .rename(["blue", "green", "red", "nir", "swir1", "swir2"])
    )
    valid = sr.select("blue").gt(0).And(sr.select("nir").gt(0)).And(sr.select("swir1").lt(1.0))
    return sr.updateMask(mask).updateMask(valid)


def _classify_cairo_epoch(
    comp: ee.Image,
    lst_night: ee.Image,
    ndvi_thresh: float,
    mndwi_thresh: float,
    vis_urban_max: float,
) -> ee.Image:
    ndvi = comp.normalizedDifference(["nir", "red"]).rename("ndvi")
    mndwi = comp.normalizedDifference(["green", "swir1"]).rename("mndwi")
    ndbi = comp.normalizedDifference(["swir1", "nir"]).rename("ndbi")
    vis_bright = comp.select(["blue", "green", "red"]).reduce(ee.Reducer.mean())
    # Bare Soil Index: ((SWIR1 + Red) - (NIR + Blue)) / ((SWIR1 + Red) + (NIR + Blue))
    bsi = (
        comp.select("swir1")
        .add(comp.select("red"))
        .subtract(comp.select("nir").add(comp.select("blue")))
        .divide(comp.select("swir1").add(comp.select("red")).add(comp.select("nir")).add(comp.select("blue")))
    )

    water = mndwi.gt(mndwi_thresh).And(ndvi.lt(0.15))
    green = water.Not().And(ndvi.gte(ndvi_thresh))

    # Consistent arid-city separation across 2000, 2010, and 2019:
    # Urban impervious fabric (asphalt, concrete, brick roofs) has lower visible reflectance & lower BSI than
    # bright Sahara quartz/limestone desert sand, plus elevated nighttime thermal inertia relative to open desert.
    night_anom = lst_night.subtract(lst_night.reduceRegion(
        reducer=ee.Reducer.median(),
        geometry=ee.Geometry.Rectangle([30.85, 29.80, 31.65, 30.30]),
        scale=1000,
        maxPixels=1e8,
        bestEffort=True,
    ).toImage(["lst_night"]))

    impervious = (
        water.Not()
        .And(green.Not())
        .And(
            vis_bright.lte(vis_urban_max)
            .Or(vis_bright.lte(vis_urban_max + 0.035).And(bsi.lt(0.14)).And(night_anom.gt(0.6)))
        )
        .And(ndbi.gt(-0.08))
    )
    bare = water.Not().And(green.Not()).And(impervious.Not())

    # Classes: 1 = impervious, 2 = green, 3 = bare, 4 = water
    return (
        ee.Image(0)
        .where(impervious, 1)
        .where(green, 2)
        .where(bare, 3)
        .where(water, 4)
        .rename("lc")
    )


def _modis_lst_epoch(aoi: ee.Geometry, year: int) -> ee.Image:
    # Use consistent March-December window across 2000, 2010, and 2019 since MOD11A2 begins 2000-02-18
    start = f"{year}-03-01"
    end = f"{year}-12-31"
    col = ee.ImageCollection("MODIS/061/MOD11A2").filterBounds(aoi).filterDate(start, end)

    def prep(img: ee.Image) -> ee.Image:
        qc_d = img.select("QC_Day").bitwiseAnd(3).lte(1)
        qc_n = img.select("QC_Night").bitwiseAnd(3).lte(1)
        day_c = img.select("LST_Day_1km").multiply(0.02).subtract(273.15).updateMask(qc_d).rename("lst_day")
        night_c = img.select("LST_Night_1km").multiply(0.02).subtract(273.15).updateMask(qc_n).rename("lst_night")
        return day_c.addBands(night_c)

    return col.map(prep).mean()


def gee_main(
    ndvi_thresh: float = 0.20,
    mndwi_thresh: float = 0.05,
    vis_urban_max: float = 0.195,
) -> tuple[str, geemap.Map]:
    aoi = ee.Geometry.Rectangle([30.85, 29.80, 31.65, 30.30])

    lt05_2000 = (
        ee.ImageCollection("LANDSAT/LT05/C02/T1_L2")
        .filterBounds(aoi)
        .filterDate("2000-01-01", "2000-12-31")
        .map(_mask_lt05_sr)
        .median()
    )
    lt05_2010 = (
        ee.ImageCollection("LANDSAT/LT05/C02/T1_L2")
        .filterBounds(aoi)
        .filterDate("2010-01-01", "2010-12-31")
        .map(_mask_lt05_sr)
        .median()
    )
    lc08_2019 = (
        ee.ImageCollection("LANDSAT/LC08/C02/T1_L2")
        .filterBounds(aoi)
        .filterDate("2019-01-01", "2019-12-31")
        .map(_mask_lc08_sr)
        .median()
    )

    lst_2000 = _modis_lst_epoch(aoi, 2000)
    lst_2010 = _modis_lst_epoch(aoi, 2010)
    lst_2019 = _modis_lst_epoch(aoi, 2019)

    lc_2000 = _classify_cairo_epoch(lt05_2000, lst_2000.select("lst_night"), ndvi_thresh, mndwi_thresh, vis_urban_max)
    lc_2010 = _classify_cairo_epoch(lt05_2010, lst_2010.select("lst_night"), ndvi_thresh, mndwi_thresh, vis_urban_max)
    lc_2019 = _classify_cairo_epoch(lc08_2019, lst_2019.select("lst_night"), ndvi_thresh, mndwi_thresh, vis_urban_max)

    pix_km2 = ee.Image.pixelArea().divide(1e6)

    def area_stack(lc: ee.Image, tag: str) -> ee.Image:
        return ee.Image.cat([
            pix_km2.updateMask(lc.eq(1)).rename(f"imp_{tag}"),
            pix_km2.updateMask(lc.eq(2)).rename(f"green_{tag}"),
            pix_km2.updateMask(lc.eq(3)).rename(f"bare_{tag}"),
        ])

    areas_img = ee.Image.cat([
        area_stack(lc_2000, "2000"),
        area_stack(lc_2010, "2010"),
        area_stack(lc_2019, "2019"),
    ])
    area_stats = areas_img.reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=aoi,
        scale=60,
        maxPixels=1e10,
        bestEffort=True,
    )

    def epoch_lst_stats(lc: ee.Image, lst: ee.Image) -> ee.Dictionary:
        is_urb = lc.eq(1)
        is_rur = lc.eq(2).Or(lc.eq(3))
        is_bare = lc.eq(3)
        stack = ee.Image.cat([
            lst.select("lst_day").updateMask(is_urb).rename("urb_day"),
            lst.select("lst_day").updateMask(is_rur).rename("rur_day"),
            lst.select("lst_day").updateMask(is_bare).rename("bare_day"),
            lst.select("lst_night").updateMask(is_urb).rename("urb_night"),
            lst.select("lst_night").updateMask(is_rur).rename("rur_night"),
            lst.select("lst_night").updateMask(is_bare).rename("bare_night"),
        ])
        return stack.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=aoi,
            scale=250,
            maxPixels=1e10,
            bestEffort=True,
        )

    all_info = ee.Dictionary({
        "areas": area_stats,
        "lst_2000": epoch_lst_stats(lc_2000, lst_2000),
        "lst_2010": epoch_lst_stats(lc_2010, lst_2010),
        "lst_2019": epoch_lst_stats(lc_2019, lst_2019),
    }).getInfo()

    if not all_info or "areas" not in all_info:
        raise ValueError("Failed to compute Greater Cairo statistics.")

    areas = all_info["areas"]
    for k in ["imp_2000", "green_2000", "bare_2000", "imp_2010", "green_2010", "bare_2010", "imp_2019", "green_2019", "bare_2019"]:
        if areas.get(k) is None:
            raise ValueError(f"Missing land cover area statistic: {k}")

    imp_2000, imp_2010, imp_2019 = float(areas["imp_2000"]), float(areas["imp_2010"]), float(areas["imp_2019"])
    grn_2000, grn_2010, grn_2019 = float(areas["green_2000"]), float(areas["green_2010"]), float(areas["green_2019"])
    bar_2000, bar_2010, bar_2019 = float(areas["bare_2000"]), float(areas["bare_2010"]), float(areas["bare_2019"])

    imp_chg_00_10 = imp_2010 - imp_2000
    imp_chg_10_19 = imp_2019 - imp_2010
    imp_chg_00_19 = imp_2019 - imp_2000
    imp_pct_00_19 = (imp_chg_00_19 / imp_2000) * 100.0

    grn_chg_00_10 = grn_2010 - grn_2000
    grn_chg_10_19 = grn_2019 - grn_2010
    grn_chg_00_19 = grn_2019 - grn_2000
    grn_pct_00_19 = (grn_chg_00_19 / grn_2000) * 100.0

    bar_chg_00_10 = bar_2010 - bar_2000
    bar_chg_10_19 = bar_2019 - bar_2010
    bar_chg_00_19 = bar_2019 - bar_2000
    bar_pct_00_19 = (bar_chg_00_19 / bar_2000) * 100.0

    def calc_diffs(d: dict) -> tuple[float, float, float, float]:
        day_diff = float(d["urb_day"]) - float(d["rur_day"])
        night_diff = float(d["urb_night"]) - float(d["rur_night"])
        day_desert_diff = float(d["urb_day"]) - float(d["bare_day"])
        night_desert_diff = float(d["urb_night"]) - float(d["bare_night"])
        return day_diff, night_diff, day_desert_diff, night_desert_diff

    d00_day, d00_night, d00_bday, d00_bnight = calc_diffs(all_info["lst_2000"])
    d10_day, d10_night, d10_bday, d10_bnight = calc_diffs(all_info["lst_2010"])
    d19_day, d19_night, d19_bday, d19_bnight = calc_diffs(all_info["lst_2019"])

    mean_day_suci = (d00_day + d10_day + d19_day) / 3.0
    mean_night_suhi = (d00_night + d10_night + d19_night) / 3.0
    diurnal_contrast = mean_night_suhi - mean_day_suci

    mean_day_suci_desert_ref = (d00_bday + d10_bday + d19_bday) / 3.0
    mean_night_suhi_desert_ref = (d00_bnight + d10_bnight + d19_bnight) / 3.0

    results = [
        ("impervious_area_2000", round(imp_2000, 2), "km^2"),
        ("impervious_area_2010", round(imp_2010, 2), "km^2"),
        ("impervious_area_2019", round(imp_2019, 2), "km^2"),
        ("impervious_area_change_2000_2010", round(imp_chg_00_10, 2), "km^2"),
        ("impervious_area_change_2010_2019", round(imp_chg_10_19, 2), "km^2"),
        ("impervious_area_change_2000_2019", round(imp_chg_00_19, 2), "km^2"),
        ("impervious_area_pct_change_2000_2019", round(imp_pct_00_19, 2), "percentage"),
        ("green_space_area_2000", round(grn_2000, 2), "km^2"),
        ("green_space_area_2010", round(grn_2010, 2), "km^2"),
        ("green_space_area_2019", round(grn_2019, 2), "km^2"),
        ("green_space_area_change_2000_2010", round(grn_chg_00_10, 2), "km^2"),
        ("green_space_area_change_2010_2019", round(grn_chg_10_19, 2), "km^2"),
        ("green_space_area_change_2000_2019", round(grn_chg_00_19, 2), "km^2"),
        ("green_space_pct_change_2000_2019", round(grn_pct_00_19, 2), "percentage"),
        ("bare_land_area_2000", round(bar_2000, 2), "km^2"),
        ("bare_land_area_2010", round(bar_2010, 2), "km^2"),
        ("bare_land_area_2019", round(bar_2019, 2), "km^2"),
        ("bare_land_area_change_2000_2010", round(bar_chg_00_10, 2), "km^2"),
        ("bare_land_area_change_2010_2019", round(bar_chg_10_19, 2), "km^2"),
        ("bare_land_area_change_2000_2019", round(bar_chg_00_19, 2), "km^2"),
        ("bare_land_pct_change_2000_2019", round(bar_pct_00_19, 2), "percentage"),
        ("daytime_urban_rural_lst_diff_2000", round(d00_day, 2), "degC"),
        ("daytime_urban_rural_lst_diff_2010", round(d10_day, 2), "degC"),
        ("daytime_urban_rural_lst_diff_2019", round(d19_day, 2), "degC"),
        ("mean_daytime_cool_island_differential", round(mean_day_suci, 2), "degC"),
        ("mean_daytime_cool_island_vs_desert_rural", round(mean_day_suci_desert_ref, 2), "degC"),
        ("nighttime_urban_rural_lst_diff_2000", round(d00_night, 2), "degC"),
        ("nighttime_urban_rural_lst_diff_2010", round(d10_night, 2), "degC"),
        ("nighttime_urban_rural_lst_diff_2019", round(d19_night, 2), "degC"),
        ("mean_nighttime_suhi_differential", round(mean_night_suhi, 2), "degC"),
        ("mean_nighttime_suhi_vs_desert_rural", round(mean_night_suhi_desert_ref, 2), "degC"),
        ("nighttime_suhi_minus_daytime_suci_contrast", round(diurnal_contrast, 2), "degC"),
    ]

    xml_blocks = [
        f"<RESULT>\n  <VARIABLE_NAME>{name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        for name, val, units in results
    ]
    result_xml = "\n".join(xml_blocks)

    m = geemap.Map()
    m.centerObject(aoi, 10)
    lc_vis = {"min": 1, "max": 4, "palette": ["#d7191c", "#1a9641", "#fdae61", "#2b83ba"]}
    m.addLayer(lc_2000.clip(aoi), lc_vis, "Greater Cairo Land Cover 2000")
    m.addLayer(lc_2019.clip(aoi), lc_vis, "Greater Cairo Land Cover 2019")
    m.addLayer(
        lst_2019.select("lst_day").clip(aoi),
        {"min": 28, "max": 42, "palette": ["blue", "cyan", "yellow", "red"]},
        "MODIS Daytime LST 2019 (degC)",
    )
    m.addLayer(
        lst_2019.select("lst_night").clip(aoi),
        {"min": 15, "max": 25, "palette": ["navy", "purple", "orange", "yellow"]},
        "MODIS Nighttime LST 2019 (degC)",
    )
    return result_xml, m
