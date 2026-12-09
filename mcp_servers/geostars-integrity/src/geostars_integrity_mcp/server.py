"""Local MCP server exposing Step 1 (DAG structural integrity) validation tools."""

from __future__ import annotations

from typing import Any

from geostars_core.mcp import MCPServerConfig, create_mcp_server, format_tool_error, run_mcp_server
from geostars_integrity_mcp.logic import build_graph_fix_prompt, check_graph_integrity

server = create_mcp_server(
    MCPServerConfig(
        name="geostars-integrity",
        instructions=(
            "GeoSTARS Validation Step 1: Deterministic structural DAG integrity checker for "
            "Earth Observation Mermaid execution graphs."
        ),
    )
)


@server.tool()
def check_integrity(graph_raw: str, check_abstract: bool = False) -> dict[str, Any]:
    """Validate Mermaid DAG non-emptiness, acyclicity, connectivity, orphans, roots, leaves,
    and scalar-to-collection type consistency (INT-07)."""
    try:
        return check_graph_integrity(graph_raw, check_abstract=check_abstract).to_component_dict()
    except Exception as exc:
        return format_tool_error(exc, code="integrity_check_failed")


@server.tool()
def prepare_graph_fix(
    graph_raw: str,
    issues: list[str],
    round_number: int = 1,
) -> dict[str, Any]:
    """Generate structured Mermaid DAG repair instructions for the host coding agent."""
    try:
        return build_graph_fix_prompt(graph_raw, issues, round_number=round_number)
    except Exception as exc:
        return format_tool_error(exc, code="prepare_graph_fix_failed")


def main() -> None:
    """Run the geostars-integrity MCP server."""
    run_mcp_server(server)


if __name__ == "__main__":
    main()
