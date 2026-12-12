"""Deterministic Step 8 (``geostars-litwebreview``) preparation, evaluation & Markdown export."""

from __future__ import annotations

import math
import re
from typing import Any
from urllib.parse import urlparse

from geostars_core.reporting import render_md_help_link
from geostars_core.validation import (
    ComponentResult,
    Severity,
    ValidationFinding,
    ValidationStatus,
    extract_numeric_results,
    parse_validation_mermaid,
)
from geostars_litwebreview.models import (
    AUTHORITY_TIER_LABELS,
    COMPARABILITY_LABELS,
    MISMATCH_DIMENSION_LABELS,
    SOURCE_TYPE_LABELS,
    ComparabilityLevel,
    ConcordanceStatus,
    ConsensusVerdict,
    ExternalSource,
    LitWebReviewInput,
    MetricComparison,
    MismatchDimension,
    SourceType,
)
from geostars_litwebreview.search_clients import deduplicate_sources, normalize_doi

_DOI_RE = re.compile(r"^10\.\d{4,9}/\S+$", re.IGNORECASE)
_ISO_YEAR_RE = re.compile(r"\b(19\d{2}|20\d{2})\b")

_EFFECTIVE_COMP_LABELS: dict[str, str] = {
    **{str(k): v for k, v in COMPARABILITY_LABELS.items()},
    "unclassified": "Unclassified",
}


def prepare_review_context(
    *,
    question: str,
    question_id: str = "q001",
    answer_text: str | None = None,
    graph_raw: str | None = None,
    prior_state: dict[str, Any] | None = None,
    include_eve: bool = False,
) -> dict[str, Any]:
    """Assemble candidate claims, Steps 1-7 outcomes, and multi-tier search queries."""
    numeric_items = extract_numeric_results(answer_text or "")
    datasets: list[str] = []
    if graph_raw and graph_raw.strip():
        graph = parse_validation_mermaid(graph_raw)
        datasets = graph.referenced_datasets()

    years = sorted(set(_ISO_YEAR_RE.findall(f"{question}\n{graph_raw or ''}\n{answer_text or ''}")))
    prior_summary, open_caveats = _summarize_prior_steps(prior_state)

    clean_q = " ".join(question.split()).strip()
    short_topic = clean_q.rstrip("?")
    if len(short_topic) > 120:
        short_topic = short_topic[:117].rstrip() + "..."

    suggested_queries = {
        "journal_and_scholarly": [
            f"{short_topic} satellite remote sensing",
            f"{short_topic} {' '.join(datasets[:2])}".strip() if datasets else short_topic,
        ],
        "arxiv_preprints": [f"{short_topic} Earth observation"],
        "government_and_space_agencies": [
            f"{short_topic} Copernicus OR ESA OR NASA OR USGS OR NOAA official report",
            f"{short_topic} government agency official estimate",
        ],
        "scientific_community": [
            f"{short_topic} scientific assessment OR monitoring network report",
        ],
        "news_and_web": [
            f"{short_topic} news report OR analysis",
        ],
    }

    return {
        "component": "litwebreview",
        "question_id": question_id,
        "question": clean_q,
        "candidate_numeric_claims": [
            {
                "variable_name": it.variable_name,
                "value": it.value,
                "unit": it.unit,
                "source": it.source,
            }
            for it in numeric_items
        ],
        "referenced_datasets": datasets,
        "detected_years": years,
        "prior_steps_summary": prior_summary,
        "open_caveats_to_triangulate": open_caveats,
        "suggested_queries": suggested_queries,
        "required_source_dimensions": [
            "Peer-reviewed journal articles (OpenAlex / CrossRef / publishers)",
            "Preprints (arXiv)",
            (
                "Government & space agencies "
                "(Copernicus EMS, ESA, NASA, USGS, NOAA, national agencies)"
            ),
            "Scientific community reports & monitoring networks",
            "Reputable news, journalism, and any other relevant web information",
        ],
        "optional_sources": {
            "geostars_eve": {
                "enabled": bool(include_eve),
                "default_enabled": False,
                "mcp_server": "geostars-eve",
                "collections": [
                    "ESA EO Knowledge Base",
                    "EVE open access",
                    "Wiley AI Gateway",
                    "Wikipedia EO",
                ],
                "guidance": (
                    "User explicitly requested ESA EVE: optionally query the `geostars-eve` "
                    "MCP server via `retrieve_eve_passages` (preferred, no generation tokens) "
                    "or `query_eve` and record retrieved citations with `discovered_via: 'eve'`."
                    if include_eve
                    else (
                        "Disabled by default: do NOT call the `geostars-eve` MCP server unless "
                        "the user explicitly asks to include ESA EVE in the review."
                    )
                ),
            }
        },
        "comparability_guidelines": {
            "levels": dict(COMPARABILITY_LABELS),
            "mismatch_dimensions": dict(MISMATCH_DIMENSION_LABELS),
            "guidance": (
                "Explicitly classify every retrieved source and metric comparison as "
                "'direct_comparable', 'partially_comparable', 'contextual_only', or "
                "'not_comparable'. Record 'mismatch_dimensions' whenever an item covers a "
                "larger/different spatial extent, different temporal span, different metric "
                "definition/unit, incompatible sensor/methodology, or offers no direct answer."
            ),
        },
        "instructions": (
            "1. Run `./scripts/litreview search` for OpenAlex/arXiv/CrossRef scholarly hits. "
            "2. Run live web searches across government/space agencies, scientific communities, "
            "reputable news, and other relevant web reports. "
            "3. Classify each source's comparability (`direct_comparable`, `partially_comparable`, "
            "`contextual_only`, `not_comparable`) and `mismatch_dimensions` (spatial extent, "
            "temporal span, metric definition, sensor/methodology, no direct answer). "
            "4. Compare candidate numbers and conclusions alongside Steps 1-7 caveats, "
            "write `litwebreview_evidence.json`, and run `./scripts/litreview evaluate`."
        ),
    }


