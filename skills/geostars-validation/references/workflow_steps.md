# Detailed 7-Step Validation Reference

All seven MCP servers emit canonical `ComponentResult` dictionaries:

```json
{
  "component": "<step>",
  "status": "pass | warn | fail | skip | error",
  "findings": [
    {
      "check_name": "<name>",
      "status": "pass | warn | fail | skip",
      "severity": "info | warning | critical",
      "message": "<explanation>",
      "details": {}
    }
  ],
  "corrections": [],
  "metadata": {}
}
```

## 1. `geostars-integrity`
- `check_integrity(graph_raw, check_abstract=False)`
  - Checks: `non_empty`, `acyclicity`, `connectivity`, `orphan_nodes`, `dataset_roots`,
    `has_leaves`, `type_mismatch` (INT-07), optional `abstract_leakage`.
- `prepare_graph_fix(graph_raw, issues, round_number=1)`
  - Use when `status == "fail"`. Repair the Mermaid DAG, record the round via
    `./scripts/valreport record-correction`, and re-run `check_integrity` (up to 2 rounds).
  - Pass the corrected graph to `./scripts/valreport finish-step --corrected-graph-file ...`
    and to Steps 2–7.

## 2. `geostars-sanity`
- `prepare_sanity(question, graph_raw)` -> returns EO scope status (`SAN-01`) and
  deterministic dataset/date/band hints.
- Refine the list of `{dataset, date_periods: [{from, to}], aois: [{north_west, south_east}], bands: [...]}`
  entries using your own understanding of the question and DAG.
- `verify_sanity(question, graph_raw, extractions=..., check_stac=True, check_availability=True)`
  -> checks STAC catalog existence, band names, and live GEE imagery counts. Retain
  `metadata` for Step 3.

## 3. `geostars-compatibility`
- `prepare_compatibility(question, graph_raw, sanity_metadata=...)` -> returns deterministic
  ordering/cloud-masking hints and the 4 scientific criteria (`dataset_appropriateness`,
  `operation_ordering`, `missing_steps`, `domain_concerns`).
- Produce concise, scientifically grounded findings (`[{check, severity, message}]`) and pass
  them to `evaluate_compatibility(findings=..., summary=...)`.

## 4. `geostars-formulas` (includes Step 8 arithmetic checks)
- `check_formulas(question, graph_raw, code=None, response_text=None, check_arithmetic=True)`
  - Validates spectral indices (`NDVI`, `NDWI`, `EVI`, `NBR`, `NDBI`, `SAVI`), band
    identifiers in Python/JS code, unit conversions (`kelvin_to_celsius`, `m2_to_km2`,
    `reflectance_scaling`), safe-AST arithmetic verification (`calculation_replication`), and
    `mean`-with-outlier hints (`operation_appropriateness`).
- `check_arithmetic(response_text)` -> standalone Step 8 check.
- `list_reference_formulas()` -> inspects reference tables.

## 5. `geostars-replication`
- `prepare_replication(question, graph_raw)` -> returns the independent execution brief.
- Independently implement and execute the Mermaid DAG on Google Earth Engine (using the
  `gee-analysis` skill `./scripts/gee exec run --file <rep_script.py>`) without reusing
  numbers from the candidate answer.
- `evaluate_replication(replicated_output=..., ground_truth=..., response_text=..., tolerance=0.1, execution_error=None)`
  - Extracts numbers from `<RESULT>` XML blocks first, then falls back to regex.
  - Compares against `ground_truth` (`steps`, `final_qa`) and computes the 3-way Truth Table
    (`REP-02..REP-06`) when both `ground_truth` and `response_text` are present, or direct
    candidate-vs-replicated matching when only `response_text` is present.
  - Retain `metadata` (especially `baseline_value`, `has_runnable_code`, and `truth_table`)
    for Steps 6 and 7.

## 6. `geostars-factuality`
- Runs **independently** whether Step 5 passed, warned, failed, or was skipped.
- `prepare_factuality(question, graph_raw, code=..., replication_metadata=...)` -> runs static
  AST/regex risk scans and formats the `FAC-01` (`code_inspection`) and `FAC-02`
  (`weak_points`) review prompt.
- Audit the code and DAG for logical bugs and weak points, then submit findings to
  `evaluate_factuality(findings=..., summary=...)`.

## 7. `geostars-sensitivity`
- Runs **independently** whenever satisfactory runnable GEE code is available (either the
  candidate script or the independently replicated script from Step 5).
- If no satisfactory runnable code is available (e.g., syntax/runtime errors prevented
  execution or no executable GEE code exists), skip cleanly:
  - Call `evaluate_sensitivity(unavailable_reason="No satisfactory runnable GEE code available.")`
    or `./scripts/valreport skip-step --step sensitivity --reason "..."`.
- Otherwise:
  1. Call `generate_perturbations(graph_raw, alt_datasets=...)`.
  2. For each applicable perturbation axis (`temporal_shift`, `spatial_shift`,
     `threshold_variation`, `dataset_substitution`), adapt and run the GEE script via
     `gee-analysis` (`./scripts/gee exec run` or `./scripts/gee sensitivity run`).
  3. Call `evaluate_sensitivity(baseline_value=..., axis_results={...}, tolerance=0.15)` to
     compute `bounds_check`, `variance_check` (CV), and `convergence_check`.
