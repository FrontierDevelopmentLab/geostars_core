---
layout: default
title: Multi-Mode Validation Reference
kicker: Validation Framework
nav_id: validation
math: true
---

# GeoSTARS Multi-Mode Validation Framework (`geostars-validation`) — Detailed Reference

This document provides a comprehensive technical and scientific reference for the GeoSTARS Earth Observation (EO) validation framework. It covers the system architecture, shared data contracts, **all four validation modes and every ordered step within each mode**, and the **complete catalog of all 96 canonical validation checks (`CHECK_CATALOG`)** across 15 validation components — explaining for every check **what is validated** and **how it is implemented** across `geostars_core.validation`, the ten local `geostars-*` Model Context Protocol (MCP) servers, and the containerized `geostars-validation`, `geostars-litwebreview`, and `geostars-gee-analysis` skills.

---

## Table of Contents

1. [Purpose, Design Principles & Architecture](#1-purpose-design-principles--architecture)
   - [1.1 Core Design Principles](#11-core-design-principles)
   - [1.2 Repository & Component Layout](#12-repository--component-layout)
   - [1.3 Container Isolation & Network Matrix](#13-container-isolation--network-matrix)
   - [1.4 Shared Data Contracts & Status Aggregation](#14-shared-data-contracts--status-aggregation)
2. [The Four Validation Modes & Step-by-Step Workflows](#2-the-four-validation-modes--step-by-step-workflows)
   - [2.1 Mode Overview & Automatic Mode Selection (`--mode auto`)](#21-mode-overview--automatic-mode-selection---mode-auto)
   - [2.2 Mode 1: `gee_pipeline` — GEE Pipeline (8-Step Code + DAG Audit)](#22-mode-1-gee_pipeline--gee-pipeline-8-step-code--dag-audit)
   - [2.3 Mode 2: `literature_synthesis` — Literature & Web Synthesis Audit](#23-mode-2-literature_synthesis--literature--web-synthesis-audit)
   - [2.4 Mode 3: `conceptual_eo` — Conceptual & Scientific EO Audit](#24-mode-3-conceptual_eo--conceptual--scientific-eo-audit)
   - [2.5 Mode 4: `tool_trace` — Agentic / API Tool-Trace Audit](#25-mode-4-tool_trace--agentic--api-tool-trace-audit)
   - [2.6 Optional Cross-Mode Step: Independent GEE Oracle (`--include-oracle`)](#26-optional-cross-mode-step-independent-gee-oracle---include-oracle)
3. [Complete Catalog of All Validations & Check Codes (`CHECK_CATALOG`)](#3-complete-catalog-of-all-validations--check-codes-check_catalog)
   - [3.1 Check-ID Taxonomy & Resolution Rules](#31-check-id-taxonomy--resolution-rules)
   - [3.2 `INT` — DAG Structural Integrity (`INT-00`..`INT-08`)](#32-int--dag-structural-integrity-int-00int-08)
   - [3.3 `SAN` — EO Scope, STAC Catalog & Live Availability (`SAN-00`..`SAN-05`)](#33-san--eo-scope-stac-catalog--live-availability-san-00san-05)
   - [3.4 `CMP` — Scientific Coherence & Domain Compatibility (`CMP-00`..`CMP-05`)](#34-cmp--scientific-coherence--domain-compatibility-cmp-00cmp-05)
   - [3.5 `FRM` & `MTH` — Spectral Formulas, Units & Inline Arithmetic (`FRM-00`..`FRM-04`, `MTH-01`..`MTH-02`)](#35-frm--mth--spectral-formulas-units--inline-arithmetic-frm-00frm-04-mth-01mth-02)
   - [3.6 `REP` — Independent GEE Replication & Truth Table (`REP-00`..`REP-10`)](#36-rep--independent-gee-replication--truth-table-rep-00rep-10)
   - [3.7 `FAC` — Code & Pipeline Factuality (`FAC-00`..`FAC-03`)](#37-fac--code--pipeline-factuality-fac-00fac-03)
   - [3.8 `SEN` — Multi-Axis Perturbation Sensitivity (`SEN-00`..`SEN-10`)](#38-sen--multi-axis-perturbation-sensitivity-sen-00sen-10)
   - [3.9 `LIT` — External Literature & Web Triangulation (`LIT-00`..`LIT-07`)](#39-lit--external-literature--web-triangulation-lit-00lit-07)
   - [3.10 `CLM` — Quantitative Claims & EO Physical Bounds (`CLM-00`..`CLM-04`)](#310-clm--quantitative-claims--eo-physical-bounds-clm-00clm-04)
   - [3.11 `CIT` — Bibliographic & URL Citation Verification (`CIT-00`..`CIT-04`)](#311-cit--bibliographic--url-citation-verification-cit-00cit-04)
   - [3.12 `ENT` — Claim-to-Source Entailment (`ENT-00`..`ENT-04`)](#312-ent--claim-to-source-entailment-ent-00ent-04)
   - [3.13 `PHY` — EO Mission & Sensor Physics (`PHY-00`..`PHY-04`)](#313-phy--eo-mission--sensor-physics-phy-00phy-04)
   - [3.14 `CAL` — Epistemic Calibration & Transparency (`CAL-00`..`CAL-04`)](#314-cal--epistemic-calibration--transparency-cal-00cal-04)
   - [3.15 `TLC` — Agentic / API Tool-Trace Grounding (`TLC-00`..`TLC-04`)](#315-tlc--agentic--api-tool-trace-grounding-tlc-00tlc-04)
   - [3.16 `ORC` — Independent GEE Empirical Oracle (`ORC-00`..`ORC-03`)](#316-orc--independent-gee-empirical-oracle-orc-00orc-03)
4. [Orchestration CLI (`./scripts/valreport`) & HTML Deliverable Bundle](#4-orchestration-cli-scriptsvalreport--html-deliverable-bundle)

---

## 1. Purpose, Design Principles & Architecture

Earth Observation question-answering (EOQA) systems produce answers across radically different execution modalities: runnable Google Earth Engine (GEE) Python scripts paired with abstract workflow DAGs, RAG/web literature syntheses citing peer-reviewed papers and space-agency reports, parametric conceptual explanations from foundation models, and multi-step agentic tool traces querying external APIs (such as ESA Earth Virtual Expert MCPs or GloFAS flood forecasts).

Applying a code-only audit to a literature synthesis — or applying only citation checks to an executable GEE pipeline — leaves major blind spots. GeoSTARS solves this through a **unified multi-mode validation architecture** orchestrated by `geostars-validation`.

### 1.1 Core Design Principles

1. **Mode-Appropriate Validation Profiles**: Four dedicated `ValidationMode` profiles (`gee_pipeline`, `literature_synthesis`, `conceptual_eo`, `tool_trace`) select only the validation steps appropriate to the candidate's modality, while still emitting uniform `ValidationFinding`, `ComponentResult`, and `ValidationPipelineResult` payloads.
2. **Strict Separation of Deterministic Mechanics vs. Semantic Reasoning**:
   - **Inside Docker containers (zero LLM SDKs / zero LLM API keys)**: Graph parsing and cycle/connectivity checks, Python AST static analysis and safe arithmetic evaluation, unit-aware claim extraction, offline EO mission/sensor physics tables, GEE STAC catalog and `ee.ImageCollection` availability queries, CrossRef/OpenAlex/arXiv citation resolution, DAG perturbation generation, coefficient-of-variation statistics, and HTML rendering run deterministically inside isolated containers.
   - **Host coding agent**: Semantic scientific coherence judgements (`compatibility`), code logic review (`factuality`), source-to-claim reading comprehension (`entailment`), epistemic calibration nuance (`calibration`), live multi-tier web search (`litwebreview`), and independent GEE script authoring (`replication`, `oracle`) are performed by the host coding agent guided by structured `prepare_*` rubrics and validated back into strict schemas via `evaluate_*` tools.
3. **Non-Branching Ordered Execution**: Every active step in a selected validation mode executes in strict sequence regardless of whether an earlier step passed, warned, or failed. Steps are skipped (`ValidationStatus.SKIP`, `<PREFIX>-00`) *only* when a required input or capability is genuinely absent (e.g., no runnable code available for `sensitivity`, offline environment for `litwebreview`, or a non-satellite policy question for `oracle`).
4. **Canonical `XXX-NN` Check Taxonomy**: Every atomic finding across all modes resolves deterministically via `geostars_core.validation.check_catalog.resolve_check_id()` to one of **96 canonical codes** (`INT-00..08`, `SAN-00..05`, `CMP-00..05`, `FRM-00..04`, `MTH-01..02`, `REP-00..10`, `FAC-00..03`, `SEN-00..10`, `LIT-00..07`, `CLM-00..04`, `CIT-00..04`, `ENT-00..04`, `PHY-00..04`, `CAL-00..04`, `TLC-00..04`, `ORC-00..03`).
5. **Live Atomic HTML Reporting**: `./scripts/valreport` persists `validation_state.json` and regenerates `validation_report.html` and top-level `index.html` via atomic `os.replace` writes (aligned to host bind-mount UID/GID with `0o644` permissions) before and after every step, culminating in three cross-linked HTML deliverables (`validation_report.html`, `question_report.html`, and `index.html`).

### 1.2 Repository & Component Layout

```text
src/geostars_core/validation/               # Shared core library (Pydantic v2 + stdlib)
├── models.py                               # ValidationStatus (.rank), QuestionSpec, CandidateAnswer, ValidationReport
├── base.py                                 # Extensible AnswerValidator & DefaultReportAggregator ABCs
├── runner.py                               # ValidatorRegistry & CompositeValidationRunner
├── check_catalog.py                        # Canonical 96-entry CHECK_CATALOG, CheckSpec & resolve_check_id()
├── pipeline_models.py                      # ValidationMode, VALIDATION_MODE_STEPS, resolve_mode_steps(),
│                                           # infer_validation_mode(), Severity, ValidationFinding, ComponentResult,
│                                           # GroundTruth, CorrectionEvent, ValidationPipelineResult
├── eo_missions.py                          # Offline 18-mission EO_MISSION_CATALOG & 9-metric EO_PHYSICAL_BOUNDS
├── graph.py                                # Lenient ValidationMermaidGraph parser (retains cycles/orphans)
└── extraction.py                           # <RESULT> XML-priority + regex numeric extractor & tolerance helper

mcp_servers/                                # 10 local containerized stdio validation MCP servers
├── geostars-integrity/                     # INT-00..08: Mermaid DAG structure & repair brief
├── geostars-sanity/                        # SAN-00..05: EO scope, GEE STAC catalog/bands & live availability
├── geostars-compatibility/                 # CMP-00..05: 4-criterion EO scientific coherence (DAG + prose)
├── geostars-formulas/                      # FRM-00..04 + MTH-01..02: Spectral indices, units & safe-AST math
├── geostars-replication/                   # REP-00..10: Independent GEE brief, matching & 3-way truth table
├── geostars-factuality/                    # FAC-00..03: Static regex/AST code risk scan & logic/weak-point rubric
├── geostars-sensitivity/                   # SEN-00..10: 4-axis DAG perturbations & bounds/CV/convergence stats
├── geostars-claims/                        # CLM-00..04, PHY-00..04, CAL-00..04: Claims, EO physics & calibration
├── geostars-citations/                     # CIT-00..04, ENT-00..04: CrossRef/OpenAlex/arXiv/HTTP & entailment
└── geostars-grounding/                     # TLC-00..04, ORC-00..03: Tool-trace audit & GEE empirical oracle

skills/                                     # Containerized agentskills.io skills
├── geostars-validation/                    # Multi-mode orchestrator, LiveValidationState & 3 HTML renderers (./scripts/valreport)
├── geostars-litwebreview/                  # Keyless OpenAlex/arXiv/CrossRef search & LIT-00..07 evaluator (./scripts/litreview)
└── geostars-gee-analysis/                           # Headless GEE execution, catalog/STAC & parameter sweeps (./scripts/gee)
```

### 1.3 Container Isolation & Network Matrix

Every MCP server and skill runs in its own Docker container built from `geostars-core:base`. Network access and credential mounts follow least-privilege isolation:

| Component | Kind | Step(s) Served | Network | Credentials / Mounts | Exposed Tools / CLI |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `geostars-integrity` | MCP (`stdio`) | `integrity` | `none` | None | `check_integrity`, `prepare_graph_fix` |
| `geostars-sanity` | MCP (`stdio`) | `sanity` | `bridge` | GEE env + `~/.config/earthengine:ro`, `~/.config/gcloud:ro` | `prepare_sanity`, `verify_sanity` |
| `geostars-compatibility` | MCP (`stdio`) | `compatibility` | `none` | None | `prepare_compatibility`, `evaluate_compatibility` |
| `geostars-formulas` | MCP (`stdio`) | `formulas` | `none` | None | `check_formulas`, `check_arithmetic`, `list_reference_formulas` |
| `geostars-replication` | MCP (`stdio`) | `replication` | `none` | None *(GEE runs via `geostars-gee-analysis`)* | `prepare_replication`, `evaluate_replication` |
| `geostars-factuality` | MCP (`stdio`) | `factuality` | `none` | None | `prepare_factuality`, `evaluate_factuality` |
| `geostars-sensitivity` | MCP (`stdio`) | `sensitivity` | `none` | None *(GEE runs via `geostars-gee-analysis`)* | `generate_perturbations`, `evaluate_sensitivity` |
| `geostars-claims` | MCP (`stdio`) | `claims`, `physics`, `calibration` | `none` | None | `check_claims`, `check_eo_physics`, `list_eo_missions`, `prepare_calibration`, `evaluate_calibration` |
| `geostars-citations` | MCP (`stdio`) | `citations`, `entailment` | `bridge` | None *(keyless CrossRef/OpenAlex/arXiv + HTTP)* | `verify_citations`, `prepare_entailment`, `evaluate_entailment` |
| `geostars-grounding` | MCP (`stdio`) | `tool_trace`, `oracle` | `none` | None *(GEE runs via `geostars-gee-analysis`)* | `prepare_tool_trace`, `evaluate_tool_trace`, `prepare_oracle`, `evaluate_oracle` |
| `geostars-litwebreview` | Skill | `litwebreview` | `bridge` | `mount_cwd = true` *(keyless scholarly APIs)* | `./scripts/litreview` (`prepare`, `search`, `evaluate`) |
| `geostars-validation` | Skill | Orchestrator | `none` | `mount_cwd = true` | `./scripts/valreport` (`init`, `start-step`, `finish-step`, `skip-step`, `record-correction`, `finalize`, ...) |
| `geostars-gee-analysis` | Skill | GEE Execution | `bridge` | `mount_cwd = true` + GEE credentials | `./scripts/gee` (`exec run`, `sensitivity run`, `catalog`, ...) |

### 1.4 Shared Data Contracts & Status Aggregation

All 15 validation components return a canonical `ComponentResult` (`src/geostars_core/validation/pipeline_models.py`) containing zero or more `ValidationFinding` records:

- **`ValidationFinding`**:
  - `component`: Component identifier (e.g., `"integrity"`, `"claims"`, `"litwebreview"`).
  - `check_id`: Auto-resolved via `@model_validator(mode="after")` calling `resolve_check_id(component, check_name, explicit_id=...)` to enforce `^[A-Z]{3}-\d{2}$`.
  - `check_name`: Machine-readable check key (e.g., `"acyclicity"`, `"physical_bounds"`).
  - `severity`: `Severity.INFO` (`"info"`), `Severity.WARNING` (`"warning"`), or `Severity.CRITICAL` (`"critical"`).
  - `status`: `ValidationStatus.PASS`, `WARN`, `FAIL`, `SKIP`, or `ERROR`.
  - `message` & optional `details` dictionary.
- **Component Status Aggregation (`ComponentResult.from_findings()`)**:
  1. Any finding with `severity == CRITICAL` or `status == FAIL` $\implies$ component `status = FAIL`.
  2. Else any finding with `severity == WARNING` or `status == WARN` $\implies$ component `status = WARN`.
  3. Else if non-empty and *every* finding has `status == SKIP` $\implies$ component `status = SKIP`.
  4. Otherwise $\implies$ component `status = PASS`.
- **Pipeline-Level Status Aggregation (`aggregate_component_status()`)**:
  Computes the worst status across all active components using `ValidationStatus.rank`:
  $$\text{PASS } (0) < \text{SKIP } (1) < \text{WARN } (2) < \text{FAIL } (3) < \text{ERROR } (4)$$

---

## 2. The Four Validation Modes & Step-by-Step Workflows

### 2.1 Mode Overview & Automatic Mode Selection (`--mode auto`)

`ValidationMode` (`src/geostars_core/validation/pipeline_models.py`) defines four workflow profiles, configurable explicitly via `./scripts/valreport init --mode <mode>` or inferred automatically via `--mode auto`:

| Mode (`ValidationMode`) | Display Label | Target Candidate Type | Ordered Active Steps (`resolve_mode_steps()`) |
| :--- | :--- | :--- | :--- |
| **`gee_pipeline`** *(default)* | GEE Pipeline (8-Step Code + DAG Audit) | Candidate includes runnable GEE Python/JS code and/or a `geostars-gee-analysis` `QuestionRecord` with a Mermaid DAG. | `1. integrity` → `2. sanity` → `3. compatibility` → `4. formulas` → `5. replication` → `6. factuality` → `7. sensitivity` → `8. litwebreview` |
| **`literature_synthesis`** | Literature & Web Synthesis Audit | Non-code RAG, literature review, or web-search synthesis citing DOIs, arXiv IDs, URLs, author-year papers, or `--sources-file`. | `1. claims` → `2. citations` → `3. entailment` → `4. formulas` *(prose)* → `5. litwebreview` → *`[oracle]`* → `6. calibration` |
| **`conceptual_eo`** | Conceptual & Scientific EO Audit | Non-code parametric EO explanation, methodology proposal, or standalone Mermaid DAG without runnable code or citations. | *`[integrity if DAG]`* → `1. physics` → `2. formulas` *(prose/DAG)* → `3. compatibility` *(prose/DAG)* → `4. litwebreview` → *`[oracle]`* → `5. calibration` |
| **`tool_trace`** | Agentic / API Tool-Trace Audit | Non-GEE agentic or external API answer accompanied by a structured execution log (`--tool-trace-file`, e.g., `eve_agentic`, GloFAS, REST/CSV tools). | `1. tool_trace` → `2. claims` → `3. formulas` *(prose)* → `4. litwebreview` → *`[oracle]`* → `5. calibration` |

#### Automatic Mode Selection (`infer_validation_mode()`)

When `--mode auto` is passed to `./scripts/valreport init`, `LiveValidationState.create_initial()` evaluates inputs in strict priority order (also auto-extracting any embedded ` ```mermaid ` or `<GRAPH>` block from `answer_text` if `--graph-file` was omitted):

1. **`has_code == True`** (`--code-file` or `python_code` in `--record-file`) $\implies$ **`gee_pipeline`**.
2. **`has_tool_trace == True`** (`--tool-trace-file` non-empty) $\implies$ **`tool_trace`**.
3. **`has_sources == True` OR `_CITATION_HINT_RE` matches `answer_text`** (`https?://`, `10.\d{4,9}/...`, `arXiv:\d{4}.\d{4,5}`, `et al.`, `(YYYY)`, or `[N]`) $\implies$ **`literature_synthesis`**.
4. **`has_graph == True`** (Mermaid DAG present without code, tool trace, or citations) $\implies$ **`conceptual_eo`** *(with `integrity` automatically prepended at Step 1)*.
5. **Fallback** (plain non-code EO prose without citations or tool trace) $\implies$ **`conceptual_eo`**.

```mermaid
flowchart TD
    IN["Candidate Answer + Optional Inputs\n(code, graph, tool_trace, sources)"] --> AUTO{"Mode Selection\n(--mode or auto)"}

    AUTO -->|"has_code / gee_pipeline"| M1["Mode 1: gee_pipeline (8 Steps)"]
    AUTO -->|"has_sources or citations / literature_synthesis"| M2["Mode 2: literature_synthesis (6-7 Steps)"]
    AUTO -->|"prose or DAG-only / conceptual_eo"| M3["Mode 3: conceptual_eo (5-7 Steps)"]
    AUTO -->|"has_tool_trace / tool_trace"| M4["Mode 4: tool_trace (5-6 Steps)"]

    M1 --> G1["1. integrity"] --> G2["2. sanity"] --> G3["3. compatibility"] --> G4["4. formulas"] --> G5["5. replication"] --> G6["6. factuality"] --> G7["7. sensitivity"] --> G8["8. litwebreview"]

    M2 --> L1["1. claims"] --> L2["2. citations"] --> L3["3. entailment"] --> L4["4. formulas (prose)"] --> L5["5. litwebreview"] --> LO["[opt] oracle"] --> L6["6. calibration"]

    M3 --> C0["[if DAG] integrity"] --> C1["1. physics"] --> C2["2. formulas"] --> C3["3. compatibility"] --> C4["4. litwebreview"] --> CO["[opt] oracle"] --> C5["5. calibration"]

    M4 --> T1["1. tool_trace"] --> T2["2. claims"] --> T3["3. formulas (prose)"] --> T4["4. litwebreview"] --> TO["[opt] oracle"] --> T5["5. calibration"]
```

---

### 2.2 Mode 1: `gee_pipeline` — GEE Pipeline (8-Step Code + DAG Audit)

**When used**: Default mode whenever the candidate answer includes an executable Google Earth Engine script (`--code-file`) and/or a `geostars-gee-analysis` `QuestionRecord` (`--record-file`) paired with an abstract Mermaid workflow DAG (`--graph-file` or embedded in `--answer-file`).

**Inputs**: `question`, `graph_raw` (Mermaid flowchart), `code` (Python `gee_main()` or JS GEE script), `answer_text` (`<RESULT>` XML blocks and/or prose), and optional `ground_truth` (`steps` + `final_qa`).

#### Step 1: `integrity` — Structural Mermaid DAG Integrity (`geostars-integrity`)
- **Objective**: Guarantee that the abstract Mermaid workflow graph is a structurally valid, weakly connected, acyclic directed graph where data collections enter at root nodes and analytical outputs exit at leaf nodes, before downstream steps rely on the DAG.
- **Checks Executed**: `INT-01` (`non_empty`), `INT-02` (`acyclicity`), `INT-03` (`connectivity`), `INT-04` (`orphan_nodes`), `INT-05` (`dataset_roots`), `INT-06` (`has_leaves`), `INT-07` (`type_mismatch`), and optionally `INT-08` (`abstract_leakage` when `check_abstract=True`).
- **Execution & Repair Loop**:
  1. Host agent calls `check_integrity(graph_raw, check_abstract=False)`. Inside `geostars_integrity_mcp.logic.check_graph_integrity()`, `parse_validation_mermaid()` leniently parses nodes (`dataset`, `operation`, `result`) and edges without raising on cycles or orphans.
  2. If `status == "fail"` (critical `INT-01`, `INT-02`, or `INT-03`), the host agent calls `prepare_graph_fix(graph_raw, issues, round_number=1)` (up to 2 repair rounds), repairs the Mermaid syntax, logs the repair via `./scripts/valreport record-correction --corrected-graph-file ...`, and re-runs `check_integrity`.
  3. The validated `final_graph` is saved into `LiveValidationState` and passed to Steps 2–7.

#### Step 2: `sanity` — EO Domain Scope, GEE STAC Catalog & Live Imagery Availability (`geostars-sanity`)
- **Objective**: Confirm that the question belongs to Earth Observation (`SAN-01`), every referenced GEE dataset ID actually exists in the official Google Earth Engine STAC catalog (`SAN-03`), every requested spectral band exists on that dataset (`SAN-04`), and live GEE collections contain $>0$ images over the target date window and bounding box (`SAN-05`).
- **Checks Executed**: `SAN-01` (`scope_check`), `SAN-02` (`extraction`), `SAN-03` (`dataset_exists`), `SAN-04` (`bands_valid`), `SAN-05` (`imagery_available`).
- **Execution & Handoff**:
  1. `prepare_sanity(question, graph_raw)` runs `check_eo_scope()` against 23 EO domain keywords and `extract_deterministic_hints()` to pull slash-separated GEE collection IDs, ISO `YYYY-MM-DD` dates, and band tokens (`B4`, `SR_B5`, `ST_B10`, `SCL`, etc.) from the question and DAG.
  2. The host agent refines those hints (filling in geographic bounding boxes `aois: [{north_west: [lon, lat], south_east: [lon, lat]}]` and exact date windows) and calls `verify_sanity(question, graph_raw, extractions=..., check_stac=True, check_availability=True)`.
  3. `geostars-sanity` fetches `https://earthengine-stac.storage.googleapis.com/catalog/<PROVIDER>/<CATALOG_ID>.json` (with in-memory caching) to verify dataset existence and band names, then initializes Earth Engine headlessly (`initialize_gee_headless()`) to run `ee.ImageCollection(dataset_id).filterDate(...).filterBounds(...).size().getInfo()`.
  4. Returned `sanity_metadata` (`extractions`, `dataset_checks`) is passed forward to Step 3.

#### Step 3: `compatibility` — Scientific Coherence & EO Domain Compatibility (`geostars-compatibility`)
- **Objective**: Audit whether the chosen sensors, preprocessing sequence, spatial/temporal scales, and reducers are scientifically sound for the physical phenomenon asked in the question.
- **Checks Executed**: `CMP-01` (`dataset_appropriateness`), `CMP-02` (`operation_ordering`), `CMP-03` (`missing_steps`), `CMP-04` (`domain_concerns`), `CMP-05` (`llm_assessment`).
- **Execution**:
  1. `prepare_compatibility(question, graph_raw, sanity_metadata=...)` runs deterministic DAG structural pre-checks (`_collect_precheck_hints()`): flagging missing dataset source nodes, optical sensors (`Sentinel-2`, `Landsat`, `MODIS`) lacking cloud-masking nodes, and inverted edges where zonal reduction/aggregation (`reduce`, `zonal`, `mean`, `sum`, `area`) precedes `cloud`/`mask`/`filter` nodes.
  2. Guided by those deterministic hints and the Step 2 STAC metadata, the host agent evaluates the four `COMPATIBILITY_CRITERIA` (`CMP-01..04`) and submits structured `{check_id, check, severity, message}` findings to `evaluate_compatibility(findings=..., summary=...)`.

#### Step 4: `formulas` — Spectral Formulas, Band Usage, Unit Conversions & Inline Arithmetic (`geostars-formulas`)
- **Objective**: Deterministically verify spectral index equations, sensor band identifiers in GEE code, physical unit conversion constants, inline mathematical expressions in the prose answer, and statistical reducer appropriateness.
- **Checks Executed**: `FRM-01` (`index_known` / `no_indices`), `FRM-02` (`index_unknown`), `FRM-03` (`formula_bands`), `FRM-04` (`unit_conversion`), `MTH-01` (`calculation_replication`), `MTH-02` (`operation_appropriateness`).
- **Execution**:
  - Single deterministic call: `check_formulas(question, graph_raw, code=code, response_text=answer_text, check_arithmetic=True)`.
  - Matches `NDVI`, `NDWI`, `EVI`, `NBR`, `NDBI`, and `SAVI` against `SPECTRAL_INDICES`; checks that `code` references the required Sentinel-2 (`B8`/`B4`, etc.) or Landsat (`SR_B5`/`SR_B4`, etc.) band tokens (`FRM-03`); verifies `273.15` (Kelvin-to-Celsius), `1e-6`/`1000000`/`pixelArea` ($\text{m}^2 \to \text{km}^2$), and `0.0001`/`0.0000275` reflectance scale factors when triggered by question units (`FRM-04`); evaluates inline `a op b = c` equations via a safe Python AST evaluator (`MTH-01`); and warns when `"mean"` co-occurs with outlier/skew/extreme terms (`MTH-02`).

#### Step 5: `replication` — Independent GEE Execution & 3-Way Truth Table (`geostars-replication` + `geostars-gee-analysis`)
- **Objective**: Independently re-implement and execute the validated Mermaid DAG on live Google Earth Engine data without reusing candidate code or candidate numbers, testing reproducibility and numerical accuracy.
- **Checks Executed**: `REP-01` (`agent_execution`), `REP-02`..`REP-06` (`truth_table`), `REP-07` (`result_extraction`), `REP-08` (`ground_truth` / `ground_truth_step`), `REP-09` (`final_answer`), `REP-10` (`candidate_replication_match`).
- **Execution & Handoff**:
  1. `prepare_replication(question, graph_raw)` emits the clean-room execution brief requiring `<RESULT>` XML outputs.
  2. The host agent writes an independent `gee_main()` script and runs it in the `geostars-gee-analysis` container (`./scripts/gee exec run --file rep_script.py`).
  3. `evaluate_replication(replicated_output=..., ground_truth=..., response_text=..., tolerance=0.1, execution_error=...)` extracts `<RESULT>` XML values (or regex fallback), compares against `ground_truth` (`REP-08`, `REP-09`) and builds the 3-way `(Candidate, Replicated GEE, Ground Truth)` truth table (`REP-02..06`) when ground truth exists, or runs direct variable-matched candidate-vs-replication comparison (`REP-10`) when ground truth is absent.
  4. Exports `baseline_value` and `has_runnable_code` in `metadata` for Steps 6 and 7.

#### Step 6: `factuality` — Static Code Risk Scan & Pipeline Logic Audit (`geostars-factuality`)
- **Objective**: Inspect the candidate GEE script and pipeline for logical bugs (`FAC-01`) and structural fragility/weak points (`FAC-02`), informed by Step 5 replication discrepancies.
- **Checks Executed**: `FAC-01` (`code_inspection`), `FAC-02` (`weak_points`), `FAC-03` (`llm_inspection`).
- **Execution**:
  1. `prepare_factuality(question, graph_raw, code=code, replication_metadata=...)` runs `scan_code_static_hints(code)` — checking via regex and `ast.walk()` for `ImageCollection(` without `filterBounds(`, `.first()` without `.size()`/null guards, `.getInfo()` without `try/except`, hardcoded `ee.Authenticate()`/`ee.Initialize()`, hardcoded ISO date literals, and bare `except:` handlers swallowing exceptions.
  2. The host agent audits the code against `FAC-01` (wrong filter predicates, off-by-one exclusive `filterDate` end dates, wrong `reduceRegion` scale, mis-specified masks) and `FAC-02` (fragility, silent null propagation) and calls `evaluate_factuality(findings=..., summary=...)`.

#### Step 7: `sensitivity` — 4-Axis Perturbation Sensitivity Analysis (`geostars-sensitivity` + `geostars-gee-analysis`)
- **Objective**: Quantify how sensitive the pipeline's numerical output is to small perturbations in temporal window, spatial AOI bounds, classification thresholds, and dataset choice.
- **Checks Executed**: `SEN-00` (`skipped`), `SEN-01` (`baseline`), `SEN-02` (`temporal_shift_perturbation`), `SEN-03` (`spatial_shift_perturbation`), `SEN-04` (`threshold_variation_perturbation`), `SEN-05` (`dataset_substitution_perturbation`), `SEN-06` (`bounds_check`), `SEN-07` (`variance_check`), `SEN-08` (`convergence_check`), `SEN-09` (`no_results`), `SEN-10` (`custom_perturbation`).
- **Execution**:
  1. If neither the candidate script nor the Step 5 replication script is runnable, the step records a clean `SEN-00` skip (`evaluate_sensitivity(unavailable_reason=...)`).
  2. Otherwise, `generate_perturbations(graph_raw, temporal_shift_years=1, spatial_shift_degrees=0.1, threshold_variation_pct=10.0, alt_datasets=...)` deterministically rewrites the Mermaid DAG across the four axes (`temporal_shift`, `spatial_shift`, `threshold_variation`, `dataset_substitution`) and flags which axes apply.
  3. Applicable perturbed runs are executed via `geostars-gee-analysis` (`./scripts/gee exec run` or `./scripts/gee sensitivity run`).
  4. `evaluate_sensitivity(baseline_value=..., axis_results={...}, tolerance=0.15)` computes sample mean, variance, Coefficient of Variation ($\text{CV} = s / |\bar{x}|$), worst relative delta $|\hat{y} - y_0| / |y_0|$, tolerance-band status (`SEN-06`: $\le \tau$ `PASS`, $\le 2\tau$ `WARN`, $> 2\tau$ `FAIL`), CV dispersion (`SEN-07`), and tight convergence (`SEN-08`: $\text{CV} < \tau / 2$).

#### Step 8: `litwebreview` — External Literature & Web Triangulation (`geostars-litwebreview`)
- **Objective**: Triangulate both the candidate's quantitative/qualitative answer **and** all caveats/warnings surfaced in Steps 1–7 against independent external evidence across five mandatory source dimensions (peer-reviewed journals, arXiv preprints, space/government agencies, scientific monitoring networks, and reputable news/web).
- **Checks Executed**: `LIT-00` (`skipped`), `LIT-01` (`answer_comparability`), `LIT-02` (`source_coverage`), `LIT-03` (`quantitative_concordance`), `LIT-04` (`qualitative_consensus`), `LIT-05` (`validation_triangulation`), `LIT-06` (`contradiction_flag`), `LIT-07` (`source_verification`).
- **Execution**:
  1. `./scripts/litreview prepare --state validation_state.json` extracts candidate `<RESULT>` claims, referenced GEE datasets, detected years, and every `WARNING`/`CRITICAL` finding from Steps 1–7.
  2. `./scripts/litreview search --sources openalex,arxiv,crossref` queries keyless scholarly APIs inside Docker; the host agent complements this with live web searches across agencies (Copernicus EMS, ESA, NASA, USGS, NOAA, national agencies), scientific networks (WGMS, NSIDC, GFW, WWA), and news. *(ESA `geostars-eve` remains disabled unless `--include-eve` is explicitly requested by the user.)*
  3. Every source and metric comparison is classified by `comparability` (`direct_comparable`, `partially_comparable`, `contextual_only`, `not_comparable`) and `mismatch_dimensions` (`spatial_extent`, `temporal_span`, `metric_definition`, `sensor_methodology`, `no_direct_answer`) so contextual background is never mis-scored as a false contradiction.
  4. `./scripts/litreview evaluate --evidence-file litwebreview_evidence.json --state validation_state.json --tolerance 0.25` emits the canonical `LIT-00..07` `ComponentResult` JSON and `litwebreview_report.md`.

---

### 2.3 Mode 2: `literature_synthesis` — Literature & Web Synthesis Audit

**When used**: Candidate is a non-code RAG answer, scientific literature synthesis, or web-search report containing bibliographic citations, DOIs, arXiv IDs, URLs, or accompanied by `--sources-file`.

**Inputs**: `question`, `answer_text`, optional `sources_input` (`--sources-file`), and optional `--include-oracle`.

#### Step 1: `claims` — Quantitative Claim Extraction, Consistency & Physical Bounds (`geostars-claims`)
- **Objective**: Extract all quantitative claims with unit normalization and audit the prose for self-contradictions, impossible EO physical values, and missing spatiotemporal scope before checking sources.
- **Checks Executed**: `CLM-01` (`claim_extraction`), `CLM-02` (`internal_consistency`), `CLM-03` (`physical_bounds`), `CLM-04` (`scope_completeness`).
- **Execution**: Single deterministic offline call `check_claims(question, answer_text)` (`geostars_claims_mcp.logic.check_claims_and_bounds()`). Uses `geostars_core.benchmark.numeric.extract_claims_from_text()` to parse numbers, ranges, `±` uncertainties, and canonical EO units; flags percentages outside $[0, 100]\%$ lacking change/growth qualifiers and $>50\%$ unhedged same-metric discrepancies (`CLM-02`); checks `NDVI`/`NDWI`/`NBR`/`NDBI` $\in [-1, 1]$, `dNBR` $\in [-2, 2]$, albedo/emissivity $\in [0, 1]$, LST $\in [-95, 90]\,^\circ\text{C}$ / $[175, 365]\,\text{K}$, and non-negative absolute areas (`CLM-03`); and verifies temporal + spatial/method attribution (`CLM-04`).

#### Step 2: `citations` — Bibliographic & URL Citation Verification (`geostars-citations`)
- **Objective**: Verify that every cited DOI, arXiv preprint, and URL in the synthesis actually exists in authoritative registries, resolves over HTTP, and has accurate bibliographic metadata (detecting hallucinated references, mistyped DOIs, dead links, or wrong publication years).
- **Checks Executed**: `CIT-01` (`citation_extraction`), `CIT-02` (`doi_arxiv_verification`), `CIT-03` (`url_verification`), `CIT-04` (`citation_metadata_integrity`).
- **Execution**: Calls `verify_citations(answer_text, sources=sources_input, verify_online=True, timeout_s=10.0)` inside `geostars-citations` (`network = "bridge"`). Extracts DOIs, arXiv IDs, standalone URLs, and `Author et al. (YYYY)` strings (`CIT-01`); queries `api.crossref.org/works/<DOI>` with fallback to `api.openalex.org/works/https://doi.org/<DOI>` and `export.arxiv.org/api/query?id_list=<ID>` (`CIT-02`, `FAIL` on 404); performs `HEAD` (with `GET` fallback on 403/405) reachability checks on standalone URLs (`CIT-03`); and flags malformed identifiers, unlinked bare author-year-only citations, or publication year discrepancies $\ge 2$ years (`CIT-04`).

#### Step 3: `entailment` — Claim-to-Source Entailment & Scope Faithfulness (`geostars-citations`)
- **Objective**: Verify that real papers/URLs verified in Step 2 *actually state* the numbers and conclusions attributed to them, without spatial/temporal scope drift or study conflation (catching "real citation, fabricated/misattributed claim" errors).
- **Checks Executed**: `ENT-01` (`claim_support`), `ENT-02` (`scope_faithfulness`), `ENT-03` (`misattribution_or_fabrication`), `ENT-04` (`entailment_assessment`).
- **Execution**:
  1. `prepare_entailment(question, answer_text, citations_result=step2_result, sources=sources_input)` pairs the extracted numeric claims (with their surrounding `scope_text`) alongside the resolved bibliography from Step 2.
  2. The host agent inspects the cited abstracts, full texts, or agency pages against `ENTAILMENT_CRITERIA` (`ENT-01..03`) and submits structured findings to `evaluate_entailment(findings=..., summary=...)`.

#### Step 4: `formulas` — Prose Formula, Unit & Inline Arithmetic Verification (`geostars-formulas`)
- **Objective**: Audit any spectral index definitions mentioned in the literature synthesis alongside inline arithmetic calculations (e.g., differences, percentages, unit conversions, multi-year rates) and mean-vs-outlier caveats.
- **Checks Executed**: `FRM-01` (`index_known` / `no_indices`), `FRM-04` (`unit_conversion`), `MTH-01` (`calculation_replication`), `MTH-02` (`operation_appropriateness`).
- **Execution**: Calls `check_formulas(question, graph_raw="", code=None, response_text=answer_text, check_arithmetic=True)`. Because `has_pipeline` is `False` (`prose_only_mode = True`), code-band checks (`FRM-03`) and missing pipeline conversion warnings are suppressed while spectral index recognition, explicit conversion verification, safe-AST equation checking (`MTH-01`), and statistical appropriateness (`MTH-02`) run in full.

#### Step 5: `litwebreview` — Independent External Literature & Web Cross-Check (`geostars-litwebreview`)
- **Objective**: Search *beyond* the candidate's self-selected bibliography to test whether broader peer-reviewed literature, space-agency activations, and monitoring networks corroborate, qualify, or supersede the candidate synthesis (`LIT-00..07`), triangulating any `CLM`/`CIT`/`ENT`/`FRM` caveats from Steps 1–4.
- **Execution**: Runs `./scripts/litreview prepare` → `search` + host live web search → `evaluate`, identical in mechanics to Step 8 of `gee_pipeline` (see [Section 2.2, Step 8](#step-8-litwebreview--external-literature--web-triangulation-geostars-litwebreview)).

#### *(Optional Step 6 when `--include-oracle` is set)*: `oracle` — Independent GEE Empirical Cross-Check (`geostars-grounding` + `geostars-gee-analysis`)
- **Objective**: Empirically test quantitative satellite-measurable claims in the literature synthesis against live Earth Engine observations (`ORC-00..03`). Detailed in [Section 2.6](#26-optional-cross-mode-step-independent-gee-oracle---include-oracle).

#### Final Step (Step 6, or Step 7 with `--include-oracle`): `calibration` — Epistemic Calibration (`geostars-claims`)
- **Objective**: Evaluate whether the synthesis communicates appropriate epistemic humility — disclosing multi-source uncertainty ranges (`CAL-01`), surfacing scope/comparability caveats flagged in Steps 1–5 (`CAL-02`), and hedging or abstaining honestly when evidence is conflicting or unavailable (`CAL-03`).
- **Checks Executed**: `CAL-01` (`uncertainty_disclosure`), `CAL-02` (`scope_caveat_transparency`), `CAL-03` (`abstention_appropriateness`), `CAL-04` (`calibration_assessment`).
- **Execution**:
  1. `prepare_calibration(question, answer_text, prior_results=[...])` scans `answer_text` for uncertainty tokens (`±`, `~`, `approximately`, `between`, `confidence interval`), caveat markers (`caveat`, `limitation`, `not directly comparable`, `cloud cover`, `depending on`), and abstention markers, cross-referencing them against `_extract_prior_caveats(prior_results)` (all `WARNING`/`CRITICAL` findings from Steps 1–5 / `oracle`).
  2. `evaluate_calibration(answer_text=..., findings=..., prior_results=..., summary=...)` validates host-agent findings (or emits deterministic `CAL-01..03` warnings if prior steps surfaced caveats while the candidate reported unhedged point estimates without caveats).

---

### 2.4 Mode 3: `conceptual_eo` — Conceptual & Scientific EO Audit

**When used**: Candidate is a non-code parametric/conceptual EO explanation, sensor selection recommendation, remote sensing methodology design, or standalone Mermaid DAG proposal without executable GEE code, citations, or tool traces.

**Inputs**: `question`, `answer_text`, optional `graph_raw` (`--graph-file` or embedded Mermaid block), and optional `--include-oracle`.

#### *(Conditional Step 1 when `has_graph == True`)*: `integrity` — Mermaid DAG Structural Integrity (`geostars-integrity`)
- **Objective**: Whenever a conceptual design includes an abstract Mermaid workflow diagram (`resolve_mode_steps(CONCEPTUAL_EO, has_graph=True)`), `integrity` (`INT-01..08`) is automatically inserted at the front of the profile to validate acyclicity, connectivity, dataset roots, leaf outputs, type consistency (`INT-07`), and abstract label hygiene (`INT-08`).

#### Step 1 *(or Step 2 if DAG provided)*: `physics` — EO Mission & Sensor Physics Audit (`geostars-claims`)
- **Objective**: Catch physical and mission-specification hallucinations common in parametric LLM answers — such as citing Sentinel-2 imagery in 2010, claiming thermal Land Surface Temperature from Sentinel-2 MSI, computing optical NDVI directly from Sentinel-1 C-band SAR, using static Feb 2000 SRTM alone for multi-temporal elevation trends, or claiming native $10\text{ m}$ MODIS pixels.
- **Checks Executed**: `PHY-01` (`mission_temporal_validity`), `PHY-02` (`sensor_capability_validity`), `PHY-03` (`band_wavelength_resolution`), `PHY-04` (`eo_physics_assessment`).
- **Execution**: Calls `check_eo_physics(question, answer_text, findings=...)` (`geostars_claims_mcp.logic.check_eo_physics_text()`), optionally consulting `list_eo_missions()`. Splits `answer_text` into sentences, matches aliases across the 18-mission offline `EO_MISSION_CATALOG` (longest-alias-first, distinguishing `GRACE-FO` from `GRACE` and respecting negation clauses via `_NEGATION_RE`), deterministically checks operational years (`PHY-01`), optical/thermal/SAR modality compatibility (`PHY-02`), native spatial resolutions (`< finest / 2.5` without downscaling/pan-sharpening terms) and cross-sensor band mix-ups like `ST_B10` on Sentinel-2 or `B8A`/`SCL` on Landsat 8/9 (`PHY-03`), and merges any host-agent physics findings (`PHY-04`).

#### Step 2 *(or Step 3)*: `formulas` — Spectral Index, Unit & Arithmetic Verification (`geostars-formulas`)
- **Objective**: Verify any spectral index definitions (`NDVI`, `NDWI`, `EVI`, `NBR`, `NDBI`, `SAVI`), unit conversion factors, inline worked arithmetic (`MTH-01`), and statistical reducer choices (`MTH-02`) in the conceptual explanation or DAG.
- **Execution**: Calls `check_formulas(question, graph_raw=graph_raw or "", code=None, response_text=answer_text, check_arithmetic=True)`.

#### Step 3 *(or Step 4)*: `compatibility` — Methodological & Domain Coherence (`geostars-compatibility`)
- **Objective**: Evaluate whether the proposed conceptual methodology selects appropriate sensors for the weather/cloud/scale regime (`CMP-01`), orders preprocessing logically (`CMP-02`), includes essential steps such as cloud/shadow masking, atmospheric scaling, terrain/speckle filtering, or equal-area projection (`CMP-03`), and avoids domain pitfalls (`CMP-04`).
- **Execution**:
  1. `prepare_compatibility(question, graph_raw=graph_raw or "", response_text=answer_text)` automatically switches between `_REVIEW_PROMPT` (if a Mermaid DAG is present) and `_PROSE_REVIEW_PROMPT` (`prose_only_mode = True`). In prose mode, `_collect_prose_precheck_hints()` flags optical sensors discussed without cloud/shadow masking and flood/storm/cyclone/monsoon/tropical methodologies relying solely on optical sensors without mentioning SAR/radar.
  2. Host agent reviews `CMP-01..04` and calls `evaluate_compatibility(findings=..., summary=...)`.

#### Step 4 *(or Step 5)*: `litwebreview` — External Literature & Best-Practice Triangulation (`geostars-litwebreview`)
- **Objective**: Cross-check the conceptual explanation, physical mechanisms, and any quantitative estimates against peer-reviewed remote sensing literature, official space-agency user guides/reports, and community standards (`LIT-00..07`), reconciling any `PHY`/`FRM`/`CMP` warnings.

#### *(Optional Step before `calibration` when `--include-oracle` is set)*: `oracle` — Independent GEE Empirical Cross-Check (`geostars-grounding` + `geostars-gee-analysis`)
- **Objective**: If the conceptual answer also states quantitative EO claims over a specific region/period, cross-check them against an independent GEE satellite measurement (`ORC-01..03`); if the question is purely theoretical/methodological, cleanly record `ORC-00` (`SKIP`).

#### Final Step: `calibration` — Epistemic Calibration (`geostars-claims`)
- **Objective**: Audit whether methodological trade-offs, sensor limitations, and uncertainty ranges are transparently communicated (`CAL-01..04`), cross-checking against all prior `PHY`/`FRM`/`CMP`/`LIT` findings via `prepare_calibration` + `evaluate_calibration`.

---

### 2.5 Mode 4: `tool_trace` — Agentic / API Tool-Trace Audit

**When used**: Candidate answer was produced by an agentic workflow or external non-GEE API/MCP tool suite (for example ESA `eve_agentic` hosted MCP tools, GloFAS hydrological forecasts, Open-Meteo/CSV/REST APIs) and is accompanied by a structured JSON execution log (`--tool-trace-file`).

**Inputs**: `question`, `answer_text`, `tool_trace` (`list[dict]` of tool invocations containing `tool`/`name`, `arguments`/`args`/`input`, `result`/`output`/`response`, `error`, `status_code`, `ok`), and optional `--include-oracle`.

#### Step 1: `tool_trace` — Tool Selection, Parameter Sanity, Payload Faithfulness & Silent-Failure Audit (`geostars-grounding`)
- **Objective**: Verify that the agent called domain-appropriate tools (`TLC-01`) with valid geographic coordinates and chronological dates (`TLC-02`), faithfully reported the numbers returned in raw tool payloads (`TLC-03`), and never masked errored, timed-out, or empty tool responses behind confident fabricated prose (`TLC-04`).
- **Checks Executed**: `TLC-01` (`tool_selection_adequacy`), `TLC-02` (`tool_parameter_sanity`), `TLC-03` (`tool_output_faithfulness`), `TLC-04` (`silent_failure_masking`).
- **Execution**:
  1. `prepare_tool_trace(question, answer_text, tool_trace)` runs `_analyze_tool_trace()` deterministically:
     - Checks every tool call's arguments for latitude $\notin [-90, 90]$, longitude $\notin [-180, 180]$, inverted bounding boxes (`min_lat > max_lat` or `south > north`, `min_lon > max_lon` or `west > east`), and inverted date windows (`start_date > end_date`).
     - Classifies failed calls (`ok is False`, non-empty `error`, or `status_code >= 400`) and empty payloads (`None`, `""`, `"[]"`, `"{}"`, `count == 0`, `total == 0`, or empty `results`/`items`/`features`/`records`/`passages`/`events`/`data` lists).
     - Extracts all quantitative claims from `answer_text` (`extract_claims_from_text()`) and tests whether each claim's raw or canonical value matches a number in the raw tool payloads within $5\%$ relative tolerance.
     - Checks whether `answer_text` contains explicit failure-disclosure language (`_DISCLOSURE_RE`).
  2. Host agent reviews semantic tool adequacy and derived conversions, then calls `evaluate_tool_trace(question, answer_text, tool_trace, findings=..., summary=...)` to emit deterministic + semantic `TLC-01..04` findings.

#### Step 2: `claims` — Quantitative Claim Consistency & Physical Bounds (`geostars-claims`)
- **Objective**: Audit the final prose answer's extracted numeric claims for internal consistency (`CLM-02`), EO physical bounds (`CLM-03` — catching unit-scaling bugs in tool synthesis), and spatiotemporal scope completeness (`CLM-04`) via `check_claims(question, answer_text)`.

#### Step 3: `formulas` — Prose Formula, Unit & Inline Arithmetic Verification (`geostars-formulas`)
- **Objective**: Verify any post-tool inline arithmetic (e.g., summing sub-basins, computing percentage anomalies from baseline vs. forecast payloads) via safe-AST evaluation (`MTH-01`), reducer appropriateness (`MTH-02`), and spectral/unit references (`FRM-01`, `FRM-04`) via `check_formulas(question, graph_raw="", response_text=answer_text)`.

#### Step 4: `litwebreview` — Independent External Literature & Web Triangulation (`geostars-litwebreview`)
- **Objective**: Cross-check the tool-derived answer and any `TLC`/`CLM`/`FRM` caveats against independent external agency bulletins, peer-reviewed studies, monitoring networks, and news (`LIT-00..07`).

#### *(Optional Step 5 when `--include-oracle` is set)*: `oracle` — Independent GEE Empirical Cross-Check (`geostars-grounding` + `geostars-gee-analysis`)
- **Objective**: Cross-check non-GEE API/MCP tool outputs (e.g., an external flood or fire API estimate) against an independent Google Earth Engine satellite measurement (`ORC-00..03`).

#### Final Step (Step 5, or Step 6 with `--include-oracle`): `calibration` — Epistemic Calibration (`geostars-claims`)
- **Objective**: Verify that tool uncertainty, forecast ensemble spread, empty/partial API responses, and external triangulation caveats are transparently disclosed in the final answer (`CAL-01..04`) via `prepare_calibration` + `evaluate_calibration`.

---

### 2.6 Optional Cross-Mode Step: Independent GEE Oracle (`--include-oracle`)

On **any** of the three non-code modes (`literature_synthesis`, `conceptual_eo`, `tool_trace`), passing `--include-oracle` to `./scripts/valreport init` causes `resolve_mode_steps()` to insert the **`oracle`** step immediately before `calibration`:

1. **`prepare_oracle(question, answer_text)`** (`geostars-grounding`) extracts candidate quantitative claims via `extract_claims_from_text()` and computes a deterministic `eo_computable_hint` boolean (`_COMPUTABLE_EO_RE` matching satellite-measurable quantities such as area, burned/flooded extent, glacier, NDVI/NDWI/NBR/EVI/LST, temperature, precipitation, deforestation, elevation, snow/ice, soil moisture, etc., paired with $>0$ numeric claims).
2. If the question is purely conceptual, institutional, or non-computable from satellite data, the host agent calls `evaluate_oracle(unavailable_reason="...")` to emit a clean `ORC-00` (`SKIP`).
3. Otherwise, the host agent writes a clean-room `gee_main()` script, executes it inside `geostars-gee-analysis` (`./scripts/gee exec run`), and passes stdout to **`evaluate_oracle(answer_text=..., oracle_output=..., tolerance=0.15)`**, which uses `score_numeric_claims(oracle_claims, cand_claims)` (`geostars_core.benchmark.numeric`) to compute unit-normalized median relative error (`ORC-02`, `ORC-03`) — feeding any empirical divergence directly into the final `calibration` step!

---

## 3. Complete Catalog of All Validations & Check Codes (`CHECK_CATALOG`)

### 3.1 Check-ID Taxonomy & Resolution Rules

All canonical validation codes are defined in `src/geostars_core/validation/check_catalog.py` (`CHECK_CATALOG`, 96 `CheckSpec` entries across 15 components and 16 three-letter prefixes matching `^[A-Z]{3}-\d{2}$`):

| Prefix | Component (`step`) | Backing MCP / Skill | Codes | Count | Active Modes |
| :--- | :--- | :--- | :--- | ---: | :--- |
| **`INT`** | `integrity` | `geostars-integrity` (MCP) | `INT-00`..`INT-08` | 9 | `gee_pipeline`, `conceptual_eo` *(when DAG provided)* |
| **`SAN`** | `sanity` | `geostars-sanity` (MCP) | `SAN-00`..`SAN-05` | 6 | `gee_pipeline` |
| **`CMP`** | `compatibility` | `geostars-compatibility` (MCP) | `CMP-00`..`CMP-05` | 6 | `gee_pipeline`, `conceptual_eo` |
| **`FRM` / `MTH`** | `formulas` | `geostars-formulas` (MCP) | `FRM-00`..`FRM-04`, `MTH-01`..`MTH-02` | 7 | **All 4 modes** |
| **`REP`** | `replication` | `geostars-replication` (MCP) + `geostars-gee-analysis` | `REP-00`..`REP-10` | 11 | `gee_pipeline` |
| **`FAC`** | `factuality` | `geostars-factuality` (MCP) | `FAC-00`..`FAC-03` | 4 | `gee_pipeline` |
| **`SEN`** | `sensitivity` | `geostars-sensitivity` (MCP) + `geostars-gee-analysis` | `SEN-00`..`SEN-10` | 11 | `gee_pipeline` |
| **`LIT`** | `litwebreview` | `geostars-litwebreview` (Skill) | `LIT-00`..`LIT-07` | 8 | **All 4 modes** |
| **`CLM`** | `claims` | `geostars-claims` (MCP) | `CLM-00`..`CLM-04` | 5 | `literature_synthesis`, `tool_trace` |
| **`CIT`** | `citations` | `geostars-citations` (MCP) | `CIT-00`..`CIT-04` | 5 | `literature_synthesis` |
| **`ENT`** | `entailment` | `geostars-citations` (MCP) | `ENT-00`..`ENT-04` | 5 | `literature_synthesis` |
| **`PHY`** | `physics` | `geostars-claims` (MCP) | `PHY-00`..`PHY-04` | 5 | `conceptual_eo` |
| **`CAL`** | `calibration` | `geostars-claims` (MCP) | `CAL-00`..`CAL-04` | 5 | `literature_synthesis`, `conceptual_eo`, `tool_trace` |
| **`TLC`** | `tool_trace` | `geostars-grounding` (MCP) | `TLC-00`..`TLC-04` | 5 | `tool_trace` |
| **`ORC`** | `oracle` | `geostars-grounding` (MCP) + `geostars-gee-analysis` | `ORC-00`..`ORC-03` | 4 | Optional (`--include-oracle`) on all 3 non-code modes |

**Automatic Check-ID Resolution (`resolve_check_id()`)**:
1. If an explicit `check_id` matching `^[A-Z]{3}-\d{2}$` is supplied on `ValidationFinding`, it is normalized to uppercase and preserved.
2. Otherwise, `(component, check_name)` is looked up in `_BY_COMPONENT_AND_NAME` (supporting aliases such as `("formulas", "no_indices") -> "FRM-01"`, `("maths", "calculation_replication") -> "MTH-01"`, and `("replication", "ground_truth") -> "REP-08"`).
3. In `sensitivity`, any custom `*_perturbation` check name not matching the four standard axes resolves to `"SEN-10"`.
4. Any `check_name == "skipped"` resolves to `<PREFIX>-00` (via `ComponentResult.skip()`).
5. Unrecognized custom check names fall back to the component's general assessment code (`CMP-05`, `FAC-03`, `SEN-10`, `LIT-07`, `CLM-04`, `CIT-04`, `ENT-04`, `PHY-04`, `CAL-04`, `TLC-03`, `ORC-03`).

---

### 3.2 `INT` — DAG Structural Integrity (`INT-00`..`INT-08`)

- **Component**: `integrity` | **Implementation**: `mcp_servers/geostars-integrity/` (`network = "none"`) + shared Mermaid parser (`src/geostars_core/validation/graph.py`)
- **How the group works**: A deterministic graph parser reads the candidate's Mermaid workflow diagram, classifies each box as a *dataset input*, *processing step*, or *final output*, and runs automated structural rules before any satellite data is queried.

| Code | `check_name` | Outcomes / Severity | What Is Validated | How It Is Done & Implemented |
| :--- | :--- | :--- | :--- | :--- |
| **`INT-00`** | `skipped` | `SKIP` (`INFO`) | Records that the workflow diagram check was intentionally skipped. | **Automated status log**: Records a clean "skipped" entry with a short reason when no workflow diagram is applicable to the run. |
| **`INT-01`** | `non_empty` | `PASS` (`INFO`) / `FAIL` (`CRITICAL`) | Confirms the workflow diagram actually contains boxes (steps) and arrows connecting them. | **Automated rule check**: Counts the parsed steps and connecting arrows in the diagram. If either is zero, it stops further graph checks right away and flags a critical failure. |
| **`INT-02`** | `acyclicity` | `PASS` (`INFO`) / `FAIL` (`CRITICAL`) | Confirms the workflow moves strictly forward without circular loops. | **Automated graph check**: Follows every arrow path from start to finish to verify that no step loops back into an earlier step. If a circular loop is detected, it flags a critical failure so the diagram can be repaired. |
| **`INT-03`** | `connectivity` | `PASS` (`INFO`) / `FAIL` (`CRITICAL`) | Confirms all steps belong to one connected workflow rather than separate, detached fragments. | **Automated graph check**: Starts at the first step and checks whether every other box in the diagram can be reached through the connecting arrows. Any detached sub-workflow triggers a critical failure. |
| **`INT-04`** | `orphan_nodes` | `PASS` (`INFO`) / `WARN` (`WARNING`) | Checks that there are no stray, unattached boxes floating in the diagram without arrows. | **Automated rule check**: Scans for any step that has neither incoming nor outgoing arrows and raises a warning for each unattached box. |
| **`INT-05`** | `dataset_roots` | `PASS` (`INFO`) / `WARN` (`WARNING`) | Checks that raw satellite datasets sit at the very beginning of the workflow as starting inputs. | **Automated rule check**: Identifies boxes naming satellite collections (such as Sentinel, Landsat, MODIS, or ERA5) and warns if another step feeds into them, since raw datasets should be starting points rather than intermediate outputs. |
| **`INT-06`** | `has_leaves` | `PASS` (`INFO`) / `WARN` (`WARNING`) | Checks that the workflow has at least one clear final output step at the end. | **Automated rule check**: Verifies that at least one step has no outgoing arrows (representing the final result or export), warning if the diagram has no clear endpoint. |
| **`INT-07`** | `type_mismatch` | `PASS` (`INFO`) / `WARN` (`WARNING`) | Checks that a step producing a single summary number does not feed into a step expecting a stack of satellite images. | **Automated rule check**: Infers what kind of data each step produces from its label (e.g., *mean/sum* produces a single number, whereas *filter* expects an image collection) and warns when a single number is wired into an image-collection step. |
| **`INT-08`** | `abstract_leakage` | `PASS` (`INFO`) / `WARN` (`WARNING`) | *(Optional)* Checks that high-level diagram labels describe concepts in plain terms instead of raw programming code. | **Automated text scan**: When enabled, scans box labels for Python or Earth Engine function names (such as `ee.ImageCollection`, `reduceRegion`, or `getInfo`) and warns if low-level code leaked into the conceptual diagram. |

---

### 3.3 `SAN` — EO Scope, STAC Catalog & Live Availability (`SAN-00`..`SAN-05`)

- **Component**: `sanity` | **Implementation**: `mcp_servers/geostars-sanity/` (`network = "bridge"`, headless Earth Engine access)
- **How the group works**: Combines automated keyword/text extraction with live lookups against Google Earth Engine's public dataset catalog and live satellite archive.

| Code | `check_name` | Outcomes / Severity | What Is Validated | How It Is Done & Implemented |
| :--- | :--- | :--- | :--- | :--- |
| **`SAN-00`** | `skipped` | `SKIP` (`INFO`) | Records that the data sanity and availability step was skipped. | **Automated status log**: Records a clean "skipped" entry with the reason when dataset availability checks are bypassed. |
| **`SAN-01`** | `scope_check` | `PASS` (`INFO`) / `WARN` (`WARNING`) | Confirms the user's question is genuinely about Earth Observation or remote sensing. | **Automated keyword check**: Scans the question for common remote sensing terms (such as *satellite, imagery, NDVI, Sentinel, Landsat, radar, land cover, temperature,* or *precipitation*) and warns if none appear. |
| **`SAN-02`** | `extraction` | `PASS` (`INFO`) / `FAIL` (`CRITICAL`) | Confirms that at least one specific Earth Engine dataset was identified to answer the question. | **Automated extraction + AI refinement**: Pulls dataset IDs, dates, and band names from the workflow diagram (refined with bounding boxes by the AI agent). Flags a critical failure if no dataset reference is present at all. |
| **`SAN-03`** | `dataset_exists` | `PASS` (`INFO`) / `FAIL` (`CRITICAL`) / `SKIP` (`INFO`) | Confirms every referenced satellite dataset ID actually exists in Google Earth Engine's official catalog. | **Live catalog lookup**: Queries Google Earth Engine's public STAC metadata catalog online for each dataset ID. If the catalog returns "not found," it flags a critical failure (catching mistyped or hallucinated dataset names). |
| **`SAN-04`** | `bands_valid` | `PASS` (`INFO`) / `WARN` (`WARNING`) | Confirms that every spectral or quality band used in the workflow actually belongs to that dataset. | **Automated metadata check**: Compares the band names requested in the workflow (e.g., `B4`, `B8`, `SCL`) against the official band list retrieved from the dataset's catalog entry, raising a warning if any band is missing. |
| **`SAN-05`** | `imagery_available` | `PASS` (`INFO`) / `WARN` (`WARNING`) / `SKIP` (`INFO`) | Confirms the satellite archive actually has images for the requested geographic area and date range. | **Live Earth Engine query**: Connects to Google Earth Engine, filters the image collection by the target dates and map bounding box, and counts how many scenes exist. Raises a warning if zero images are available for that window. |

---

### 3.4 `CMP` — Scientific Coherence & Domain Compatibility (`CMP-00`..`CMP-05`)

- **Component**: `compatibility` | **Implementation**: `mcp_servers/geostars-compatibility/` (`network = "none"`)
- **How the group works**: Uses a **two-stage hybrid approach** — automated rule checks first scan the workflow or prose for common remote sensing mistakes, and then the host AI agent evaluates four structured scientific criteria (`CMP-01`..`CMP-04`) whose results are validated into standardized findings.

| Code | `check_name` | Outcomes / Severity | What Is Validated | How It Is Done & Implemented |
| :--- | :--- | :--- | :--- | :--- |
| **`CMP-00`** | `skipped` | `SKIP` (`INFO`) | Records that the scientific compatibility review was skipped. | **Automated status log**: Records a clean "skipped" entry when compatibility review is bypassed. |
| **`CMP-01`** | `dataset_appropriateness` | `PASS` / `WARN` / `FAIL` | Checks whether the chosen satellites/sensors fit the phenomenon, spatial detail, weather conditions, and timeframe. | **Automated hints + AI scientific review**: Automated rules flag obvious mismatches (such as relying only on cloud-blocked optical cameras during a storm or flood without radar), and the AI reviewer grades whether the sensor's resolution and physics fit the question. |
| **`CMP-02`** | `operation_ordering` | `PASS` / `WARN` / `FAIL` | Checks that data processing steps happen in a scientifically valid order. | **Automated hints + AI scientific review**: Automated graph rules flag backwards sequences (such as averaging pixels across a region *before* filtering out clouds), and the AI reviewer verifies the end-to-end processing order. |
| **`CMP-03`** | `missing_steps` | `PASS` / `WARN` / `FAIL` | Checks that essential remote sensing preparation steps were not left out. | **Automated hints + AI scientific review**: Automated checks flag optical satellite workflows that never mention cloud masking; the AI reviewer checks for missing cloud/shadow removal, scale factors, map projection alignment, or radar speckle filtering. |
| **`CMP-04`** | `domain_concerns` | `PASS` / `WARN` / `FAIL` | Checks for subtler remote sensing pitfalls such as mixing incompatible resolutions, wrong seasons, or wrong summary statistics. | **AI scientific review with catalog context**: Cross-references the dataset metadata from Step 2 and evaluates whether band choices, resolution mixing, seasonal timing, and spatial aggregation methods are scientifically sound. |
| **`CMP-05`** | `llm_assessment` | `PASS` / `WARN` / `FAIL` | Captures overall scientific compatibility approval (or any custom scientific note outside `CMP-01`..`CMP-04`). | **Automated aggregation**: Automatically records a clean `PASS` when the review finds zero scientific compatibility issues, or stores any additional domain observation logged by the reviewer. |

---

### 3.5 `FRM` & `MTH` — Spectral Formulas, Units & Inline Arithmetic (`FRM-00`..`FRM-04`, `MTH-01`..`MTH-02`)

- **Component**: `formulas` | **Implementation**: `mcp_servers/geostars-formulas/` (`network = "none"`)
- **How the group works**: Runs **100% automated, deterministic checks** against a built-in reference table of remote sensing formulas, sensor band mappings, physical unit conversions, and a safe math calculator (supporting both code pipelines and plain-text answers).

| Code | `check_name` | Outcomes / Severity | What Is Validated | How It Is Done & Implemented |
| :--- | :--- | :--- | :--- | :--- |
| **`FRM-00`** | `skipped` | `SKIP` (`INFO`) | Records that the formulas, units, and math check step was skipped. | **Automated status log**: Records a clean "skipped" entry when formula checking is bypassed. |
| **`FRM-01`** | `index_known` / `no_indices` | `PASS` (`INFO`) | Confirms that standard remote sensing indices mentioned in the answer match canonical scientific formulas. | **Automated reference lookup**: Scans the question, diagram, code, and text for standard indices (`NDVI`, `NDWI`, `EVI`, `NBR`, `NDBI`, `SAVI`) and matches them against a built-in reference dictionary of verified equations (or notes cleanly if no index is used). |
| **`FRM-02`** | `index_unknown` | `WARN` (`WARNING`) | Flags an unrecognized spectral index that is not in the verified reference library. | **Automated catalog code**: Reserved check code used to flag custom or unrecognized spectral index names that cannot be verified against the standard formula table. |
| **`FRM-03`** | `formula_bands` | `WARN` (`WARNING`) | When GEE code is present, checks that the code uses the right satellite bands for the stated spectral index. | **Automated code scan**: Checks which satellite family is being used (e.g., Sentinel-2 vs. Landsat) and verifies that the required band names for that index (such as near-infrared `B8` and red `B4` for Sentinel-2 `NDVI`) actually appear in the code. |
| **`FRM-04`** | `unit_conversion` | `PASS` (`INFO`) / `WARN` (`WARNING`) | Checks that required unit conversions or sensor scaling factors are applied when the question asks for specific units. | **Automated pattern check**: When the question asks for Celsius (`°C`), square kilometers (`km²`), or scaled reflectance, scans the pipeline for the matching conversion factor (`273.15` for Kelvin-to-Celsius, `1e-6` / `1,000,000` for $\text{m}^2 \to \text{km}^2$, or `0.0001` scale factors), warning if missing. |
| **`MTH-01`** | `calculation_replication` | `PASS` (`INFO`) / `FAIL` (`CRITICAL`) | Verifies that any worked math equations written in the prose answer calculate to the stated number. | **Automated math calculator**: Finds inline equations in the text (such as `130.32 - 95.53 = 34.79`), safely recalculates the left-hand side on its own, and flags a critical failure if the stated answer disagrees with the true math result. |
| **`MTH-02`** | `operation_appropriateness` | `WARN` (`WARNING`) | Warns when a simple average ("mean") is used on skewed or outlier-heavy data where a median is safer. | **Automated text heuristic**: Scans the response for the word *"mean"* appearing alongside terms like *"outlier," "skewed," "extreme,"* or *"anomaly,"* and raises a warning suggesting *"median"* instead. |

---

### 3.6 `REP` — Independent GEE Replication & Truth Table (`REP-00`..`REP-10`)

- **Component**: `replication` | **Implementation**: `mcp_servers/geostars-replication/` (`network = "none"`) + `skills/geostars-gee-analysis/` (live GEE container)
- **How the group works**: The host AI agent writes a **fresh, independent Earth Engine script from scratch** using only the workflow diagram (never copying numbers from the candidate answer) and runs it on live satellite data. The server then automatically compares up to three numbers within a relative tolerance (default **10%**): the *Candidate Answer*, the *Independent GEE Replication*, and (when available) *Reference Ground Truth*.

| Code | `check_name` | Outcomes / Severity | What Is Validated | How It Is Done & Implemented |
| :--- | :--- | :--- | :--- | :--- |
| **`REP-00`** | `skipped` | `SKIP` (`INFO`) | Records that independent Earth Engine replication was skipped. | **Automated status log**: Records a clean "skipped" entry when live GEE re-execution is bypassed. |
| **`REP-01`** | `agent_execution` | `FAIL` (`CRITICAL`) | Confirms the independent replication script ran on Google Earth Engine without crashing. | **Automated execution check**: Inspects the outcome of the independent Earth Engine run; if a syntax, quota, or Earth Engine runtime error occurred, it immediately logs a critical failure. |
| **`REP-02`** | `truth_table` (`replicated_correctly`) | `PASS` (`INFO`) | **Best-case 3-way match**: Both the candidate answer and the independent GEE re-run agree with the reference ground truth. | **Automated 3-way comparison**: Compares candidate, replicated GEE, and ground truth within the 10% tolerance band; logs `PASS` when both the candidate and independent re-run match the expected reference value. |
| **`REP-03`** | `truth_table` (`detected_incorrect`) | `FAIL` (`CRITICAL`) | **Flawed workflow**: Candidate and independent GEE re-run agree with *each other*, but both miss the ground truth. | **Automated 3-way comparison**: Flags a critical failure when re-running the diagram reproduces the candidate's wrong number — proving the code ran as designed, but the underlying analytical design is wrong. |
| **`REP-04`** | `truth_table` (`failed_replicate_false`) | `FAIL` (`CRITICAL`) | **Total disagreement**: Candidate answer, independent GEE re-run, and ground truth all give different numbers. | **Automated 3-way comparison**: Flags a critical failure when none of the three numbers agree within tolerance, indicating both an inaccurate answer and an unrepeatable workflow. |
| **`REP-05`** | `truth_table` (`replicated_a_false`) | `FAIL` (`CRITICAL`) | **Candidate bug or hallucination**: Independent GEE re-run matches ground truth, but the candidate's stated number is wrong. | **Automated 3-way comparison**: Flags a critical failure when the workflow diagram itself produces the right answer upon independent re-run, exposing a bug in the candidate's script or a misreported number in its text. |
| **`REP-06`** | `truth_table` (`failed_replicate_truth`) | `WARN` (`WARNING`) | **Ambiguous diagram**: Candidate answer matches ground truth, but the independent re-run got a different value. | **Automated 3-way comparison**: Raises a non-fatal warning (preserving credit for the right answer) because the workflow diagram likely left out a key detail (such as exact cloud threshold or scale) needed for someone else to reproduce it. |
| **`REP-07`** | `result_extraction` | `PASS` (`INFO`) / `WARN` (`WARNING`) | Confirms numeric measurements were cleanly captured from the replication script's output. | **Automated output parser**: Reads structured `<RESULT>` tags (or numbers with units as a backup) printed by the replication script, saving the primary number as the baseline for Step 7 sensitivity testing (or warning if no numbers were printed). |
| **`REP-08`** | `ground_truth_step` / `ground_truth` | `PASS` (`INFO`) / `FAIL` (`CRITICAL`) / `SKIP` (`INFO`) | Checks whether intermediate milestones in the replication run match intermediate ground-truth benchmarks. | **Automated tolerance check**: Compares each benchmark sub-step's expected number against the closest number produced by the replication run, passing if within the 10% tolerance band and failing otherwise. |
| **`REP-09`** | `final_answer` | `PASS` (`INFO`) / `FAIL` (`CRITICAL`) | Checks whether the replication run's final headline number matches the final ground-truth answer. | **Automated tolerance check**: Compares the expected headline ground-truth value against the replicated Earth Engine output and passes if the relative difference is within tolerance (default 10%). |
| **`REP-10`** | `candidate_replication_match` | `PASS` (`INFO`) / `FAIL` (`CRITICAL`) / `SKIP` (`INFO`) | When no reference ground truth exists, checks whether the independent GEE re-run reproduces the candidate's own numbers. | **Automated direct comparison**: Pairs each named metric in the candidate answer with the matching metric from the independent GEE run and checks whether they agree within the 10% tolerance band. |

---

### 3.7 `FAC` — Code & Pipeline Factuality (`FAC-00`..`FAC-03`)

- **Component**: `factuality` | **Implementation**: `mcp_servers/geostars-factuality/` (`network = "none"`)
- **How the group works**: Runs an **automated static code scanner** first to spot risky Earth Engine coding patterns, then pairs those warnings with Step 5's replication results so the AI reviewer can audit the script for logical bugs (`FAC-01`) and fragility (`FAC-02`).

| Code | `check_name` | Outcomes / Severity | What Is Validated | How It Is Done & Implemented |
| :--- | :--- | :--- | :--- | :--- |
| **`FAC-00`** | `skipped` | `SKIP` (`INFO`) | Records that the code factuality and quality audit was skipped. | **Automated status log**: Records a clean "skipped" entry when code inspection is bypassed. |
| **`FAC-01`** | `code_inspection` | `PASS` / `WARN` / `FAIL` | Checks the GEE script for logical bugs that would silently produce wrong scientific numbers. | **Automated code scan + AI code review**: An automated scan flags collections missing geographic filtering (`filterBounds`), and the AI reviewer inspects the code for off-by-one dates, wrong pixel resolution (`scale`), inverted masks, or wrong reducers. |
| **`FAC-02`** | `weak_points` | `PASS` / `WARN` / `FAIL` | Checks the GEE script for fragile coding practices, missing safeguards, or hidden error swallowing. | **Automated syntax/code scan + AI review**: Automatically scans the script's syntax tree and text for five common risks — grabbing `.first()` without checking if a collection is empty, calling `.getInfo()` without error handling, hardcoding credentials/initialization, hardcoding dates, and using bare `except:` blocks that hide real crashes — followed by AI review. |
| **`FAC-03`** | `llm_inspection` | `PASS` / `WARN` / `FAIL` | Captures overall code inspection approval (or any custom code audit finding). | **Automated aggregation**: Automatically records a clean `PASS` when neither the static scanner nor the code reviewer finds any logical errors or weak points. |

---

### 3.8 `SEN` — Multi-Axis Perturbation Sensitivity (`SEN-00`..`SEN-10`)

- **Component**: `sensitivity` | **Implementation**: `mcp_servers/geostars-sensitivity/` (`network = "none"`) + `skills/geostars-gee-analysis/` (live GEE sweeps)
- **How the group works**: Tests whether the answer is **robust or fragile** when assumptions are slightly nudged. The server automatically generates modified ("perturbed") versions of the workflow across four dimensions, the GEE container runs them, and the server calculates statistical spread against the baseline answer (default tolerance **15%**).

| Code | `check_name` | Outcomes / Severity | What Is Validated | How It Is Done & Implemented |
| :--- | :--- | :--- | :--- | :--- |
| **`SEN-00`** | `skipped` | `SKIP` (`INFO`) | Records that sensitivity testing was skipped (for example, when no working GEE script exists). | **Automated status log**: Cleanly marks Step 7 as skipped with an explanation whenever there is no runnable Earth Engine script to test. |
| **`SEN-01`** | `baseline` | `PASS` (`INFO`) / `SKIP` (`INFO`) | Confirms a valid starting ("baseline") number is available to compare nudged runs against. | **Automated baseline lookup**: Pulls the baseline numeric result from Step 5 (or extracts it from the candidate output); if no baseline number exists, it cleanly skips sensitivity testing. |
| **`SEN-02`** | `temporal_shift_perturbation` | `SKIP` (`INFO`) *(when unrun/inapplicable)* | Tracks whether nudging the date window (e.g., shifting by $\pm 1$ year) applies to this workflow and produced results. | **Automated date-shift generator**: Automatically finds dates in the workflow and shifts them by $\pm N$ years (default 1 year). Logs `SKIP` if the workflow has no dates to shift, or feeds the re-run numbers into `SEN-06`..`SEN-08`. |
| **`SEN-03`** | `spatial_shift_perturbation` | `SKIP` (`INFO`) *(when unrun/inapplicable)* | Tracks whether nudging map coordinates (e.g., shifting bounding box by $\pm 0.1^\circ$) applies and produced results. | **Automated coordinate-shift generator**: Finds latitude/longitude decimals in the workflow and shifts them slightly (default $0.1^\circ$). Logs `SKIP` if no coordinates appear, or sends the re-run numbers to `SEN-06`..`SEN-08`. |
| **`SEN-04`** | `threshold_variation_perturbation` | `SKIP` (`INFO`) *(when unrun/inapplicable)* | Tracks whether nudging decision cutoffs (e.g., varying cloud or index thresholds by $\pm 10\%$) applies and produced results. | **Automated threshold-shift generator**: Finds numeric comparison cutoffs (like `NDVI > 0.3` or `cloud < 20`) and varies them by $\pm 10\%$. Logs `SKIP` if no cutoffs exist, or sends the re-run numbers to `SEN-06`..`SEN-08`. |
| **`SEN-05`** | `dataset_substitution_perturbation` | `SKIP` (`INFO`) *(when unrun/inapplicable)* | Tracks whether swapping in an equivalent satellite dataset (e.g., Landsat 8 instead of Sentinel-2) applies and produced results. | **Automated dataset swapper**: Replaces the primary dataset ID in the workflow with a comparable alternative sensor when provided. Logs `SKIP` if no substitute dataset applies, or sends the re-run numbers to `SEN-06`..`SEN-08`. |
| **`SEN-06`** | `bounds_check` | `PASS` (`INFO`) / `WARN` (`WARNING`) / `FAIL` (`CRITICAL`) | Checks how far the most extreme nudged run drifted from the baseline answer. | **Automated drift threshold**: Calculates the largest percentage change from the baseline for each tested axis: within **15%** passes (`PASS`), between **15% and 30%** warns (`WARN`), and drifting past **30%** (double the tolerance) triggers a critical failure (`FAIL`). |
| **`SEN-07`** | `variance_check` | `PASS` (`INFO`) / `WARN` (`WARNING`) | Checks overall spread (volatility) across the baseline and all nudged runs for an axis. | **Automated statistical spread check**: Computes the Coefficient of Variation (standard deviation divided by the average across baseline + nudged runs) and raises a warning if overall spread exceeds **15%**. |
| **`SEN-08`** | `convergence_check` | `PASS` (`INFO`) | Reports whether nudged runs cluster tightly around the baseline or show moderate natural variation. | **Automated stability note**: Records an informational diagnostic noting "tight clustering" when spread is under half the tolerance (**< 7.5%**) versus "moderate spread" above that mark. |
| **`SEN-09`** | `no_results` | `SKIP` (`INFO`) | Safeguard logged when a baseline existed, but none of the four perturbation axes could be run. | **Automated fallback**: Marks the sensitivity component as `SKIP` if every perturbation axis was inapplicable or returned no numeric values. |
| **`SEN-10`** | `custom_perturbation` | `SKIP` / `PASS` / `WARN` / `FAIL` | Tracks any extra, domain-specific sensitivity sweep (such as testing pixel resolution or cloud-mask strictness). | **Automated custom-axis tracker**: Automatically assigns `SEN-10` to any custom sensitivity parameter tested beyond the four standard axes (`SEN-02`..`SEN-05`). |

---

### 3.9 `LIT` — External Literature & Web Triangulation (`LIT-00`..`LIT-07`)

- **Component**: `litwebreview` | **Implementation**: `skills/geostars-litwebreview/` (`network = "bridge"`, CLI `./scripts/litreview`)
- **How the group works**: Combines **automated scholarly searches** (OpenAlex, arXiv, CrossRef) with **broad live web searches** across space agencies, scientific monitoring networks, and news. Every retrieved source is tagged by how directly comparable it is to the question before automated scoring evaluates numeric agreement and scientific consensus.

| Code | `check_name` | Outcomes / Severity | What Is Validated | How It Is Done & Implemented |
| :--- | :--- | :--- | :--- | :--- |
| **`LIT-00`** | `skipped` | `SKIP` (`INFO`) | Records that external literature and web review was skipped (for example, in an offline environment). | **Automated status log**: Cleanly marks the literature review as skipped with an explanation when internet/scholarly access is unavailable. |
| **`LIT-01`** | `answer_comparability` | `PASS` (`INFO`) / `WARN` (`WARNING`) | Checks whether external sources actually measure the **exact same area, dates, sensor, and metric**, or only offer partial/background context. | **Structured comparability tagging + rule check**: Each source is tagged as *directly comparable*, *partially comparable*, *contextual only*, or *not comparable* (noting differences in area, dates, metric definition, or method). Passes if at least one direct match exists; warns if only partial or background sources exist. |
| **`LIT-02`** | `source_coverage` | `PASS` (`INFO`) / `WARN` (`WARNING`) | Checks that the review consulted a diverse mix of credible, authoritative external sources rather than a single website. | **Automated source classifier**: Deduplicates links and classifies domains into 4 authority tiers — Tier 1 (peer-reviewed journals & government/space agencies), Tier 2 (preprints & research networks), Tier 3 (reputable news), and Tier 4 (general web). Passes when at least 2 unique sources (including at least 1 Tier 1 or Tier 2 source) are reviewed. |
| **`LIT-03`** | `quantitative_concordance` | `PASS` (`INFO`) / `WARN` (`WARNING`) / `FAIL` (`CRITICAL`) | Compares the candidate's numbers against published external figures or ranges — while protecting against false alarms from non-comparable studies. | **Comparability-aware numeric comparison**: Non-comparable and background sources are automatically excluded from pass/fail math checks. For comparable sources, checks whether the candidate falls inside a published `[min, max]` range or within **25%** tolerance (`PASS`), warns on moderate gaps, and flags a critical contradiction (`FAIL`) only when a directly comparable source differs sharply (> 4× tolerance). |
| **`LIT-04`** | `qualitative_consensus` | `PASS` (`INFO`) / `WARN` (`WARNING`) / `FAIL` (`CRITICAL`) | Evaluates whether the candidate's overall trend, physical explanation, and main takeaway agree with external scientific consensus. | **Automated verdict rollup**: Combines source authority, comparability (`LIT-01`), numeric agreement (`LIT-03`), and noted contradictions into an overall consensus rating: *strongly supported* or *broadly consistent* (`PASS`), *partially consistent / inconclusive / divergent* (`WARN`), or *contradicted* (`FAIL`). |
| **`LIT-05`** | `validation_triangulation` | `PASS` (`INFO`) / `WARN` (`WARNING`) | Checks whether external literature explains, confirms, or contradicts the internal warnings raised in earlier validation steps. | **Cross-step reconciliation check**: Pulls all open warnings and critical flags from earlier steps in the validation run and checks that external evidence was linked to explain or contextualize them — raising a warning if external evidence contradicts an earlier finding or if prior caveats were left unaddressed. |
| **`LIT-06`** | `contradiction_flag` | `WARN` (`WARNING`) / `FAIL` (`CRITICAL`) | Flags any direct, material contradiction between a claim in the candidate answer and an authoritative external report or paper. | **Structured contradiction log**: Converts each verified external contradiction logged during the review into a standardized warning (`WARN`) or critical failure (`FAIL`) depending on its severity, linking the contradicting source title and URL. |
| **`LIT-07`** | `source_verification` | `PASS` (`INFO`) / `WARN` (`WARNING`) | Confirms every external source cited in the review dossier has a valid, properly formatted web URL, DOI, or arXiv identifier. | **Automated link & ID check**: Deduplicates the bibliography and checks that every listed source has a valid `http`/`https` address, properly formatted DOI (`10.xxxx/...`), or arXiv ID — warning if any entry is malformed or missing a verifiable link. |

---

### 3.10 `CLM` — Quantitative Claims & EO Physical Bounds (`CLM-00`..`CLM-04`)

- **Component**: `claims` | **Implementation**: `mcp_servers/geostars-claims/` (`network = "none"`)
- **How the group works**: Runs **100% automated, offline checks** on written answers — pulling out every number and unit, standardizing units (e.g., hectares vs. $\text{km}^2$, Kelvin vs. Celsius), and checking internal consistency, physical laws, and context.

| Code | `check_name` | Outcomes / Severity | What Is Validated | How It Is Done & Implemented |
| :--- | :--- | :--- | :--- | :--- |
| **`CLM-00`** | `skipped` | `SKIP` (`INFO`) | Records that the quantitative claims and physical bounds check was skipped. | **Automated status log**: Records a clean "skipped" entry when claim checking is bypassed. |
| **`CLM-01`** | `claim_extraction` | `PASS` (`INFO`) / `FAIL` (`CRITICAL`) | Confirms the answer is not empty and extracts all numeric claims, ranges, uncertainties, and units for testing. | **Automated unit-aware parser**: Rejects blank answers with a critical failure; otherwise extracts every measurement (handling `±` margins, `~` approximations, ranges, and ignoring calendar years like `2024`) and converts units into a standard baseline for comparison. |
| **`CLM-02`** | `internal_consistency` | `PASS` (`INFO`) / `WARN` (`WARNING`) | Checks that the answer does not contradict itself numerically or state impossible percentages. | **Automated consistency rules**: Checks two things automatically: (1) flags percentages below `0%` or above `100%` unless the sentence is clearly describing relative growth/change, and (2) flags cases where the same named metric is given wildly different values (> 50% apart) in the same answer without any explanation. |
| **`CLM-03`** | `physical_bounds` | `PASS` (`INFO`) / `FAIL` (`CRITICAL`) | Checks that remote sensing values obey hard mathematical and physical limits on Earth. | **Automated physics table check**: Compares extracted metrics against a built-in table of physical limits — e.g., `NDVI`/`NDWI`/`NBR`/`NDBI` must lie between `-1` and `+1`, `dNBR` between `-2` and `+2`, albedo and emissivity between `0` and `1` (or `0–100%`), surface temperatures between `-95 °C` and `+90 °C`, and total areas cannot be negative. Violations trigger a critical failure. |
| **`CLM-04`** | `scope_completeness` | `PASS` (`INFO`) / `WARN` (`WARNING`) | Checks that numeric claims specify *when* and *where* (or *how*) the measurement applies. | **Automated context scan**: When an answer states numeric measurements, scans the text to confirm it mentions a time period (years, months, or seasons) or a geographic/sensor scope (region, basin, satellite, or study), warning if numbers are stated in a vacuum without context. |

---

### 3.11 `CIT` — Bibliographic & URL Citation Verification (`CIT-00`..`CIT-04`)

- **Component**: `citations` | **Implementation**: `mcp_servers/geostars-citations/` (`network = "bridge"`)
- **How the group works**: Runs **automated citation extraction and live online registry lookups** against CrossRef, OpenAlex, arXiv, and live web servers to catch hallucinated papers, mistyped DOIs, dead links, and mismatched publication years.

| Code | `check_name` | Outcomes / Severity | What Is Validated | How It Is Done & Implemented |
| :--- | :--- | :--- | :--- | :--- |
| **`CIT-00`** | `skipped` | `SKIP` (`INFO`) | Records that the bibliography and link verification step was skipped. | **Automated status log**: Records a clean "skipped" entry when citation verification is bypassed. |
| **`CIT-01`** | `citation_extraction` | `PASS` (`INFO`) / `WARN` (`WARNING`) | Confirms the synthesis actually includes citations (DOIs, arXiv IDs, URLs, or author-year references). | **Automated citation parser**: Scans the answer text and optional source list to extract and deduplicate DOIs, arXiv preprint IDs, web URLs, and `Author et al. (Year)` references, raising a warning if a literature synthesis cites zero sources. |
| **`CIT-02`** | `doi_arxiv_verification` | `PASS` (`INFO`) / `WARN` (`WARNING`) / `FAIL` (`CRITICAL`) | Confirms every cited academic DOI and arXiv paper ID actually exists in official scholarly databases. | **Live registry lookup**: Queries **CrossRef** (with automatic fallback to **OpenAlex**) for every DOI and the **arXiv API** for every preprint ID. If the registry returns "404 Not Found," it flags a critical failure (exposing a fabricated or mistyped paper ID); temporary network outages log a warning. |
| **`CIT-03`** | `url_verification` | `PASS` (`INFO`) / `WARN` (`WARNING`) / `FAIL` (`CRITICAL`) | Confirms standalone web links in the answer are properly formatted and actually load online. | **Live HTTP link check**: Sends a lightweight web request (`HEAD`, falling back to `GET` if blocked) to each cited web URL. Working links (`200–399`) pass; dead links (`404` or `410`) trigger a critical failure; unreachable servers trigger a warning. |
| **`CIT-04`** | `citation_metadata_integrity` | `PASS` (`INFO`) / `WARN` (`WARNING`) | Checks that citation details are accurate (matching publication years, valid ID formats, and clickable links). | **Automated metadata cross-check**: Compares the publication year written in the answer against the official year returned by CrossRef/OpenAlex/arXiv (warning if off by 2+ years), flags malformed IDs, and warns if an answer only drops vague `Author (Year)` names without any verifiable DOI or URL. |

---

### 3.12 `ENT` — Claim-to-Source Entailment (`ENT-00`..`ENT-04`)

- **Component**: `entailment` | **Implementation**: `mcp_servers/geostars-citations/` (`network = "bridge"`)
- **How the group works**: Even when a cited paper is real (`CIT-02`), an AI answer might misquote it or stretch its findings to the wrong region. An automated preparation step pairs every extracted number/claim with the verified bibliography from Step 2, and the host AI reviewer reads the source abstracts/pages to verify three strict faithfulness rules (`ENT-01`..`ENT-03`).

| Code | `check_name` | Outcomes / Severity | What Is Validated | How It Is Done & Implemented |
| :--- | :--- | :--- | :--- | :--- |
| **`ENT-00`** | `skipped` | `SKIP` (`INFO`) | Records that claim-to-source faithfulness checking was skipped. | **Automated status log**: Records a clean "skipped" entry when source entailment checking is bypassed. |
| **`ENT-01`** | `claim_support` | `PASS` / `WARN` / `FAIL` | Confirms each cited paper or agency report actually states the specific number or fact attributed to it. | **Automated claim-pairing + AI source audit**: Automatically lists every extracted numeric claim next to its surrounding text and verified citations; the reviewer inspects the cited papers/pages and flags unsupported claims. |
| **`ENT-02`** | `scope_faithfulness` | `PASS` / `WARN` / `FAIL` | Checks that the answer did not quietly stretch a study's findings to a different region, time period, or definition. | **Structured AI source audit**: Compares the geographic area, dates, sensor, and metric definition in the cited source against how the candidate answer presents them, flagging unacknowledged "scope drift." |
| **`ENT-03`** | `misattribution_or_fabrication` | `PASS` / `WARN` / `FAIL` | Catches real papers being credited for claims they never made, or numbers mixed up across two different studies. | **Structured AI source audit**: Flags a critical failure if invented statistics are pinned onto a real citation, or a warning/failure if findings from multiple studies are conflated. |
| **`ENT-04`** | `entailment_assessment` | `PASS` / `WARN` / `FAIL` | Captures any additional source-grounding observation outside `ENT-01`..`ENT-03`. | **Automated fallback tracker**: Standardizes any custom source-faithfulness notes submitted during the entailment audit. |

---

### 3.13 `PHY` — EO Mission & Sensor Physics (`PHY-00`..`PHY-04`)

- **Component**: `physics` | **Implementation**: `mcp_servers/geostars-claims/` (`network = "none"`) + built-in 18-mission catalog (`src/geostars_core/validation/eo_missions.py`)
- **How the group works**: Splits the answer into individual sentences, recognizes mentions of **18 major satellite missions and climate datasets** (Sentinel-1/2/3/5P, Landsat 5/7/8/9, MODIS, VIIRS, GRACE, GRACE-FO, ICESat-2, SMAP, SRTM, ERA5, CHIRPS, GPM), smartly ignores negated sentences (such as *"Sentinel-2 does **not** have a thermal band"*), and runs automated hardware and launch-date rules.

| Code | `check_name` | Outcomes / Severity | What Is Validated | How It Is Done & Implemented |
| :--- | :--- | :--- | :--- | :--- |
| **`PHY-00`** | `skipped` | `SKIP` (`INFO`) | Records that the satellite mission and sensor physics check was skipped. | **Automated status log**: Records a clean "skipped" entry when mission physics checks are bypassed. |
| **`PHY-01`** | `mission_temporal_validity` | `PASS` (`INFO`) / `WARN` (`WARNING`) / `FAIL` (`CRITICAL`) | Confirms satellites are only cited for years they were actually in orbit, and single-snapshot maps are not used alone for multi-year trends. | **Automated mission-timeline check**: Compares years mentioned alongside a satellite against its launch and retirement dates in the built-in mission catalog (e.g., claiming Sentinel-2 data from 2010 fails critically because it launched in 2015). Also warns if a static one-time elevation map (Feb 2000 SRTM) is proposed by itself to measure multi-year elevation change. |
| **`PHY-02`** | `sensor_capability_validity` | `PASS` (`INFO`) / `FAIL` (`CRITICAL`) | Confirms claimed measurements are physically possible with that satellite's onboard instruments. | **Automated hardware-capability check**: Cross-checks each mentioned mission's instrument types against the measurement claimed in the sentence — flagging critical failures for impossible pairings like measuring thermal Land Surface Temperature with Sentinel-2 (optical only) or optical `NDVI` directly from Sentinel-1 radar. |
| **`PHY-03`** | `band_wavelength_resolution` | `WARN` (`WARNING`) | Checks that stated pixel sizes and band names match the satellite's actual specifications. | **Automated resolution & band check**: Raises a warning if a sentence claims a pixel resolution more than 2.5× sharper than the satellite's finest native pixel size (unless pan-sharpening or downscaling is mentioned — e.g., claiming `10 m` native MODIS imagery), or mixes up band names across satellites (like citing Landsat band `ST_B10` on Sentinel-2). |
| **`PHY-04`** | `eo_physics_assessment` | `PASS` / `WARN` / `FAIL` | Captures supplemental remote sensing physics observations from the AI reviewer (or passes cleanly when no specific satellite is named). | **Automated merge**: Combines any extra physics review notes from the host AI agent with the automated catalog checks, or records a clean `PASS` if the answer is general and names no specific mission. |

---

### 3.14 `CAL` — Epistemic Calibration & Transparency (`CAL-00`..`CAL-04`)

- **Component**: `calibration` | **Implementation**: `mcp_servers/geostars-claims/` (`network = "none"`)
- **How the group works**: Runs as the **final step** of non-code modes so it can compare the tone and caveats in the candidate's prose against **every warning or discrepancy uncovered in earlier steps** — checking whether the answer communicates honest uncertainty rather than false confidence.

| Code | `check_name` | Outcomes / Severity | What Is Validated | How It Is Done & Implemented |
| :--- | :--- | :--- | :--- | :--- |
| **`CAL-00`** | `skipped` | `SKIP` (`INFO`) | Records that the confidence and caveat calibration check was skipped. | **Automated status log**: Records a clean "skipped" entry when calibration review is bypassed. |
| **`CAL-01`** | `uncertainty_disclosure` | `PASS` (`INFO`) / `WARN` (`WARNING`) / `FAIL` (`CRITICAL`) | Checks whether numeric estimates include uncertainty margins, ranges, or "approximate" qualifiers when exact precision is unwarranted. | **Automated language scan + prior-step check**: Scans the answer for uncertainty phrasing (`±`, `~`, *approximately, range, between, confidence interval*) and checks earlier validation steps. Automatically warns if earlier steps found discrepancies/caveats yet the answer states pinpoint numbers with zero uncertainty qualifiers. |
| **`CAL-02`** | `scope_caveat_transparency` | `PASS` (`INFO`) / `WARN` (`WARNING`) / `FAIL` (`CRITICAL`) | Checks whether important data limitations, cloud/sensor limits, or study mismatches found in earlier steps are openly mentioned to the reader. | **Automated caveat cross-check**: Collects all warnings and critical findings from earlier steps and scans the candidate answer for limitation/caveat phrasing (*caveat, limitation, however, cloud cover, resolution limit, not directly comparable*). Warns if prior steps flagged issues that the answer completely glosses over. |
| **`CAL-03`** | `abstention_appropriateness` | `PASS` (`INFO`) / `WARN` (`WARNING`) / `FAIL` (`CRITICAL`) | Checks that the answer honestly abstains or hedges when reliable data is missing — rather than guessing confidently (or refusing unnecessarily). | **Automated hedging detection + AI review**: Detects abstention phrases (*cannot determine, insufficient data, unable to verify*) and evaluates whether hedging/abstaining matches the actual availability of evidence. |
| **`CAL-04`** | `calibration_assessment` | `PASS` / `WARN` / `FAIL` | Captures any additional epistemic calibration observation outside `CAL-01`..`CAL-03`. | **Automated fallback tracker**: Standardizes any custom calibration or communication-clarity notes submitted during the review. |

---

### 3.15 `TLC` — Agentic / API Tool-Trace Grounding (`TLC-00`..`TLC-04`)

- **Component**: `tool_trace` | **Implementation**: `mcp_servers/geostars-grounding/` (`network = "none"`)
- **How the group works**: Audits the **raw log of external tool or API calls** (`tool_trace.json`) made by an AI agent — automatically checking every tool's input parameters, error/empty statuses, and returned numbers against what the agent ultimately wrote to the user.

| Code | `check_name` | Outcomes / Severity | What Is Validated | How It Is Done & Implemented |
| :--- | :--- | :--- | :--- | :--- |
| **`TLC-00`** | `skipped` | `SKIP` (`INFO`) | Records that the tool-trace grounding audit was skipped. | **Automated status log**: Records a clean "skipped" entry when tool-trace auditing is bypassed. |
| **`TLC-01`** | `tool_selection_adequacy` | `PASS` (`INFO`) / `WARN` (`WARNING`) / `FAIL` (`CRITICAL`) | Confirms tools were actually called in the trace and that the chosen tools fit the question's topic, region, and timeframe. | **Automated log check + AI review**: Counts recorded tool calls (warning immediately if the trace log is empty), lists the unique tools used, and incorporates AI review on whether those tools fit the physical question. |
| **`TLC-02`** | `tool_parameter_sanity` | `PASS` (`INFO`) / `FAIL` (`CRITICAL`) | Confirms every tool was called with valid map coordinates, non-inverted bounding boxes, and chronological dates. | **Automated parameter validator**: Inspects the inputs of every tool call and flags a critical failure if latitude is outside `[-90, 90]`, longitude is outside `[-180, 180]`, south/west bounds exceed north/east bounds, or `start_date` is later than `end_date`. |
| **`TLC-03`** | `tool_output_faithfulness` | `PASS` (`INFO`) / `WARN` (`WARNING`) / `FAIL` (`CRITICAL`) | Checks that the numbers written in the final answer actually came from the data returned by the tools. | **Automated payload-to-answer matching**: Extracts all numbers from successful tool outputs and compares them against every numeric claim in the final prose (within a 5% rounding margin). Passes when at least **70%** of claims match raw tool numbers directly; warns and lists unmatched numbers for verification when below 70%. |
| **`TLC-04`** | `silent_failure_masking` | `PASS` (`INFO`) / `WARN` (`WARNING`) / `FAIL` (`CRITICAL`) | Catches cases where tools crashed, timed out, or returned empty data, yet the agent hid the failure and invented confident numbers anyway. | **Automated failure-masking detector**: Checks every tool call for errors (`HTTP >= 400`, `ok: false`, error messages) or empty results (`[]`, `count: 0`) and scans the prose for honest disclosure (*unavailable, error, no data*). Flags a **critical failure** if *all* tools failed/returned empty while the answer states confident numbers without mentioning the failure (or a **warning** if *some* calls failed silently). |

---

### 3.16 `ORC` — Independent GEE Empirical Oracle (`ORC-00`..`ORC-03`)

- **Component**: `oracle` | **Implementation**: `mcp_servers/geostars-grounding/` (`network = "none"`) + `skills/geostars-gee-analysis/` (live GEE container)
- **How the group works**: An optional **live satellite reality check** (`--include-oracle`) for non-code answers. When a paper, web synthesis, or external API makes a quantitative claim that satellites can measure directly, the host AI agent runs a fresh Google Earth Engine measurement and compares the two answers after automatic unit conversion (default tolerance **15%**).

| Code | `check_name` | Outcomes / Severity | What Is Validated | How It Is Done & Implemented |
| :--- | :--- | :--- | :--- | :--- |
| **`ORC-00`** | `skipped` | `SKIP` (`INFO`) | Records that the optional Earth Engine satellite cross-check was cleanly skipped. | **Automated status log**: Records a clean `SKIP` when the question cannot be measured by satellite (e.g., a purely conceptual or policy question) or Earth Engine is unavailable. |
| **`ORC-01`** | `computability_assessment` | `PASS` / `WARN` / `SKIP` | Assesses whether the candidate's claims can actually be tested empirically with satellite imagery in Earth Engine. | **Automated keyword + claim pre-check**: Checks whether the question involves satellite-measurable quantities (like burned/flooded area, glacier ice, vegetation indices, temperature, or rainfall) *and* whether the answer contains numeric claims, guiding the agent on whether to run a GEE check or skip cleanly. |
| **`ORC-02`** | `oracle_execution` | `PASS` (`INFO`) / `WARN` (`WARNING`) / `FAIL` (`CRITICAL`) | Confirms the independent Earth Engine check script ran cleanly and produced numeric satellite measurements. | **Automated execution check**: Logs a critical failure if the Earth Engine script crashed with an error, a warning if it ran without printing any numeric `<RESULT>` measurements, or `PASS` once valid satellite numbers are captured. |
| **`ORC-03`** | `oracle_concordance` | `PASS` (`INFO`) / `WARN` (`WARNING`) / `FAIL` (`CRITICAL`) | Measures how closely the non-code answer's numbers agree with the independent live satellite measurement. | **Unit-aware numeric comparison**: Automatically converts units into matching families (e.g., hectares to $\text{km}^2$) and computes the median percentage gap between the candidate answer and the live GEE measurement: within **15%** passes (`PASS`), **15%–30%** warns (`WARN`), and above **30%** flags a critical contradiction (`FAIL`). |

---

## 4. Orchestration CLI (`./scripts/valreport`) & HTML Deliverable Bundle

The `geostars-validation` skill (`skills/geostars-validation/src/geostars_validation/`) manages step-by-step progress tracking and live HTML report generation through `./scripts/valreport` (running inside an offline Docker container with workspace file access).

### 4.1 Step Lifecycle Commands (`cli.py` & `state.py`)

| Subcommand | Purpose & How It Works |
| :--- | :--- |
| **`valreport init`** | **Initialize a validation run**: Selects the right validation mode (explicitly or automatically via `--mode auto`), builds the ordered checklist of steps (including `--include-oracle` if requested), loads all candidate inputs (answer text, workflow diagram, GEE script, citations, or tool logs), and creates the live auto-refreshing `validation_report.html` and top-level `index.html`. |
| **`valreport start-step`** | **Mark a step in progress**: Records the start time for the current step and updates the live HTML progress bar so a user watching in a browser sees which check is currently running. |
| **`valreport record-correction`** | **Log a workflow diagram repair**: Records what structural issue was fixed in a Mermaid diagram repair round and updates `validation_report.html` to display the original and repaired diagrams side by side. |
| **`valreport finish-step`** | **Save a step's findings**: Validates and saves the completed step's pass/warn/fail results, records how long the step took, updates the overall run status, and refreshes the HTML dashboards. |
| **`valreport skip-step`** | **Cleanly skip an inapplicable step**: Logs a clean `<PREFIX>-00` skip status with a human-readable explanation (for example, skipping sensitivity sweeps when no runnable code exists). |
| **`valreport finalize`** | **Complete the audit & publish reports**: Marks the validation run finished, turns off browser auto-refresh, writes the final `validation_result.json` summary, generates the executive `question_report.html` monograph, and updates the top-level `index.html` file catalog. |
| **`valreport build-question-report` / `build-index` / `render`** | **Re-generate individual HTML views**: Standalone commands to rebuild `question_report.html`, refresh the folder-wide `index.html` catalog, or re-render `validation_report.html` at any time from saved JSON state. |

### 4.2 Cross-Linked HTML & JSON Output Bundle

Every completed validation run produces a self-contained, XSS-safe, warm cartographic editorial output bundle with interactive `CHECK_CATALOG` help popovers:

1. **`validation_out/validation_state.json` & `validation_out/validation_result.json`**: Mutable live step state and final canonical `ValidationPipelineResult` JSON (`mode`, `overall_status`, `components[*]`, `correction_timeline`, `graphs`).
2. **`validation_out/validation_report.html`** (`renderer.py`): Step-by-step audit dashboard displaying the active mode banner and rationale, live progress bar, zoomable Mermaid v11 original/repaired DAGs, 3-way replication truth tables, sensitivity bounds/CV tables, non-code claim/citation/physics/tool-trace/oracle panels, Step 8 `LIT-01..07` bibliography and comparability breakdown, and per-finding `XXX-NN` badges.
3. **`validation_out/question_report.html`** (`question_renderer.py` + `question_models.py`): Reader-facing scientific monograph report featuring sticky sidebar navigation, hero KPI cards, interactive Chart.js v4 time-series/breakdown/sensitivity charts, zoomable Mermaid v11 workflow diagram, automatically surfaced `WARNING`/`CRITICAL` validation caveats, Step 8 external consensus card, and linked interactive `geemap` Leaflet maps.
4. **`./index.html`** (`index_renderer.py`): Top-level recursive workspace asset catalog categorizing all generated reports, validation JSONs, plots/maps, diagrams/Markdown dossiers (`litwebreview_report.md`), GEE Python scripts, and geospatial data files.
