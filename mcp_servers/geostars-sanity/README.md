# `geostars-sanity` MCP Server (Validation Step 2)

Validates Earth Observation domain scope (`SAN-01`), dataset existence and spectral bands via the Google Earth Engine STAC catalog, and live GEE imagery availability over target date periods and AOIs.

## Tools

- `prepare_sanity(question, graph_raw)`: Runs `scope_check` and deterministically pre-extracts GEE dataset IDs, ISO dates, and band names as structured hints for the host coding agent to confirm or refine.
- `verify_sanity(question, graph_raw, extractions=None, check_stac=True, check_availability=True)`: Verifies each dataset against GEE STAC metadata (`dataset_exists`, `bands_valid`) and live Earth Engine collections (`imagery_available`).
