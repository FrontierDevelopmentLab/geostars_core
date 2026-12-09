"""GeoSTARS Compatibility MCP server package."""

from geostars_compatibility_mcp.logic import (
    COMPATIBILITY_CRITERIA,
    evaluate_compatibility_findings,
    prepare_compatibility_review,
)

__all__ = [
    "COMPATIBILITY_CRITERIA",
    "evaluate_compatibility_findings",
    "prepare_compatibility_review",
]
