import ee
import geemap


def gee_main(
    ndvi_drop_threshold: float = -0.10,
    min_slope_deg: float = 5.0,
) -> tuple[str, geemap.Map]:
    """Independent GEE empirical check over Hrvatska Kostajnica (~45.225-45.235 N, 16.53-16.55 E, March 2018)."""
    # Prescribed Hrvatska Kostajnica AOI (~45.225-45.235 N, 16.53-16.55 E) and Kubarnovo brdo / Stari put hillslope
    aoi = ee.Geometry.Rectangle([16.53, 45.225, 16.55, 45.235])
    kubarnovo_slope_roi = ee.Geometry.Rectangle([16.535, 45.227, 16.543, 45.232])

    # Cloud-masked 10m Sentinel-2 TOA (QA60 bitmask) comparing Spring 2017 vs Post-Collapse Spring 2018
    def mask_s2_qa60(img):
        qa = img.select("QA60")
        clear = qa.bitwiseAnd(1 << 10).eq(0).And(qa.bitwiseAnd(1 << 11).eq(0))
        return img.updateMask(clear).select(["B2", "B3", "B4", "B8"])

    s2 = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(aoi)
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 30))
        .map(mask_s2_qa60)
    )

    pre_s2 = s2.filterDate("2017-03-20", "2017-06-30")
    post_s2 = s2.filterDate("2018-03-20", "2018-06-30")

    if pre_s2.size().getInfo() == 0 or post_s2.size().getInfo() == 0:
        raise ValueError("Empty pre- or post-event Sentinel-2 collection over Hrvatska Kostajnica.")

    pre_comp = pre_s2.median().clip(aoi)
    post_comp = post_s2.median().clip(aoi)

    pre_ndvi = pre_comp.normalizedDifference(["B8", "B4"]).rename("pre_ndvi")
    post_ndvi = post_comp.normalizedDifference(["B8", "B4"]).rename("post_ndvi")
    dndvi = post_ndvi.subtract(pre_ndvi).rename("dndvi")
    red_diff = post_comp.select("B4").subtract(pre_comp.select("B4"))

    # SRTM 30m DEM (native 30m projection) over Hrvatska Kostajnica
    srtm = ee.Image("USGS/SRTMGL1_003").select("elevation")
    slope = ee.Terrain.slope(srtm).clip(aoi)
    dem = srtm.clip(aoi)

    # Exposed bare-earth / vegetation-loss pixels on Kubarnovo brdo slope (112-180 m a.s.l., slope >= 5 deg)
    scar_mask = (
        dndvi.lt(ndvi_drop_threshold)
        .And(red_diff.gt(80))
        .And(slope.gte(min_slope_deg))
        .And(dem.gte(112))
        .And(dem.lte(180))
    )

    scar_area_m2 = (
        ee.Image.pixelArea()
        .updateMask(scar_mask)
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=kubarnovo_slope_roi,
            scale=10,
            maxPixels=1e9,
        )
        .get("area")
    )
    scar_area_ha = float(scar_area_m2.getInfo() or 0.0) / 10000.0

    # Kubarnovo brdo / Stari put hillslope elevation relief (crown to toe on SRTM 30m)
    slope_elev_stats = (
        dem.updateMask(slope.gte(min_slope_deg))
        .reduceRegion(
            reducer=ee.Reducer.minMax(),
            geometry=kubarnovo_slope_roi,
            scale=30,
            maxPixels=1e9,
        )
        .getInfo()
    )
    elev_min = float(slope_elev_stats["elevation_min"])
    elev_max = float(slope_elev_stats["elevation_max"])
    elevation_drop_m = elev_max - elev_min

    # Sentinel-1 GRD IW VV amplitude change across March 13, 2018 (demonstrating GEE S1_GRD lacks SLC phase)
    s1 = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(aoi)
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .select("VV")
    )
    s1_pre = s1.filterDate("2018-02-01", "2018-03-12").mean()
    s1_post = s1.filterDate("2018-03-14", "2018-04-30").mean()
    s1_diff_db = s1_post.subtract(s1_pre).rename("vv_diff_db")

    vv_change_val = (
        s1_diff_db.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=kubarnovo_slope_roi,
            scale=10,
            maxPixels=1e9,
        )
        .get("vv_diff_db")
        .getInfo()
    )
    vv_change_db = float(vv_change_val) if vv_change_val is not None else 0.0

    # Empirical evaluation of candidate script's hardcoded dummy polygon & SRTM-100 formula before its OSM crash
    candidate_dummy_poly = ee.Geometry.Polygon(
        [[[16.52, 45.22], [16.54, 45.22], [16.54, 45.20], [16.52, 45.20]]]
    )
    candidate_dummy_ha = float(candidate_dummy_poly.area().getInfo()) / 10000.0
    candidate_dummy_mean_elev = float(
        srtm.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=candidate_dummy_poly,
            scale=30,
            maxPixels=1e9,
        )
        .get("elevation")
        .getInfo()
    )
    candidate_dummy_elev_drop = candidate_dummy_mean_elev - 100.0

    m = geemap.Map(center=[45.229, 16.539], zoom=15)
    m.addLayer(
        pre_comp,
        {"bands": ["B4", "B3", "B2"], "min": 300, "max": 2200},
        "Pre-Event Sentinel-2 RGB (Spring 2017)",
    )
    m.addLayer(
        post_comp,
        {"bands": ["B4", "B3", "B2"], "min": 300, "max": 2200},
        "Post-Event Sentinel-2 RGB (Spring 2018)",
    )
    m.addLayer(
        dndvi,
        {"min": -0.4, "max": 0.2, "palette": ["d7191c", "fdae61", "ffffbf", "a6d96a", "1a9641"]},
        "Sentinel-2 dNDVI (Spring 2018 - Spring 2017)",
    )
    m.addLayer(
        scar_mask.selfMask(),
        {"palette": ["ff0055"]},
        "Optical Bare-Scar Disturbance Pixels (10m S2)",
    )

    result_xml = "\n".join(
        [
            "<RESULT>",
            "  <VARIABLE_NAME>optical_scar_disturbance_area</VARIABLE_NAME>",
            f"  <VALUE>{scar_area_ha:.2f}</VALUE>",
            "  <UNITS>ha</UNITS>",
            "</RESULT>",
            "<RESULT>",
            "  <VARIABLE_NAME>kubarnovo_slope_elevation_relief</VARIABLE_NAME>",
            f"  <VALUE>{elevation_drop_m:.1f}</VALUE>",
            "  <UNITS>m</UNITS>",
            "</RESULT>",
            "<RESULT>",
            "  <VARIABLE_NAME>kubarnovo_crown_elevation</VARIABLE_NAME>",
            f"  <VALUE>{elev_max:.1f}</VALUE>",
            "  <UNITS>m</UNITS>",
            "</RESULT>",
            "<RESULT>",
            "  <VARIABLE_NAME>kubarnovo_toe_elevation</VARIABLE_NAME>",
            f"  <VALUE>{elev_min:.1f}</VALUE>",
            "  <UNITS>m</UNITS>",
            "</RESULT>",
            "<RESULT>",
            "  <VARIABLE_NAME>s1_grd_vv_backscatter_change</VARIABLE_NAME>",
            f"  <VALUE>{vv_change_db:.2f}</VALUE>",
            "  <UNITS>dB</UNITS>",
            "</RESULT>",
            "<RESULT>",
            "  <VARIABLE_NAME>candidate_dummy_polygon_area</VARIABLE_NAME>",
            f"  <VALUE>{candidate_dummy_ha:.2f}</VALUE>",
            "  <UNITS>ha</UNITS>",
            "</RESULT>",
            "<RESULT>",
            "  <VARIABLE_NAME>candidate_dummy_srtm_minus_100</VARIABLE_NAME>",
            f"  <VALUE>{candidate_dummy_elev_drop:.1f}</VALUE>",
            "  <UNITS>m</UNITS>",
            "</RESULT>",
        ]
    )
    return result_xml, m
