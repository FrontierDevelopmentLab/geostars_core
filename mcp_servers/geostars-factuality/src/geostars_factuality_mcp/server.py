"""Local MCP server exposing Step 6 (FAC-01/FAC-02 code & pipeline factuality) tools."""

from __future__ import annotations

from typing import Any

from geostars_core.mcp import MCPServerConfig, create_mcp_server, format_tool_error, run_mcp_server
from geostars_factuality_mcp.logic import (
    evaluate_factuality_findings,
    prepare_factuality_review,
)

server = create_mcp_server(
    MCPServerConfig(
        name="geostars-factuality",
        instructions=(
            "GeoSTARS Validation Step 6: Deterministic static code-risk scanner and FAC-01 "
            "(code_inspection) / FAC-02 (weak_points) factuality audit evaluator."
        ),
    )
)


@server.tool()
def prepare_factuality(
    question: str,
    graph_raw: str,
    code: str | None = None,
    replication_metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Scan code statically for FAC-01/FAC-02 risk hints and produce the structured
    factuality review rubric for the host coding agent."""
    try:
        return prepare_factuality_review(
            question,
            graph_raw,
            code=code,
            replication_metadata=replication_metadata,
        )
    except Exception as exc:
        return format_tool_error(exc, code="prepare_factuality_failed")


@server.tool()
def evaluate_factuality(
    findings: list[dict[str, Any]],
    summary: str = "",
) -> dict[str, Any]:
    """Validate structured FAC-01/FAC-02 findings and emit a canonical ComponentResult."""
    try:
        return evaluate_factuality_findings(findings, summary=summary).to_component_dict()
    except Exception as exc:
        return format_tool_error(exc, code="evaluate_factuality_failed")


def main() -> None:
    """Run the geostars-factuality MCP server."""
    run_mcp_server(server)


if __name__ == "__main__":
    main()
