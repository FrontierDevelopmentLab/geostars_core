import ee
import geemap


def gee_main(
    elev_10yr_max_m: float = 4.5,
    elev_75yr_max_m: float = 9.0,
    s1_shift_min_db: float = 0.8,
) -> tuple[str, geemap.Map]:
    """Assess observable coastal subsidence susceptibility, SAR stability (Mar 2018 - Oct 2021), and exposed land/buildings in Lagos."""
    # 1. Lagos State boundary from FAO GAUL Level-1
    gaul1 = ee.FeatureCollection("FAO/GAUL_SIMPLIFIED_500m/2025/level1")
    lagos_geom = gaul1.filterBounds(ee.Geometry.Point([3.40, 6.52])).geometry()

    # 2. Sentinel-1 C-band IW GRD SAR stack (March 2018 to October 2021)
    s1_col = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(lagos_geom)
        .filterDate("2018-03-01", "2021-11-01")
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VH"))
    )

    def mask_s1_edge(img: ee.Image) -> ee.Image:
        vv = img.select("VV")
        return img.select(["VV", "VH"]).updateMask(vv.gt(-25.0))

    s1_early = s1_col.filterDate("2018-03-01", "2018-09-01").map(mask_s1_edge).median()
    s1_late = s1_col.filterDate("2021-05-01", "2021-11-01").map(mask_s1_edge).median()
    s1_vv_abs_diff = s1_late.select("VV").subtract(s1_early.select("VV")).abs().rename("vv_abs_diff")

    # 3. 2021 Open Buildings Temporal V1 building inventory & heights
    obt_col = (
        ee.ImageCollection("GOOGLE/Research/open-buildings-temporal/v1")
        .filterBounds(lagos_geom)
        .filterDate("2021-01-01", "2022-01-01")
    )
    obt_2021 = obt_col.select(["building_fractional_count", "building_presence", "building_height"]).mean()
    bldg_h_m = obt_2021.select("building_height").unmask(0)

    # 4. SRTM 30m elevation corrected for urban rooftop DSM bias, JRC GSW, and 2021 WorldCover
    srtm = ee.Image("USGS/SRTMGL1_003").select("elevation")
    slope_deg = ee.Terrain.slope(srtm)
    bare_elev_m = srtm.subtract(bldg_h_m.multiply(0.6)).max(0.0)

    gsw = ee.Image("JRC/GSW1_4/GlobalSurfaceWater")
    occ = gsw.select("occurrence").unmask(0)
    max_ext = gsw.select("max_extent").unmask(0)

    wc_2021 = ee.ImageCollection("ESA/WorldCover/v200").first().select("Map")

    # Permanent open water vs terrestrial/coastal land
    water_mask = wc_2021.eq(80).Or(occ.gte(75))
    is_land = water_mask.Not()

    # Lightweight pixel-space lagoon proximity at reduction scale (~60m) plus wetland/reclaimed indicators
    near_lagoon_core = water_mask.focal_max(radius=12, units="pixels").gt(0)
    near_lagoon_broad = water_mask.focal_max(radius=25, units="pixels").gt(0)

    reclaimed_or_wetland = max_ext.eq(1).Or(occ.gt(5)).Or(wc_2021.eq(90)).Or(wc_2021.eq(95))

    # 10-year acute high-to-very-high collapse-risk susceptibility proxy:
    # Ultra-low-lying coastal barrier, reclaimed lagoonal sand-fill, and wetland margins
    risk_10yr_mask = (
        is_land
        .And(bare_elev_m.lte(elev_10yr_max_m))
        .And(slope_deg.lt(3.5))
        .And(
            reclaimed_or_wetland.Or(
                near_lagoon_core.And(s1_vv_abs_diff.gt(s1_shift_min_db).Or(bare_elev_m.lte(3.0)))
            )
        )
    )

    # 75-year cumulative high-to-very-high collapse-risk susceptibility proxy:
    # Broader low-lying Holocene coastal barrier, estuarine, and compressible alluvial plains
    risk_75yr_mask = (
        is_land
        .And(bare_elev_m.lte(elev_75yr_max_m))
        .And(slope_deg.lt(4.5))
        .And(near_lagoon_broad.Or(bare_elev_m.lte(6.0)).Or(reclaimed_or_wetland))
        .Or(risk_10yr_mask)
    )

    pixel_area_m2 = ee.Image.pixelArea()
    pixel_area_km2 = pixel_area_m2.divide(1e6)

    # Scale-invariant building count per pixel: fractional_count * (pixel_area_m2 / 0.25 m^2)
    bldg_count_px = obt_2021.select("building_fractional_count").unmask(0).multiply(4.0).multiply(pixel_area_m2)
    tall_bldg_mask = bldg_h_m.gte(6.0)

    summary_bands = ee.Image.cat(
        [
            is_land.multiply(pixel_area_km2).rename("lagos_land_km2"),
            bldg_count_px.updateMask(is_land).rename("lagos_buildings"),
            risk_10yr_mask.multiply(pixel_area_km2).rename("risk_10yr_km2"),
            bldg_count_px.updateMask(risk_10yr_mask).rename("risk_10yr_buildings"),
            bldg_count_px.updateMask(risk_10yr_mask.And(tall_bldg_mask)).rename("risk_10yr_multistory_buildings"),
            risk_75yr_mask.multiply(pixel_area_km2).rename("risk_75yr_km2"),
            bldg_count_px.updateMask(risk_75yr_mask).rename("risk_75yr_buildings"),
        ]
    )

    sums_dict = summary_bands.reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=lagos_geom,
        scale=50,
        maxPixels=1e9,
        bestEffort=True,
        tileScale=4,
    )

    hotspot_means_dict = (
        ee.Image.cat([bare_elev_m.rename("elev_m"), s1_vv_abs_diff.rename("vv_diff_db")])
        .updateMask(risk_10yr_mask)
        .reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=lagos_geom,
            scale=50,
            maxPixels=1e9,
            bestEffort=True,
            tileScale=4,
        )
    )

    # Single server-side evaluation to minimize Earth Engine concurrency/QPS
    all_out = ee.Dictionary(
        {
            "s1_scenes": s1_col.size(),
            "obt_tiles": obt_col.size(),
            "sums": sums_dict,
            "means": hotspot_means_dict,
        }
    ).getInfo()

    s1_scene_count = int(all_out.get("s1_scenes") or 0)
    obt_tiles = int(all_out.get("obt_tiles") or 0)
    sums = all_out.get("sums") or {}
    hotspot_means = all_out.get("means") or {}

    if s1_scene_count == 0 or obt_tiles == 0:
        raise ValueError("Missing Sentinel-1 scenes or Open Buildings Temporal tiles over Lagos.")

    lagos_land_km2 = float(sums.get("lagos_land_km2") or 0.0)
    lagos_buildings = float(sums.get("lagos_buildings") or 0.0)
    risk_10yr_km2 = float(sums.get("risk_10yr_km2") or 0.0)
    risk_10yr_bldg = float(sums.get("risk_10yr_buildings") or 0.0)
    risk_10yr_multistory = float(sums.get("risk_10yr_multistory_buildings") or 0.0)
    risk_75yr_km2 = float(sums.get("risk_75yr_km2") or 0.0)
    risk_75yr_bldg = float(sums.get("risk_75yr_buildings") or 0.0)
    hotspot_elev_m = float(hotspot_means.get("elev_m") or 0.0)
    hotspot_vv_diff_db = float(hotspot_means.get("vv_diff_db") or 0.0)

    if lagos_land_km2 <= 0 or lagos_buildings <= 0 or risk_10yr_km2 <= 0:
        raise ValueError(f"Invalid Lagos reduction outputs: {sums}")

    risk_10yr_area_pct = 100.0 * risk_10yr_km2 / lagos_land_km2
    risk_75yr_area_pct = 100.0 * risk_75yr_km2 / lagos_land_km2
    risk_10yr_bldg_pct = 100.0 * risk_10yr_bldg / lagos_buildings
    risk_75yr_bldg_pct = 100.0 * risk_75yr_bldg / lagos_buildings

    result_xml = f"""<RESULT>
  <VARIABLE_NAME>s1_iw_scenes_mar2018_oct2021</VARIABLE_NAME>
  <VALUE>{s1_scene_count}</VALUE>
  <UNITS>scenes</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>lagos_total_land_area_km2</VARIABLE_NAME>
  <VALUE>{lagos_land_km2:.2f}</VALUE>
  <UNITS>km^2</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>lagos_total_buildings_2021</VARIABLE_NAME>
  <VALUE>{round(lagos_buildings)}</VALUE>
  <UNITS>buildings</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>high_very_high_risk_10yr_susceptible_land_area_km2</VARIABLE_NAME>
  <VALUE>{risk_10yr_km2:.2f}</VALUE>
  <UNITS>km^2</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>high_very_high_risk_10yr_land_share_pct</VARIABLE_NAME>
  <VALUE>{risk_10yr_area_pct:.2f}</VALUE>
  <UNITS>percentage</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>high_very_high_risk_10yr_susceptible_buildings</VARIABLE_NAME>
  <VALUE>{round(risk_10yr_bldg)}</VALUE>
  <UNITS>buildings</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>high_very_high_risk_10yr_building_share_pct</VARIABLE_NAME>
  <VALUE>{risk_10yr_bldg_pct:.2f}</VALUE>
  <UNITS>percentage</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>high_very_high_risk_10yr_multistory_buildings</VARIABLE_NAME>
  <VALUE>{round(risk_10yr_multistory)}</VALUE>
  <UNITS>buildings</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>high_very_high_risk_75yr_susceptible_land_area_km2</VARIABLE_NAME>
  <VALUE>{risk_75yr_km2:.2f}</VALUE>
  <UNITS>km^2</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>high_very_high_risk_75yr_land_share_pct</VARIABLE_NAME>
  <VALUE>{risk_75yr_area_pct:.2f}</VALUE>
  <UNITS>percentage</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>high_very_high_risk_75yr_susceptible_buildings</VARIABLE_NAME>
  <VALUE>{round(risk_75yr_bldg)}</VALUE>
  <UNITS>buildings</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>high_very_high_risk_75yr_building_share_pct</VARIABLE_NAME>
  <VALUE>{risk_75yr_bldg_pct:.2f}</VALUE>
  <UNITS>percentage</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>hotspot_mean_elevation_m</VARIABLE_NAME>
  <VALUE>{hotspot_elev_m:.2f}</VALUE>
  <UNITS>m</UNITS>
</RESULT>
<RESULT>
  <VARIABLE_NAME>hotspot_mean_s1_vv_backscatter_shift_db</VARIABLE_NAME>
  <VALUE>{hotspot_vv_diff_db:.2f}</VALUE>
  <UNITS>dB</UNITS>
</RESULT>"""

    m = geemap.Map()
    m.setCenter(3.40, 6.50, 10)
    m.addLayer(risk_10yr_mask.selfMask(), {"palette": ["ff0000"]}, "10-Year Acute Hotspot Risk Proxy")
    return result_xml, m
