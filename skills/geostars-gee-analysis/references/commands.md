# `gee` CLI Command Reference

All commands run inside the `geostars-gee-analysis` Docker container via `./scripts/gee` with `$PWD` mounted at `/workspace`. Every command writes JSON to `stdout` and diagnostic logs to `stderr`.

---

## 1. `catalogue` — Dataset Discovery, Metadata & Availability

| Command | Purpose |
| :--- | :--- |
| `./scripts/gee catalogue list [--query TEXT] [--limit N] [--refresh]` | List GEE catalog datasets (1h cache). Filter locally with `--query`. |
| `./scripts/gee catalogue info <dataset_id>` | Fetch dataset documentation page as stripped Markdown. |
| `./scripts/gee catalogue metadata <catalog_id>` | Fetch structured STAC JSON (bands, temporal interval, spatial bbox, revisit interval, keywords). Accepts `/` or `_` IDs. |
| `./scripts/gee catalogue extract-metadata <dataset_id>` | Parse dataset Markdown sections for `pixel_size`, `availability_start_date`, `availability_end_date`, `cadence`. |
| `./scripts/gee catalogue availability --dataset-id ID --start-date YYYY-MM-DD --end-date YYYY-MM-DD [--north N --south S --east E --west W] [--max-cloud-cover PCT]` | Query live GEE `ImageCollection` count, actual date range, cloud stats, and sample dates. |

---

## 2. `analyze` — Parametric GEE Analyses (via `SyncInProcessDAGRunner`)

All `analyze` commands accept `--params-json '<json>'` or `--params-file params.json` (or JSON on `stdin` with `--params-file -`) conforming to the Pydantic parameter schemas below.

### Shared Region Fields (provide **exactly one**)

- Point + buffer: `latitude`, `longitude`, optional `buffer_m` (default `1000`).
- Bounding box: `bounding_box: [min_lon, min_lat, max_lon, max_lat]` (`[lon, lat]` order — never swap).
- Polygon/complex shape: `region_geojson: "<GeoJSON string>"` (every coordinate pair in `[lon, lat]` order).

### Commands

| Command | Key Extra Fields |
| :--- | :--- |
| `./scripts/gee analyze download --params-file p.json [--output-dir downloads]` | `start_date`, `end_date`, `dataset` (default `COPERNICUS/S2_SR_HARMONIZED`), `bands` (`"B4,B3,B2"`), `scale` (`10`), `max_cloud_cover` (`20.0`), `cloud_filter_property`, `image_count` (`1`). Auto-tiles large AOIs and saves GeoTIFFs under `--output-dir`. |
| `./scripts/gee analyze index --params-file p.json` | `start_date`, `end_date`, `dataset`, **one of** `index_name` (`NDVI`, `NDWI`, `EVI`, `NBR`, `NDBI`, `SAVI`) or `expression`, `scale`, `max_cloud_cover`, `cloud_filter_property`, `download` (`false`). |
| `./scripts/gee analyze zonal-stats --params-file p.json` | `start_date`, `end_date`, `dataset`, `bands` or `index_name`, `reducers` (`"mean,median,min,max,stdDev"`), `scale`, `max_cloud_cover`, `download`. |
| `./scripts/gee analyze composite --params-file p.json [--output-dir downloads]` | `start_date`, `end_date`, `dataset`, `method` (`median \| mosaic \| greenest \| most_recent`), `bands`, `scale`, `max_cloud_cover`. |
| `./scripts/gee analyze mask --params-file p.json` | `start_date`, `end_date`, `dataset`, `mask_dataset`, `mask_band`, `mask_min` and/or `mask_max`, optional `bands`/`index_name`/`expression`, `reducers`, `scale`, `download`. |
| `./scripts/gee analyze threshold-area --params-file p.json` | `start_date`, `end_date`, `dataset`, **one of** `band`, `index_name`, or `expression`, `threshold`, `operator` (`gte\|gt\|lte\|lt\|eq`), optional ancillary mask (`mask_dataset`, `mask_band`, `mask_min`, `mask_max`), optional per-pixel QA mask (`pixel_mask_band`, `pixel_mask_min`, `pixel_mask_max`), `scale`. |
| `./scripts/gee analyze multi-period --params-file p.json` | `periods: [{"label": "...", "start_date": "...", "end_date": "..."}, ...]` (min 2), `analysis` (`zonal_stats \| threshold_area \| index_stats`), `temporal_method` (`composite \| daily_mean`), plus band/index/mask/threshold fields. |

---

## 3. `exec` — Custom GEE Python Execution & `<RESULT>` Parsing

| Command | Purpose |
| :--- | :--- |
| `./scripts/gee exec check --file solution.py` | Static AST check verifying `gee_main` exists and `ee.Authenticate()` / `ee.Initialize()` are absent (no GEE network call). |
| `./scripts/gee exec run --file solution.py [--params-json '{}'] [--save-map map.html] [--strict-results]` | Initialize GEE, execute `gee_main(**params)`, validate and parse `<RESULT>` XML blocks, optionally export `geemap.Map` to HTML, and return structured JSON (`status`, `result_xml`, `parsed_results`, `map_html_path`, `error`, `traceback`). |
| `./scripts/gee exec parse-results --file output.xml` | Parse `<RESULT>` XML blocks from a file (or `--file -` for stdin) into structured JSON items. |

---

## 4. `dag` — Mermaid DAG Validation

| Command | Purpose |
| :--- | :--- |
| `./scripts/gee dag validate --file pipeline.mmd [--check-abstract] [--check-datasets]` | Validate Mermaid `graph`/`flowchart` syntax, detect cycles, return topological order and referenced dataset IDs. `--check-abstract` warns if Python/GEE API calls appear in node labels; `--check-datasets` checks extracted dataset IDs against GEE STAC metadata. |

---

## 5. `sensitivity` — Deterministic Parameter Sensitivity Analysis

| Command | Purpose |
| :--- | :--- |
| `./scripts/gee sensitivity sample --spec-file variables.json [--n-samples 3]` | Compute max-min spaced sample values (`distribute_points`) for each variable in `variables.json`. |
| `./scripts/gee sensitivity run --script solution.py --spec-file variables.json --output-dir sensitivity_out [--n-samples 3] [--question "..."]` | Execute baseline + sampled GEE runs (using `gee_main(**overrides)` when supported, else deterministic AST numeric-assignment rewriting), parse `<RESULT>` blocks, write `sensitivity_results.json`, `sensitivity_plot.png`, and `sensitivity_report.md` under `--output-dir`. |

---

## 6. `record` — Persistent Question & Pipeline Artifacts

| Command | Purpose |
| :--- | :--- |
| `./scripts/gee record init --file run_record.json --question "..." [--datasets-json '[...]']` | Create a new `QuestionRecord` JSON file. |
| `./scripts/gee record update --file run_record.json [--abstract-graph-file g.mmd] [--abstract-graph-explanation "..."] [--reasoning-steps-file steps.md] [--python-file solution.py] [--exec-result-file exec.json] [--fix-history-file fixes.json] [--factuality-file issues.json] [--sensitivity-file sensitivity.json]` | Update an existing `QuestionRecord` with generated artifacts and parsed results. |
| `./scripts/gee record show --file run_record.json` | Print the stored `QuestionRecord` JSON. |
