import ee
import geemap


def _prepare_s2_kelp_composite(
    region: ee.Geometry,
    start_date: str,
    end_date: str,
    summer_start_month: int,
    summer_end_month: int,
    max_cloud_pct: float,
) -> ee.Image:
    """Build a cloud-, glint-, and foam-screened Sentinel-2 L1C median spectral composite."""

    def mask_and_scale(img: ee.Image) -> ee.Image:
        qa = img.select("QA60")
        clear_qa = qa.bitwiseAnd(1 << 10).eq(0).And(qa.bitwiseAnd(1 << 11).eq(0))
        scaled = img.select(["B3", "B4", "B6", "B8", "B11"]).multiply(0.0001)
        # Reject residual clouds, breaking surf foam, and sun-glint where red/SWIR1 brighten
        water_clean = (
            scaled.select("B4")
            .lt(0.075)
            .And(scaled.select("B11").lt(0.055))
            .And(scaled.select("B3").lt(0.11))
        )
        return scaled.updateMask(clear_qa.And(water_clean))

    col = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(region)
        .filterDate(start_date, end_date)
        .filter(ee.Filter.calendarRange(summer_start_month, summer_end_month, "month"))
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", max_cloud_pct))
        .map(mask_and_scale)
    )
    return col.median()


def _classify_kelp_area_km2(
    comp: ee.Image,
    coastal_shelf_mask: ee.Image,
    ndvi_min: float,
    fai_min: float,
) -> ee.Image:
    """Classify persistent Macrocystis pyrifera canopy and convert to per-pixel km^2."""
    b3 = comp.select("B3")
    b4 = comp.select("B4")
    b6 = comp.select("B6")
    b8 = comp.select("B8")
    b11 = comp.select("B11")

    ndvi = b8.subtract(b4).divide(b8.add(b4))
    # Floating Algae Index (Hu 2009 / Mora-Soto et al. 2020) for Sentinel-2 MSI wavelengths
    fai_baseline = b4.add(b11.subtract(b4).multiply((842.0 - 665.0) / (1610.0 - 665.0)))
    fai = b8.subtract(fai_baseline)

    is_kelp = (
        ndvi.gt(ndvi_min)
        .And(fai.gt(fai_min))
        .And(b6.gt(b4))
        .And(b8.gt(b3))
        .And(coastal_shelf_mask)
    )
    return is_kelp.multiply(ee.Image.pixelArea().divide(1e6)).rename("kelp_km2")


