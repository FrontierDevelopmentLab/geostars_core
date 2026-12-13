"""Starter template for a Google Earth Engine script executed via `./scripts/gee exec run`."""

from __future__ import annotations

import ee
import geemap


def gee_main(scale: int = 1000) -> tuple[str, geemap.Map]:
    """Run an Earth Engine computation and return (result_xml, geemap.Map).

    Do NOT call ee.Authenticate() or ee.Initialize() here; the container runner
    initializes Earth Engine before invoking gee_main().
    """
    point = ee.Geometry.Point([-60.0, -3.0])
    aoi = point.buffer(10000)

    collection = (
        ee.ImageCollection("MODIS/061/MOD13A3")
        .filterDate("2023-01-01", "2024-01-01")
        .select("NDVI")
    )
    mean_ndvi_img = collection.mean().multiply(0.0001)

    stats = mean_ndvi_img.reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=aoi,
        scale=scale,
        maxPixels=1e9,
    )
    mean_ndvi = stats.get("NDVI").getInfo()
    if mean_ndvi is None:
        raise ValueError("NDVI reduction returned None for the target region.")

    m = geemap.Map()
    m.centerObject(aoi, 10)
    m.addLayer(
        mean_ndvi_img.clip(aoi),
        {"min": 0.0, "max": 1.0, "palette": ["FFFFFF", "CE7E45", "66A000", "011301"]},
        "Mean NDVI",
    )

    # Measurement unit: dimensionless NDVI index [-1, 1]
    result_xml = (
        "<RESULT>\n"
        "  <VARIABLE_NAME>mean_ndvi</VARIABLE_NAME>\n"
        f"  <VALUE>{mean_ndvi}</VALUE>\n"
        "  <UNITS>dimensionless</UNITS>\n"
        "</RESULT>"
    )
    return result_xml, m
