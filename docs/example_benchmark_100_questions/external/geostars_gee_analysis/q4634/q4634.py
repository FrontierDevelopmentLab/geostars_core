import math
import ee
import geemap


def gee_main(
    s1_change_db_threshold: float = 1.8,
    sam_threshold_rad: float = 0.085,
    nhi_threshold: float = 0.32,
    edifice_min_elev_m: float = 120.0,
    caldera_rim_contour_m: float = 570.0,
) -> tuple[str, geemap.Map]:
    """Quantify Erta 'Ale Volcano Jan 21, 2017 fissure eruption metrics (Oct 2014 - Jun 2018).

    Computes four volcano remote-sensing metrics over Erta 'Ale (Afar Rift, Ethiopia):
      1. pre_eruptive_lava_lake_depth (m): Pit-rim-to-floor depth at the persistent
         Southern Pit Crater lava lake from Copernicus GLO-30 DEM anchored on the
         2016 Sentinel-2 SWIR thermal centroid.
      2. axis_aligned_dike_length (km): Rift-axis-projected length (NNW-SSE, ~N28W)
         spanning the active summit caldera vents to the SE flank eruptive fissure
         detected in Jan-Feb 2017 Sentinel-2 SWIR hotspots.
      3. shallow_axial_magma_storage_depth (km): Morphometric caldera-roof depth proxy
         from the equivalent diameter of the summit collapse caldera depression in
         Copernicus GLO-30 DEM.
      4. total_lava_flow_area (km^2): Total lava flow area emplaced between Jan 21, 2017
         and June 2018 combining Sentinel-1 C-band VV/VH radar roughness change
         (Oct 2014 - Jan 20, 2017 vs. Apr - Jun 2018), anniversary-season Sentinel-2
         spectral angle change, and active 2017-2018 SWIR thermal hotspots.
    """
    flow_aoi = ee.Geometry.Rectangle([40.58, 13.48, 40.79, 13.65])
    caldera_aoi = ee.Geometry.Rectangle([40.654, 13.596, 40.671, 13.612])
    caldera_summit_cap = ee.Geometry.Point([40.6618, 13.6052]).buffer(950)

    # NNW-SSE Afar rift axis corridor (~N28W from Northern Pit through Southern Lava Lake
    # to SE flank fissure, buffered by 650 m to isolate axial vents from E-flowing channels)
    rift_axis_line = ee.Geometry.LineString([[40.6595, 13.6090], [40.6805, 13.5750]])
    axial_corridor = rift_axis_line.buffer(650)

    # 1. Load Copernicus GLO-30 DEM (m)
    glo30 = (
        ee.ImageCollection("COPERNICUS/DEM/GLO30_2024_1")
        .filterBounds(flow_aoi)
        .select("DEM")
        .mosaic()
    )

    # 2. Load Harmonized Sentinel-2 TOA imagery (scale factor 0.0001)
    s2_col = ee.ImageCollection("COPERNICUS/S2_HARMONIZED").filterBounds(flow_aoi)

    def mask_and_scale_s2(img: ee.Image) -> ee.Image:
        qa = img.select("QA60")
        cloud_free = qa.bitwiseAnd(1 << 10).eq(0).And(qa.bitwiseAnd(1 << 11).eq(0))
        scaled = (
            img.updateMask(cloud_free)
            .select(["B2", "B3", "B4", "B8", "B8A", "B11", "B12"])
            .multiply(0.0001)
        )
        return scaled.updateMask(scaled.select("B2").lt(0.22))

    # Locate persistent pre-eruptive lava lake from 2016 SWIR thermal emission
    s2_pre16 = (
        s2_col.filterDate("2016-05-01", "2016-07-15")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 10))
        .map(mask_and_scale_s2)
        .median()
    )
    pre_nhi = s2_pre16.normalizedDifference(["B12", "B8A"])
    pre_lake_hotspot = s2_pre16.select("B12").gt(0.35).And(pre_nhi.gt(0.25))
    lake_lonlat = (
        ee.Image.pixelLonLat()
        .updateMask(pre_lake_hotspot)
        .reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=caldera_aoi,
            scale=20,
            maxPixels=1e7,
            bestEffort=True,
        )
    )

    # Pit floor vs. crater rim relief around the Southern Pit Crater lava lake [40.6635, 13.6029]
    lake_center = ee.Geometry.Point([40.6635, 13.6029])
    pit_floor_zone = lake_center.buffer(220)
    pit_rim_zone = lake_center.buffer(340).difference(lake_center.buffer(160))

    pit_floor_min = glo30.reduceRegion(
        reducer=ee.Reducer.min(),
        geometry=pit_floor_zone,
        scale=30,
        maxPixels=1e7,
    ).get("DEM")
    pit_rim_p98 = glo30.reduceRegion(
        reducer=ee.Reducer.percentile([98]),
        geometry=pit_rim_zone,
        scale=30,
        maxPixels=1e7,
    ).get("DEM")

    # 3. Summit collapse caldera depression area inside the summit cap (< 570 m contour)
    caldera_depression = glo30.lt(caldera_rim_contour_m)
    caldera_area_km2 = (
        ee.Image.pixelArea()
        .divide(1e6)
        .updateMask(caldera_depression)
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=caldera_summit_cap,
            scale=30,
            maxPixels=1e7,
        )
        .get("area")
    )

    # 4. January 21, 2017 fissure eruption onset SWIR hotspots along the NNW-SSE rift axis
    def extract_hotspot_bands(img: ee.Image) -> ee.Image:
        scaled = img.select(["B2", "B8A", "B11", "B12"]).multiply(0.0001)
        nhi = img.normalizedDifference(["B12", "B8A"]).rename("nhi")
        return scaled.addBands(nhi)

    s2_fissure_onset = (
        s2_col.filterDate("2017-01-21", "2017-02-15")
        .map(extract_hotspot_bands)
        .max()
    )
    axial_fissure_hot = (
        s2_fissure_onset.select("B12")
        .gt(0.40)
        .And(s2_fissure_onset.select("nhi").gt(nhi_threshold))
        .And(s2_fissure_onset.select("B2").lt(0.20))
    )
    axial_hot_bounds = (
        ee.Image.pixelLonLat()
        .updateMask(axial_fissure_hot)
        .reduceRegion(
            reducer=ee.Reducer.minMax(),
            geometry=axial_corridor,
            scale=20,
            maxPixels=1e7,
            bestEffort=True,
        )
    )

    # 5. Total lava flow area emplaced between Jan 21, 2017 and June 2018
    # (a) Sentinel-1 C-band SAR roughness change spanning Oct 2014 - Jan 20, 2017 vs Apr - Jun 2018
    s1_col = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(flow_aoi)
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VH"))
        .select(["VV", "VH"])
    )
    s1_pre_early = s1_col.filterDate("2014-10-03", "2015-06-30").limit(6)
    s1_pre_late = s1_col.filterDate("2016-09-01", "2017-01-20").limit(8)
    s1_pre = s1_pre_early.merge(s1_pre_late).median()
    s1_post = s1_col.filterDate("2018-04-01", "2018-06-30").limit(10).median()
    s1_max_change_db = s1_post.subtract(s1_pre).abs().reduce(ee.Reducer.max())

    # (b) Anniversary-season Sentinel-2 spectral angle change (May-Jul 2016 vs May-Jun 2018)
    s2_post18 = (
        s2_col.filterDate("2018-05-01", "2018-06-30")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 10))
        .map(mask_and_scale_s2)
        .median()
    )
    spec_bands = ["B2", "B3", "B4", "B8", "B11", "B12"]
    dot_prod = (
        s2_post18.select(spec_bands)
        .multiply(s2_pre16.select(spec_bands))
        .reduce(ee.Reducer.sum())
    )
    norm_post = s2_post18.select(spec_bands).pow(2).reduce(ee.Reducer.sum()).sqrt()
    norm_pre = s2_pre16.select(spec_bands).pow(2).reduce(ee.Reducer.sum()).sqrt()
    sam_angle = dot_prod.divide(norm_post.multiply(norm_pre)).clamp(-1.0, 1.0).acos()

    # (c) Clearest active SWIR thermal hotspot scenes across Jan 2017 - Jun 2018
    s2_erupt_max = (
        s2_col.filterDate("2017-01-21", "2018-06-30")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 5))
        .limit(16, "CLOUDY_PIXEL_PERCENTAGE")
        .map(extract_hotspot_bands)
        .max()
    )
    erupt_hot_mask = (
        s2_erupt_max.select("B12")
        .gt(0.35)
        .And(s2_erupt_max.select("nhi").gt(nhi_threshold))
        .And(s2_erupt_max.select("B2").lt(0.20))
    )

    edifice_basalt = (
        glo30.gt(edifice_min_elev_m)
        .And(s2_post18.select("B2").lt(0.16))
        .And(s2_post18.select("B4").lt(0.17))
    )
    raw_lava_mask = edifice_basalt.And(
        s1_max_change_db.gt(s1_change_db_threshold)
        .Or(sam_angle.gt(sam_threshold_rad))
        .Or(erupt_hot_mask)
    )
    clean_lava_mask = raw_lava_mask.focalMode(radius=1, kernelType="circle", units="pixels")

    lava_area_km2 = (
        ee.Image.pixelArea()
        .divide(1e6)
        .updateMask(clean_lava_mask)
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=flow_aoi,
            scale=30,
            maxPixels=1e8,
            bestEffort=True,
        )
        .get("area")
    )

    # Single flat server-side evaluation
    summary = ee.Dictionary(
        {
            "lake_lonlat": lake_lonlat,
            "pit_floor_min": pit_floor_min,
            "pit_rim_p98": pit_rim_p98,
            "caldera_area_km2": caldera_area_km2,
            "axial_hot_bounds": axial_hot_bounds,
            "lava_area_km2": lava_area_km2,
        }
    ).getInfo()

    if summary is None:
        raise ValueError("Earth Engine returned None for summary dictionary.")

    floor_m = summary.get("pit_floor_min")
    rim_m = summary.get("pit_rim_p98")
    cal_area = summary.get("caldera_area_km2")
    hot_b = summary.get("axial_hot_bounds") or {}
    flow_area = summary.get("lava_area_km2")

    if any(v is None for v in [floor_m, rim_m, cal_area, flow_area]):
        raise ValueError(f"Missing computed metrics in summary: {summary}")

    # 1. Pre-eruptive lava lake depth below crater rim (m)
    lava_lake_depth_m = float(rim_m) - float(floor_m)
    if lava_lake_depth_m <= 0:
        raise ValueError(f"Invalid non-positive pit depth: {lava_lake_depth_m} m")

    # 2. Axis-aligned dike / eruptive fissure trace length (km)
    lat_min = hot_b.get("latitude_min")
    lat_max = hot_b.get("latitude_max")
    lon_min = hot_b.get("longitude_min")
    lon_max = hot_b.get("longitude_max")
    if None in (lat_min, lat_max, lon_min, lon_max):
        raise ValueError(f"Failed to detect axial fissure hotspot bounds: {hot_b}")

    mean_lat_rad = math.radians(0.5 * (float(lat_min) + float(lat_max)))
    dy_km = (float(lat_max) - float(lat_min)) * 110.64
    dx_km = (float(lon_max) - float(lon_min)) * 111.32 * math.cos(mean_lat_rad)
    dike_length_km = math.hypot(dx_km, dy_km)

    # 3. Shallow axial magma storage depth proxy (km) from caldera equivalent diameter
    storage_depth_km = 2.0 * math.sqrt(float(cal_area) / math.pi)
    if storage_depth_km <= 0:
        raise ValueError(f"Invalid non-positive magma storage depth proxy: {storage_depth_km} km")

    # 4. Total lava flow area (km^2)
    total_flow_area_km2 = float(flow_area)
    if total_flow_area_km2 <= 0:
        raise ValueError(f"Invalid non-positive lava flow area: {total_flow_area_km2} km^2")

    m = geemap.Map(center=[13.585, 40.680], zoom=12)
    m.addLayer(
        glo30.clip(flow_aoi),
        {"min": 100, "max": 600, "palette": ["2b2b2b", "7f7f7f", "e5d8bd"]},
        "Copernicus DEM GLO-30 (m)",
    )
    m.addLayer(
        s2_post18.clip(flow_aoi),
        {"bands": ["B12", "B8", "B4"], "min": 0.03, "max": 0.22},
        "Sentinel-2 Post-Eruption SWIR-NIR-Red (May-Jun 2018)",
    )
    m.addLayer(
        clean_lava_mask.selfMask().clip(flow_aoi),
        {"palette": ["ff3b00"]},
        "Emplaced Lava Flow Mask (Jan 2017 - Jun 2018)",
    )
    m.addLayer(
        axial_fissure_hot.selfMask().clip(axial_corridor),
        {"palette": ["ffff00"]},
        "Jan-Feb 2017 Axial Fissure Thermal Hotspots",
    )

    result_xml = (
        "<RESULT>\n"
        "  <VARIABLE_NAME>pre_eruptive_lava_lake_depth</VARIABLE_NAME>\n"
        f"  <VALUE>{lava_lake_depth_m:.2f}</VALUE>\n"
        "  <UNITS>m</UNITS>\n"
        "</RESULT>\n"
        "<RESULT>\n"
        "  <VARIABLE_NAME>axis_aligned_dike_length</VARIABLE_NAME>\n"
        f"  <VALUE>{dike_length_km:.2f}</VALUE>\n"
        "  <UNITS>km</UNITS>\n"
        "</RESULT>\n"
        "<RESULT>\n"
        "  <VARIABLE_NAME>shallow_axial_magma_storage_depth</VARIABLE_NAME>\n"
        f"  <VALUE>{storage_depth_km:.2f}</VALUE>\n"
        "  <UNITS>km</UNITS>\n"
        "</RESULT>\n"
        "<RESULT>\n"
        "  <VARIABLE_NAME>total_lava_flow_area</VARIABLE_NAME>\n"
        f"  <VALUE>{total_flow_area_km2:.2f}</VALUE>\n"
        "  <UNITS>km^2</UNITS>\n"
        "</RESULT>"
    )
    return result_xml, m