def gee_main(
    start_date: str = "2015-06-27",
    end_date: str = "2019-06-30",
    ndvi_min: float = 0.05,
    fai_min: float = 0.003,
    reduction_scale_m: int = 120,
) -> tuple[str, geemap.Map]:
    """Compare June 2015 - June 2019 giant kelp canopy area in Falkland Islands vs peer ecoregions."""
    # Pure marine ocean mask from Copernicus 30m DEM Water Body Mask (WBM == 1 is ocean, excluding land/lakes/rivers)
    glo30 = ee.ImageCollection("COPERNICUS/DEM/GLO30_2024_1").select(["WBM", "DEM"]).mosaic()
    pure_ocean = glo30.select("WBM").eq(1).And(glo30.select("DEM").lte(0.5))
    # Erode 1 pixel from shoreline to eliminate mixed land/cliff/intertidal pixels
    offshore_clean = pure_ocean.focalMin(1)

    # Restrict to shallow coastal continental/island shelf where Macrocystis pyrifera anchors
    bathymetry = ee.Image("NOAA/NGDC/ETOPO1").select("bedrock")
    coastal_shelf_mask = offshore_clean.And(bathymetry.gte(-100)).And(bathymetry.lte(80))

    # Representative coastal geometries covering giant kelp marine ecoregions:
    # 1. Falkland Islands (Malvinas) ecoregion
    falklands_geom = ee.Geometry.Rectangle([-61.50, -52.40, -57.70, -51.05], "EPSG:4326", False)

    # 2. Southeastern Australia / Tasmania ecoregions (Tasmania, Bassian, Western Bassian, Cape Howe)
    se_aus_geom = ee.Geometry.MultiPolygon(
        [
            [[[146.50, -43.65], [148.45, -43.65], [148.45, -40.80], [146.50, -40.80], [146.50, -43.65]]],
            [[[144.40, -41.50], [146.50, -41.50], [146.50, -40.55], [144.40, -40.55], [144.40, -41.50]]],
            [[[141.50, -39.15], [146.60, -39.15], [146.60, -38.15], [141.50, -38.15], [141.50, -39.15]]],
            [[[149.40, -38.05], [150.15, -38.05], [150.15, -37.15], [149.40, -37.15], [149.40, -38.05]]],
        ],
        "EPSG:4326",
        False,
    )

    # 3. New Zealand ecoregions (Central & Southern New Zealand: Cook Strait, Kaikoura/Banks, Otago/Stewart Is.)
    nz_geom = ee.Geometry.MultiPolygon(
        [
            [[[173.85, -41.75], [174.90, -41.75], [174.90, -41.00], [173.85, -41.00], [173.85, -41.75]]],
            [[[172.65, -43.95], [173.90, -43.95], [173.90, -42.30], [172.65, -42.30], [172.65, -43.95]]],
            [[[167.40, -47.30], [170.85, -47.30], [170.85, -45.35], [167.40, -45.35], [167.40, -47.30]]],
        ],
        "EPSG:4326",
        False,
    )

    # 4. California ecoregions (Southern California Bight, Channel Islands, Central & Northern California)
    cal_geom = ee.Geometry.MultiPolygon(
        [
            [[[-120.65, 32.53], [-117.12, 32.53], [-117.12, 34.55], [-120.65, 34.55], [-120.65, 32.53]]],
            [[[-122.45, 35.10], [-120.65, 35.10], [-120.65, 37.10], [-122.45, 37.10], [-122.45, 35.10]]],
            [[[-123.85, 38.50], [-123.20, 38.50], [-123.20, 39.50], [-123.85, 39.50], [-123.85, 38.50]]],
        ],
        "EPSG:4326",
        False,
    )

    falklands_comp = _prepare_s2_kelp_composite(falklands_geom, start_date, end_date, 1, 2, 30.0)
    se_aus_comp = _prepare_s2_kelp_composite(se_aus_geom, start_date, end_date, 1, 2, 20.0)
    nz_comp = _prepare_s2_kelp_composite(nz_geom, start_date, end_date, 1, 2, 20.0)
    cal_comp = _prepare_s2_kelp_composite(cal_geom, start_date, end_date, 8, 9, 15.0)

    falklands_kelp = _classify_kelp_area_km2(falklands_comp, coastal_shelf_mask, ndvi_min, fai_min)
    se_aus_kelp = _classify_kelp_area_km2(se_aus_comp, coastal_shelf_mask, ndvi_min, fai_min)
    nz_kelp = _classify_kelp_area_km2(nz_comp, coastal_shelf_mask, ndvi_min, fai_min)
    cal_kelp = _classify_kelp_area_km2(cal_comp, coastal_shelf_mask, ndvi_min, fai_min)

    def sum_region(img: ee.Image, geom: ee.Geometry):
        return img.reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=geom,
            scale=reduction_scale_m,
            maxPixels=1e9,
            bestEffort=True,
        ).get("kelp_km2")

    # Execute all four regional canopy reductions in a single server-side compute call
    totals = ee.Dictionary(
        {
            "falklands": sum_region(falklands_kelp, falklands_geom),
            "se_aus": sum_region(se_aus_kelp, se_aus_geom),
            "nz": sum_region(nz_kelp, nz_geom),
            "california": sum_region(cal_kelp, cal_geom),
        }
    ).getInfo()

    for k, v in totals.items():
        if v is None:
            raise ValueError(f"Kelp canopy area reduction returned None for {k}")

    falklands_km2 = float(totals["falklands"])
    se_aus_km2 = float(totals["se_aus"])
    nz_km2 = float(totals["nz"])
    cal_km2 = float(totals["california"])
    combined_four_km2 = falklands_km2 + se_aus_km2 + nz_km2 + cal_km2
    peer_three_sum_km2 = se_aus_km2 + nz_km2 + cal_km2

    if combined_four_km2 <= 0.0:
        raise ValueError("Combined giant kelp canopy area is non-positive across all four regions.")

    ratio_vs_cal = falklands_km2 / cal_km2 if cal_km2 > 0 else 0.0
    ratio_vs_nz = falklands_km2 / nz_km2 if nz_km2 > 0 else 0.0
    ratio_vs_se_aus = falklands_km2 / se_aus_km2 if se_aus_km2 > 0 else 0.0
    ratio_vs_peers_combined = falklands_km2 / peer_three_sum_km2 if peer_three_sum_km2 > 0 else 0.0
    falklands_share_pct = (falklands_km2 / combined_four_km2) * 100.0

    m = geemap.Map(center=[-51.75, -59.50], zoom=7)
    m.addLayer(
        falklands_kelp.gt(0).selfMask().clip(falklands_geom),
        {"min": 0, "max": 1, "palette": ["00ff66"]},
        "Falkland Islands Giant Kelp Canopy (2015-2019)",
    )

    results = [
        ("falkland_islands_kelp_canopy_area", round(falklands_km2, 2), "km^2"),
        ("california_kelp_canopy_area", round(cal_km2, 2), "km^2"),
        ("new_zealand_kelp_canopy_area", round(nz_km2, 2), "km^2"),
        ("se_australia_tasmania_kelp_canopy_area", round(se_aus_km2, 2), "km^2"),
        ("falkland_to_california_canopy_ratio", round(ratio_vs_cal, 2), "dimensionless"),
        ("falkland_to_new_zealand_canopy_ratio", round(ratio_vs_nz, 2), "dimensionless"),
        ("falkland_to_se_australia_tasmania_canopy_ratio", round(ratio_vs_se_aus, 2), "dimensionless"),
        ("falkland_to_three_peer_regions_combined_ratio", round(ratio_vs_peers_combined, 2), "dimensionless"),
        ("falkland_share_of_four_region_kelp_canopy", round(falklands_share_pct, 2), "percentage"),
    ]
    result_xml = "\n".join(
        f"<RESULT>\n  <VARIABLE_NAME>{name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        for name, val, units in results
    )
    return result_xml, m
