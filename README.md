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

### 1. `gee-analysis` ([skills/gee-analysis/](skills/gee-analysis/))
Earth Observation analysis and Google Earth Engine (GEE) execution skill (Docker image: `geostars-skill-gee-analysis:latest`, command wrapper: `./scripts/gee`).

- **Catalogue & STAC Discovery (`./scripts/gee catalogue ...`)**: Search the GEE dataset catalog, inspect STAC metadata and band definitions, fetch Markdown dataset docs, and check live imagery availability over date ranges and AOIs.
- **Parametric Raster Analyses (`./scripts/gee analyze ...`)**: Seven prebuilt DAG-backed GEE raster operations (`download`, `index`, `zonal-stats`, `composite`, `mask`, `threshold-area`, `multi-period`).
- **Custom GEE Script Execution (`./scripts/gee exec ...`)**: AST static validation and headless execution of `gee_main()` scripts emitting structured `<RESULT>` XML outputs and optional interactive `geemap.Map` HTML exports.
- **Mermaid DAG Validation (`./scripts/gee dag validate ...`)**: Syntax, acyclicity, abstractness, and STAC dataset-ID verification.
- **Parameter Sensitivity Sweeps (`./scripts/gee sensitivity ...`)**: Deterministic parameter sampling (`distribute_points`), kwarg/AST sweep execution, Matplotlib plots, and Markdown sensitivity reports.
- **Run Artifact Persistence (`./scripts/gee record ...`)**: Saves `QuestionRecord` JSON artifacts (question, DAG, code, `<RESULT>` values) consumed directly by `geostars-validation`.
- **GEE Authentication**: Headless fallback supporting service-account keys (`GEE_PRIVATE_KEY_PATH` / `GOOGLE_APPLICATION_CREDENTIALS` or persistent `~/.config/earthengine/service_account.json`), `authorized_user` gcloud ADC JSON (`~/.config/gcloud` + `quota_project_id`), or default `~/.config/earthengine/credentials` paired with `GEE_PROJECT` / `EARTHENGINE_PROJECT`. `scripts/install.sh` checks live GEE access automatically and includes a step-by-step credential setup wizard if needed.

### 2. `geostars-validation` ([skills/geostars-validation/](skills/geostars-validation/))
Ordered 8-step EO validation orchestrator skill generating a cohesively styled three-page warm editorial HTML bundle — a live-updating diagnostic report, a question-specific scientific report, and an output-folder asset index (Docker image: `geostars-skill-geostars-validation:latest`, offline `network = "none"`, command wrapper: `./scripts/valreport`).

- **Ordered Non-Branching Execution**: Guides the host coding agent sequentially through Steps 1–7 (`geostars-*` MCP servers) plus Step 8 (`geostars-litwebreview` literature & web triangulation skill), running each step independently and skipping only steps whose required prerequisite (such as runnable GEE code for Step 7 sensitivity or network access for Step 8) is unavailable.
- **Live-Updating Validation Report (`validation_report.html`)**:
  - Commands: `init` (also accepts `--record-file` from `gee-analysis`), `start-step`, `record-correction`, `finish-step`, `skip-step`, `finalize`, `build-question-report`, `build-index`, and `render`.
  - Atomically writes host-readable (`0o644`), XSS-safe `validation_report.html` before and after every step in the same warm cartographic editorial theme as `question_report.html`, with `<meta http-equiv="refresh" content="3">` while running (removed automatically on `finalize`) so you can watch live progress in a browser.
  - Displays an 8-step progress stepper, original vs. corrected Mermaid DAG comparison, STAC/availability tables, 3-way `REP-02..REP-06` truth tables, sensitivity drift/CV tolerance bars, Step 8 literature/web triangulation panels (synthesis, quantitative comparisons, Steps 1–7 triangulation, verified clickable sources), filterable consolidated findings with canonical `XXX-NN` check IDs, and canonical `validation_result.json`.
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

---

## Provided Local MCP Servers (`mcp_servers/`)

Eight locally containerized `stdio` MCP servers (seven implementing Steps 1–7 of the GeoSTARS EO validation pipeline + one standalone server for ESA Earth Virtual Expert). Each runs via `docker run -i --rm --init` (without `-t`).

