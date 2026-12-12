"""Local MCP server exposing Step 3 (scientific compatibility) validation tools."""

from __future__ import annotations

from typing import Any

from geostars_compatibility_mcp.logic import (
    evaluate_compatibility_findings,
    prepare_compatibility_review,
)
from geostars_core.mcp import MCPServerConfig, create_mcp_server, format_tool_error, run_mcp_server

server = create_mcp_server(
    MCPServerConfig(
        name="geostars-compatibility",
        instructions=(
            "GeoSTARS Validation Step 3: Scientific coherence and domain compatibility review "
            "rubric and structured ComponentResult evaluator."
        ),
    )
)


@server.tool()
def prepare_compatibility(
    question: str,
    graph_raw: str = "",
    sanity_metadata: dict[str, Any] | None = None,
    response_text: str | None = None,
) -> dict[str, Any]:
    """Return deterministic pre-check hints and the 4-criterion EO scientific coherence rubric
    for the host coding agent to assess (supports both Mermaid DAGs and non-code prose)."""
    try:
        return prepare_compatibility_review(
            question,
            graph_raw,
            sanity_metadata=sanity_metadata,
            response_text=response_text,
        )
    except Exception as exc:
        return format_tool_error(exc, code="prepare_compatibility_failed")


@server.tool()
def evaluate_compatibility(
    findings: list[dict[str, Any]],
    summary: str = "",
) -> dict[str, Any]:
    """Validate structured compatibility findings and return a canonical ComponentResult."""
    try:
        return evaluate_compatibility_findings(findings, summary=summary).to_component_dict()
    except Exception as exc:
        return format_tool_error(exc, code="evaluate_compatibility_failed")


def main() -> None:
    """Run the geostars-compatibility MCP server."""
    run_mcp_server(server)


if __name__ == "__main__":
    main()
