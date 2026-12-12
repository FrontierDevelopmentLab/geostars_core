"""Unit tests for non-code GeoSTARS validation modes and new MCP servers."""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
for _extra in (
    REPO_ROOT / "skills" / "geostars-validation" / "src",
    REPO_ROOT / "mcp_servers" / "geostars-claims" / "src",
    REPO_ROOT / "mcp_servers" / "geostars-citations" / "src",
    REPO_ROOT / "mcp_servers" / "geostars-grounding" / "src",
    REPO_ROOT / "mcp_servers" / "geostars-formulas" / "src",
    REPO_ROOT / "mcp_servers" / "geostars-compatibility" / "src",
):
    if str(_extra) not in sys.path:
        sys.path.insert(0, str(_extra))

from geostars_citations_mcp.logic import (  # noqa: E402
    evaluate_entailment_findings,
    prepare_entailment_review,
    verify_citations_and_metadata,
)
from geostars_citations_mcp.server import server as citations_mcp_server  # noqa: E402
from geostars_claims_mcp.logic import (  # noqa: E402
    check_claims_and_bounds,
    check_eo_physics_text,
    evaluate_calibration_findings,
    list_eo_mission_catalog,
    prepare_calibration_review,
)
from geostars_claims_mcp.server import server as claims_mcp_server  # noqa: E402
from geostars_compatibility_mcp.logic import (  # noqa: E402
    prepare_compatibility_review,
)
from geostars_core.installer import ComponentKind, load_container_manifest  # noqa: E402
from geostars_core.skills import validate_skill_dir  # noqa: E402
from geostars_core.validation import (  # noqa: E402
    ALL_VALIDATION_STEPS,
    CHECK_CATALOG,
    EO_MISSION_CATALOG,
    VALIDATION_MODE_STEPS,
    ComponentResult,
    ValidationMode,
    ValidationStatus,
    infer_validation_mode,
    list_eo_missions,
    resolve_mode_steps,
)
from geostars_formulas_mcp.logic import check_formulas_and_maths  # noqa: E402
from geostars_grounding_mcp.logic import (  # noqa: E402
    evaluate_oracle_concordance,
    evaluate_tool_trace_audit,
    prepare_oracle_brief,
    prepare_tool_trace_review,
)
from geostars_grounding_mcp.server import server as grounding_mcp_server  # noqa: E402
from geostars_validation.cli import main as valreport_main  # noqa: E402


def test_validation_modes_catalog_and_inference() -> None:
    assert len(EO_MISSION_CATALOG) >= 15
    s2_matches = list_eo_missions("sentinel-2")
    assert len(s2_matches) == 1
    assert s2_matches[0].start_year == 2015
    assert s2_matches[0].has_thermal is False

    # Every step in ALL_VALIDATION_STEPS has a canonical <PREFIX>-00 skip check
    for step in ALL_VALIDATION_STEPS:
        skipped = ComponentResult.skip(step, f"skipping {step}")
        assert len(skipped.findings) == 1
        cid = skipped.findings[0].check_id
        assert cid.endswith("-00")
        assert cid in CHECK_CATALOG

    # Step profile resolution
    assert resolve_mode_steps(ValidationMode.GEE_PIPELINE) == VALIDATION_MODE_STEPS[
        ValidationMode.GEE_PIPELINE
    ]
    assert resolve_mode_steps(ValidationMode.LITERATURE_SYNTHESIS) == (
        "claims",
        "citations",
        "entailment",
        "formulas",
        "litwebreview",
        "calibration",
    )
    assert resolve_mode_steps(ValidationMode.CONCEPTUAL_EO, has_graph=True) == (
        "integrity",
        "physics",
        "formulas",
        "compatibility",
        "litwebreview",
        "calibration",
    )
    assert resolve_mode_steps(
        ValidationMode.LITERATURE_SYNTHESIS, include_oracle=True
    ) == (
        "claims",
        "citations",
        "entailment",
        "formulas",
        "litwebreview",
        "oracle",
        "calibration",
    )
    assert resolve_mode_steps(ValidationMode.TOOL_TRACE, include_oracle=True) == (
        "tool_trace",
        "claims",
        "formulas",
        "litwebreview",
        "oracle",
        "calibration",
    )

    # Heuristic mode inference
    m_code, _ = infer_validation_mode(has_code=True, has_sources=True)
    assert m_code == ValidationMode.GEE_PIPELINE

    m_trace, _ = infer_validation_mode(has_tool_trace=True)
    assert m_trace == ValidationMode.TOOL_TRACE

    m_lit, _ = infer_validation_mode(
        answer_text=(
            "According to Hansen et al. (2013), DOI 10.1126/science.1244693, loss was 2.3M km2."
        )
    )
    assert m_lit == ValidationMode.LITERATURE_SYNTHESIS

    m_lit_src, _ = infer_validation_mode(has_sources=True, answer_text="Forest area declined.")
    assert m_lit_src == ValidationMode.LITERATURE_SYNTHESIS

    m_concept, _ = infer_validation_mode(
        answer_text="Use Sentinel-1 C-band SAR for flood mapping under persistent cloud cover."
    )
    assert m_concept == ValidationMode.CONCEPTUAL_EO


