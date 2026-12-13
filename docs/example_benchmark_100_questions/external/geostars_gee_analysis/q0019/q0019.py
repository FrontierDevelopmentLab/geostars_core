import ee
import geemap


def gee_main(
    steep_slope_deg: float = 20.0,
    very_steep_slope_deg: float = 30.0,
    bare_ndvi_max: float = 0.22,
    shoreline_buffer_m: float = 1000.0,
) -> tuple[str, geemap.Map]:
    """Quantify observable 2015-2018 EO morphometric, hydrological, optical, and SAR
    amplitude indicators around Rules Reservoir (Granada Province, Southern Spain).
    """
    # Rules Reservoir (Embalse de Rules, Guadalfeo River, Granada, Spain)
    aoi = ee.Geometry.Rectangle([-3.530, 36.845, -3.465, 36.892])
    reservoir_core_box = ee.Geometry.Rectangle([-3.515, 36.852, -3.475, 36.885])

    # Morphological sub-sectors bounding Rules Reservoir
    west_arrecife_box = ee.Geometry.Rectangle([-3.515, 36.858, -3.494, 36.880])
    east_viaduct_box = ee.Geometry.Rectangle([-3.494, 36.860, -3.475, 36.882])
    south_lorenzo_box = ee.Geometry.Rectangle([-3.505, 36.848, -3.482, 36.862])
    # A-44 Rules Viaduct corridor spanning the eastern reservoir arm (~36.866-36.874N, -3.490--3.482W)
    viaduct_corridor = ee.Geometry.Rectangle([-3.491, 36.865, -3.482, 36.875])

    # 1. Reservoir water mask & buffer from JRC Global Surface Water v1.4
    gsw = ee.Image("JRC/GSW1_4/GlobalSurfaceWater").clip(aoi)
    water_mask = gsw.select("max_extent").eq(1).And(gsw.select("occurrence").gt(10))
    pixel_area_ha = ee.Image.pixelArea().divide(10000.0)

    max_water_dict = (
        pixel_area_ha.updateMask(water_mask)
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=reservoir_core_box,
            scale=30,
            maxPixels=1e9,
            bestEffort=True,
        )
        .getInfo()
    )
    reservoir_max_area_ha = max_water_dict.get("area")
    if reservoir_max_area_ha is None:
        raise ValueError("Failed to compute Rules Reservoir water extent from JRC GSW.")

    # Distance from reservoir water to isolate reservoir-adjacent banks (<= shoreline_buffer_m)
    dist_to_water = (
        water_mask.unmask(0)
        .fastDistanceTransform(128)
        .sqrt()
        .multiply(ee.Image.pixelArea().sqrt())
    )
    adjacent_bank_mask = dist_to_water.lte(shoreline_buffer_m).And(water_mask.unmask(0).eq(0))

    # 2. Monthly reservoir water surface dynamics 2015-2018 (JRC MonthlyHistory)
    monthly_gsw = (
        ee.ImageCollection("JRC/GSW1_4/MonthlyHistory")
        .filterBounds(reservoir_core_box)
        .filterDate("2015-01-01", "2019-01-01")
    )

    def calc_monthly_water(img):
        valid_obs = img.select("water").gt(0)
        is_water = img.select("water").eq(2)
        obs_frac = (
            valid_obs.reduceRegion(
                reducer=ee.Reducer.mean(),
                geometry=reservoir_core_box,
                scale=30,
                maxPixels=1e8,
            ).get("water")
        )
        area_ha = (
            pixel_area_ha.updateMask(is_water)
            .reduceRegion(
                reducer=ee.Reducer.sum(),
                geometry=reservoir_core_box,
                scale=30,
                maxPixels=1e8,
            )
            .get("area")
        )
        return ee.Feature(None, {"obs_frac": obs_frac, "water_ha": area_ha})

    monthly_fc = ee.FeatureCollection(monthly_gsw.map(calc_monthly_water)).filter(
        ee.Filter.gt("obs_frac", 0.75)
    )
    water_stats = (
        monthly_fc.reduceColumns(
            reducer=ee.Reducer.mean().combine(
                ee.Reducer.minMax(), sharedInputs=True
            ),
            selectors=["water_ha"],
        ).getInfo()
    )
    mean_water_ha = water_stats.get("mean")
    min_water_ha = water_stats.get("min")
    max_obs_water_ha = water_stats.get("max")
    if mean_water_ha is None or min_water_ha is None or max_obs_water_ha is None:
        raise ValueError("Insufficient valid JRC MonthlyHistory observations for 2015-2018.")
    seasonal_fluctuation_ha = float(max_obs_water_ha) - float(min_water_ha)

    # 3. Copernicus DEM GLO-30 (30m) terrain morphometry
    dem_col = ee.ImageCollection("COPERNICUS/DEM/GLO30_2024_1").filterBounds(aoi).select("DEM")
    if dem_col.size().getInfo() == 0:
        raise ValueError("No COPERNICUS/DEM/GLO30_2024_1 tiles found over Rules Reservoir.")
    dem = dem_col.mosaic().setDefaultProjection("EPSG:32630", None, 30)
    slope = ee.Terrain.slope(dem)

    steep_banks = adjacent_bank_mask.And(slope.gte(steep_slope_deg))
    very_steep_banks = adjacent_bank_mask.And(slope.gte(very_steep_slope_deg))

    # 4. Landsat 8 C2 L2 (2015-2018) bare/scar slope mask & NDVI change
    def prep_l8(img):
        qa = img.select("QA_PIXEL")
        clear = (
            qa.bitwiseAnd(1 << 1).eq(0)
            .And(qa.bitwiseAnd(1 << 2).eq(0))
            .And(qa.bitwiseAnd(1 << 3).eq(0))
            .And(qa.bitwiseAnd(1 << 4).eq(0))
        )
        red = img.select("SR_B4").multiply(0.0000275).add(-0.2)
        nir = img.select("SR_B5").multiply(0.0000275).add(-0.2)
        ndvi = nir.subtract(red).divide(nir.add(red)).rename("NDVI")
        return ndvi.updateMask(clear).copyProperties(img, ["system:time_start"])

    l8_col = (
        ee.ImageCollection("LANDSAT/LC08/C02/T1_L2")
        .filterBounds(aoi)
        .filterDate("2015-01-01", "2019-01-01")
        .map(prep_l8)
    )
    if l8_col.size().getInfo() == 0:
        raise ValueError("Empty Landsat 8 collection for 2015-2018 over Rules Reservoir.")

    ndvi_median_15_18 = l8_col.median()
    ndvi_2015 = l8_col.filterDate("2015-01-01", "2016-01-01").median()
    ndvi_2018 = l8_col.filterDate("2018-01-01", "2019-01-01").median()
    ndvi_diff_18_15 = ndvi_2018.subtract(ndvi_2015).rename("ndvi_change")
    bare_steep_scar = steep_banks.And(ndvi_median_15_18.lt(bare_ndvi_max))

    # Combine area & morphometry bands for a single fast server-side reduction
    area_stack = ee.Image.cat(
        [
            pixel_area_ha.updateMask(steep_banks).rename("steep_bank_ha"),
            pixel_area_ha.updateMask(very_steep_banks).rename("very_steep_bank_ha"),
            pixel_area_ha.updateMask(bare_steep_scar).rename("bare_steep_scar_ha"),
            slope.updateMask(adjacent_bank_mask).rename("bank_slope_deg"),
            dem.updateMask(adjacent_bank_mask).rename("bank_elev_m"),
            ndvi_diff_18_15.updateMask(steep_banks).rename("steep_ndvi_diff"),
        ]
    )

    morph_stats = (
        area_stack.select(["steep_bank_ha", "very_steep_bank_ha", "bare_steep_scar_ha"])
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=aoi,
            scale=30,
            maxPixels=1e9,
            bestEffort=True,
        )
        .getInfo()
    )
    slope_elev_stats = (
        area_stack.select(["bank_slope_deg", "bank_elev_m", "steep_ndvi_diff"])
        .reduceRegion(
            reducer=ee.Reducer.mean().combine(ee.Reducer.minMax(), sharedInputs=True),
            geometry=aoi,
            scale=30,
            maxPixels=1e9,
            bestEffort=True,
        )
        .getInfo()
    )

    # Sub-sector steep bare/sparsely vegetated bank extents (ha)
    west_scar_ha = (
        pixel_area_ha.updateMask(bare_steep_scar)
        .reduceRegion(ee.Reducer.sum(), west_arrecife_box, 30, maxPixels=1e8)
        .get("area")
        .getInfo()
    )
    east_scar_ha = (
        pixel_area_ha.updateMask(bare_steep_scar)
        .reduceRegion(ee.Reducer.sum(), east_viaduct_box, 30, maxPixels=1e8)
        .get("area")
        .getInfo()
    )
    south_scar_ha = (
        pixel_area_ha.updateMask(bare_steep_scar)
        .reduceRegion(ee.Reducer.sum(), south_lorenzo_box, 30, maxPixels=1e8)
        .get("area")
        .getInfo()
    )

    # 5. Sentinel-1 GRD (2015-2018) IW VV/VH SAR amplitude coverage, temporal stability & linear trend
    s1_base = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(aoi)
        .filterDate("2015-01-01", "2019-01-01")
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
    )
    s1_asc = s1_base.filter(ee.Filter.eq("orbitProperties_pass", "ASCENDING"))
    s1_desc = s1_base.filter(ee.Filter.eq("orbitProperties_pass", "DESCENDING"))

    asc_count = s1_asc.size().getInfo()
    desc_count = s1_desc.size().getInfo()
    if asc_count == 0 and desc_count == 0:
        raise ValueError("No Sentinel-1 IW VV scenes found for 2015-2018 over Rules Reservoir.")

    # Use descending pass (or full IW if descending empty) for consistent viewing geometry trend
    s1_track = s1_desc if desc_count > 0 else s1_base
    t0 = ee.Date("2015-01-01")

    def add_time_vv(img):
        years = img.date().difference(t0, "year")
        t_band = ee.Image.constant(years).toFloat().rename("t_yr")
        vv = img.select("VV").toFloat().rename("VV")
        return ee.Image.cat([t_band, vv])

    s1_time_col = s1_track.map(add_time_vv)
    vv_fit = s1_time_col.select(["t_yr", "VV"]).reduce(ee.Reducer.linearFit())
    vv_slope_db_yr = vv_fit.select("scale")
    vv_std_db = s1_track.select("VV").reduce(ee.Reducer.stdDev())
    vv_mean_db = s1_track.select("VV").reduce(ee.Reducer.mean())

    # Strong permanent-scatterer-like bridge/viaduct targets inside viaduct corridor (mean VV > -6 dB)
    viaduct_strong_mask = vv_mean_db.gt(-6.0)
    sar_bank_stats = (
        ee.Image.cat([vv_slope_db_yr.rename("vv_trend"), vv_std_db.rename("vv_std")])
        .updateMask(steep_banks)
        .reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=aoi,
            scale=20,
            maxPixels=1e9,
            bestEffort=True,
        )
        .getInfo()
    )
    viaduct_sar_stats = (
        ee.Image.cat(
            [
                vv_slope_db_yr.rename("viaduct_vv_trend"),
                vv_std_db.rename("viaduct_vv_std"),
                pixel_area_ha.updateMask(viaduct_strong_mask).rename("viaduct_ps_proxy_ha"),
            ]
        )
        .reduceRegion(
            reducer=ee.Reducer.mean().combine(ee.Reducer.sum(), sharedInputs=True),
            geometry=viaduct_corridor,
            scale=10,
            maxPixels=1e8,
            bestEffort=True,
        )
        .getInfo()
    )

    relief_m = float(slope_elev_stats["bank_elev_m_max"]) - float(
        slope_elev_stats["bank_elev_m_min"]
    )

    metrics = [
        ("rules_reservoir_mean_water_extent_2015_2018", round(float(mean_water_ha), 2), "ha"),
        ("rules_reservoir_seasonal_water_extent_range_2015_2018", round(seasonal_fluctuation_ha, 2), "ha"),
        ("reservoir_adjacent_steep_slope_extent_gt20deg", round(float(morph_stats["steep_bank_ha"]), 2), "ha"),
        ("reservoir_adjacent_very_steep_slope_extent_gt30deg", round(float(morph_stats["very_steep_bank_ha"]), 2), "ha"),
        ("reservoir_steep_bare_scar_extent_total", round(float(morph_stats["bare_steep_scar_ha"]), 2), "ha"),
        ("west_bank_el_arrecife_sector_bare_steep_extent", round(float(west_scar_ha or 0.0), 2), "ha"),
        ("east_bank_rules_viaduct_sector_bare_steep_extent", round(float(east_scar_ha or 0.0), 2), "ha"),
        ("south_flank_lorenzo1_sector_bare_steep_extent", round(float(south_scar_ha or 0.0), 2), "ha"),
        ("reservoir_bank_mean_slope", round(float(slope_elev_stats["bank_slope_deg_mean"]), 2), "degrees"),
        ("reservoir_bank_elevation_relief", round(relief_m, 1), "m"),
        ("s1_iw_ascending_acquisitions_2015_2018", int(asc_count), "scenes"),
        ("s1_iw_descending_acquisitions_2015_2018", int(desc_count), "scenes"),
        ("steep_bank_s1_vv_backscatter_linear_trend_2015_2018", round(float(sar_bank_stats["vv_trend"]), 4), "dB/yr"),
        ("steep_bank_s1_vv_temporal_std_2015_2018", round(float(sar_bank_stats["vv_std"]), 3), "dB"),
        ("viaduct_corridor_s1_vv_linear_trend_2015_2018", round(float(viaduct_sar_stats["viaduct_vv_trend_mean"]), 4), "dB/yr"),
        ("viaduct_corridor_s1_vv_temporal_std_2015_2018", round(float(viaduct_sar_stats["viaduct_vv_std_mean"]), 3), "dB"),
    ]

    result_blocks = []
    for var_name, val, units in metrics:
        result_blocks.append(
            f"<RESULT>\n  <VARIABLE_NAME>{var_name}</VARIABLE_NAME>\n"
            f"  <VALUE>{val}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        )
    result_xml = "\n".join(result_blocks)

    m = geemap.Map(center=[36.868, -3.495], zoom=13)
    m.addLayer(dem.clip(aoi), {"min": 180, "max": 900}, "Copernicus DEM GLO-30 (m)")
    m.addLayer(slope.clip(aoi), {"min": 0, "max": 45, "palette": ["green", "yellow", "red"]}, "Slope (deg)")
    m.addLayer(water_mask.selfMask(), {"palette": ["0055ff"]}, "Rules Reservoir Max Water Extent")
    m.addLayer(bare_steep_scar.selfMask(), {"palette": ["ff3300"]}, "Steep Bare Bank Scars (Slope>=20, NDVI<0.22)")
    m.addLayer(vv_slope_db_yr.clip(aoi), {"min": -0.5, "max": 0.5, "palette": ["blue", "white", "red"]}, "S1 VV Trend 2015-2018 (dB/yr)")
    m.addLayer(viaduct_corridor, {"color": "yellow"}, "Rules Viaduct Corridor")

    return result_xml, m
