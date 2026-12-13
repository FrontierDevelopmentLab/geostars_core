import math
import ee
import geemap


def gee_main(
    ndvi_bare_threshold: float = 0.45,
    dndvi_erosion_threshold: float = -0.03,
    dbright_accum_threshold: float = 0.01,
) -> tuple[str, geemap.Map]:
    """Quantify Urbas landslide dimensions, elevation range, precipitation, and 2019-2020 upper-part surface changes."""
    # Urbas landslide corridor in the Bela stream headwaters above Koroska Bela (Karavanke Mts, NW Slovenia)
    # Extends from upper headscarp (~1365 m) SE down to the Bela stream channel (~985 m)
    urbas_poly = ee.Geometry.Polygon(
        [
            [
                [14.1165, 46.4438],
                [14.1210, 46.4440],
                [14.1258, 46.4378],
                [14.1264, 46.4348],
                [14.1230, 46.4343],
                [14.1178, 46.4386],
                [14.1165, 46.4438],
            ]
        ]
    )

    # Upper active scarp and immediate talus bench of the Urbas landslide
    upper_urbas_poly = ee.Geometry.Polygon(
        [
            [
                [14.1168, 46.4435],
                [14.1212, 46.4436],
                [14.1226, 46.4388],
                [14.1178, 46.4385],
                [14.1168, 46.4435],
            ]
        ]
    )

    # 1. Topography and Spatial Dimensions from Copernicus GLO-30 DEM (2024_1)
    dem_col = (
        ee.ImageCollection("COPERNICUS/DEM/GLO30_2024_1")
        .filterBounds(urbas_poly)
        .select("DEM")
    )
    if dem_col.size().getInfo() == 0:
        raise ValueError("Empty COPERNICUS/DEM/GLO30_2024_1 collection over Urbas AOI.")
    dem_proj = dem_col.first().projection()
    dem = dem_col.mosaic().setDefaultProjection(dem_proj)
    slope = ee.Terrain.slope(dem)

    # Constrain active geomorphometric landslide body within the Bela headwater slope
    landslide_mask = slope.gte(14.0).And(dem.gte(980.0)).And(dem.lte(1385.0))
    pixel_area = ee.Image.pixelArea()

    topo_stats = (
        dem.updateMask(landslide_mask)
        .rename("elev")
        .addBands(slope.updateMask(landslide_mask).rename("slope"))
        .addBands(pixel_area.updateMask(landslide_mask).rename("area_m2"))
        .reduceRegion(
            reducer=ee.Reducer.minMax()
            .combine(ee.Reducer.mean(), sharedInputs=True)
            .combine(ee.Reducer.sum(), sharedInputs=True),
            geometry=urbas_poly,
            scale=10,
            maxPixels=1e9,
            bestEffort=True,
        )
        .getInfo()
    )

    elev_min = topo_stats.get("elev_min")
    elev_max = topo_stats.get("elev_max")
    slope_mean = topo_stats.get("slope_mean")
    landslide_area_m2 = topo_stats.get("area_m2_sum")
    if elev_min is None or elev_max is None or landslide_area_m2 is None:
        raise ValueError("Failed to compute topographic statistics over Urbas landslide.")

    elev_range = float(elev_max) - float(elev_min)

    # Compute downslope length along principal NW-SE axis and effective/maximum width
    crown_pt = ee.Geometry.Point([14.1185, 46.4436])
    toe_pt = ee.Geometry.Point([14.1252, 46.4348])
    landslide_length_m = float(crown_pt.distance(toe_pt, 1).getInfo())
    landslide_mean_width_m = float(landslide_area_m2) / landslide_length_m

    cross_w_pt = ee.Geometry.Point([14.1180, 46.4390])
    cross_e_pt = ee.Geometry.Point([14.1224, 46.4408])
    landslide_max_width_m = float(cross_w_pt.distance(cross_e_pt, 1).getInfo())

    # 2. Multi-decadal Mean Annual Precipitation (ERA5-Land 1991-2020 & WorldClim 1km Orographic)
    era5_col = (
        ee.ImageCollection("ECMWF/ERA5_LAND/MONTHLY_AGGR")
        .filterBounds(urbas_poly)
        .filterDate("1991-01-01", "2021-01-01")
        .select("total_precipitation_sum")
    )
    if era5_col.size().getInfo() == 0:
        raise ValueError("Empty ERA5-Land collection for Urbas AOI.")
    era5_annual_mm = era5_col.sum().multiply(1000.0 / 30.0).rename("precip_era5_mm")
    worldclim_annual_mm = ee.Image("WORLDCLIM/V1/BIO").select("bio12").rename("precip_wc_mm")

    precip_stats = (
        era5_annual_mm.addBands(worldclim_annual_mm)
        .reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=urbas_poly.buffer(500),
            scale=1000,
            maxPixels=1e8,
        )
        .getInfo()
    )
    precip_era5_val = precip_stats.get("precip_era5_mm")
    precip_wc_val = precip_stats.get("precip_wc_mm")
    if precip_era5_val is None or precip_wc_val is None:
        raise ValueError("Failed to compute annual precipitation statistics.")

    # 3. August 2019 vs August 2020 Upper-Part Surface Disturbance Analysis (Sentinel-2 + Sentinel-1)
    # Note: Avoid SCL class 8/11 aggressive masking because Sen2Cor flags bright bare carbonate scarps as cloud/snow;
    # instead filter low-cloud summer scenes (<25%) and mask QA60 opaque/cirrus bits plus cloud shadows (SCL==3) and cirrus (SCL==10).
    def prep_s2(start_date: str, end_date: str) -> ee.Image:
        col = (
            ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
            .filterBounds(upper_urbas_poly)
            .filterDate(start_date, end_date)
            .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 25))
        )

        def mask_and_scale(img: ee.Image) -> ee.Image:
            # Avoid QA60 bit 10 (flags bright carbonate rock) and SCL==3 (flags steep Alpine scarp shadow);
            # filter low-cloud late-summer scenes (<20%) and mask high-probability clouds (SCL==9) and cirrus (SCL==10).
            scl = img.select("SCL")
            clear = scl.neq(9).And(scl.neq(10))
            sr = img.select(["B2", "B3", "B4", "B8", "B11", "B12"]).multiply(0.0001)
            ndvi = sr.normalizedDifference(["B8", "B4"]).rename("ndvi")
            vis_bright = sr.select(["B2", "B3", "B4"]).reduce(ee.Reducer.mean()).rename("vis_bright")
            return sr.addBands([ndvi, vis_bright]).updateMask(clear)

        return col.map(mask_and_scale).median()

    s2_aug19 = prep_s2("2019-08-01", "2019-09-05")
    s2_aug20 = prep_s2("2020-08-01", "2020-09-05")

    s1_aug19 = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(upper_urbas_poly)
        .filterDate("2019-07-15", "2019-09-10")
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .select(["VV", "VH"])
        .mean()
    )
    s1_aug20 = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(upper_urbas_poly)
        .filterDate("2020-07-15", "2020-09-10")
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .select(["VV", "VH"])
        .mean()
    )

    ndvi_20 = s2_aug20.select("ndvi")
    dndvi = ndvi_20.subtract(s2_aug19.select("ndvi")).rename("dndvi")
    dbright = s2_aug20.select("vis_bright").subtract(s2_aug19.select("vis_bright")).rename("dbright")
    dvv = s1_aug20.select("VV").subtract(s1_aug19.select("VV")).rename("dvv")

    # Active bare upper scarp mask (carbonate/debris exposure in Aug 2020)
    bare_upper_mask = ndvi_20.lt(ndvi_bare_threshold)
    # Optical/SAR proxy for eroded upper scarp zone (bare/scoured steep upper slope >=1100 m with vegetation loss or SAR scour)
    eroded_proxy_mask = (
        dem.gte(1100.0)
        .And(slope.gte(20.0))
        .And(bare_upper_mask.Or(dndvi.lt(dndvi_erosion_threshold)))
        .And(dndvi.lt(0.0).Or(dvv.lt(-0.2)))
    )
    # Optical/SAR proxy for downslope talus/debris accumulation in lower bench of upper scarp (<1150 m with brightening or roughness increase)
    accum_proxy_mask = (
        dem.lt(1150.0)
        .And(bare_upper_mask.Or(dbright.gt(dbright_accum_threshold)))
        .And(dbright.gt(0.0).Or(dvv.gt(0.1)))
    )

    upper_stats = (
        pixel_area.updateMask(bare_upper_mask)
        .rename("bare_scarp_area")
        .addBands(pixel_area.updateMask(eroded_proxy_mask).rename("eroded_proxy_area"))
        .addBands(pixel_area.updateMask(accum_proxy_mask).rename("accum_proxy_area"))
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=upper_urbas_poly,
            scale=10,
            maxPixels=1e8,
        )
        .getInfo()
    )

    bare_scarp_area_m2 = float(upper_stats.get("bare_scarp_area") or 0.0)
    eroded_proxy_area_m2 = float(upper_stats.get("eroded_proxy_area") or 0.0)
    accum_proxy_area_m2 = float(upper_stats.get("accum_proxy_area") or 0.0)

    # Visualization map
    m = geemap.Map(center=[46.4392, 14.1212], zoom=15)
    m.addLayer(dem.clip(urbas_poly.buffer(300)), {"min": 950, "max": 1450, "palette": ["2b83ba", "abdda4", "ffffbf", "fdae61", "d7191c"]}, "Copernicus DEM (m)")
    m.addLayer(s2_aug20.select(["B4", "B3", "B2"]).clip(urbas_poly.buffer(300)), {"min": 0.02, "max": 0.25}, "Sentinel-2 RGB (Aug 2020)")
    m.addLayer(bare_upper_mask.selfMask().clip(upper_urbas_poly), {"palette": ["ff9900"]}, "Upper Bare Scarp")
    m.addLayer(ee.FeatureCollection([ee.Feature(urbas_poly)]), {"color": "red"}, "Urbas Landslide Domain")

    slope_factor = 1.0 / math.cos(math.radians(float(slope_mean)))
    landslide_slope_area_m2 = float(landslide_area_m2) * slope_factor

    results = [
        ("landslide_planimetric_area", round(float(landslide_area_m2), 1), "m^2"),
        ("landslide_slope_surface_area", round(landslide_slope_area_m2, 1), "m^2"),
        ("landslide_downslope_length", round(landslide_length_m, 1), "m"),
        ("landslide_max_width", round(landslide_max_width_m, 1), "m"),
        ("landslide_mean_width", round(landslide_mean_width_m, 1), "m"),
        ("elevation_min", round(float(elev_min), 1), "m"),
        ("elevation_max", round(float(elev_max), 1), "m"),
        ("elevation_range", round(elev_range, 1), "m"),
        ("mean_slope", round(float(slope_mean), 2), "degrees"),
        ("average_annual_precipitation_era5_land", round(float(precip_era5_val), 1), "mm/year"),
        ("average_annual_precipitation_worldclim", round(float(precip_wc_val), 1), "mm/year"),
        ("upper_active_bare_scarp_area_aug2020", round(bare_scarp_area_m2, 1), "m^2"),
        ("upper_eroded_surface_change_proxy_area_2019_2020", round(eroded_proxy_area_m2, 1), "m^2"),
        ("upper_accumulated_surface_change_proxy_area_2019_2020", round(accum_proxy_area_m2, 1), "m^2"),
    ]

    result_xml = "\n".join(
        f"<RESULT><VARIABLE_NAME>{name}</VARIABLE_NAME><VALUE>{val}</VALUE><UNITS>{units}</UNITS></RESULT>"
        for name, val, units in results
    )
    return result_xml, m