def test_geostars_claims_bounds_physics_and_calibration() -> None:
    # Valid claims with scope (including calendar year placed between metric and value)
    ok_res = check_claims_and_bounds(
        "What was the mean NDVI over the Amazon in 2023?",
        (
            "Sentinel-2 NDVI in 2023 was 0.72 (mean NDVI of 2023 was 0.68) over the Amazon "
            "basin, and burned area rose by 150%."
        ),
    )
    assert ok_res.status == ValidationStatus.PASS

    # Out-of-bounds NDVI + albedo + >100% non-change percentage
    bad_res = check_claims_and_bounds(
        "Report NDVI and albedo.",
        "NDVI was 1.85, surface albedo was 1.4, and forest cover share was 135%.",
    )
    assert bad_res.status == ValidationStatus.FAIL
    by_id = {f.check_id for f in bad_res.findings}
    assert "CLM-02" in by_id
    assert "CLM-03" in by_id

    # Missing spatiotemporal/method scope warning
    scope_warn = check_claims_and_bounds("What is the area?", "The total value is 420 km2.")
    assert any(
        f.check_id == "CLM-04" and f.status == ValidationStatus.WARN for f in scope_warn.findings
    )

    # EO sensor physics checks
    phys_bad = check_eo_physics_text(
        "Review satellite methodology",
        (
            "We used Sentinel-2 in 2012 to directly measure Land Surface Temperature (LST). "
            "Landsat 5 observations from 2019 were fused with Sentinel-1 NDVI. "
            "MODIS imagery at 10 m spatial resolution captured fine hedgerows. "
            "SRTM provided an annual elevation change time series."
        ),
    )
    assert phys_bad.status == ValidationStatus.FAIL
    phy_ids = {(f.check_id, f.status) for f in phys_bad.findings}
    assert ("PHY-01", ValidationStatus.FAIL) in phy_ids
    assert ("PHY-02", ValidationStatus.FAIL) in phy_ids
    assert ("PHY-03", ValidationStatus.WARN) in phy_ids
    assert ("PHY-01", ValidationStatus.WARN) in phy_ids

    # Negation guard: stating Sentinel-2 lacks thermal band must NOT trigger PHY-02 FAIL
    phys_neg = check_eo_physics_text(
        "Can Sentinel-2 measure LST?",
        "Sentinel-2 has no thermal band and cannot directly measure Land Surface Temperature "
        "(LST). Instead, Landsat 8 TIRS (launched 2013) provides thermal infrared observations "
        "at 100 m.",
    )
    assert phys_neg.status == ValidationStatus.PASS

    # Mission catalog tool helper
    cat = list_eo_mission_catalog("landsat")
    assert cat["count"] >= 4

    # Epistemic calibration: prior warnings without caveats -> WARN
    prior = [
        {
            "component": "litwebreview",
            "status": "warn",
            "findings": [
                {
                    "check_id": "LIT-03",
                    "severity": "warning",
                    "status": "warn",
                    "message": "External literature estimates range from 310 to 490 km2.",
                }
            ],
        }
    ]
    prep = prepare_calibration_review(
        "What was the burned area?",
        "The burned area was exactly 425.13 km2.",
        prior_results=prior,
    )
    assert prep["signals"]["prior_caveat_count"] == 1
    assert prep["precheck_hints"]

    cal_warn = evaluate_calibration_findings(
        "The burned area was exactly 425.13 km2.",
        prior_results=prior,
    )
    assert cal_warn.status == ValidationStatus.WARN
    assert any(
        f.check_id == "CAL-01" and f.status == ValidationStatus.WARN for f in cal_warn.findings
    )
    assert any(
        f.check_id == "CAL-02" and f.status == ValidationStatus.WARN for f in cal_warn.findings
    )

    cal_pass = evaluate_calibration_findings(
        "Burned area was approximately 425 ± 45 km2; note that cloud cover and differing "
        "methodology produce caveats across published estimates.",
        prior_results=prior,
    )
    assert cal_pass.status == ValidationStatus.PASS


