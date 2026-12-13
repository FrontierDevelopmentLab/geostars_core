import ee
import geemap


MONTH_NAMES = {
    1: "January",
    2: "February",
    3: "March",
    4: "April",
    5: "May",
    6: "June",
    7: "July",
    8: "August",
    9: "September",
    10: "October",
    11: "November",
    12: "December",
}


def _prep_modis_lai(img: ee.Image) -> ee.Image:
    """Scale valid MODIS/061/MOD15A2H Lai_500m (valid domain 0-100, scale 0.1 m^2/m^2)."""
    raw_lai = img.select("Lai_500m")
    lai = raw_lai.updateMask(raw_lai.lte(100)).multiply(0.1).rename("LAI")
    return lai.copyProperties(img, ["system:time_start"])


def gee_main(
    reduction_scale_m: int = 30000,
    west_lon: float = -10.5,
    south_lat: float = 35.5,
    east_lon: float = 32.0,
    north_lat: float = 71.2,
) -> tuple[str, geemap.Map]:
    """Identify the 2018 month with the lowest LAI relative to the 2000-2018 baseline over Europe and the Jun-Oct 2018 anomaly sign."""
    europe_bbox = ee.Geometry.Rectangle([west_lon, south_lat, east_lon, north_lat])
    lsib_europe = (
        ee.FeatureCollection("USDOS/LSIB_SIMPLE/2017")
        .filter(ee.Filter.eq("wld_rgn", "Europe"))
        .filter(ee.Filter.neq("country_na", "Russia"))
        .filterBounds(europe_bbox)
    )
    europe_land_mask = ee.Image.constant(1).clipToCollection(lsib_europe).selfMask()

    lai_col = (
        ee.ImageCollection("MODIS/061/MOD15A2H")
        .filterDate("2000-01-01", "2019-01-01")
        .map(_prep_modis_lai)
    )

    # Full 2000-2018 climatological baseline per calendar month ("historical baseline since 2000")
    drought_col = lai_col.filterDate("2018-01-01", "2019-01-01")

    band_images = []
    for m_idx in range(1, 13):
        m_filter = ee.Filter.calendarRange(m_idx, m_idx, "month")
        b_img = lai_col.filter(m_filter).mean().rename(f"base_m{m_idx:02d}")
        y_img = drought_col.filter(m_filter).mean().rename(f"y2018_m{m_idx:02d}")
        band_images.extend([b_img, y_img])

    multi_band_lai = ee.Image.cat(band_images).updateMask(europe_land_mask)
    stats = multi_band_lai.reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=europe_bbox,
        scale=reduction_scale_m,
        crs="EPSG:4326",
        maxPixels=1e9,
        bestEffort=True,
    ).getInfo()

    monthly_rows = []
    for m_idx in range(1, 13):
        base_v = stats.get(f"base_m{m_idx:02d}")
        y18_v = stats.get(f"y2018_m{m_idx:02d}")
        if base_v is None or y18_v is None:
            raise ValueError(f"Missing LAI value for month {m_idx}: base={base_v}, y2018={y18_v}")
        base_f = float(base_v)
        y18_f = float(y18_v)
        abs_anom = y18_f - base_f
        pct_anom = ((y18_f - base_f) / base_f) * 100.0 if base_f > 0 else 0.0
        monthly_rows.append(
            {
                "month": m_idx,
                "name": MONTH_NAMES[m_idx],
                "base_lai": base_f,
                "y2018_lai": y18_f,
                "abs_anom": abs_anom,
                "pct_anom": pct_anom,
            }
        )

    lowest_abs_row = min(monthly_rows, key=lambda r: r["abs_anom"])
    lowest_pct_row = min(monthly_rows, key=lambda r: r["pct_anom"])

    jun_oct_rows = [r for r in monthly_rows if 6 <= r["month"] <= 10]
    neg_count = sum(1 for r in jun_oct_rows if r["abs_anom"] < 0.0)
    pos_count = sum(1 for r in jun_oct_rows if r["abs_anom"] > 0.0)
    jun_oct_mean_anom = sum(r["abs_anom"] for r in jun_oct_rows) / len(jun_oct_rows)
    prevailing_sign = (
        "negative" if neg_count > pos_count else ("positive" if pos_count > neg_count else "mixed")
    )

    blocks = [
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>lowest_relative_lai_month_2018</VARIABLE_NAME>\n"
        f"  <VALUE>{lowest_abs_row['name']}</VALUE>\n"
        f"  <UNITS>month_name</UNITS>\n"
        f"</RESULT>",
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>lowest_relative_lai_month_number_2018</VARIABLE_NAME>\n"
        f"  <VALUE>{lowest_abs_row['month']}</VALUE>\n"
        f"  <UNITS>month_index</UNITS>\n"
        f"</RESULT>",
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>lowest_month_lai_anomaly_2018</VARIABLE_NAME>\n"
        f"  <VALUE>{lowest_abs_row['abs_anom']:.4f}</VALUE>\n"
        f"  <UNITS>m^2/m^2</UNITS>\n"
        f"</RESULT>",
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>lowest_percentage_lai_month_2018</VARIABLE_NAME>\n"
        f"  <VALUE>{lowest_pct_row['name']}</VALUE>\n"
        f"  <UNITS>month_name</UNITS>\n"
        f"</RESULT>",
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>lowest_month_lai_percentage_anomaly_2018</VARIABLE_NAME>\n"
        f"  <VALUE>{lowest_pct_row['pct_anom']:.2f}</VALUE>\n"
        f"  <UNITS>percentage</UNITS>\n"
        f"</RESULT>",
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>prevailing_lai_anomaly_sign_june_to_october_2018</VARIABLE_NAME>\n"
        f"  <VALUE>{prevailing_sign}</VALUE>\n"
        f"  <UNITS>categorical_sign</UNITS>\n"
        f"</RESULT>",
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>negative_anomaly_months_count_june_to_october_2018</VARIABLE_NAME>\n"
        f"  <VALUE>{neg_count}</VALUE>\n"
        f"  <UNITS>months</UNITS>\n"
        f"</RESULT>",
        f"<RESULT>\n"
        f"  <VARIABLE_NAME>mean_lai_anomaly_june_to_october_2018</VARIABLE_NAME>\n"
        f"  <VALUE>{jun_oct_mean_anom:.4f}</VALUE>\n"
        f"  <UNITS>m^2/m^2</UNITS>\n"
        f"</RESULT>",
    ]
    for r in monthly_rows:
        m_low = r["name"].lower()
        blocks.append(
            f"<RESULT>\n"
            f"  <VARIABLE_NAME>lai_anomaly_{m_low}_2018</VARIABLE_NAME>\n"
            f"  <VALUE>{r['abs_anom']:.4f}</VALUE>\n"
            f"  <UNITS>m^2/m^2</UNITS>\n"
            f"</RESULT>"
        )

    result_xml = "\n".join(blocks)
    m = geemap.Map(center=[51.0, 12.0], zoom=4)
    return result_xml, m
