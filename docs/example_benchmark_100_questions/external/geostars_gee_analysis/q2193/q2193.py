import ee
import geemap


def gee_main(
    dnbr_threshold: float = 0.10,
    medium_slope_deg: float = 10.0,
    high_slope_deg: float = 20.0,
    very_high_slope_deg: float = 30.0,
) -> tuple[str, geemap.Map]:
    """Quantify the total burned extent of the summer 2021 (July-August 2021)
    wildfires in Northern Euboea, Greece, and the proportions of the burned
    region situated on medium to high slopes (>10 degrees)."""

    # Marine-channel-bounded polygon isolating Northern Euboea (Istiaia-Aidipsos & Mantoudi-Limni-Agia Anna)
    # with zero mainland Phthiotis/Magnesia overlap
    aoi = ee.Geometry.Polygon([
        [
            [23.20, 38.65],
            [23.00, 38.76],
            [22.79, 38.82],
            [22.79, 38.87],
            [22.97, 38.925],
            [23.08, 39.02],
            [23.35, 39.07],
            [23.65, 38.95],
            [23.62, 38.65],
            [23.20, 38.65],
        ]
    ])

    # 1. Load SRTM 30m DEM for terrestrial coastline mask and native topographic slope (degrees)
    srtm = ee.Image("USGS/SRTMGL1_003").select("elevation")
    land_mask = srtm.gt(0)
    slope_deg = ee.Terrain.slope(srtm).rename("slope_deg")

    # 2. Localize July-August 2021 fire zones via MODIS MCD64A1 (buffered 3 km at 500m scale)
    mcd64 = (
        ee.ImageCollection("MODIS/061/MCD64A1")
        .filterBounds(aoi)
        .filterDate("2021-07-01", "2021-09-05")
        .select("BurnDate")
    )
    fire_zone_mask = (
        mcd64.max()
        .gt(0)
        .unmask(0)
        .reproject(crs="EPSG:4326", scale=500)
        .focal_max(radius=6, units="pixels")
        .gt(0)
        .And(land_mask)
    )

    # 3. Sentinel-2 Level-2A (COPERNICUS/S2_SR_HARMONIZED) cloud/shadow/water screening & 0.0001 scaling
    # Preserve SCL == 2 (dark pixels) so severe black charcoal/ash is not falsely masked out
    def prep_s2(img: ee.Image) -> ee.Image:
        qa60 = img.select("QA60")
        qa_clear = qa60.bitwiseAnd(1 << 10).eq(0).And(qa60.bitwiseAnd(1 << 11).eq(0))
        scl = img.select("SCL")
        scl_valid = (
            scl.neq(0)
            .And(scl.neq(1))
            .And(scl.neq(3))
            .And(scl.neq(6))
            .And(scl.neq(8))
            .And(scl.neq(9))
            .And(scl.neq(10))
            .And(scl.neq(11))
        )
        sr = (
            img.select(["B4", "B8", "B12"])
            .multiply(0.0001)
            .clamp(0.0001, 1.0)
        )
        ndvi = sr.normalizedDifference(["B8", "B4"]).rename("NDVI")
        nbr = sr.normalizedDifference(["B8", "B12"]).rename("NBR")
        return (
            ee.Image.cat([ndvi, nbr])
            .updateMask(qa_clear)
            .updateMask(scl_valid)
            .updateMask(land_mask)
        )

    s2_col = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(aoi)
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 35))
    )

    # Pre-fire (June 15 - July 28, 2021) and Post-fire (August 18 - September 30, 2021)
    pre_comp = s2_col.filterDate("2021-06-15", "2021-07-28").map(prep_s2).median()
    post_comp = s2_col.filterDate("2021-08-18", "2021-09-30").map(prep_s2).median()

    dnbr = pre_comp.select("NBR").subtract(post_comp.select("NBR")).rename("dNBR")

    burned_mask = (
        dnbr.gte(dnbr_threshold)
        .And(pre_comp.select("NDVI").gt(0.16))
        .And(post_comp.select("NBR").lt(0.16))
        .And(fire_zone_mask)
        .rename("burned")
    )

    # 4. Stratify burned region by topographic slope classes
    low_slope_mask = burned_mask.And(slope_deg.lte(medium_slope_deg))
    gt_10_mask = burned_mask.And(slope_deg.gt(medium_slope_deg))
    med_10_20_mask = burned_mask.And(slope_deg.gt(medium_slope_deg)).And(slope_deg.lte(high_slope_deg))
    high_gt_20_mask = burned_mask.And(slope_deg.gt(high_slope_deg))
    high_20_30_mask = burned_mask.And(slope_deg.gt(high_slope_deg)).And(slope_deg.lte(very_high_slope_deg))
    vhigh_gt_30_mask = burned_mask.And(slope_deg.gt(very_high_slope_deg))
    med_10_25_mask = burned_mask.And(slope_deg.gt(10.0)).And(slope_deg.lte(25.0))
    high_gt_25_mask = burned_mask.And(slope_deg.gt(25.0))

    pixel_km2 = ee.Image.pixelArea().divide(1e6)
    pixel_ha = ee.Image.pixelArea().divide(1e4)

    # Single server-side reduction at Sentinel-2 SWIR native 20m resolution
    stack = ee.Image.cat([
        pixel_km2.updateMask(burned_mask).rename("total_burned_km2"),
        pixel_ha.updateMask(burned_mask).rename("total_burned_ha"),
        pixel_km2.updateMask(low_slope_mask).rename("slope_le_10_km2"),
        pixel_km2.updateMask(gt_10_mask).rename("slope_gt_10_km2"),
        pixel_ha.updateMask(gt_10_mask).rename("slope_gt_10_ha"),
        pixel_km2.updateMask(med_10_20_mask).rename("slope_10_to_20_km2"),
        pixel_km2.updateMask(high_gt_20_mask).rename("slope_gt_20_km2"),
        pixel_km2.updateMask(high_20_30_mask).rename("slope_20_to_30_km2"),
        pixel_km2.updateMask(vhigh_gt_30_mask).rename("slope_gt_30_km2"),
        pixel_km2.updateMask(med_10_25_mask).rename("slope_10_to_25_km2"),
        pixel_km2.updateMask(high_gt_25_mask).rename("slope_gt_25_km2"),
        slope_deg.multiply(pixel_km2).updateMask(burned_mask).rename("area_weighted_slope_sum"),
    ])

    stats = stack.reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=aoi,
        scale=20,
        maxPixels=1e9,
        bestEffort=True,
    ).getInfo()

    total_km2 = float(stats.get("total_burned_km2") or 0.0)
    total_ha = float(stats.get("total_burned_ha") or 0.0)
    if total_km2 <= 0.0:
        raise ValueError("Computed Northern Euboea 2021 burned area is zero.")

    le_10_km2 = float(stats.get("slope_le_10_km2") or 0.0)
    gt_10_km2 = float(stats.get("slope_gt_10_km2") or 0.0)
    gt_10_ha = float(stats.get("slope_gt_10_ha") or 0.0)
    s_10_20_km2 = float(stats.get("slope_10_to_20_km2") or 0.0)
    s_gt_20_km2 = float(stats.get("slope_gt_20_km2") or 0.0)
    s_20_30_km2 = float(stats.get("slope_20_to_30_km2") or 0.0)
    s_gt_30_km2 = float(stats.get("slope_gt_30_km2") or 0.0)
    s_10_25_km2 = float(stats.get("slope_10_to_25_km2") or 0.0)
    s_gt_25_km2 = float(stats.get("slope_gt_25_km2") or 0.0)
    mean_slope_deg = float(stats.get("area_weighted_slope_sum") or 0.0) / total_km2

    pct = lambda x: round((x / total_km2) * 100.0, 2)

    results = [
        ("total_burned_extent_km2", round(total_km2, 2), "km^2"),
        ("total_burned_extent_ha", round(total_ha, 2), "ha"),
        ("burned_area_medium_to_high_slope_gt_10_deg_km2", round(gt_10_km2, 2), "km^2"),
        ("burned_area_medium_to_high_slope_gt_10_deg_ha", round(gt_10_ha, 2), "ha"),
        ("burned_proportion_medium_to_high_slope_gt_10_deg_pct", pct(gt_10_km2), "percentage"),
        ("burned_proportion_low_slope_le_10_deg_pct", pct(le_10_km2), "percentage"),
        ("burned_proportion_medium_slope_10_to_20_deg_pct", pct(s_10_20_km2), "percentage"),
        ("burned_proportion_high_slope_gt_20_deg_pct", pct(s_gt_20_km2), "percentage"),
        ("burned_proportion_high_slope_20_to_30_deg_pct", pct(s_20_30_km2), "percentage"),
        ("burned_proportion_very_high_slope_gt_30_deg_pct", pct(s_gt_30_km2), "percentage"),
        ("burned_proportion_medium_slope_10_to_25_deg_pct", pct(s_10_25_km2), "percentage"),
        ("burned_proportion_high_slope_gt_25_deg_pct", pct(s_gt_25_km2), "percentage"),
        ("mean_burned_terrain_slope_deg", round(mean_slope_deg, 2), "deg"),
    ]

    xml_blocks = [
        f"<RESULT>\n  <VARIABLE_NAME>{name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        for name, val, units in results
    ]
    result_xml = "\n".join(xml_blocks)

    m = geemap.Map(center=[38.87, 23.32], zoom=10)
    m.addLayer(aoi, {"color": "blue"}, "Northern Euboea AOI")
    m.addLayer(
        slope_deg.updateMask(burned_mask),
        {"min": 0, "max": 35, "palette": ["#ffffb2", "#fecc5c", "#fd8d3c", "#f03b20", "#bd0026"]},
        "2021 Northern Euboea Burned Slope (deg)",
    )

    return result_xml, m
