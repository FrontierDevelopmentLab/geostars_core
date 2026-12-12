"""Citation existence/metadata verification and claim-to-source entailment MCP server."""

from geostars_citations_mcp.logic import (
    evaluate_entailment_findings,
    extract_citations_from_text,
    prepare_entailment_review,
    verify_citations_and_metadata,
)

__all__ = [
    "evaluate_entailment_findings",
    "extract_citations_from_text",
    "prepare_entailment_review",
    "verify_citations_and_metadata",
]