def test_geostars_citations_offline_online_and_entailment() -> None:
    answer = (
        "Hansen et al. (2013) report global forest change (DOI: 10.1126/science.1244693). "
        "A follow-up preprint arXiv:2401.12345 and ESA summary https://earth.esa.int/valid "
        "confirm the trend, while https://example.org/dead-link is broken and DOI 10.9999/fake.000 "
        "does not exist."
    )

    # Offline mode: syntax only
    offline = verify_citations_and_metadata(answer, verify_online=False)
    assert offline.status == ValidationStatus.PASS
    assert offline.metadata["verify_online"] is False
    assert len(offline.metadata["dois"]) == 2
    assert len(offline.metadata["arxiv_ids"]) == 1

    # Mocked online HTTP fetcher
    def _fake_fetcher(url: str, method: str, timeout_s: float) -> tuple[int, str]:
        if "api.crossref.org/works/10.1126" in url:
            payload = {
                "message": {
                    "title": ["High-Resolution Global Maps of 21st-Century Forest Cover Change"],
                    "published-print": {"date-parts": [[2013, 11, 15]]},
                }
            }
            return (200, json.dumps(payload))
        if "10.9999" in url:
            return (404, "")
        if "export.arxiv.org" in url and "2401.12345" in url:
            atom = (
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<feed xmlns="http://www.w3.org/2005/Atom">'
                "<entry><title>Satellite Forest Monitoring</title>"
                "<published>2024-01-15T00:00:00Z</published></entry></feed>"
            )
            return (200, atom)
        if "earth.esa.int/valid" in url:
            return (200, "")
        if "example.org/dead-link" in url:
            return (404, "")
        return (404, "")

    online = verify_citations_and_metadata(
        answer,
        sources=[{"doi": "10.1126/science.1244693", "year": 2019}],  # intentional year mismatch
        verify_online=True,
        http_fetcher=_fake_fetcher,
    )
    assert online.status == ValidationStatus.FAIL
    findings_by_id: dict[str, list[ValidationStatus]] = {}
    for f in online.findings:
        findings_by_id.setdefault(f.check_id, []).append(f.status)
    assert ValidationStatus.FAIL in findings_by_id["CIT-02"]
    assert ValidationStatus.FAIL in findings_by_id["CIT-03"]
    assert ValidationStatus.WARN in findings_by_id["CIT-04"]

    # Entailment prepare + evaluate
    brief = prepare_entailment_review(
        "Summarize global forest cover change.",
        answer,
        citations_result=online.to_component_dict(),
    )
    assert brief["component"] == "entailment"
    assert len(brief["criteria"]) == 3

    ent_res = evaluate_entailment_findings(
        [
            {
                "check_id": "ENT-01",
                "check": "claim_support",
                "severity": "info",
                "message": "Hansen et al. (2013) supports the reported loss magnitude.",
            },
            {
                "check_id": "ENT-02",
                "check": "scope_faithfulness",
                "severity": "warning",
                "message": "Time window generalized from 2000-2012 to 2000-2020 without caveat.",
            },
        ],
        summary="Minor temporal scope drift detected.",
    )
    assert ent_res.status == ValidationStatus.WARN
    assert ent_res.metadata["summary"] == "Minor temporal scope drift detected."


