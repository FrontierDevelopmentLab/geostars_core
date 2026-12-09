# GEE Python Script & `<RESULT>` Output Contract

Every custom Google Earth Engine Python script generated for `./scripts/gee exec run` MUST follow these rules so results remain debuggable, reproducible, and machine-parseable by downstream analysis and validation pipelines.

## Mandatory Script Structure

1. **Entrypoint function `gee_main`**:
   - Encapsulate all Earth Engine computation inside `def gee_main(...) -> tuple[str, geemap.Map]:`.
   - Do **not** invoke `gee_main()` at module top level; the container runner imports/executes the script and calls `gee_main()` directly.
   - To enable clean sensitivity analysis, expose key tunable numeric thresholds/constants as optional keyword parameters with defaults (e.g., `def gee_main(cloud_threshold: float = 20.0, ndvi_cutoff: float = 0.3)`), or define them as clear top-level/local numeric assignments.

2. **Authentication & Initialization**:
   - **Never** call `ee.Authenticate()` or `ee.Initialize()` inside the script. The container runtime initializes Earth Engine automatically using `GEEBackendProvider` before calling `gee_main()`.

3. **Visualization Object (`geemap.Map`)**:
   - Construct a `geemap.Map` object centered on the AOI with informative styled layers (AOI boundary, intermediate/final raster layers) and return it as the second element of the tuple: `return result_xml, m`.
   - When `--save-map <path.html>` is passed to `./scripts/gee exec run`, the runner exports this map to standalone HTML inside `/workspace`.

4. **Standardized XML `<RESULT>` Output Format**:
   - Return a string containing one `<RESULT>` block per output quantity:
     ```xml
     <RESULT>
       <VARIABLE_NAME>flooded_area</VARIABLE_NAME>
       <VALUE>123.45</VALUE>
       <UNITS>km^2</UNITS>
     </RESULT>
     ```
   - Use meaningful snake_case `VARIABLE_NAME` identifiers (e.g., `flooded_area`, `average_ndvi`, `forest_cover_percentage`).
   - Always include explicit `<UNITS>` (`km^2`, `m`, `percentage`, `dimensionless`, `degC`, etc.) and document measurement units in comments.
   - If the question asks for multiple quantities, emit one `<RESULT>...</RESULT>` block per quantity in the same string.
   - Verify raw values are materialized Python numbers/strings (via `.getInfo()`), never unevaluated `ee.ComputedObject` reprs or `None`.

5. **Error Handling**:
   - Do **not** wrap the pipeline in broad `try/except` blocks that swallow errors.
   - Any invalid check or empty result (e.g., empty `ImageCollection`, `None` from `.reduceRegion().get(...)`) MUST raise `ValueError("descriptive reason")` rather than silently printing a warning or returning `None`.

6. **Dataset Constraints**:
   - If the user provides an explicit list of allowed GEE datasets, use only datasets from that list (you do not need to use all of them).
   - Always verify band names, scaling factors (e.g., `0.0001` for MODIS NDVI or Sentinel-2 reflectance), and date coverage via `./scripts/gee catalogue metadata` and `./scripts/gee catalogue availability`.

## Iterative Error-Fixing Guidelines (Agent Loop)

When `./scripts/gee exec run` returns `"status": "error"`:

1. Read `error` and `traceback` carefully and preserve the original script structure, changing only what is needed to resolve the root cause.
2. **Memory / timeout / computation-size errors** (`User memory limit exceeded`, `Computation timed out`, `Too many pixels`):
   - Prefer legitimate GEE optimizations first (`scale` matching sensor resolution, `maxPixels=1e12`, `bestEffort=True` where scientifically appropriate, pre-selecting bands before `.median()`, filtering bounds/dates early).
   - If the fix still requires reducing spatial or temporal extent solely to test execution, document clearly in your response that the extent was reduced for testing purposes.
3. If fixing the error changes the computation steps or datasets used, update the Mermaid DAG as well and re-validate with `./scripts/gee dag validate`.
4. Record the fix history (attempt number, original error, explanation of fix) when persisting to a `QuestionRecord`.
