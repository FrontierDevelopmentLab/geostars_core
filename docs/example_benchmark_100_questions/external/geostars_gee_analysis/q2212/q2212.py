import ee
import geemap


def gee_main(
    dnbr_threshold: float = 0.10,
    buffer_px_500m: int = 3,
) -> tuple[str, geemap.Map]:
    """Quantify burned area, elevation range, pre-fire shrubland consumed, and burn severity signal for the Aug 2017 La Cabrera mega-wildfire."""
    # Sierra de la Cabrera mega-wildfire zone (León / Zamora, NW Spain)
    cabrera_aoi = ee.Geometry.Rectangle([-6.72, 42.18, -6.36, 42.36])

    # 1. Isolate the August 21-27, 2017 (DOY 233-239) La Cabrera mega-wildfire from MODIS MCD64A1 at native 500m scale
    mcd64 = (
        ee.ImageCollection("MODIS/061/MCD64A1")
        .filterBounds(cabrera_aoi)
        .filterDate("2017-08-01", "2017-09-15")
        .select("BurnDate")
    )
    burn_doy = mcd64.max().clip(cabrera_aoi)
    aug_fire_500m = burn_doy.gte(230).And(burn_doy.lte(245)).reproject(crs="EPSG:4326", scale=500)
    # 3-pixel morphological dilation at 500m (~1.5 km buffer) avoids expensive 20m meter-kernel convolution
    scar_proximity = aug_fire_500m.focalMax(radius=buffer_px_500m, units="pixels")

    # 2. High-resolution 20m burned scar mapping using Sentinel-2 Level-2A (COPERNICUS/S2_SR_HARMONIZED)
    # Retain SCL==2 because Sen2Cor flags dark charred scars on steep slopes as dark area pixels.
    def prep_s2(img: ee.Image) -> ee.Image:
        qa60 = img.select("QA60")
        scl = img.select("SCL")
        clear = (
            qa60.bitwiseAnd(1 << 10).eq(0)
            .And(qa60.bitwiseAnd(1 << 11).eq(0))
            .And(scl.neq(0))
            .And(scl.neq(1))
            .And(scl.neq(6))
            .And(scl.neq(8))
            .And(scl.neq(9))
            .And(scl.neq(10))
            .And(scl.neq(11))
        )
        sr = img.select(["B2", "B4", "B8", "B8A", "B11", "B12"]).multiply(0.0001).updateMask(clear)
        nbr = sr.normalizedDifference(["B8A", "B12"]).rename("NBR")
        ndvi = sr.normalizedDifference(["B8", "B4"]).rename("NDVI")
        bsi_num = sr.select("B11").add(sr.select("B4")).subtract(sr.select("B8").add(sr.select("B2")))
        bsi_den = sr.select("B11").add(sr.select("B4")).add(sr.select("B8").add(sr.select("B2")))
        bsi = bsi_num.divide(bsi_den).rename("BSI")
        return nbr.addBands([ndvi, bsi]).copyProperties(img, ["system:time_start"])

    s2_base = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(cabrera_aoi)
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 20))
    )
    pre_comp = s2_base.filterDate("2017-08-01", "2017-08-21").map(prep_s2).median()
    post_comp = s2_base.filterDate("2017-08-28", "2017-09-20").map(prep_s2).median()

    dnbr = pre_comp.select("NBR").subtract(post_comp.select("NBR")).rename("dNBR")
    dndvi = pre_comp.select("NDVI").subtract(post_comp.select("NDVI")).rename("dNDVI")
    dbsi = post_comp.select("BSI").subtract(pre_comp.select("BSI")).rename("dBSI")

    burn_20m_mask = (
        dnbr.gte(dnbr_threshold)
        .And(post_comp.select("NBR").lt(0.20))
        .And(pre_comp.select("NDVI").gt(0.20))
        .And(scar_proximity.eq(1))
    )

    pixel_ha = ee.Image.pixelArea().divide(1e4)
    mod_high_area = pixel_ha.updateMask(dnbr.gte(0.27)).rename("mod_high_ha")

    # Combine total area and moderate-high area into one 20m sum pass
    areas_expr = (
        pixel_ha.rename("total_ha")
        .addBands(mod_high_area)
        .updateMask(burn_20m_mask)
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=cabrera_aoi,
            scale=20,
            maxPixels=1e9,
            tileScale=4,
            bestEffort=True,
        )
    )

    # 3. Elevation range inside the burned perimeter from NASA SRTM 30m (USGS/SRTMGL1_003)
    elev_expr = (
        ee.Image("USGS/SRTMGL1_003")
        .select("elevation")
        .updateMask(burn_20m_mask)
        .reduceRegion(
            reducer=ee.Reducer.minMax().combine(ee.Reducer.mean(), sharedInputs=True),
            geometry=cabrera_aoi,
            scale=30,
            maxPixels=1e9,
            tileScale=4,
            bestEffort=True,
        )
    )

    # 4. Pre-fire shrubland area consumed from CORINE Land Cover 2012 (COPERNICUS/CORINE/V20/100m)
    corine_2012 = (
        ee.ImageCollection("COPERNICUS/CORINE/V20/100m")
        .filterDate("2011-01-01", "2013-01-01")
        .first()
        .select("landcover")
    )
    clc_expr = (
        pixel_ha.addBands(corine_2012)
        .updateMask(burn_20m_mask)
        .reduceRegion(
            reducer=ee.Reducer.sum().group(groupField=1, groupName="clc_code"),
            geometry=cabrera_aoi,
            scale=20,
            maxPixels=1e9,
            tileScale=4,
            bestEffort=True,
        )
        .get("groups")
    )

    # 5. Compare spectral burn signal-to-noise (mean / stdDev) for vegetation canopy (dNBR, dNDVI) vs substrate proxy (dBSI)
    sig_expr = (
        dnbr.addBands(dndvi)
        .addBands(dbsi)
        .updateMask(burn_20m_mask)
        .reduceRegion(
            reducer=ee.Reducer.mean().combine(ee.Reducer.stdDev(), sharedInputs=True),
            geometry=cabrera_aoi,
            scale=20,
            maxPixels=1e9,
            tileScale=4,
            bestEffort=True,
        )
    )

    out = ee.Dictionary(
        {
            "areas": areas_expr,
            "elev": elev_expr,
            "clc_groups": clc_expr,
            "sig": sig_expr,
        }
    ).getInfo()

    burned_area_ha = float(out["areas"]["total_ha"])
    if burned_area_ha <= 0:
        raise ValueError("Computed Sentinel-2 burned area is empty.")
    burned_area_km2 = burned_area_ha / 100.0
    mod_high_ha = float(out["areas"]["mod_high_ha"])

    elev_stats = out["elev"]
    elev_min_m = float(elev_stats["elevation_min"])
    elev_max_m = float(elev_stats["elevation_max"])
    elev_mean_m = float(elev_stats["elevation_mean"])
    elev_range_m = elev_max_m - elev_min_m

    clc_areas = {int(g["clc_code"]): float(g["sum"]) for g in out["clc_groups"]}
    heathland_322_ha = clc_areas.get(322, 0.0)
    sclerophyllous_323_ha = clc_areas.get(323, 0.0)
    transitional_shrub_324_ha = clc_areas.get(324, 0.0)
    shrubland_burned_ha = heathland_322_ha + sclerophyllous_323_ha + transitional_shrub_324_ha
    shrubland_burned_km2 = shrubland_burned_ha / 100.0
    shrubland_pct = 100.0 * shrubland_burned_ha / burned_area_ha

    grassland_321_ha = clc_areas.get(321, 0.0)
    scrub_herbaceous_321_324_ha = shrubland_burned_ha + grassland_321_ha
    forest_burned_ha = clc_areas.get(311, 0.0) + clc_areas.get(312, 0.0) + clc_areas.get(313, 0.0)
    sparsely_veg_333_ha = clc_areas.get(333, 0.0)

    sig_stats = out["sig"]
    veg_dnbr_snr = float(sig_stats["dNBR_mean"]) / max(float(sig_stats["dNBR_stdDev"]), 1e-6)
    veg_dndvi_snr = float(sig_stats["dNDVI_mean"]) / max(float(sig_stats["dNDVI_stdDev"]), 1e-6)
    soil_dbsi_snr = float(sig_stats["dBSI_mean"]) / max(float(sig_stats["dBSI_stdDev"]), 1e-6)

    results = [
        ("total_burned_area_ha", round(burned_area_ha, 2), "ha"),
        ("total_burned_area_km2", round(burned_area_km2, 2), "km^2"),
        ("moderate_high_severity_burned_area_ha", round(mod_high_ha, 2), "ha"),
        ("elevation_min", round(elev_min_m, 1), "m"),
        ("elevation_max", round(elev_max_m, 1), "m"),
        ("elevation_mean", round(elev_mean_m, 1), "m"),
        ("elevation_range", round(elev_range_m, 1), "m"),
        ("prefire_shrubland_burned_area_ha", round(shrubland_burned_ha, 2), "ha"),
        ("prefire_shrubland_burned_area_km2", round(shrubland_burned_km2, 2), "km^2"),
        ("prefire_shrubland_percentage_of_burn", round(shrubland_pct, 2), "percentage"),
        ("prefire_moors_and_heathland_burned_area_ha", round(heathland_322_ha, 2), "ha"),
        ("prefire_sclerophyllous_shrubland_burned_area_ha", round(sclerophyllous_323_ha, 2), "ha"),
        ("prefire_transitional_woodland_shrub_burned_area_ha", round(transitional_shrub_324_ha, 2), "ha"),
        ("prefire_scrub_and_grassland_total_burned_area_ha", round(scrub_herbaceous_321_324_ha, 2), "ha"),
        ("prefire_forest_burned_area_ha", round(forest_burned_ha, 2), "ha"),
        ("prefire_sparsely_vegetated_burned_area_ha", round(sparsely_veg_333_ha, 2), "ha"),
        ("vegetation_dnbr_signal_to_noise_ratio", round(veg_dnbr_snr, 3), "dimensionless"),
        ("vegetation_dndvi_signal_to_noise_ratio", round(veg_dndvi_snr, 3), "dimensionless"),
        ("substrate_dbsi_signal_to_noise_ratio", round(soil_dbsi_snr, 3), "dimensionless"),
    ]

    xml_blocks = []
    for var_name, val, units in results:
        xml_blocks.append(
            f"<RESULT>\n  <VARIABLE_NAME>{var_name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        )
    result_xml = "\n".join(xml_blocks)

    m = geemap.Map()
    m.setCenter(-6.55, 42.26, 12)
    m.addLayer(burn_20m_mask.selfMask(), {"palette": ["ff2200"]}, "20m La Cabrera Burned Perimeter")

    return result_xml, m
