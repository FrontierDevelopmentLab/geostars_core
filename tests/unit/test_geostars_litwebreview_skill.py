"""Unit tests for the Step 8 ``geostars-litwebreview`` skill and pipeline integration."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
for _rel in (
    "skills/geostars-litwebreview/src",
    "skills/geostars-validation/src",
):
    _src = REPO_ROOT / _rel
    if str(_src) not in sys.path:
        sys.path.insert(0, str(_src))

from geostars_litwebreview.cli import main as litreview_main  # noqa: E402
from geostars_litwebreview.evaluator import (  # noqa: E402
    evaluate_litwebreview,
    prepare_review_context,
    render_litwebreview_markdown,
)
from geostars_litwebreview.models import (  # noqa: E402
    ContradictionItem,
    ExternalSource,
    LitWebReviewInput,
    MetricComparison,
    TriangulationNote,
)
from geostars_litwebreview.search_clients import (  # noqa: E402
    classify_source_type_and_tier,
    search_scholarly_sources,
)

from geostars_core.installer import ComponentKind, load_container_manifest  # noqa: E402
from geostars_core.skills import validate_skill_dir  # noqa: E402
from geostars_core.validation import (  # noqa: E402
    CHECK_CATALOG,
    CHECK_ID_PATTERN,
    ValidationStatus,
)
from geostars_validation.cli import main as valreport_main  # noqa: E402


def test_litwebreview_skill_spec_manifest_and_zero_llm_invariant() -> None:
    skill_dir = REPO_ROOT / "skills" / "geostars-litwebreview"
    skill = validate_skill_dir(skill_dir)
    assert skill.frontmatter.name == "geostars-litwebreview"
    assert "Step 8" in skill.frontmatter.description

    manifest = load_container_manifest(skill_dir, expected_kind=ComponentKind.SKILL)
    assert manifest.kind == ComponentKind.SKILL
    assert manifest.name == "geostars-litwebreview"
    assert manifest.network == "bridge"
    assert "litreview" in manifest.commands

    forbidden = ("GEMINI_API_KEY", "VERTEXAI_PROJECT", "google-genai", "OPENAI_API_KEY")
    for path in skill_dir.rglob("*"):
        if path.is_file() and "__pycache__" not in path.parts:
            text = path.read_text(encoding="utf-8")
            for token in forbidden:
                assert token not in text, f"Forbidden LLM token {token!r} in {path}"


def test_scholarly_search_parsers_deduplication_and_domain_classifier() -> None:
    openalex_json = json.dumps(
        {
            "results": [
                {
                    "display_name": "Sentinel-1 SAR Flood Mapping in Mediterranean Basins",
                    "doi": "https://doi.org/10.1016/j.rse.2024.114001",
                    "publication_year": 2024,
                    "publication_date": "2024-11-15",
                    "cited_by_count": 14,
                    "type": "article",
                    "primary_location": {
                        "landing_page_url": "https://www.sciencedirect.com/science/article/114001",
                        "source": {"display_name": "Remote Sensing of Environment"},
                    },
                    "authorships": [{"author": {"display_name": "M. Garcia"}}],
                    "abstract_inverted_index": {
                        "Flood": [0],
                        "mapping": [1],
                        "using": [2],
                        "SAR": [3],
                    },
                }
            ]
        }
    )
    arxiv_xml = """<?xml version="1.0" encoding="UTF-8"?>
    <feed xmlns="http://www.w3.org/2005/Atom" xmlns:arxiv="http://arxiv.org/schemas/atom">
      <entry>
        <id>http://arxiv.org/abs/2411.01234v1</id>
        <published>2024-11-20T00:00:00Z</published>
        <title>Urban Double-Bounce Bias in Sentinel-1 Flood Extent Maps</title>
        <summary>C-band SAR underestimates standing water inside narrow urban streets.</summary>
        <author><name>A. Lopez</name></author>
      </entry>
    </feed>"""
    crossref_json = json.dumps(
        {
            "message": {
                "items": [
                    {
                        "title": ["Sentinel-1 SAR Flood Mapping in Mediterranean Basins"],
                        "DOI": "10.1016/J.RSE.2024.114001",
                        "URL": "https://doi.org/10.1016/j.rse.2024.114001",
                        "container-title": ["Remote Sensing of Environment"],
                        "published": {"date-parts": [[2024, 11, 15]]},
                        "author": [{"given": "M.", "family": "Garcia"}],
                        "is-referenced-by-count": 14,
                    }
                ]
            }
        }
    )

    def fake_get(url: str, params: dict[str, Any], timeout: int) -> tuple[int, str]:
        if "openalex.org" in url:
            return 200, openalex_json
        if "arxiv.org" in url:
            return 200, arxiv_xml
        if "crossref.org" in url:
            return 200, crossref_json
        raise RuntimeError(f"Unexpected URL: {url}")

    res = search_scholarly_sources(
        "Valencia flood Sentinel-1 SAR",
        backends=("openalex", "arxiv", "crossref", "unknown_backend"),
        http_get=fake_get,
    )
    assert res["raw_counts"] == {"openalex": 1, "arxiv": 1, "crossref": 1}
    assert "unknown_backend" in res["errors"]
    # Duplicate DOI between OpenAlex and CrossRef collapsed to 2 unique items
    assert res["total_unique"] == 2
    by_type = {s["source_type"]: s for s in res["sources"]}
    assert "journal_article" in by_type
    assert "arxiv_preprint" in by_type
    assert by_type["journal_article"]["key_finding"] == "Flood mapping using SAR"
    assert by_type["arxiv_preprint"]["arxiv_id"] == "2411.01234v1"

    # Domain classifier checks across all authority tiers
    assert classify_source_type_and_tier(
        url="https://mapping.emergency.copernicus.eu/activations/EMSR773/"
    ) == ("government_agency", "tier1_authoritative")
    assert classify_source_type_and_tier(
        url="https://www.worldweatherattribution.org/valencia-2024/"
    ) == ("scientific_community", "tier2_scientific_preprint")
    assert classify_source_type_and_tier(
        url="https://www.reuters.com/world/europe/spain-floods-2024/"
    ) == ("news_media", "tier3_news_report")
    assert classify_source_type_and_tier(url="https://example.org/local-blog") == (
        "other_web",
        "tier4_general_web",
    )


def test_litwebreview_prepare_evaluate_contradictions_and_skip() -> None:
    prior_state = {
        "question_id": "valencia-2024",
        "question": "How large was the Valencia flood extent in October 2024?",
        "answer_text": (
            "<RESULT><VARIABLE_NAME>flood_km2</VARIABLE_NAME>"
            "<VALUE>123.4</VALUE><UNITS>km2</UNITS></RESULT>"
        ),
        "final_graph": "graph TD\nA[COPERNICUS/S1_GRD 2024-10-29] --> B[Flood Mask]",
        "steps": {
            "factuality": {
                "step": "factuality",
                "order": 6,
                "status": "warn",
                "result": {
                    "component": "factuality",
                    "status": "warn",
                    "findings": [
                        {
                            "check_id": "FAC-02",
                            "check_name": "weak_points",
                            "status": "warn",
                            "severity": "warning",
                            "message": "SAR under-detects water in dense urban blocks.",
                        }
                    ],
                },
            }
        },
    }

    ctx = prepare_review_context(
        question=prior_state["question"],
        question_id="valencia-2024",
        answer_text=prior_state["answer_text"],
        graph_raw=prior_state["final_graph"],
        prior_state=prior_state,
    )
    assert ctx["candidate_numeric_claims"][0]["value"] == 123.4
    assert ctx["referenced_datasets"] == ["COPERNICUS/S1_GRD"]
    assert len(ctx["open_caveats_to_triangulate"]) == 1
    assert ctx["open_caveats_to_triangulate"][0]["check_id"] == "FAC-02"
    assert "government_and_space_agencies" in ctx["suggested_queries"]
    assert "comparability_guidelines" in ctx
    assert "spatial_extent" in ctx["comparability_guidelines"]["mismatch_dimensions"]
    # Optional geostars-eve source is explicitly OFF by default
    assert ctx["optional_sources"]["geostars_eve"]["default_enabled"] is False
    assert ctx["optional_sources"]["geostars_eve"]["enabled"] is False

    # Opt-in include_eve=True enables EVE guidance explicitly
    ctx_eve = prepare_review_context(
        question=prior_state["question"],
        question_id="valencia-2024",
        answer_text=prior_state["answer_text"],
        graph_raw=prior_state["final_graph"],
        prior_state=prior_state,
        include_eve=True,
    )
    assert ctx_eve["optional_sources"]["geostars_eve"]["enabled"] is True
    assert ctx_eve["optional_sources"]["geostars_eve"]["default_enabled"] is False

    # Consistent multi-source evaluation (1 direct + 2 contextual) -> PASS
    good_review = LitWebReviewInput(
        question_id="valencia-2024",
        question=prior_state["question"],
        queries_executed=["Copernicus EMS EMSR773 Valencia", "Valencia SAR flood arXiv"],
        sources=[
            ExternalSource(
                title="EMSR773: Flood in Valencia region, Spain",
                url="https://mapping.emergency.copernicus.eu/activations/EMSR773/",
                source_type="government_agency",
                venue_or_org="Copernicus EMS",
                year=2024,
                comparability="direct_comparable",
                comparability_notes="Matches Oct 2024 Valencia flood footprint in km2.",
                key_finding="Peak mapped flood extent ~156 km2.",
            ),
            ExternalSource(
                title="Urban Double-Bounce Bias in Sentinel-1 Flood Extent Maps",
                url="https://arxiv.org/abs/2411.01234",
                arxiv_id="2411.01234",
                source_type="arxiv_preprint",
                venue_or_org="arXiv",
                year=2024,
                comparability="contextual_only",
                mismatch_dimensions=["spatial_extent", "no_direct_answer"],
                comparability_notes="Multi-city SAR methodology study; no Valencia extent.",
                key_finding="Urban streets under-detected in C-band SAR.",
            ),
            ExternalSource(
                title="Spain's Valencia region hit by catastrophic flash floods",
                url="https://www.reuters.com/world/europe/spain-floods-2024/",
                source_type="news_media",
                venue_or_org="Reuters",
                year=2024,
                comparability="contextual_only",
                mismatch_dimensions=["no_direct_answer"],
                key_finding="Officials confirmed severe inundation across L'Horta Sud.",
            ),
        ],
        metric_comparisons=[
            MetricComparison(
                metric="flood_km2",
                candidate_value=123.4,
                external_min=110.0,
                external_max=160.0,
                unit="km2",
                comparability="direct_comparable",
                source_title="EMSR773: Flood in Valencia region, Spain",
                source_url="https://mapping.emergency.copernicus.eu/activations/EMSR773/",
            ),
            MetricComparison(
                metric="flood_km2",
                candidate_value=123.4,
                external_value=820.0,
                unit="km2",
                comparability="not_comparable",
                mismatch_dimensions=["spatial_extent"],
                source_title="Regional Mediterranean Flood Basin Inventory",
                notes="Covers entire Jucar + Turia river basins rather than L'Horta Sud AOI.",
            ),
        ],
        triangulation_notes=[
            TriangulationNote(
                prior_step="factuality",
                check_ids=["FAC-02"],
                internal_finding="SAR under-detects water in dense urban blocks.",
                external_context="Corroborated by arXiv:2411.01234 and Copernicus EMS notes.",
                alignment="explains_caveat",
            )
        ],
        qualitative_assessment="Broadly consistent with Copernicus EMS and SAR literature.",
    )
    res_ok = evaluate_litwebreview(good_review, prior_state=prior_state)
    assert res_ok.status == ValidationStatus.PASS
    assert res_ok.metadata["consensus_verdict"] == "strongly_supported"
    assert res_ok.metadata["source_count"] == 3
    assert res_ok.metadata["direct_comparable_count"] == 1
    assert res_ok.metadata["contextual_or_noncomparable_count"] == 2
    assert any(
        f.check_id == "LIT-01"
        and f.check_name == "answer_comparability"
        and f.status == ValidationStatus.PASS
        for f in res_ok.findings
    )
    # Secondary non-comparable metric for flood_km2 stays INFO because a direct reference exists
    lit03_findings = [f for f in res_ok.findings if f.check_id == "LIT-03"]
    assert len(lit03_findings) == 2
    assert all(f.status == ValidationStatus.PASS for f in lit03_findings)
    for f in res_ok.findings:
        assert CHECK_ID_PATTERN.match(f.check_id)
        assert f.check_id in CHECK_CATALOG

    md = render_litwebreview_markdown(res_ok, question=prior_state["question"])
    assert "EMSR773" in md
    assert "FAC-02" in md
    assert "flood_km2" in md
    assert "Answer Comparability (`LIT-01`)" in md
    assert "spatial extent" in md

    # Contradictory evaluation -> FAIL with LIT-03 & LIT-06 CRITICAL
    bad_review = LitWebReviewInput(
        sources=[
            ExternalSource(
                title="Official Agency Report",
                url="https://www.usgs.gov/report",
                source_type="government_agency",
                comparability="direct_comparable",
                year=2024,
            ),
            ExternalSource(
                title="Journal Validation Paper",
                url="https://doi.org/10.1000/test.1",
                doi="10.1000/test.1",
                source_type="journal_article",
                comparability="direct_comparable",
                year=2024,
            ),
        ],
        metric_comparisons=[
            MetricComparison(
                metric="flood_km2",
                candidate_value=950.0,
                external_value=150.0,
                unit="km2",
                comparability="direct_comparable",
                source_title="Official Agency Report",
            )
        ],
        contradictions=[
            ContradictionItem(
                claim="950 km2 flooded",
                external_evidence="Official mapping shows ~150 km2.",
                severity="critical",
                source_title="Official Agency Report",
            )
        ],
    )
    res_bad = evaluate_litwebreview(bad_review, prior_state=prior_state)
    assert res_bad.status == ValidationStatus.FAIL
    assert res_bad.metadata["consensus_verdict"] == "contradicted"
    assert any(
        f.check_id == "LIT-03" and f.status == ValidationStatus.FAIL for f in res_bad.findings
    )
    assert any(
        f.check_id == "LIT-06" and f.status == ValidationStatus.FAIL for f in res_bad.findings
    )

    # Clean skip -> LIT-00 SKIP
    res_skip = evaluate_litwebreview(LitWebReviewInput(unavailable_reason="Offline environment"))
    assert res_skip.status == ValidationStatus.SKIP
    assert res_skip.findings[0].check_id == "LIT-00"


def test_litwebreview_noncomparable_and_partially_comparable_safeguards() -> None:
    # Case 1: Only contextual / non-comparable items found (no direct answer)
    indirect_only = LitWebReviewInput(
        question="What was the 2024 flood extent in L'Horta Sud?",
        sources=[
            ExternalSource(
                title="Rainfall Attribution in Eastern Spain",
                url="https://www.worldweatherattribution.org/spain-2024/",
                source_type="scientific_community",
                year=2024,
                comparability="contextual_only",
                mismatch_dimensions=["metric_definition", "no_direct_answer"],
                comparability_notes="Reports precipitation (mm), not flooded surface area (km2).",
            ),
            ExternalSource(
                title="Decadal Iberian Flood Inventory (2000-2020)",
                url="https://doi.org/10.1000/iberian.2021",
                doi="10.1000/iberian.2021",
                source_type="journal_article",
                year=2021,
                comparability="not_comparable",
                mismatch_dimensions=["spatial_extent", "temporal_span"],
                comparability_notes="Covers whole Iberian peninsula from 2000 to 2020.",
            ),
            ExternalSource(
                title="Copernicus Seasonal Hydrological Bulletin",
                url="https://climate.copernicus.eu/bulletin-2024",
                source_type="government_agency",
                year=2024,
                comparability="contextual_only",
                mismatch_dimensions=["spatial_extent", "no_direct_answer"],
            ),
        ],
        metric_comparisons=[
            MetricComparison(
                metric="flood_km2",
                candidate_value=123.4,
                external_value=1400.0,
                unit="km2",
                comparability="not_comparable",
                mismatch_dimensions=["spatial_extent", "temporal_span"],
                source_title="Decadal Iberian Flood Inventory (2000-2020)",
                notes="Pan-Iberian 20-year cumulative figure is not comparable to L'Horta Sud.",
            )
        ],
    )
    res_indirect = evaluate_litwebreview(indirect_only)
    # Must NOT fail with a false contradiction, and must NOT claim strongly_supported/PASS
    assert res_indirect.status == ValidationStatus.WARN
    assert res_indirect.metadata["consensus_verdict"] == "inconclusive"
    assert res_indirect.metadata["direct_comparable_count"] == 0
    assert res_indirect.metadata["contextual_or_noncomparable_count"] == 3
    lit01 = next(f for f in res_indirect.findings if f.check_id == "LIT-01")
    assert lit01.status == ValidationStatus.WARN
    assert "spatial extent" in lit01.message
    assert "temporal span" in lit01.message
    assert "metric definition" in lit01.message
    lit03 = next(f for f in res_indirect.findings if f.check_id == "LIT-03")
    assert lit03.status == ValidationStatus.WARN
    assert lit03.details["concordance"] == "uncomparable"
    lit04 = next(f for f in res_indirect.findings if f.check_id == "LIT-04")
    assert lit04.status == ValidationStatus.WARN

    # Case 2: Partially comparable sources only (larger extent / different period)
    partial_only = LitWebReviewInput(
        question="What was the 2024 flood extent in L'Horta Sud?",
        sources=[
            ExternalSource(
                title="Province-Wide Valencia Flood Extent Report",
                url="https://www.usgs.gov/valencia-province-2024",
                source_type="government_agency",
                year=2024,
                comparability="partially_comparable",
                mismatch_dimensions=["spatial_extent", "temporal_span"],
                comparability_notes="Covers entire Valencia province over 5-day cumulative peak.",
            ),
            ExternalSource(
                title="Sentinel-2 Optical Flood Analysis for Valencia",
                url="https://arxiv.org/abs/2411.99999",
                arxiv_id="2411.99999",
                source_type="arxiv_preprint",
                year=2024,
                comparability="partially_comparable",
                mismatch_dimensions=["sensor_methodology"],
                comparability_notes="Uses post-cloud optical NDWI 4 days after peak.",
            ),
        ],
        metric_comparisons=[
            MetricComparison(
                metric="flood_km2",
                candidate_value=100.0,
                external_value=600.0,  # 500% diff caused by province-wide vs. AOI scope
                unit="km2",
                comparability="partially_comparable",
                mismatch_dimensions=["spatial_extent", "temporal_span"],
                source_title="Province-Wide Valencia Flood Extent Report",
                notes="Province-wide cumulative figure is much larger than sub-basin AOI.",
            )
        ],
    )
    res_partial = evaluate_litwebreview(partial_only)
    # Divergence on partially_comparable metric is capped at WARN ("divergent"), not CRITICAL FAIL
    assert res_partial.status == ValidationStatus.WARN
    assert res_partial.metadata["partially_comparable_count"] == 2
    assert res_partial.metadata["direct_comparable_count"] == 0
    lit01_p = next(f for f in res_partial.findings if f.check_id == "LIT-01")
    assert lit01_p.status == ValidationStatus.WARN
    lit03_p = next(f for f in res_partial.findings if f.check_id == "LIT-03")
    assert lit03_p.status == ValidationStatus.WARN
    assert lit03_p.details["concordance"] == "divergent"

    # Case 3: Partially comparable sources whose numbers agree still cap consensus below
    # strongly_supported and still warn on LIT-01
    partial_agree = LitWebReviewInput(
        sources=[
            ExternalSource(
                title="Regional Agency Proxy Estimate",
                url="https://www.esa.int/valencia-proxy",
                source_type="government_agency",
                year=2024,
                comparability="partially_comparable",
                mismatch_dimensions=["temporal_span"],
            ),
            ExternalSource(
                title="Peer-Reviewed Proxy Method",
                url="https://doi.org/10.1000/proxy.2024",
                doi="10.1000/proxy.2024",
                source_type="journal_article",
                year=2024,
                comparability="partially_comparable",
                mismatch_dimensions=["sensor_methodology"],
            ),
            ExternalSource(
                title="Local Hydrological Summary",
                url="https://www.reuters.com/world/europe/valencia-proxy/",
                source_type="news_media",
                year=2024,
                comparability="contextual_only",
            ),
        ],
        metric_comparisons=[
            MetricComparison(
                metric="flood_km2",
                candidate_value=123.4,
                external_value=130.0,
                unit="km2",
                comparability="partially_comparable",
                mismatch_dimensions=["temporal_span"],
                source_title="Regional Agency Proxy Estimate",
            )
        ],
    )
    res_pa = evaluate_litwebreview(partial_agree)
    assert res_pa.status == ValidationStatus.WARN
    assert res_pa.metadata["consensus_verdict"] == "partially_consistent"
    assert any(
        f.check_id == "LIT-01" and f.status == ValidationStatus.WARN for f in res_pa.findings
    )


def test_step8_litwebreview_cli_end_to_end_with_valreport_and_reports(tmp_path: Path) -> None:
    q_dir = tmp_path / "valencia_floods_2024"
    val_dir = q_dir / "validation_out"
    q_dir.mkdir(parents=True)
    ans_file = q_dir / "answer.txt"
    ans_file.write_text(
        "<RESULT><VARIABLE_NAME>flood_km2</VARIABLE_NAME>"
        "<VALUE>123.4</VALUE><UNITS>km2</UNITS></RESULT>",
        encoding="utf-8",
    )
    graph_file = q_dir / "graph.mmd"
    graph_file.write_text("graph TD\nA[COPERNICUS/S1_GRD] --> B[Flood Area]", encoding="utf-8")

    # 1. Init 8-step validation run
    assert (
        valreport_main(
            [
                "init",
                "--output-dir",
                str(val_dir),
                "--question-id",
                "valencia-2024",
                "--question",
                "What was the Valencia flood extent in October 2024?",
                "--graph-file",
                str(graph_file),
                "--answer-file",
                str(ans_file),
            ]
        )
        == 0
    )
    state_file = val_dir / "validation_state.json"

    # 2. Prepare Step 8 context via litreview CLI
    ctx_file = val_dir / "litwebreview_context.json"
    assert litreview_main(["prepare", "--state", str(state_file), "--output", str(ctx_file)]) == 0
    assert ctx_file.is_file()

    # 3. Evaluate merged evidence via litreview CLI
    ev_file = val_dir / "litwebreview_evidence.json"
    ev_file.write_text(
        json.dumps(
            {
                "question_id": "valencia-2024",
                "question": "What was the Valencia flood extent in October 2024?",
                "queries_executed": ["Copernicus EMS EMSR773 Valencia"],
                "sources": [
                    {
                        "title": "EMSR773: Flood in Valencia region, Spain",
                        "url": "https://mapping.emergency.copernicus.eu/activations/EMSR773/",
                        "source_type": "government_agency",
                        "venue_or_org": "Copernicus EMS",
                        "year": 2024,
                        "comparability": "direct_comparable",
                        "comparability_notes": "Matches Oct 2024 Valencia flood extent.",
                        "key_finding": "Mapped ~156 km2 flood footprint.",
                    },
                    {
                        "title": "SAR Flood Mapping Study",
                        "url": "https://arxiv.org/abs/2411.01234",
                        "arxiv_id": "2411.01234",
                        "source_type": "arxiv_preprint",
                        "venue_or_org": "arXiv",
                        "year": 2024,
                        "comparability": "contextual_only",
                        "mismatch_dimensions": ["spatial_extent", "no_direct_answer"],
                        "key_finding": "C-band SAR underestimates urban street water.",
                    },
                ],
                "metric_comparisons": [
                    {
                        "metric": "flood_km2",
                        "candidate_value": 123.4,
                        "external_min": 110.0,
                        "external_max": 160.0,
                        "unit": "km2",
                        "comparability": "direct_comparable",
                        "source_title": "EMSR773: Flood in Valencia region, Spain",
                        "source_url": "https://mapping.emergency.copernicus.eu/activations/EMSR773/",
                    }
                ],
                "triangulation_notes": [
                    {
                        "prior_step": "factuality",
                        "check_ids": ["FAC-02"],
                        "internal_finding": "Urban double-bounce caveat",
                        "external_context": "Confirmed by arXiv:2411.01234.",
                        "alignment": "explains_caveat",
                    }
                ],
                "executive_synthesis": "External agency and arXiv evidence corroborate 123.4 km2.",
            }
        ),
        encoding="utf-8",
    )

    step8_json = val_dir / "step8_litwebreview.json"
    step8_md = val_dir / "litwebreview_report.md"
    assert (
        litreview_main(
            [
                "evaluate",
                "--evidence-file",
                str(ev_file),
                "--state",
                str(state_file),
                "--output",
                str(step8_json),
                "--markdown-output",
                str(step8_md),
            ]
        )
        == 0
    )
    assert step8_json.is_file()
    assert step8_md.is_file()

    # 4. Feed Step 8 into valreport and finalize
    assert (
        valreport_main(
            [
                "finish-step",
                "--state",
                str(state_file),
                "--step",
                "litwebreview",
                "--result-file",
                str(step8_json),
            ]
        )
        == 0
    )
    assert valreport_main(["finalize", "--state", str(state_file)]) == 0

    # 5. Verify Step 8 renders richly in validation_report, question_report, and index.html
    val_html = (val_dir / "validation_report.html").read_text(encoding="utf-8")
    assert "Literature &amp; Web Review" in val_html
    assert "EMSR773: Flood in Valencia region, Spain" in val_html
    assert "Quantitative Comparison vs. External Literature" in val_html
    assert "Triangulation With Steps 1&ndash;7" in val_html
    assert '<code class="check-code">LIT-01</code>' in val_html
    assert '<code class="check-code">LIT-02</code>' in val_html
    assert '<code class="check-code">LIT-03</code>' in val_html
    assert '<code class="check-code">LIT-04</code>' in val_html
    assert '<code class="check-code">LIT-05</code>' in val_html
    assert '<code class="check-code">LIT-07</code>' in val_html
    assert "DIRECT ANSWER" in val_html
    assert "CONTEXTUAL ONLY" in val_html

    q_html = (val_dir / "question_report.html").read_text(encoding="utf-8")
    assert "8-Step GeoSTARS Validation Scorecard" in q_html
    assert "across 8 steps." in q_html
    assert "External Literature &amp; Web Evidence (Step 8)" in q_html
    assert "EMSR773: Flood in Valencia region, Spain" in q_html
    assert "Direct Comparable" in q_html
    assert "Contextual Only" in q_html

    idx_html = (q_dir / "index.html").read_text(encoding="utf-8")
    assert 'href="validation_out/step8_litwebreview.json"' in idx_html
    assert 'href="validation_out/litwebreview_report.md"' in idx_html
    assert 'href="validation_out/litwebreview_evidence.json"' in idx_html
    assert 'href="validation_out/litwebreview_context.json"' in idx_html
    assert "Literature &amp; Web Review (MD)" in idx_html
    assert "Lit/Web Review Evidence" in idx_html
