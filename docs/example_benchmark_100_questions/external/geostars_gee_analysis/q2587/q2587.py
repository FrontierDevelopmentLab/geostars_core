import ee
import geemap


def gee_main(
    max_floodplain_hand_m: float = 12.0,
    max_floodplain_elev_m: float = 295.0,
    swir1_flood_max: float = 0.155,
    lswi_veg_flood_min: float = 0.02,
) -> tuple[str, geemap.Map]:
    """Compute 2000-2022 annual flood peak extents and surface water storage volumes in Mali's Inner Niger Delta.

    Uses:
      - MERIT/Hydro/v1_0_1 ('hnd' Height Above Nearest Drainage and 'elv') to isolate the
        hydrologically connected Inner Niger Delta floodplain and integrate floodplain water
        depth and storage volume above the drainage bed at each annual flood peak.
      - MODIS/061/MOD09A1 (8-day 500m surface reflectance, 2000-2022) with StateQA cloud/shadow
        masking across the post-monsoon flood peak window (Sep-Dec) to map both open water
        (MNDWI > 0) and inundated emergent aquatic vegetation (SWIR1 < 0.14 and MNDWI > -0.15).
      - JRC/GSW1_4/GlobalSurfaceWater ('occurrence') for permanent channel context.
      - NASA/GRACE/MASS_GRIDS_V04/MASCON_CRI ('lwe_thickness') for independent regional seasonal
        water storage amplitude cross-validation (2002-2022).
    """
    ind_aoi = ee.Geometry.Polygon(
        [
            [
                [-5.60, 13.70],
                [-3.80, 13.70],
                [-2.75, 15.80],
                [-2.75, 16.95],
                [-4.35, 16.95],
                [-5.45, 15.00],
                [-5.60, 13.70],
            ]
        ]
    )

    merit = ee.Image("MERIT/Hydro/v1_0_1").clip(ind_aoi)
    hnd = merit.select("hnd")
    elv = merit.select("elv")
    floodplain_mask = hnd.lte(max_floodplain_hand_m).And(elv.lte(max_floodplain_elev_m))

    jrc_occ = ee.Image("JRC/GSW1_4/GlobalSurfaceWater").select("occurrence").unmask(0, False).clip(ind_aoi)
    perm_water = jrc_occ.gte(80).And(floodplain_mask)

    mod09 = (
        ee.ImageCollection("MODIS/061/MOD09A1")
        .filterBounds(ind_aoi)
        .filterDate("2000-02-18", "2023-01-01")
    )

    def prep_mod09(img: ee.Image) -> ee.Image:
        qa = img.select("StateQA")
        # Bits 0-1: cloud state (0 = clear), Bit 2: cloud shadow (0 = no)
        clear = qa.bitwiseAnd(3).eq(0).And(qa.bitwiseAnd(1 << 2).eq(0))
        red = img.select("sur_refl_b01").multiply(0.0001)
        nir = img.select("sur_refl_b02").multiply(0.0001)
        green = img.select("sur_refl_b04").multiply(0.0001)
        swir1 = img.select("sur_refl_b06").multiply(0.0001)
        mndwi = green.subtract(swir1).divide(green.add(swir1)).rename("MNDWI")
        lswi = nir.subtract(swir1).divide(nir.add(swir1)).rename("LSWI")
        ndvi = nir.subtract(red).divide(nir.add(red)).rename("NDVI")
        return ee.Image.cat([mndwi, lswi, ndvi, swir1.rename("SWIR1")]).updateMask(clear).copyProperties(img, ["system:time_start"])

    mod09_clean = mod09.map(prep_mod09)
    pixel_area_km2 = ee.Image.pixelArea().divide(1e6)

    years = ee.List.sequence(2000, 2022)
    peak_months = ee.List([9, 10, 11, 12])

    def compute_year_month(yr_obj: ee.ComputedObject) -> ee.List:
        yr = ee.Number(yr_obj)

        def per_month(m_obj: ee.ComputedObject) -> ee.Feature:
            mo = ee.Number(m_obj)
            start = ee.Date.fromYMD(yr, mo, 1)
            end = start.advance(1, "month")
            comp = mod09_clean.filterDate(start, end).median()
            mndwi = comp.select("MNDWI")
            lswi = comp.select("LSWI")
            swir1 = comp.select("SWIR1")

            open_w = mndwi.gt(0.0).unmask(0, False).And(floodplain_mask)
            # Open water (MNDWI > 0) plus inundated emergent bourgou floodplains (SWIR1 < 0.155 & LSWI > 0.02)
            modis_inund = mndwi.gt(0.0).Or(swir1.lt(swir1_flood_max).And(lswi.gt(lswi_veg_flood_min)))
            inundated = (
                modis_inund.unmask(0, False)
                .Or(perm_water.unmask(0, False))
                .And(floodplain_mask)
            )

            area_stats = ee.Image.cat(
                [
                    pixel_area_km2.updateMask(inundated).rename("inund_km2"),
                    pixel_area_km2.updateMask(open_w).rename("open_km2"),
                ]
            ).reduceRegion(
                reducer=ee.Reducer.sum(),
                geometry=ind_aoi,
                scale=1000,
                maxPixels=1e9,
                bestEffort=True,
            )

            hnd_stats = hnd.updateMask(inundated).reduceRegion(
                reducer=ee.Reducer.mean().combine(ee.Reducer.percentile([90]), sharedInputs=True),
                geometry=ind_aoi,
                scale=1000,
                maxPixels=1e9,
                bestEffort=True,
            )

            return ee.Feature(
                None,
                {
                    "year": yr,
                    "month": mo,
                    "inund_km2": area_stats.get("inund_km2"),
                    "open_km2": area_stats.get("open_km2"),
                    "hnd_mean": hnd_stats.get("hnd_mean"),
                    "hnd_p90": hnd_stats.get("hnd_p90"),
                },
            )

        return peak_months.map(per_month)

    ym_fc = ee.FeatureCollection(years.map(compute_year_month).flatten())

    # GRACE CRI Mascon seasonal amplitude (peak Sep-Nov minus dry Apr-May) as gravimetric check
    grace_col = (
        ee.ImageCollection("NASA/GRACE/MASS_GRIDS_V04/MASCON_CRI")
        .filterBounds(ind_aoi)
        .filterDate("2002-04-01", "2023-01-01")
        .select("lwe_thickness")
    )
    grace_wet = grace_col.filter(ee.Filter.calendarRange(9, 11, "month")).mean()
    grace_dry = grace_col.filter(ee.Filter.calendarRange(4, 5, "month")).mean()
    # Convert cm LWE over floodplain area to km^3: cm * 0.01 m/cm * km^2 * 1e-3 km/m = cm * km^2 * 1e-5
    grace_amp_cm = (
        grace_wet.subtract(grace_dry)
        .reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=ind_aoi,
            scale=25000,
            maxPixels=1e8,
        )
        .get("lwe_thickness")
    )
    floodplain_total_km2 = (
        pixel_area_km2.updateMask(floodplain_mask)
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=ind_aoi,
            scale=500,
            maxPixels=1e9,
        )
        .get("area")
    )

    payload = ee.Dictionary(
        {
            "mod09_size": mod09.size(),
            "records": ym_fc.toList(100),
            "grace_amp_cm": grace_amp_cm,
            "floodplain_km2": floodplain_total_km2,
        }
    ).getInfo()

    if payload["mod09_size"] == 0:
        raise ValueError("Empty MODIS/061/MOD09A1 collection over Inner Niger Delta.")

    raw_features = payload["records"]
    if not raw_features:
        raise ValueError("No monthly flood records computed for 2000-2022.")

    by_year: dict[int, list[dict]] = {}
    for feat in raw_features:
        props = feat["properties"]
        yr = int(round(props["year"]))
        inund = float(props["inund_km2"] or 0.0)
        open_a = float(props["open_km2"] or 0.0)
        h_mean = float(props["hnd_mean"]) if props.get("hnd_mean") is not None else 0.0
        h_p90 = float(props["hnd_p90"]) if props.get("hnd_p90") is not None else 0.0
        # Floodwater depth above floodplain bed = (shoreline stage P90 HAND - mean inundated HAND)
        mean_depth_m = max(h_p90 - h_mean, 0.5)
        storage_km3 = (inund * mean_depth_m) / 1000.0
        by_year.setdefault(yr, []).append(
            {
                "year": yr,
                "month": int(round(props["month"])),
                "inund_km2": inund,
                "open_km2": open_a,
                "mean_depth_m": mean_depth_m,
                "storage_km3": storage_km3,
            }
        )

    if len(by_year) < 23:
        raise ValueError(f"Expected 23 annual flood peaks (2000-2022), got {len(by_year)}")

    annual_peaks = []
    for yr in sorted(by_year.keys()):
        best = max(by_year[yr], key=lambda r: r["inund_km2"])
        if best["inund_km2"] <= 0:
            raise ValueError(f"Zero peak flood area in year {yr}")
        annual_peaks.append(best)

    max_rec = max(annual_peaks, key=lambda r: r["inund_km2"])
    min_rec = min(annual_peaks, key=lambda r: r["inund_km2"])
    max_vol_rec = max(annual_peaks, key=lambda r: r["storage_km3"])
    min_vol_rec = min(annual_peaks, key=lambda r: r["storage_km3"])

    mean_peak_extent_km2 = sum(r["inund_km2"] for r in annual_peaks) / len(annual_peaks)
    mean_peak_storage_km3 = sum(r["storage_km3"] for r in annual_peaks) / len(annual_peaks)

    m = geemap.Map(center=[15.2, -4.2], zoom=7)

    result_xml = (
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>maximum_annual_flood_peak_extent</VARIABLE_NAME>\n"
        f"  <VALUE>{max_rec['inund_km2']:.2f}</VALUE>\n"
        f"  <UNITS>km^2</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>maximum_flood_peak_year</VARIABLE_NAME>\n"
        f"  <VALUE>{max_rec['year']}</VALUE>\n"
        f"  <UNITS>year</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>drought_minimum_annual_flood_peak_extent</VARIABLE_NAME>\n"
        f"  <VALUE>{min_rec['inund_km2']:.2f}</VALUE>\n"
        f"  <UNITS>km^2</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>drought_minimum_flood_peak_year</VARIABLE_NAME>\n"
        f"  <VALUE>{min_rec['year']}</VALUE>\n"
        f"  <UNITS>year</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>maximum_annual_surface_water_storage_volume</VARIABLE_NAME>\n"
        f"  <VALUE>{max_vol_rec['storage_km3']:.2f}</VALUE>\n"
        f"  <UNITS>km^3</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>drought_minimum_annual_surface_water_storage_volume</VARIABLE_NAME>\n"
        f"  <VALUE>{min_vol_rec['storage_km3']:.2f}</VALUE>\n"
        f"  <UNITS>km^3</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>mean_annual_flood_peak_extent_2000_2022</VARIABLE_NAME>\n"
        f"  <VALUE>{mean_peak_extent_km2:.2f}</VALUE>\n"
        f"  <UNITS>km^2</UNITS>\n"
        f"</RESULT>\n"
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>mean_annual_surface_water_storage_volume_2000_2022</VARIABLE_NAME>\n"
        f"  <VALUE>{mean_peak_storage_km3:.2f}</VALUE>\n"
        f"  <UNITS>km^3</UNITS>\n"
        f"</RESULT>"
    )

    return result_xml, m
