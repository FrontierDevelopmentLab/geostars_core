# geostars_core

Modular Python foundation for geospatial analysis workflows, abstract answer validation, [Agent Skills](https://agentskills.io/)-compatible skills, and local containerized Model Context Protocol (MCP) servers.

## Key Capabilities

- **`geostars_core.pipelines`**: Abstract, synchronous in-process DAG execution engine supporting lazy in-memory backend objects (e.g., Google Earth Engine handles), resource/lifecycle hooks, dry-run validation, and provenance tracking.
- **`geostars_core.validation`**: Minimal, extensible abstract validation contracts (`QuestionSpec`, `CandidateAnswer`, `AnswerValidator`, `ValidationRunner`, `ValidationReport`) ready for future validation strategies.
- **`geostars_core.mcp`**: Reusable local MCP server bootstrap helpers (`MCPServer` / `FastMCP` factory supporting `mcp` 1.x & 2.x, `stdio` & `streamable-http` transport CLI, stderr-only logging guard).
- **`geostars_core.skills`**: Zero-dependency [agentskills.io](https://agentskills.io/) frontmatter parser and spec validator.
- **`geostars_core.installer` & `scripts/install.sh`**: Coding-agent-agnostic installer that builds local Docker images for skills and MCP servers and installs container-executing wrappers / standard MCP config JSON with only Docker and Python 3.11+ on the host.

## Repository Layout

```text
.
├── docker/base.Dockerfile     # Shared Python base image with geostars_core installed
├── scripts/install.sh         # Universal host installer (Docker + Python 3.11+ stdlib)
├── skills/                    # Add agentskills.io-compliant containerized skills here
├── mcp_servers/               # Add local containerized MCP servers here
├── templates/                 # Copy-ready blueprints for new skills and MCP servers
├── src/geostars_core/         # Core Python package
├── tests/                     # Unit and integration tests
└── spec.md                    # Full reproducible specification and changelog
```

## Installing Skills & MCP Servers

`scripts/install.sh` requires only **Docker** and **Python 3.11+** on the host (no host virtual environment needed). Running it interactively asks which coding agent you want to install for (`antigravity`, `claude`, `codex`, `cursor`, or `generic`) and whether to install **global** (user-wide) or **project-local**.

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
./scripts/install.sh --no-build --agent codex --scope global
```

When installing MCP servers for targets without a local MCP config file (such as `generic` or project-local `antigravity`), the installer prints the standard `{"mcpServers": {...}}` JSON block to `stdout`.

## Adding New Components

- **New Skill**: Copy `templates/skill/` into `skills/<skill-name>/` and follow [skills/README.md](skills/README.md).
- **New MCP Server**: Copy `templates/mcp_server/` into `mcp_servers/<server-name>/` and follow [mcp_servers/README.md](mcp_servers/README.md).

## Local Development

```bash
uv sync --extra dev
uv run pytest -v
uv run ruff check src tests
uv run mypy src
```

See [spec.md](spec.md) for the complete architecture, interface contracts, and changelog.
