# `geostars_core` Technical Specification

## 1. Overview & Design Principles

`geostars_core` is a modular, coding-agent-agnostic Python framework providing:

1. **Abstract Geospatial Pipeline DAG Execution (`geostars_core.pipelines`)**: A synchronous, in-process directed acyclic graph (DAG) runner built to carry arbitrary in-memory backend objects (such as lazy Google Earth Engine `ee.Image` / `ee.FeatureCollection` handles) as well as optional materialized artifacts, with pluggable backend resource lifecycle management and observation hooks.
2. **Geospatial Answer Validation (`geostars_core.validation`)**: Extensible base contracts (`QuestionSpec`, `CandidateAnswer`, `AnswerValidator`, `ValidationRunner`, `ValidationReport`) paired with shared pipeline-level validation contracts (`Severity`, `ValidationFinding`, `ComponentResult`, `GroundTruth`, `ValidationPipelineResult`, lenient Mermaid DAG parser, and `<RESULT>` XML + regex numeric extractor) consumed by the 7 local `geostars-*` validation MCP servers and `geostars-validation` skill.
3. **Reusable Local MCP Server Scaffolding (`geostars_core.mcp`)**: Thin, stderr-safe `MCPServer` / `FastMCP` factory and transport CLI helpers (supporting both `mcp` 2.x and 1.x) for building local `stdio` (and optional `streamable-http`) Model Context Protocol servers without shipping concrete domain servers in the base framework.
4. **`agentskills.io` Specification Support (`geostars_core.skills`)**: Zero-dependency parser and validator enforcing the open [Agent Skills](https://agentskills.io/) specification.
5. **Docker-Encapsulated Components & Universal Installer (`docker/`, `scripts/install.sh`, `geostars_core.installer`)**: Local Docker container encapsulation for every skill and MCP server, paired with a coding-agent-agnostic install script that builds container images locally and installs container-executing skill wrappers and standard MCP JSON configurations using only Docker and stock Python 3.11+ on the host.

### Architectural Invariants

- **No agent-specific files baked into the repo**: The repository itself contains no agent-specific config directories (no `.agents/`, `.claude/`, `.cursor/`, etc.) or plugin manifests. Instead, `scripts/install.sh` resolves target directories at install time by interactively prompting for the coding agent and scope (or accepting `--agent` / `--scope` / `--project-dir` shortcuts).
- **Containerized execution**: All skill commands and MCP server code execute inside locally built Docker containers derived from `geostars-core:base`. Installed skill directories contain only `agentskills.io` payloads (`SKILL.md`, `references/`, `assets/`) and auto-generated container-executing Bash wrappers in `scripts/`.
- **Stdlib-only host installer**: `geostars_core/__init__.py`, `geostars_core.core` (`errors`, `logging`, `registry`), `geostars_core.skills`, and `geostars_core.installer` depend strictly on the Python 3.11+ standard library so `scripts/install.sh` executes on any host without installing third-party Python packages.
- **MCP `stdio` framing safety**:
  - `geostars_core.core.logging.configure_stderr_logging()` routes all logs strictly to `sys.stderr` and removes `sys.stdout` stream handlers.
  - Containerized local MCP servers launch via `docker run -i --rm --init ...` and **never** pass `-t` (TTY allocation corrupts JSON-RPC framing).
- **Zero internal LLM SDK / API-key dependencies**: Containerized skills and MCP servers perform deterministic execution, data access, validation, and artifact generation only. All reasoning, DAG design, code generation, iterative error fixing, factuality auditing, and variable identification are delegated to the host coding agent (no `google-genai`, `GEMINI_API_KEY`, or `VERTEXAI_PROJECT` anywhere in the codebase or containers).
- **No forced serialization between DAG nodes**: `NodeOutput.values` holds arbitrary live Python objects in memory while `PipelineRunResult` remains cleanly JSON-serializable (`in_memory_outputs` is excluded from serialization).
- **Separated blueprints vs. active components**: Active skills live under `skills/` (`skills/gee-analysis/`, `skills/geostars-validation/`), active local MCP servers live under `mcp_servers/` (the 7 `geostars-*` validation servers), and copy-ready blueprints live separately under `templates/` (excluded from auto-discovery).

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
│   └── base.Dockerfile                 # Shared base Docker image (geostars-core:base)
├── scripts/
│   └── install.sh                      # Executable universal host installer
├── skills/
│   ├── README.md                       # Convention for adding agentskills.io containerized skills
│   └── gee-analysis/                   # Containerized Google Earth Engine analysis skill (ported from geemcp)
│       ├── SKILL.md
│       ├── container.toml
│       ├── Dockerfile
│       ├── assets/gee_script_template.py
│       ├── references/
│       │   ├── commands.md
│       │   ├── dag_and_workflows.md
│       │   ├── factuality_and_sensitivity.md
│       │   └── gee_code_contract.md
│       └── src/gee_analysis/
│           ├── __init__.py
│           ├── auth.py                 # Headless 3-level GEEBackendProvider
│           ├── constants.py            # Catalog/STAC URLs, SPECTRAL_INDICES, lazy ee.Reducer lookup
│           ├── models.py               # Pydantic v2 models for parametric GEE analyses
│           ├── catalogue.py            # Catalog list/info/STAC metadata/extract/availability
│           ├── nodes.py                # Composable lazy GEE PipelineNodes + download tiling helpers
│           ├── analysis_ops.py         # 7 parametric GEE analyses via SyncInProcessDAGRunner
│           ├── executor.py             # AST script checker, gee_main() runner, <RESULT> parsing, Map HTML export
│           ├── sensitivity.py          # distribute_points, AST/kwarg sweep, Matplotlib plot & Markdown report
│           ├── dag.py                  # Mermaid DAG validation + optional STAC dataset verification
│           ├── records.py              # QuestionRecord JSON persistence
│           └── cli.py                  # Unified `gee` CLI entrypoint
│   └── geostars-validation/            # Containerized 7-step EO validation skill + live HTML reporter
│       ├── SKILL.md                    # Ordered non-branching 7-step orchestration protocol
│       ├── container.toml              # kind = "skill", network = "none", [commands].valreport
│       ├── Dockerfile                  # Thin layer over geostars-core:base
│       ├── references/
│       │   ├── workflow_steps.md       # Per-step MCP tool reference & gee-analysis handoff
│       │   └── report_cli.md           # `./scripts/valreport` CLI reference
│       └── src/geostars_validation/
│           ├── __init__.py
│           ├── state.py                # LiveValidationState, atomic 0o644 persistence, QuestionRecord loader
│           ├── renderer.py             # Self-contained live-refreshing XSS-safe HTML dashboard renderer
│           └── cli.py                  # `valreport` CLI (`init`, `start-step`, `finish-step`, `skip-step`, `record-correction`, `finalize`, `render`)
├── mcp_servers/
│   ├── README.md                       # Convention for adding local containerized MCP servers
│   ├── geostars-integrity/             # Step 1: Structural Mermaid DAG integrity & repair prompt
│   ├── geostars-sanity/                # Step 2: SAN-01 EO scope, GEE STAC catalog/bands & live availability
│   ├── geostars-compatibility/         # Step 3: 4-criterion EO scientific coherence rubric & evaluator
│   ├── geostars-formulas/              # Step 4 (+ Step 8): Spectral indices, units, safe-AST arithmetic & mean/outlier check
│   ├── geostars-replication/           # Step 5: Independent GEE replication brief, tolerance matcher & REP-02..06 truth table
│   ├── geostars-factuality/            # Step 6: Static AST/regex risk scan & FAC-01/FAC-02 factuality evaluator
│   └── geostars-sensitivity/           # Step 7: 4-axis DAG perturbation generator & bounds/CV/convergence evaluator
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
│       │   ├── pipeline_models.py      # VALIDATION_STEP_ORDER, Severity, ValidationFinding, ComponentResult, GroundTruth, CorrectionEvent, ValidationPipelineResult
│       │   ├── graph.py                # Lenient ValidationMermaidGraph parser (retains cycles/orphans) & extract_mermaid_block
│       │   └── extraction.py           # ExtractedNumber, extract_numeric_results (<RESULT> XML priority + regex), relative_within_tolerance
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
    │   ├── test_gee_analysis_skill.py
    │   ├── test_validation_pipeline_models.py
    │   ├── test_validation_mcp_servers.py
    │   └── test_geostars_validation_skill.py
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

Provides both minimal abstract base contracts and shared Pydantic v2 pipeline models used across the 7 validation MCP servers and `geostars-validation` skill:

- **Abstract Base Contracts (`models.py`, `base.py`, `runner.py`)**:
  - `ValidationStatus(StrEnum)`: `pass`, `fail`, `warn`, `error`, `skip`, with `.rank` (`PASS=0 < SKIP=1 < WARN=2 < FAIL=3 < ERROR=4`).
  - `QuestionSpec(BaseModel)` & `CandidateAnswer(BaseModel)`: configured with `ConfigDict(extra="allow")` and `payload: Any` + `metadata: dict[str, Any]`.
  - `ValidationCheckResult(BaseModel)`, `ValidationReport(BaseModel)`, `AnswerValidator(ABC)`, `ReportAggregator(Protocol)`, `DefaultReportAggregator(*, fail_on_warn=False)`, `ValidationRunner(ABC)`, `CompositeValidationRunner`, `ValidatorRegistry`.
- **Shared Pipeline Models (`pipeline_models.py`)**:
  - `VALIDATION_STEP_ORDER`: `("integrity", "sanity", "compatibility", "formulas", "replication", "factuality", "sensitivity")`.
  - `Severity(StrEnum)`: `info`, `warning`, `critical`.
  - `ValidationFinding(BaseModel)`: `component`, `check_name`, `status`, `severity`, `message`, `details`.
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

Builds `geostars-core:base` from `python:${PYTHON_VERSION}-slim` (default `3.12`), installing `geostars_core` from the repository root (`pyproject.toml`, `README.md`, `src/`).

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
optional = ["~/.config/earthengine:/root/.config/earthengine:ro"]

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

- **Docker builds**: builds `geostars-core:base` from `docker/base.Dockerfile`, then builds each selected component that declares `docker.dockerfile`, passing `--build-arg BASE_IMAGE=<base-image>`.
- **Skill installation**:
  - Copies `SKILL.md` and optional `references/`, `assets/` into `<resolved-skills-dir>/<name>/` (excluding `Dockerfile`, `container.toml`, and `src/`).
  - Generates executable (`0755`) Bash wrappers at `<resolved-skills-dir>/<name>/scripts/<cmd>` for each entry in `[commands]`. Wrappers dynamically mount `${PWD}:<workdir>` (when `mount_cwd = true`), attach existing `optional` mounts, check `required` mounts, forward set `passthrough` env vars (`-e VAR`), bind-mount any existing host file referenced by `env.file_mounts` read-only at `/run/geostars_secrets/<VAR>` (and set `-e <VAR>=/run/geostars_secrets/<VAR>` inside the container), enable `-i` automatically when stdin is piped (`[ ! -t 0 ]`), and `exec docker "${docker_args[@]}" <image> <argv...> "$@"`.
- **MCP server installation**:
  - Generates containerized entries (`command = "docker"`, `args = ["run", "-i", "--rm", "--init", ...]`, or OpenCode's native `{"type": "local", "command": ["docker", "run", "-i", "--rm", "--init", ...], "enabled": true}` format for `MCPConfigFormat.OPENCODE_JSON`). For project-local installations, `--workspace-dir` defaults to the selected project directory.
  - Atomically merges entries into JSON (`merge_mcp_config`, adding `"$schema": "https://opencode.ai/config.json"` for OpenCode if absent) or TOML (`merge_mcp_toml_config`, self-validated with `tomllib.loads`) according to the selected agent preset, or prints `{"mcpServers": {...}}` JSON to `stdout` when the preset has no file target.

### 9.4 Installer CLI (`scripts/install.sh` / `geostars-install`)

Flags: `--repo-root`, `--agent {antigravity,claude,codex,cursor,opencode,generic}`, `--scope {global,local}`, `--project-dir`, `--workspace-dir`, `--kind {all,skills,mcp}`, `--only <name>` (repeatable / comma-separated), `--base-image` (default `geostars-core:base`), `--python-version`, `--no-build`, `--dry-run`, `--list`.

> `--skills-dir`, `--mcp-config`, and `--mcp-config-key` are intentionally omitted; target destinations are determined interactively or via `--agent` / `--scope` / `--project-dir`.

---

## 10. Bundled Skill: `gee-analysis` (`skills/gee-analysis/`)

Integrates the full capability set of `rramosp/geemcp` as a Docker-encapsulated `agentskills.io` skill, delegating all LLM reasoning loops (dataset planning, abstract Mermaid DAG drafting, `gee_main()` code generation, iterative error-fixing, factuality auditing, and variable selection) to the host coding agent with **zero LLM SDKs or API keys** inside the container.

### 10.1 Container & Payload Structure

- **Image**: `geostars-skill-gee-analysis:latest` extending `geostars-core:base` with `earthengine-api>=1.0`, `geemap>=0.34`, `requests>=2.31`, `beautifulsoup4>=4.12`, `markitdown>=0.1`, `pandas>=2.2`, `numpy>=1.26`, `matplotlib>=3.9` (`MPLBACKEND=Agg`, `PYTHONPATH=/app/src`).
- **Environment & Auth (`container.toml` & `auth.py`)**:
  - `passthrough`: `GEE_PROJECT`, `EARTHENGINE_PROJECT`, `GEE_SERVICE_ACCOUNT`, `EE_SERVICE_ACCOUNT`.
  - `file_mounts`: `GOOGLE_APPLICATION_CREDENTIALS`, `GEE_PRIVATE_KEY_PATH`.
  - `mounts.optional`: `~/.config/earthengine:/root/.config/earthengine:ro`, `~/.config/gcloud:/root/.config/gcloud:ro`.
  - `GEEBackendProvider` implements `geostars_core.pipelines.BackendProvider` with a 3-level headless fallback (explicit key/ADC file -> env service-account or `authorized_user` ADC file -> mounted `~/.config/earthengine` / `~/.config/gcloud` default credentials with `GEE_PROJECT`, `EARTHENGINE_PROJECT`, or ADC `quota_project_id`).
- **Installed Skill Payload**: `SKILL.md`, `references/` (`commands.md`, `gee_code_contract.md`, `dag_and_workflows.md`, `factuality_and_sensitivity.md`), `assets/gee_script_template.py`, and auto-generated executable wrapper `scripts/gee`.

### 10.2 Container CLI Groups (`./scripts/gee`)

All subcommands emit JSON to `stdout` and logs strictly to `stderr`:

- `catalogue`: `list [--query --limit --refresh --resolve-stac-ids]`, `info <id>`, `metadata <id>` (STAC), `extract-metadata <id>`, `availability` (live GEE counts, date range, cloud stats, sample dates).
- `analyze`: 7 parametric raster analyses (`download`, `index`, `zonal-stats`, `composite`, `mask`, `threshold-area`, `multi-period`) orchestrated via `geostars_core.pipelines.SyncInProcessDAGRunner` + composable lazy GEE `PipelineNode`s (`nodes.py`).
- `exec`: `check --file <script.py>` (AST validation of `gee_main`, forbids `ee.Authenticate()`/`ee.Initialize()`), `run --file <script.py> [--params-json --save-map --strict-results]` (runs `gee_main()`, parses `<RESULT>` XML via `geostars_core.pipelines.parse_result_xml`, optionally exports `geemap.Map` to HTML), `parse-results --file <xml>`.
- `dag`: `validate --file <graph.mmd> [--check-abstract] [--check-datasets]` (wraps `validate_mermaid_dag` + optional GEE STAC dataset verification).
- `sensitivity`: `sample --spec-file <vars.json> [--n-samples N]` (`distribute_points`), `run --script <script.py> --spec-file <vars.json> --output-dir <dir>` (deterministic sweep using `gee_main(**overrides)` or safe Python AST numeric assignment rewriting; emits `sensitivity_results.json`, `sensitivity_plot.png`, `sensitivity_report.md`).
- `record`: `init`, `update`, `show` for persistent `QuestionRecordModel` JSON artifacts consumed by downstream analysis and validation pipelines.

---

## 11. Bundled Validation MCP Servers (`mcp_servers/geostars-*/`)

Refactors the 7-step GeoSTARS EO validation workflow (plus Step 8 arithmetic verification) from `rramosp/xx` into seven independent, locally containerized `stdio` MCP servers with **zero internal LLM SDK or API-key dependencies** (all semantic reasoning and GEE code execution are delegated to the host coding agent via `prepare_*` + `evaluate_*` / `verify_*` tool contracts).

Every server directory follows the convention `container.toml`, `Dockerfile`, `server.py`, `README.md`, and `src/geostars_<step>_mcp/{__init__,logic,server}.py`:

| Step | Server Name | Docker Image | Network | MCP Tools & Responsibilities |
| :-: | :--- | :--- | :--- | :--- |
| 1 | `geostars-integrity` | `geostars-mcp-geostars-integrity:latest` | `none` | `check_integrity(graph_raw, check_abstract=False)` (`non_empty`, `acyclicity`, `connectivity`, `orphan_nodes`, `dataset_roots`, `has_leaves`, INT-07 `type_mismatch`, optional `abstract_leakage`); `prepare_graph_fix(graph_raw, issues, round_number=1)`. |
| 2 | `geostars-sanity` | `geostars-mcp-geostars-sanity:latest` | `bridge` | Extends `geostars-core:base` with `earthengine-api>=1.0`, `requests>=2.31` and GEE auth mounts (`~/.config/earthengine`, `~/.config/gcloud`, `file_mounts` for `GOOGLE_APPLICATION_CREDENTIALS`/`GEE_PRIVATE_KEY_PATH`). `prepare_sanity(question, graph_raw)` (SAN-01 EO keyword scope check + deterministic dataset/date/band hints); `verify_sanity(question, graph_raw, extractions=None, check_stac=True, check_availability=True)` (GEE STAC catalog + band check + live GEE `ImageCollection` availability). |
| 3 | `geostars-compatibility` | `geostars-mcp-geostars-compatibility:latest` | `none` | `prepare_compatibility(question, graph_raw, sanity_metadata=None)` (deterministic ordering/cloud-masking hints + 4-criterion EO coherence rubric); `evaluate_compatibility(findings, summary="")`. |
| 4 (+8) | `geostars-formulas` | `geostars-mcp-geostars-formulas:latest` | `none` | `check_formulas(question, graph_raw, code=None, response_text=None, check_arithmetic=True)` (reference spectral indices `NDVI`, `NDWI`, `EVI`, `NBR`, `NDBI`, `SAVI`, Sentinel-2/Landsat band verification, unit conversions `kelvin_to_celsius`/`m2_to_km2`/`reflectance_scaling`, plus Step 8 safe Python AST arithmetic evaluation `calculation_replication` and `mean`-vs-outlier `operation_appropriateness`); `check_arithmetic(response_text)`; `list_reference_formulas()`. |
| 5 | `geostars-replication` | `geostars-mcp-geostars-replication:latest` | `none` | `prepare_replication(question, graph_raw)` (independent GEE re-execution brief); `evaluate_replication(replicated_output="", ground_truth=None, response_text=None, tolerance=0.1, execution_error=None)` (`<RESULT>` XML + regex extraction, ground-truth tolerances, 3-way `REP-02..REP-06` truth table, and direct candidate-vs-replication comparison when ground truth is absent). |
| 6 | `geostars-factuality` | `geostars-mcp-geostars-factuality:latest` | `none` | `prepare_factuality(question, graph_raw, code=None, replication_metadata=None)` (deterministic static Python AST + GEE regex risk scan + `FAC-01` `code_inspection` / `FAC-02` `weak_points` rubric); `evaluate_factuality(findings, summary="")`. |
| 7 | `geostars-sensitivity` | `geostars-mcp-geostars-sensitivity:latest` | `none` | `generate_perturbations(graph_raw, axes=None, temporal_shift_years=1, spatial_shift_degrees=0.1, threshold_variation_pct=10.0, alt_datasets=None)` (4-axis Mermaid DAG perturbations); `evaluate_sensitivity(baseline_value=None, baseline_output=None, axis_results=None, tolerance=0.15, unavailable_reason=None)` (`bounds_check`, `variance_check` CV, `convergence_check`, or clean `SKIP` when no runnable code is available). |

---

## 12. Bundled Skill: `geostars-validation` (`skills/geostars-validation/`)

Docker-encapsulated `agentskills.io` skill (`geostars-skill-geostars-validation:latest`, `network = "none"`, `mount_cwd = true`, zero extra pip dependencies beyond `geostars-core:base`) orchestrating all 7 `geostars-*` MCP servers in strict sequential order (`1 -> 7`) with **non-branching independent execution** (all steps run independently; steps requiring runnable GEE code such as Step 7 `sensitivity` are skipped cleanly only when satisfactory runnable code is unavailable).

### 12.1 Live-Updating HTML Report CLI (`./scripts/valreport`)

Maintains `<output-dir>/validation_state.json` and atomically writes (`tempfile` + `os.chmod(..., 0o644)` + `os.replace`) a self-contained, XSS-safe dashboard at `<output-dir>/validation_report.html`:

- **While running**: injects `<meta http-equiv="refresh" content="3">` (configurable), pulsing live step pill, progress bar, and step-by-step cards updating immediately as each step starts and finishes so the user can open the local `file://` URL in any browser and observe live progress.
- **On `finalize`**: removes `<meta http-equiv="refresh">`, writes canonical `validation_result.json`, and displays the final verdict banner (`PASS` / `WARN` / `FAIL` / `SKIP`), severity counts, original vs. corrected Mermaid DAG comparison, correction timeline, per-step specialized tables (STAC/availability, 3-way `REP-02..06` truth table, sensitivity delta/CV tolerance bars), filterable consolidated findings table, and collapsible raw JSON.
- **Subcommands**: `init` (supports `--record-file` to ingest `gee-analysis` `QuestionRecordModel` JSON directly), `start-step`, `record-correction`, `finish-step`, `skip-step`, `finalize`, `render`.

---

## 13. Verification & Development Commands

```bash
# Run test suite
PYTHONPATH=src python3 -m pytest -v

# Verify stdlib-only host installer invariant (no site-packages)
python3 -S -c "import sys; sys.path.insert(0, 'src'); import geostars_core.installer, geostars_core.skills, geostars_core.core"

# Smoke-test universal installer script on host
./scripts/install.sh --list
./scripts/install.sh --dry-run --agent antigravity --scope global

# Build base + skill + MCP server Docker images locally and install interactively (or via flags)
./scripts/install.sh
./scripts/install.sh --agent claude --scope local --project-dir /path/to/project

# Static analysis (when dev extras are installed)
ruff check src skills/gee-analysis/src skills/geostars-validation/src mcp_servers tests
mypy --strict src
```

---

## 14. Version & Change Log

| Version | Date | Summary of Changes |
| :--- | :--- | :--- |
| `0.1.0` | 2026-12-08 | Initial project scaffolding for `geostars_core`: core error/logging/registry/type primitives; abstract synchronous in-process DAG pipeline engine (`SyncInProcessDAGRunner`) with lazy in-memory object flow and backend resource lifecycle hooks suited for Google Earth Engine; minimal abstract answer validation contracts; reusable local `MCPServer`/`FastMCP` server factory helpers (dual `mcp` 1.x & 2.x support); stdlib-only `agentskills.io` spec validator; Docker base image (`docker/base.Dockerfile`), component blueprints (`templates/`), and coding-agent-agnostic installer (`scripts/install.sh` + `geostars_core.installer`); unit and integration test suites. |
| `0.2.0` | 2026-12-08 | Added shared `<RESULT>` XML output contract (`geostars_core.pipelines.structured_output`) and Mermaid DAG syntax/acyclicity/dataset validator (`geostars_core.pipelines.mermaid`); extended `geostars_core.installer` with `[env] file_mounts` for read-only secret key file mounting inside containers; integrated `rramosp/geemcp` as a Docker-encapsulated `agentskills.io` skill (`skills/gee-analysis/`) with zero internal LLM/Gemini/Vertex dependencies, delegating code generation, DAG drafting, error fixing, factuality auditing, and variable selection to the host coding agent while running all catalogue, GEE DAG analyses (`SyncInProcessDAGRunner` + `GEEBackendProvider`), `gee_main()` execution + map HTML export, AST/kwarg sensitivity sweeps, and `QuestionRecord` persistence inside the container. |
| `0.3.0` | 2026-12-08 | Replaced manual `--skills-dir` / `--mcp-config` / `--mcp-config-key` installer arguments with interactive target selection (`geostars_core.installer.agents`) asking for coding agent (`antigravity`, `claude`, `codex`, `cursor`, `generic`) and scope (`global` or project-`local`, plus target project directory), with optional `--agent` / `--scope` / `--project-dir` non-interactive shortcut flags; added stdlib-only TOML MCP config merging (`merge_mcp_toml_config`) for Codex CLI. |
| `0.3.1` | 2026-12-08 | Added `~/.config/gcloud:/root/.config/gcloud:ro` as an optional mount in `skills/gee-analysis/container.toml` and updated `gee_analysis.auth.initialize_gee()` to cleanly handle `authorized_user` Application Default Credentials (ADC) JSON files and `quota_project_id` fallback alongside service-account keys. |
| `0.4.0` | 2026-12-08 | Extended `geostars_core.validation` with shared pipeline validation models (`Severity`, `ValidationFinding`, `ComponentResult`, `GroundTruth`, `CorrectionEvent`, `ValidationPipelineResult`, `ValidationStatus.rank`), lenient Mermaid DAG parser (`parse_validation_mermaid`), and `<RESULT>` XML + regex numerical extractor; added `MCPServerLike` typing protocol in `geostars_core.mcp`; refactored the 7-step EO validation workflow (+ Step 8 safe-AST arithmetic verification) from `rramosp/xx` into seven zero-LLM local containerized MCP servers under `mcp_servers/` (`geostars-integrity`, `geostars-sanity`, `geostars-compatibility`, `geostars-formulas`, `geostars-replication`, `geostars-factuality`, `geostars-sensitivity`); added the `geostars-validation` containerized `agentskills.io` skill (`skills/geostars-validation/`) executing all 7 steps independently in order and generating an atomically updated (`0o644`), auto-refreshing HTML progress report via `./scripts/valreport`. |
| `0.4.1` | 2026-12-08 | Added OpenCode (`opencode`) as a supported coding-agent preset in `geostars_core.installer` (`~/.config/opencode/skills` & `~/.config/opencode/opencode.json` globally; `<project>/.opencode/skills` & `<project>/opencode.json` locally) with native OpenCode MCP JSON entry formatting (`MCPConfigFormat.OPENCODE_JSON`: `"mcp"` key, `"$schema"`, `"type": "local"`, `"command": ["docker", ...]`, `"enabled": true`). |