def _summarize_prior_steps(
    prior_state: dict[str, Any] | None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Extract per-step statuses and WARNING/CRITICAL caveats from Steps 1-7."""
    if not isinstance(prior_state, dict):
        return [], []

    steps_summary: list[dict[str, Any]] = []
    open_caveats: list[dict[str, Any]] = []

    raw_steps = prior_state.get("steps")
    if isinstance(raw_steps, dict):
        iterable: list[dict[str, Any]] = [
            v for k, v in raw_steps.items() if k != "litwebreview" and isinstance(v, dict)
        ]
        iterable.sort(key=lambda item: int(item.get("order", 99)))
        for st in iterable:
            comp_name = str(st.get("step", ""))
            res = st.get("result")
            findings = res.get("findings") if isinstance(res, dict) else []
            status = str(st.get("status") or st.get("run_state") or "pending")
            steps_summary.append(
                {
                    "step": comp_name,
                    "status": status,
                    "findings_count": len(findings) if isinstance(findings, list) else 0,
                }
            )
            _collect_caveat_findings(comp_name, findings, open_caveats)
    elif isinstance(prior_state.get("components"), list):
        for comp in prior_state["components"]:
            if not isinstance(comp, dict) or comp.get("component") == "litwebreview":
                continue
            comp_name = str(comp.get("component", ""))
            findings = comp.get("findings") or []
            steps_summary.append(
                {
                    "step": comp_name,
                    "status": str(comp.get("status", "skip")),
                    "findings_count": len(findings) if isinstance(findings, list) else 0,
                }
            )
            _collect_caveat_findings(comp_name, findings, open_caveats)

    return steps_summary, open_caveats


def _collect_caveat_findings(
    component: str,
    findings: Any,
    target: list[dict[str, Any]],
) -> None:
    if not isinstance(findings, list):
        return
    for item in findings:
        if not isinstance(item, dict):
            continue
        sev = str(item.get("severity", "info")).lower()
        st = str(item.get("status", "pass")).lower()
        if sev in {"warning", "critical"} or st in {"warn", "fail"}:
            target.append(
                {
                    "step": component,
                    "check_id": str(item.get("check_id", "")),
                    "check_name": str(item.get("check_name", "")),
                    "severity": sev,
                    "message": str(item.get("message", "")),
                }
            )


def _norm_ref_key(text: str) -> str:
    return text.strip().rstrip("/").lower()


def _match_source_for_comparison(
    comp: MetricComparison,
    sources_by_url: dict[str, ExternalSource],
    sources_by_title: dict[str, ExternalSource],
) -> ExternalSource | None:
    if comp.source_url.strip():
        hit = sources_by_url.get(_norm_ref_key(comp.source_url))
        if hit is not None:
            return hit
    if comp.source_title.strip():
        return sources_by_title.get(_norm_ref_key(comp.source_title))
    return None


def _resolve_source_comparabilities(
    sources: list[ExternalSource],
    comparisons: list[MetricComparison],
) -> tuple[list[str], dict[str, int], list[MismatchDimension]]:
    """Resolve effective comparability per source and aggregate mismatch dimensions."""
    by_url_comps: dict[str, list[MetricComparison]] = {}
    by_title_comps: dict[str, list[MetricComparison]] = {}
    for comp in comparisons:
        if comp.source_url.strip():
            by_url_comps.setdefault(_norm_ref_key(comp.source_url), []).append(comp)
        if comp.source_title.strip():
            by_title_comps.setdefault(_norm_ref_key(comp.source_title), []).append(comp)

    effective_levels: list[str] = []
    counts: dict[str, int] = {
        "direct_comparable": 0,
        "partially_comparable": 0,
        "contextual_only": 0,
        "not_comparable": 0,
        "unclassified": 0,
    }
    observed_mismatches: list[MismatchDimension] = []

    def _add_mismatch(dim: MismatchDimension) -> None:
        if dim not in observed_mismatches:
            observed_mismatches.append(dim)

    for src in sources:
        for dim in src.mismatch_dimensions:
            _add_mismatch(dim)

        linked: list[MetricComparison] = []
        if src.url.strip():
            linked.extend(by_url_comps.get(_norm_ref_key(src.url), []))
        if src.title.strip():
            for comp in by_title_comps.get(_norm_ref_key(src.title), []):
                if comp not in linked:
                    linked.append(comp)

        eff: str
        if src.comparability is not None:
            eff = src.comparability
        elif linked:
            comparable_links = [
                c
                for c in linked
                if c.concordance != "uncomparable"
                and c.comparability not in {"contextual_only", "not_comparable"}
            ]
            if comparable_links:
                has_mismatch = bool(src.mismatch_dimensions) or any(
                    c.comparability == "partially_comparable" or bool(c.mismatch_dimensions)
                    for c in comparable_links
                )
                eff = "partially_comparable" if has_mismatch else "direct_comparable"
            else:
                noncomp_levels = [
                    c.comparability
                    for c in linked
                    if c.comparability in {"not_comparable", "contextual_only"}
                ]
                eff = noncomp_levels[0] if noncomp_levels else "not_comparable"
        else:
            eff = "unclassified"

        if eff == "contextual_only" and not src.mismatch_dimensions:
            _add_mismatch("no_direct_answer")

        effective_levels.append(eff)
        counts[eff] = counts.get(eff, 0) + 1

    for comp in comparisons:
        for dim in comp.mismatch_dimensions:
            _add_mismatch(dim)

    return effective_levels, counts, observed_mismatches


def _format_mismatch_dims(dims: list[MismatchDimension]) -> str:
    return ", ".join(MISMATCH_DIMENSION_LABELS[d] for d in dims)


def _score_metric_comparison(
    comp: MetricComparison,
    tolerance: float,
    *,
    eff_comparability: ComparabilityLevel | None = None,
    eff_mismatches: list[MismatchDimension] | None = None,
) -> tuple[ConcordanceStatus, float | None]:
    """Deterministically score candidate vs. external value or ``[min, max]`` range."""
    mismatches = eff_mismatches or []

    # Guard 1: Non-comparable or contextual-only references must not be scored as numeric failures.
    if eff_comparability in {"not_comparable", "contextual_only"}:
        if comp.concordance is not None:
            return comp.concordance, comp.relative_diff
        return "uncomparable", None

    if comp.concordance is not None and comp.candidate_value is None:
        return comp.concordance, comp.relative_diff

    cand = comp.candidate_value
    if cand is None or not math.isfinite(cand):
        return comp.concordance or "uncomparable", None

    is_partial = eff_comparability == "partially_comparable" or bool(mismatches)

    # Range check when external_min and external_max are provided
    if (
        comp.external_min is not None
        and comp.external_max is not None
        and math.isfinite(comp.external_min)
        and math.isfinite(comp.external_max)
    ):
        lo = min(comp.external_min, comp.external_max)
        hi = max(comp.external_min, comp.external_max)
        if lo <= cand <= hi:
            return comp.concordance or "consistent", 0.0
        nearest = lo if cand < lo else hi
        denom = abs(nearest) if abs(nearest) > 1e-12 else 1.0
        rel = abs(cand - nearest) / denom
        status = _classify_rel_diff(
            rel, tolerance, override=comp.concordance, cap_contradiction=is_partial
        )
        return status, round(rel, 4)

    ext = comp.external_value
    if ext is None or not math.isfinite(ext):
        return comp.concordance or "uncomparable", None

    rel = abs(cand - ext) if abs(ext) <= 1e-12 else abs(cand - ext) / abs(ext)
    status = _classify_rel_diff(
        rel, tolerance, override=comp.concordance, cap_contradiction=is_partial
    )
    return status, round(rel, 4)


def _classify_rel_diff(
    rel: float,
    tolerance: float,
    *,
    override: ConcordanceStatus | None = None,
    cap_contradiction: bool = False,
) -> ConcordanceStatus:
    if override is not None:
        return override
    if rel <= tolerance:
        return "consistent"
    if rel <= tolerance * 2.0:
        return "partially_consistent"
    if rel <= tolerance * 4.0 or cap_contradiction:
        return "divergent"
    return "contradictory"


def _verify_source_urls(sources: list[ExternalSource]) -> tuple[list[str], list[str]]:
    """Return ``(valid_issues_warnings, verified_ids)`` for URL/DOI integrity."""
    warnings: list[str] = []
    verified: list[str] = []
    for idx, src in enumerate(sources, start=1):
        has_url = False
        has_doi = False
        if src.url.strip():
            parsed = urlparse(src.url.strip())
            if parsed.scheme in {"http", "https"} and bool(parsed.netloc):
                has_url = True
                verified.append(src.url.strip())
            else:
                warnings.append(f"Source #{idx} ('{src.title}') has malformed URL: '{src.url}'.")
        if src.doi.strip():
            norm = normalize_doi(src.doi)
            if _DOI_RE.match(norm):
                has_doi = True
                verified.append(f"doi:{norm}")
            else:
                warnings.append(f"Source #{idx} ('{src.title}') has malformed DOI: '{src.doi}'.")
        if not has_url and not has_doi and not src.arxiv_id.strip():
            warnings.append(
                f"Source #{idx} ('{src.title}') lacks a verifiable URL, DOI, or arXiv ID."
            )
    return warnings, verified


def _derive_consensus_verdict(
    review: LitWebReviewInput,
    sources: list[ExternalSource],
    scored_comparisons: list[dict[str, Any]],
    *,
    n_direct: int,
    n_partial: int,
) -> ConsensusVerdict:
    if review.consensus_verdict is not None:
        return review.consensus_verdict
    if not sources:
        return "inconclusive"
    if any(c.severity == "critical" for c in review.contradictions):
        return "contradicted"
    comparable_statuses = [
        str(mc.get("concordance", ""))
        for mc in scored_comparisons
        if mc.get("concordance") != "uncomparable"
    ]
    if "contradictory" in comparable_statuses:
        return "contradicted"
    if "divergent" in comparable_statuses or review.contradictions:
        return "divergent"
    if n_direct == 0 and n_partial == 0:
        return "inconclusive"
    if n_direct == 0 and n_partial >= 1:
        return "partially_consistent"
    if "partially_consistent" in comparable_statuses:
        return "partially_consistent"
    has_tier1 = any(s.authority_tier == "tier1_authoritative" for s in sources)
    if (
        len(sources) >= 3
        and has_tier1
        and n_direct >= 1
        and ("consistent" in comparable_statuses or not comparable_statuses)
    ):
        return "strongly_supported"
    return "broadly_consistent"


def evaluate_litwebreview(
    review: LitWebReviewInput,
    *,
    prior_state: dict[str, Any] | None = None,
    tolerance: float = 0.25,
) -> ComponentResult:
    """Evaluate collected literature & web evidence into a canonical ``ComponentResult``."""
    if review.unavailable_reason.strip():
        return ComponentResult.skip("litwebreview", review.unavailable_reason.strip())

    deduped_sources = deduplicate_sources(review.sources)
    findings: list[ValidationFinding] = []

    effective_levels, comp_counts, observed_mismatches = _resolve_source_comparabilities(
        deduped_sources, review.metric_comparisons
    )
    n_sources = len(deduped_sources)
    n_direct = comp_counts["direct_comparable"]
    n_partial = comp_counts["partially_comparable"]
    n_contextual = comp_counts["contextual_only"]
    n_notcomp = comp_counts["not_comparable"]
    n_unclass = comp_counts["unclassified"]
    n_indirect = n_contextual + n_notcomp
    mismatch_str = _format_mismatch_dims(observed_mismatches)
    custom_comp_note = review.comparability_assessment.strip()

    # LIT-01: Direct answer comparability & scope alignment
    comp_details: dict[str, Any] = {
        "source_count": n_sources,
        "comparability_counts": comp_counts,
        "direct_comparable_count": n_direct,
        "partially_comparable_count": n_partial,
        "contextual_or_noncomparable_count": n_indirect,
        "unclassified_count": n_unclass,
        "observed_mismatch_dimensions": list(observed_mismatches),
    }
    if n_sources == 0:
        findings.append(
            ValidationFinding(
                component="litwebreview",
                check_id="LIT-01",
                check_name="answer_comparability",
                status=ValidationStatus.WARN,
                severity=Severity.WARNING,
                message=(
                    "No external sources were supplied to assess direct answer comparability "
                    "(spatial extent, temporal span, and metric definition alignment)."
                ),
                details=comp_details,
            )
        )
    elif n_direct >= 1:
        parts = [f"{n_direct} of {n_sources} external source(s) provide a direct comparable answer"]
        if n_partial:
            parts.append(f"{n_partial} partially comparable")
        if n_indirect:
            parts.append(f"{n_indirect} contextual/not comparable")
        if n_unclass:
            parts.append(f"{n_unclass} unclassified")
        msg = "; ".join(parts)
        if mismatch_str:
            msg += f" (noted mismatches on non-direct items: {mismatch_str})"
        msg += "."
        if custom_comp_note:
            msg = f"{msg} {custom_comp_note}"
        findings.append(
            ValidationFinding(
                component="litwebreview",
                check_id="LIT-01",
                check_name="answer_comparability",
                status=ValidationStatus.PASS,
                severity=Severity.INFO,
                message=msg,
                details=comp_details,
            )
        )
    elif n_partial >= 1:
        msg = (
            f"No external source provides a direct comparable answer; {n_partial} of {n_sources} "
            "source(s) are only partially comparable"
        )
        if n_indirect:
            msg += f" and {n_indirect} are contextual/not comparable"
        if n_unclass:
            msg += f" ({n_unclass} unclassified)"
        if mismatch_str:
            msg += f" (mismatches: {mismatch_str})"
        msg += (
            ". External comparison is constrained by spatial extent, temporal span, "
            "metric definition, or methodology differences."
        )
        if custom_comp_note:
            msg = f"{msg} {custom_comp_note}"
        findings.append(
            ValidationFinding(
                component="litwebreview",
                check_id="LIT-01",
                check_name="answer_comparability",
                status=ValidationStatus.WARN,
                severity=Severity.WARNING,
                message=msg,
                details=comp_details,
            )
        )
    elif n_indirect >= 1:
        detail_bits = [f"{n_contextual} contextual only", f"{n_notcomp} not comparable"]
        if n_unclass:
            detail_bits.append(f"{n_unclass} unclassified")
        msg = (
            f"None of the {n_sources} retrieved source(s) provide a direct or comparable answer "
            f"({', '.join(detail_bits)})"
        )
        if mismatch_str:
            msg += f" — reasons: {mismatch_str}"
        msg += ". Treat external findings as indirect/background context only."
        if custom_comp_note:
            msg = f"{msg} {custom_comp_note}"
        findings.append(
            ValidationFinding(
                component="litwebreview",
                check_id="LIT-01",
                check_name="answer_comparability",
                status=ValidationStatus.WARN,
                severity=Severity.WARNING,
                message=msg,
                details=comp_details,
            )
        )
    else:
        msg = (
            f"Comparability was not explicitly classified for the {n_sources} retrieved source(s) "
            "and none backed a comparable metric comparison; classify each source's spatial, "
            "temporal, and metric comparability explicitly."
        )
        if custom_comp_note:
            msg = f"{msg} {custom_comp_note}"
        findings.append(
            ValidationFinding(
                component="litwebreview",
                check_id="LIT-01",
                check_name="answer_comparability",
                status=ValidationStatus.WARN,
                severity=Severity.WARNING,
                message=msg,
                details=comp_details,
            )
        )

    # LIT-02: Source coverage & authority diversity
    source_type_counts: dict[SourceType, int] = {}
    tier_counts: dict[str, int] = {}
    for src in deduped_sources:
        source_type_counts[src.source_type] = source_type_counts.get(src.source_type, 0) + 1
        tier_key = src.authority_tier or "tier4_general_web"
        tier_counts[tier_key] = tier_counts.get(tier_key, 0) + 1

    n_types = len(source_type_counts)
    n_authoritative = tier_counts.get("tier1_authoritative", 0) + tier_counts.get(
        "tier2_scientific_preprint", 0
    )

    if n_sources == 0:
        findings.append(
            ValidationFinding(
                component="litwebreview",
                check_id="LIT-02",
                check_name="source_coverage",
                status=ValidationStatus.WARN,
                severity=Severity.WARNING,
                message=(
                    "No external literature, agency, or web sources were supplied for Step 8 "
                    "review; external validity remains unverified."
                ),
                details={"source_count": 0, "source_type_counts": dict(source_type_counts)},
            )
        )
    elif n_sources < 2 or n_authoritative == 0:
        findings.append(
            ValidationFinding(
                component="litwebreview",
                check_id="LIT-02",
                check_name="source_coverage",
                status=ValidationStatus.WARN,
                severity=Severity.WARNING,
                message=(
                    f"Limited external source coverage ({n_sources} source(s) across "
                    f"{n_types} category(ies); {n_authoritative} peer-reviewed/agency/preprint "
                    "source(s)). Broaden search to journals, arXiv, or official agencies."
                ),
                details={
                    "source_count": n_sources,
                    "source_type_counts": dict(source_type_counts),
                    "tier_counts": tier_counts,
                    "comparability_counts": comp_counts,
                },
            )
        )
    else:
        type_summary = ", ".join(
            f"{SOURCE_TYPE_LABELS[k]}: {v}"
            for k, v in sorted(source_type_counts.items())
        )
        findings.append(
            ValidationFinding(
                component="litwebreview",
                check_id="LIT-02",
                check_name="source_coverage",
                status=ValidationStatus.PASS,
                severity=Severity.INFO,
                message=(
                    f"Reviewed {n_sources} unique external source(s) across {n_types} "
                    f"category(ies) ({type_summary})."
                ),
                details={
                    "source_count": n_sources,
                    "source_type_counts": source_type_counts,
                    "tier_counts": tier_counts,
                    "comparability_counts": comp_counts,
                },
            )
        )

    # LIT-03: Quantitative concordance (comparability-aware)
    sources_by_url = {_norm_ref_key(s.url): s for s in deduped_sources if s.url.strip()}
    sources_by_title = {_norm_ref_key(s.title): s for s in deduped_sources if s.title.strip()}

    scored_comparisons: list[dict[str, Any]] = []
    scored_meta: list[
        tuple[
            MetricComparison,
            ConcordanceStatus,
            float | None,
            list[MismatchDimension],
            dict[str, Any],
        ]
    ] = []
    comparable_metrics: set[str] = set()

    for comp in review.metric_comparisons:
        matched_src = _match_source_for_comparison(comp, sources_by_url, sources_by_title)
        eff_comp: ComparabilityLevel | None = comp.comparability or (
            matched_src.comparability if matched_src is not None else None
        )
        eff_mismatches: list[MismatchDimension] = list(
            dict.fromkeys(
                [
                    *comp.mismatch_dimensions,
                    *(matched_src.mismatch_dimensions if matched_src is not None else []),
                ]
            )
        )
        status_label, rel_diff = _score_metric_comparison(
            comp,
            tolerance,
            eff_comparability=eff_comp,
            eff_mismatches=eff_mismatches,
        )
        comp_dict = comp.model_dump()
        comp_dict["comparability"] = eff_comp
        comp_dict["mismatch_dimensions"] = list(eff_mismatches)
        comp_dict["concordance"] = status_label
        comp_dict["relative_diff"] = rel_diff
        scored_comparisons.append(comp_dict)
        scored_meta.append((comp, status_label, rel_diff, eff_mismatches, comp_dict))
        if status_label != "uncomparable" and eff_comp not in {"not_comparable", "contextual_only"}:
            comparable_metrics.add(comp.metric.strip().lower())

    for comp, status_label, rel_diff, eff_mismatches, comp_dict in scored_meta:
        src_name = comp.source_title or "external source"
        diff_str = f" (rel diff {rel_diff:.1%})" if rel_diff is not None else ""
        mm_note = (
            f" [mismatches: {_format_mismatch_dims(eff_mismatches)}]"
            if eff_mismatches
            else ""
        )
        if status_label == "contradictory":
            findings.append(
                ValidationFinding(
                    component="litwebreview",
                    check_id="LIT-03",
                    check_name="quantitative_concordance",
                    status=ValidationStatus.FAIL,
                    severity=Severity.CRITICAL,
                    message=(
                        f"Metric '{comp.metric}' contradicts external reference "
                        f"'{src_name}'{diff_str}.{mm_note} {comp.notes}".strip()
                    ),
                    details=comp_dict,
                )
            )
        elif status_label in {"divergent", "partially_consistent"}:
            findings.append(
                ValidationFinding(
                    component="litwebreview",
                    check_id="LIT-03",
                    check_name="quantitative_concordance",
                    status=ValidationStatus.WARN,
                    severity=Severity.WARNING,
                    message=(
                        f"Metric '{comp.metric}' is {status_label.replace('_', ' ')} with "
                        f"'{src_name}'{diff_str}.{mm_note} {comp.notes}".strip()
                    ),
                    details=comp_dict,
                )
            )
        elif status_label == "consistent":
            findings.append(
                ValidationFinding(
                    component="litwebreview",
                    check_id="LIT-03",
                    check_name="quantitative_concordance",
                    status=ValidationStatus.PASS,
                    severity=Severity.INFO,
                    message=(
                        f"Metric '{comp.metric}' agrees with external reference "
                        f"'{src_name}'{diff_str}.{mm_note}".strip()
                    ),
                    details=comp_dict,
                )
            )
        else:  # "uncomparable"
            reason_bits = [
                _format_mismatch_dims(eff_mismatches),
                comp.notes.strip(),
            ]
            reason_txt = "; ".join(b for b in reason_bits if b) or "scope or definition mismatch"
            if comp.metric.strip().lower() in comparable_metrics:
                findings.append(
                    ValidationFinding(
                        component="litwebreview",
                        check_id="LIT-03",
                        check_name="quantitative_concordance",
                        status=ValidationStatus.PASS,
                        severity=Severity.INFO,
                        message=(
                            f"Metric '{comp.metric}' vs. '{src_name}' is not directly comparable "
                            f"({reason_txt}); retained as context and excluded from contradiction "
                            "scoring because a comparable reference exists."
                        ),
                        details=comp_dict,
                    )
                )
            else:
                findings.append(
                    ValidationFinding(
                        component="litwebreview",
                        check_id="LIT-03",
                        check_name="quantitative_concordance",
                        status=ValidationStatus.WARN,
                        severity=Severity.WARNING,
                        message=(
                            f"Metric '{comp.metric}' cannot be directly compared quantitatively "
                            f"against '{src_name}' ({reason_txt})."
                        ),
                        details=comp_dict,
                    )
                )

    # LIT-04: Qualitative / scientific consensus (bounded by comparability)
    consensus = _derive_consensus_verdict(
        review,
        deduped_sources,
        scored_comparisons,
        n_direct=n_direct,
        n_partial=n_partial,
    )
    qual_msg = review.qualitative_assessment.strip() or (
        f"External literature and web evidence verdict: {consensus.replace('_', ' ')}."
    )
    if consensus == "contradicted":
        findings.append(
            ValidationFinding(
                component="litwebreview",
                check_id="LIT-04",
                check_name="qualitative_consensus",
                status=ValidationStatus.FAIL,
                severity=Severity.CRITICAL,
                message=qual_msg,
                details={"consensus_verdict": consensus},
            )
        )
    elif consensus in {"divergent", "partially_consistent", "inconclusive"}:
        findings.append(
            ValidationFinding(
                component="litwebreview",
                check_id="LIT-04",
                check_name="qualitative_consensus",
                status=ValidationStatus.WARN,
                severity=Severity.WARNING,
                message=qual_msg,
                details={"consensus_verdict": consensus},
            )
        )
    else:
        findings.append(
            ValidationFinding(
                component="litwebreview",
                check_id="LIT-04",
                check_name="qualitative_consensus",
                status=ValidationStatus.PASS,
                severity=Severity.INFO,
                message=qual_msg,
                details={"consensus_verdict": consensus},
            )
        )

    # LIT-05: Steps 1-7 triangulation
    prior_summary, open_caveats = _summarize_prior_steps(prior_state)
    triangulation_dicts = [t.model_dump() for t in review.triangulation_notes]
    if review.triangulation_notes:
        contradicting_tri = [t for t in review.triangulation_notes if t.alignment == "contradicts"]
        if contradicting_tri:
            for item in contradicting_tri:
                findings.append(
                    ValidationFinding(
                        component="litwebreview",
                        check_id="LIT-05",
                        check_name="validation_triangulation",
                        status=ValidationStatus.WARN,
                        severity=Severity.WARNING,
                        message=(
                            f"External evidence contradicts prior Step '{item.prior_step}' "
                            f"({', '.join(item.check_ids) or 'internal finding'}): "
                            f"{item.external_context}"
                        ),
                        details=item.model_dump(),
                    )
                )
        else:
            findings.append(
                ValidationFinding(
                    component="litwebreview",
                    check_id="LIT-05",
                    check_name="validation_triangulation",
                    status=ValidationStatus.PASS,
                    severity=Severity.INFO,
                    message=(
                        f"Triangulated external evidence across {len(review.triangulation_notes)} "
                        "prior validation finding(s) from Steps 1-7."
                    ),
                    details={"triangulation_count": len(review.triangulation_notes)},
                )
            )
    elif open_caveats:
        findings.append(
            ValidationFinding(
                component="litwebreview",
                check_id="LIT-05",
                check_name="validation_triangulation",
                status=ValidationStatus.WARN,
                severity=Severity.WARNING,
                message=(
                    f"{len(open_caveats)} open warning/critical caveat(s) from Steps 1-7 were "
                    "not explicitly triangulated against external sources."
                ),
                details={"open_caveats_count": len(open_caveats)},
            )
        )

    # LIT-06: Explicit contradiction flags
    for contra in review.contradictions:
        is_crit = contra.severity == "critical"
        findings.append(
            ValidationFinding(
                component="litwebreview",
                check_id="LIT-06",
                check_name="contradiction_flag",
                status=ValidationStatus.FAIL if is_crit else ValidationStatus.WARN,
                severity=Severity.CRITICAL if is_crit else Severity.WARNING,
                message=(
                    f"Contradiction on '{contra.claim}': {contra.external_evidence}"
                    + (f" ({contra.source_title})" if contra.source_title else "")
                ),
                details=contra.model_dump(),
            )
        )

    # LIT-07: Source URL / DOI verification
    url_warnings, verified_refs = _verify_source_urls(deduped_sources)
    if url_warnings:
        findings.append(
            ValidationFinding(
                component="litwebreview",
                check_id="LIT-07",
                check_name="source_verification",
                status=ValidationStatus.WARN,
                severity=Severity.WARNING,
                message=" ".join(url_warnings[:4]),
                details={"warnings": url_warnings, "verified_count": len(verified_refs)},
            )
        )
    elif deduped_sources:
        findings.append(
            ValidationFinding(
                component="litwebreview",
                check_id="LIT-07",
                check_name="source_verification",
                status=ValidationStatus.PASS,
                severity=Severity.INFO,
                message=(
                    f"All {n_sources} deduplicated source(s) carry valid URL, DOI, or arXiv "
                    "identifiers."
                ),
                details={"verified_count": len(verified_refs)},
            )
        )

    # Optional additional custom findings from host agent
    for extra in review.additional_findings:
        if not isinstance(extra, dict):
            continue
        msg = str(extra.get("message", "")).strip()
        if not msg:
            continue
        sev_raw = str(extra.get("severity", "info")).lower()
        sev = (
            Severity.CRITICAL
            if sev_raw == "critical"
            else (Severity.WARNING if sev_raw == "warning" else Severity.INFO)
        )
        st = (
            ValidationStatus.FAIL
            if sev == Severity.CRITICAL
            else (ValidationStatus.WARN if sev == Severity.WARNING else ValidationStatus.PASS)
        )
        findings.append(
            ValidationFinding(
                component="litwebreview",
                check_id=str(extra.get("check_id", "")),
                check_name=str(extra.get("check_name", extra.get("check", "source_verification"))),
                status=st,
                severity=sev,
                message=msg,
                details=extra.get("details") if isinstance(extra.get("details"), dict) else None,
            )
        )

    serialized_sources: list[dict[str, Any]] = []
    for src, eff in zip(deduped_sources, effective_levels, strict=True):
        s_dict = src.model_dump()
        s_dict["effective_comparability"] = eff
        serialized_sources.append(s_dict)

    metadata: dict[str, Any] = {
        "consensus_verdict": consensus,
        "executive_synthesis": review.executive_synthesis.strip() or qual_msg,
        "queries_executed": list(review.queries_executed),
        "source_count": n_sources,
        "source_type_counts": source_type_counts,
        "tier_counts": tier_counts,
        "comparability_counts": comp_counts,
        "direct_comparable_count": n_direct,
        "partially_comparable_count": n_partial,
        "contextual_or_noncomparable_count": n_indirect,
        "unclassified_comparability_count": n_unclass,
        "observed_mismatch_dimensions": list(observed_mismatches),
        "tolerance": tolerance,
        "sources": serialized_sources,
        "metric_comparisons": scored_comparisons,
        "triangulation_notes": triangulation_dicts,
        "contradictions": [c.model_dump() for c in review.contradictions],
        "prior_steps_summary": prior_summary,
    }
    return ComponentResult.from_findings("litwebreview", findings, metadata=metadata)


def render_litwebreview_markdown(
    result: ComponentResult,
    *,
    question: str = "",
) -> str:
    """Render Step 8 literature & web review results as a clean Markdown dossier."""
    meta = result.metadata
    verdict = str(meta.get("consensus_verdict", "inconclusive")).replace("_", " ").title()
    synthesis = str(meta.get("executive_synthesis", "")).strip()
    sources = meta.get("sources") or []
    comparisons = meta.get("metric_comparisons") or []
    triangulation = meta.get("triangulation_notes") or []
    queries = meta.get("queries_executed") or []
    comp_counts = meta.get("comparability_counts") or {}
    mismatches = meta.get("observed_mismatch_dimensions") or []

    comp_summary = (
        f"Direct: {comp_counts.get('direct_comparable', 0)} | "
        f"Partially Comparable: {comp_counts.get('partially_comparable', 0)} | "
        f"Contextual Only: {comp_counts.get('contextual_only', 0)} | "
        f"Not Comparable: {comp_counts.get('not_comparable', 0)}"
    )
    if comp_counts.get("unclassified", 0):
        comp_summary += f" | Unclassified: {comp_counts['unclassified']}"

    h_title = render_md_help_link(
        "Step 8 external literature and web triangulation dossier cross-checking candidate EO "
        "claims and Steps 1-7 caveats against journals, preprints, space/government agencies, "
        "scientific networks, and reputable news.",
        title="Literature & Web Review Report",
    )
    h_status = render_md_help_link(
        "Overall Step 8 status aggregated from LIT-01..07 checks (PASS, WARN, FAIL, or SKIP).",
        title="Validation Status",
    )
    h_verdict = render_md_help_link(
        "Qualitative scientific consensus (LIT-04) bounded by LIT-01 source comparability.",
        title="External Consensus Verdict",
    )
    h_sources = render_md_help_link(
        "Count of deduplicated external references verified in this review (LIT-02 & LIT-07).",
        title="Unique Sources Reviewed",
    )
    h_comp = render_md_help_link(
        "Breakdown of external sources by spatial, temporal, and metric comparability to the "
        "exact question.",
        title="Answer Comparability (LIT-01)",
    )
    lines: list[str] = [
        f"# Literature & Web Review Report (Step 8: `geostars-litwebreview`) {h_title}",
        "",
        f"- **Validation Status** {h_status}: `{result.status.value.upper()}`",
        f"- **External Consensus Verdict** {h_verdict}: **{verdict}**",
        f"- **Unique Sources Reviewed** {h_sources}: {len(sources)}",
        f"- **Answer Comparability (`LIT-01`)** {h_comp}: {comp_summary}",
    ]
    if mismatches:
        mm_labels = ", ".join(
            MISMATCH_DIMENSION_LABELS.get(m, str(m).replace("_", " ")) for m in mismatches
        )
        h_mm = render_md_help_link(
            "Noted differences in spatial extent, temporal span, metric definition, or sensor "
            "methodology between external references and the candidate question.",
            title="Scope / Metric Mismatches",
        )
        lines.append(f"- **Observed Scope / Metric Mismatches** {h_mm}: {mm_labels}")
    if question.strip():
        lines.append(f"- **Question**: {question.strip()}")
    if synthesis:
        h_syn = render_md_help_link(
            "Scientific synthesis reconciling candidate EO outputs and internal validation "
            "caveats with external published evidence.",
            title="Executive Synthesis",
        )
        lines.extend(["", f"## Executive Synthesis {h_syn}", "", synthesis])

    if comparisons:
        h_qcomp = render_md_help_link(
            "Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics "
            "against published external values or [min, max] ranges.",
            title="Quantitative Comparison",
        )
        c_m = render_md_help_link("Candidate metric name.", title="Metric")
        c_cand = render_md_help_link("Value reported by the candidate answer.", title="Candidate")
        c_ext = render_md_help_link(
            "Published value or [min, max] range in the external reference.",
            title="External Reference",
        )
        c_u = render_md_help_link("Physical unit of measurement.", title="Unit")
        c_conc = render_md_help_link(
            "LIT-03 agreement tier (consistent, partially consistent, divergent, "
            "contradictory, or uncomparable).",
            title="Concordance",
        )
        c_sc = render_md_help_link(
            "Comparability classification and any scope/methodology mismatch notes.",
            title="Comparability & Scope",
        )
        c_src = render_md_help_link("External reference title.", title="Source")
        lines.extend(
            [
                "",
                f"## Quantitative Comparison Against External Sources {h_qcomp}",
                "",
                f"| Metric {c_m} | Candidate {c_cand} | External Reference {c_ext} | "
                f"Unit {c_u} | Concordance {c_conc} | "
                f"Comparability & Scope Notes {c_sc} | Source {c_src} |",
                "| :--- | ---: | ---: | :--- | :--- | :--- | :--- |",
            ]
        )
        for mc in comparisons:
            ext_str = _format_external_metric(mc)
            cand_str = (
                f"{mc['candidate_value']:g}"
                if isinstance(mc.get("candidate_value"), (int, float))
                else "-"
            )
            conc = str(mc.get("concordance", "uncomparable")).replace("_", " ")
            src_lbl = str(mc.get("source_title") or "-")
            comp_lvl = str(mc.get("comparability") or "")
            comp_txt = _EFFECTIVE_COMP_LABELS.get(comp_lvl, comp_lvl.replace("_", " "))
            mm_list = mc.get("mismatch_dimensions") or []
            mm_txt = ", ".join(
                MISMATCH_DIMENSION_LABELS.get(m, str(m).replace("_", " ")) for m in mm_list
            )
            scope_bits = [b for b in (comp_txt, mm_txt, str(mc.get("notes") or "").strip()) if b]
            scope_str = "; ".join(scope_bits) or "-"
            lines.append(
                f"| `{mc.get('metric', '')}` | {cand_str} | {ext_str} | "
                f"{mc.get('unit') or '-'} | {conc} | {scope_str} | {src_lbl} |"
            )

    if triangulation:
        h_tri = render_md_help_link(
            "Reconciles internal flags and caveats from Steps 1-7 against external scientific "
            "and agency findings (LIT-05).",
            title="Steps 1-7 Triangulation",
        )
        t_step = render_md_help_link("Prior GeoSTARS validation step.", title="Prior Step")
        t_cid = render_md_help_link("Canonical XXX-NN check codes.", title="Check IDs")
        t_int = render_md_help_link(
            "Internal finding or caveat surfaced in Steps 1-7.", title="Internal Finding"
        )
        t_ext = render_md_help_link(
            "Relevant external paper or agency context.", title="External Context"
        )
        t_al = render_md_help_link(
            "Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or "
            "contradicts).",
            title="Alignment",
        )
        lines.extend(
            [
                "",
                f"## Triangulation With Steps 1-7 Validation Outcomes {h_tri}",
                "",
                f"| Prior Step {t_step} | Check IDs {t_cid} | Internal Finding {t_int} | "
                f"External Context {t_ext} | Alignment {t_al} |",
                "| :--- | :--- | :--- | :--- | :--- |",
            ]
        )
        for tr in triangulation:
            cids = ", ".join(str(c) for c in tr.get("check_ids") or []) or "-"
            lines.append(
                f"| `{tr.get('prior_step', '')}` | {cids} | "
                f"{tr.get('internal_finding', '')} | {tr.get('external_context', '')} | "
                f"{str(tr.get('alignment', '')).replace('_', ' ')} |"
            )

    if sources:
        h_bib = render_md_help_link(
            "Deduplicated bibliography of scholarly papers, preprints, official agency "
            "bulletins, scientific community reports, and news consulted in Step 8.",
            title="External Sources & Citations",
        )
        lines.extend(["", f"## External Sources & Citations {h_bib}", ""])
        for idx, src in enumerate(sources, start=1):
            st_key: SourceType = src.get("source_type", "other_web")
            st_lbl = SOURCE_TYPE_LABELS.get(st_key, st_key)
            tier_key = src.get("authority_tier", "tier4_general_web")
            tier_lbl = AUTHORITY_TIER_LABELS.get(tier_key, str(tier_key))
            eff_comp = str(
                src.get("effective_comparability") or src.get("comparability") or "unclassified"
            )
            comp_lbl = _EFFECTIVE_COMP_LABELS.get(eff_comp, eff_comp.replace("_", " "))
            title = str(src.get("title", "Untitled"))
            url = str(src.get("url", "")).strip()
            venue = str(src.get("venue_or_org", "")).strip()
            year = src.get("year")
            title_md = f"[{title}]({url})" if url else title
            meta_bits = [
                bit
                for bit in (st_lbl, tier_lbl, comp_lbl, venue, str(year) if year else "")
                if bit
            ]
            lines.append(f"{idx}. **{title_md}** ({' | '.join(meta_bits)})")
            if src.get("key_finding"):
                lines.append(f"   - *Finding*: {src['key_finding']}")
            src_mm = src.get("mismatch_dimensions") or []
            src_cnote = str(src.get("comparability_notes") or "").strip()
            if src_mm or src_cnote:
                mm_lbls = ", ".join(
                    MISMATCH_DIMENSION_LABELS.get(m, str(m).replace("_", " ")) for m in src_mm
                )
                comp_note_txt = "; ".join(b for b in (mm_lbls, src_cnote) if b)
                lines.append(f"   - *Comparability*: {comp_note_txt}")
            if src.get("doi"):
                lines.append(f"   - *DOI*: `{src['doi']}`")

    if queries:
        h_qlist = render_md_help_link(
            "Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during "
            "the review for reproducibility.",
            title="Search Queries Executed",
        )
        lines.extend(["", f"## Search Queries Executed {h_qlist}", ""])
        for q in queries:
            lines.append(f"- `{q}`")

    lines.append("")
    return "\n".join(lines)


def _format_external_metric(mc: dict[str, Any]) -> str:
    lo = mc.get("external_min")
    hi = mc.get("external_max")
    if isinstance(lo, (int, float)) and isinstance(hi, (int, float)):
        return f"{lo:g} to {hi:g}"
    val = mc.get("external_value")
    if isinstance(val, (int, float)):
        return f"{val:g}"
    return "-"
