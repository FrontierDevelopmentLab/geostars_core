---
name: geostars-gee-analysis
description: >-
  Answer Earth Observation and geospatial questions using Google Earth Engine (GEE).
  Provides containerized CLI tools for GEE dataset discovery, STAC metadata, imagery
  availability checks, parametric raster analyses, Mermaid DAG validation, executing
  custom GEE Python scripts returning standardized XML <RESULT> outputs and geemap
  visualizations, sensitivity sweeps, and persistent question/run artifacts. Use when
  answering EO questions, exploring GEE datasets, designing EO pipeline DAGs, running
  or debugging GEE Python code, or auditing assumptions and parameter sensitivity.
license: Apache-2.0
compatibility: >-
  Requires Docker on the host and Google Earth Engine credentials (GEE_PROJECT or
  EARTHENGINE_PROJECT plus ~/.config/earthengine, ~/.config/gcloud ADC, or a
  service-account JSON key).
metadata:
  version: "0.2.0"
  domain: earth-observation
  backend: google-earth-engine
---

# Google Earth Engine Analysis Skill (`geostars-gee-analysis`)

All Python and Earth Engine execution runs inside the skill's Docker container via
the installed wrapper `<skill-dir>/scripts/gee` (abbreviated `./scripts/gee` below).
**Always invoke the wrapper from your target workspace / output folder** (do **not** `cd`
into the skill directory): the container mounts `${PWD}` at `/workspace`, runs as your host
UID:GID (so created files and directories stay owned by you), and automatically rewrites
absolute paths inside `${PWD}` to `/workspace`—so both relative paths and absolute paths
under `${PWD}` work cleanly.

All reasoning — dataset selection, abstract Mermaid DAG design, GEE Python code
generation, iterative error fixing, factuality review, and sensitive-variable selection —
is performed directly by you (the coding agent), using `./scripts/gee` for deterministic
execution, verification, and artifact persistence.

## Core Workflow for Earth Observation Questions

1. **Discover and verify datasets (ground before coding)**:
   - Search the catalog or inspect STAC metadata before assuming dataset IDs, bands, or date coverage:
     ```bash
     ./scripts/gee catalogue list --query "sentinel"
     ./scripts/gee catalogue metadata COPERNICUS_S2_SR_HARMONIZED
     ./scripts/gee catalogue info COPERNICUS/S2_SR_HARMONIZED
     ./scripts/gee catalogue availability --dataset-id COPERNICUS/S2_SR_HARMONIZED \
       --start-date 2023-01-01 --end-date 2024-01-01 --west -62 --south -5 --east -58 --north -1
     ```
   - If asked to plan datasets, time periods, and AOIs first, follow the JSON schema in
     [references/dag_and_workflows.md](./references/dag_and_workflows.md).

2. **Choose between parametric analyses vs. custom GEE Python**:
   - For standard single-region spectral indices, zonal stats, composites, ancillary raster
     masking, threshold area, multi-period comparisons, or GeoTIFF downloads, prefer the
     prebuilt commands under `./scripts/gee analyze ...` (see [references/commands.md](./references/commands.md)).
   - For general or multi-step EO questions, design a DAG and author a custom `gee_main()`
     Python script.

3. **Design and validate the abstract Mermaid DAG** (before or alongside code generation):
   - Draft a Mermaid DAG (`flowchart TD` / `graph TD`) describing the EO computation with
     verbose domain labels and explicit GEE dataset IDs, without Python/GEE API calls
     (see [references/dag_and_workflows.md](./references/dag_and_workflows.md)).
   - Validate syntax, acyclicity, and referenced dataset IDs:
     ```bash
     ./scripts/gee dag validate --file pipeline.mmd --check-abstract --check-datasets
     ```

4. **Author, check, execute, and iteratively fix GEE Python code**:
   - Write a script following the strict contract in [references/gee_code_contract.md](./references/gee_code_contract.md)
     (starter template: [assets/gee_script_template.py](./assets/gee_script_template.py)):
     - Define `gee_main(...) -> tuple[str, geemap.Map]` (accept optional keyword parameters
       for tunable constants so sensitivity sweeps run cleanly).
     - Do **not** call `ee.Authenticate()` or `ee.Initialize()`; the container runtime
       initializes Earth Engine automatically.
     - Do **not** swallow exceptions with bare `try/except`; raise `ValueError` on invalid checks.
     - Format every numeric/final output as `<RESULT><VARIABLE_NAME>...</VARIABLE_NAME><VALUE>...</VALUE><UNITS>...</UNITS></RESULT>`.
   - Static check and execute inside the container:
     ```bash
     ./scripts/gee exec check --file solution.py
     ./scripts/gee exec run --file solution.py --save-map map.html
     ```
   - **Native error-fixing loop**: If `exec run` returns `"status": "error"`, inspect `error`
     and `traceback`, fix `solution.py`, update the Mermaid DAG if the computation changed,
     and re-run (up to 5 iterations). If GEE fails due to timeout or memory/pixel limits,
     explicitly state when scoping down spatial/temporal extent for testing.

5. **Optional post-execution verification (factuality & sensitivity)**:
   - For scientific/data assumption auditing or parameter sensitivity sweeps, follow
     [references/factuality_and_sensitivity.md](./references/factuality_and_sensitivity.md)
     and use `./scripts/gee sensitivity sample` + `./scripts/gee sensitivity run`.

6. **Persist run artifacts for downstream pipelines**:
   - Save question, DAG, code, parsed `<RESULT>` values, fix history, and audit outputs
     with `./scripts/gee record init` and `./scripts/gee record update` so downstream
     validation and analysis pipelines can consume a uniform JSON record.
   - Exported `geemap` HTML maps (`--save-map`) and `sensitivity_report.md` automatically
     include `(?)` hover explanations; if you author any standalone HTML or Markdown report,
     attach `(?)` hover explanations to every section, chart, table, and KPI element.

## Reference Guides (Load Only When Needed)

- [references/commands.md](./references/commands.md): Complete CLI subcommands, flags, and JSON payload schemas.
- [references/gee_code_contract.md](./references/gee_code_contract.md): Mandatory `gee_main()` contract, XML `<RESULT>` schema, `geemap.Map`, and debugging guidelines.
- [references/dag_and_workflows.md](./references/dag_and_workflows.md): Mermaid DAG rules, DAG/reasoning-to-code guidelines, datasets/AOI/period schema, and `QuestionRecord` format.
- [references/factuality_and_sensitivity.md](./references/factuality_and_sensitivity.md): Factuality auditing rubric and parameter sensitivity sweep workflow.
