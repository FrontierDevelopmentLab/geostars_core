"""GeoSTARS Step 8 literature & web review skill package."""

from geostars_litwebreview.evaluator import (
    evaluate_litwebreview,
    prepare_review_context,
    render_litwebreview_markdown,
)
from geostars_litwebreview.models import (
    AUTHORITY_TIER_LABELS,
    COMPARABILITY_LABELS,
    MISMATCH_DIMENSION_LABELS,
    SOURCE_TYPE_LABELS,
    ComparabilityLevel,
    ContradictionItem,
    ExternalSource,
    LitWebReviewInput,
    MetricComparison,
    MismatchDimension,
    TriangulationNote,
)
from geostars_litwebreview.search_clients import (
    classify_source_type_and_tier,
    deduplicate_sources,
    normalize_doi,
    search_arxiv,
    search_crossref,
    search_openalex,
    search_scholarly_sources,
)

__all__ = [
    "AUTHORITY_TIER_LABELS",
    "COMPARABILITY_LABELS",
    "MISMATCH_DIMENSION_LABELS",
    "SOURCE_TYPE_LABELS",
    "ComparabilityLevel",
    "ContradictionItem",
    "ExternalSource",
    "LitWebReviewInput",
    "MetricComparison",
    "MismatchDimension",
    "TriangulationNote",
    "classify_source_type_and_tier",
    "deduplicate_sources",
    "evaluate_litwebreview",
    "normalize_doi",
    "prepare_review_context",
    "render_litwebreview_markdown",
    "search_arxiv",
    "search_crossref",
    "search_openalex",
    "search_scholarly_sources",
]
