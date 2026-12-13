"""Constants and lazy Earth Engine reducer lookup for geostars_gee_analysis."""

from __future__ import annotations

from typing import Any

MAX_PIXELS_PER_DOWNLOAD = 4e7
BASE_URL = "https://developers.google.com/earth-engine/datasets/catalog"
STAC_BASE_URL = "https://earthengine-stac.storage.googleapis.com/catalog"

SPECTRAL_INDICES: dict[str, dict[str, Any]] = {
    "NDVI": {
        "formula": "(NIR - RED) / (NIR + RED)",
        "bands": {"NIR": "B8", "RED": "B4"},
    },
    "NDWI": {
        "formula": "(GREEN - NIR) / (GREEN + NIR)",
        "bands": {"GREEN": "B3", "NIR": "B8"},
    },
    "EVI": {
        "formula": "2.5 * (NIR - RED) / (NIR + 6*RED - 7.5*BLUE + 1)",
        "bands": {"NIR": "B8", "RED": "B4", "BLUE": "B2"},
    },
    "NBR": {
        "formula": "(NIR - SWIR2) / (NIR + SWIR2)",
        "bands": {"NIR": "B8", "SWIR2": "B12"},
    },
    "NDBI": {
        "formula": "(SWIR1 - NIR) / (SWIR1 + NIR)",
        "bands": {"SWIR1": "B11", "NIR": "B8"},
    },
    "SAVI": {
        "formula": "1.5 * (NIR - RED) / (NIR + RED + 0.5)",
        "bands": {"NIR": "B8", "RED": "B4"},
    },
}

VALID_REDUCERS: frozenset[str] = frozenset(
    {"mean", "median", "min", "max", "stdDev", "sum", "count"}
)
VALID_OPERATORS: frozenset[str] = frozenset({"gte", "gt", "lte", "lt", "eq"})
VALID_COMPOSITE_METHODS: frozenset[str] = frozenset(
    {"median", "mosaic", "greenest", "most_recent"}
)
VALID_MULTI_PERIOD_ANALYSES: frozenset[str] = frozenset(
    {"zonal_stats", "threshold_area", "index_stats"}
)


def build_ee_reducer(reducers: str, *, ee_module: Any | None = None) -> Any:
    """Build a combined ``ee.Reducer`` lazily from a comma-separated list of names."""
    ee = ee_module
    if ee is None:
        import ee as _ee

        ee = _ee

    reducer_map = {
        "mean": ee.Reducer.mean,
        "median": ee.Reducer.median,
        "min": ee.Reducer.min,
        "max": ee.Reducer.max,
        "stdDev": ee.Reducer.stdDev,
        "sum": ee.Reducer.sum,
        "count": ee.Reducer.count,
    }
    requested = [r.strip() for r in reducers.split(",") if r.strip()]
    if not requested:
        raise ValueError("No reducers specified.")
    invalid = [r for r in requested if r not in reducer_map]
    if invalid:
        raise ValueError(
            f"Unsupported reducer(s): {', '.join(invalid)}. "
            f"Supported: {', '.join(sorted(reducer_map))}."
        )

    combined = reducer_map[requested[0]]()
    for name in requested[1:]:
        combined = combined.combine(reducer_map[name](), sharedInputs=True)
    return combined
