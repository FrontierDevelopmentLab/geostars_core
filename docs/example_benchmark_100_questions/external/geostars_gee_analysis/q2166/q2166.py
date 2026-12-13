from collections import deque
import ee
import geemap


def gee_main(
    dnbr_burn_min: float = 0.10,
    dnbr_modhigh_min: float = 0.27,
) -> tuple[str, geemap.Map]:
    """Compute Rio delle Foglie catchment area, fall 2017 burn scar extent, and 7 June 2018 rainfall intensity metrics."""
    # Bounding box covering the northern Susa Valley slope directly above Bussoleno (Piedmont, Western Italian Alps)
    # Rio delle Foglie drains southward into the Bussoleno alluvial fan apex near (7.15428 E, 45.14336 N)
    ws_box = ee.Geometry.Rectangle([7.136, 45.140, 7.168, 45.186])
    outlet_lon = 7.15428
    outlet_lat = 45.14336
    outlet_pt = ee.Geometry.Point([outlet_lon, outlet_lat])

    # 1. MERIT Hydro (MERIT/Hydro/v1_0_1) hydrography: D8 flow direction (dir), upstream area (upa, km^2), elevation (elv, m)
    merit = ee.Image("MERIT/Hydro/v1_0_1").select(["dir", "upa", "elv"])
    merit_proj = merit.projection()

    # 2. Fall 2017 Susa Valley wildfire burn scar from Sentinel-2 SR (COPERNICUS/S2_SR_HARMONIZED)
    # Wildfire burned 22-29 October 2017. Compare clear pre-fire (Aug 15 - Oct 18, 2017) against
    # snow-free post-fire / pre-debris-flow spring 2018 (Apr 20 - Jun 5, 2018) to avoid winter shadow/snow artifacts.
    def prep_s2(img: ee.Image) -> ee.Image:
        scl = img.select("SCL")
        valid = (
            scl.neq(3)
            .And(scl.neq(6))
            .And(scl.neq(8))
            .And(scl.neq(9))
            .And(scl.neq(10))
            .And(scl.neq(11))
        )
        sr = img.select(["B3", "B4", "B8", "B11", "B12"]).multiply(0.0001)
        return sr.updateMask(valid)

    s2_col = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(ws_box)
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 30))
    )
    s2_pre = s2_col.filterDate("2017-08-15", "2017-10-18").map(prep_s2).median()
    s2_post = s2_col.filterDate("2018-04-20", "2018-06-05").map(prep_s2).median()

    dnbr = s2_pre.normalizedDifference(["B8", "B12"]).subtract(
        s2_post.normalizedDifference(["B8", "B12"])
    )

    burned_20m = dnbr.gte(dnbr_burn_min).unmask(0).rename("burn_frac")
    modhigh_20m = dnbr.gte(dnbr_modhigh_min).unmask(0).rename("modhigh_frac")

    # Aggregate 20 m burn masks onto the exact 3-arcsecond MERIT Hydro grid so D8 catchment integration is exact
    burn_on_merit = (
        burned_20m.reproject(crs="EPSG:32632", scale=20)
        .reduceResolution(reducer=ee.Reducer.mean(), maxPixels=64)
        .reproject(merit_proj)
    )
    modhigh_on_merit = (
        modhigh_20m.reproject(crs="EPSG:32632", scale=20)
        .reduceResolution(reducer=ee.Reducer.mean(), maxPixels=64)
        .reproject(merit_proj)
    )
    px_area_merit = ee.Image.pixelArea().reproject(merit_proj).rename("px_area")

    # Sample the compact 3-arcsecond hydrography + burn-fraction grid across ws_box (~38 x 55 pixels)
    lonlat = ee.Image.pixelLonLat().reproject(merit_proj)
    grid_stack = ee.Image.cat(
        [
            merit,
            px_area_merit,
            burn_on_merit,
            modhigh_on_merit,
            lonlat.select(["longitude", "latitude"]),
        ]
    )
    rect = grid_stack.sampleRectangle(region=ws_box, defaultValue=0)

    # 3. GPM IMERG V07 half-hourly precipitation (mm/hr) and ERA5-Land hourly precipitation (mm/hr)
    #    on 7 June 2018 vs pre-fire multi-year record (2014-01-01 to 2017-10-20)
    imerg_col = ee.ImageCollection("NASA/GPM_L3/IMERG_V07").filterBounds(ws_box).select("precipitation")
    imerg_event_col = imerg_col.filterDate("2018-06-07T00:00:00Z", "2018-06-08T00:00:00Z")
    imerg_event_peak = (
        imerg_event_col.max()
        .reduceRegion(reducer=ee.Reducer.max(), geometry=ws_box, scale=5000, maxPixels=1e8)
        .get("precipitation")
    )
    imerg_event_total_mm = (
        imerg_event_col.sum()
        .multiply(0.5)
        .reduceRegion(reducer=ee.Reducer.max(), geometry=ws_box, scale=5000, maxPixels=1e8)
        .get("precipitation")
    )

    imerg_prefire_peak = (
        imerg_col.filterDate("2014-01-01T00:00:00Z", "2017-10-20T00:00:00Z")
        .max()
        .reduceRegion(reducer=ee.Reducer.max(), geometry=ws_box, scale=5000, maxPixels=1e8)
        .get("precipitation")
    )

    era5_event_peak_m = (
        ee.ImageCollection("ECMWF/ERA5_LAND/HOURLY")
        .filterBounds(ws_box)
        .filterDate("2018-06-06T12:00:00Z", "2018-06-08T00:00:00Z")
        .select("total_precipitation_hourly")
        .max()
        .reduceRegion(reducer=ee.Reducer.max(), geometry=ws_box, scale=9000, maxPixels=1e8)
        .get("total_precipitation_hourly")
    )

    # Single consolidated server-side evaluation
    vals = ee.Dictionary(
        {
            "dir": rect.get("dir"),
            "upa": rect.get("upa"),
            "elv": rect.get("elv"),
            "px_area": rect.get("px_area"),
            "burn_frac": rect.get("burn_frac"),
            "modhigh_frac": rect.get("modhigh_frac"),
            "lon": rect.get("longitude"),
            "lat": rect.get("latitude"),
            "imerg_event_peak": imerg_event_peak,
            "imerg_event_total_mm": imerg_event_total_mm,
            "imerg_prefire_peak": imerg_prefire_peak,
            "era5_event_peak_m": era5_event_peak_m,
        }
    ).getInfo()

    dir_arr = vals["dir"]
    upa_arr = vals["upa"]
    elv_arr = vals["elv"]
    area_arr = vals["px_area"]
    burn_arr = vals["burn_frac"]
    mh_arr = vals["modhigh_frac"]
    lon_arr = vals["lon"]
    lat_arr = vals["lat"]

    nrows = len(dir_arr)
    ncols = len(dir_arr[0]) if nrows > 0 else 0
    if nrows == 0 or ncols == 0:
        raise ValueError("Empty MERIT Hydro grid sampled over Bussoleno slope.")

    # Determine row orientation from latitude array (row 0 is north if lat_arr[0][0] > lat_arr[-1][0])
    south_step = 1 if lat_arr[0][0] > lat_arr[-1][0] else -1

    # Locate the Rio delle Foglie fan-apex stream cell nearest (outlet_lon, outlet_lat) with tributary channel upa > 0.8 km^2
    best_rc = None
    best_dist2 = 1e9
    for r in range(nrows):
        for c in range(ncols):
            u = float(upa_arr[r][c])
            if 0.8 <= u <= 2.5:
                d2 = (float(lon_arr[r][c]) - outlet_lon) ** 2 + (float(lat_arr[r][c]) - outlet_lat) ** 2
                if d2 < best_dist2:
                    best_dist2 = d2
                    best_rc = (r, c)

    if best_rc is None:
        raise ValueError("Could not locate Rio delle Foglie outlet cell on MERIT Hydro stream network.")

    # ESRI / MERIT Hydro D8 downstream step mapping: (drow, dcol) for code in {1,2,4,8,16,32,64,128}
    d8_step = {
        1: (0, 1),
        2: (south_step, 1),
        4: (south_step, 0),
        8: (south_step, -1),
        16: (0, -1),
        32: (-south_step, -1),
        64: (-south_step, 0),
        128: (-south_step, 1),
    }

    # Trace exact D8 upstream catchment via breadth-first search
    visited = {best_rc}
    q = deque([best_rc])
    while q:
        cr, cc = q.popleft()
        for nr in range(max(0, cr - 1), min(nrows, cr + 2)):
            for nc in range(max(0, cc - 1), min(ncols, cc + 2)):
                if (nr, nc) in visited:
                    continue
                code = int(dir_arr[nr][nc])
                step = d8_step.get(code)
                if step is not None and (nr + step[0] == cr) and (nc + step[1] == cc):
                    visited.add((nr, nc))
                    q.append((nr, nc))

    pr, pc = best_rc
    merit_upa_km2 = float(upa_arr[pr][pc])
    traced_area_km2 = sum(float(area_arr[r][c]) for (r, c) in visited) / 1e6
    burn_scar_km2 = sum(float(area_arr[r][c]) * float(burn_arr[r][c]) for (r, c) in visited) / 1e6
    modhigh_scar_km2 = sum(float(area_arr[r][c]) * float(mh_arr[r][c]) for (r, c) in visited) / 1e6
    max_catch_elev_m = max(float(elv_arr[r][c]) for (r, c) in visited)

    catchment_area_km2 = merit_upa_km2 if merit_upa_km2 > 0 else traced_area_km2
    burn_pct = (100.0 * burn_scar_km2 / traced_area_km2) if traced_area_km2 > 0 else 0.0
    # Scale burn scar area proportionally to exact MERIT Hydro upa_km2
    burn_scar_scaled_km2 = catchment_area_km2 * (burn_pct / 100.0)
    modhigh_scaled_km2 = (
        catchment_area_km2 * (modhigh_scar_km2 / traced_area_km2) if traced_area_km2 > 0 else 0.0
    )

    event_peak_mm_hr = float(vals["imerg_event_peak"])
    event_total_mm = float(vals["imerg_event_total_mm"])
    prefire_peak_mm_hr = float(vals["imerg_prefire_peak"])
    era5_peak_mm_hr = float(vals["era5_event_peak_m"]) * 1000.0

    # Ratio of pre-fire non-triggering peak storm intensity to 7 June 2018 debris-flow triggering intensity
    prefire_to_postfire_ratio = (
        prefire_peak_mm_hr / event_peak_mm_hr if event_peak_mm_hr > 0 else 0.0
    )
    lowered_threshold_flag = 1 if prefire_peak_mm_hr > 2.0 * event_peak_mm_hr else 0

    result_xml = "\n".join(
        [
            f"<RESULT><VARIABLE_NAME>total_catchment_area</VARIABLE_NAME><VALUE>{catchment_area_km2:.2f}</VALUE><UNITS>km^2</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>catchment_max_elevation</VARIABLE_NAME><VALUE>{max_catch_elev_m:.1f}</VALUE><UNITS>m</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>burn_scar_area_in_catchment</VARIABLE_NAME><VALUE>{burn_scar_scaled_km2:.2f}</VALUE><UNITS>km^2</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>moderate_high_severity_burn_area_in_catchment</VARIABLE_NAME><VALUE>{modhigh_scaled_km2:.2f}</VALUE><UNITS>km^2</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>burn_scar_percentage_of_catchment</VARIABLE_NAME><VALUE>{burn_pct:.2f}</VALUE><UNITS>percentage</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>imerg_peak_rainfall_intensity_2018_06_07</VARIABLE_NAME><VALUE>{event_peak_mm_hr:.2f}</VALUE><UNITS>mm/h</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>imerg_daily_rainfall_2018_06_07</VARIABLE_NAME><VALUE>{event_total_mm:.2f}</VALUE><UNITS>mm</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>era5_land_peak_hourly_rainfall_event</VARIABLE_NAME><VALUE>{era5_peak_mm_hr:.2f}</VALUE><UNITS>mm/h</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>imerg_prefire_max_intensity_2014_2017</VARIABLE_NAME><VALUE>{prefire_peak_mm_hr:.2f}</VALUE><UNITS>mm/h</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>prefire_to_event_peak_intensity_ratio</VARIABLE_NAME><VALUE>{prefire_to_postfire_ratio:.2f}</VALUE><UNITS>dimensionless</UNITS></RESULT>",
            f"<RESULT><VARIABLE_NAME>wildfire_significantly_lowered_trigger_threshold</VARIABLE_NAME><VALUE>{lowered_threshold_flag}</VALUE><UNITS>boolean_flag</UNITS></RESULT>",
        ]
    )

    m = geemap.Map(center=[45.158, 7.153], zoom=13)
    return result_xml, m