def test_geostars_grounding_tool_trace_and_oracle() -> None:
    # 1. Valid grounded tool trace
    good_trace = [
        {
            "tool": "glofas_query_point_forecast",
            "arguments": {
                "lat": 48.2,
                "lon": 16.37,
                "start_date": "2024-09-10",
                "end_date": "2024-09-18",
            },
            "result": {"peak_discharge_m3s": 6420.5, "exceedance_probability_pct": 82.0},
            "ok": True,
        }
    ]
    good_answer = (
        "At Vienna (48.2N, 16.37E), GloFAS forecasts peak Danube discharge of 6420.5 m3/s "
        "with an 82% exceedance probability."
    )
    prep = prepare_tool_trace_review("Forecast Danube discharge", good_answer, good_trace)
    assert prep["analysis"]["param_issues"] == []
    assert prep["analysis"]["matched_claim_count"] >= 1

    good_res = evaluate_tool_trace_audit("Forecast Danube discharge", good_answer, good_trace)
    assert good_res.status == ValidationStatus.PASS

    # 2. Bad parameters + silent failure masking
    bad_trace = [
        {
            "tool": "eo_query",
            "arguments": {
                "lat": 120.5,
                "lon": -210.0,
                "start_date": "2024-10-01",
                "end_date": "2024-09-01",
            },
            "error": "HTTP 500 Internal Server Error",
            "ok": False,
        }
    ]
    bad_answer = "Satellite retrieval shows burned area was 340 km2."
    bad_res = evaluate_tool_trace_audit("Compute burned area", bad_answer, bad_trace)
    assert bad_res.status == ValidationStatus.FAIL
    bad_ids = {(f.check_id, f.status) for f in bad_res.findings}
    assert ("TLC-02", ValidationStatus.FAIL) in bad_ids
    assert ("TLC-04", ValidationStatus.FAIL) in bad_ids

    # 3. Oracle brief + concordance (unit-normalized 50 ha vs 0.5 km2)
    obrief = prepare_oracle_brief(
        "What was the burned area of the 2023 wildfire?",
        "The wildfire burned 50 ha of forest.",
    )
    assert obrief["eo_computable_hint"] is True

    orc_pass = evaluate_oracle_concordance(
        "The wildfire burned 50 ha of forest.",
        oracle_output="<RESULT><VARIABLE_NAME>burned_area</VARIABLE_NAME><VALUE>0.52</VALUE><UNITS>km2</UNITS></RESULT>",
        tolerance=0.15,
    )
    assert orc_pass.status == ValidationStatus.PASS
    assert orc_pass.metadata["median_rel_error"] is not None
    assert orc_pass.metadata["median_rel_error"] <= 0.15

    orc_warn = evaluate_oracle_concordance(
        "The wildfire burned 50 ha of forest.",
        oracle_output="<RESULT><VARIABLE_NAME>burned_area</VARIABLE_NAME><VALUE>0.62</VALUE><UNITS>km2</UNITS></RESULT>",
        tolerance=0.15,
    )
    assert orc_warn.status == ValidationStatus.WARN

    orc_fail = evaluate_oracle_concordance(
        "The wildfire burned 50 ha of forest.",
        oracle_output="<RESULT><VARIABLE_NAME>burned_area</VARIABLE_NAME><VALUE>2.5</VALUE><UNITS>km2</UNITS></RESULT>",
        tolerance=0.15,
    )
    assert orc_fail.status == ValidationStatus.FAIL

    orc_skip = evaluate_oracle_concordance(
        "Explain the history of the Copernicus programme.",
        unavailable_reason="Policy/historical question not directly measurable in GEE.",
    )
    assert orc_skip.status == ValidationStatus.SKIP
    assert orc_skip.findings[0].check_id == "ORC-00"


