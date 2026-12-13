# geostars_core

Modular Python foundation for Earth Observation (EO) geospatial analysis workflows, answer validation, [Agent Skills](https://agentskills.io/)-compatible containerized skills, and local containerized Model Context Protocol (MCP) servers.

All skills and MCP servers run inside locally built Docker containers with **zero internal LLM SDKs or API keys** — all reasoning, DAG design, code generation, iterative error-fixing, and semantic auditing are owned by the host coding agent, while containers handle deterministic execution, Earth Engine queries, validation scoring, and report generation.

## Key Capabilities

- **`geostars_core.pipelines`**: Abstract, synchronous in-process DAG execution engine supporting lazy in-memory backend objects (e.g., Google Earth Engine handles), resource/lifecycle hooks, dry-run validation, `<RESULT>` XML output parsing, and Mermaid DAG validation.
- **`geostars_core.validation`**: Abstract validation contracts (`QuestionSpec`, `CandidateAnswer`, `AnswerValidator`, `ValidationRunner`, `ValidationReport`) plus shared pipeline validation models (`ComponentResult`, `ValidationFinding`, `GroundTruth`, `ValidationPipelineResult`), lenient Mermaid DAG parsing, and `<RESULT>` XML + regex numerical extraction.
- **`geostars_core.mcp`**: Reusable local MCP server bootstrap helpers (`MCPServer` / `FastMCP` factory supporting `mcp` 1.x & 2.x, typed `MCPServerLike` protocol, `stdio` & `streamable-http` transport CLI, stderr-only logging guard).
- **`geostars_core.skills`**: Zero-dependency [agentskills.io](https://agentskills.io/) frontmatter parser and spec validator.
- **`geostars_core.installer` & `scripts/install.sh`**: Coding-agent-agnostic installer that builds local Docker images for skills and MCP servers and installs container-executing wrappers and native MCP configs using only Docker and stock Python 3.11+ on the host.

---

## Provided Skills (`skills/`)

All skills conform to [agentskills.io](https://agentskills.io/) and install container-executing wrapper scripts under `scripts/`.

### 1. `geostars-gee-analysis` ([skills/geostars-gee-analysis/](skills/geostars-gee-analysis/))
Earth Observation analysis and Google Earth Engine (GEE) execution skill (Docker image: `geostars-skill-geostars-gee-analysis:latest`, command wrapper: `./scripts/gee`).

- **Catalogue & STAC Discovery (`./scripts/gee catalogue ...`)**: Search the GEE dataset catalog, inspect STAC metadata and band definitions, fetch Markdown dataset docs, and check live imagery availability over date ranges and AOIs.
- **Parametric Raster Analyses (`./scripts/gee analyze ...`)**: Seven prebuilt DAG-backed GEE raster operations (`download`, `index`, `zonal-stats`, `composite`, `mask`, `threshold-area`, `multi-period`).
- **Custom GEE Script Execution (`./scripts/gee exec ...`)**: AST static validation and headless execution of `gee_main()` scripts emitting structured `<RESULT>` XML outputs and optional interactive `geemap.Map` HTML exports.
- **Mermaid DAG Validation (`./scripts/gee dag validate ...`)**: Syntax, acyclicity, abstractness, and STAC dataset-ID verification.
- **Parameter Sensitivity Sweeps (`./scripts/gee sensitivity ...`)**: Deterministic parameter sampling (`distribute_points`), kwarg/AST sweep execution, Matplotlib plots, and Markdown sensitivity reports.
- **Run Artifact Persistence (`./scripts/gee record ...`)**: Saves `QuestionRecord` JSON artifacts (question, DAG, code, `<RESULT>` values) consumed directly by `geostars-validation`.
- **GEE Authentication**: Headless fallback supporting service-account keys (`GEE_PRIVATE_KEY_PATH` / `GOOGLE_APPLICATION_CREDENTIALS` or persistent `~/.config/earthengine/service_account.json`), `authorized_user` gcloud ADC JSON (`~/.config/gcloud` + `quota_project_id`), or default `~/.config/earthengine/credentials` paired with `GEE_PROJECT` / `EARTHENGINE_PROJECT`. `scripts/install.sh` checks live GEE access automatically and includes a step-by-step credential setup wizard if needed.

### 2. `geostars-validation` ([skills/geostars-validation/](skills/geostars-validation/))
Multi-mode EO validation orchestrator skill supporting both full **8-step GEE code + DAG audits** (`gee_pipeline`, default) and **non-code EO answer validation modes** (`literature_synthesis`, `conceptual_eo`, `tool_trace`, plus `--mode auto` inference and optional `--include-oracle` independent GEE cross-checking), generating a cohesively styled three-page warm editorial HTML bundle — a live-updating diagnostic report, a question-specific scientific report, and an output-folder asset index (Docker image: `geostars-skill-geostars-validation:latest`, offline `network = "none"`, command wrapper: `./scripts/valreport`).

- **Ordered Mode-Aware Execution**:
  - `gee_pipeline` (default, 8 steps): Steps 1–7 (`geostars-*` MCP servers) + Step 8 (`geostars-litwebreview`).
  - `literature_synthesis`: `claims` → `citations` → `entailment` → `formulas` (prose) → `litwebreview` → `calibration` (ideal for web/paper-search answers with zero GEE code).
  - `conceptual_eo`: `[integrity]` (if a DAG is given) → `physics` → `formulas` (prose) → `compatibility` (prose) → `litwebreview` → `calibration`.
  - `tool_trace`: `tool_trace` → `claims` → `formulas` (prose) → `litwebreview` → `calibration` (for agentic/MCP/API answers such as EVE or GloFAS).
  - Optional `--include-oracle` inserts an independent GEE computational cross-check (`oracle`, `ORC-00..03`) before `calibration` on any non-code mode.
- **Live-Updating Validation Report (`validation_report.html`)**:
  - Commands: `init` (accepts `--mode`, `--include-oracle`, `--tool-trace-file`, `--sources-file`, and `--record-file` from `geostars-gee-analysis`), `start-step`, `record-correction`, `finish-step`, `skip-step`, `finalize`, `build-question-report`, `build-index`, and `render`.
  - Atomically writes host-readable (`0o644`), XSS-safe `validation_report.html` before and after every step in the same warm cartographic editorial theme as `question_report.html`, with `<meta http-equiv="refresh" content="3">` while running (removed automatically on `finalize`) so you can watch live progress in a browser.
  - Displays the active validation mode badge, dynamic progress stepper, original vs. corrected Mermaid DAG comparison (omitted when non-code modes have no DAG), STAC/availability tables, 3-way `REP-02..REP-06` truth tables, sensitivity drift/CV tolerance bars, specialized non-code panels (extracted claims, DOI/arXiv/URL verification, entailment, EO mission physics, tool-trace grounding, oracle concordance, epistemic calibration), Step 8 literature/web triangulation panels, filterable consolidated findings with canonical `XXX-NN` check IDs, and canonical `validation_result.json`.
- **Question-Specific Scientific Report (`question_report.html`)**:
  - Automatically generated on `finalize` (enriched with optional `--narrative-file question_brief.json` and `--sensitivity-sweep-file sensitivity_results.json`, or re-exported via `build-question-report`) and 3-way cross-linked with `validation_report.html` and `index.html`.
  - Presents an editorial scientific monograph tailored to the EO question: hero KPI cards with headline answer metrics, executive narrative and breakdown tables, interactive Chart.js sensitivity graphs (multi-parameter sweep curves and Step 7 perturbation/drift bars), surfaced methodological caveats & `CRITICAL`/`WARNING` validation flags with interpretation notes, 8-step validation scorecard with Step 8 External Literature & Web Evidence summary, zoomable/fullscreen Mermaid DAG, collapsible code viewer, and linked workspace artifacts.
- **Top-Level Output Folder Asset Index (`index.html`)**:
  - Automatically placed at the top level of the question output folder (e.g., `<question-dir>/index.html`, even when validation artifacts live under `validation_out/`), created on `init`, refreshed on each step, finalized **last** on `finalize`, and refreshable anytime via `./scripts/valreport build-index --output-dir .`.
  - Recursively catalogs every `.json`, `.md`, `.html`, `.py`, `.txt`, `.log`, plot/figure (with inline previews), Mermaid DAG, geospatial/tabular dataset, and arbitrary file across the entire question folder and all subdirectories, with offline category filter pills, instant search, featured quick-launch cards, and a collapsible directory tree.

### 3. `geostars-litwebreview` ([skills/geostars-litwebreview/](skills/geostars-litwebreview/))
External literature and web triangulation skill implementing **Step 8 (`litwebreview`)** of the GeoSTARS validation workflow, also usable standalone (Docker image: `geostars-skill-geostars-litwebreview:latest`, `network = "bridge"`, command wrapper: `./scripts/litreview`).

- **Review Context Packaging (`./scripts/litreview prepare ...`)**: Reads the candidate answer, extracted metrics, and Steps 1–7 statuses/caveats (from `validation_state.json`, `QuestionRecord`, or CLI flags) into `litwebreview_context.json` with suggested search angles.
- **Keyless Scholarly Search (`./scripts/litreview search ...`)**: Queries **OpenAlex**, **arXiv** (Atom XML), and **CrossRef** directly inside the container with zero API keys, normalizing DOIs, classifying source authority tiers, and deduplicating hits across backends.
- **Broad Web Triangulation, Comparability & Deterministic Scoring (`./scripts/litreview evaluate ...`)**: Combines container scholarly hits with host-agent live web search across **government & space agencies** (NASA, ESA, Copernicus, NOAA, USGS, WMO), **scientific community reports** (IPCC, WGMS, ReliefWeb, GFW), **reputable news**, and any other relevant web source, explicitly classifying whether each source provides a direct comparable answer vs. partially comparable or contextual/non-comparable evidence (tracking spatial extent, temporal span, metric definition, and methodology mismatches), and evaluates canonical checks `LIT-00..07` (`answer_comparability`, `source_coverage`, `quantitative_concordance`, `qualitative_consensus`, `validation_triangulation`, `contradiction_flag`, `source_verification`) into a canonical `ComponentResult` JSON and optional Markdown dossier (`litwebreview_report.md`). Optionally integrates `geostars-eve` (`--include-eve`), **disabled by default** unless explicitly requested by the user.

### 4. `geostars-benchmark` ([skills/geostars-benchmark/](skills/geostars-benchmark/))
End-to-end Earth Observation QA benchmarking skill for comparing user-selected arms across ESA EVE configurations, external GeoSTARS skills (`geostars-gee-analysis`, `geostars-litwebreview`), host LLM / codegen baselines, and custom or longitudinal snapshots (Docker image: `geostars-skill-geostars-benchmark:latest`, `network = "bridge"`, command wrapper: `./scripts/eobench`).

- **Dataset & Custom User Questions (`geostars-benchmark-dataset` MCP + `./scripts/eobench dataset ...`)**: Fast in-memory MCP tools (`inspect_dataset`, `list_domains`, `count_questions`, `sample_questions`, `get_question`, `get_questions`, `search_questions`, `estimate_benchmark_tokens`) and CLI fallback create frozen stratified/quota/per-stratum splits from `data/eoqa_benchmark.json` (4,793 flat `question`/`answer` items across 27 EO domains: `eve_jan2026` + `websearch` OOD), import custom user EO questions (with or without reference answers), and run zero-token `check-index` (`POST /retrieve`).
- **User-Selected Arm Evaluation & All-Pairs `R7` Decision Matrix (`--arms` & `eobench compare`)**: Choose any arms from 15 built-in presets (11 ESA EVE configurations across parametric LLM, retrieval-only, RAG, agentic EO MCPs, and final-script GEE codegen, plus 4 external peers: `host_llm`, `geostars_litwebreview`, `geostars_gee_analysis`, `host_gee_codegen`), custom `--arms-file` definitions, or longitudinal snapshots via `--arms` (or `eobench compare --run-a ... --run-b ... --arm-a ... --arm-b ...`); `eobench score` automatically computes all directed `(arm_a, arm_b)` comparisons across the evaluated arms and renders them as an interactive 2D **Arm Decision Matrix (`R7`)** with hover detail popovers.
- **Unified 7-Rubric Scorecard (`R1`–`R7`), Prompt Provenance, Timing Telemetry & Adjacent Execution Trace JSON**: Multi-result and numeric-only fair deterministic signals + blinded randomized host-agent judging (`judge-prepare` / `score` / `compare`) with paired bootstrap 95% CIs, McNemar/Wilcoxon tests, Bradley-Terry Elo, and `R7` Worthwhile Verdicts (`clear_advantage`, `niche_advantage`, `parity`, `not_worthwhile`). Every generated report (`benchmark_report.html`, `index.html`, `summary_tables.md`, `benchmark_summary.json`) **must include the verbatim generation prompt** (enforced by `eobench report`), logs wall-clock execution timings across all components (`sampling`, `eve`, `host_agent`, `llm_judging`, `scoring`, `reporting`), and writes a complete secret-redacted **adjacent execution trace JSON** (`benchmark_report_trace.json`, or `<report_stem>_trace.json` via `eobench export-trace`) capturing all calls, LLM responses, thinking/reasoning, tool calls/results, errors, and automatic/logged retries.

---

## Provided Local MCP Servers (`mcp_servers/`)

Twelve locally containerized `stdio` MCP servers (seven implementing Steps 1–7 of the GEE validation pipeline, three powering non-code EO validation modes, one standalone server for ESA Earth Virtual Expert, and one in-memory-cached EOQA benchmark dataset server). Each runs via `docker run -i --rm --init` (without `-t`).

| Step / Role | Server Name | Network | Exposed MCP Tools | Purpose |
| :-: | :--- | :--- | :--- | :--- |
| 1 | **`geostars-integrity`** | `none` | `check_integrity`, `prepare_graph_fix` | Deterministic structural Mermaid DAG checks (`non_empty`, `acyclicity`, `connectivity`, `orphan_nodes`, `dataset_roots`, `has_leaves`, INT-07 `type_mismatch`, optional `abstract_leakage`) and graph-repair prompts. |
| 2 | **`geostars-sanity`** | `bridge` | `prepare_sanity`, `verify_sanity` | EO domain keyword scope check (`SAN-01`), deterministic dataset/date/band hint extraction, official GEE STAC catalog & band validation, and live Earth Engine imagery availability checks (mounts `~/.config/earthengine`, `~/.config/gcloud`, and GEE key files). |
| 3 | **`geostars-compatibility`** | `none` | `prepare_compatibility`, `evaluate_compatibility` | Deterministic structural/cloud-masking pre-check hints (for both Mermaid DAGs and prose-only EO methodologies via optional `graph_raw` + `response_text`), 4-criterion EO scientific coherence review rubric (`dataset_appropriateness`, `operation_ordering`, `missing_steps`, `domain_concerns`), and structured findings evaluator. |
| 4 | **`geostars-formulas`** | `none` | `check_formulas`, `check_arithmetic`, `list_reference_formulas` | Reference spectral index verification (`NDVI`, `NDWI`, `EVI`, `NBR`, `NDBI`, `SAVI`), Sentinel-2/Landsat band checks, unit conversion checks (`kelvin_to_celsius`, `m2_to_km2`, `reflectance_scaling`), plus inline safe Python AST arithmetic verification (`MTH-01` `calculation_replication`) and `mean`-vs-outlier appropriateness (`MTH-02`), supporting both DAG/code and prose-only answers. |
| 5 | **`geostars-replication`** | `none` | `prepare_replication`, `evaluate_replication` | Independent GEE re-execution brief, `<RESULT>` XML + regex numerical extraction, ground-truth tolerance checks, 3-way Truth Table classification (`REP-02` through `REP-06`), and direct candidate-vs-replication matching when no ground truth is supplied. |
| 6 | **`geostars-factuality`** | `none` | `prepare_factuality`, `evaluate_factuality` | Deterministic static Python AST + GEE regex risk scan (missing `filterBounds`, bare `except:`, unguarded `.first()`/`.getInfo()`, hardcoded dates) paired with `FAC-01` (`code_inspection`) and `FAC-02` (`weak_points`) review rubric and evaluator. |
| 7 | **`geostars-sensitivity`** | `none` | `generate_perturbations`, `evaluate_sensitivity` | 4-axis Mermaid DAG perturbation generator (`temporal_shift`, `spatial_shift`, `threshold_variation`, `dataset_substitution`) and statistical sensitivity evaluator (`bounds_check`, `variance_check` CV, `convergence_check`, or clean `SKIP` when no runnable code is available). |
| Non-Code | **`geostars-claims`** | `none` | `check_claims`, `check_eo_physics`, `list_eo_missions`, `prepare_calibration`, `evaluate_calibration` | Offline quantitative claim extraction, internal consistency, EO physical bounds & scope checks (`CLM-00..04`), deterministic EO mission/sensor physics validation against an 18-mission catalog (`PHY-00..04`), and epistemic calibration review (`CAL-00..04`). |
| Non-Code | **`geostars-citations`** | `bridge` | `verify_citations`, `prepare_entailment`, `evaluate_entailment` | Extracts DOIs, arXiv IDs, URLs, and author-year citations; verifies existence & metadata online via keyless CrossRef, OpenAlex, arXiv, and HTTP checks (`CIT-00..04`, or offline syntax mode); and structures claim-to-source entailment auditing (`ENT-00..04`). |
| Non-Code | **`geostars-grounding`** | `none` | `prepare_tool_trace`, `evaluate_tool_trace`, `prepare_oracle`, `evaluate_oracle` | Audits agentic/API/MCP tool execution traces for tool selection, coordinate/date validity, payload-to-prose numeric faithfulness, and silent-failure masking (`TLC-00..04`), plus optional independent GEE empirical oracle cross-checking (`ORC-00..03`). |
| ESA EVE | **`geostars-eve`** | `bridge` | `check_eve_health`, `check_eve_account`, `list_eve_collections`, `retrieve_eve_passages`, `query_eve`, `list_eve_mcp_servers`, `list_eve_models`, `query_eve_llm`, `query_eve_agentic` | Clean standalone client for the **European Space Agency Earth Virtual Expert (EVE) API (`v1.9+`, `https://eve-chat.chat/api`)**: health/account/quota checks, public EO collection & platform model listing (`eve_jsc`, `fallback`, `jsc_large`), pure-LLM ablation queries, direct RAG passage retrieval, RAG queries (via `/stream-generate-agentic` with `eve_retrieval`), and EVE's hosted agentic MCP pipeline preserving sources, citations, tool traces, latencies, and token usage (authenticates via `EVE_API_KEY` or persistent `~/.config/eve/credentials.json`). |
| EOQA Dataset | **`geostars-benchmark-dataset`** | `none` | `inspect_dataset`, `list_domains`, `count_questions`, `sample_questions`, `get_question`, `get_questions`, `search_questions`, `estimate_benchmark_tokens` | Fast, in-memory-cached server over `data/eoqa_benchmark.json` (baked into the image at `/app/data/eoqa_benchmark.json` with runtime overrides): instant O(1) question lookup, keyword/regex/DOI/author search, dry-run filter counts, EVE token estimation, and deterministic multi-criteria sampling (presets, strategies, explicit quotas, `k_per_*`, `exclude_ids`) emitting ready-to-use `SplitManifest` JSON with timing telemetry. |

---

## Repository Layout

```text
.
├── docker/base.Dockerfile     # Shared Python base image with geostars_core installed
├── scripts/install.sh         # Universal host installer (Docker + Python 3.11+ stdlib)
├── skills/
│   ├── geostars-gee-analysis/          # GEE dataset discovery, DAG analysis, execution & sweeps
│   ├── geostars-validation/   # Ordered 8-step validation orchestrator & editorial HTML bundle
│   ├── geostars-litwebreview/ # Step 8: Literature & web triangulation skill (OpenAlex/arXiv/CrossRef + web)
│   └── geostars-benchmark/    # EOQA benchmarking skill (user-selected arm comparisons, R1-R7 scorecard)
├── mcp_servers/
│   ├── geostars-integrity/    # Step 1: Mermaid DAG structural integrity
│   ├── geostars-sanity/       # Step 2: EO scope, GEE STAC & live imagery availability
│   ├── geostars-compatibility/# Step 3: Scientific coherence rubric & evaluator (DAG + prose)
│   ├── geostars-formulas/     # Step 4: Spectral formulas, units & inline safe-AST arithmetic (DAG + prose)
│   ├── geostars-replication/  # Step 5: Independent GEE replication & REP-02..06 truth table
│   ├── geostars-factuality/   # Step 6: Static code scan & FAC-01/FAC-02 factuality
│   ├── geostars-sensitivity/  # Step 7: 4-axis DAG perturbations & bounds/CV statistics
│   ├── geostars-claims/       # Non-code: Claims/bounds (CLM), EO mission physics (PHY) & calibration (CAL)
│   ├── geostars-citations/    # Non-code: DOI/arXiv/URL verification (CIT) & entailment (ENT)
│   ├── geostars-grounding/    # Non-code: Agentic/API tool-trace audit (TLC) & GEE oracle (ORC)
│   ├── geostars-eve/          # Standalone ESA Earth Virtual Expert (EVE v1.9+) MCP server
│   └── geostars-benchmark-dataset/ # In-memory-cached EOQA dataset search, lookup & sampling MCP server
├── templates/                 # Copy-ready blueprints for new skills and MCP servers
├── src/geostars_core/         # Core Python package
├── tests/                     # Unit and integration tests
└── spec.md                    # Full reproducible specification and changelog
```

---

## Installing Skills & MCP Servers

`scripts/install.sh` requires only **Docker** and **Python 3.11+** on the host (no host virtual environment needed). Running it interactively asks which coding agent you want to install for (`antigravity`, `claude`, `codex`, `cursor`, `opencode`, or `generic`) and whether to install **global** (user-wide) or **project-local**, then checks your **Google Earth Engine** and **ESA EVE API** access (displaying active redacted credentials if verified, or offering step-by-step wizards to explain how to obtain credentials, prompt for each field one by one, and write `0600` global user credential files after explicit confirmation). Pass `--skip-gee-check` and/or `--skip-eve-check` for headless CI runs.

| Agent ID | Global Skills | Project-Local Skills | Global MCP Config | Project-Local MCP Config |
| :--- | :--- | :--- | :--- | :--- |
| `antigravity` | `~/.gemini/config/skills` | `<project>/.agents/skills` | `~/.gemini/config/mcp_config.json` | `stdout` JSON |
| `claude` | `~/.claude/skills` | `<project>/.claude/skills` | `~/.claude.json` | `<project>/.mcp.json` |
| `codex` | `~/.codex/skills` | `<project>/.agents/skills` | `~/.codex/config.toml` (TOML) | `<project>/.codex/config.toml` (TOML) |
| `cursor` | `~/.cursor/skills` | `<project>/.cursor/skills` | `~/.cursor/mcp.json` | `<project>/.cursor/mcp.json` |
| `opencode` | `~/.config/opencode/skills` | `<project>/.opencode/skills` | `~/.config/opencode/opencode.json` | `<project>/opencode.json` |
| `generic` | `~/.agents/skills` | `<project>/.agents/skills` | `stdout` JSON | `stdout` JSON |

```bash
# List discovered skills and MCP servers
./scripts/install.sh --list

# Interactive installation (prompts for coding agent and global vs. project-local scope)
./scripts/install.sh

# Preview actions without building Docker images or modifying files
./scripts/install.sh --dry-run

# Non-interactive shortcuts (still prompts for any omitted option)
./scripts/install.sh --agent antigravity --scope global
./scripts/install.sh --agent claude --scope local --project-dir /path/to/project
./scripts/install.sh --agent opencode --scope global
./scripts/install.sh --no-build --agent codex --scope global

# Install only skills or only MCP servers (or specific components)
./scripts/install.sh --kind skills --agent cursor --scope global
./scripts/install.sh --kind mcp --agent claude --scope local --project-dir /path/to/project
```

When installing MCP servers for targets without a local MCP config file (such as `generic` or project-local `antigravity`), the installer prints the standard `{"mcpServers": {...}}` JSON block to `stdout`.

---

## Example Prompts for Your Coding Agent

Once installed via `./scripts/install.sh`, you interact with the skills and local `geostars-*` MCP servers by asking your host coding agent (Antigravity, Claude Code, Codex, Cursor, OpenCode, etc.) in plain language. Every prompt below is **self-contained** and can be pasted directly into a fresh session.

### 1. `geostars-gee-analysis` — Google Earth Engine Analysis & Discovery

- **Dataset discovery & imagery availability**:
  > *"Find Sentinel-1 and Sentinel-2 datasets available in Google Earth Engine for mapping the October 2024 Valencia floods, inspect their bands and scale factors, and check if cloud-free optical imagery exists between October 25 and November 10, 2024."*
- **End-to-end GEE analysis with DAG, `<RESULT>` output & interactive map**:
  > *"Using `geostars-gee-analysis`, estimate the flooded area in km² around L'Albufera and the Turia basin (Valencia, Spain) following the October 29, 2024 flash flood using Sentinel-1 SAR backscatter change. Draft the Mermaid DAG, run the GEE script, export an interactive HTML map, and save the `QuestionRecord` in `./valencia_floods_2024/`."*
- **Parametric raster analysis & time series**:
  > *"Using `geostars-gee-analysis`, run a multi-period NDVI and NBR burn-severity analysis for the August 2024 Attica wildfire in Greece using Sentinel-2 SR imagery and report the burnt area in hectares."*
- **End-to-end parameter sensitivity sweep**:
  > *"Using `geostars-gee-analysis`, map the October 29, 2024 Valencia flood extent around L'Albufera with Sentinel-1 SAR backscatter change, then run a parameter sensitivity sweep varying the backscatter drop threshold from -1.5 dB to -3.5 dB and the speckle filter radius, and generate the sensitivity plot and Markdown report."*

### 2. `geostars-validation` — Full 8-Step EO Validation & Editorial Reports

- **Solve and validate an EO question end-to-end**:
  > *"Estimate the flooded area in km² around L'Albufera (Valencia, Spain) following the October 29, 2024 flash flood using Sentinel-1 SAR in Google Earth Engine, then run all 8 steps of `geostars-validation` and produce `index.html`, `validation_report.html`, and `question_report.html` in `./valencia_validation/`."*
- **Validate a specific EO claim and inline workflow against ground truth**:
  > *"Run `geostars-validation` on the candidate claim 'The August 2024 Attica wildfire in Greece burned 10,400 ha' with ground truth 10,000 ha (±15%) and workflow `COPERNICUS/S2_SR_HARMONIZED` (July vs. August 2024 -> cloud mask -> NBR -> dNBR > 0.1 -> burnt area in ha), producing the full editorial report bundle in `./attica_audit/`."*
- **Validate a non-code literature/web-search EO answer (no GEE code)**:
  > *"Run `geostars-validation` in `literature_synthesis` mode (with `--include-oracle` if EO-computable) on this literature-based answer about Mont Blanc glacier loss and its cited DOIs/URLs, auditing claims/bounds, bibliographic citations, claim-to-source entailment, arithmetic, external triangulation, and epistemic calibration in `./mont_blanc_lit_audit/`."*

### 3. `geostars-litwebreview` — Literature & Web Triangulation (Step 8 or Standalone)

- **Standalone literature & agency cross-check (EVE off by default)**:
  > *"Use `geostars-litwebreview` to cross-check the claim that the Mont Blanc massif lost 23% of its glacier area between 2000 and 2024 against peer-reviewed journals, arXiv preprints, Copernicus/ESA/WGMS reports, and news. Flag any sources that aren't directly comparable in spatial extent or time span (`LIT-01`) and save `litwebreview_report.md`."*
- **Explicitly opting in to include ESA EVE as an additional source**:
  > *"Use `geostars-litwebreview` with `geostars-eve` explicitly enabled (`--include-eve`) to cross-check the claim that the October 29, 2024 Valencia flash flood inundated ~145 km² around L'Albufera and the Turia basin, combining ESA EVE passages with OpenAlex, arXiv, CrossRef, and live web/agency reports."*

### 4. `geostars-benchmark` — Comparing Selected EOQA Arms

All built-in arms, illustrative comparison experiments, and `R1`–`R7` rubrics are documented in [benchmarks.md](benchmarks.md).

- **Parametric fine-tuning comparison (`eve_llm_instruct` vs. `eve_llm_fallback`, `eve_llm_jsc_large`, and `host_llm`)**:
  > *"Using `geostars-benchmark`, sample 10 balanced questions (5 `eve_jan2026` + 5 `websearch`) from `data/eoqa_benchmark.json` and compare `eve_llm_instruct` against `eve_llm_fallback`, `eve_llm_jsc_large`, and `host_llm`, score `R1`–`R7`, render `benchmark_report.html`, and report whether EO fine-tuning brings a clear advantage."*
- **RAG vs. open literature/web & parametric ablation (`eve_rag_instruct` vs. `geostars_litwebreview` and `eve_llm_instruct`)**:
  > *"Using `geostars-benchmark`, sample 10 balanced questions from `data/eoqa_benchmark.json`, run `check-index`, compare `eve_rag_instruct` against `geostars_litwebreview` and `eve_llm_instruct` with blinded `R1`–`R7` scoring, and generate `benchmark_report.html` showing in-index vs. out-of-index performance."*
- **Fine-tuning × RAG model-scale comparison (`eve_rag_instruct` vs. `eve_rag_jsc_large`, and `eve_rag_jsc_large` vs. `geostars_litwebreview`)**:
  > *"Using `geostars-benchmark`, sample 10 balanced questions from `data/eoqa_benchmark.json`, compare `eve_rag_instruct` vs. `eve_rag_jsc_large` and `eve_rag_jsc_large` vs. `geostars_litwebreview`, perform blinded `R1`–`R7` judging, and render `benchmark_report.html`."*
- **Hosted EO MCPs vs. live GEE & RAG (`eve_agentic` vs. `geostars_gee_analysis` and `eve_rag_instruct`)**:
  > *"Using `geostars-benchmark`, sample 5 wildfire and landslide questions from `data/eoqa_benchmark.json`, compare `eve_agentic` against `geostars_gee_analysis` and `eve_rag_instruct`, score `R1`–`R7` without penalizing numeric-only GEE outputs, and render `benchmark_report.html`."*
- **EVE vs. host GEE code generation (`eve_gee_codegen_rag` vs. `host_gee_codegen`)**:
  > *"Using `geostars-benchmark`, sample 5 wildfire and water questions from `data/eoqa_benchmark.json` and compare `eve_gee_codegen_rag` (or `eve_gee_codegen_instruct` and `eve_gee_codegen_jsc_large`) against `host_gee_codegen`, score `R1`–`R7` on the final executed scripts only, and render `benchmark_report.html`."*
- **Custom EO questions across selected arm pairs**:
  > *"Import these 3 custom EO questions into `geostars-benchmark` (reference-free mode): (1) 'What was the burnt area of the August 2024 Attica wildfire?', (2) 'How much glacier area did Mont Blanc lose from 2000 to 2024?', (3) 'What was the peak flooded area in Valencia on Oct 30, 2024?'. Compare `eve_rag_instruct` vs. `geostars_litwebreview` and `eve_agentic` vs. `geostars_gee_analysis`, perform blinded `R1`–`R7` judging, and generate `benchmark_report.html`."*
- **Longitudinal EVE version/snapshot comparison (`eobench compare`)**:
  > *"Using `geostars-benchmark`, sample a frozen 10-question split from `data/eoqa_benchmark.json`, capture two EVE snapshots (e.g., baseline vs. updated EVE version or custom model) on the same split, and run `eobench compare --run-a ... --run-b ... --arm-a eve_rag_instruct --arm-b eve_rag_instruct` to report paired `R1`–`R6` deltas, per-question regressions/wins, and the `R7` verdict."*

### 5. Local `geostars-*` MCP Servers (Direct Targeted Queries)

You can also ask the host agent to invoke individual MCP servers directly without running a full workflow:

- **`geostars-eve` (ESA Earth Virtual Expert)**:
  - *"Check EVE API health, my account token quota, available platform models, and public EO collections using `geostars-eve`."*
  - *"Use `retrieve_eve_passages` on `ESA EO Knowledge Base` and `Wiley AI Gateway` to find passages on Sentinel-1 C-band InSAR coherence decorrelation over vegetated landslides (without spending LLM generation tokens)."*
  - *"Ask `query_eve` how Sentinel-2 Level-2A surface reflectance scaling changed in processing baseline 04.00, and return its citations and trace ID."*
  - *"Compare `query_eve_llm` with `llm_type='eve_jsc'` vs. `llm_type='jsc_large'` on explaining SAR foreshortening vs. layover."*
  - *"List EVE's hosted MCP servers and run `query_eve_agentic` with `effis` and `gdacs` to summarize recent wildfire burnt-area records in Greece."*
- **`geostars-integrity` (Step 1 — DAG structure)**:
  - *"Check this Mermaid EO workflow DAG with `geostars-integrity` for cycles, orphan nodes, missing dataset roots, or type mismatches (`INT-01`–`INT-08`): `graph TD; A[COPERNICUS/S2_SR_HARMONIZED] --> B[Cloud Mask]; B --> C[Compute NDVI]; C --> D[Mean Area km2]; E[Orphan Node];`."*
- **`geostars-sanity` (Step 2 — EO scope, GEE STAC & live availability)**:
  - *"Verify with `geostars-sanity` that `COPERNICUS/S2_SR_HARMONIZED` (bands `B4`, `B8`, `B11`) and `COPERNICUS/S1_GRD` (bands `VV`, `VH`) exist in the official GEE STAC catalog and have live imagery over the Pyrenees (`[0.0, 42.3, 2.0, 43.0]`) between June 1 and September 30, 2024."*
- **`geostars-compatibility` (Step 3 — EO scientific coherence)**:
  - *"Audit the scientific coherence with `geostars-compatibility` of an Amazon deforestation workflow (2020–2024) that takes raw `COPERNICUS/S2_SR_HARMONIZED` bands directly into annual mean NDVI and thresholds NDVI < 0.4 without cloud masking or reflectance scaling."*
- **`geostars-formulas` (Step 4 — spectral indices, units & inline arithmetic)**:
  - *"Check with `geostars-formulas` whether `(B8 - B4) / (B8 + B4)` for Sentinel-2 NDVI, `(B3 - B8) / (B3 + B8)` for NDWI, and `LST * 0.02 - 273.15` for MODIS Kelvin-to-Celsius are valid, and verify the arithmetic that a glacier shrinking from 158.0 km² to 128.9 km² represents an 18.4% loss (`MTH-01`/`MTH-02`)."*
- **`geostars-replication` (Step 5 — independent GEE replication)**:
  - *"Use `geostars-replication` to independently test the candidate claim that mean Sentinel-2 SR NDVI over Yosemite National Park in July 2024 was 0.52 (tolerance ±15%) by writing and executing an independent GEE script and classifying the outcome on the `REP-02`–`REP-06` truth table."*
- **`geostars-factuality` (Step 6 — static GEE code scan & weak points)**:
  - *"Scan this GEE Python snippet with `geostars-factuality` for anti-patterns and `FAC-01`/`FAC-02` weak points: `col = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED').filterDate('2024-07-01', '2024-08-01'); img = col.first(); val = img.reduceRegion(ee.Reducer.mean(), roi, 10).getInfo()`."*
- **`geostars-sensitivity` (Step 7 — 4-axis perturbation & stability analysis)**:
  - *"Use `geostars-sensitivity` to generate temporal, spatial, threshold, and dataset-substitution perturbations for a Sentinel-2 `dNBR > 0.1` burnt-area workflow over the August 2024 Attica wildfire in Greece, run them in GEE, and evaluate bounds, CV, and convergence (`SEN-06`–`SEN-08`)."*

### 6. End-to-End Multi-Skill Workflow Example

> *"Answer this EO question from scratch: 'How much glacier area did the Mont Blanc massif lose between 2000 and 2024 using Landsat 5/7/8/9 NDSI?' First run `geostars-gee-analysis` (with a threshold sensitivity sweep and interactive map), then run the full 8-step `geostars-validation` pipeline (including `geostars-litwebreview`) to produce `index.html`, `validation_report.html`, and `question_report.html`, and finally benchmark that GEE answer against `eve_rag_instruct` and `eve_agentic` using `geostars-benchmark`."*

---

## Adding New Components

- **New Skill**: Copy `templates/skill/` into `skills/<skill-name>/` and follow [skills/README.md](skills/README.md).
- **New MCP Server**: Copy `templates/mcp_server/` into `mcp_servers/<server-name>/` and follow [mcp_servers/README.md](mcp_servers/README.md).

## Local Development

```bash
PYTHONPATH=src python3 -m pytest -v
ruff check src skills/geostars-gee-analysis/src skills/geostars-validation/src skills/geostars-litwebreview/src skills/geostars-benchmark/src mcp_servers tests
mypy --strict src
```

See [spec.md](spec.md) for the complete architecture, interface contracts, and version changelog.
