# MCP Servers (`mcp_servers/`)

Place local, Docker-encapsulated Model Context Protocol (MCP) servers in subdirectories of this folder.

## Directory Convention

```text
mcp_servers/<server-name>/
├── container.toml      # Required: kind = "mcp_server", image, mounts, env passthrough, [mcp].command
├── Dockerfile          # Optional: extends geostars-core:base with server-specific deps/code
├── server.py           # Server entrypoint using geostars_core.mcp helpers
└── README.md           # Optional documentation
```

## Runtime Contract (Local Stdio over Docker)

- MCP servers run locally via `docker run -i --rm --init ... <image> <command>`.
- **Never pass `-t` (TTY)** to `docker run` for stdio MCP servers; TTY translation corrupts JSON-RPC framing.
- **Never write logs or debug output to `stdout`**; use `geostars_core.mcp.create_mcp_server()`, which routes all logging strictly to `stderr`.

## Quick Start

1. Copy `templates/mcp_server/` to `mcp_servers/<your-server-name>/`.
2. Implement tools/resources in `server.py` using `geostars_core.mcp.create_mcp_server` and `run_mcp_server`.
3. Update `container.toml` with the server name, Docker image tag, env vars, mounts, and `[mcp].command`.
4. Run `./scripts/install.sh --kind mcp` and select your target coding agent and global/project-local scope (or pass `--agent ... --scope ...`).
