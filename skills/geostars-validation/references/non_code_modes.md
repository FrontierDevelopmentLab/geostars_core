# Non-Code Validation Modes & MCP Server Contracts

`geostars-validation` supports three dedicated non-code validation profiles plus an optional
independent GEE empirical oracle (`--include-oracle`), backed by three local containerized MCP
servers (`geostars-claims`, `geostars-citations`, `geostars-grounding`) alongside prose-aware
`geostars-formulas`, `geostars-compatibility`, and the `geostars-litwebreview` skill.

## 1. Mode Selection (`--mode`)

| Flag Value | Trigger / Use Case | Active Steps |
| :--- | :--- | :--- |
| `gee_pipeline` *(default)* | GEE script / `QuestionRecord` + Mermaid DAG | `integrity`, `sanity`, `compatibility`, `formulas`, `replication`, `factuality`, `sensitivity`, `litwebreview` |
| `literature_synthesis` | Web/paper synthesis or RAG answer (citations/DOIs/URLs) | `claims`, `citations`, `entailment`, `formulas`, `litwebreview`, `[oracle]`, `calibration` |
| `conceptual_eo` | Parametric/conceptual EO explanation or DAG-only proposal | `[integrity if DAG]`, `physics`, `formulas`, `compatibility`, `litwebreview`, `[oracle]`, `calibration` |
| `tool_trace` | Non-GEE agentic / API tool trace (`eve_agentic`, GloFAS, CSV/API) | `tool_trace`, `claims`, `formulas`, `litwebreview`, `[oracle]`, `calibration` |
| `auto` | Infers mode automatically from `--code-file`, `--tool-trace-file`, `--sources-file`, citations in `--answer-file`, or `--graph-file`. | Resolved dynamically and returned in `valreport init` JSON. |

## 2. New MCP Servers & Check IDs

### `geostars-claims` (`network = "none"`)
- **`check_claims(question, answer_text)` → `claims` (`CLM-00..04`)**
  - `CLM-01` `claim_extraction`: extracts quantitative claims & canonical EO units.
  - `CLM-02` `internal_consistency`: checks out-of-range percentages (ignoring relative growth/change) and conflicting values for the same metric.
  - `CLM-03` `physical_bounds`: checks EO physical ranges (`NDVI`/`NDWI`/`NBR`/`NDBI` in `[-1, 1]`, `dNBR` in `[-2, 2]`, albedo/emissivity in `[0, 1]`, LST in `[-95, 90] °C` / `[175, 365] K`, non-negative absolute areas).
  - `CLM-04` `scope_completeness`: verifies numeric claims include temporal or spatial/method context.
- **`check_eo_physics(question, answer_text, findings=None)` & `list_eo_missions(mission=None)` → `physics` (`PHY-00..04`)**
  - `PHY-01` `mission_temporal_validity`: validates cited years against operational spans of 18 curated EO missions (Sentinel-1/2/3/5P, Landsat 5–9, MODIS, VIIRS, GRACE/GRACE-FO, ICESat-2, SMAP, SRTM static 2000, ERA5, CHIRPS, GPM).
  - `PHY-02` `sensor_capability_validity`: flags impossible sensor modalities (e.g., Sentinel-2 thermal/LST, Sentinel-1 optical NDVI).
  - `PHY-03` `band_wavelength_resolution`: checks native spatial resolutions (when downscaling/pan-sharpening is not mentioned) and sensor-specific band names.
  - `PHY-04` `eo_physics_assessment`: optional host-agent physics findings.
- **`prepare_calibration(question, answer_text, prior_results=None)` & `evaluate_calibration(answer_text="", findings=None, prior_results=None, summary="")` → `calibration` (`CAL-00..04`)**
  - `CAL-01` `uncertainty_disclosure`, `CAL-02` `scope_caveat_transparency`, `CAL-03` `abstention_appropriateness`, `CAL-04` `calibration_assessment`.

### `geostars-citations` (`network = "bridge"`)
- **`verify_citations(answer_text, sources=None, verify_online=True, timeout_s=10.0)` → `citations` (`CIT-00..04`)**
  - `CIT-01` `citation_extraction`: extracts normalized DOIs, arXiv IDs, URLs, and author-year citations.
  - `CIT-02` `doi_arxiv_verification`: verifies DOIs against CrossRef (with OpenAlex fallback) and arXiv IDs via arXiv Atom XML (or syntax-only when `verify_online=False`).
  - `CIT-03` `url_verification`: checks URL format and optional HTTP reachability.
  - `CIT-04` `citation_metadata_integrity`: checks publication-year mismatches (`>= 2` yrs), malformed identifiers, and unlinked author-year-only citations.
- **`prepare_entailment(question, answer_text, citations_result=None, sources=None)` & `evaluate_entailment(findings, summary="")` → `entailment` (`ENT-00..04`)**
  - `ENT-01` `claim_support`, `ENT-02` `scope_faithfulness`, `ENT-03` `misattribution_or_fabrication`, `ENT-04` `entailment_assessment`.

### `geostars-grounding` (`network = "none"`)
- **`prepare_tool_trace(question, answer_text, tool_trace)` & `evaluate_tool_trace(question, answer_text, tool_trace, findings=None, summary="")` → `tool_trace` (`TLC-00..04`)**
  - `TLC-01` `tool_selection_adequacy`, `TLC-02` `tool_parameter_sanity` (lat/lon bounds, inverted bboxes, `start_date > end_date`), `TLC-03` `tool_output_faithfulness` (numeric reconciliation against raw tool payloads), `TLC-04` `silent_failure_masking` (flags errored/empty tool outputs followed by confident unhedged numbers).
- **`prepare_oracle(question, answer_text)` & `evaluate_oracle(answer_text, oracle_output="", tolerance=0.15, execution_error=None, unavailable_reason=None)` → `oracle` (`ORC-00..03`)**
  - `ORC-00` `skipped`, `ORC-01` `computability_assessment`, `ORC-02` `oracle_execution`, `ORC-03` `oracle_concordance` (unit-normalized candidate-vs-GEE empirical comparison).