def test_prose_mode_formulas_and_compatibility() -> None:
    # Prose-only formulas: inline arithmetic verified without missing-pipeline false alarms
    frm_ok = check_formulas_and_maths(
        question="What was the burned area and NDVI formula in 2023?",
        graph_raw="",
        response_text=(
            "Burned area in 2023 was 120 + 80 = 200 km2, with Sentinel-2 NDVI = "
            "(B8 - B4) / (B8 + B4)."
        ),
    )
    assert frm_ok.status == ValidationStatus.PASS
    assert not any(
        f.check_id == "FRM-04" and f.status == ValidationStatus.WARN for f in frm_ok.findings
    )

    frm_bad = check_formulas_and_maths(
        question="What was the total loss?",
        graph_raw="",
        response_text="Total loss was 120 + 80 = 250 km2.",
    )
    assert frm_bad.status == ValidationStatus.FAIL
    assert any(
        f.check_id == "MTH-01" and f.status == ValidationStatus.FAIL for f in frm_bad.findings
    )

    # Prose-only compatibility review
    cmp_brief = prepare_compatibility_review(
        question="Map flood extent during tropical monsoon under heavy cloud cover.",
        graph_raw="",
        response_text="Use optical Sentinel-2 NDVI to map flooded pixels during monsoon storms.",
    )
    assert cmp_brief["graph_summary"]["prose_only_mode"] is True
    assert cmp_brief["precheck_hints"]
    assert "Candidate EO Answer / Methodology" in cmp_brief["instructions"]


