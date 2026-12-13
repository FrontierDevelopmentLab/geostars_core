import ee
import geemap


def gee_main(
    dndvi_threshold: float = -0.10,
    s1_db_change_threshold: float = 1.5,
    min_slope_deg: float = 4.0,
) -> tuple[str, geemap.Map]:
    """Independent multi-sensor GEE oracle for the 13 March 2018 Hrvatska Kostajnica landslide.

    Combines:
      1. Sentinel-2 10 m spring optical vegetation loss (dNDVI < -0.10, Mar-Jun 2018 vs. 2017)
         capturing the bare-marl head scarp and stripped croplands, fused with Sentinel-1 10 m
         IW GRD VV/VH amplitude change (|dVV| or |dVH| > 1.5 dB across 13 March 2018) capturing
         tilted rotational blocks and demolished buildings along Stari put on SE Kubarnovo brdo.
      2. Copernicus GLO-30 DEM crown-to-toe elevation drop (m) across the impacted hillslope.
    """
    # SE Kubarnovo brdo hillslope & Stari put residential toe (bounded by peak at NW and Kostajnicica stream at E)
    hillslope_aoi = ee.Geometry.Rectangle([16.5555, 45.2252, 16.5615, 45.2300])

    def prep_s2(img: ee.Image) -> ee.Image:
        qa = img.select("QA60")
        cloud_mask = qa.bitwiseAnd(1 << 10).eq(0).And(qa.bitwiseAnd(1 << 11).eq(0))
        scaled = img.select(["B2", "B3", "B4", "B8", "B11"]).divide(10000.0)
        ndvi = scaled.normalizedDifference(["B8", "B4"]).rename("NDVI")
        return scaled.addBands(ndvi).updateMask(cloud_mask)

    s2 = (
        ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
        .filterBounds(hillslope_aoi)
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 35))
    )
    pre_s2 = s2.filterDate("2017-03-15", "2017-06-30").map(prep_s2).median().clip(hillslope_aoi)
    post_s2 = s2.filterDate("2018-03-15", "2018-06-30").map(prep_s2).median().clip(hillslope_aoi)
    dndvi = post_s2.select("NDVI").subtract(pre_s2.select("NDVI")).rename("dNDVI")

    # Sentinel-1 IW GRD VV & VH backscatter change (pre: Autumn 2017 before snowpack vs post: Apr-Jun 2018 snow-free)
    s1 = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(hillslope_aoi)
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VH"))
        .select(["VV", "VH"])
    )
    pre_s1 = s1.filterDate("2017-04-01", "2017-06-30").median().clip(hillslope_aoi)
    post_s1 = s1.filterDate("2018-04-01", "2018-06-30").median().clip(hillslope_aoi)
    dvv_abs = post_s1.select("VV").subtract(pre_s1.select("VV")).abs()
    dvh_abs = post_s1.select("VH").subtract(pre_s1.select("VH")).abs()

    dem = (
        ee.ImageCollection("COPERNICUS/DEM/GLO30")
        .filterBounds(hillslope_aoi)
        .select("DEM")
        .mosaic()
        .setDefaultProjection("EPSG:32633", None, 30)
        .clip(hillslope_aoi)
    )
    slope = ee.Terrain.slope(dem)

    optical_scar = dndvi.lt(dndvi_threshold)
    sar_disturbed = dvv_abs.gt(s1_db_change_threshold).Or(dvh_abs.gt(s1_db_change_threshold))
    combined_raw = optical_scar.Or(sar_disturbed).And(slope.gte(min_slope_deg)).rename("disturbed")

    connected = combined_raw.selfMask().connectedPixelCount(256, True)
    landslide_mask = combined_raw.And(connected.gte(12)).selfMask()

    area_dict = (
        landslide_mask.multiply(ee.Image.pixelArea())
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=hillslope_aoi,
            scale=10,
            maxPixels=1e8,
        )
        .getInfo()
    )
    opt_area_dict = (
        optical_scar.And(slope.gte(min_slope_deg))
        .selfMask()
        .multiply(ee.Image.pixelArea())
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=hillslope_aoi,
            scale=10,
            maxPixels=1e8,
        )
        .getInfo()
    )

    landslide_area_ha = float(area_dict.get("disturbed") or 0.0) / 10000.0
    optical_scar_ha = float(opt_area_dict.get("dNDVI") or 0.0) / 10000.0
    if landslide_area_ha <= 0:
        raise ValueError(f"Zero multi-sensor landslide area: {area_dict}")

    elev_stats = (
        dem.updateMask(landslide_mask)
        .reduceRegion(
            reducer=ee.Reducer.minMax(),
            geometry=hillslope_aoi,
            scale=10,
            maxPixels=1e8,
        )
        .getInfo()
    )
    crown_m = float(elev_stats["DEM_max"])
    toe_m = float(elev_stats["DEM_min"])
    elev_drop_m = crown_m - toe_m

    result_xml = f"""<RESULT>
  <VARIABLE_NAME>landslide_disturbed_area</VARIABLE_NAME>
  <VALUE>{landslide_area_ha:.2f}</VALUE>
  <UNITS>hectares</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>crown_to_toe_elevation_drop</VARIABLE_NAME>
  <VALUE>{elev_drop_m:.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>"""

    m = geemap.Map(center=[45.2275, 16.5588], zoom=16)
    m.addLayer(
        pre_s2,
        {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.25},
        "Pre-Event Sentinel-2 RGB (Spring 2017)",
    )
    m.addLayer(
        post_s2,
        {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.25},
        "Post-Event Sentinel-2 RGB (Spring 2018)",
    )
    m.addLayer(
        dndvi,
        {"min": -0.40, "max": 0.20, "palette": ["#b91c1c", "#f97316", "#fef08a", "#dcfce7", "#15803d"]},
        "Sentinel-2 dNDVI (2018 - 2017)",
    )
    m.addLayer(
        dvv_abs,
        {"min": 0.0, "max": 4.0, "palette": ["#0f172a", "#38bdf8", "#facc15", "#ef4444"]},
        "Sentinel-1 |dVV| Backscatter Change (dB)",
        False,
    )
    m.addLayer(
        landslide_mask,
        {"palette": ["#ef4444"]},
        f"Multi-Sensor Disturbed Landslide Footprint ({landslide_area_ha:.2f} ha; optical core {optical_scar_ha:.2f} ha)",
    )
    return result_xml, m
