# Detailed 8-Step Validation Reference

All eight validation components (seven `geostars-*` MCP servers + Step 8 `geostars-litwebreview`
skill) emit canonical `ComponentResult` dictionaries:

```json
{
  "component": "<step>",
  "status": "pass | warn | fail | skip | error",
  "findings": [
    {
      "check_id": "INT-02",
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

## Canonical Check-ID Taxonomy (`^[A-Z]{3}-\d{2}$`)

Every component reserves `<PREFIX>-00` for component-level `skipped` findings (`INT-00`,
`SAN-00`, `CMP-00`, `FRM-00`, `REP-00`, `FAC-00`, `SEN-00`, `LIT-00`):

- **Integrity (`INT`)**: `INT-01` `non_empty`, `INT-02` `acyclicity`, `INT-03` `connectivity`,
  `INT-04` `orphan_nodes`, `INT-05` `dataset_roots`, `INT-06` `has_leaves`,
  `INT-07` `type_mismatch`, `INT-08` `abstract_leakage`.
- **Sanity (`SAN`)**: `SAN-01` `scope_check`, `SAN-02` `extraction`, `SAN-03` `dataset_exists`,
  `SAN-04` `bands_valid`, `SAN-05` `imagery_available`.
- **Compatibility (`CMP`)**: `CMP-01` `dataset_appropriateness`, `CMP-02` `operation_ordering`,
  `CMP-03` `missing_steps`, `CMP-04` `domain_concerns`, `CMP-05` `llm_assessment`.
- **Formulas (`FRM`) & Inline Arithmetic (`MTH`)**: `FRM-01` `index_known`/`no_indices`,
  `FRM-02` `index_unknown`, `FRM-03` `formula_bands`, `FRM-04` `unit_conversion`,
  `MTH-01` `calculation_replication`, `MTH-02` `operation_appropriateness`.
- **Replication (`REP`)**: `REP-01` `agent_execution`, `REP-02..REP-06` `truth_table`
  (`replicated_correctly`, `detected_incorrect`, `failed_replicate_false`,
  `replicated_a_false`, `failed_replicate_truth`), `REP-07` `result_extraction`,
  `REP-08` `ground_truth`/`ground_truth_step`, `REP-09` `final_answer`,
  `REP-10` `candidate_replication_match`.
- **Factuality (`FAC`)**: `FAC-01` `code_inspection`, `FAC-02` `weak_points`,
  `FAC-03` `llm_inspection`.
- **Sensitivity (`SEN`)**: `SEN-01` `baseline`, `SEN-02` `temporal_shift_perturbation`,
  `SEN-03` `spatial_shift_perturbation`, `SEN-04` `threshold_variation_perturbation`,
  `SEN-05` `dataset_substitution_perturbation`, `SEN-06` `bounds_check`,
  `SEN-07` `variance_check`, `SEN-08` `convergence_check`, `SEN-09` `no_results`,
  `SEN-10` custom perturbation axis.
- **Literature & Web Review (`LIT`)**: `LIT-01` `answer_comparability`,
  `LIT-02` `source_coverage`, `LIT-03` `quantitative_concordance`,
  `LIT-04` `qualitative_consensus`, `LIT-05` `validation_triangulation`,
  `LIT-06` `contradiction_flag`, `LIT-07` `source_verification`.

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

## 4. `geostars-formulas` (includes inline arithmetic checks)
- `check_formulas(question, graph_raw, code=None, response_text=None, check_arithmetic=True)`
  - Validates spectral indices (`NDVI`, `NDWI`, `EVI`, `NBR`, `NDBI`, `SAVI`), band
    identifiers in Python/JS code, unit conversions (`kelvin_to_celsius`, `m2_to_km2`,
    `reflectance_scaling`), safe-AST arithmetic verification (`calculation_replication`, `MTH-01`),
    and `mean`-with-outlier hints (`operation_appropriateness`, `MTH-02`).
- `check_arithmetic(response_text)` -> standalone inline arithmetic check.
- `list_reference_formulas()` -> inspects reference tables.

## 5. `geostars-replication`
- `prepare_replication(question, graph_raw)` -> returns the independent execution brief.
- Independently implement and execute the Mermaid DAG on Google Earth Engine (using the
  `geostars-gee-analysis` skill `./scripts/gee exec run --file <rep_script.py>`) without reusing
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
     `geostars-gee-analysis` (`./scripts/gee exec run` or `./scripts/gee sensitivity run`).
  3. Call `evaluate_sensitivity(baseline_value=..., axis_results={...}, tolerance=0.15)` to
     compute `bounds_check`, `variance_check` (CV), and `convergence_check`.

## 8. `geostars-litwebreview` (Skill)
- Runs **after Steps 1–7** so external literature and web evidence can be compared against both
  the candidate EO answer **and** every prior validation finding/caveat.
- Uses the installed `geostars-litwebreview` skill (`./scripts/litreview`):
  1. Run `./scripts/litreview prepare --state ./validation_out/validation_state.json --output ./validation_out/litwebreview_context.json`
     to pull candidate numeric claims, datasets/dates, and Steps 1–7 outcomes/caveats.
  2. Run `./scripts/litreview search --query "<topic>" --sources openalex,arxiv,crossref --output ./validation_out/scholarly_hits.json`
     for keyless peer-reviewed journal and arXiv results.
  3. Run live web searches via the host coding agent across **government & space agencies**
     (Copernicus EMS, ESA, NASA, USGS, NOAA, national agencies, IPCC/UN), **scientific
     community reports**, **reputable news**, and any other relevant web sources.
  4. Merge curated sources (explicitly classifying `comparability` and `mismatch_dimensions`
     for `LIT-01`), quantitative comparisons, Steps 1–7 triangulation notes, and any
     contradictions into `./validation_out/litwebreview_evidence.json`.
  5. Run `./scripts/litreview evaluate --evidence-file ./validation_out/litwebreview_evidence.json --state ./validation_out/validation_state.json --output ./validation_out/step8_litwebreview.json --markdown-output ./validation_out/litwebreview_report.md`
     to emit canonical `LIT-00..LIT-07` `ComponentResult` JSON and a Markdown bibliography.
  6. Pass `step8_litwebreview.json` to `./scripts/valreport finish-step --state ./validation_out/validation_state.json --step litwebreview --result-file ./validation_out/step8_litwebreview.json`.
