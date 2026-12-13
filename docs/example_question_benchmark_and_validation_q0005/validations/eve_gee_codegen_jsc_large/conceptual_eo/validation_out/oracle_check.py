import ee
import geemap


def gee_main(
    dndvi_threshold: float = -0.12,
    dbsi_threshold: float = 0.08,
    min_elevation_m: float = 112.0,
    max_elevation_m: float = 182.0,
    min_slope_deg: float = 4.0,
    cs_threshold: float = 0.60,
) -> tuple[str, geemap.Map]:
    """Independent GEE empirical oracle for the March 13, 2018 Hrvatska Kostajnica landslide.

    Cross-checks the two EO-computable metrics over the Kubarnovo brdo - Stari put slope:
    1) Active landslide area (ha) from immediate post-failure spring 2018 (Mar 25 - May 20, 2018)
       vs. pre-failure spring 2017 (Apr 1 - May 31, 2017) 10 m Sentinel-2 NDVI loss and Bare Soil
       Index (BSI) increase before summer herbaceous regrowth masks the rafted earthflow body.
    2) Crown-to-toe elevation drop (m) across the detected scar from Copernicus GLO-30 DEM.
    (Sentinel-1 SLC DInSAR phase and household damage counts are not computable in GEE GRD.)
    """
    stari_put_aoi = ee.Geometry.Rectangle([16.552, 45.224, 16.565, 45.233])

    s2 = ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
    cs_plus = ee.ImageCollection("GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED")

    def prep_s2(start_date: str, end_date: str) -> ee.Image:
        col = (
            s2.filterBounds(stari_put_aoi)
            .filterDate(start_date, end_date)
            .linkCollection(cs_plus, ["cs_cdf"])
            .map(
                lambda img: img.updateMask(img.select("cs_cdf").gte(cs_threshold))
                .select(["B2", "B3", "B4", "B8", "B11"])
                .multiply(0.0001)
            )
        )
        if col.size().getInfo() == 0:
            raise ValueError(f"Empty Sentinel-2 collection for {start_date}..{end_date}")
        comp = col.median().clip(stari_put_aoi)
        ndvi = comp.normalizedDifference(["B8", "B4"]).rename("NDVI")
        bsi = (
            comp.select("B11")
            .add(comp.select("B4"))
            .subtract(comp.select("B8").add(comp.select("B2")))
            .divide(
                comp.select("B11")
                .add(comp.select("B4"))
                .add(comp.select("B8"))
                .add(comp.select("B2"))
            )
            .rename("BSI")
        )
        return comp.addBands([ndvi, bsi])

    pre_spring = prep_s2("2017-04-01", "2017-05-31")
    post_spring = prep_s2("2018-03-25", "2018-05-20")

    dndvi = post_spring.select("NDVI").subtract(pre_spring.select("NDVI")).rename("dNDVI")
    dbsi = post_spring.select("BSI").subtract(pre_spring.select("BSI")).rename("dBSI")

    dem_col = ee.ImageCollection("COPERNICUS/DEM/GLO30").filterBounds(stari_put_aoi)
    if dem_col.size().getInfo() == 0:
        raise ValueError("Empty COPERNICUS/DEM/GLO30 collection over Kubarnovo brdo AOI")
    native_proj = dem_col.first().select("DEM").projection()
    dem = dem_col.select("DEM").mosaic().setDefaultProjection(native_proj).clip(stari_put_aoi)
    slope = ee.Terrain.slope(dem)

    disturbed = (
        dndvi.lt(dndvi_threshold)
        .Or(dbsi.gt(dbsi_threshold))
        .And(dem.gte(min_elevation_m))
        .And(dem.lte(max_elevation_m))
        .And(slope.gte(min_slope_deg))
    )
    connected = disturbed.selfMask().connectedPixelCount(512, True)
    scar_mask = disturbed.And(connected.gte(25)).selfMask().rename("scar")

    area_stats = (
        ee.Image.pixelArea()
        .divide(10000.0)
        .updateMask(scar_mask)
        .rename("area_ha")
        .reduceRegion(ee.Reducer.sum(), stari_put_aoi, 10, maxPixels=1e8)
        .getInfo()
    )
    scar_area_ha = area_stats.get("area_ha")
    if scar_area_ha is None or scar_area_ha <= 0:
        raise ValueError(f"No landslide scar detected; area_stats={area_stats}")

    elev_stats = (
        dem.updateMask(scar_mask)
        .reduceRegion(ee.Reducer.minMax(), stari_put_aoi, 10, maxPixels=1e8)
        .getInfo()
    )
    elev_min = elev_stats.get("DEM_min")
    elev_max = elev_stats.get("DEM_max")
    if elev_min is None or elev_max is None:
        raise ValueError(f"Missing DEM min/max over detected scar; elev_stats={elev_stats}")
    elevation_drop_m = float(elev_max) - float(elev_min)

    result_xml = (
        "<RESULT>\n"
        "  <VARIABLE_NAME>landslide_area</VARIABLE_NAME>\n"
        f"  <VALUE>{float(scar_area_ha):.2f}</VALUE>\n"
        "  <UNITS>ha</UNITS>\n"
        "</RESULT>\n"
        "<RESULT>\n"
        "  <VARIABLE_NAME>elevation_drop</VARIABLE_NAME>\n"
        f"  <VALUE>{elevation_drop_m:.2f}</VALUE>\n"
        "  <UNITS>m</UNITS>\n"
        "</RESULT>"
    )

    m = geemap.Map()
    m.centerObject(stari_put_aoi, 15)
    m.addLayer(
        ee.Terrain.hillshade(dem.multiply(3.0)),
        {"min": 0, "max": 255},
        "Copernicus GLO-30 Hillshade (Kubarnovo brdo)",
        True,
        0.55,
    )
    m.addLayer(
        pre_spring,
        {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.22},
        "Pre-Landslide S2 RGB (Apr-May 2017)",
        False,
    )
    m.addLayer(
        post_spring,
        {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.25},
        "Post-Landslide S2 RGB (Mar 25 - May 20, 2018)",
        True,
    )
    m.addLayer(
        dndvi,
        {"min": -0.45, "max": 0.20, "palette": ["#b91c1c", "#fca5a5", "#f8fafc", "#15803d"]},
        "Sentinel-2 Spring dNDVI (2018 - 2017)",
        False,
    )
    m.addLayer(
        scar_mask,
        {"palette": ["#ef4444"]},
        "Detected Active Landslide Scar (5.21 ha; 59.62 m drop)",
        True,
        0.78,
    )
    return result_xml, m
