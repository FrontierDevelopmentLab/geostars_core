"""Local MCP server exposing citation verification and claim-to-source entailment tools."""

from __future__ import annotations

from typing import Any

from geostars_citations_mcp.logic import (
    evaluate_entailment_findings,
    prepare_entailment_review,
    verify_citations_and_metadata,
)
from geostars_core.mcp import MCPServerConfig, create_mcp_server, format_tool_error, run_mcp_server

server = create_mcp_server(
    MCPServerConfig(
        name="geostars-citations",
        instructions=(
            "GeoSTARS Non-Code Validation MCP server: bibliographic citation verification "
            "(CrossRef/OpenAlex/arXiv/HTTP, CIT-00..04) and claim-to-source entailment auditing "
            "(ENT-00..04)."
        ),
    )
)


@server.tool()
def verify_citations(
    answer_text: str,
    sources: list[dict[str, Any]] | None = None,
    verify_online: bool = True,
    timeout_s: float = 10.0,
) -> dict[str, Any]:
    """Extract DOIs, arXiv IDs, URLs, and author-year citations and verify existence and
    metadata consistency via CrossRef, OpenAlex, arXiv, and HTTP (CIT-01..04)."""
    try:
        return verify_citations_and_metadata(
            answer_text,
            sources=sources,
            verify_online=verify_online,
            timeout_s=timeout_s,
        ).to_component_dict()
    except Exception as exc:
        return format_tool_error(exc, code="verify_citations_failed")


@server.tool()
def prepare_entailment(
    question: str,
    answer_text: str,
    citations_result: dict[str, Any] | None = None,
    sources: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Build a structured claim-to-source entailment review brief and ENT-01..03 rubric."""
    try:
        return prepare_entailment_review(
            question,
            answer_text,
            citations_result=citations_result,
            sources=sources,
        )
    except Exception as exc:
        return format_tool_error(exc, code="prepare_entailment_failed")


@server.tool()
def evaluate_entailment(
    findings: list[dict[str, Any]],
    summary: str = "",
) -> dict[str, Any]:
    """Validate structured claim-to-source entailment findings into a canonical ComponentResult."""
    try:
        return evaluate_entailment_findings(findings, summary=summary).to_component_dict()
    except Exception as exc:
        return format_tool_error(exc, code="evaluate_entailment_failed")


def main() -> None:
    """Run the geostars-citations MCP server."""
    run_mcp_server(server)


if __name__ == "__main__":
    main()
