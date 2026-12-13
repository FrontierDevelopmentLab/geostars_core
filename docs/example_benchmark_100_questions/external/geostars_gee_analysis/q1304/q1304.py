import ee
import geemap


def gee_main(
    cloud_cover_max: float = 35.0,
    nearshore_min_m: float = 60.0,
    nearshore_max_m: float = 300.0,
    pelagic_min_m: float = 600.0,
) -> tuple[str, geemap.Map]:
    """Compare 2002-2019 nearshore vs open pelagic median Chlorophyll-a and Turbidity in Lake Bolmen."""
    # Polygon tightly bounding Lake Bolmen in southern Sweden (excluding adjacent smaller lakes)
    bolmen_aoi = ee.Geometry.Polygon(
        [
            [
                [13.635, 56.762],
                [13.745, 56.762],
                [13.805, 56.865],
                [13.810, 57.032],
                [13.665, 57.036],
                [13.592, 56.925],
                [13.598, 56.815],
                [13.635, 56.762],
            ]
        ],
        None,
        False,
    )

    # Delineate permanent Lake Bolmen water and Euclidean distance to shoreline using JRC GSW v1.4
    gsw = ee.Image("JRC/GSW1_4/GlobalSurfaceWater").clip(bolmen_aoi)
    bolmen_water = gsw.select("occurrence").gte(85).unmask(0)

    # Linear-time Euclidean distance transform (in meters) from land/island shorelines at 30 m scale
    land_binary = bolmen_water.Not().reproject(crs="EPSG:32633", scale=30)
    dist_to_shore_m = (
        land_binary.fastDistanceTransform(64)
        .sqrt()
        .multiply(30.0)
        .updateMask(bolmen_water)
    )

    # Nearshore pure-water zone (60-300 m from shore, avoiding 0-60 m mixed land-water edge pixels)
    nearshore_mask = dist_to_shore_m.gte(nearshore_min_m).And(dist_to_shore_m.lte(nearshore_max_m))
    # Open pelagic water zone (>= 600 m from any mainland or Bolmso island shoreline)
    pelagic_mask = dist_to_shore_m.gte(pelagic_min_m)

    # Harmonize Landsat 5 TM, Landsat 7 ETM+, and Landsat 8 OLI Collection 2 Level-2 Surface Reflectance
    def prep_landsat(img: ee.Image, blue_b: str, green_b: str, red_b: str, nir_b: str, swir1_b: str) -> ee.Image:
        qa = img.select("QA_PIXEL")
        # Mask fill (0), dilated cloud (1), cirrus (2), cloud (3), cloud shadow (4), and snow/ice (5)
        qa_clear = qa.bitwiseAnd(0b111111).eq(0)
        radsat_clear = img.select("QA_RADSAT").eq(0)

        blue = img.select(blue_b).multiply(0.0000275).add(-0.2)
        green = img.select(green_b).multiply(0.0000275).add(-0.2)
        red = img.select(red_b).multiply(0.0000275).add(-0.2)
        nir = img.select(nir_b).multiply(0.0000275).add(-0.2)
        swir1 = img.select(swir1_b).multiply(0.0000275).add(-0.2)

        # Open-water radiometric sanity mask (reject haze, ice slush, foam, and strong specular sunglint)
        water_valid = (
            swir1.gt(-0.02)
            .And(swir1.lt(0.03))
            .And(green.gt(0.001))
            .And(red.gt(0.0005))
            .And(blue.gt(0.0005))
            .And(nir.lt(green.multiply(1.5)))
        )
        mask = qa_clear.And(radsat_clear).And(water_valid)

        # Residual glint/aerosol correction via SWIR1 dark-pixel subtraction
        glint = swir1.max(0.0)
        rho_blue = blue.subtract(glint).clamp(0.0005, 0.15)
        rho_green = green.subtract(glint).clamp(0.0005, 0.15)
        rho_red = red.subtract(glint).clamp(0.0005, 0.12)

        # 1. Chlorophyll-a (ug/L) via NASA OC2 4th-order log10 Blue/Green polynomial (O'Reilly & Werdell 2019)
        bg_ratio = rho_blue.divide(rho_green).clamp(0.15, 5.0)
        x = bg_ratio.log10()
        poly = (
            x.multiply(-0.7218)
            .add(-2.5635)
            .multiply(x)
            .add(1.9743)
            .multiply(x)
            .add(-1.8117)
            .multiply(x)
            .add(0.1977)
        )
        chla = ee.Image(10.0).pow(poly).clamp(0.2, 80.0).rename("chla")

        # 2. Turbidity (FNU) via Nechad et al. (2009) generic single-band Red (660 nm) semi-analytical algorithm
        turbidity = (
            rho_red.multiply(289.29)
            .divide(ee.Image(1.0).subtract(rho_red.divide(0.1686)))
            .clamp(0.1, 100.0)
            .rename("turbidity")
        )

        return ee.Image.cat([chla, turbidity]).updateMask(mask).copyProperties(img, ["system:time_start"])

    season_filter = ee.Filter.calendarRange(4, 10, "month")
    cloud_filter = ee.Filter.lt("CLOUD_COVER", cloud_cover_max)

    l5 = (
        ee.ImageCollection("LANDSAT/LT05/C02/T1_L2")
        .filterBounds(bolmen_aoi)
        .filterDate("2002-01-01", "2012-05-05")
        .filter(season_filter)
        .filter(cloud_filter)
        .map(lambda img: prep_landsat(img, "SR_B1", "SR_B2", "SR_B3", "SR_B4", "SR_B5"))
    )
    l7 = (
        ee.ImageCollection("LANDSAT/LE07/C02/T1_L2")
        .filterBounds(bolmen_aoi)
        .filterDate("2002-01-01", "2020-01-01")
        .filter(season_filter)
        .filter(cloud_filter)
        .map(lambda img: prep_landsat(img, "SR_B1", "SR_B2", "SR_B3", "SR_B4", "SR_B5"))
    )
    l8 = (
        ee.ImageCollection("LANDSAT/LC08/C02/T1_L2")
        .filterBounds(bolmen_aoi)
        .filterDate("2013-03-18", "2020-01-01")
        .filter(season_filter)
        .filter(cloud_filter)
        .map(lambda img: prep_landsat(img, "SR_B2", "SR_B3", "SR_B4", "SR_B5", "SR_B6"))
    )

    merged = l5.merge(l7).merge(l8)

    # Multi-annual 2002-2019 pixel-wise median composite of Chlorophyll-a and Turbidity
    median_wq = merged.median()

    payload = ee.Dictionary(
        {
            "scene_count": merged.size(),
            "nearshore_stats": median_wq.updateMask(nearshore_mask).reduceRegion(
                reducer=ee.Reducer.median(),
                geometry=bolmen_aoi,
                scale=60,
                tileScale=4,
                maxPixels=1e10,
                bestEffort=True,
            ),
            "pelagic_stats": median_wq.updateMask(pelagic_mask).reduceRegion(
                reducer=ee.Reducer.median(),
                geometry=bolmen_aoi,
                scale=60,
                tileScale=4,
                maxPixels=1e10,
                bestEffort=True,
            ),
            "zone_areas": ee.Image.cat(
                [
                    nearshore_mask.selfMask().multiply(ee.Image.pixelArea()).divide(1e6).rename("near_km2"),
                    pelagic_mask.selfMask().multiply(ee.Image.pixelArea()).divide(1e6).rename("pel_km2"),
                ]
            ).reduceRegion(
                reducer=ee.Reducer.sum(),
                geometry=bolmen_aoi,
                scale=60,
                tileScale=4,
                maxPixels=1e10,
                bestEffort=True,
            ),
        }
    ).getInfo()

    scene_count = payload.get("scene_count", 0)
    if not scene_count or scene_count == 0:
        raise ValueError("No valid Landsat scenes found over Lake Bolmen for 2002-2019.")

    nearshore_stats = payload.get("nearshore_stats", {})
    pelagic_stats = payload.get("pelagic_stats", {})
    zone_areas = payload.get("zone_areas", {})

    if nearshore_stats.get("chla") is None or pelagic_stats.get("chla") is None:
        raise ValueError(f"Missing zonal water quality medians: nearshore={nearshore_stats}, pelagic={pelagic_stats}")

    near_chla = float(nearshore_stats["chla"])
    pel_chla = float(pelagic_stats["chla"])
    chla_diff = near_chla - pel_chla
    chla_ratio = near_chla / pel_chla
    chla_pct_diff = ((near_chla - pel_chla) / pel_chla) * 100.0

    near_turb = float(nearshore_stats["turbidity"])
    pel_turb = float(pelagic_stats["turbidity"])
    turb_diff = near_turb - pel_turb
    turb_ratio = near_turb / pel_turb
    turb_pct_diff = ((near_turb - pel_turb) / pel_turb) * 100.0

    near_area_km2 = float(zone_areas["near_km2"])
    pel_area_km2 = float(zone_areas["pel_km2"])

    results = [
        ("nearshore_median_chlorophyll_a", round(near_chla, 3), "ug/L"),
        ("open_pelagic_median_chlorophyll_a", round(pel_chla, 3), "ug/L"),
        ("nearshore_minus_pelagic_chlorophyll_a_diff", round(chla_diff, 3), "ug/L"),
        ("nearshore_to_pelagic_chlorophyll_a_ratio", round(chla_ratio, 3), "dimensionless"),
        ("nearshore_vs_pelagic_chlorophyll_a_pct_difference", round(chla_pct_diff, 2), "percentage"),
        ("nearshore_median_turbidity", round(near_turb, 3), "FNU"),
        ("open_pelagic_median_turbidity", round(pel_turb, 3), "FNU"),
        ("nearshore_minus_pelagic_turbidity_diff", round(turb_diff, 3), "FNU"),
        ("nearshore_to_pelagic_turbidity_ratio", round(turb_ratio, 3), "dimensionless"),
        ("nearshore_vs_pelagic_turbidity_pct_difference", round(turb_pct_diff, 2), "percentage"),
        ("nearshore_zone_area", round(near_area_km2, 2), "km^2"),
        ("open_pelagic_zone_area", round(pel_area_km2, 2), "km^2"),
        ("landsat_open_water_scene_count_2002_2019", int(scene_count), "scenes"),
    ]

    result_xml = "\n".join(
        f"<RESULT>\n  <VARIABLE_NAME>{name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{unit}</UNITS>\n</RESULT>"
        for name, val, unit in results
    )

    m = geemap.Map(center=[56.92, 13.70], zoom=10)

    return result_xml, m
