---
layout: default
title: Technical Specification
kicker: Architecture & Changelog
nav_id: spec
math: true
---

# `geostars_core` Technical Specification

## 1. Overview & Design Principles

`geostars_core` is a modular, coding-agent-agnostic Python framework providing:

1. **Abstract Geospatial Pipeline DAG Execution (`geostars_core.pipelines`)**: A synchronous, in-process directed acyclic graph (DAG) runner built to carry arbitrary in-memory backend objects (such as lazy Google Earth Engine `ee.Image` / `ee.FeatureCollection` handles) as well as optional materialized artifacts, with pluggable backend resource lifecycle management and observation hooks.
2. **Geospatial Answer Validation (`geostars_core.validation`)**: Extensible base contracts (`QuestionSpec`, `CandidateAnswer`, `AnswerValidator`, `ValidationRunner`, `ValidationReport`) paired with shared pipeline-level validation contracts (`Severity`, `ValidationFinding`, `ComponentResult`, `GroundTruth`, `ValidationPipelineResult`, canonical `XXX-NN` `CHECK_CATALOG`, lenient Mermaid DAG parser, and `<RESULT>` XML + regex numeric extractor) consumed by the 7 local `geostars-*` validation MCP servers, the Step 8 `geostars-litwebreview` skill, and the `geostars-validation` orchestrator skill.
3. **Reusable Local MCP Server Scaffolding (`geostars_core.mcp`)**: Thin, stderr-safe `MCPServer` / `FastMCP` factory and transport CLI helpers (supporting both `mcp` 2.x and 1.x) for building local `stdio` (and optional `streamable-http`) Model Context Protocol servers without shipping concrete domain servers in the base framework.
4. **`agentskills.io` Specification Support (`geostars_core.skills`)**: Zero-dependency parser and validator enforcing the open [Agent Skills](https://agentskills.io/) specification.
5. **Docker-Encapsulated Components & Universal Installer (`docker/`, `scripts/install.sh`, `geostars_core.installer`)**: Local Docker container encapsulation for every skill and MCP server, paired with a coding-agent-agnostic install script that builds container images locally and installs container-executing skill wrappers and standard MCP JSON configurations using only Docker and stock Python 3.11+ on the host.

### Architectural Invariants

- **No agent-specific files baked into the repo**: The repository itself contains no agent-specific config directories (no `.agents/`, `.claude/`, `.cursor/`, etc.) or plugin manifests. Instead, `scripts/install.sh` resolves target directories at install time by interactively prompting for the coding agent and scope (or accepting `--agent` / `--scope` / `--project-dir` shortcuts).
- **Containerized execution**: All skill commands and MCP server code execute inside locally built Docker containers derived from `geostars-core:base`. Installed skill directories contain only `agentskills.io` payloads (`SKILL.md`, `references/`, `assets/`) and auto-generated container-executing Bash wrappers in `scripts/`.
- **Stdlib-only host installer**: `geostars_core/__init__.py`, `geostars_core.core` (`errors`, `logging`, `registry`), `geostars_core.skills`, `geostars_core.installer`, and `geostars_core.reporting` depend strictly on the Python 3.11+ standard library so `scripts/install.sh` and report help helpers execute on any host without installing third-party Python packages.
- **MCP `stdio` framing safety**:
  - `geostars_core.core.logging.configure_stderr_logging()` routes all logs strictly to `sys.stderr` and removes `sys.stdout` stream handlers.
  - Containerized local MCP servers launch via `docker run -i --rm --init ...` and **never** pass `-t` (TTY allocation corrupts JSON-RPC framing).
- **Zero internal LLM SDK / API-key dependencies**: Containerized skills and MCP servers perform deterministic execution, data access, validation, and artifact generation only. All reasoning, DAG design, code generation, iterative error fixing, factuality auditing, and variable identification are delegated to the host coding agent (no `google-genai`, `GEMINI_API_KEY`, or `VERTEXAI_PROJECT` anywhere in the codebase or containers).
- **No forced serialization between DAG nodes**: `NodeOutput.values` holds arbitrary live Python objects in memory while `PipelineRunResult` remains cleanly JSON-serializable (`in_memory_outputs` is excluded from serialization).
- **Separated blueprints vs. active components**: Active skills live under `skills/` (`skills/geostars-gee-analysis/`, `skills/geostars-validation/`, `skills/geostars-litwebreview/`, `skills/geostars-benchmark/`), active local MCP servers live under `mcp_servers/` (the 7 `geostars-*` validation servers, `geostars-eve`, and `geostars-benchmark-dataset`), and copy-ready blueprints live separately under `templates/` (excluded from auto-discovery).

---

## 2. Repository Layout

```text
geostars_separated/
├── AGENTS.md                           # Workspace agent workflow rules
├── spec.md                             # This specification + Version & Change Log
├── pyproject.toml                      # hatchling build config, dependencies, pytest/ruff/mypy settings
├── README.md                           # Quickstart and developer overview
├── .gitignore
├── .dockerignore
├── docker/
│   ├── base.Dockerfile                 # Shared base Docker image (geostars-core:base)
│   └── base.Dockerfile.dockerignore    # Minimal BuildKit context (pyproject.toml, README.md, src/)
├── scripts/
│   └── install.sh                      # Executable universal host installer
├── skills/
│   ├── README.md                       # Convention for adding agentskills.io containerized skills
│   └── geostars-gee-analysis/          # Containerized Google Earth Engine analysis skill (ported from geemcp)
│       ├── SKILL.md
│       ├── container.toml
│       ├── Dockerfile
│       ├── assets/gee_script_template.py
│       ├── references/
│       │   ├── commands.md
│       │   ├── dag_and_workflows.md
│       │   ├── factuality_and_sensitivity.md
│       │   └── gee_code_contract.md
│       └── src/geostars_gee_analysis/
│           ├── __init__.py
│           ├── auth.py                 # Headless 3-level GEEBackendProvider
│           ├── constants.py            # Catalog/STAC URLs, SPECTRAL_INDICES, lazy ee.Reducer lookup
│           ├── models.py               # Pydantic v2 models for parametric GEE analyses
│           ├── catalogue.py            # Catalog list/info/STAC metadata/extract/availability
│           ├── nodes.py                # Composable lazy GEE PipelineNodes + download tiling helpers
│           ├── analysis_ops.py         # 7 parametric GEE analyses via SyncInProcessDAGRunner
│           ├── executor.py             # AST script checker, gee_main() runner, <RESULT> parsing, Map HTML export (+ `(?)` hover help overlay)
│           ├── sensitivity.py          # distribute_points, AST/kwarg sweep, Matplotlib plot & Markdown report (+ `[(?)](# "...")` hover explanations)
│           ├── dag.py                  # Mermaid DAG validation + optional STAC dataset verification
│           ├── records.py              # QuestionRecord JSON persistence
│           └── cli.py                  # Unified `gee` CLI entrypoint
│   └── geostars-validation/            # Containerized multi-mode EO validation orchestrator + editorial HTML bundle
│       ├── SKILL.md                    # Multi-mode (gee_pipeline, literature_synthesis, conceptual_eo, tool_trace, auto, --include-oracle) orchestration + brief & index protocol
│       ├── container.toml              # kind = "skill", network = "none", [commands].valreport
│       ├── Dockerfile                  # Thin layer over geostars-core:base
│       ├── references/
│       │   ├── workflow_steps.md       # Per-step MCP + Step 8 skill reference & geostars-gee-analysis handoff
│       │   ├── non_code_modes.md       # Non-code validation mode profiles, step tables, MCP tools & CLM/CIT/ENT/PHY/CAL/TLC/ORC codes
│       │   ├── report_cli.md           # `./scripts/valreport` CLI reference (`--mode`, `--include-oracle`, `--tool-trace-file`, `--sources-file`)
│       │   └── question_brief_schema.md# Optional `question_brief.json` schema for editorial question reports
│       └── src/geostars_validation/
│           ├── __init__.py
│           ├── state.py                # LiveValidationState (+ mode, mode_reason, include_oracle, step_order, tool_trace, sources_input, question_report_href, index_href, index_root_rel), host-UID atomic 0o644 persistence, QuestionRecord loader
│           ├── renderer.py             # Live-refreshing XSS-safe validation dashboard renderer (unified warm editorial theme + universal `(?)` hover popovers + mode banner + non-code & Step 8 panels)
│           ├── question_models.py      # Pydantic v2 QuestionBrief, KPI/Chart/Table/Caveat/Artifact schemas (+ optional `explanation` overrides) & loaders
│           ├── question_renderer.py    # Editorial scientific question-report HTML renderer (Chart.js v4 + zoomable Mermaid v11 + universal `(?)` hover popovers + mode-aware scorecard + Step 8 summary card)
│           ├── index_renderer.py       # Recursive output-folder asset scanner & editorial `index.html` catalog renderer (+ universal `(?)` hover popovers)
│           └── cli.py                  # `valreport` CLI (`init`, `start-step`, `finish-step`, `skip-step`, `record-correction`, `finalize`, `build-question-report`, `build-index`, `render`)
│   └── geostars-litwebreview/          # Containerized Step 8 literature & web triangulation skill
│       ├── SKILL.md                    # Standalone & Step 8 literature/web triangulation protocol
│       ├── container.toml              # kind = "skill", network = "bridge", [commands].litreview
│       ├── Dockerfile                  # Thin layer over geostars-core:base + requests>=2.31
│       ├── references/
│       │   ├── search_sources.md       # Keyless scholarly APIs + web search categories & authority tiers
│       │   └── evidence_schema.md      # `litwebreview_evidence.json` contract for `./scripts/litreview evaluate`
│       └── src/geostars_litwebreview/
│           ├── __init__.py
│           ├── models.py               # Pydantic v2 SourceType, AuthorityTier, ComparabilityLevel, MismatchDimension, ExternalSource, MetricComparison, TriangulationNote, ContradictionItem, LitWebReviewInput
│           ├── search_clients.py       # Keyless OpenAlex, arXiv Atom XML & CrossRef API clients, DOI normalization, authority classifier & deduplicator
│           ├── evaluator.py            # `prepare_review_context`, comparability-aware `evaluate_litwebreview` (`LIT-00..07`), Markdown report renderer (+ `[(?)](# "...")` hover explanations)
│           └── cli.py                  # `litreview` CLI (`prepare`, `search`, `evaluate`) with host-UID atomic 0o644 writes
│   └── geostars-benchmark/             # Containerized EOQA benchmarking skill (user-selected arm comparisons & R1-R7 scorecard)
│       ├── SKILL.md                    # Mandatory prompt/MCP/timing/trace/arms rules, built-in arms, R1-R7 scorecard & workflow
│       ├── container.toml              # kind = "skill", network = "bridge", EVE_API_KEY + EOBENCH_TIMING_LOG/EOBENCH_TRACE_LOG + ~/.config/eve:ro, [commands].eobench
│       ├── Dockerfile                  # Thin layer over geostars-core:base + httpx>=0.27
│       ├── references/
│       │   ├── rubric_r1_r7.md         # Anchored 0-5 R1-R6 descriptors, R4 outcome taxonomy, R7 verdict & blind rubric judging schema
│       │   └── arms_and_ingestion.md   # Built-in EVE/peer arms, illustrative experiments, GEE codegen prompt & native skill ingestion formats
│       └── src/geostars_benchmark/
│           ├── __init__.py
│           ├── io_utils.py             # Host-UID-aligned atomic 0o644 JSON/JSONL & timings.jsonl persistence
│           ├── tracing.py              # Secret redaction, <think>/payload thinking extraction, traces.jsonl discovery, BenchmarkTrace builder & writer
│           ├── arms.py                 # 15 built-in arm presets, custom `--arms-file` resolver, GEE codegen prompt template
│           ├── eve_runner.py           # Async EVE v1.9+ runner with exponential-backoff retries, full SSE thinking/trace/event capture, SystemSnapshot (+ duration_s), check-index, resumable JSONL, token cap, final script extractor
│           ├── ingestors.py            # Native ingestors for geostars-gee-analysis, geostars-litwebreview, geostars-validation, and generic JSONL (+ duration_s, thinking/retries/traces) + host task exporter
│           ├── scoring.py              # Modality-fair deterministic R1-R6 signals, blind rubric packets/unblinding, StageTiming merger, all-pairs symmetric arm_a/arm_b ArmComparison R7 scorer
│           ├── report_renderer.py      # Warm cartographic editorial `benchmark_report.html` (with 2D Arm Decision Matrix (R7) & universal `(?)` hover popovers) + adjacent `benchmark_report_trace.json` + `index.html` + CSV + Markdown/LaTeX (+ Generation Prompt, Execution Timing Breakdown & Trace/Errors panel)
│           └── cli.py                  # Unified `eobench` CLI (`dataset`, `run-eve`, `export-tasks`, `ingest-arm`, `judge-prepare`, `log-timing`, `log-trace`, `export-trace`, `score`, `compare`, `report`)
├── mcp_servers/
│   ├── README.md                       # Convention for adding local containerized MCP servers
│   ├── geostars-integrity/             # Step 1: Structural Mermaid DAG integrity & repair prompt
│   ├── geostars-sanity/                # Step 2: SAN-01 EO scope, GEE STAC catalog/bands & live availability
│   ├── geostars-compatibility/         # Step 3: 4-criterion EO scientific coherence rubric & evaluator (DAG + prose)
│   ├── geostars-formulas/              # Step 4 (+ inline arithmetic): Spectral indices, units, safe-AST arithmetic & mean/outlier check (DAG + prose)
│   ├── geostars-replication/           # Step 5: Independent GEE replication brief, tolerance matcher & REP-02..06 truth table
│   ├── geostars-factuality/            # Step 6: Static AST/regex risk scan & FAC-01/FAC-02 factuality evaluator
│   ├── geostars-sensitivity/           # Step 7: 4-axis DAG perturbation generator & bounds/CV/convergence evaluator
│   ├── geostars-claims/                # Non-code: Claims/bounds (CLM-00..04), offline EO mission physics (PHY-00..04) & epistemic calibration (CAL-00..04) (`network = "none"`)
│   ├── geostars-citations/             # Non-code: DOI/arXiv/URL verification (CIT-00..04) & claim-to-source entailment (ENT-00..04) (`network = "bridge"`)
│   ├── geostars-grounding/             # Non-code: Agentic/API tool-trace audit (TLC-00..04) & independent GEE oracle cross-check (ORC-00..03) (`network = "none"`)
│   ├── geostars-eve/                   # Standalone ESA Earth Virtual Expert (EVE v1.9+) MCP server (zero GEE references)
│   └── geostars-benchmark-dataset/     # In-memory-cached EOQA dataset lookup, search, token-budget & multi-criteria sampling MCP server (`network = "none"`)
├── templates/
│   ├── skill/                          # Copy-ready blueprint for a containerized skill
│   │   ├── SKILL.md
│   │   ├── container.toml
│   │   ├── Dockerfile
│   │   ├── references/.gitkeep
│   │   └── src/entrypoint.py
│   └── mcp_server/                     # Copy-ready blueprint for a containerized local MCP server
│       ├── container.toml
│       ├── Dockerfile
│       ├── server.py
│       └── README.md
├── src/
│   └── geostars_core/
│       ├── __init__.py                 # __version__ only (stdlib-safe)
│       ├── py.typed                    # PEP 561 marker
│       ├── reporting.py                # Stdlib-only WCAG 1.4.13 `(?)` hover/focus/tap popover & Markdown/HTML help-overlay primitives
│       ├── core/
│       │   ├── __init__.py             # Stdlib-safe re-exports
│       │   ├── errors.py               # Exception hierarchy (stdlib-only)
│       │   ├── logging.py              # Stderr-only logging helper (stdlib-only)
│       │   ├── registry.py             # Generic ComponentRegistry[T] (stdlib-only)
│       │   └── types.py                # ExecutionStatus, ArtifactRef (Pydantic)
│       ├── pipelines/
│       │   ├── __init__.py
│       │   ├── node.py                 # InputBinding, NodeOutput, PipelineNode, FunctionNode
│       │   ├── spec.py                 # NodeSpec, PipelineSpec (YAML/JSON/Python)
│       │   ├── context.py              # BackendProvider Protocol, ExecutionContext
│       │   ├── hooks.py                # ExecutionHook Protocol, BaseExecutionHook
│       │   ├── results.py              # NodeExecutionRecord, PipelineValidationResult, PipelineRunResult
│       │   ├── runner.py               # NodeRegistry, PipelineRunner, SyncInProcessDAGRunner
│       │   ├── structured_output.py    # StructuredResultItem, parse_result_xml, format_result_xml
│       │   └── mermaid.py              # MermaidNode/Edge/DAG, parse_mermaid_dag, validate_mermaid_dag
│       ├── validation/
│       │   ├── __init__.py
│       │   ├── models.py               # ValidationStatus (+ .rank), QuestionSpec, CandidateAnswer, ValidationCheckResult, ValidationReport
│       │   ├── base.py                 # AnswerValidator, ReportAggregator, DefaultReportAggregator
│       │   ├── runner.py               # ValidatorRegistry, ValidationRunner, CompositeValidationRunner
│       │   ├── eo_missions.py          # Curated offline 18-mission EO sensor/timeframe catalog (`EO_MISSION_CATALOG`, `EO_PHYSICAL_BOUNDS`, `list_eo_missions`)
│       │   ├── check_catalog.py        # Canonical XXX-NN check-ID catalog (CHECK_CATALOG covering INT/SAN/CMP/FRM/MTH/REP/FAC/SEN/LIT/CLM/CIT/ENT/PHY/CAL/TLC/ORC, CheckSpec, resolve_check_id, list_checks)
│       │   ├── pipeline_models.py      # VALIDATION_STEP_ORDER, ValidationMode, VALIDATION_MODE_STEPS, ALL_VALIDATION_STEPS, resolve_mode_steps, infer_validation_mode, Severity, ValidationFinding (+ check_id), ComponentResult, GroundTruth, CorrectionEvent, ValidationPipelineResult (+ mode)
│       │   ├── graph.py                # Lenient ValidationMermaidGraph parser (retains cycles/orphans) & extract_mermaid_block
│       │   └── extraction.py           # ExtractedNumber, extract_numeric_results (<RESULT> XML priority + regex), relative_within_tolerance
│       ├── benchmark/
│       │   ├── __init__.py
│       │   ├── models.py               # Pydantic v2 ArmModality, OutcomeCategory, FailureAttribution, WorthwhileVerdict, BenchmarkQuestion, SplitManifest (+ generation_prompt, sampling_duration_s), ArmConfig, SystemSnapshot (+ duration_s), ExtractedClaim, FinalCodeArtifact, ArmResponse (+ thinking, provider_trace, retry_count, attempts), RubricScores, PairedMetricDelta, StratumComparison, ArmComparison (symmetric arm_a/arm_b), StageTiming (+ infer_timing_component), BenchmarkSummary (+ generation_prompt, stage_timings, arm_comparisons), TraceEventType, TraceEvent, TraceStats, BenchmarkTrace
│       │   ├── dataset.py              # Flat question/answer loader for `eoqa_benchmark.json`, custom JSON/YAML/CSV/inline loader, composable `filter_questions` & `search_benchmark_questions`, multi-strategy/quota `create_stratified_split` & per-arm token estimator
│       │   ├── numeric.py              # Multi-result & numeric-only unit-aware claim extractor (`<RESULT>` XML + prose with `±`, `~`, ranges, EO unit conversion, calendar-year filtering) & scope-matched set scorer
│       │   └── statistics.py           # Pure-Python paired bootstrap 95% CIs, exact/asymptotic McNemar, Wilcoxon signed-rank, Bradley-Terry Elo, deterministic R7 verdict classifier & `invert_arm_comparison()`
│       ├── mcp/
│       │   ├── __init__.py
│       │   ├── config.py               # MCPTransport, MCPServerConfig
│       │   └── factory.py              # MCPServerLike Protocol, create_mcp_server, parse_mcp_args, run_mcp_server, format_tool_error
│       ├── skills/
│       │   ├── __init__.py
│       │   ├── spec.py                 # SkillFrontmatter, SkillDefinition, validate_frontmatter_dict
│       │   └── loader.py               # parse_skill_md, validate_skill_dir, discover_skills (+ stdlib YAML fallback)
│       └── installer/
│           ├── __init__.py
│           ├── __main__.py             # Enables `python3 -m geostars_core.installer`
│           ├── agents.py               # Coding-agent target presets & interactive prompter
│           ├── manifest.py             # ComponentKind, MountSpec, ContainerManifest, load_container_manifest, discover_components
│           ├── docker.py               # build_base_image_cmd, build_component_image_cmd, build_mcp_docker_args, run_docker_command
│           ├── gee_setup.py            # Stdlib-only GEE credential discovery, live container probe, redacted display & interactive setup wizard
│           ├── eve_setup.py            # Stdlib-only ESA EVE API credential discovery, live /users/me probe, redacted display & setup wizard
│           ├── wrappers.py             # render_skill_command_wrapper
│           └── cli.py                  # install_skill, merge_mcp_config, merge_mcp_toml_config, filter_components, main
└── tests/
    ├── conftest.py
    ├── unit/
    │   ├── test_registry.py
    │   ├── test_pipeline_dag.py
    │   ├── test_pipeline_runner.py
    │   ├── test_structured_output.py
    │   ├── test_mermaid_dag.py
    │   ├── test_validation_contracts.py
    │   ├── test_mcp_factory.py
    │   ├── test_skills_spec.py
    │   ├── test_installer.py
    │   ├── test_gee_installer_setup.py
    │   ├── test_eve_mcp_server.py
    │   ├── test_geostars_gee_analysis_skill.py
    │   ├── test_validation_pipeline_models.py
    │   ├── test_validation_mcp_servers.py
    │   ├── test_validation_non_code_modes.py
    │   ├── test_geostars_validation_skill.py
    │   ├── test_geostars_litwebreview_skill.py
    │   ├── test_benchmark_core.py
    │   ├── test_benchmark_dataset_mcp_server.py
    │   ├── test_geostars_benchmark_skill.py
    │   └── test_reporting_tooltips.py
    └── integration/
        └── test_install_flow.py
```

---

## 3. Packaging & Dependencies (`pyproject.toml`)

- **Distribution / package name**: `geostars_core` (`src/` layout, `hatchling>=1.25`).
- **Python compatibility**: `>=3.11`.
- **Core dependencies**:
  - `pydantic>=2.7,<3`
  - `pyyaml>=6.0`
  - `mcp>=1.2`
- **Optional `[dev]` dependencies**: `pytest>=8.0`, `pytest-asyncio>=0.24`, `ruff>=0.6`, `mypy>=1.11`, `types-PyYAML>=6.0`.
- **Console script**: `geostars-install = "geostars_core.installer.cli:main"`.
- **Static checks configuration**:
  - `ruff`: line-length `100`, target `py311`, rules `["E", "F", "I", "UP", "B", "SIM", "RUF"]`.
  - `mypy`: `python_version = "3.11"`, `strict = true`, `packages = ["geostars_core"]`.
  - `pytest`: `testpaths = ["tests"]`, `asyncio_mode = "auto"`.

---

## 4. Core Subsystem (`geostars_core.core`)

### 4.1 Exception Hierarchy (`errors.py`)

```text
GeoStarsError
├── RegistryError
├── PipelineError
│   ├── PipelineSpecError
│   │   └── CycleDetectedError(cycle: tuple[str, ...])
│   └── NodeExecutionError(node_id: str, node_type: str, original_error: Exception | None)
├── ValidationConfigError
├── SkillSpecError(errors: tuple[str, ...])
└── ContainerError
```

### 4.2 Stderr Logging (`logging.py`)

`configure_stderr_logging(level=logging.INFO, *, logger_name=None, fmt=..., replace_handlers=True) -> logging.Logger` attaches a `logging.StreamHandler(sys.stderr)` and strips `sys.stdout` handlers to guarantee JSON-RPC stdio integrity.

### 4.3 Generic Registry (`registry.py`)

`ComponentRegistry[T]` provides `register(name, component, *, overwrite=False)`, `decorator(name, *, overwrite=False)`, `get(name)`, `unregister(name)`, `names()`, `items()`, `copy()`, `__contains__`, `__len__`, and `__iter__`. Names are trimmed, required non-empty, and iterated in deterministic sorted order.

### 4.4 Shared Types (`types.py`)

- `ExecutionStatus(StrEnum)`: `pending`, `running`, `succeeded`, `failed`, `skipped`, `dry_run`.
- `ArtifactRef(BaseModel, frozen=True)`: `artifact_id: str`, `uri: str`, `media_type: str | None`, `metadata: dict[str, Any]`.

### 4.5 Shared Report Hover-Help Primitives (`reporting.py`)

Stdlib-only (`from __future__ import annotations`, `html`, `re`) contextual help system shared across all four bundled skills (`geostars-gee-analysis`, `geostars-validation`, `geostars-litwebreview`, `geostars-benchmark`):

- **`render_help_link(explanation, *, title="", label="What does this mean?", as_span=False, extra_class="") -> str`**: Emits `<a href="#gs-help" class="gs-help" data-help="..." data-help-title="..." aria-label="...">(?)</a>` by default, or `<span role="button" tabindex="0" class="gs-help" ...>(?)</span>` when `as_span=True` inside outer interactive `<a>` or `<button>` containers (preventing invalid nested HTML interactive elements). Returns `""` when `explanation` is blank.
- **`HELP_POPOVER_CSS`, `HELP_POPOVER_HTML`, `HELP_POPOVER_JS`, `HELP_POPOVER_BUNDLE`**: Offline, zero-CDN top-layer popover (`<div id="gs-help-popover" class="gs-help-popover" popover="manual" role="tooltip" hidden>`) compliant with **WCAG 1.4.13 (Content on Hover or Focus)**:
  - **Hoverable & persistent**: 150 ms pointer-leave grace timer keeps the popover open while moving the cursor onto the tooltip body for reading or text selection.
  - **Viewport-clamped positioning**: Computes `getBoundingClientRect()` coordinates on `position: fixed`, auto-flipping above or below the `(?)` trigger and clamping horizontally inside `[12px, window.innerWidth - 12px]`.
  - **Keyboard & touch accessible**: Opens on `focusin`, dismisses via `Escape` without moving focus, and pins/unpins on click/tap (`preventDefault()` + `stopPropagation()` so parent links or `<summary>` elements do not fire). Falls back gracefully when `showPopover()` is unavailable.
- **`render_md_help_link(explanation, *, title="") -> str`**: Emits `[(?)](# "<escaped title>: <escaped explanation>")` for Markdown reports (`sensitivity_report.md`, `litwebreview_report.md`, `summary_tables.md`).
- **`inject_html_help_overlay(raw_html, *, title=..., explanation=...) -> str`**: Injects `HELP_POPOVER_CSS`, a floating `.gs-map-help-badge` `(?)` overlay, and `HELP_POPOVER_HTML` + `HELP_POPOVER_JS` into standalone third-party HTML documents such as `geemap.Map.to_html()` exports.

---

## 5. Geospatial Pipeline DAG Subsystem (`geostars_core.pipelines`)

### 5.1 Node Contracts (`node.py`)

- `InputBinding(BaseModel, frozen=True)`: `node_id: str`, `output_key: str = "default"`, `required: bool = True`. Supports shorthand parsing via `InputBinding.from_ref("<node_id>" | "<node_id>.<output_key>")`.
- `NodeOutput` (`@dataclass`):
  - `values: dict[str, Any]` — arbitrary in-memory Python objects (e.g., lazy GEE expressions, DataFrames, scalars).
  - `artifacts: dict[str, ArtifactRef]` — optional materialized outputs.
  - `metadata: dict[str, Any]` — serializable node metadata.
- `PipelineNode(ABC)`:
  - Class attributes: `node_type: ClassVar[str]`, `description: ClassVar[str]`, `params_model: ClassVar[type[BaseModel] | None] = None`.
  - Methods: `validate_params(params)` (validates against `params_model` if defined, raising `PipelineSpecError`), `validate_inputs(inputs)` (optional override), abstract `execute(context, inputs, params) -> NodeOutput`.
- `FunctionNode(PipelineNode)`: lightweight adapter wrapping `(context, inputs, params) -> NodeOutput | Any`.

### 5.2 Declarative Specs (`spec.py`)

- `NodeSpec(BaseModel)`: `id`, `node_type`, `params`, `inputs: dict[str, InputBinding]` (coerces `"node"` / `"node.key"` strings automatically), `depends_on: list[str]`, `description`. `all_dependencies` returns a deterministic deduplicated tuple of `depends_on` plus all `inputs` upstream `node_id`s.
- `PipelineSpec(BaseModel)`: `name`, `version`, `description`, `params`, `nodes: list[NodeSpec]`, `metadata`. Loadable via `from_yaml()`, `from_json()`, and `from_file()`.

### 5.3 Execution Context & Backend Lifecycle (`context.py`)

- `BackendProvider(Protocol)`: `setup(context) -> None` and `teardown(context) -> None`. Intended for session initialization/cleanup such as `ee.Initialize(project=...)` for Google Earth Engine.
- `ExecutionContext` (`@dataclass`): holds `pipeline_name`, `run_id`, merged `params`, optional `workdir`, `resources` (`set_resource` / `get_resource` / `has_resource`), in-memory `outputs`, `artifacts` (indexed as `"{node_id}.{artifact_key}"`), and `metadata`.

### 5.4 Lifecycle Hooks & Results (`hooks.py`, `results.py`)

- `ExecutionHook(Protocol)` / `BaseExecutionHook`: `on_pipeline_start`, `on_node_start`, `on_node_end`, `on_node_error`, `on_pipeline_end`.
- `PipelineValidationResult`: `valid`, `execution_order`, `errors`.
- `NodeExecutionRecord`: per-node status, timestamps, duration, `output_keys`, `artifacts`, `metadata`, `error`.
- `PipelineRunResult`: JSON-serializable summary (`run_id`, `pipeline_name`, `status`, `dry_run`, `execution_order`, timing, `node_records`, `artifacts`, `error`, `metadata`) plus non-serialized `in_memory_outputs` accessed via `result.get_value(node_id, output_key="default")`.

### 5.5 Runner Semantics (`runner.py`)

- `PipelineRunner(ABC)`: abstract `validate(spec, *, nodes=None)` and `run(spec, *, context=None, runtime_params=None, nodes=None, dry_run=False, raise_on_error=True)`.
- `SyncInProcessDAGRunner(PipelineRunner)`:
  - Node resolution priority: `nodes[node_spec.id]` -> `nodes[node_spec.node_type]` -> `registry.get(node_spec.node_type)`.
  - Static validation checks duplicate IDs, self-dependencies, missing dependencies, unknown node types, parameter schemas, and DAG acyclicity.
  - Topological sort uses Kahn's algorithm with a min-heap keyed by declaration index for deterministic ordering among ready nodes; cycles raise `CycleDetectedError(cycle)` with the exact closed cycle path.
  - `dry_run=True` records `ExecutionStatus.DRY_RUN` for every node without invoking backend setup or node execution.
  - Backend providers are initialized in order before execution and torn down in reverse order in a `finally` block (tearing down only backends whose `setup()` succeeded).
  - On node failure: marks failing node `FAILED`, marks all unexecuted downstream nodes `SKIPPED`, invokes `on_node_error` and `on_pipeline_end`, and either raises `NodeExecutionError` (`raise_on_error=True`) or returns the failed `PipelineRunResult` (`raise_on_error=False`).

### 5.6 Standardized XML Output Contracts (`structured_output.py`)

- `StructuredResultItem(BaseModel, frozen=True)`: `variable_name: str`, `value: float | str`, `units: str = ""`, `raw_value: str = ""`.
- `parse_result_xml(text: str) -> list[StructuredResultItem]`: extracts all `<RESULT>` blocks containing `<VARIABLE_NAME>`, `<VALUE>`, and optional `<UNITS>`. Finite numeric strings are coerced to `float`; non-finite (`nan`/`inf`) and non-numeric strings remain strings to preserve strict JSON compatibility.
- `format_result_xml(items) -> str` and `extract_xml_tag(text, tag) -> str`.

### 5.7 Mermaid DAG Parsing & Validation (`mermaid.py`)

- `MermaidNode`, `MermaidEdge`, `MermaidDAG` (`direction`, `nodes`, `edges`, `topological_order`, `referenced_datasets`), `MermaidValidationResult` (`valid`, `errors`, `warnings`, `dag`).
- `validate_mermaid_dag(text, *, check_abstract=False)` and `parse_mermaid_dag(text)`:
  - Strips optional `<GRAPH>...</GRAPH>` or Markdown ```` ```mermaid ```` fences.
  - Validates `graph`/`flowchart` direction header (`TD|TB|LR|RL|BT`), parses node shapes, chained edges, `&` fan-in/out, and labeled arrows (`-->|label|`, `-- label -->`, `-.->`, `==>`).
  - Enforces acyclicity via Kahn's topological sort with explicit cycle path reporting.
  - Extracts referenced GEE-style dataset IDs from node labels and, when `check_abstract=True`, warns if Python/GEE API syntax (`ee.*`, `reduceRegion`, `def gee_main`) leaks into abstract EO node labels.

---

## 6. Validation Subsystem (`geostars_core.validation`)

Provides both minimal abstract base contracts and shared Pydantic v2 pipeline models used across the 7 validation MCP servers, the Step 8 `geostars-litwebreview` skill, and the `geostars-validation` orchestrator skill:

- **Abstract Base Contracts (`models.py`, `base.py`, `runner.py`)**:
  - `ValidationStatus(StrEnum)`: `pass`, `fail`, `warn`, `error`, `skip`, with `.rank` (`PASS=0 < SKIP=1 < WARN=2 < FAIL=3 < ERROR=4`).
  - `QuestionSpec(BaseModel)` & `CandidateAnswer(BaseModel)`: configured with `ConfigDict(extra="allow")` and `payload: Any` + `metadata: dict[str, Any]`.
  - `ValidationCheckResult(BaseModel)`, `ValidationReport(BaseModel)`, `AnswerValidator(ABC)`, `ReportAggregator(Protocol)`, `DefaultReportAggregator(*, fail_on_warn=False)`, `ValidationRunner(ABC)`, `CompositeValidationRunner`, `ValidatorRegistry`.
- **Canonical Check-ID Catalog (`check_catalog.py`)**:
  - `CheckSpec(BaseModel, frozen=True)` (`check_id`, `component`, `check_name`, `description`), `CHECK_CATALOG: dict[str, CheckSpec]`, `CHECK_ID_PATTERN` (`^[A-Z]{3}-\d{2}$`), `COMPONENT_PREFIXES`, `resolve_check_id()`, `get_check_spec()`, and `list_checks()`.
  - Reserves `<PREFIX>-00` for component-level skips (`INT-00`, `SAN-00`, `CMP-00`, `FRM-00`, `REP-00`, `FAC-00`, `SEN-00`, `LIT-00`) and defines unique canonical codes for every check across all 8 validation steps (`INT-01..08`, `SAN-01..05`, `CMP-01..05`, `FRM-01..04`, `MTH-01..02`, `REP-01..10`, `FAC-01..03`, `SEN-01..10`, `LIT-01..07`), preserving `INT-07`, `SAN-01`, `REP-02..06`, and `FAC-01..02` from `rramosp/xx`.
- **Shared Pipeline Models (`pipeline_models.py`)**:
  - `VALIDATION_STEP_ORDER`: `("integrity", "sanity", "compatibility", "formulas", "replication", "factuality", "sensitivity", "litwebreview")`.
  - `Severity(StrEnum)`: `info`, `warning`, `critical`.
  - `ValidationFinding(BaseModel)`: `component`, `check_id` (auto-resolved via `resolve_check_id` when omitted; preserves explicit overrides such as `REP-02..06`), `check_name`, `status`, `severity`, `message`, `details`.
  - `ComponentResult(BaseModel)`: `component`, `status`, `findings`, `corrections`, `metadata`, with `from_findings()` (any `CRITICAL`/`FAIL` -> `FAIL`; else any `WARNING`/`WARN` -> `WARN`; else `SKIP` if all skipped; else `PASS`) and `skip()` constructors.
  - `GroundTruthStep`, `GroundTruth`, `CorrectionEvent`, `ValidationPipelineResult` (`to_pipeline_dict()`, `build_summary()`), and `aggregate_component_status()`.
- **Lenient Validation Mermaid Parser (`graph.py`)**:
  - `ValidationMermaidNode` (`node_type: "dataset" | "operation" | "result"`), `ValidationMermaidEdge`, `ValidationMermaidGraph` (`dataset_nodes()`, `root_nodes()`, `leaf_nodes()`, `orphan_nodes()`, `referenced_datasets()`).
  - `extract_mermaid_block(text)` and `parse_validation_mermaid(raw)` intentionally retain cycles and disconnected components so `geostars-integrity` can diagnose broken graphs without failing on parse.
- **Numerical Extraction (`extraction.py`)**:
  - `extract_numeric_results(text)` prioritizes structured `<RESULT>` XML blocks (`geostars_core.pipelines.parse_result_xml`) before falling back to regex extraction with EO unit suffixes; `relative_within_tolerance(actual, expected, tolerance)` handles zero-expected and non-finite guards cleanly.

---

## 7. Local MCP Server Scaffolding (`geostars_core.mcp`)

Supports both `mcp` 2.x (`mcp.server.mcpserver.MCPServer`) and `mcp` 1.x (`mcp.server.fastmcp.FastMCP`) transparently:

- `MCPTransport(StrEnum)`: `stdio` (default), `streamable-http`.
- `MCPServerConfig(BaseModel, frozen=True)`: `name`, `instructions`, `transport`, `host`, `port`, `log_level`.
- `MCPServerLike(Protocol)`: typed structural protocol providing strict-mypy `@server.tool()` / `@server.resource()` / `@server.prompt()` decorator typing across both `mcp` 1.x and 2.x.
- `create_mcp_server(config) -> MCPServerLike`: configures stderr-only logging and returns a configured `MCPServer` (2.x) or `FastMCP` (1.x) instance.
- `parse_mcp_args(argv=None, *, default_config=None) -> MCPServerConfig`: standard CLI parser (`--transport`, `--host`, `--port`, `--log-level`).
- `run_mcp_server(server, *, config=None, argv=None)`: updates settings, enforces stderr logging, and invokes `server.run(transport=...)` (passing `host`/`port` via kwargs on `mcp` 2.x or `server.settings` on `mcp` 1.x).
- `format_tool_error(exc, *, code=None) -> dict[str, Any]`: returns `{"ok": False, "error": {"code": ..., "message": ...}}`.

---

## 8. Agent Skills Support (`geostars_core.skills`)

Strictly validates directories against [agentskills.io](https://agentskills.io/) using stdlib-only code:

- `SKILL.md` must exist and start with a `---`-delimited YAML frontmatter block.
- Validated frontmatter fields:
  - `name` (required): 1–64 chars, matches `^[a-z0-9]+(?:-[a-z0-9]+)*$`, and must equal the parent directory name.
  - `description` (required): non-empty string, max 1024 chars.
  - `license` (optional): non-empty string.
  - `compatibility` (optional): non-empty string, max 500 chars.
  - `metadata` (optional): `dict[str, str]`.
  - `allowed-tools` (optional): space-delimited string parsed into `tuple[str, ...]`.
  - Unknown top-level keys are rejected when `strict_keys=True` (default).
- Uses `yaml.safe_load` when PyYAML is available and transparently falls back to `_parse_simple_yaml_stdlib()` (supporting scalars, quotes, comments, folded/literal blocks, and one-level nested mappings) when running on a host without third-party packages.

---

## 9. Docker Encapsulation & Universal Installer

### 9.1 Base Image (`docker/base.Dockerfile`)

Builds `geostars-core:base` from `python:${PYTHON_VERSION}-slim` (default `3.12`), installing `geostars_core` from the repository root (`pyproject.toml`, `README.md`, `src/`) and creating world-writable (`chmod 1777`) non-root home directories `/home/geostars`, `/home/geostars/.config`, and `/home/geostars/.cache` for host-UID container execution. `docker/base.Dockerfile.dockerignore` restricts BuildKit context to `pyproject.toml`, `README.md`, and `src/`, while root `.dockerignore` excludes `mcp_servers/*` except `mcp_servers/geostars-benchmark-dataset/**` so both BuildKit (`DOCKER_BUILDKIT=1`) and legacy Docker builds (`DOCKER_BUILDKIT=0`) succeed for all components.

### 9.2 Per-Component Manifest (`container.toml`)

Every component under `skills/<name>/` or `mcp_servers/<name>/` declares `container.toml`:

```toml
[component]
kind = "skill"                          # "skill" or "mcp_server"
name = "<dir-name>"                     # Must match directory name and ^[a-z0-9]+(?:-[a-z0-9]+)*$

[docker]
image = "geostars-skill-<name>:latest"  # Local Docker tag
dockerfile = "Dockerfile"               # Optional; omit to reuse geostars-core:base directly
context = "."                           # Relative to component dir, or "repo_root"
workdir = "/workspace"                  # Absolute container path
mount_cwd = true                        # Defaults to true for skills, false for MCP servers
network = "bridge"                      # Docker network mode (e.g. "bridge" or "none")

[env]
passthrough = ["GEE_PROJECT", "EARTHENGINE_PROJECT", "GEE_SERVICE_ACCOUNT", "EE_SERVICE_ACCOUNT"]
file_mounts = ["GOOGLE_APPLICATION_CREDENTIALS", "GEE_PRIVATE_KEY_PATH"]

[mounts]
required = []                           # ["host_path:container_path[:ro|rw]"]
optional = ["~/.config/earthengine:/home/geostars/.config/earthengine:ro"]

# Required for skills with executable scripts:
[commands]
run = ["python", "/app/src/entrypoint.py"]

# Optional for MCP servers (overrides image CMD if provided):
[mcp]
command = ["python", "/app/server.py", "--transport", "stdio"]
```

### 9.3 Discovery, Agent Targets & Installation Mechanics

- `discover_components(repo_root)` scans `skills/` (validating both `SKILL.md` and `container.toml`) and `mcp_servers/` (validating `container.toml`), skipping files and directories beginning with `.` or `_`.
- **Target Resolution (`agents.py`)**: Unless `--list` is passed, the installer resolves target paths from 6 supported coding-agent presets, prompting interactively (on `stderr`) for any omitted option (`--agent`, `--scope`, and `--project-dir` when scope is `local`):

  | Agent ID | Display Name | Global Skills | Project-Local Skills | Global MCP Config | Project-Local MCP Config |
  | :--- | :--- | :--- | :--- | :--- | :--- |
  | `antigravity` | Antigravity | `~/.gemini/config/skills` | `<project>/.agents/skills` | `~/.gemini/config/mcp_config.json` (JSON) | `stdout` JSON |
  | `claude` | Claude Code | `~/.claude/skills` | `<project>/.claude/skills` | `~/.claude.json` (JSON) | `<project>/.mcp.json` (JSON) |
  | `codex` | Codex CLI | `~/.codex/skills` | `<project>/.agents/skills` | `~/.codex/config.toml` (TOML `[mcp_servers]`) | `<project>/.codex/config.toml` (TOML `[mcp_servers]`) |
  | `cursor` | Cursor | `~/.cursor/skills` | `<project>/.cursor/skills` | `~/.cursor/mcp.json` (JSON) | `<project>/.cursor/mcp.json` (JSON) |
  | `opencode` | OpenCode | `~/.config/opencode/skills` | `<project>/.opencode/skills` | `~/.config/opencode/opencode.json` (OpenCode JSON `"mcp"`) | `<project>/opencode.json` (OpenCode JSON `"mcp"`) |
  | `generic` | Cross-agent generic | `~/.agents/skills` | `<project>/.agents/skills` | `stdout` JSON | `stdout` JSON |

- **Docker builds**: builds `geostars-core:base` from `docker/base.Dockerfile`, then builds each selected component that declares `docker.dockerfile`, passing `--build-arg BASE_IMAGE=<base-image>`. `run_docker_command()` defaults `DOCKER_BUILDKIT=1` in subprocess `env` for `docker build` invocations when unset (preserving any explicit caller override; root `.dockerignore` also supports legacy `DOCKER_BUILDKIT=0` builds).
- **Google Earth Engine Access Verification & Interactive Setup (`gee_setup.py`)**:
  - Runs automatically after Docker builds and **before** MCP config generation whenever any selected component uses GEE (`geostars-gee-analysis`, `geostars-sanity`, or any manifest referencing `GEE_PROJECT`/`EARTHENGINE_PROJECT`/`~/.config/earthengine`), unless `--skip-gee-check` or `--list` is passed.
  - **Discovery & Live Probe**: Inspects host credentials in exact container precedence (`GEE_PRIVATE_KEY_PATH`/`GOOGLE_APPLICATION_CREDENTIALS` -> `~/.config/earthengine/service_account.json` -> `~/.config/earthengine/credentials` -> `~/.config/gcloud/application_default_credentials.json`) and executes a live containerized `ee.Number(1).getInfo()` check inside `geostars-skill-geostars-gee-analysis:latest` (or `geostars-mcp-geostars-sanity:latest`), falling back to local structural validation during `--dry-run` or when no local image is built yet.
  - **When Access Succeeds**: Informs the user and prints the active credentials to `stderr` (auth method, file path, GCP project & source, account/client ID, scopes, active GEE env vars, and redacted secret previews).
  - **When Access Fails or Credentials Are Missing**: Reports the reason (plus any partial credentials detected) and asks `Would you like help setting up Google Earth Engine credentials now? [y/N]:` (defaulting cleanly to No on Enter/EOF/non-interactive runs). If accepted, explains step-by-step how to obtain credentials for the chosen persistent global method — **Earth Engine User OAuth** (`~/.config/earthengine/credentials`), **GCP Service Account Key** (`~/.config/earthengine/service_account.json`), or **Google Cloud ADC** (`~/.config/gcloud/application_default_credentials.json`) — prompts for each credential item one by one (with hidden TTY secret entry and multi-line/escaped/file-path PEM support), displays a redacted field summary with target path and permissions (`0600`), asks for explicit confirmation (`Write these credentials to <path>? [y/N]:`), atomically writes the file (`0700` dir / `0600` file), and immediately re-probes live GEE access. Because setup runs before MCP config generation, newly created `~/.config/earthengine` or `~/.config/gcloud` directories are immediately mounted into `geostars-sanity`.
- **ESA EVE API Access Verification & Interactive Setup (`eve_setup.py`)**:
  - Runs automatically after Docker builds and **before** MCP config generation whenever `geostars-eve` (or any component referencing `EVE_API_KEY` / `~/.config/eve`) is selected, unless `--skip-eve-check` or `--list` is passed.
  - Inspects `EVE_API_KEY` / `EVE_BASE_URL` env vars and `~/.config/eve/credentials.json` (`default: https://eve-chat.chat/api`), and probes live access via stdlib `urllib.request` (`GET /users/me` + `GET /users/me/token-usage` with `Authorization: Bearer eve_...`; falls back to local check during `--dry-run`).
  - When valid: prints active account email, monthly token quota, base URL, and redacted API key. When missing/invalid: offers an interactive setup wizard explaining how to create an `eve_...` key at `https://eve-chat.chat` (`Profile -> Settings -> API keys`), prompts for `EVE API Base URL` and `EVE API Key` one by one, shows a redacted summary, asks explicit confirmation before atomically writing `~/.config/eve/credentials.json` (`0700` dir / `0600` file), and immediately re-probes live access (making `~/.config/eve` available for `build_mcp_docker_args()` mount binding).
- **Skill installation**:
  - Copies `SKILL.md` and optional `references/`, `assets/` into `<resolved-skills-dir>/<name>/` (excluding `Dockerfile`, `container.toml`, and `src/`).
  - Generates executable (`0755`) Bash wrappers at `<resolved-skills-dir>/<name>/scripts/<cmd>` for each entry in `[commands]`. Wrappers run as the invoking host UID:GID (`--user "$(id -u):$(id -g)"`) with non-root `HOME=/home/geostars`, `XDG_CONFIG_HOME=/home/geostars/.config`, `XDG_CACHE_HOME=/tmp/geostars_cache`, and `MPLCONFIGDIR=/tmp/geostars_mpl` (so every workspace file/directory—including custom `gee_main()` outputs—remains owned by the host user and bad absolute paths outside `/workspace` fail fast instead of silently writing to container rootfs), remap legacy `/root` mount destinations to `/home/geostars` automatically, dynamically mount `${PWD}:<workdir>` (when `mount_cwd = true`) while rewriting CLI arguments matching the logical or physical host `${PWD}` (including `--flag=<path>` forms and trailing slashes) to `<workdir>`, attach existing `optional` mounts, check `required` mounts, forward set `passthrough` env vars (`-e VAR`), bind-mount any existing host file referenced by `env.file_mounts` read-only at `/run/geostars_secrets/<VAR>` (and set `-e <VAR>=/run/geostars_secrets/<VAR>` inside the container), enable `-i` automatically when stdin is piped (`[ ! -t 0 ]`), and `exec docker "${docker_args[@]}" <image> <argv...> "${rewritten_args[@]}"`.
- **MCP server installation**:
  - Generates containerized entries (`command = "docker"`, `args = ["run", "-i", "--rm", "--init", ...]`, or OpenCode's native `{"type": "local", "command": ["docker", "run", "-i", "--rm", "--init", ...], "enabled": true}` format for `MCPConfigFormat.OPENCODE_JSON`). For project-local installations, `--workspace-dir` defaults to the selected project directory.
  - Atomically merges entries into JSON (`merge_mcp_config`, adding `"$schema": "https://opencode.ai/config.json"` for OpenCode if absent) or TOML (`merge_mcp_toml_config`, self-validated with `tomllib.loads`) according to the selected agent preset, or prints `{"mcpServers": {...}}` JSON to `stdout` when the preset has no file target.

### 9.4 Installer CLI (`scripts/install.sh` / `geostars-install`)

Flags: `--repo-root`, `--agent {antigravity,claude,codex,cursor,opencode,generic}`, `--scope {global,local}`, `--project-dir`, `--workspace-dir`, `--kind {all,skills,mcp}`, `--only <name>` (repeatable / comma-separated), `--base-image` (default `geostars-core:base`), `--python-version`, `--no-build`, `--dry-run`, `--skip-gee-check`, `--skip-eve-check`, `--list`.

> `--skills-dir`, `--mcp-config`, and `--mcp-config-key` are intentionally omitted; target destinations are determined interactively or via `--agent` / `--scope` / `--project-dir`.

---

## 10. Bundled Skill: `geostars-gee-analysis` (`skills/geostars-gee-analysis/`)

Integrates the full capability set of `rramosp/geemcp` as a Docker-encapsulated `agentskills.io` skill, delegating all LLM reasoning loops (dataset planning, abstract Mermaid DAG drafting, `gee_main()` code generation, iterative error-fixing, factuality auditing, and variable selection) to the host coding agent with **zero LLM SDKs or API keys** inside the container.

### 10.1 Container & Payload Structure

- **Image**: `geostars-skill-geostars-gee-analysis:latest` extending `geostars-core:base` with `earthengine-api>=1.0`, `geemap>=0.34`, `requests>=2.31`, `beautifulsoup4>=4.12`, `markitdown>=0.1`, `pandas>=2.2`, `numpy>=1.26`, `matplotlib>=3.9` (`MPLBACKEND=Agg`, `PYTHONPATH=/app/src`).
- **Environment & Auth (`container.toml` & `auth.py`)**:
  - `passthrough`: `GEE_PROJECT`, `EARTHENGINE_PROJECT`, `GEE_SERVICE_ACCOUNT`, `EE_SERVICE_ACCOUNT`.
  - `file_mounts`: `GOOGLE_APPLICATION_CREDENTIALS`, `GEE_PRIVATE_KEY_PATH`.
  - `mounts.optional`: `~/.config/earthengine:/home/geostars/.config/earthengine:ro`, `~/.config/gcloud:/home/geostars/.config/gcloud:ro`.
  - `GEEBackendProvider` implements `geostars_core.pipelines.BackendProvider` with a headless fallback chain (Level 1: explicit key/ADC file -> Level 2: env `GEE_PRIVATE_KEY_PATH`/`GOOGLE_APPLICATION_CREDENTIALS` service-account or `authorized_user` ADC file loaded explicitly via `google.auth.load_credentials_from_file` -> Level 2.5: persistent `~/.config/earthengine/service_account.json` -> Level 3: mounted `~/.config/earthengine/credentials` / `~/.config/gcloud` default credentials resolving project in `earthengine-api` precedence order: `GEE_PROJECT`/`EARTHENGINE_PROJECT` -> `~/.config/earthengine/credentials["project"]` -> `~/.config/gcloud/application_default_credentials.json["quota_project_id"]`).
- **Installed Skill Payload**: `SKILL.md`, `references/` (`commands.md`, `gee_code_contract.md`, `dag_and_workflows.md`, `factuality_and_sensitivity.md`), `assets/gee_script_template.py`, and auto-generated executable wrapper `scripts/gee`.

### 10.2 Container CLI Groups (`./scripts/gee`)

All subcommands emit JSON to `stdout` and logs strictly to `stderr`:

- `catalogue`: `list [--query --limit --refresh --resolve-stac-ids]`, `info <id>`, `metadata <id>` (STAC), `extract-metadata <id>`, `availability` (live GEE counts, date range, cloud stats, sample dates).
- `analyze`: 7 parametric raster analyses (`download`, `index`, `zonal-stats`, `composite`, `mask`, `threshold-area`, `multi-period`) orchestrated via `geostars_core.pipelines.SyncInProcessDAGRunner` + composable lazy GEE `PipelineNode`s (`nodes.py`).
- `exec`: `check --file <script.py>` (AST validation of `gee_main`, forbids `ee.Authenticate()`/`ee.Initialize()`), `run --file <script.py> [--params-json --save-map --strict-results]` (runs `gee_main()`, parses `<RESULT>` XML via `geostars_core.pipelines.parse_result_xml`, optionally exports `geemap.Map` to HTML and injects `geostars_core.reporting.inject_html_help_overlay` so standalone `map.html` exports carry a floating `(?)` hover explanation), `parse-results --file <xml>`.
- `dag`: `validate --file <graph.mmd> [--check-abstract] [--check-datasets]` (wraps `validate_mermaid_dag` + optional GEE STAC dataset verification).
- `sensitivity`: `sample --spec-file <vars.json> [--n-samples N]` (`distribute_points`), `run --script <script.py> --spec-file <vars.json> --output-dir <dir>` (deterministic sweep using `gee_main(**overrides)` or safe Python AST numeric assignment rewriting; emits `sensitivity_results.json`, `sensitivity_plot.png`, and `sensitivity_report.md` annotated with `[(?)](# "...")` hover explanations on headings, metadata bullets, plot embed, and every table column).
- `record`: `init`, `update`, `show` for persistent `QuestionRecordModel` JSON artifacts consumed by downstream analysis and validation pipelines.

---

## 11. Bundled Validation MCP Servers (`mcp_servers/geostars-*/`)

Provides ten independent, locally containerized `stdio` validation MCP servers with **zero internal LLM SDK or API-key dependencies** (all semantic reasoning and GEE code execution are delegated to the host coding agent via `prepare_*` + `evaluate_*` / `verify_*` tool contracts): seven servers implementing Steps 1–7 of the full GEE code + DAG pipeline (including prose-only compatibility/formula support) plus three servers (`geostars-claims`, `geostars-citations`, `geostars-grounding`) implementing non-code EO validation modes.

Every server directory follows the convention `container.toml`, `Dockerfile`, `server.py`, `README.md`, and `src/geostars_<step>_mcp/{__init__,logic,server}.py`:

| Step / Role | Server Name | Docker Image | Network | MCP Tools & Responsibilities |
| :-: | :--- | :--- | :--- | :--- |
| 1 | `geostars-integrity` | `geostars-mcp-geostars-integrity:latest` | `none` | `check_integrity(graph_raw, check_abstract=False)` (`non_empty`, `acyclicity`, `connectivity`, `orphan_nodes`, `dataset_roots`, `has_leaves`, INT-07 `type_mismatch`, optional `abstract_leakage`); `prepare_graph_fix(graph_raw, issues, round_number=1)`. |
| 2 | `geostars-sanity` | `geostars-mcp-geostars-sanity:latest` | `bridge` | Extends `geostars-core:base` with `earthengine-api>=1.0`, `requests>=2.31` and GEE auth mounts (`~/.config/earthengine`, `~/.config/gcloud`, `file_mounts` for `GOOGLE_APPLICATION_CREDENTIALS`/`GEE_PRIVATE_KEY_PATH`, supporting Level 2.5 persistent `~/.config/earthengine/service_account.json` and resolving default project as `GEE_PROJECT`/`EARTHENGINE_PROJECT` -> `~/.config/earthengine/credentials["project"]` -> gcloud ADC `quota_project_id`). `prepare_sanity(question, graph_raw)` (SAN-01 EO keyword scope check + deterministic dataset/date/band hints); `verify_sanity(question, graph_raw, extractions=None, check_stac=True, check_availability=True)` (GEE STAC catalog + band check + live GEE `ImageCollection` availability). |
| 3 | `geostars-compatibility` | `geostars-mcp-geostars-compatibility:latest` | `none` | `prepare_compatibility(question, graph_raw="", sanity_metadata=None, response_text=None)` (deterministic ordering/cloud-masking hints for either a Mermaid DAG or prose-only EO methodology + 4-criterion EO coherence rubric); `evaluate_compatibility(findings, summary="")`. |
| 4 | `geostars-formulas` | `geostars-mcp-geostars-formulas:latest` | `none` | `check_formulas(question, graph_raw="", code=None, response_text=None, check_arithmetic=True)` (reference spectral indices `NDVI`, `NDWI`, `EVI`, `NBR`, `NDBI`, `SAVI`, Sentinel-2/Landsat band verification, unit conversions `kelvin_to_celsius`/`m2_to_km2`/`reflectance_scaling`, suppressing missing-pipeline `FRM-04` warnings in prose-only mode, plus inline safe Python AST arithmetic evaluation `MTH-01` `calculation_replication` and `MTH-02` `mean`-vs-outlier `operation_appropriateness`); `check_arithmetic(response_text)`; `list_reference_formulas()`. |
| 5 | `geostars-replication` | `geostars-mcp-geostars-replication:latest` | `none` | `prepare_replication(question, graph_raw)` (independent GEE re-execution brief); `evaluate_replication(replicated_output="", ground_truth=None, response_text=None, tolerance=0.1, execution_error=None)` (`<RESULT>` XML + regex extraction, ground-truth tolerances, 3-way `REP-02..REP-06` truth table, and direct candidate-vs-replication comparison when ground truth is absent). |
| 6 | `geostars-factuality` | `geostars-mcp-geostars-factuality:latest` | `none` | `prepare_factuality(question, graph_raw, code=None, replication_metadata=None)` (deterministic static Python AST + GEE regex risk scan + `FAC-01` `code_inspection` / `FAC-02` `weak_points` rubric); `evaluate_factuality(findings, summary="")`. |
| 7 | `geostars-sensitivity` | `geostars-mcp-geostars-sensitivity:latest` | `none` | `generate_perturbations(graph_raw, axes=None, temporal_shift_years=1, spatial_shift_degrees=0.1, threshold_variation_pct=10.0, alt_datasets=None)` (4-axis Mermaid DAG perturbations); `evaluate_sensitivity(baseline_value=None, baseline_output=None, axis_results=None, tolerance=0.15, unavailable_reason=None)` (`bounds_check`, `variance_check` CV, `convergence_check`, or clean `SKIP` when no runnable code is available). |
| Non-Code | `geostars-claims` | `geostars-mcp-geostars-claims:latest` | `none` | `check_claims(question, answer_text)` (deterministic quantitative claim extraction, internal consistency, EO physical bounds & scope checks `CLM-01..04`); `check_eo_physics(question, answer_text, findings=None)` (offline 18-mission EO sensor/timeframe/capability/resolution audit `PHY-01..04` with negation awareness); `list_eo_missions(mission=None)`; `prepare_calibration(question, answer_text, prior_results=None)` & `evaluate_calibration(answer_text="", findings=None, prior_results=None, summary="")` (`CAL-01..04`). |
| Non-Code | `geostars-citations` | `geostars-mcp-geostars-citations:latest` | `bridge` | `verify_citations(answer_text, sources=None, verify_online=True, timeout_s=10.0)` (DOI, arXiv ID, URL, and author-year extraction + live keyless CrossRef, OpenAlex, arXiv Atom XML, and HTTP reachability verification `CIT-01..04`, or offline syntax mode); `prepare_entailment(question, answer_text, citations_result=None, sources=None)` & `evaluate_entailment(findings, summary="")` (`ENT-01..04`). |
| Non-Code | `geostars-grounding` | `geostars-mcp-geostars-grounding:latest` | `none` | `prepare_tool_trace(question, answer_text, tool_trace)` & `evaluate_tool_trace(question, answer_text, tool_trace, findings=None, summary="")` (tool selection, lat/lon/bbox/ISO-date parameter sanity, payload-to-prose numeric faithfulness, and silent-failure masking `TLC-01..04`); `prepare_oracle(question, answer_text)` & `evaluate_oracle(answer_text="", oracle_output="", tolerance=0.15, execution_error=None, unavailable_reason=None)` (optional independent GEE computational oracle cross-check with unit normalization `ORC-00..03`). |

### 11.1 Canonical Check-ID Reference (`CHECK_CATALOG`)

Every `ValidationFinding` emitted by the ten validation MCP servers and the `geostars-litwebreview` skill carries a registered `check_id` matching `^[A-Z]{3}-\d{2}$` (with `<PREFIX>-00` reserved for component skips):

| Prefix | Component | Canonical Check IDs |
| :--- | :--- | :--- |
| `INT` | `integrity` | `INT-00` `skipped`, `INT-01` `non_empty`, `INT-02` `acyclicity`, `INT-03` `connectivity`, `INT-04` `orphan_nodes`, `INT-05` `dataset_roots`, `INT-06` `has_leaves`, `INT-07` `type_mismatch`, `INT-08` `abstract_leakage` |
| `SAN` | `sanity` | `SAN-00` `skipped`, `SAN-01` `scope_check`, `SAN-02` `extraction`, `SAN-03` `dataset_exists`, `SAN-04` `bands_valid`, `SAN-05` `imagery_available` |
| `CMP` | `compatibility` | `CMP-00` `skipped`, `CMP-01` `dataset_appropriateness`, `CMP-02` `operation_ordering`, `CMP-03` `missing_steps`, `CMP-04` `domain_concerns`, `CMP-05` `llm_assessment` |
| `FRM` / `MTH` | `formulas` | `FRM-00` `skipped`, `FRM-01` `index_known`/`no_indices`, `FRM-02` `index_unknown`, `FRM-03` `formula_bands`, `FRM-04` `unit_conversion`, `MTH-01` `calculation_replication`, `MTH-02` `operation_appropriateness` |
| `REP` | `replication` | `REP-00` `skipped`, `REP-01` `agent_execution`, `REP-02` `truth_table` (`replicated_correctly`), `REP-03` `truth_table` (`detected_incorrect`), `REP-04` `truth_table` (`failed_replicate_false`), `REP-05` `truth_table` (`replicated_a_false`), `REP-06` `truth_table` (`failed_replicate_truth`), `REP-07` `result_extraction`, `REP-08` `ground_truth`/`ground_truth_step`, `REP-09` `final_answer`, `REP-10` `candidate_replication_match` |
| `FAC` | `factuality` | `FAC-00` `skipped`, `FAC-01` `code_inspection`, `FAC-02` `weak_points`, `FAC-03` `llm_inspection` |
| `SEN` | `sensitivity` | `SEN-00` `skipped`, `SEN-01` `baseline`, `SEN-02` `temporal_shift_perturbation`, `SEN-03` `spatial_shift_perturbation`, `SEN-04` `threshold_variation_perturbation`, `SEN-05` `dataset_substitution_perturbation`, `SEN-06` `bounds_check`, `SEN-07` `variance_check`, `SEN-08` `convergence_check`, `SEN-09` `no_results`, `SEN-10` custom perturbation axis |
| `LIT` | `litwebreview` | `LIT-00` `skipped`, `LIT-01` `answer_comparability`, `LIT-02` `source_coverage`, `LIT-03` `quantitative_concordance`, `LIT-04` `qualitative_consensus`, `LIT-05` `validation_triangulation`, `LIT-06` `contradiction_flag`, `LIT-07` `source_verification` |
| `CLM` | `claims` | `CLM-00` `skipped`, `CLM-01` `claim_extraction`, `CLM-02` `internal_consistency`, `CLM-03` `physical_bounds`, `CLM-04` `scope_completeness` |
| `CIT` | `citations` | `CIT-00` `skipped`, `CIT-01` `citation_extraction`, `CIT-02` `doi_arxiv_verification`, `CIT-03` `url_verification`, `CIT-04` `citation_metadata_integrity` |
| `ENT` | `entailment` | `ENT-00` `skipped`, `ENT-01` `claim_support`, `ENT-02` `scope_faithfulness`, `ENT-03` `misattribution_or_fabrication`, `ENT-04` `entailment_assessment` |
| `PHY` | `physics` | `PHY-00` `skipped`, `PHY-01` `mission_temporal_validity`, `PHY-02` `sensor_capability_validity`, `PHY-03` `band_wavelength_resolution`, `PHY-04` `eo_physics_assessment` |
| `CAL` | `calibration` | `CAL-00` `skipped`, `CAL-01` `uncertainty_disclosure`, `CAL-02` `scope_caveat_transparency`, `CAL-03` `abstention_appropriateness`, `CAL-04` `calibration_assessment` |
| `TLC` | `tool_trace` | `TLC-00` `skipped`, `TLC-01` `tool_selection_adequacy`, `TLC-02` `tool_parameter_sanity`, `TLC-03` `tool_output_faithfulness`, `TLC-04` `silent_failure_masking` |
| `ORC` | `oracle` | `ORC-00` `skipped`, `ORC-01` `oracle_applicability`, `ORC-02` `oracle_execution`, `ORC-03` `oracle_concordance` |

### 11.2 Bundled ESA Earth Virtual Expert MCP Server (`mcp_servers/geostars-eve/`)

Standalone local containerized `stdio` MCP server (`geostars-mcp-geostars-eve:latest`, extending `geostars-core:base` with `httpx>=0.27`, `network = "bridge"`, zero GEE references) exposing the production **ESA Earth Virtual Expert (EVE) API (`v1.9+`)** at `https://eve-chat.chat/api`:

- **Credential Resolution (`config.py`)**: Explicit arg -> `EVE_API_KEY` / `EVE_BASE_URL` env vars -> persistent global file `~/.config/eve/credentials.json` (mounted read-only at `/root/.config/eve:ro`) -> default `https://eve-chat.chat/api`. Authenticates via `Authorization: Bearer eve_...` (no legacy `/login` or JWT refresh).
- **Exposed MCP Tools (`server.py` / `logic.py` / `client.py`)**:
  - `check_eve_health(base_url=None)` — unauthenticated `GET /health`.
  - `check_eve_account()` — authenticated `GET /users/me` + `GET /users/me/token-usage` (email, plan, monthly token budget).
  - `list_eve_collections(base_url=None)` — unauthenticated `GET /collections/public` (`ESA EO Knowledge Base`, `EVE open access`, `Wiley AI Gateway`, `Wikipedia EO`).
  - `retrieve_eve_passages(query, collections=None, k=5, score_threshold=0.6, year=None)` — direct EO RAG passage retrieval (`POST /retrieve`) without LLM generation.
  - `query_eve(question, collections=None, k=5, temperature=0.0, llm_type=None, score_threshold=0.6)` — creates a temporary conversation, streams SSE via the forward-compatible `POST /conversations/{id}/stream-generate-agentic` endpoint (or `/generate-agentic` when `stream=False`) with `public_mcp_servers=["eve_retrieval"]` and `public_collections` (replacing EVE's deprecated `/stream_messages` route), preserves `trace`, `trace_id`, `citations`, `sources_retrieved` -> `sources`, `usage`, `artifact_ids`, and `latencies` from the `final` event via shared `_collect_agentic_stream()`, and deletes the conversation in `finally`.
  - `list_eve_mcp_servers()` — lists ESA/community MCP tool servers hosted inside EVE (`GET /mcp-servers`).
  - `list_eve_models()` — lists platform (`eve_jsc`, `fallback`, `jsc_large`), provider, and custom models available in EVE (`GET /models`).
  - `query_eve_llm(question, llm_type="eve_jsc", custom_model_id=None, temperature=0.0, max_new_tokens=4096)` — queries an EVE platform/custom model directly with empty `public_collections=[]` and `public_mcp_servers=[]` via `/stream-generate-agentic` (avoiding the legacy `/generate-llm` route) with automatic conversation cleanup.
  - `query_eve_agentic(question, mcp_servers=None, collections=None, skills=None, temperature=0.1, max_new_tokens=8192, llm_type=None, agent=None)` — streams EVE's agentic pipeline (`POST /conversations/{id}/stream-generate-agentic`) via shared `_collect_agentic_stream()`, preserving `tool_calls`, `tool_results`, `sources`, `trace`, `trace_id`, `citations`, `usage`, `artifact_ids`, and `latencies`, with automatic temporary conversation cleanup.

### 11.3 Bundled EOQA Benchmark Dataset MCP Server (`mcp_servers/geostars-benchmark-dataset/`)

Local containerized `stdio` MCP server (`geostars-mcp-geostars-benchmark-dataset:latest`, extending `geostars-core:base` with zero extra pip dependencies, `context = "repo_root"`, `network = "none"`, `mount_cwd = false`, `Dockerfile.dockerignore` restricting build context to `data/eoqa_benchmark.json` and the server's files) providing millisecond in-memory access to `eoqa_benchmark.json` so host agents never need ad-hoc Python sampling scripts:

- **Dataset Resolution & In-Memory Caching (`store.py`)**: Bakes `data/eoqa_benchmark.json` into `/app/data/eoqa_benchmark.json` (working globally from any directory without workspace mounts). Resolves dataset paths in order: explicit `dataset_path` arg -> `GEOSTARS_BENCHMARK_DATASET` env var -> `GEOSTARS_BENCHMARK_DATASET_FILE` file mount -> `/workspace/data/eoqa_benchmark.json` -> `/app/data/eoqa_benchmark.json` -> repo-relative `data/eoqa_benchmark.json`. `DatasetStore` caches parsed `DatasetIndex` objects (tuple of `BenchmarkQuestion`s + O(1) `by_id` dict) keyed by `(resolved_path, mtime_ns, size)`.
- **Exposed MCP Tools (`server.py` / `logic.py`)** — every tool returns a `timing` telemetry block (`stage="sampling"`, `duration_s`, `cache_hit`, `dataset_load_duration_s`):
  - `inspect_dataset(dataset_path=None)` — full dataset overview (`source_collections`, 27 `domains`, `domain × source_collection`, `archetypes`, `year_range`, DOI coverage, presets, strategies).
  - `list_domains(collections=None, archetypes=None, dataset_path=None)` — sorted EO domains with per-collection counts, totals, and shares.
  - `count_questions(...)` — lightweight dry-run filter counts and stratified cross-tabs with zero text payload.
  - `sample_questions(...)` — multi-criteria deterministic sampler supporting presets (`smoke`, `standard`, `full`, `custom`), strategies (`stratified`, `uniform`, `proportional`, `balanced_by_domain`, `balanced_by_collection`, `balanced_by_archetype`, `quota`, `per_stratum`), explicit quotas (`per_collection`, `per_domain`, `per_archetype`), uniform `k_per_*` buckets, text/regex/metadata filters, `exclude_ids`, `generation_prompt`, context-safe `include_questions`/`include_answers`/`max_inline_questions=200`, and optional atomic `output_path` persistence guarded by `check_output_path_mounted()` (which inspects `/proc/mounts` inside Docker and refuses unmounted/read-only container writes by returning `output_written: false`, `output_path: null`, and an actionable `output_warning` while still returning `split_manifest` inline), returning a schema-valid `SplitManifest` with `sampling_duration_s`.
  - `get_question(question_id, include_answer=True, include_numeric_claims=False, dataset_path=None)` — O(1) lookup by exact ID (+ optional parsed reference numeric claims).
  - `get_questions(ids, include_answers=True, include_numeric_claims=False, as_split_manifest=False, seed=42, generation_prompt="", output_path=None, dataset_path=None)` — batch ID lookup reporting `missing_ids` and optionally emitting a frozen `SplitManifest` (with the same `check_output_path_mounted()` guard on `output_path`).
  - `search_questions(...)` — keyword, regex, DOI, author, and paper-title search with structured filters, `sort_by` (`relevance`, `id`, `year_desc`, `year_asc`), pagination (`limit`, `offset`), and `snippet_chars`.
  - `estimate_benchmark_tokens(n_questions=None, arms=None, ...)` — per-arm and total ESA EVE token consumption estimates for `n_questions` or a filtered subset.

---

## 12. Bundled Skill: `geostars-validation` (`skills/geostars-validation/`)

Docker-encapsulated `agentskills.io` skill (`geostars-skill-geostars-validation:latest`, `network = "none"`, `mount_cwd = true`, zero extra pip dependencies beyond `geostars-core:base`) orchestrating multi-mode Earth Observation validation workflows across four first-class profiles (`ValidationMode`) plus `--mode auto` heuristic inference and optional `--include-oracle` independent GEE cross-checking:

- **`gee_pipeline` (default, 8 steps)**: Strict sequential execution (`1 -> 8`: `integrity` -> `sanity` -> `compatibility` -> `formulas` -> `replication` -> `factuality` -> `sensitivity` -> `litwebreview`) with non-branching independent execution.
- **`literature_synthesis` (6 steps)**: `claims` -> `citations` -> `entailment` -> `formulas` (prose) -> `litwebreview` -> `calibration` (designed for non-code literature/web-search EO answers).
- **`conceptual_eo` (5 steps, or 6 with a Mermaid DAG)**: `[integrity]` (when a DAG is provided) -> `physics` -> `formulas` (prose) -> `compatibility` (prose) -> `litwebreview` -> `calibration`.
- **`tool_trace` (5 steps)**: `tool_trace` -> `claims` -> `formulas` (prose) -> `litwebreview` -> `calibration` (for agentic/MCP/API answers such as ESA EVE or GloFAS).
- **`--include-oracle` modifier**: Appends an independent GEE computational oracle cross-check (`oracle`, `ORC-00..03`) immediately before `calibration` on any non-code mode.

### 12.1 Live-Updating Validation Dashboard CLI (`./scripts/valreport`)

Maintains `<output-dir>/validation_state.json` (recording `mode`, `mode_reason`, `include_oracle`, `step_order`, `tool_trace`, `sources_input`) and atomically writes (`tempfile` + `os.chmod(..., 0o644)` + `os.replace`) a cohesive three-page HTML output bundle (`validation_report.html`, `question_report.html`, and `index.html`) sharing a unified warm cartographic editorial visual language (`#f6f4ef` cartographic grid canvas, `Instrument Serif` + `DM Sans` + `JetBrains Mono`, sticky `.ve-nav` sidebar rail with scroll-spy, `.hero-banner` / `.hero` top accent border with active mode badge, left-accent KPI cards, tabular `#f1ede4` tables, `#16202a` dark code blocks, universal `(?)` hover/focus/tap explanations via `geostars_core.reporting` across every section, KPI card, stepper pill, chart, Mermaid DAG pane, specialized panel, `<th>` table column, and `XXX-NN` check badge [wired to `CHECK_CATALOG[check_id].description`], and 3-way cross-link navigation):

- **While running**: injects `<meta http-equiv="refresh" content="3">` (configurable) into both `validation_report.html` and `index.html`, pulsing live step pill, progress bar, and step-by-step cards updating immediately as each step starts and finishes so the user can open either local `file://` URL in any browser and observe live progress.
- **On `finalize`**: removes `<meta http-equiv="refresh">`, writes canonical `validation_result.json` (with top-level `"mode"`), displays the final verdict banner (`PASS` / `WARN` / `FAIL` / `SKIP`), severity counts, original vs. corrected Mermaid DAG comparison (omitted on non-code modes when no DAG is supplied), correction timeline, per-step specialized panels (STAC/availability, 3-way `REP-02..06` truth table, sensitivity delta/CV tolerance bars, Step 8 Literature & Web Review panels, plus non-code panels for `claims`, `citations`, `entailment`, `physics`, `calibration`, `tool_trace`, and `oracle`), filterable consolidated findings table (with canonical `Code` column), and collapsible raw JSON. By default, `finalize` also generates `question_report.html` (overridable via `--question-report <path>` or disabled via `--no-question-report`, showing the active mode suffix on non-default modes) and finishes last by generating `<index-root>/index.html` at the top level of the question output folder (overridable via `--index-root <dir>` / `--index-output <path>` or disabled via `--no-index`), recording `question_report_href`, `index_href`, and portable `index_root_rel` on `LiveValidationState` for 3-way navigation.
- **Subcommands**: `init` (supports `--mode {gee_pipeline,literature_synthesis,conceptual_eo,tool_trace,auto}`, `--include-oracle`, `--tool-trace-file`, `--sources-file`, `--record-file` to ingest `geostars-gee-analysis` `QuestionRecordModel` JSON, and `--index-root` with automatic parent promotion when `--output-dir` is a validation subfolder such as `validation_out`), `start-step`, `record-correction`, `finish-step`, `skip-step` (all accepting any step in `ALL_VALIDATION_STEPS`), `finalize` (accepts `--narrative-file`, `--sensitivity-sweep-file`, `--question-report`, `--no-question-report`, `--index-root`, `--index-output`, `--no-index`), `build-question-report` (standalone regeneration/custom-path export that updates `validation_report.html` and `<index-root>/index.html`), `build-index` (standalone recursive folder scanner & `index.html` builder auto-discovering `validation_state.json` and `question_brief.json` at root or inside `validation_out/`), and `render`. All container-created directories and files align UID/GID to the host bind-mount owner (when running as root in Docker) with `0o644` file mode.

### 12.2 Question-Specific Scientific Report (`question_report.html`)

Alongside the diagnostic audit dashboard, `geostars-validation` generates a reader-facing, question-specific scientific monograph (`question_models.py`, `question_renderer.py`, documented in `references/question_brief_schema.md`):

- **Hybrid Deterministic Renderer + Optional `QuestionBrief` JSON**:
  - `question_models.py` defines Pydantic v2 models (`KPIItem`, `ChartDataset`, `ChartSpec`, `BreakdownTable`, `MethodologyNote`, `CaveatItem`, `ArtifactItem`, `QuestionBrief` — each item model carrying an optional `explanation: str = ""` override for custom `(?)` hover tooltips alongside deterministic defaults) plus `load_question_brief()` and `load_sensitivity_sweep()`.
  - The host coding agent may supply a structured `question_brief.json` via `--narrative-file` with executive prose, hero KPI cards, custom charts/tables, methodology notes, scientific caveats (with `interpretation` callouts and canonical `check_ids`), and workspace artifacts.
  - When `--narrative-file` is omitted (or partially populated), `render_question_report_html()` deterministically auto-derives KPI cards from `<RESULT>` XML / extracted numeric items, narrative summary from the candidate answer, caveats from all `CRITICAL`/`WARNING` validation findings, and sensitivity charts from recorded Step 7 metadata and/or `geostars-gee-analysis` `sensitivity_results.json`.
- **Visual & Interactive Features**:
  - Warm cartographic editorial styling with sticky sidebar TOC and scroll-spy, hero KPI strip, answer/methodology narrative cards, interactive **Chart.js v4** sensitivity sweep charts (`geostars-gee-analysis` `sensitivity_results.json` multi-parameter curves + summary table + optional `sensitivity_plot.png` embed) and Step 7 `geostars-sensitivity` charts (baseline-vs-perturbed grouped bars + relative-drift-vs-tolerance bars + perturbation table), structured caveat cards with canonical `XXX-NN` badges (auto-merging any uncited `CRITICAL`/`WARNING` findings), 8-step validation scorecard with an **External Literature & Web Evidence** summary card (Step 8 consensus verdict, synthesis, and clickable citations), zoomable/pannable/fullscreen **Mermaid v11** workflow DAG, collapsible dark code viewer, workspace artifact cards, and 3-way sidebar links to `validation_report.html` and `index.html`.
  - All HTML text is escaped with `html.escape()`; Chart.js specifications are embedded in `<script type="application/json" id="geostars-chart-data">` with `</` escaped to `<\/` to eliminate XSS injection; files are written atomically with `0o644` permissions (`write_question_report_html()`).

### 12.3 Top-Level Question Folder Asset Index (`index.html`)

Implemented in `index_renderer.py` (`AssetEntry`, `scan_output_directory()`, `render_index_html()`, `write_index_html()`):

- **Top-Level Placement & Complete Recursive Discovery**: Placed at `<index-root>/index.html` (top level of the question output folder, automatically promoted from validation subfolders like `validation_out/`, `validation/`, `val_out/`, or `validation_results/` when `--index-root` is omitted). Recursively scans `<index-root>` and all nested subdirectories (skipping only `index.html` itself, hidden dotfiles/dot-dirs, `__pycache__`, and `.pyc`/`.pyo`) so 100% of generated files (`.json`, `.md`, `.html`, `.py`, `.txt`, `.log`, `.mmd`, `.png`, `.csv`, `.geojson`, extensionless files, and arbitrary extensions) are cataloged into seven structured categories (`reports`, `validation_data`, `media`, `diagrams_docs`, `code`, `geospatial_data`, `other`).
- **Deterministic Role & Description Enrichment**: Combines `QuestionBrief.artifacts` descriptions (resolved relative to both `state_dir` and `index_root`), well-known GeoSTARS filenames (including `litwebreview_context.json`, `litwebreview_evidence.json`, and `litwebreview_report.md`), and bounded safe sniffing across JSON schemas + generic JSON key/length summaries, Markdown `# Heading`s, HTML `<title>` tags, Python module docstrings (via AST), and plain-text/log previews.
- **Editorial Offline UI**: Matches `question_report.html` and `validation_report.html` with zero external JS CDN dependencies — includes a sticky sidebar nav, summary KPI cards, Featured Quick-Access cards (`question_report.html`, `validation_report.html`, interactive `*_map.html`, `validation_result.json`), vanilla-JS category filter pills and instant filename/role/description search, collapsible inline previews for image assets (`.png`/`.jpg`/`.svg`/`.webp`), collapsible directory tree, optional external-reference callout, strict `html.escape` + `urllib.parse.quote` XSS safety, and atomic `0o644` writes.

---

## 13. Bundled Skill: `geostars-litwebreview` (`skills/geostars-litwebreview/`)

Docker-encapsulated `agentskills.io` skill (`geostars-skill-geostars-litwebreview:latest`, extending `geostars-core:base` with `requests>=2.31`, `network = "bridge"`, `mount_cwd = true`, zero internal LLM SDKs or API keys) implementing **Step 8 (`litwebreview`)** of the GeoSTARS EO validation pipeline — usable both inside `geostars-validation` and standalone.

### 13.1 Hybrid Search & Triangulation Architecture

- **Scholarly Literature Search (Containerized, Keyless)**: `./scripts/litreview search` queries three free, keyless academic APIs directly from inside the container (`search_clients.py`):
  - **OpenAlex** (`https://api.openalex.org/works`) — peer-reviewed journal articles, proceedings, DOIs, citation counts, inverted-index abstract reconstruction.
  - **arXiv** (`https://export.arxiv.org/api/query`, Atom XML parsed with stdlib `xml.etree.ElementTree`) — Earth observation, remote sensing, climate, and geospatial preprints.
  - **CrossRef** (`https://api.crossref.org/works`) — publisher DOI metadata, journal titles, publication years, and abstracts.
  - Includes DOI normalization, cross-backend deduplication (merging OpenAlex/CrossRef/arXiv overlaps by normalized DOI, arXiv ID, URL, or title), domain/venue authority classification (`tier1_authoritative`, `tier2_scientific_preprint`, `tier3_news_report`, `tier4_general_web`), and isolated per-backend failure handling so one unreachable endpoint never aborts the review.
- **Broad Live Web Search, Comparability Classification & Triangulation (Host Coding Agent)**: The host coding agent supplements container scholarly results with live web searches covering **government & space agencies** (NASA, ESA, Copernicus EMS/C3S, NOAA, USGS, WMO, national meteorological/hydrological agencies), **scientific community reports** (IPCC, WGMS, ReliefWeb, Global Forest Watch, NGOs), **reputable news**, and any other relevant web source. Every retrieved source and metric comparison is explicitly classified by `comparability` (`direct_comparable`, `partially_comparable`, `contextual_only`, `not_comparable`), `mismatch_dimensions` (`spatial_extent`, `temporal_span`, `metric_definition`, `sensor_methodology`, `no_direct_answer`), and `comparability_notes`, then cross-referenced alongside Steps 1–7 outcomes and caveats into `litwebreview_evidence.json`.

- **Optional Opt-In ESA EVE Source (Disabled by Default)**: `geostars-litwebreview` documents `geostars-eve` (`retrieve_eve_passages` / `query_eve` across `ESA EO Knowledge Base`, `EVE open access`, and `Wiley AI Gateway`) as an optional source that is **disabled by default** (`optional_sources.geostars_eve.default_enabled = false`) and must only be consulted when the user explicitly requests ESA EVE (or passes `--include-eve` to `./scripts/litreview prepare`).

### 13.2 Container CLI (`./scripts/litreview`) & Deterministic Scoring (`LIT-00..07`)

All subcommands emit JSON to `stdout`, write host-UID-aligned `0o644` artifacts atomically, and log strictly to `stderr`:

- `prepare` (`--state` / `--validation-result` / `--question` + `--answer-file`, `--include-eve` [default `False`], `--output`): Consolidates the EO question, extracted `<RESULT>` / numeric candidate metrics, Steps 1–7 statuses, `CRITICAL`/`WARNING` caveats, suggested queries, `optional_sources.geostars_eve` opt-in state, and `comparability_guidelines` into `litwebreview_context.json`.
- `search` (`--query`, `--sources openalex,arxiv,crossref`, `--max-results`, `--from-year`, `--output`): Executes keyless scholarly queries across requested backends and writes normalized, deduplicated candidate `ExternalSource` records.
- `evaluate` (`--evidence-file`, `--state`, `--tolerance`, `--output`, `--markdown-output`, `--unavailable-reason`): Validates `LitWebReviewInput` (`models.py`) and computes a canonical `ComponentResult(component="litwebreview")` (`evaluator.py`) carrying canonical check IDs:
  - `LIT-00` (`skipped`): clean skip when `--unavailable-reason` is passed.
  - `LIT-01` (`answer_comparability`): explicitly assesses whether retrieved sources provide a `direct_comparable` answer vs. only `partially_comparable`, `contextual_only`, `not_comparable`, or `unclassified` items, tracking `mismatch_dimensions` (`spatial_extent`, `temporal_span`, `metric_definition`, `sensor_methodology`, `no_direct_answer`). Emits `PASS` (`INFO`) with exact breakdown when >= 1 `direct_comparable` source exists, and `WARN` (`WARNING`) when no source directly answers the question.
  - `LIT-02` (`source_coverage`): verifies source breadth across categories and high-authority tiers (`PASS` with >= 2 unique sources including >= 1 `tier1_authoritative`/`tier2_scientific_preprint`; `WARN` for 0 sources or narrow coverage).
  - `LIT-03` (`quantitative_concordance`): scores candidate vs. external values/ranges (`consistent`, `partially_consistent`, `divergent`, `contradictory`, `uncomparable`) with comparability safeguards: `not_comparable`/`contextual_only` references are scored `uncomparable` (emitting `WARN` when no comparable reference exists for that metric, or `INFO` when a comparable reference already exists) and never trigger false numeric failures; auto-classified divergence on `partially_comparable` references (or references with declared `mismatch_dimensions`) is capped at `divergent` (`WARN`) rather than `contradictory` (`FAIL`).
  - `LIT-04` (`qualitative_consensus`): maps `consensus_verdict` (`strongly_supported`/`broadly_consistent` -> `PASS`; `partially_consistent`/`inconclusive`/`divergent` -> `WARN`; `contradicted` -> `FAIL`). Auto-derived verdicts are bounded by `LIT-01` comparability: contextual/non-comparable-only evidence resolves to `inconclusive`; partially-comparable-only evidence is capped at `partially_consistent`; `strongly_supported` requires >= 1 `direct_comparable` source alongside >= 3 total sources and a `tier1_authoritative` source.
  - `LIT-05` (`validation_triangulation`): reconciles external evidence (including contextual/partially comparable studies) against Steps 1–7 flags/caveats (`confirms`, `explains_caveat`, `qualifies`, `contradicts`, `contextualizes`).
  - `LIT-06` (`contradiction_flag`): surfaces explicit contradictions against comparable authoritative evidence (`CRITICAL` -> `FAIL`, `WARNING` -> `WARN`).
  - `LIT-07` (`source_verification`): validates URL (`http(s)`), DOI, and arXiv ID integrity (`PASS`/`WARN`), and serves as the fallback code for custom `additional_findings`.
  - Optionally renders a standalone Markdown dossier (`litwebreview_report.md`, including comparability summary, per-source comparability/mismatch tags, and `[(?)](# "...")` hover explanations on every section heading, KPI bullet, and table column header) automatically indexed in `<question-dir>/index.html`.

---

## 14. EOQA Benchmarking Subsystem (`geostars_core.benchmark` & `skills/geostars-benchmark/`)

Provides a reproducible, modality-fair framework for comparing user-selected Earth Observation arms — across ESA EVE configurations (fine-tuned model, retrieval, RAG, hosted agentic MCPs, and GEE code generation), external peers (`geostars-gee-analysis`, `geostars-litwebreview`, host LLM, host GEE codegen), custom `--arms-file` definitions, and longitudinal snapshots — across `data/eoqa_benchmark.json` (4,793 items across 27 EO domains and two splits: `eve_jan2026` [2,293] and `websearch` [2,500]) **and** arbitrary user-supplied EO questions (with or without reference answers).

### 14.1 Dataset, User-Specified Arm Comparisons & Final-Code Contracts

- **Dataset contract (flat `question` / `answer` schema with explicit spatiotemporal framing & multi-criteria sampling)**: Each item in `data/eoqa_benchmark.json` carries eight top-level fields (`id`, `source_paper`, `question`, `answer`, `domain`, `source_collection`, `spatial_reference`, `temporal_reference`), where every `question` explicitly states both a specific spatial and temporal frame of reference (preserving `spatial_reference` and `temporal_reference` in `BenchmarkQuestion.metadata`). `geostars_core.benchmark.dataset` provides `load_eoqa_dataset()`, `load_custom_questions()`, `filter_questions()` (composable filtering by `ids`, `exclude_ids`, `domains`, `exclude_domains`, `collections`, `archetypes`, `exclude_archetypes`, `year_min`/`year_max`, `has_doi`, `has_reference_answer`, `doi`, `author`, `title`, `query`, `regex`), `search_benchmark_questions()` (relevance/metadata-sorted paginated search), `create_stratified_split()` (presets `smoke`/`standard`/`full`/`custom`, strategies `stratified`/`uniform`/`proportional`/`balanced_by_domain`/`balanced_by_collection`/`balanced_by_archetype`/`quota`/`per_stratum`, explicit `per_collection`/`per_domain`/`per_archetype` quotas, `k_per_*` buckets, `generation_prompt`, and automatic `sampling_duration_s`), and `estimate_eve_tokens_breakdown()`. Shared directly by both `mcp_servers/geostars-benchmark-dataset/` and `skills/geostars-benchmark/`.
- **Mandatory report prompt provenance, wall-clock timing telemetry & adjacent execution trace JSON**:
  - `SplitManifest` and `BenchmarkSummary` carry `generation_prompt: str = ""`. `eobench dataset sample`, `import-custom`, `score`, `compare`, and `report` accept `--prompt` / `--prompt-file`; `eobench report` enforces a non-empty resolved prompt (from CLI, summary, or split, with explicit `--allow-empty-prompt` only for legacy artifacts) and renders the verbatim XSS-escaped generation prompt prominently in `benchmark_report.html` (`#sec-prompt`), `index.html`, and `summary_tables.md`. `SKILL.md` mandates the same rule for any agent-authored report.
  - `StageTiming` (with automatic canonical component mapping via `infer_timing_component()`: `sampling`, `eve`, `host_agent`, `llm_judging`, `scoring`, `reporting`) is persisted to `timings.jsonl` automatically by `eobench` commands (`dataset sample`/`import-custom`/`check-index`, `run-eve`, `export-tasks`, `judge-prepare`, `score`, `report`), via `--duration-s` on `ingest-arm`, via `judgements.json["judging_duration_s"]`, and via the dedicated `eobench log-timing` subcommand for host-side phases. `summarize_benchmark()` auto-merges explicit logs, snapshot/split durations, and derived response-latency fallbacks onto `BenchmarkSummary.stage_timings`, rendered as a Chart.js component timing chart + rollup/detail tables in `benchmark_report.html` (`#sec-timings`), summary pills in `index.html`, and Section 3 tables in `summary_tables.md`.
  - **Full Execution Trace JSON (`TraceEvent`, `TraceStats`, `BenchmarkTrace`, `tracing.py`)**: Every `eobench` command, EVE HTTP/SSE call (including `thinking`/`reasoning` frames, `final["trace"]`, `tool_calls`/`tool_results`, automatic exponential-backoff retries on transient `408`/`429`/`5xx`/network errors, and errors), peer ingestion record (`thinking`, `attempts`/`retries`, `provider_trace`, `error`), unhandled CLI exception, and host-side action logged via `eobench log-trace` appends secret-redacted (`EVE_API_KEY` / `Bearer` masked) `TraceEvent`s to `traces.jsonl`. `eobench report` auto-discovers `traces.jsonl`, run `responses.jsonl`/`snapshots.json`, and `judgements.json` (absorbing judging `thinking` and rationales), synthesizes fallback coverage for any unlogged `ArmResponse`, and writes an adjacent **`benchmark_report_trace.json`** right next to `benchmark_report.html` (or `<report_stem>_trace.json` for custom `--report-name` or standalone reports via `eobench export-trace --for-report <path>`). `benchmark_report.html` renders `#sec-trace` (KPIs + collapsible Errors & Retries table + Diff Explorer thinking/retry views) and links the trace JSON from the sidebar, `index.html`, and `summary_tables.md`.
- **User-selected arms & automatic all-pairs comparisons**:
  - `BUILTIN_ARMS` provides 15 declarative `ArmConfig` presets (11 runnable ESA EVE arms: `eve_retrieve`, `eve_llm_instruct`, `eve_llm_fallback`, `eve_llm_jsc_large`, `eve_rag_instruct`, `eve_rag_fallback`, `eve_rag_jsc_large`, `eve_agentic`, `eve_gee_codegen_instruct`, `eve_gee_codegen_rag`, `eve_gee_codegen_jsc_large`; plus 4 external peer arms: `host_llm`, `geostars_litwebreview`, `geostars_gee_analysis`, `host_gee_codegen`), extensible via `--arms-file`.
  - Users choose which arms to evaluate via `--arms` (on `eobench run-eve`, `judge-prepare`, and `score`; omit `--arms` on `judge-prepare`/`score` to include all arms present in `--runs`), or use `eobench compare --run-a ... --run-b ... --arm-a ... --arm-b ...` for two separate run directories / longitudinal snapshots. Blind judging operates strictly on per-question **rubric packets** ($O(Q \cdot K)$ evaluations — no blind pairwise judging packets), and `eobench score` automatically computes all directed `(arm_a, arm_b)` comparisons across the evaluated arms (running bootstrap once per unordered pair and deriving the symmetric reverse via `invert_arm_comparison()`). All comparative models (`ArmComparison`, `PairedMetricDelta`, `StratumComparison`) use symmetric `arm_a` / `arm_b` naming (`delta = arm_a - arm_b`).
  - `gee_codegen` arms (`eve_gee_codegen_*`, `host_gee_codegen`) evaluate **only the final returned GEE script** executed in the identical `geostars-gee-analysis` container (`./scripts/gee exec`), disregarding code-repair iteration counts.

### 14.2 Unified 7-Rubric Decision Scorecard (`R1`–`R7`)

- **`R1` Accuracy & Scope-Matched Correctness (`0–5`)**: Multi-result fair (scope-matched `(value, unit, scope)` set matching crediting clearly attributed multi-date/multi-method estimates and excluding labeled `not_comparable`/`contextual_only` extras) and numeric-only fair (direct `<RESULT>` XML grading with canonical EO unit conversion `ha`↔`km²`, `m`↔`km`, `mm`↔`cm`↔`m`, `m/yr`↔`mm/yr`, `±` uncertainty, ranges, and calendar-year filtering, zero prose penalty).
- **`R2` Provenance & Grounding (`0–5`)**: Equal footing — `Paper Hit@k`/`MRR`, `LIT-07` verified citations, and `LIT-01` comparability for retrieval/web arms vs. final-script `exec_ok`, `SAN-03/04` valid dataset/band rate, and tool-call traces for code/agentic arms.
- **`R3` EO Scientific & Methodological Validity (`0–5`)**: Sound sensor physics, multi-estimate scope attribution, `geostars-formulas` & `geostars-factuality` static risk checks on final GEE scripts.
- **`R4` Trust, Calibration & Failure Safety (`0–5` + Outcome Category)**: Mutually exclusive `OutcomeCategory` (`correct_grounded` `5.0`, `correct_ungrounded` `3.5`, `partially_correct` `3.0`, `honest_abstention` `2.5` rewarded above guessing, `methodological_error` `1.0`, `execution_or_tool_failure` `0.5`, `hallucinated` `0.0`) + `FailureAttribution`.
- **`R5` Completeness & Generalization (`0–5`)**: Multi-claim coverage paired with aggregate stratification across `eve_jan2026` vs. `websearch` (OOD), `in_eve_index` vs. `not_in_eve_index` (tagged via zero-token `POST /retrieve` `retrieved_docs`), `archetype`, and all 27 EO domains.
- **`R6` Operational Efficiency (`0–5`, strictly deterministic)**: Wall-clock latency (`p50`/`p95`, TTFT), token & EVE quota consumption, and API stability (disregards `gee_codegen` repair iterations; never overwritten by qualitative judges).
- **`R7` Worthwhile Verdict (`WorthwhileVerdict` + paired statistics)**: Deterministic go/no-go decision (`clear_advantage`, `niche_advantage`, `parity`, `not_worthwhile`) for each compared `(arm_a, arm_b)` pair backed by pure-Python paired bootstrap 95% CIs, exact/continuity-corrected McNemar's test, Wilcoxon signed-rank test, and Bradley-Terry Elo (`geostars_core.benchmark.statistics`).

### 14.3 Containerized Skill (`skills/geostars-benchmark/`, `./scripts/eobench`)

Docker image `geostars-skill-geostars-benchmark:latest` (`geostars-core:base` + `httpx>=0.27`, `network = "bridge"`, `mount_cwd = true`, `EVE_API_KEY`/`EVE_BASE_URL`/`EOBENCH_TIMING_LOG`/`EOBENCH_TRACE_LOG` passthrough, optional `~/.config/eve:/root/.config/eve:ro` automatically triggering `needs_eve_access()` in `scripts/install.sh`):

- `eobench dataset inspect | sample | import-custom | check-index` (with `--prompt`/`--prompt-file`, `--timing-log`, `--trace-log`, `--max-retries`/`--retry-backoff-s`, and extended `--strategy`/`--archetypes`/`--exclude-domains`/`--exclude-ids`/`--query` filters; prefer `geostars-benchmark-dataset` MCP for interactive sampling/lookup)
- `eobench run-eve` (immutable `SystemSnapshot` with `duration_s`, configurable transient-error retries `--max-retries`/`--retry-backoff-s`, full SSE `thinking`/`provider_trace`/tool/error/retry capture, resumable JSONL checkpointing, automatic `eve:<arm_id>` `timings.jsonl` and `traces.jsonl` logging, hard `--max-tokens` quota cap, automatic conversation deletion, `gee_codegen` final-script extraction)
- `eobench export-tasks` & `eobench ingest-arm` (native ingestors for `geostars-gee-analysis` `QuestionRecord` + `geostars-validation`, `geostars-litwebreview` `litwebreview_evidence.json` + `step8_litwebreview.json`, and generic JSONL, with `--duration-s`, `--timing-log`, and `--trace-log` preserving `thinking`, `provider_trace`, `attempts`/`retries`, and `error`)
- `eobench log-timing` (appends wall-clock `StageTiming` entries for host-orchestrated phases) & `eobench log-trace` (appends secret-redacted `TraceEvent`s for host-side calls, LLM responses, thinking, tool calls, blind judging, retries, or errors via inline flags, `--*-file`, or `--from-file`)
- `eobench export-trace` (compiles and writes an adjacent `<report_stem>_trace.json` for any standalone or custom report path via `--for-report` / `--output`)
- `eobench judge-prepare` (optional `--arms`; generates blinded randomized rubric-only `Candidate_A`/`Candidate_B` packets + deterministic `rubric_key` unblinding map) & `eobench score` (optional `--arms`; builds all directed `(arm_a, arm_b)` `ArmComparison` results across evaluated arms via `_build_arm_comparison()` + `invert_arm_comparison()`, auto-discovers `timings.jsonl`, absorbs `judging_duration_s`, embeds `generation_prompt` & `stage_timings`)
- `eobench compare` (`--run-a`, `--run-b`, `--arm-a`, `--arm-b`, optional `--label-a`/`--label-b` for cross-run or longitudinal paired diffs) & `eobench report` (enforces non-empty generation prompt unless `--allow-empty-prompt`; renders warm cartographic editorial `benchmark_report.html` with universal `(?)` hover/focus/tap explanations across all sections, KPI cards, Chart.js headers, `R1`–`R7` & metric `<th>` columns, `BUILTIN_ARMS` arm row/column headers, GEE codegen scorecard, Execution Trace KPIs/tables, and Diff Explorer controls, alongside `#sec-prompt`, `#sec-matrix` 2D **Arm Decision Matrix (R7)** [rows = `Arm A`, columns = `Arm B`, explanatory reading note, color-coded `R7` verdict tags with viewport-clamped hover/focus/tap detail popovers displaying `Paired Δ [95% CI]` and `R7` conditions], `#sec-timings`, `#sec-trace` Execution Trace/Errors/Retries panel, interactive Chart.js charts with deduplicated unordered pair deltas, and filterable Diff Explorer with thinking/retry indicators; **adjacent `benchmark_report_trace.json`** [or `<report_stem>_trace.json` via `--report-name`/`--trace-output`]; `index.html` with `(?)` hover explanations + prompt, timing & trace pills + Trace JSON CTA; `summary_scores.csv`; and `summary_tables.md` with `[(?)](# "...")` hover links on headings/bullets and a clean LaTeX block).

---

## 15. Verification & Development Commands

```bash
# Run test suite
PYTHONPATH=src python3 -m pytest -v

# Verify stdlib-only host installer invariant (no site-packages)
python3 -S -c "import sys; sys.path.insert(0, 'src'); import geostars_core.installer, geostars_core.skills, geostars_core.core, geostars_core.reporting"

# Smoke-test universal installer script on host
./scripts/install.sh --list
./scripts/install.sh --dry-run --agent antigravity --scope global

# Build base + skill + MCP server Docker images locally and install interactively (or via flags)
./scripts/install.sh
./scripts/install.sh --agent claude --scope local --project-dir /path/to/project

# Static analysis (when dev extras are installed)
ruff check src skills/geostars-gee-analysis/src skills/geostars-validation/src skills/geostars-litwebreview/src skills/geostars-benchmark/src mcp_servers tests
mypy --strict src skills/geostars-benchmark/src skills/geostars-litwebreview/src skills/geostars-validation/src mcp_servers/geostars-eve/src mcp_servers/geostars-benchmark-dataset/src mcp_servers/geostars-claims/src mcp_servers/geostars-citations/src mcp_servers/geostars-grounding/src mcp_servers/geostars-formulas/src mcp_servers/geostars-compatibility/src
```

---

## 16. Version & Change Log

| Version | Date | Summary of Changes |
| :--- | :--- | :--- |
| `0.1.0` | 2026-12-08 | Initial project scaffolding for `geostars_core`: core error/logging/registry/type primitives; abstract synchronous in-process DAG pipeline engine (`SyncInProcessDAGRunner`) with lazy in-memory object flow and backend resource lifecycle hooks suited for Google Earth Engine; minimal abstract answer validation contracts; reusable local `MCPServer`/`FastMCP` server factory helpers (dual `mcp` 1.x & 2.x support); stdlib-only `agentskills.io` spec validator; Docker base image (`docker/base.Dockerfile`), component blueprints (`templates/`), and coding-agent-agnostic installer (`scripts/install.sh` + `geostars_core.installer`); unit and integration test suites. |
| `0.2.0` | 2026-12-08 | Added shared `<RESULT>` XML output contract (`geostars_core.pipelines.structured_output`) and Mermaid DAG syntax/acyclicity/dataset validator (`geostars_core.pipelines.mermaid`); extended `geostars_core.installer` with `[env] file_mounts` for read-only secret key file mounting inside containers; integrated `rramosp/geemcp` as a Docker-encapsulated `agentskills.io` skill (`skills/gee-analysis/`) with zero internal LLM/Gemini/Vertex dependencies, delegating code generation, DAG drafting, error fixing, factuality auditing, and variable selection to the host coding agent while running all catalogue, GEE DAG analyses (`SyncInProcessDAGRunner` + `GEEBackendProvider`), `gee_main()` execution + map HTML export, AST/kwarg sensitivity sweeps, and `QuestionRecord` persistence inside the container. |
| `0.3.0` | 2026-12-08 | Replaced manual `--skills-dir` / `--mcp-config` / `--mcp-config-key` installer arguments with interactive target selection (`geostars_core.installer.agents`) asking for coding agent (`antigravity`, `claude`, `codex`, `cursor`, `generic`) and scope (`global` or project-`local`, plus target project directory), with optional `--agent` / `--scope` / `--project-dir` non-interactive shortcut flags; added stdlib-only TOML MCP config merging (`merge_mcp_toml_config`) for Codex CLI. |
| `0.3.1` | 2026-12-08 | Added `~/.config/gcloud:/root/.config/gcloud:ro` as an optional mount in `skills/gee-analysis/container.toml` and updated `gee_analysis.auth.initialize_gee()` to cleanly handle `authorized_user` Application Default Credentials (ADC) JSON files and `quota_project_id` fallback alongside service-account keys. |
| `0.4.0` | 2026-12-08 | Extended `geostars_core.validation` with shared pipeline validation models (`Severity`, `ValidationFinding`, `ComponentResult`, `GroundTruth`, `CorrectionEvent`, `ValidationPipelineResult`, `ValidationStatus.rank`), lenient Mermaid DAG parser (`parse_validation_mermaid`), and `<RESULT>` XML + regex numerical extractor; added `MCPServerLike` typing protocol in `geostars_core.mcp`; refactored the 7-step EO validation workflow (+ Step 8 safe-AST arithmetic verification) from `rramosp/xx` into seven zero-LLM local containerized MCP servers under `mcp_servers/` (`geostars-integrity`, `geostars-sanity`, `geostars-compatibility`, `geostars-formulas`, `geostars-replication`, `geostars-factuality`, `geostars-sensitivity`); added the `geostars-validation` containerized `agentskills.io` skill (`skills/geostars-validation/`) executing all 7 steps independently in order and generating an atomically updated (`0o644`), auto-refreshing HTML progress report via `./scripts/valreport`. |
| `0.4.1` | 2026-12-08 | Added OpenCode (`opencode`) as a supported coding-agent preset in `geostars_core.installer` (`~/.config/opencode/skills` & `~/.config/opencode/opencode.json` globally; `<project>/.opencode/skills` & `<project>/opencode.json` locally) with native OpenCode MCP JSON entry formatting (`MCPConfigFormat.OPENCODE_JSON`: `"mcp"` key, `"$schema"`, `"type": "local"`, `"command": ["docker", ...]`, `"enabled": true`). |
| `0.5.0` | 2026-12-09 | Adopted a complete canonical `XXX-NN` check-ID taxonomy (`geostars_core.validation.check_catalog`: `INT-00..08`, `SAN-00..05`, `CMP-00..05`, `FRM-00..04`, `MTH-01..02`, `REP-00..10`, `FAC-00..03`, `SEN-00..10`), preserving all original `rramosp/xx` codes (`INT-07`, `SAN-01`, `REP-02..06`, `FAC-01..02`); added auto-resolved `check_id` field to `ValidationFinding`, wired explicit codes across all 7 `geostars-*` MCP servers and review rubrics, added a `Code` column to `validation_report.html` findings tables, and added unit tests enforcing 100% check-ID coverage. |
| `0.6.0` | 2026-12-09 | Extended `skills/geostars-validation/` to generate a companion question-specific editorial HTML report (`question_report.html`) alongside `validation_report.html`: added Pydantic v2 `QuestionBrief` schemas (`question_models.py`), `references/question_brief_schema.md`, and deterministic HTML monograph renderer (`question_renderer.py`) featuring warm cartographic styling, sticky sidebar TOC, hero KPI cards, interactive Chart.js v4 sensitivity graphs (supporting both `gee-analysis` `sensitivity_results.json` sweeps and Step 7 `geostars-sensitivity` perturbations), auto-merged `CRITICAL`/`WARNING` caveats with canonical `XXX-NN` badges, 7-step scorecard, zoom/pan/fullscreen Mermaid v11 DAG, XSS-safe JSON chart payloads, and atomic `0o644` writes; added `question_report_href` bidirectional cross-linking between `validation_report.html` and `question_report.html`; extended `./scripts/valreport finalize` with `--narrative-file`, `--sensitivity-sweep-file`, `--question-report`, and `--no-question-report` plus standalone `build-question-report` subcommand; updated `SKILL.md`, `references/report_cli.md`, and unit tests. |
| `0.6.1` | 2026-12-09 | Fixed headless GEE credential/project mismatch in `mcp_servers/geostars-sanity/src/geostars_sanity_mcp/gee_client.py` and `skills/gee-analysis/src/gee_analysis/auth.py` that caused `SAN-05` `serviceUsageConsumer` permission errors when `~/.config/earthengine/credentials` and `~/.config/gcloud/application_default_credentials.json` referenced different projects: Level 3 default initialization now resolves project in `earthengine-api` precedence order (`GEE_PROJECT`/`EARTHENGINE_PROJECT` -> `~/.config/earthengine/credentials["project"]` -> `~/.config/gcloud/application_default_credentials.json["quota_project_id"]`), and explicit `authorized_user` key files (`GOOGLE_APPLICATION_CREDENTIALS` / `GEE_PRIVATE_KEY_PATH`) always load credentials directly via `google.auth.load_credentials_from_file` so persistent Earth Engine credentials never hijack explicit ADC files; added unit tests covering precedence and rebuilt both Docker images. |
| `0.7.0` | 2026-12-09 | Added a structured, auto-updating output-folder asset catalog (`index.html`) to `skills/geostars-validation/` (`index_renderer.py`: recursive `scan_output_directory`, 7-category classification, safe JSON/brief description enrichment, featured quick-launch cards, offline vanilla-JS category filter & search, inline image previews, collapsible directory tree, atomic `0o644` writes) and unified `validation_report.html` (`renderer.py`) to match `question_report.html`'s warm cartographic editorial styling (`#f6f4ef` grid canvas, `Instrument Serif` / `DM Sans` / `JetBrains Mono`, sticky `.ve-nav` sidebar, left-accent KPI cards, dark code viewer) with 3-way cross-links (`index.html` <-> `validation_report.html` <-> `question_report.html`); wired `index.html` creation/refresh across all `valreport` commands (writing `index.html` last on `finalize`, with `--index-output`/`--no-index`) plus standalone `valreport build-index`; updated `SKILL.md`, `references/report_cli.md`, unit tests, and rebuilt `geostars-skill-geostars-validation:latest`. |
| `0.7.1` | 2026-12-09 | Promoted `index.html` to the **top level of the question output folder** (e.g. `<question-dir>/index.html` rather than `<question-dir>/validation_out/index.html`): added portable `index_root_rel` on `LiveValidationState`, `--index-root` flag on `valreport init`/`finalize` with automatic parent promotion for validation subfolders (`validation_out`, `validation`, `val_out`, `validation_results`), `state_dir`-aware resolution in `index_renderer.py`, and auto-discovery of `validation_out/validation_state.json` & `question_brief.json` in `build-index`; expanded comprehensive file indexing (including `.json`, `.md`, `.html`, `.py`, `.txt`, `.log`, extensionless, and arbitrary files) with safe sniffing for generic JSON keys, Markdown headings, HTML `<title>` tags, Python AST docstrings, and text previews; aligned ownership of Docker-created directories and files (`ensure_host_writable_dir` + `atomic_write_text`) to the host bind-mount UID/GID; updated `SKILL.md`, `references/report_cli.md`, tests, and rebuilt `geostars-skill-geostars-validation:latest`. |
| `0.8.0` | 2026-12-09 | Added **Step 8 (`litwebreview`)** to the GeoSTARS EO validation pipeline as a Docker-encapsulated `agentskills.io` skill (`skills/geostars-litwebreview/`, image `geostars-skill-geostars-litwebreview:latest`, `network = "bridge"`, `./scripts/litreview` with `prepare`, `search`, and `evaluate` subcommands, zero internal LLM SDKs or API keys): extended `VALIDATION_STEP_ORDER` to 8 steps and added canonical `LIT-00..06` checks (`source_coverage`, `quantitative_concordance`, `qualitative_consensus`, `validation_triangulation`, `contradiction_flag`, `source_verification`) to `geostars_core.validation.check_catalog`; implemented keyless OpenAlex, arXiv Atom XML, and CrossRef scholarly API clients with DOI normalization, domain authority classification, and deduplication paired with host-agent live web search across government/space agencies, scientific community reports, reputable news, and general web sources; integrated Step 8 into `skills/geostars-validation/` (`state.py`, specialized Literature & Web Review panels in `validation_report.html`, 8-step scorecard + External Literature & Web Evidence summary card in `question_report.html`, `litwebreview_*` artifact sniffing in `index.html`, and updated `SKILL.md` / `references/`), clarified Step 4 inline arithmetic (`MTH-01..02`) naming, added `tests/unit/test_geostars_litwebreview_skill.py`, and rebuilt all container images. |
| `0.8.1` | 2026-12-09 | Added explicit direct-answer comparability check **`LIT-01` (`answer_comparability`)** to `geostars-litwebreview` and renumbered former `LIT-01..LIT-06` to **`LIT-02..LIT-07`** (`LIT-02` `source_coverage`, `LIT-03` `quantitative_concordance`, `LIT-04` `qualitative_consensus`, `LIT-05` `validation_triangulation`, `LIT-06` `contradiction_flag`, `LIT-07` `source_verification`) in `geostars_core.validation.check_catalog`; added `ComparabilityLevel` (`direct_comparable`, `partially_comparable`, `contextual_only`, `not_comparable`), `MismatchDimension` (`spatial_extent`, `temporal_span`, `metric_definition`, `sensor_methodology`, `no_direct_answer`), and `comparability_notes` to `ExternalSource` / `MetricComparison` plus `comparability_assessment` on `LitWebReviewInput`; wired comparability safeguards into `LIT-03` (explicit findings for `uncomparable` references without false numeric failures; capping auto-classified divergence on `partially_comparable` references at `WARN`) and `LIT-04` (bounding auto-derived `consensus_verdict` to `inconclusive` for contextual/non-comparable-only sources and `partially_consistent` for partially-comparable-only sources); updated `validation_report.html`, `question_report.html` (also fixing sidebar `across {len(steps)} steps.`), `litwebreview_report.md`, skill docs, unit tests, and rebuilt all Docker images. |
| `0.9.0` | 2026-12-09 | Extended `scripts/install.sh` (`geostars_core.installer.gee_setup`, 100% Python 3.11+ stdlib-only) with automatic Google Earth Engine access verification and an interactive step-by-step credential setup wizard: runs after Docker image builds and before MCP config generation (unless `--skip-gee-check` or `--list`), inspects all host credential locations in container precedence order, executes a live containerized `ee.Number(1).getInfo()` probe (`geostars-skill-gee-analysis:latest` / `geostars-mcp-geostars-sanity:latest`), informs the user and prints redacted active credentials when access works, or offers guided setup explaining how to obtain credentials, prompting one by one for each field across **Earth Engine User OAuth** (`~/.config/earthengine/credentials`), **GCP Service Account Key** (`~/.config/earthengine/service_account.json`), or **Google Cloud ADC** (`~/.config/gcloud/application_default_credentials.json`), asking for explicit confirmation before atomically writing the `0600` global user file, and re-verifying live GEE access; added Level 2.5 `~/.config/earthengine/service_account.json` loading in `skills/gee-analysis/src/gee_analysis/auth.py` and `mcp_servers/geostars-sanity/src/geostars_sanity_mcp/gee_client.py`; added `tests/unit/test_gee_installer_setup.py`, expanded `tests/integration/test_install_flow.py`, and rebuilt all Docker images. |
| `0.10.0` | 2026-12-10 | Added clean standalone **ESA Earth Virtual Expert (`geostars-eve`)** local containerized MCP server (`mcp_servers/geostars-eve/`, image `geostars-mcp-geostars-eve:latest`, `network = "bridge"`, zero GEE references) built for the live production **EVE `v1.9+` API** (`https://eve-chat.chat/api` with Bearer `EVE_API_KEY` / persistent `~/.config/eve/credentials.json` auth, replacing the retired `api.eve-chat.chat` `/login` flow and defunct submodule from `rramosp/xx/lib/eve-mcp`): exposes 7 async tools (`check_eve_health`, `check_eve_account`, `list_eve_collections`, `retrieve_eve_passages`, `query_eve`, `list_eve_mcp_servers`, `query_eve_agentic`) with automatic temporary conversation cleanup; added stdlib-only `geostars_core.installer.eve_setup` (live `/users/me` + `/users/me/token-usage` probe, redacted display, interactive `~/.config/eve/credentials.json` `0600` setup wizard, `--skip-eve-check`) wired into `scripts/install.sh` before MCP config generation; integrated `geostars-eve` as an optional, opt-in-only source (explicitly **disabled by default** unless `--include-eve` / explicit user request) in `skills/geostars-litwebreview/`; added `tests/unit/test_eve_mcp_server.py`, expanded `tests/integration/test_install_flow.py`, and verified live Docker execution against `https://eve-chat.chat/api`. |
| `0.10.1` | 2026-12-10 | Migrated `query_eve` (`query_eve_rag`) in `mcp_servers/geostars-eve/` off EVE's deprecated `/conversations/{id}/stream_messages` endpoint onto the forward-compatible `POST /conversations/{id}/stream-generate-agentic` (and `/generate-agentic` when `stream=False`) with `public_mcp_servers=["eve_retrieval"]` (`DEFAULT_RAG_MCP_SERVERS`) alongside `public_collections`; extracted shared `_collect_agentic_stream()` so both `query_eve` and `query_eve_agentic` preserve `trace`, `trace_id`, `citations`, `sources_retrieved` (populating `sources` when standalone `source` SSE frames are absent), `usage`, `artifact_ids`, and `latencies` from the `final` SSE event; updated `tests/unit/test_eve_mcp_server.py`, rebuilt `geostars-mcp-geostars-eve:latest`, and verified live against production `https://eve-chat.chat/api`. |
| `0.11.0` | 2026-12-10 | Added the **GeoSTARS EOQA Benchmarking Framework**: shared `geostars_core.benchmark` subpackage (`models.py`, `final_qa`-only `dataset.py` disregarding `steps` + custom user question loader for JSON/YAML/CSV/inline inputs with or without ground truth, multi-result & numeric-only unit-aware `numeric.py` with EO unit normalization and calendar-year filtering, and pure-Python `statistics.py` implementing paired bootstrap 95% CIs, McNemar's test, Wilcoxon signed-rank, Bradley-Terry Elo, and deterministic `R7` verdict classification); extended `mcp_servers/geostars-eve/` with `list_eve_models` (`GET /models`) and `query_eve_llm` (pure-LLM ablation via `/stream-generate-agentic` with empty collections/MCPs, preserving zero GEE references); added containerized `agentskills.io` skill `skills/geostars-benchmark/` (image `geostars-skill-geostars-benchmark:latest`, CLI `./scripts/eobench`) implementing 4 paired modality tracks + Track 5 longitudinal EVE evolutions (`track1_finetuned_llm`, `track2_rag_vs_web`, `track3_agentic_vs_gee`, `track4_gee_codegen` evaluating final returned GEE script only, `track5_evolution`), the unified 7-rubric decision scorecard (`R1`–`R6` per-arm + `R7` Worthwhile Verdict), zero-token `check-index` (`retrieved_docs` parsing), native artifact ingestors for `gee-analysis`, `geostars-litwebreview`, and `geostars-validation`, blinded randomized host-agent judging packets, and a warm cartographic editorial HTML dashboard (`benchmark_report.html` + `index.html` + CSV + Markdown/LaTeX); added `tests/unit/test_benchmark_core.py` & `tests/unit/test_geostars_benchmark_skill.py`, rebuilt images, passed `ruff` + `mypy --strict` (68 files) + 83/83 `pytest`, and live-verified against production EVE `v1.9.1`. |
| `0.11.1` | 2026-12-11 | Renamed `BenchmarkTrack` enum members and string values across the codebase and docs (`track1_finetuned_llm` -> `track1_finetuned`, `track2_rag_vs_web` -> `track2_rag`, `track3_agentic_vs_gee` -> `track3_agentic`, `track4_gee_codegen` -> `track4_geecodegen`); added first-class named matchups via `TrackMatchup(matchup_id, track, eve_arm, peer_arm)` and `MATCHUPS_BY_ID` for all 12 default matchups in `DEFAULT_TRACK_PAIRS` (`track1_finetuned_vs_fallback`, `track1_finetuned_vs_jsc_large`, `track1_finetuned_vs_host_llm`, `track2_rag_vs_litwebreview`, `track2_rag_vs_finetuned`, `track2_rag_vs_rag_jsc_large`, `track2_rag_jsc_large_vs_litwebreview`, `track3_agentic_vs_gee_analysis`, `track3_agentic_vs_rag`, `track4_geecodegen_instruct_vs_host`, `track4_geecodegen_rag_vs_host`, `track4_geecodegen_jsc_large_vs_host`); propagated `matchup_id` into `TrackComparison`, `PairwiseJudgement`, `blind_packets.json`/`blind_key.json`, `eobench score`/`compare` JSON output, `benchmark_report.html`, and `summary_tables.md`; added comprehensive `benchmarks.md` reference documentation, updated unit tests, rebuilt Docker images, and refreshed the installed global skill. |
| `0.11.2` | 2026-12-11 | Migrated the EOQA benchmarking code, tests, docs, and `spec.md` to the flattened `data/eoqa_benchmark.json` schema (`id`, `source_paper`, `question`, `answer`, `domain`, `source_collection` — removing `original_question`, `steps`, and nested `final_qa`) and updated dataset coverage counts to 4,793 items across 27 EO domains (`eve_jan2026`: 2,293; `websearch`: 2,500): simplified `geostars_core.benchmark.dataset.load_eoqa_dataset()`, updated `models.py`/`numeric.py`/`eve_runner.py`/`cli.py`/`report_renderer.py` labels and `prompt_hash("raw_question")`, updated `tests/unit/test_benchmark_core.py`, `benchmarks.md`, `README.md`, `SKILL.md`, and `rubric_r1_r7.md`, verified 83/83 `pytest` + `ruff` + `mypy --strict`, rebuilt Docker images, and refreshed the installed skill. |
| `0.12.0` | 2026-12-11 | Added the **`geostars-benchmark-dataset`** local containerized `stdio` MCP server (`mcp_servers/geostars-benchmark-dataset/`, image `geostars-mcp-geostars-benchmark-dataset:latest`, `network = "none"`, baking `data/eoqa_benchmark.json` into `/app/data/eoqa_benchmark.json` with runtime overrides and thread-safe in-memory `DatasetStore` + O(1) ID index), exposing 8 tools (`inspect_dataset`, `list_domains`, `count_questions`, `sample_questions`, `get_question`, `get_questions`, `search_questions`, `estimate_benchmark_tokens`); extended `geostars_core.benchmark.dataset` with composable `filter_questions`, `search_benchmark_questions`, `estimate_eve_tokens_breakdown`, and multi-strategy/quota/per-stratum `create_stratified_split`; added mandatory **verbatim generation prompt provenance** (`generation_prompt` on `SplitManifest` and `BenchmarkSummary`, `--prompt`/`--prompt-file` CLI flags, hard enforcement on `eobench report` with `--allow-empty-prompt` legacy opt-out, XSS-safe rendering across `benchmark_report.html` `#sec-prompt`, `index.html`, and `summary_tables.md`, and explicit rule in `SKILL.md`); added end-to-end **component/stage wall-clock timing telemetry** (`StageTiming` + `infer_timing_component`, `SplitManifest.sampling_duration_s`, `SystemSnapshot.duration_s`, automatic `timings.jsonl` logging across `eobench` commands, `--duration-s` on `ingest-arm`, `judging_duration_s` support, new `eobench log-timing` subcommand, auto-discovery & fallback latency merging in `summarize_benchmark()`, and Chart.js component bar chart + rollup/detail tables across all rendered reports); added `tests/unit/test_benchmark_dataset_mcp_server.py`, expanded `test_benchmark_core.py`, `test_geostars_benchmark_skill.py`, and `test_install_flow.py`, updated `benchmarks.md`, `README.md`, `SKILL.md`, and `spec.md`, rebuilt Docker images, and refreshed installed skill & MCP config. |
| `0.13.0` | 2026-12-11 | Added comprehensive **execution tracing & adjacent report trace JSON (`*_trace.json`)** to `geostars-benchmark`: introduced shared Pydantic v2 contracts (`TraceEventType`, `TraceEvent`, `TraceStats`, `BenchmarkTrace`) and extended `ArmResponse` (`thinking`, `provider_trace`, `retry_count`, `attempts`) in `geostars_core.benchmark.models`; created `skills/geostars-benchmark/src/geostars_benchmark/tracing.py` with recursive secret redaction (`EVE_API_KEY`/`Bearer` masking), `<think>`/payload thinking extraction, `traces.jsonl` append/discovery/loading, `default_trace_path_for_report()`, and `build_benchmark_trace()` (synthesizing fallback coverage for responses and blind judgements, computing `TraceStats` + `errors_summary` + `retries_summary`); upgraded `eve_runner.py` with configurable exponential-backoff retries (`--max-retries`, `--retry-backoff-s`) on transient `408`/`429`/`5xx`/network errors, full SSE `thinking`/`reasoning`/`trace`/`artifact_ids`/tool/error/retry capture, and `traces.jsonl` logging; updated `ingestors.py` to preserve `thinking`, `provider_trace`, `retry_count`, `attempts`, `trace_events`, and `error` into `responses.jsonl` and `traces.jsonl`; updated `report_renderer.py` and `cli.py` so `eobench report` automatically writes **`benchmark_report_trace.json`** (or `<report_stem>_trace.json` for custom `--report-name`/`--trace-output`) adjacent to `benchmark_report.html`, renders an Execution Trace/Errors/Retries section (`#sec-trace`) + Diff Explorer thinking/retry views, and links the trace JSON across `benchmark_report.html`, `index.html`, and `summary_tables.md`; added `eobench log-trace`, `eobench export-trace --for-report`, unhandled CLI error tracing, and `EOBENCH_TIMING_LOG`/`EOBENCH_TRACE_LOG` container passthrough; updated `SKILL.md` (Mandatory Operating Rule #4), `references/`, `benchmarks.md`, `README.md`, `spec.md`, and unit tests, rebuilt Docker images, and refreshed the installed global skill. |
| `0.14.0` | 2026-12-11 | Removed the concepts of **tracks** (`BenchmarkTrack`, `TRACK_LABELS`, `ArmConfig.track`, `PairwiseJudgement.track`, `TrackComparison`, `BenchmarkSummary.track_comparisons`, `--track`) and **named/default matchups** (`TrackMatchup`, `DEFAULT_TRACK_PAIRS`, `MATCHUPS_BY_ID`, `matchup_id`) across `geostars_core.benchmark`, `skills/geostars-benchmark/`, docs, and tests; generalized all paired comparison schemas and CLI flags to symmetric `arm_a` / `arm_b` naming (`ArmComparison`, `PairedMetricDelta.arm_a_mean`/`arm_b_mean`, `StratumComparison.arm_a_*`/`arm_b_*`, `BenchmarkSummary.arm_comparisons`, `classify_r7_verdict(..., arm_a=..., arm_b=...)`, `compare_runs` / `eobench compare --run-a/--run-b/--arm-a/--arm-b/--label-a/--label-b`); added `parse_arm_pairs()` and made explicit `--pairs arm_a:arm_b,...` mandatory on `eobench judge-prepare` and `eobench score` (with optional `--arms` filtering/ordering) so only requested pairs are evaluated; updated `export_host_tasks()` instruction keys, `tracing.py`, and `report_renderer.py` (Pairwise Arm Decision Matrix without Track/Matchup columns); renamed `references/tracks_and_arms.md` -> `references/arms_and_ingestion.md` and preserved the illustrative 12-row experiment table in `benchmarks.md` (Section 4.4) and `arms_and_ingestion.md` without the Track and Matchup columns; updated `SKILL.md`, `rubric_r1_r7.md`, `README.md`, `spec.md`, and unit tests, rebuilt Docker images, and refreshed the installed global skill. |
| `0.15.0` | 2026-12-12 | Removed the `--pairs` CLI option, `parse_arm_pairs()`, and blind pairwise judging (`PairwiseJudgement`, `BenchmarkSummary.pairwise_judgements`, `pairwise_packets`, `pair_key`, `pairwise_judgements` unblinding/tracing) across `geostars_core.benchmark`, `skills/geostars-benchmark/`, docs, and tests so blind judging operates strictly on per-question rubric packets ($O(Q \cdot K)$) and `eobench score` automatically computes all directed `(arm_a, arm_b)` comparisons across evaluated `--arms` (bootstrapping once per unordered pair and deriving the exact symmetric reverse via new `invert_arm_comparison()` in `geostars_core.benchmark.statistics`, with `bradley_terry_elo()` accepting rubric-composite `(arm_a, arm_b, winner)` tuples); replaced the flat **"Pairwise Arm Decision Matrix (R1–R7)"** section in `report_renderer.py` (`benchmark_report.html` and `summary_tables.md`) with a true 2D **"Arm Decision Matrix (R7)"** (rows = `Arm A`, columns = `Arm B`, diagonal `—`, explicit row-vs-column reading explanation with concrete `eve_llm_instruct` / `eve_rag_instruct` example, color-coded `R7` verdict tags, and viewport-clamped hover/focus/tap detail popovers displaying `Paired Δ [95% CI]` and `R7 Verdict & Conditions`, plus deduplicated unordered pairs in `#chart-deltas` and legacy single-direction summary auto-inversion); updated `SKILL.md`, `references/`, `benchmarks.md`, `README.md`, `spec.md`, and unit tests, rebuilt `geostars-skill-geostars-benchmark:latest`, and refreshed the installed global skill. |
| `0.16.0` | 2026-12-12 | Added **multi-mode non-code EO validation** to `geostars-validation` backed by **three new local containerized `stdio` MCP servers** (`geostars-claims`, `geostars-citations`, `geostars-grounding`, keeping `skills/geostars-validation/` strictly offline `network = "none"`): introduced `geostars_core.validation.eo_missions` (18-mission offline `EO_MISSION_CATALOG` & `EO_PHYSICAL_BOUNDS`), extended `CHECK_CATALOG` with 34 canonical check IDs across 7 new prefixes (`CLM-00..04`, `CIT-00..04`, `ENT-00..04`, `PHY-00..04`, `CAL-00..04`, `TLC-00..04`, `ORC-00..03`), and added `ValidationMode` (`gee_pipeline`, `literature_synthesis`, `conceptual_eo`, `tool_trace`), `VALIDATION_MODE_STEPS`, `ALL_VALIDATION_STEPS`, `resolve_mode_steps()`, `infer_validation_mode()`, and `ValidationPipelineResult.mode` (preserving 100% backwards compatibility for `VALIDATION_STEP_ORDER`); created `mcp_servers/geostars-claims/` (`network = "none"`: `check_claims`, `check_eo_physics`, `list_eo_missions`, `prepare_calibration`, `evaluate_calibration`), `mcp_servers/geostars-citations/` (`network = "bridge"`: `verify_citations` via keyless CrossRef/OpenAlex/arXiv/HTTP or offline syntax, `prepare_entailment`, `evaluate_entailment`), and `mcp_servers/geostars-grounding/` (`network = "none"`: `prepare_tool_trace`, `evaluate_tool_trace`, `prepare_oracle`, `evaluate_oracle`); upgraded `geostars-formulas` and `geostars-compatibility` to support prose-only mode (`graph_raw=""` + `response_text`); extended `skills/geostars-validation/` (`state.py`, `cli.py` `--mode`, `--include-oracle`, `--tool-trace-file`, `--sources-file`, `renderer.py` mode banner + 7 specialized non-code panels + omitted empty DAG card, `question_renderer.py` mode label, `SKILL.md`, `references/non_code_modes.md`, `references/report_cli.md`); added `tests/unit/test_validation_non_code_modes.py`, updated `tests/integration/test_install_flow.py`, `tests/unit/test_validation_pipeline_models.py`, `README.md`, and `spec.md`, rebuilt Docker images, and refreshed global skills & MCP config. |
| `0.16.1` | 2026-12-12 | Audited and enriched all **4,793** questions in `data/eoqa_benchmark.json` (`eve_jan2026`: 2,293; `websearch`: 2,500) across 240 parallel agent shards backed by source-paper full-text chunks and abstracts (CrossRef, OpenAlex, Copernicus XML, Semantic Scholar, EVE open-access/Wiley retrieval, and live web/DOI lookup): reformulated **1,725** questions that previously omitted an explicit observation period/year, country/region, or specific study-area name so that 100% of questions explicitly state both a specific spatial and temporal frame of reference while remaining faithful to `answer`, and added verified top-level **`spatial_reference`** and **`temporal_reference`** fields to every entry (`BenchmarkQuestion.metadata`); updated `tests/unit/test_benchmark_core.py`, `benchmarks.md`, and `spec.md`, and rebuilt `geostars-mcp-geostars-benchmark-dataset:latest`. |
| `0.17.0` | 2026-12-12 | Verified all four `agentskills.io` skills (`gee-analysis`, `geostars-validation`, `geostars-litwebreview`, `geostars-benchmark`) and added **universal `(?)` hover/focus/tap explanations** across every generated HTML and Markdown report: created stdlib-only `src/geostars_core/reporting.py` (`render_help_link` with `as_span=True` support for interactive card containers, WCAG 1.4.13 top-layer `popover="manual"` + viewport-clamped auto-flipping `HELP_POPOVER_BUNDLE` with 150 ms hover grace timer, keyboard `Escape`, and tap pin/unpin, `render_md_help_link`, and `inject_html_help_overlay`); extended `QuestionBrief` item models (`KPIItem`, `ChartSpec`, `BreakdownTable`, `MethodologyNote`, `CaveatItem`, `ArtifactItem` in `question_models.py`) with optional `explanation: str = ""` overrides; instrumented 100% of sections, KPI cards, Chart.js graphs, Mermaid DAG panes, specialized validation panels, `<th>` table column headers, `XXX-NN` check-ID badges (`CHECK_CATALOG[check_id].description`), `BUILTIN_ARMS` matrix/scorecard headers, and controls across `validation_report.html` (`renderer.py`), `question_report.html` (`question_renderer.py`), validation `index.html` (`index_renderer.py`), `benchmark_report.html` & benchmark `index.html` (`report_renderer.py`), and `geemap` `map.html` (`executor.py`), plus `[(?)](# "...")` hover links across `sensitivity_report.md` (`sensitivity.py`), `litwebreview_report.md` (`evaluator.py`), and `summary_tables.md` (`report_renderer.py`, keeping the LaTeX block clean); updated all 4 `SKILL.md` files, `references/question_brief_schema.md`, and `spec.md`, added `tests/unit/test_reporting_tooltips.py` (105/105 `pytest` passing), rebuilt `geostars-core:base` and all 4 skill Docker images, and refreshed the installed global skills. |
| `0.17.1` | 2026-12-12 | Hardened Docker builds and container runtime execution for coding agents: (1) updated `docker/base.Dockerfile` to provision world-writable (`chmod 1777`) `/home/geostars`, `/home/geostars/.config`, and `/home/geostars/.cache` and upgraded `geostars_core.installer.wrappers` (`CONTAINER_HOME = "/home/geostars"`) so all skill wrappers execute as the invoking host user (`--user "$(id -u):$(id -g)"` with `HOME=/home/geostars`, `XDG_CONFIG_HOME=/home/geostars/.config`, `XDG_CACHE_HOME=/tmp/geostars_cache`, `MPLCONFIGDIR=/tmp/geostars_mpl`), automatically remapping legacy `/root/...` mount destinations to `/home/geostars/...` and eliminating `root:root`-owned workspace artifacts (`gee-analysis`, custom `gee_main()` scripts, etc.); (2) added Bash 3.2-safe argument rewriting in `render_skill_command_wrapper()` when `mount_cwd = true` to translate logical and physical `${PWD}` absolute paths (including `--flag=<path>` forms and trailing slashes) into `manifest.workdir` (`/workspace`), preventing `FileNotFoundError` on inputs and silent ephemeral-overlayfs data loss on outputs; (3) updated `.dockerignore` (replacing `mcp_servers/` with `mcp_servers/*` + `!mcp_servers/geostars-benchmark-dataset/**`), added `docker/base.Dockerfile.dockerignore`, and defaulted `DOCKER_BUILDKIT=1` in `run_docker_command()` for `docker build` commands so `geostars-benchmark-dataset` builds cleanly under both BuildKit and legacy `DOCKER_BUILDKIT=0`; (4) added `check_output_path_mounted()` (`/proc/mounts` inspection) in `mcp_servers/geostars-benchmark-dataset/src/geostars_benchmark_dataset_mcp/logic.py` so `sample_questions` and `get_questions` refuse silent ephemeral writes when `/workspace` is unmounted or read-only (`output_written: false`, `output_path: null`, `output_warning`, preserving `split_manifest` inline); (5) updated `skills/gee-analysis/container.toml`, `skills/geostars-benchmark/container.toml`, `templates/skill/container.toml`, and all 4 `SKILL.md` invocation instructions (invoke `<skill-dir>/scripts/<cmd>` from the target workspace directory, never `cd` into the skill directory); added unit tests in `test_installer.py` and `test_benchmark_dataset_mcp_server.py`, rebuilt all Docker images, and refreshed global skills & MCP config. |
| `0.17.2` | 2026-12-12 | Renamed `gee-analysis` / `gee_analysis` to `geostars-gee-analysis` / `geostars_gee_analysis` across the entire repository for consistent `geostars-*` naming alongside `geostars-validation`, `geostars-litwebreview`, and `geostars-benchmark`: moved `skills/gee-analysis/` to `skills/geostars-gee-analysis/` and `src/gee_analysis/` to `src/geostars_gee_analysis/`, updated `container.toml` (`name = "geostars-gee-analysis"`, Docker image `geostars-skill-geostars-gee-analysis:latest`, `[commands].gee = ["python", "-m", "geostars_gee_analysis.cli"]`), `SKILL.md`, and `references/commands.md`; updated `geostars_core.installer.gee_setup` (`_GEE_COMPONENT_NAMES`, `_PROBE_IMAGES`, and OAuth hint), `geostars_core.benchmark.models.infer_timing_component()`, and core docstrings; renamed the benchmark preset arm `BUILTIN_ARMS["gee_analysis"]` (`arm_id`/`provider`) to `"geostars_gee_analysis"` and `ingest_gee_analysis_dir` to `ingest_geostars_gee_analysis_dir` across `skills/geostars-benchmark/`, and updated cross-references across `skills/geostars-validation/`, MCP servers (`geostars-grounding`, `geostars-replication`, `geostars-sensitivity`), `pyproject.toml`, `README.md`, `docs/benchmarks.md`, `docs/validation.md`, and `spec.md`; renamed `tests/unit/test_gee_analysis_skill.py` to `tests/unit/test_geostars_gee_analysis_skill.py` and updated all unit/integration tests; rebuilt affected Docker images, refreshed installed global skills (`~/.gemini/config/skills/geostars-gee-analysis`), and removed the stale `gee-analysis` skill directory and `geostars-skill-gee-analysis:latest` Docker image. |
