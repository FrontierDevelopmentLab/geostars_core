"""Unit tests for shared GeoSTARS validation pipeline models, Mermaid parser, and extractors."""

from __future__ import annotations

from geostars_core.validation import (
    ComponentResult,
    CorrectionEvent,
    GroundTruth,
    GroundTruthStep,
    Severity,
    ValidationFinding,
    ValidationPipelineResult,
    ValidationStatus,
    aggregate_component_status,
    extract_mermaid_block,
    extract_numeric_results,
    parse_validation_mermaid,
    relative_within_tolerance,
)


def test_status_rank_and_component_result_aggregation() -> None:
    assert (
        ValidationStatus.PASS.rank
        < ValidationStatus.SKIP.rank
        < ValidationStatus.WARN.rank
        < ValidationStatus.FAIL.rank
        < ValidationStatus.ERROR.rank
    )

    f_info = ValidationFinding(
        component="integrity",
        check_name="c1",
        status=ValidationStatus.PASS,
        severity=Severity.INFO,
        message="ok",
    )
    f_warn = ValidationFinding(
        component="integrity",
        check_name="c2",
        status=ValidationStatus.WARN,
        severity=Severity.WARNING,
        message="minor",
    )
    f_crit = ValidationFinding(
        component="integrity",
        check_name="c3",
        status=ValidationStatus.FAIL,
        severity=Severity.CRITICAL,
        message="broken",
    )

    c_pass = ComponentResult.from_findings("integrity", [f_info])
    c_warn = ComponentResult.from_findings("sanity", [f_info, f_warn])
    c_fail = ComponentResult.from_findings("formulas", [f_info, f_warn, f_crit])
    c_skip = ComponentResult.skip("sensitivity", "no runnable code")

    assert c_pass.status == ValidationStatus.PASS
    assert c_warn.status == ValidationStatus.WARN
    assert c_fail.status == ValidationStatus.FAIL
    assert c_skip.status == ValidationStatus.SKIP
    assert aggregate_component_status([c_pass, c_skip]) == ValidationStatus.SKIP
    assert aggregate_component_status([c_pass, c_warn, c_skip]) == ValidationStatus.WARN
    assert aggregate_component_status([c_pass, c_warn, c_fail]) == ValidationStatus.FAIL

    pipeline = ValidationPipelineResult(
        question_id="q001",
        question="What is the mean NDVI?",
        overall_status=ValidationStatus.WARN,
        components=[c_pass, c_warn],
        corrections_applied=["Round 1: fixed cycle"],
        original_graph="graph TD\nA-->B-->A",
        final_graph="graph TD\nA-->B",
        correction_timeline=[
            CorrectionEvent(round=1, checker="integrity", issues="cycle", outcome="pass")
        ],
    )
    as_dict = pipeline.to_pipeline_dict()
    assert set(as_dict.keys()) == {
        "question_id",
        "question",
        "overall_status",
        "components",
        "corrections_applied",
        "graphs",
        "correction_timeline",
        "summary",
        "metadata",
    }
    assert as_dict["graphs"]["corrected"] == "graph TD\nA-->B"
    assert "[WARN] q001:" in as_dict["summary"]


def test_parse_validation_mermaid_preserves_cycles_orphans_and_node_types() -> None:
    raw = """
    <GRAPH>
    ```mermaid
    graph TD
      A["Dataset: COPERNICUS/S2_SR_HARMONIZED<br/>2023"] --> B[Compute NDVI]
      B -->|mean| C[Final Result]
      C --> B
      D[Isolated Orphan]
    ```
    </GRAPH>
    """
    extracted = extract_mermaid_block(raw)
    assert extracted is not None
    assert extracted.startswith("graph TD")

    graph = parse_validation_mermaid(raw)
    assert len(graph.nodes) == 4
    assert len(graph.edges) == 3
    assert [n.id for n in graph.dataset_nodes()] == ["A"]
    assert [n.id for n in graph.orphan_nodes()] == ["D"]
    assert graph.referenced_datasets() == ["COPERNICUS/S2_SR_HARMONIZED"]
    by_id = {n.id: n for n in graph.nodes}
    assert by_id["A"].node_type == "dataset"
    assert by_id["B"].node_type == "operation"
    assert by_id["C"].node_type == "result"


def test_extract_numeric_results_xml_priority_and_regex_fallback() -> None:
    xml_out = """
    Computed summary (year 2023):
    <RESULT>
      <VARIABLE_NAME>burned_area</VARIABLE_NAME>
      <VALUE>142.5</VALUE>
      <UNITS>km2</UNITS>
    </RESULT>
    """
    xml_items = extract_numeric_results(xml_out)
    assert len(xml_items) == 1
    assert xml_items[0].source == "xml"
    assert xml_items[0].variable_name == "burned_area"
    assert xml_items[0].value == 142.5
    assert xml_items[0].unit == "km2"

    plain_items = extract_numeric_results("Burned area was 1,250.5 km2 and NDVI increased by 12%.")
    assert [it.value for it in plain_items] == [1250.5, 12.0]
    assert [it.unit for it in plain_items] == ["km2", "%"]

    gt = GroundTruth(
        steps=[GroundTruthStep(sub_question="Burned area", expected_answer=1200, units="km2")],
        final_qa={"answer": 1200},
    )
    assert gt.steps[0].expected_answer == 1200

    assert relative_within_tolerance(105.0, 100.0, 0.1) is True
    assert relative_within_tolerance(120.0, 100.0, 0.1) is False
    assert relative_within_tolerance(0.05, 0.0, 0.1) is True
    assert relative_within_tolerance(float("nan"), 100.0, 0.1) is False
