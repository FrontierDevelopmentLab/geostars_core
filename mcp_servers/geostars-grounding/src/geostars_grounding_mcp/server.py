"""Local MCP server exposing tool-trace auditing and GEE computational oracle tools."""

from __future__ import annotations

from typing import Any

from geostars_core.mcp import MCPServerConfig, create_mcp_server, format_tool_error, run_mcp_server
from geostars_grounding_mcp.logic import (
    evaluate_oracle_concordance,
    evaluate_tool_trace_audit,
    prepare_oracle_brief,
    prepare_tool_trace_review,
)

server = create_mcp_server(
    MCPServerConfig(
        name="geostars-grounding",
        instructions=(
            "GeoSTARS Non-Code Validation MCP server: agentic/API tool-trace auditing "
            "(TLC-00..04) and optional independent GEE oracle cross-checking (ORC-00..03)."
        ),
    )
)


@server.tool()
def prepare_tool_trace(
    question: str,
    answer_text: str,
    tool_trace: list[dict[str, Any]],
) -> dict[str, Any]:
    """Run deterministic parameter, faithfulness, and silent-failure diagnostics on a tool trace
    and return the TLC-01..04 review brief."""
    try:
        return prepare_tool_trace_review(question, answer_text, tool_trace)
    except Exception as exc:
        return format_tool_error(exc, code="prepare_tool_trace_failed")


@server.tool()
def evaluate_tool_trace(
    question: str,
    answer_text: str,
    tool_trace: list[dict[str, Any]],
    findings: list[dict[str, Any]] | None = None,
    summary: str = "",
) -> dict[str, Any]:
    """Evaluate tool selection, parameter sanity, payload-to-prose faithfulness, and silent
    failure masking into a canonical ComponentResult (TLC-01..04)."""
    try:
        return evaluate_tool_trace_audit(
            question,
            answer_text,
            tool_trace,
            findings=findings,
            summary=summary,
        ).to_component_dict()
    except Exception as exc:
        return format_tool_error(exc, code="evaluate_tool_trace_failed")


@server.tool()
def prepare_oracle(question: str, answer_text: str) -> dict[str, Any]:
    """Build an independent GEE empirical cross-check brief for an EO-computable non-code answer."""
    try:
        return prepare_oracle_brief(question, answer_text)
    except Exception as exc:
        return format_tool_error(exc, code="prepare_oracle_failed")


@server.tool()
def evaluate_oracle(
    answer_text: str = "",
    oracle_output: str = "",
    tolerance: float = 0.15,
    execution_error: str | None = None,
    unavailable_reason: str | None = None,
) -> dict[str, Any]:
    """Evaluate unit-normalized concordance between a non-code candidate answer and an
    independent GEE oracle run (ORC-01..03), or record a clean ORC-00 SKIP."""
    try:
        return evaluate_oracle_concordance(
            answer_text,
            oracle_output=oracle_output,
            tolerance=tolerance,
            execution_error=execution_error,
            unavailable_reason=unavailable_reason,
        ).to_component_dict()
    except Exception as exc:
        return format_tool_error(exc, code="evaluate_oracle_failed")


def main() -> None:
    """Run the geostars-grounding MCP server."""
    run_mcp_server(server)


if __name__ == "__main__":
    main()
