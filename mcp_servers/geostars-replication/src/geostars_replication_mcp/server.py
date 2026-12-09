"""Local MCP server exposing Step 5 (independent GEE replication & truth table) tools."""

from __future__ import annotations

from typing import Any

from geostars_core.mcp import MCPServerConfig, create_mcp_server, format_tool_error, run_mcp_server
from geostars_replication_mcp.logic import evaluate_replication_run, prepare_replication_brief

server = create_mcp_server(
    MCPServerConfig(
        name="geostars-replication",
        instructions=(
            "GeoSTARS Validation Step 5: Independent GEE replication brief generator, "
            "<RESULT> XML + regex numeric extractor, ground-truth tolerance matcher, "
            "and 3-way REP-02..REP-06 truth-table evaluator."
        ),
    )
)


@server.tool()
def prepare_replication(question: str, graph_raw: str) -> dict[str, Any]:
    """Generate the independent GEE re-execution brief for the host coding agent."""
    try:
        return prepare_replication_brief(question, graph_raw)
    except Exception as exc:
        return format_tool_error(exc, code="prepare_replication_failed")


@server.tool()
def evaluate_replication(
    replicated_output: str = "",
    ground_truth: dict[str, Any] | None = None,
    response_text: str | None = None,
    tolerance: float = 0.1,
    execution_error: str | None = None,
) -> dict[str, Any]:
    """Evaluate replicated GEE output against optional ground truth and candidate response,
    building the 3-way truth table (REP-02..REP-06) when both are supplied."""
    try:
        return evaluate_replication_run(
            replicated_output=replicated_output,
            ground_truth=ground_truth,
            response_text=response_text,
            tolerance=tolerance,
            execution_error=execution_error,
        ).to_component_dict()
    except Exception as exc:
        return format_tool_error(exc, code="evaluate_replication_failed")


def main() -> None:
    """Run the geostars-replication MCP server."""
    run_mcp_server(server)


if __name__ == "__main__":
    main()
