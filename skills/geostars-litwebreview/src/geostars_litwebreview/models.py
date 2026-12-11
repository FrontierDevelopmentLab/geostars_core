"""Pydantic v2 contracts for Step 8 (``geostars-litwebreview``) external evidence & reviews."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

SourceType = Literal[
    "journal_article",
    "arxiv_preprint",
    "government_agency",
    "scientific_community",
    "news_media",
    "other_web",
]

AuthorityTier = Literal[
    "tier1_authoritative",
    "tier2_scientific_preprint",
    "tier3_news_report",
    "tier4_general_web",
]

ConcordanceStatus = Literal[
    "consistent",
    "partially_consistent",
    "divergent",
    "contradictory",
    "uncomparable",
]

ConsensusVerdict = Literal[
    "strongly_supported",
    "broadly_consistent",
    "partially_consistent",
    "inconclusive",
    "divergent",
    "contradicted",
]

TriangulationAlignment = Literal[
    "confirms",
    "explains_caveat",
    "qualifies",
    "contradicts",
    "contextualizes",
]

ComparabilityLevel = Literal[
    "direct_comparable",
    "partially_comparable",
    "contextual_only",
    "not_comparable",
]

MismatchDimension = Literal[
    "spatial_extent",
    "temporal_span",
    "metric_definition",
    "sensor_methodology",
    "no_direct_answer",
]

SOURCE_TYPE_LABELS: dict[SourceType, str] = {
    "journal_article": "Peer-Reviewed Journal",
    "arxiv_preprint": "arXiv / Preprint",
    "government_agency": "Government / Space Agency",
    "scientific_community": "Scientific Community Report",
    "news_media": "News & Journalism",
    "other_web": "Other Web / Report",
}

AUTHORITY_TIER_LABELS: dict[AuthorityTier, str] = {
    "tier1_authoritative": "Tier 1 (Authoritative)",
    "tier2_scientific_preprint": "Tier 2 (Preprint / Community)",
    "tier3_news_report": "Tier 3 (News / Media)",
    "tier4_general_web": "Tier 4 (General Web)",
}

COMPARABILITY_LABELS: dict[ComparabilityLevel, str] = {
    "direct_comparable": "Direct Comparable Answer",
    "partially_comparable": "Partially Comparable",
    "contextual_only": "Contextual / Indirect Only",
    "not_comparable": "Not Comparable",
}

MISMATCH_DIMENSION_LABELS: dict[MismatchDimension, str] = {
    "spatial_extent": "spatial extent",
    "temporal_span": "temporal span",
    "metric_definition": "metric definition",
    "sensor_methodology": "sensor/methodology",
    "no_direct_answer": "no direct answer",
}


class ExternalSource(BaseModel):
    """Single external literature, agency, scientific community, news, or web citation."""

    model_config = ConfigDict(extra="allow")

    title: str = Field(..., min_length=1)
    url: str = ""
    doi: str = ""
    arxiv_id: str = ""
    source_type: SourceType = "other_web"
    authority_tier: AuthorityTier | None = None
    venue_or_org: str = ""
    authors: list[str] = Field(default_factory=list)
    year: int | None = Field(default=None, ge=1800, le=2100)
    published_date: str = ""
    cited_by_count: int | None = Field(default=None, ge=0)
    key_finding: str = ""
    reported_metrics: list[str] = Field(default_factory=list)
    relevance: str = ""
    comparability: ComparabilityLevel | None = None
    mismatch_dimensions: list[MismatchDimension] = Field(default_factory=list)
    comparability_notes: str = ""
    discovered_via: str = ""


class MetricComparison(BaseModel):
    """Comparison of a candidate numeric EO metric against an external reported figure or range."""

    model_config = ConfigDict(extra="allow")

    metric: str = Field(..., min_length=1)
    candidate_value: float | None = None
    external_value: float | None = None
    external_min: float | None = None
    external_max: float | None = None
    unit: str = ""
    source_title: str = ""
    source_url: str = ""
    comparability: ComparabilityLevel | None = None
    mismatch_dimensions: list[MismatchDimension] = Field(default_factory=list)
    concordance: ConcordanceStatus | None = None
    relative_diff: float | None = None
    notes: str = ""


class TriangulationNote(BaseModel):
    """Reconciliation between Steps 1-7 internal validation findings and external evidence."""

    model_config = ConfigDict(extra="allow")

    prior_step: str = Field(..., min_length=1)
    check_ids: list[str] = Field(default_factory=list)
    internal_finding: str = Field(..., min_length=1)
    external_context: str = Field(..., min_length=1)
    alignment: TriangulationAlignment = "contextualizes"
    supporting_sources: list[str] = Field(default_factory=list)


class ContradictionItem(BaseModel):
    """Explicit contradiction or major anomaly flagged against authoritative external evidence."""

    model_config = ConfigDict(extra="allow")

    claim: str = Field(..., min_length=1)
    external_evidence: str = Field(..., min_length=1)
    severity: Literal["warning", "critical"] = "warning"
    source_title: str = ""
    source_url: str = ""
    explanation: str = ""


class LitWebReviewInput(BaseModel):
    """Merged evidence payload submitted by the host agent to ``litreview evaluate``."""

    model_config = ConfigDict(extra="allow")

    question_id: str = ""
    question: str = ""
    queries_executed: list[str] = Field(default_factory=list)
    sources: list[ExternalSource] = Field(default_factory=list)
    metric_comparisons: list[MetricComparison] = Field(default_factory=list)
    triangulation_notes: list[TriangulationNote] = Field(default_factory=list)
    contradictions: list[ContradictionItem] = Field(default_factory=list)
    consensus_verdict: ConsensusVerdict | None = None
    comparability_assessment: str = ""
    qualitative_assessment: str = ""
    executive_synthesis: str = ""
    additional_findings: list[dict[str, Any]] = Field(default_factory=list)
    unavailable_reason: str = ""
