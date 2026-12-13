import ee
import geemap


def gee_main(
    slope_threshold_deg: float = 20.0,
) -> tuple[str, geemap.Map]:
    """Characterize Sentinel-1 SAR geometry, coseismic backscatter change, and 10m GRD offset-tracking bounds for the 22 April 2022 Mw 5.7 Stolac earthquake."""
    # Stolac (43.084N, 17.958E) to Ljubinje (42.951N, 18.087E) epicentral zone, Bosnia and Herzegovina
    epicentral_roi = ee.Geometry.Rectangle([17.88, 42.90, 18.22, 43.16])

    srtm = ee.Image("USGS/SRTMGL1_003").select("elevation")
    slope = ee.Terrain.slope(srtm)

    s1_base = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(epicentral_roi)
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
    )

    # Pre-seismic window capturing 18 April 2022 acquisitions; post-seismic window through 1 May 2022
    pre_asc = s1_base.filter(ee.Filter.eq("orbitProperties_pass", "ASCENDING")).filterDate(
        "2022-04-10", "2022-04-22"
    )
    post_asc = s1_base.filter(ee.Filter.eq("orbitProperties_pass", "ASCENDING")).filterDate(
        "2022-04-23", "2022-05-02"
    )
    pre_desc = s1_base.filter(ee.Filter.eq("orbitProperties_pass", "DESCENDING")).filterDate(
        "2022-04-10", "2022-04-22"
    )
    post_desc = s1_base.filter(ee.Filter.eq("orbitProperties_pass", "DESCENDING")).filterDate(
        "2022-04-23", "2022-05-02"
    )

    pre_asc_img = pre_asc.mosaic()
    post_asc_img = post_asc.mosaic()
    pre_desc_img = pre_desc.mosaic()
    post_desc_img = post_desc.mosaic()

    # Coseismic VV backscatter change (dB) across ascending and descending passes
    dvv_asc = post_asc_img.select("VV").subtract(pre_asc_img.select("VV")).rename("dvv_asc")
    dvv_desc = post_desc_img.select("VV").subtract(pre_desc_img.select("VV")).rename("dvv_desc")
    dvv_mean = dvv_asc.add(dvv_desc).multiply(0.5).rename("dvv_mean")

    # 10m GRD amplitude cross-correlation offset tracking (quantifies empirical GRD sub-pixel noise/bound)
    sub_roi = ee.Geometry.Rectangle([17.96, 42.97, 18.12, 43.09])
    pre_vv_clip = pre_asc_img.select("VV").clip(sub_roi.buffer(500))
    post_vv_clip = post_asc_img.select("VV").clip(sub_roi.buffer(500))
    hp_pre = (
        pre_vv_clip.subtract(pre_vv_clip.focalMean(100, "square", "meters"))
        .clip(sub_roi.buffer(250))
        .setDefaultProjection("EPSG:32634", None, 10)
    )
    hp_post = (
        post_vv_clip.subtract(post_vv_clip.focalMean(100, "square", "meters"))
        .clip(sub_roi.buffer(250))
        .setDefaultProjection("EPSG:32634", None, 10)
    )
    grd_disp = hp_post.displacement(
        referenceImage=hp_pre,
        maxOffset=10.0,
        patchWidth=120.0,
        stiffness=5.0,
    )

    stats = ee.Dictionary(
        {
            "n_pre_asc": pre_asc.size(),
            "n_post_asc": post_asc.size(),
            "n_pre_desc": pre_desc.size(),
            "n_post_desc": post_desc.size(),
            "inc_asc_deg": pre_asc_img.select("angle")
            .reduceRegion(ee.Reducer.mean(), epicentral_roi, scale=500, maxPixels=1e8)
            .get("angle"),
            "inc_desc_deg": pre_desc_img.select("angle")
            .reduceRegion(ee.Reducer.mean(), epicentral_roi, scale=500, maxPixels=1e8)
            .get("angle"),
            "mean_elev_m": srtm.reduceRegion(
                ee.Reducer.mean(), epicentral_roi, scale=90, maxPixels=1e8
            ).get("elevation"),
            "dvv_epicentral_db": dvv_mean.reduceRegion(
                ee.Reducer.mean(), epicentral_roi, scale=30, maxPixels=1e8
            ).get("dvv_mean"),
            "dvv_steep_karst_db": dvv_mean.updateMask(slope.gt(slope_threshold_deg))
            .reduceRegion(ee.Reducer.mean(), epicentral_roi, scale=30, maxPixels=1e8)
            .get("dvv_mean"),
            "grd_offset_dx_med_m": grd_disp.select("dx")
            .reduceRegion(
                ee.Reducer.median(),
                sub_roi,
                crs="EPSG:32634",
                scale=50,
                maxPixels=1e8,
            )
            .get("dx"),
            "grd_offset_dx_std_m": grd_disp.select("dx")
            .reduceRegion(
                ee.Reducer.stdDev(),
                sub_roi,
                crs="EPSG:32634",
                scale=50,
                maxPixels=1e8,
            )
            .get("dx"),
        }
    ).getInfo()

    if stats is None or stats.get("inc_asc_deg") is None:
        raise ValueError("Missing Sentinel-1 GRD coverage over Stolac-Ljubinje epicentral region.")

    n_total = (
        int(stats["n_pre_asc"])
        + int(stats["n_post_asc"])
        + int(stats["n_pre_desc"])
        + int(stats["n_post_desc"])
    )

    results = [
        ("s1_bracketing_scene_count", float(n_total), "count"),
        ("ascending_incidence_angle", float(stats["inc_asc_deg"]), "degrees"),
        ("descending_incidence_angle", float(stats["inc_desc_deg"]), "degrees"),
        ("epicentral_mean_elevation", float(stats["mean_elev_m"]), "m"),
        ("coseismic_vv_backscatter_change", float(stats["dvv_epicentral_db"]), "dB"),
        ("steep_slope_vv_backscatter_change", float(stats["dvv_steep_karst_db"]), "dB"),
        ("s1_grd_amplitude_offset_ew_median", float(stats["grd_offset_dx_med_m"]), "m"),
        ("s1_grd_amplitude_offset_ew_noise_floor", float(stats["grd_offset_dx_std_m"]), "m"),
    ]

    xml_blocks = [
        f"<RESULT>\n  <VARIABLE_NAME>{name}</VARIABLE_NAME>\n  <VALUE>{val:.4f}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        for name, val, units in results
    ]
    result_xml = "\n".join(xml_blocks)

    m = geemap.Map()
    m.setCenter(18.04, 43.02, 11)
    return result_xml, m