| Step / Role | Server Name | Network | Exposed MCP Tools | Purpose |
| :-: | :--- | :--- | :--- | :--- |
| 1 | **`geostars-integrity`** | `none` | `check_integrity`, `prepare_graph_fix` | Deterministic structural Mermaid DAG checks (`non_empty`, `acyclicity`, `connectivity`, `orphan_nodes`, `dataset_roots`, `has_leaves`, INT-07 `type_mismatch`, optional `abstract_leakage`) and graph-repair prompts. |
| 2 | **`geostars-sanity`** | `bridge` | `prepare_sanity`, `verify_sanity` | EO domain keyword scope check (`SAN-01`), deterministic dataset/date/band hint extraction, official GEE STAC catalog & band validation, and live Earth Engine imagery availability checks (mounts `~/.config/earthengine`, `~/.config/gcloud`, and GEE key files). |
| 3 | **`geostars-compatibility`** | `none` | `prepare_compatibility`, `evaluate_compatibility` | Deterministic structural/cloud-masking pre-check hints, 4-criterion EO scientific coherence review rubric (`dataset_appropriateness`, `operation_ordering`, `missing_steps`, `domain_concerns`), and structured findings evaluator. |
| 4 | **`geostars-formulas`** | `none` | `check_formulas`, `check_arithmetic`, `list_reference_formulas` | Reference spectral index verification (`NDVI`, `NDWI`, `EVI`, `NBR`, `NDBI`, `SAVI`), Sentinel-2/Landsat code band checks, unit conversion checks (`kelvin_to_celsius`, `m2_to_km2`, `reflectance_scaling`), plus inline safe Python AST arithmetic verification (`MTH-01` `calculation_replication`) and `mean`-vs-outlier appropriateness (`MTH-02` `operation_appropriateness`). |
| 5 | **`geostars-replication`** | `none` | `prepare_replication`, `evaluate_replication` | Independent GEE re-execution brief, `<RESULT>` XML + regex numerical extraction, ground-truth tolerance checks, 3-way Truth Table classification (`REP-02` through `REP-06`), and direct candidate-vs-replication matching when no ground truth is supplied. |
| 6 | **`geostars-factuality`** | `none` | `prepare_factuality`, `evaluate_factuality` | Deterministic static Python AST + GEE regex risk scan (missing `filterBounds`, bare `except:`, unguarded `.first()`/`.getInfo()`, hardcoded dates) paired with `FAC-01` (`code_inspection`) and `FAC-02` (`weak_points`) review rubric and evaluator. |
| 7 | **`geostars-sensitivity`** | `none` | `generate_perturbations`, `evaluate_sensitivity` | 4-axis Mermaid DAG perturbation generator (`temporal_shift`, `spatial_shift`, `threshold_variation`, `dataset_substitution`) and statistical sensitivity evaluator (`bounds_check`, `variance_check` CV, `convergence_check`, or clean `SKIP` when no runnable code is available). |
| ESA EVE | **`geostars-eve`** | `bridge` | `check_eve_health`, `check_eve_account`, `list_eve_collections`, `retrieve_eve_passages`, `query_eve`, `list_eve_mcp_servers`, `query_eve_agentic` | Clean standalone client for the **European Space Agency Earth Virtual Expert (EVE) API (`v1.9+`, `https://eve-chat.chat/api`)**: health/account/quota checks, public EO collection listing (`ESA EO Knowledge Base`, `EVE open access`, `Wiley AI Gateway`, `Wikipedia EO`), direct RAG passage retrieval, RAG queries (via `/stream-generate-agentic` with `eve_retrieval`), and EVE's hosted agentic MCP pipeline preserving sources, citations, tool traces, latencies, and token usage (authenticates via `EVE_API_KEY` or persistent `~/.config/eve/credentials.json`). |

---

## Repository Layout

```text
.
├── docker/base.Dockerfile     # Shared Python base image with geostars_core installed
├── scripts/install.sh         # Universal host installer (Docker + Python 3.11+ stdlib)
├── skills/
│   ├── gee-analysis/          # GEE dataset discovery, DAG analysis, execution & sweeps
│   ├── geostars-validation/   # Ordered 8-step validation orchestrator & editorial HTML bundle
│   └── geostars-litwebreview/ # Step 8: Literature & web triangulation skill (OpenAlex/arXiv/CrossRef + web)
├── mcp_servers/
│   ├── geostars-integrity/    # Step 1: Mermaid DAG structural integrity
│   ├── geostars-sanity/       # Step 2: EO scope, GEE STAC & live imagery availability
│   ├── geostars-compatibility/# Step 3: Scientific coherence rubric & evaluator
│   ├── geostars-formulas/     # Step 4: Spectral formulas, units & inline safe-AST arithmetic
│   ├── geostars-replication/  # Step 5: Independent GEE replication & REP-02..06 truth table
│   ├── geostars-factuality/   # Step 6: Static code scan & FAC-01/FAC-02 factuality
│   ├── geostars-sensitivity/  # Step 7: 4-axis DAG perturbations & bounds/CV statistics
│   └── geostars-eve/          # Standalone ESA Earth Virtual Expert (EVE v1.9+) MCP server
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

## Adding New Components

- **New Skill**: Copy `templates/skill/` into `skills/<skill-name>/` and follow [skills/README.md](skills/README.md).
- **New MCP Server**: Copy `templates/mcp_server/` into `mcp_servers/<server-name>/` and follow [mcp_servers/README.md](mcp_servers/README.md).

## Local Development

```bash
PYTHONPATH=src python3 -m pytest -v
ruff check src skills/gee-analysis/src skills/geostars-validation/src skills/geostars-litwebreview/src mcp_servers tests
mypy --strict src
```

See [spec.md](spec.md) for the complete architecture, interface contracts, and version changelog.