def test_valreport_cli_non_code_modes_and_html_panels(tmp_path: Path) -> None:
    # 1. Literature synthesis mode with --mode auto + --include-oracle + XSS payload
    out_lit = tmp_path / "lit_run"
    ans_file = tmp_path / "answer.txt"
    ans_file.write_text(
        "According to Hansen et al. (2013), DOI 10.1126/science.1244693, forest loss was 50 ha "
        "in 2023 <script>alert('xss')</script>.",
        encoding="utf-8",
    )
    src_file = tmp_path / "sources.json"
    src_file.write_text(
        json.dumps([{"doi": "10.1126/science.1244693", "year": 2013}]),
        encoding="utf-8",
    )

    rc = valreport_main(
        [
            "init",
            "--output-dir",
            str(out_lit),
            "--question-id",
            "q_lit_01",
            "--question",
            "How much forest was lost according to literature?",
            "--mode",
            "auto",
            "--include-oracle",
            "--answer-file",
            str(ans_file),
            "--sources-file",
            str(src_file),
        ]
    )
    assert rc == 0

    state_path = out_lit / "validation_state.json"
    state_json = json.loads(state_path.read_text(encoding="utf-8"))
    assert state_json["mode"] == "literature_synthesis"
    assert state_json["include_oracle"] is True
    assert state_json["step_order"] == [
        "claims",
        "citations",
        "entailment",
        "formulas",
        "litwebreview",
        "oracle",
        "calibration",
    ]

    # Finish every active step with realistic ComponentResult outputs
    claims_res = check_claims_and_bounds(
        state_json["question"], ans_file.read_text(encoding="utf-8")
    ).to_component_dict()
    cit_res = verify_citations_and_metadata(
        ans_file.read_text(encoding="utf-8"),
        sources=[{"doi": "10.1126/science.1244693", "year": 2013}],
        verify_online=False,
    ).to_component_dict()
    ent_res = evaluate_entailment_findings(
        [
            {
                "check_id": "ENT-01",
                "check": "claim_support",
                "severity": "info",
                "message": "Supported.",
            }
        ],
        summary="All cited figures match Hansen et al. (2013).",
    ).to_component_dict()
    frm_res = check_formulas_and_maths(
        question=state_json["question"],
        graph_raw="",
        response_text=ans_file.read_text(encoding="utf-8"),
    ).to_component_dict()
    orc_res = evaluate_oracle_concordance(
        ans_file.read_text(encoding="utf-8"),
        oracle_output="<RESULT><VARIABLE_NAME>loss</VARIABLE_NAME><VALUE>0.51</VALUE><UNITS>km2</UNITS></RESULT>",
    ).to_component_dict()
    cal_res = evaluate_calibration_findings(
        ans_file.read_text(encoding="utf-8")
    ).to_component_dict()

    for step_name, payload in (
        ("claims", claims_res),
        ("citations", cit_res),
        ("entailment", ent_res),
        ("formulas", frm_res),
        ("oracle", orc_res),
        ("calibration", cal_res),
    ):
        assert valreport_main(["start-step", "--state", str(state_path), "--step", step_name]) == 0
        assert (
            valreport_main(
                [
                    "finish-step",
                    "--state",
                    str(state_path),
                    "--step",
                    step_name,
                    "--result-json",
                    json.dumps(payload),
                ]
            )
            == 0
        )

    assert (
        valreport_main(
            [
                "skip-step",
                "--state",
                str(state_path),
                "--step",
                "litwebreview",
                "--reason",
                "Offline unit test",
            ]
        )
        == 0
    )
    assert valreport_main(["finalize", "--state", str(state_path)]) == 0

    report_html = (out_lit / "validation_report.html").read_text(encoding="utf-8")
    q_html = (out_lit / "question_report.html").read_text(encoding="utf-8")
    result_json = json.loads((out_lit / "validation_result.json").read_text(encoding="utf-8"))

    assert result_json["mode"] == "literature_synthesis"
    assert "Literature &amp; Web Synthesis Audit" in report_html
    assert "<code>literature_synthesis</code>" in report_html
    assert "Claims Extracted:" in report_html
    assert "<th>Extracted Claim" in report_html
    assert 'class="gs-help"' in report_html
    assert 'id="gs-help-popover"' in report_html
    assert "Offline Syntax" in report_html
    assert "All cited figures match Hansen et al. (2013)." in report_html
    assert "Oracle Claims:" in report_html
    assert "Median Rel. Error:" in report_html
    assert "Uncertainty Disclosed:" in report_html
    # Empty Mermaid DAG card is omitted in non-code mode when no graph exists
    assert "Execution Pipeline DAG" not in report_html
    # XSS script tag escaped
    assert "<script>alert('xss')</script>" not in report_html
    # Question report shows mode suffix
    assert "Literature &amp; Web Synthesis Audit" in q_html
    assert (out_lit / "index.html").is_file()

    # 2. Tool-trace mode via --tool-trace-file
    out_tlc = tmp_path / "tlc_run"
    trace_file = tmp_path / "trace.json"
    trace_file.write_text(
        json.dumps(
            [
                {
                    "tool": "glofas_query",
                    "arguments": {"lat": 48.2, "lon": 16.37},
                    "result": {"peak": 6420.5},
                    "ok": True,
                }
            ]
        ),
        encoding="utf-8",
    )
    assert (
        valreport_main(
            [
                "init",
                "--output-dir",
                str(out_tlc),
                "--question-id",
                "q_tlc_01",
                "--question",
                "Danube peak discharge?",
                "--mode",
                "tool_trace",
                "--tool-trace-file",
                str(trace_file),
            ]
        )
        == 0
    )
    tlc_state = out_tlc / "validation_state.json"
    tlc_res = evaluate_tool_trace_audit(
        "Danube peak discharge?",
        "Peak discharge is 6420.5 m3/s.",
        json.loads(trace_file.read_text(encoding="utf-8")),
    ).to_component_dict()
    assert (
        valreport_main(
            [
                "finish-step",
                "--state",
                str(tlc_state),
                "--step",
                "tool_trace",
                "--result-json",
                json.dumps(tlc_res),
            ]
        )
        == 0
    )
    tlc_html = (out_tlc / "validation_report.html").read_text(encoding="utf-8")
    assert "Tool Calls:" in tlc_html
    assert "Grounded Claims:" in tlc_html
    assert "Agentic / API Tool-Trace Audit" in tlc_html

    # 3. Conceptual EO mode with Mermaid DAG (includes integrity + physics panel)
    out_con = tmp_path / "con_run"
    dag_file = tmp_path / "concept.mmd"
    dag_file.write_text(
        "graph TD\nA[Sentinel-1 GRD] --> B[Speckle Filter] --> C[Flood Map]\n",
        encoding="utf-8",
    )
    assert (
        valreport_main(
            [
                "init",
                "--output-dir",
                str(out_con),
                "--question-id",
                "q_con_01",
                "--question",
                "Design a cloud-proof flood mapping workflow.",
                "--mode",
                "auto",
                "--graph-file",
                str(dag_file),
            ]
        )
        == 0
    )
    con_state_path = out_con / "validation_state.json"
    con_state = json.loads(con_state_path.read_text(encoding="utf-8"))
    assert con_state["mode"] == "conceptual_eo"
    assert con_state["step_order"] == [
        "integrity",
        "physics",
        "formulas",
        "compatibility",
        "litwebreview",
        "calibration",
    ]
    phy_res = check_eo_physics_text(
        "Design a cloud-proof flood mapping workflow.",
        (
            "Use Sentinel-1 C-band SAR (2014 onward) at 10 m resolution for "
            "cloud-penetrating flood mapping."
        ),
    ).to_component_dict()
    assert (
        valreport_main(
            [
                "finish-step",
                "--state",
                str(con_state_path),
                "--step",
                "physics",
                "--result-json",
                json.dumps(phy_res),
            ]
        )
        == 0
    )
    con_html = (out_con / "validation_report.html").read_text(encoding="utf-8")
    assert "EO Missions Detected:" in con_html
    assert "Sentinel-1" in con_html
    assert "Conceptual &amp; Scientific EO Audit" in con_html


