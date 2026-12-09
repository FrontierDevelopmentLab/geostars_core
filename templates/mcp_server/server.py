"""Minimal template for a local containerized MCP server built on geostars_core."""

from __future__ import annotations

from geostars_core.mcp import MCPServerConfig, create_mcp_server, run_mcp_server

server = create_mcp_server(
    MCPServerConfig(
        name="example-geospatial-mcp",
        instructions="Replace with instructions describing this MCP server's capabilities.",
    )
)


@server.tool()
def ping() -> dict[str, str]:
    """Minimal liveness probe tool."""
    return {"status": "ok", "server": "example-geospatial-mcp"}


if __name__ == "__main__":
    run_mcp_server(server)
