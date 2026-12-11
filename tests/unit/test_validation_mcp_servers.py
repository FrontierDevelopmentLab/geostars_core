"""Unit and async MCP tool tests for all 7 local geostars-* validation MCP servers."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
_SERVER_DIRS = (
    "geostars-integrity",
    "geostars-sanity",
    "geostars-compatibility",
    "geostars-formulas",
    "geostars-replication",
    "geostars-factuality",
    "geostars-sensitivity",
)
for _srv_dir in _SERVER_DIRS:
    _src = REPO_ROOT / "mcp_servers" / _srv_dir / "src"
    if str(_src) not in sys.path:
        sys.path.insert(0, str(_src))

from geostars_compatibility_mcp.logic import (  # noqa: E402
    evaluate_compatibility_findings,
    prepare_compatibility_review,
)
from geostars_compatibility_mcp.server import server as compatibility_server  # noqa: E402
from geostars_core.validation import (  # noqa: E402
    CHECK_CATALOG,
    CHECK_ID_PATTERN,
    Severity,
    ValidationStatus,
)
from geostars_factuality_mcp.logic import (  # noqa: E402
    evaluate_factuality_findings,
    prepare_factuality_review,
    scan_code_static_hints,
)
from geostars_factuality_mcp.server import server as factuality_server  # noqa: E402
from geostars_formulas_mcp.logic import (  # noqa: E402
    check_formulas_and_maths,
    check_response_arithmetic,
    safe_eval_arithmetic,
)
from geostars_formulas_mcp.server import server as formulas_server  # noqa: E402
from geostars_integrity_mcp.logic import (  # noqa: E402
    build_graph_fix_prompt,
    check_graph_integrity,
)
from geostars_integrity_mcp.server import server as integrity_server  # noqa: E402
from geostars_replication_mcp.logic import (  # noqa: E402
    classify_truth_table,
    evaluate_replication_run,
    prepare_replication_brief,
)
from geostars_replication_mcp.server import server as replication_server  # noqa: E402
from geostars_sanity_mcp.gee_client import (  # noqa: E402
    initialize_gee_headless,
    reset_gee_init_state,
)
from geostars_sanity_mcp.logic import (  # noqa: E402
    prepare_sanity_extraction,
    verify_sanity_references,
)
from geostars_sanity_mcp.server import server as sanity_server  # noqa: E402
from geostars_sensitivity_mcp.logic import (  # noqa: E402
    apply_graph_perturbation,
    evaluate_sensitivity_results,
    generate_graph_perturbations,
)
from geostars_sensitivity_mcp.server import server as sensitivity_server  # noqa: E402

_VALID_GRAPH = """\
graph TD
  A[Dataset: COPERNICUS/S2_SR_HARMONIZED 2023-01-01 to 2023-12-31] --> B[Cloud mask and filter]
  B --> C[Compute NDVI threshold > 0.3]
  C --> D[Final Result]
