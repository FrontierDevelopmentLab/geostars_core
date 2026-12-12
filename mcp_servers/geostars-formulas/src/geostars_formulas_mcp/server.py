"""Local MCP server exposing Step 4 (formulas & units) + Step 8 (arithmetic) checks."""

from __future__ import annotations

from typing import Any

from geostars_core.mcp import MCPServerConfig, create_mcp_server, format_tool_error, run_mcp_server
from geostars_formulas_mcp.logic import (
    check_formulas_and_maths,
    check_response_arithmetic,
    get_reference_tables,
)

server = create_mcp_server(
    MCPServerConfig(
        name="geostars-formulas",
        instructions=(
            "GeoSTARS Validation Step 4 (+ Step 8 arithmetic): Deterministic verification of "
            "spectral index formulas, band identifiers, unit conversions, safe AST inline "
            "arithmetic checks, and mean-vs-outlier appropriateness."
        ),
    )
)


@server.tool()
def check_formulas(
    question: str,
    graph_raw: str = "",
    code: str | None = None,
    response_text: str | None = None,
    check_arithmetic: bool = True,
) -> dict[str, Any]:
    """Verify spectral indices, code band usage, unit conversions, and inline arithmetic
    (works for both GEE pipelines and non-code prose answers when graph_raw is empty)."""
    try:
        return check_formulas_and_maths(
            question,
            graph_raw,
            code=code,
            response_text=response_text,
            check_arithmetic=check_arithmetic,
        ).to_component_dict()
    except Exception as exc:
        return format_tool_error(exc, code="check_formulas_failed")


@server.tool()
def check_arithmetic(response_text: str) -> dict[str, Any]:
    """Run Step 8 safe AST arithmetic verification and mean-vs-outlier check on response text."""
    try:
        return check_response_arithmetic(response_text).to_component_dict()
    except Exception as exc:
        return format_tool_error(exc, code="check_arithmetic_failed")


@server.tool()
def list_reference_formulas() -> dict[str, Any]:
    """Return reference spectral index definitions and unit conversion patterns."""
    return get_reference_tables()


def main() -> None:
    """Run the geostars-formulas MCP server."""
    run_mcp_server(server)


if __name__ == "__main__":
    main()
