---
layout: default
title: Home
kicker: GeoSTARS Documentation
nav_id: home
---

# `geostars_core` Documentation

Modular Python foundation for Earth Observation (EO) geospatial analysis workflows, multi-mode answer validation, [Agent Skills](https://agentskills.io/)-compatible containerized skills, and local containerized Model Context Protocol (MCP) servers.

All skills and MCP servers run inside locally built Docker containers with **zero internal LLM SDKs or API keys** — all reasoning, DAG design, code generation, iterative error-fixing, and semantic auditing are owned by the host coding agent, while containers handle deterministic execution, Earth Engine queries, validation scoring, and report generation.

---

## Documentation & Interactive Examples

### Reference Documents

| Document | Description |
| :--- | :--- |
| [**Multi-Mode Validation Reference**](validation.md) | Architecture, all four validation modes (`gee_pipeline`, `literature_synthesis`, `conceptual_eo`, `tool_trace`, plus `--mode auto` and `--include-oracle`), complete catalog of 96 canonical checks (`CHECK_CATALOG`) across 15 components, and `./scripts/valreport` CLI / HTML bundle guide. |
| [**EOQA Benchmarking Reference**](benchmarks.md) | `geostars-benchmark` (`./scripts/eobench`) architecture, EOQA dataset & custom question sampling, all 15 built-in arms, illustrative experiments, unified `R1`–`R7` scorecard with 2D Arm Decision Matrix, blinded judging protocol, and timing/trace telemetry. |
| [**Technical Specification**](spec.md) | Complete reproducible specification of `geostars_core`, architectural invariants, repository layout, shared interfaces, Docker/installer contracts, and version changelog. |

### Interactive Example Folders

| Example Folder | Primary Entry Points | What It Contains |
| :--- | :--- | :--- |
| **100-Question Multi-Arm EOQA Benchmark**<br>`example_benchmark_100_questions/` | [Benchmark Report](example_benchmark_100_questions/benchmark_report.html) · [Asset Index](example_benchmark_100_questions/index.html) · [Summary Tables](example_benchmark_100_questions/summary_tables.md) | Full benchmark run on 100 balanced EOQA questions (`50 eve_jan2026` + `50 websearch`) comparing 8 arms (`eve_llm_instruct`, `eve_llm_fallback`, `eve_rag_instruct`, `eve_rag_fallback`, `eve_agentic`, `host_llm`, `geostars_litwebreview`, `geostars_gee_analysis`) with `R1`–`R7` scores, paired statistics, timings, and adjacent execution trace JSON. |
| **Single-Question Deep Dive (`q0005`: 15 Arms × 4 Modes)**<br>`example_question_benchmark_and_validation_q0005/` | [Master Portal](example_question_benchmark_and_validation_q0005/index.html) · [15-Arm Benchmark Report](example_question_benchmark_and_validation_q0005/benchmark/benchmark_report.html) · [Summary Report](example_question_benchmark_and_validation_q0005/summary_report.md) | All 15 built-in benchmark arms evaluated on EOQA record `q0005` (March 2018 Hrvatska Kostajnica landslide, Croatia), with every arm's answer audited across all 4 GeoSTARS validation modes (`gee_pipeline`, `literature_synthesis`, `conceptual_eo`, `tool_trace`) for 60 cross-linked validation & question reports. |

---

## Overview (`README` Summary)

### Core Python Capabilities

- **`geostars_core.pipelines`**: Synchronous in-process DAG execution engine carrying lazy in-memory backend objects (e.g., Google Earth Engine handles), lifecycle hooks, dry-run validation, `<RESULT>` XML output parsing, and Mermaid DAG validation.
- **`geostars_core.validation`**: Abstract validation contracts (`QuestionSpec`, `CandidateAnswer`, `AnswerValidator`, `ValidationRunner`, `ValidationReport`), shared pipeline models (`ComponentResult`, `ValidationFinding`, `GroundTruth`, `ValidationPipelineResult`), canonical `XXX-NN` `CHECK_CATALOG`, lenient Mermaid DAG parsing, and `<RESULT>` XML + regex numerical extraction.
- **`geostars_core.mcp`**: Reusable local MCP server bootstrap helpers (`MCPServer` / `FastMCP` factory supporting `mcp` 1.x & 2.x, typed `MCPServerLike` protocol, `stdio` & `streamable-http` CLI, and stderr-only logging guard).
- **`geostars_core.skills`**: Zero-dependency [agentskills.io](https://agentskills.io/) frontmatter parser and spec validator.
- **`geostars_core.installer` & `scripts/install.sh`**: Coding-agent-agnostic installer using only Docker and stock Python 3.11+ on the host to build local images, install container-executing skill wrappers, and write native MCP configs.

---

### Provided Containerized Skills (`skills/`)

All four skills conform to [agentskills.io](https://agentskills.io/) and install container-executing Bash wrappers under `scripts/`.

| Skill | Wrapper | Network | Summary |
| :--- | :--- | :--- | :--- |
| **`geostars-gee-analysis`** | `./scripts/gee` | `bridge` | Google Earth Engine discovery & execution: catalog/STAC metadata & imagery availability (`catalogue`), 7 prebuilt DAG-backed raster operations (`analyze`), AST-checked headless `gee_main()` execution with `<RESULT>` XML & interactive `geemap.Map` HTML exports (`exec`), Mermaid DAG validation (`dag validate`), deterministic parameter sensitivity sweeps (`sensitivity`), and `QuestionRecord` persistence (`record`). Supports service-account keys, gcloud ADC, and default EE credentials. |
| **`geostars-validation`** | `./scripts/valreport` | `none` | Multi-mode EO validation orchestrator (`gee_pipeline`, `literature_synthesis`, `conceptual_eo`, `tool_trace`, `--mode auto`, optional `--include-oracle`). Produces a cohesively styled, 3-way cross-linked warm editorial HTML bundle: live-updating `validation_report.html`, scientific monograph `question_report.html`, and recursive top-level `index.html`. See [validation.md](validation.md). |
| **`geostars-litwebreview`** | `./scripts/litreview` | `bridge` | External literature & web triangulation (Step 8 of validation or standalone): packages review context (`prepare`), runs keyless scholarly search across OpenAlex, arXiv, and CrossRef (`search`), and combines scholarly + host web/agency hits into comparability-aware `LIT-00..07` `ComponentResult` JSON and `litwebreview_report.md` (`evaluate`). Optional ESA EVE integration (`--include-eve`, off by default). |
| **`geostars-benchmark`** | `./scripts/eobench` | `bridge` | End-to-end EOQA benchmarking across 15 built-in arms (11 ESA EVE configurations + 4 external peers), custom `--arms-file` specs, or longitudinal snapshots (`compare`). Computes unified `R1`–`R7` scores, all-pairs 2D **Arm Decision Matrix (`R7`)**, paired bootstrap CIs, McNemar/Wilcoxon tests, Bradley-Terry Elo, mandatory verbatim generation prompt provenance, wall-clock timing logs, and secret-redacted adjacent execution trace JSON. See [benchmarks.md](benchmarks.md). |

---

### Provided Local MCP Servers (`mcp_servers/`)

Twelve locally containerized `stdio` MCP servers launched via `docker run -i --rm --init` (without `-t` to preserve JSON-RPC framing):

| Step / Role | Server Name | Network | Exposed MCP Tools | Purpose |
| :-: | :--- | :--- | :--- | :--- |
| 1 | **`geostars-integrity`** | `none` | `check_integrity`, `prepare_graph_fix` | Deterministic Mermaid DAG structural checks (`INT-00..08`) and graph-repair briefs. |
| 2 | **`geostars-sanity`** | `bridge` | `prepare_sanity`, `verify_sanity` | EO domain scope (`SAN-01`), official GEE STAC catalog/band checks, and live EE imagery availability. |
| 3 | **`geostars-compatibility`** | `none` | `prepare_compatibility`, `evaluate_compatibility` | 4-criterion EO scientific coherence rubric & evaluator for both Mermaid DAGs and prose methodologies (`CMP-00..05`). |
| 4 | **`geostars-formulas`** | `none` | `check_formulas`, `check_arithmetic`, `list_reference_formulas` | Reference spectral indices (`NDVI`, `NDWI`, `EVI`, `NBR`, `NDBI`, `SAVI`), band/unit checks (`FRM-00..04`), and safe Python AST arithmetic & mean/outlier verification (`MTH-01..02`). |
| 5 | **`geostars-replication`** | `none` | `prepare_replication`, `evaluate_replication` | Independent GEE replication brief, `<RESULT>` + regex extraction, tolerance checks, and `REP-02..06` 3-way truth table. |
| 6 | **`geostars-factuality`** | `none` | `prepare_factuality`, `evaluate_factuality` | Static Python AST + GEE anti-pattern scan paired with `FAC-01` / `FAC-02` inspection rubric and evaluator. |
| 7 | **`geostars-sensitivity`** | `none` | `generate_perturbations`, `evaluate_sensitivity` | 4-axis Mermaid DAG perturbation generator (`temporal_shift`, `spatial_shift`, `threshold_variation`, `dataset_substitution`) and bounds/CV/convergence evaluator (`SEN-00..10`). |
| Non-Code | **`geostars-claims`** | `none` | `check_claims`, `check_eo_physics`, `list_eo_missions`, `prepare_calibration`, `evaluate_calibration` | Quantitative claim & EO physical bounds checks (`CLM-00..04`), 18-mission EO sensor physics validation (`PHY-00..04`), and epistemic calibration review (`CAL-00..04`). |
| Non-Code | **`geostars-citations`** | `bridge` | `verify_citations`, `prepare_entailment`, `evaluate_entailment` | Keyless CrossRef/OpenAlex/arXiv/HTTP citation verification (`CIT-00..04`) and claim-to-source entailment auditing (`ENT-00..04`). |
| Non-Code | **`geostars-grounding`** | `none` | `prepare_tool_trace`, `evaluate_tool_trace`, `prepare_oracle`, `evaluate_oracle` | Agentic/API/MCP tool-trace grounding audit (`TLC-00..04`) and optional independent GEE empirical oracle cross-check (`ORC-00..03`). |
| ESA EVE | **`geostars-eve`** | `bridge` | `check_eve_health`, `check_eve_account`, `list_eve_collections`, `retrieve_eve_passages`, `query_eve`, `list_eve_mcp_servers`, `list_eve_models`, `query_eve_llm`, `query_eve_agentic` | Standalone client for ESA Earth Virtual Expert (EVE `v1.9+`, `https://eve-chat.chat/api`): health/quota, collections, models, passage retrieval, RAG, pure-LLM ablations, and hosted agentic MCP queries. |
| EOQA Dataset | **`geostars-benchmark-dataset`** | `none` | `inspect_dataset`, `list_domains`, `count_questions`, `sample_questions`, `get_question`, `get_questions`, `search_questions`, `estimate_benchmark_tokens` | Fast in-memory-cached server over `data/eoqa_benchmark.json` (4,793 items across 27 EO domains): O(1) lookup, search, token estimation, and deterministic `SplitManifest` sampling. |

---

### Installation & Agent Integration

`scripts/install.sh` requires only **Docker** and **Python 3.11+** on the host (no host virtual environment). Running it interactively selects the target coding agent and scope (global vs. project-local), verifies or configures **Google Earth Engine** and **ESA EVE** credentials (pass `--skip-gee-check` / `--skip-eve-check` for headless CI), builds local Docker images, and installs skill wrappers and MCP configs.

| Agent ID | Global Skills | Project-Local Skills | Global MCP Config | Project-Local MCP Config |
| :--- | :--- | :--- | :--- | :--- |
| `antigravity` | `~/.gemini/config/skills` | `<project>/.agents/skills` | `~/.gemini/config/mcp_config.json` | `stdout` JSON |
| `claude` | `~/.claude/skills` | `<project>/.claude/skills` | `~/.claude.json` | `<project>/.mcp.json` |
| `codex` | `~/.codex/skills` | `<project>/.agents/skills` | `~/.codex/config.toml` | `<project>/.codex/config.toml` |
| `cursor` | `~/.cursor/skills` | `<project>/.cursor/skills` | `~/.cursor/mcp.json` | `<project>/.cursor/mcp.json` |
| `opencode` | `~/.config/opencode/skills` | `<project>/.opencode/skills` | `~/.config/opencode/opencode.json` | `<project>/opencode.json` |
| `generic` | `~/.agents/skills` | `<project>/.agents/skills` | `stdout` JSON | `stdout` JSON |

```bash
# List discovered skills and MCP servers
./scripts/install.sh --list

# Interactive installation (agent, scope, and GEE/EVE credential checks)
./scripts/install.sh

# Preview actions without building images or modifying files
./scripts/install.sh --dry-run

# Non-interactive examples
./scripts/install.sh --agent antigravity --scope global
./scripts/install.sh --agent claude --scope local --project-dir /path/to/project
./scripts/install.sh --kind skills --agent cursor --scope global
```

---

### Typical Usage Patterns

Once installed, users interact with the skills and MCP servers through plain-language prompts to their host coding agent:

- **GEE analysis & discovery (`geostars-gee-analysis`)**: Discover Sentinel/Landsat datasets and check live cloud-free imagery, run parametric raster workflows (NDVI/NBR, zonal stats, threshold area), execute custom `gee_main()` scripts with `<RESULT>` outputs and interactive maps, and run multi-parameter sensitivity sweeps.
- **Multi-mode validation (`geostars-validation`)**: Audit executable GEE pipelines across all 8 steps (`gee_pipeline`), or validate non-code literature syntheses (`literature_synthesis`), conceptual EO explanations (`conceptual_eo`), and agentic/API tool traces (`tool_trace`), with optional `--include-oracle` GEE verification, emitting `index.html`, `validation_report.html`, and `question_report.html`.
- **Literature & web triangulation (`geostars-litwebreview`)**: Cross-check EO claims against OpenAlex, arXiv, CrossRef, space-agency reports (NASA, ESA, Copernicus, NOAA, USGS, WMO), and news with explicit comparability tagging (`LIT-00..07`).
- **EOQA arm benchmarking (`geostars-benchmark`)**: Sample stratified splits from `data/eoqa_benchmark.json` (or custom user EO questions), compare any selection of EVE and external arms (or longitudinal EVE snapshots via `eobench compare`), run blinded `R1`–`R7` scoring, and render interactive HTML reports with full execution traces.
- **Direct MCP queries**: Call individual `geostars-*` MCP servers directly for targeted DAG integrity checks, STAC availability lookups, spectral formula/arithmetic verification, ESA EVE passage retrieval, or fast EOQA dataset search.

---

### Repository Layout & Local Development

```text
.
├── docker/base.Dockerfile          # Shared Python base image with geostars_core installed
├── scripts/install.sh              # Universal host installer (Docker + Python 3.11+ stdlib)
├── skills/                         # 4 containerized agentskills.io skills
├── mcp_servers/                    # 12 local containerized stdio MCP servers
├── templates/                      # Copy-ready blueprints for new skills and MCP servers
├── src/geostars_core/              # Core Python package (pipelines, validation, mcp, skills, benchmark, installer)
├── tests/                          # Unit and integration tests
└── docs/                           # Self-contained documentation & interactive examples (this folder)
```

Run the local test, lint, and type-check suite:

```bash
PYTHONPATH=src python3 -m pytest -v
ruff check src skills/geostars-gee-analysis/src skills/geostars-validation/src skills/geostars-litwebreview/src skills/geostars-benchmark/src mcp_servers tests
mypy --strict src
```

For full architectural contracts, schemas, and version history, see [spec.md](spec.md).
