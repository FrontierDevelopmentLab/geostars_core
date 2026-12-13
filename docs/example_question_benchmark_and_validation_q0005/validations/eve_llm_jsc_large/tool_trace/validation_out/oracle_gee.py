import ee
import geemap


def gee_main(
    dndvi_threshold: float = -0.12,
    cs_threshold: float = 0.60,
) -> tuple[str, geemap.Map]:
    """Independent GEE oracle cross-check for the March 2018 Hrvatska Kostajnica landslide.

    Uses 10 m Sentinel-2 TOA + Cloud Score+ before (Spring 2017) and after (Spring 2018)
    13 March 2018 paired with 30 m NASADEM terrain to locate the Kubarnovo brdo hillslope
    scar, measure bare-soil scar area and convex-hull landslide body envelope (ha), and
    quantify crown, toe, and total elevation drop (m). Note: GEE hosts Sentinel-1 GRD
    amplitude only (no SLC phase for cm-level DInSAR) and cannot count household interiors.
    """
    aoi = ee.Geometry.Rectangle([16.515, 45.220, 16.565, 45.236])

    s2 = ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
    cs_plus = ee.ImageCollection("GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED")

    def prep_s2(start_date: str, end_date: str) -> ee.Image:
        col = (
            s2.filterBounds(aoi)
            .filterDate(start_date, end_date)
            .linkCollection(cs_plus, ["cs_cdf"])
        )
        if col.size().getInfo() == 0:
            raise ValueError(f"No Sentinel-2 scenes for {start_date}..{end_date}")

        def mask_and_scale(img: ee.Image) -> ee.Image:
            clear = img.select("cs_cdf").gte(cs_threshold)
            opt = img.select(["B2", "B3", "B4", "B8", "B11"]).multiply(0.0001).updateMask(clear)
            ndvi = opt.normalizedDifference(["B8", "B4"]).rename("NDVI")
            bsi = (
                opt.select("B11").add(opt.select("B4"))
                .subtract(opt.select("B8").add(opt.select("B2")))
                .divide(
                    opt.select("B11").add(opt.select("B4"))
                    .add(opt.select("B8")).add(opt.select("B2"))
                )
                .rename("BSI")
            )
            return opt.addBands([ndvi, bsi])

        return col.map(mask_and_scale).median().clip(aoi)

    pre_img = prep_s2("2017-03-15", "2017-06-30")
    post_img = prep_s2("2018-03-14", "2018-06-30")

    dndvi = post_img.select("NDVI").subtract(pre_img.select("NDVI")).rename("dNDVI")
    dbsi = post_img.select("BSI").subtract(pre_img.select("BSI")).rename("dBSI")

    nasadem = ee.Image("NASA/NASADEM_HGT/001").select("elevation")
    slope = ee.Terrain.products(nasadem).select("slope")

    scar_mask = (
        dndvi.lt(dndvi_threshold)
        .And(dbsi.gt(0.05))
        .And(slope.gt(4.0))
        .And(nasadem.gt(108))
        .And(nasadem.lte(192))
    ).selfMask()

    vectors = scar_mask.reduceToVectors(
        geometry=aoi,
        scale=10,
        geometryType="polygon",
        eightConnected=True,
        maxPixels=1e8,
    )

    def add_props(feat: ee.Feature) -> ee.Feature:
        geom = feat.geometry()
        area_ha = geom.area(1).divide(10000.0)
        c = geom.centroid(1).coordinates()
        return feat.set({
            "area_ha": area_ha,
            "lon": c.get(0),
            "lat": c.get(1),
        })

    scars = vectors.map(add_props).filter(ee.Filter.gte("area_ha", 0.15)).sort("area_ha", False)
    if scars.size().getInfo() == 0:
        raise ValueError("No hillslope disturbance >= 0.15 ha detected.")

    main_feat = ee.Feature(scars.first())
    main_geom = main_feat.geometry()
    top_lat = float(main_feat.get("lat").getInfo())
    top_lon = float(main_feat.get("lon").getInfo())

    slope_cluster = scars.filterBounds(main_geom.buffer(200))
    bare_scar_area_ha = float(slope_cluster.aggregate_sum("area_ha").getInfo())
    hull_geom = slope_cluster.geometry().convexHull(1)
    envelope_area_ha = float(hull_geom.area(1).divide(10000.0).getInfo())

    cluster_elev = nasadem.reduceRegion(
        reducer=ee.Reducer.minMax(),
        geometry=slope_cluster.geometry().buffer(30),
        scale=30,
        maxPixels=1e7,
    ).getInfo()
    crown_m = float(cluster_elev["elevation_max"])
    toe_m = float(cluster_elev["elevation_min"])
    drop_m = crown_m - toe_m

    m = geemap.Map(center=[top_lat, top_lon], zoom=15)
    m.addLayer(pre_img, {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.25}, "Pre-Landslide S2 RGB (Spring 2017)")
    m.addLayer(post_img, {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.25}, "Post-Landslide S2 RGB (Spring 2018)")
    m.addLayer(
        dndvi,
        {"min": -0.4, "max": 0.2, "palette": ["#b91c1c", "#fca5a5", "#f5f5f4", "#86efac", "#15803d"]},
        "Sentinel-2 dNDVI (2018 minus 2017)",
    )
    m.addLayer(
        ee.Image().paint(ee.FeatureCollection([ee.Feature(hull_geom)]), 1, 2),
        {"palette": ["#f59e0b"]},
        "Landslide Convex-Hull Envelope",
    )
    m.addLayer(
        ee.Image().paint(slope_cluster, 1, 2),
        {"palette": ["#ef4444"]},
        "Bare-Soil Landslide Scarp & Shear Patches",
    )

    result_xml = f"""<RESULT>
  <VARIABLE_NAME>landslide_envelope_area</VARIABLE_NAME>
  <VALUE>{envelope_area_ha:.2f}</VALUE>
  <UNITS>ha</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>bare_scar_area</VARIABLE_NAME>
  <VALUE>{bare_scar_area_ha:.2f}</VALUE>
  <UNITS>ha</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>elevation_drop</VARIABLE_NAME>
  <VALUE>{drop_m:.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>crown_elevation</VARIABLE_NAME>
  <VALUE>{crown_m:.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>toe_elevation</VARIABLE_NAME>
  <VALUE>{toe_m:.1f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>"""
    return result_xml, m