"""


async def _call_mcp_tool(server: Any, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    """Call a tool on either mcp 1.x FastMCP or mcp 2.x MCPServer and return parsed dict."""
    raw = await server.call_tool(name, arguments)
    if isinstance(raw, tuple) and len(raw) == 2 and isinstance(raw[1], dict):
        return raw[1]
    if hasattr(raw, "structured_content") and isinstance(raw.structured_content, dict):
        return dict(raw.structured_content)
    if hasattr(raw, "content") and raw.content:
        first_item = raw.content[0]
        if hasattr(first_item, "text"):
            return dict(json.loads(first_item.text))
    if isinstance(raw, list) and raw:
        first = raw[0]
        if hasattr(first, "text"):
            return dict(json.loads(first.text))
    if isinstance(raw, dict):
        return raw
    raise AssertionError(f"Unexpected call_tool return shape for {name}: {type(raw)!r}")


# ==================================================================
# Step 1: geostars-integrity
# ==================================================================


def test_integrity_valid_cycle_disconnected_and_type_mismatch() -> None:
    ok_res = check_graph_integrity(_VALID_GRAPH)
    assert ok_res.status == ValidationStatus.PASS
    assert ok_res.metadata["node_count"] == 4
    assert ok_res.metadata["referenced_datasets"] == ["COPERNICUS/S2_SR_HARMONIZED"]

    cyclic = "graph TD\nA[Dataset: S2] --> B[Filter]\nB --> C[Mean]\nC --> B"
    cyc_res = check_graph_integrity(cyclic)
    assert cyc_res.status == ValidationStatus.FAIL
    assert any(
        f.check_name == "acyclicity" and f.severity == Severity.CRITICAL for f in cyc_res.findings
    )

    disconnected = "graph TD\nA[Data] --> B[Out]\nC[Detached] --> D[Island]"
    disc_res = check_graph_integrity(disconnected)
    assert disc_res.status == ValidationStatus.FAIL
    assert any(f.check_name == "connectivity" for f in disc_res.findings)

    mismatch = (
        "graph TD\n"
        "A[Dataset: LANDSAT] --> B[Reduce region]\n"
        "B --> C[Filter by date]"
    )
    mm_res = check_graph_integrity(mismatch)
    assert mm_res.status == ValidationStatus.WARN
    assert any(
        f.check_name == "type_mismatch" and f.severity == Severity.WARNING
        for f in mm_res.findings
    )

    fix = build_graph_fix_prompt(cyclic, ["Cycle detected in graph."], round_number=1)
    assert fix["round"] == 1
    assert "Cycle detected" in fix["instructions"]


# ==================================================================
# Step 2: geostars-sanity
# ==================================================================


def test_sanity_scope_stac_bands_and_availability() -> None:
    prep = prepare_sanity_extraction("What is the GDP of France?", _VALID_GRAPH)
    assert prep["in_eo_scope"] is False
    assert prep["scope_warning"]["check_name"] == "scope_check"
    assert prep["deterministic_hints"][0]["dataset"] == "COPERNICUS/S2_SR_HARMONIZED"

    def fake_stac(ds: str) -> dict[str, Any]:
        if ds == "COPERNICUS/S2_SR_HARMONIZED":
            return {"summaries": {"eo:bands": [{"name": "B4"}, {"name": "B8"}]}}
        raise RuntimeError("404 not found")

    def fake_avail(**kwargs: Any) -> dict[str, Any]:
        return {"image_count": 12 if kwargs["start_date"].startswith("2023") else 0}

    ok = verify_sanity_references(
        "What is the Sentinel-2 NDVI?",
        _VALID_GRAPH,
        extractions=[
            {
                "dataset": "COPERNICUS/S2_SR_HARMONIZED",
                "date_periods": [{"from": "2023-01-01", "to": "2023-12-31"}],
                "bands": ["B4", "B8"],
            }
        ],
        stac_fetcher=fake_stac,
        availability_checker=fake_avail,
    )
    assert ok.status == ValidationStatus.PASS

    warn_bands = verify_sanity_references(
        "What is the Sentinel-2 NDVI?",
        _VALID_GRAPH,
        extractions=[
            {
                "dataset": "COPERNICUS/S2_SR_HARMONIZED",
                "date_periods": [{"from": "2020-01-01", "to": "2020-12-31"}],
                "bands": ["B4", "B99"],
            }
        ],
        stac_fetcher=fake_stac,
        availability_checker=fake_avail,
    )
    assert warn_bands.status == ValidationStatus.WARN
    assert any(f.check_name == "bands_valid" for f in warn_bands.findings)
    assert any(
        f.check_name == "imagery_available" and f.status == ValidationStatus.WARN
        for f in warn_bands.findings
    )

    missing_ds = verify_sanity_references(
        "What is the NDVI?",
        _VALID_GRAPH,
        extractions=[{"dataset": "FAKE/COLLECTION"}],
        stac_fetcher=fake_stac,
        check_availability=False,
    )
    assert missing_ds.status == ValidationStatus.FAIL


def test_sanity_gee_project_precedence_prefers_earthengine_over_gcloud_adc(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """~/.config/earthengine/credentials['project'] must take priority over gcloud ADC."""

    class _FakeEE:
        def __init__(self) -> None:
            self.projects: list[str] = []

        def Initialize(self, *args: Any, project: str | None = None) -> None:
            if project is not None:
                self.projects.append(project)

    fake_home = tmp_path / "home"
    ee_dir = fake_home / ".config" / "earthengine"
    gcloud_dir = fake_home / ".config" / "gcloud"
    ee_dir.mkdir(parents=True)
    gcloud_dir.mkdir(parents=True)

    ee_cred = ee_dir / "credentials"
    ee_cred.write_text(
        json.dumps({"refresh_token": "tok-ee", "project": 480102689817}),
        encoding="utf-8",
    )
    (gcloud_dir / "application_default_credentials.json").write_text(
        json.dumps({"type": "authorized_user", "quota_project_id": "other-gcloud-proj"}),
        encoding="utf-8",
    )

    monkeypatch.setattr(Path, "home", classmethod(lambda cls: fake_home))
    for var in (
        "GEE_PROJECT",
        "EARTHENGINE_PROJECT",
        "GEE_PRIVATE_KEY_PATH",
        "GOOGLE_APPLICATION_CREDENTIALS",
    ):
        monkeypatch.delenv(var, raising=False)

    reset_gee_init_state()
    fake_ee = _FakeEE()

    # 1. Both EE credentials and gcloud ADC exist -> EE project wins
    proj = initialize_gee_headless(ee_module=fake_ee)
    assert proj == "480102689817"
    assert fake_ee.projects[-1] == "480102689817"

    # 2. Explicit GEE_PROJECT overrides both files
    monkeypatch.setenv("GEE_PROJECT", "explicit-proj")
    proj_env = initialize_gee_headless(ee_module=fake_ee)
    assert proj_env == "explicit-proj"
    assert fake_ee.projects[-1] == "explicit-proj"
    monkeypatch.delenv("GEE_PROJECT", raising=False)

    # 3. Without EE credentials project -> falls back to gcloud ADC quota_project_id
    ee_cred.unlink()
    proj_adc = initialize_gee_headless(ee_module=fake_ee)
    assert proj_adc == "other-gcloud-proj"
    assert fake_ee.projects[-1] == "other-gcloud-proj"
    reset_gee_init_state()


# ==================================================================
# Step 3: geostars-compatibility
# ==================================================================


def test_compatibility_prepare_and_evaluate() -> None:
    inverted = "graph TD\nA[Dataset: Sentinel-2] --> B[Reduce region mean] --> C[Filter cloud]"
    prep = prepare_compatibility_review("Mean NDVI?", inverted)
    assert len(prep["criteria"]) == 4
    assert any("Suspicious ordering" in hint for hint in prep["precheck_hints"])

    clean = evaluate_compatibility_findings([])
    assert clean.status == ValidationStatus.PASS

    warn = evaluate_compatibility_findings(
        [{"check": "missing_steps", "severity": "warning", "message": "Missing cloud mask."}],
        summary="Minor preprocessing omission",
    )
    assert warn.status == ValidationStatus.WARN
    assert warn.metadata["summary"] == "Minor preprocessing omission"


# ==================================================================
# Step 4 (+ Step 8): geostars-formulas
# ==================================================================


def test_formulas_indices_units_and_step8_safe_arithmetic() -> None:
    good_code = "ndvi = img.normalizedDifference(['B8', 'B4'])\narea_km2 = area.multiply(1e-6)"
    res = check_formulas_and_maths(
        "Compute mean NDVI and burned area in km2",
        _VALID_GRAPH,
        code=good_code,
        response_text="Total area is 10 + 5 = 15 km2.",
    )
    assert res.status == ValidationStatus.PASS
    assert "NDVI" in res.metadata["detected_indices"]
    assert res.metadata["arithmetic_expressions_checked"] == 1

    bad_math = check_response_arithmetic("Total is 10 + 5 = 20 and mean has extreme outliers.")
    assert bad_math.status == ValidationStatus.FAIL
    assert any(
        f.check_name == "calculation_replication" and f.severity == Severity.CRITICAL
        for f in bad_math.findings
    )
    assert any(
        f.check_name == "operation_appropriateness" and f.severity == Severity.WARNING
        for f in bad_math.findings
    )

    # Confirm AST evaluator safely rejects arbitrary code execution
    assert safe_eval_arithmetic("2 * (3 + 4)") == 14.0
    assert safe_eval_arithmetic("__import__('os').system('echo nope')") is None


# ==================================================================
# Step 5: geostars-replication
# ==================================================================


def test_replication_truth_table_and_direct_comparison() -> None:
    assert classify_truth_table(True, True, True) == "replicated_correctly"
    assert classify_truth_table(True, False, False) == "failed_replicate_truth"
    assert classify_truth_table(False, True, False) == "replicated_a_false"
    assert classify_truth_table(False, False, True) == "detected_incorrect"
    assert classify_truth_table(False, False, False) == "failed_replicate_false"

    gt = {
        "steps": [{"sub_question": "Burned area", "expected_answer": 100.0, "units": "km2"}],
        "final_qa": {"answer": 100.0},
    }
    xml_rep = (
        "<RESULT><VARIABLE_NAME>burned_area</VARIABLE_NAME>"
        "<VALUE>102.0</VALUE><UNITS>km2</UNITS></RESULT>"
    )
    res = evaluate_replication_run(
        replicated_output=xml_rep,
        ground_truth=gt,
        response_text="The burned area was 99.0 km2.",
        tolerance=0.1,
    )
    assert res.status == ValidationStatus.PASS
    assert res.metadata["truth_table"][0]["code"] == "REP-02"
    assert res.metadata["baseline_value"] == 102.0
    assert res.metadata["has_runnable_code"] is True

    # Direct comparison when no ground truth is provided
    direct_fail = evaluate_replication_run(
        replicated_output=xml_rep,
        response_text="<RESULT><VARIABLE_NAME>burned_area</VARIABLE_NAME><VALUE>250.0</VALUE><UNITS>km2</UNITS></RESULT>",
        tolerance=0.1,
    )
    assert direct_fail.status == ValidationStatus.FAIL

    err_res = evaluate_replication_run(execution_error="EE quota exceeded")
    assert err_res.status == ValidationStatus.FAIL
    assert err_res.metadata["has_runnable_code"] is False

    brief = prepare_replication_brief("What area burned?", _VALID_GRAPH)
    assert "COPERNICUS/S2_SR_HARMONIZED" in brief["referenced_datasets"]


# ==================================================================
# Step 6: geostars-factuality
# ==================================================================


def test_factuality_static_hints_and_evaluation() -> None:
    risky_code = (
        "def gee_main():\n"
        "    ic = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')"
        ".filterDate('2023-01-01', '2023-06-01')\n"
        "    try:\n"
        "        val = ic.first().getInfo()\n"
        "    except:\n"
        "        val = 0\n"
    )
    hints = scan_code_static_hints(risky_code)
    hint_texts = " ".join(h["hint"] for h in hints)
    assert "filterBounds" in hint_texts
    assert "Bare 'except:'" in hint_texts

    prep = prepare_factuality_review(
        "Compute NDVI",
        _VALID_GRAPH,
        code=risky_code,
        replication_metadata={"error": "mismatch"},
    )
    assert prep["has_code"] is True
    assert "Replication metadata" in prep["instructions"]

    ev = evaluate_factuality_findings(
        [{"check": "code_inspection", "severity": "critical", "message": "Missing filterBounds."}]
    )
    assert ev.status == ValidationStatus.FAIL


# ==================================================================
# Step 7: geostars-sensitivity
# ==================================================================


def test_sensitivity_perturbations_bounds_variance_and_skip() -> None:
    graph_with_all = (
        "graph TD\n"
        "A[Dataset: COPERNICUS/S2_SR_HARMONIZED 2023-01-01 at 40.4168, -3.7038] "
        "--> B[NDVI > 0.30] --> C[Result]"
    )
    gen = generate_graph_perturbations(
        graph_with_all,
        alt_datasets={"COPERNICUS/S2_SR_HARMONIZED": "LANDSAT/LC08/C02/T1_L2"},
    )
    assert set(gen["applicable_axes"]) == {
        "temporal_shift",
        "spatial_shift",
        "threshold_variation",
        "dataset_substitution",
    }
    assert "2024-01-01" in (apply_graph_perturbation(graph_with_all, "temporal_shift") or "")

    # Skip cleanly when no runnable code is available
    skipped = evaluate_sensitivity_results(
        unavailable_reason="No satisfactory runnable GEE code available."
    )
    assert skipped.status == ValidationStatus.SKIP

    # Tight pass
    passed = evaluate_sensitivity_results(
        baseline_value=100.0,
        axis_results={"temporal_shift": 102.0, "spatial_shift": None},
        tolerance=0.15,
    )
    assert passed.status == ValidationStatus.PASS
    assert any(
        f.check_name == "convergence_check" and "cluster tightly" in f.message
        for f in passed.findings
    )

    # Far outside tolerance -> FAIL
    failed = evaluate_sensitivity_results(
        baseline_value=100.0,
        axis_results={"temporal_shift": 150.0},
        tolerance=0.15,
    )
    assert failed.status == ValidationStatus.FAIL
    assert any(
        f.check_name == "bounds_check" and f.severity == Severity.CRITICAL
        for f in failed.findings
    )


# ==================================================================
# Async MCP tool registration & invocation across all 7 servers
# ==================================================================


@pytest.mark.asyncio
async def test_all_seven_mcp_servers_expose_and_execute_tools() -> None:
    expected_tools = [
        (integrity_server, {"check_integrity", "prepare_graph_fix"}),
        (sanity_server, {"prepare_sanity", "verify_sanity"}),
        (compatibility_server, {"prepare_compatibility", "evaluate_compatibility"}),
        (formulas_server, {"check_formulas", "check_arithmetic", "list_reference_formulas"}),
        (replication_server, {"prepare_replication", "evaluate_replication"}),
        (factuality_server, {"prepare_factuality", "evaluate_factuality"}),
        (sensitivity_server, {"generate_perturbations", "evaluate_sensitivity"}),
    ]
    for srv, tool_set in expected_tools:
        listed = await srv.list_tools()
        assert tool_set.issubset({t.name for t in listed})

    int_out = await _call_mcp_tool(integrity_server, "check_integrity", {"graph_raw": _VALID_GRAPH})
    assert int_out["component"] == "integrity"
    assert int_out["status"] == "pass"

    san_out = await _call_mcp_tool(
        sanity_server,
        "prepare_sanity",
        {"question": "Sentinel-2 NDVI", "graph_raw": _VALID_GRAPH},
    )
    assert san_out["in_eo_scope"] is True

    cmp_out = await _call_mcp_tool(
        compatibility_server,
        "evaluate_compatibility",
        {"findings": []},
    )
    assert cmp_out["status"] == "pass"

    frm_out = await _call_mcp_tool(
        formulas_server,
        "check_formulas",
        {"question": "NDVI", "graph_raw": _VALID_GRAPH, "response_text": "2 + 2 = 4"},
    )
    assert frm_out["status"] == "pass"

    rep_out = await _call_mcp_tool(
        replication_server,
        "evaluate_replication",
        {"replicated_output": "Mean NDVI: 0.65"},
    )
    assert rep_out["component"] == "replication"

    fac_out = await _call_mcp_tool(
        factuality_server,
        "evaluate_factuality",
        {"findings": []},
    )
    assert fac_out["status"] == "pass"

    sen_out = await _call_mcp_tool(
        sensitivity_server,
        "evaluate_sensitivity",
        {"unavailable_reason": "No runnable code available"},
    )
    assert sen_out["status"] == "skip"

    # Verify every finding emitted across all 7 MCP servers carries a registered XXX-NN check_id
    for comp_out in (int_out, cmp_out, frm_out, rep_out, fac_out, sen_out):
        assert comp_out["findings"], f"{comp_out['component']} emitted no findings"
        for finding in comp_out["findings"]:
            cid = finding["check_id"]
            assert CHECK_ID_PATTERN.match(cid), f"Invalid check_id {cid!r} in {finding}"
            assert cid in CHECK_CATALOG, f"Unregistered check_id {cid!r}"

    # Spot-check specific canonical codes across all 7 servers
    assert {f["check_id"] for f in int_out["findings"]} >= {
        "INT-01",
        "INT-02",
        "INT-03",
        "INT-04",
        "INT-05",
        "INT-06",
        "INT-07",
    }
    assert san_out["in_eo_scope"] is True
    assert cmp_out["findings"][0]["check_id"] == "CMP-05"
    assert {"FRM-01", "MTH-01"}.issubset({f["check_id"] for f in frm_out["findings"]})
    assert {"REP-07", "REP-08"}.issubset({f["check_id"] for f in rep_out["findings"]})
    assert fac_out["findings"][0]["check_id"] == "FAC-03"
    assert sen_out["findings"][0]["check_id"] == "SEN-00"