async def test_new_mcp_servers_manifests_tools_and_skill_spec() -> None:
    # Skill spec still passes AgentSkills validation and stays network="none"
    skill_dir = REPO_ROOT / "skills" / "geostars-validation"
    skill_def = validate_skill_dir(skill_dir)
    assert skill_def.frontmatter.name == "geostars-validation"
    val_manifest = load_container_manifest(skill_dir)
    assert val_manifest.network == "none"

    # Container manifests for all 3 new MCP servers
    expected_manifests: dict[str, tuple[str, str]] = {
        "geostars-claims": ("none", "geostars-mcp-geostars-claims:latest"),
        "geostars-citations": ("bridge", "geostars-mcp-geostars-citations:latest"),
        "geostars-grounding": ("none", "geostars-mcp-geostars-grounding:latest"),
    }
    for name, (expected_net, expected_img) in expected_manifests.items():
        m = load_container_manifest(REPO_ROOT / "mcp_servers" / name)
        assert m.kind == ComponentKind.MCP_SERVER
        assert m.name == name
        assert m.network == expected_net
        assert m.image == expected_img

    # FastMCP tool registration verification
    claims_tools = {t.name for t in await claims_mcp_server.list_tools()}
    assert claims_tools == {
        "check_claims",
        "check_eo_physics",
        "list_eo_missions",
        "prepare_calibration",
        "evaluate_calibration",
    }

    citations_tools = {t.name for t in await citations_mcp_server.list_tools()}
    assert citations_tools == {
        "verify_citations",
        "prepare_entailment",
        "evaluate_entailment",
    }

    grounding_tools = {t.name for t in await grounding_mcp_server.list_tools()}
    assert grounding_tools == {
        "prepare_tool_trace",
        "evaluate_tool_trace",
        "prepare_oracle",
        "evaluate_oracle",
    }
