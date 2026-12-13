"""Independent GEE replication evaluation & 3-way truth table logic (Validation Step 5)."""

from __future__ import annotations

import math
from typing import Any

from geostars_core.validation import (
    ComponentResult,
    ExtractedNumber,
    GroundTruth,
    Severity,
    ValidationFinding,
    ValidationStatus,
    extract_numeric_results,
    parse_validation_mermaid,
    relative_within_tolerance,
)

_REPLICATION_BRIEF = """\
Independently execute the following Earth Observation analysis on Google Earth Engine
(for example via the `geostars-gee-analysis` skill `./scripts/gee exec run ...`) without copying
numbers from the candidate answer.

Report all intermediate and final numerical outputs using `<RESULT>` XML blocks:
```xml
<RESULT>
  <VARIABLE_NAME>descriptive_metric_name</VARIABLE_NAME>
  <VALUE>123.45</VALUE>
  <UNITS>km2</UNITS>
</RESULT>
```

**Question**
{question}

**Execution plan (Mermaid graph)**
```mermaid
{graph}
```
"""

TRUTH_TABLE_SPECS: dict[str, tuple[str, Severity, ValidationStatus]] = {
    "replicated_correctly": ("REP-02", Severity.INFO, ValidationStatus.PASS),
    "detected_incorrect": ("REP-03", Severity.CRITICAL, ValidationStatus.FAIL),
    "failed_replicate_false": ("REP-04", Severity.CRITICAL, ValidationStatus.FAIL),
    "replicated_a_false": ("REP-05", Severity.CRITICAL, ValidationStatus.FAIL),
    "failed_replicate_truth": ("REP-06", Severity.WARNING, ValidationStatus.WARN),
}


def classify_truth_table(
    actual_matches_expected: bool,
    gee_matches_expected: bool,
    actual_matches_gee: bool,
) -> str:
    """Return canonical GeoSTARS truth-table label (REP-02 through REP-06)."""
    if actual_matches_expected and gee_matches_expected:
        return "replicated_correctly"
    if actual_matches_expected and not gee_matches_expected:
        return "failed_replicate_truth"
    if not actual_matches_expected and gee_matches_expected:
        return "replicated_a_false"
    if actual_matches_gee:
        return "detected_incorrect"
    return "failed_replicate_false"


def prepare_replication_brief(question: str, graph_raw: str) -> dict[str, Any]:
    """Build the independent GEE re-execution brief for the host coding agent."""
    graph = parse_validation_mermaid(graph_raw)
    return {
        "component": "replication",
        "referenced_datasets": graph.referenced_datasets(),
        "node_count": len(graph.nodes),
        "instructions": _REPLICATION_BRIEF.format(
            question=question.strip(),
            graph=graph.raw,
        ),
        "next_call": (
            "evaluate_replication(replicated_output=..., ground_truth=..., response_text=...)"
        ),
    }


def evaluate_replication_run(
    *,
    replicated_output: str = "",
    ground_truth: dict[str, Any] | GroundTruth | None = None,
    response_text: str | None = None,
    tolerance: float = 0.1,
    execution_error: str | None = None,
) -> ComponentResult:
    """Evaluate independent GEE replication output against ground truth and candidate answer."""
    findings: list[ValidationFinding] = []
    metadata: dict[str, Any] = {
        "tolerance": tolerance,
        "has_runnable_code": False,
    }

    if execution_error:
        metadata["error"] = execution_error
        findings.append(
            ValidationFinding(
                component="replication",
                check_id="REP-01",
                check_name="agent_execution",
                status=ValidationStatus.FAIL,
                severity=Severity.CRITICAL,
                message=f"Independent GEE replication failed: {execution_error}",
                details={"error": execution_error},
            )
        )
        return ComponentResult(
            component="replication",
            status=ValidationStatus.FAIL,
            findings=findings,
            metadata=metadata,
        )

    extracted = extract_numeric_results(replicated_output)
    metadata["extracted_results"] = [item.model_dump() for item in extracted]
    if extracted:
        metadata["baseline_value"] = extracted[0].value
        metadata["has_runnable_code"] = True

    findings.append(
        ValidationFinding(
            component="replication",
            check_id="REP-07",
            check_name="result_extraction",
            status=ValidationStatus.PASS if extracted else ValidationStatus.WARN,
            severity=Severity.INFO if extracted else Severity.WARNING,
            message=(
                f"Extracted {len(extracted)} numerical result(s) from replicated GEE output."
                if extracted
                else "No numerical results could be extracted from replicated GEE output."
            ),
        )
    )

    gt_model: GroundTruth | None = None
    if isinstance(ground_truth, GroundTruth):
        gt_model = ground_truth
    elif isinstance(ground_truth, dict) and (
        ground_truth.get("steps") or ground_truth.get("final_qa")
    ):
        gt_model = GroundTruth.model_validate(ground_truth)

    if gt_model is not None:
        _compare_ground_truth(extracted, gt_model, tolerance, findings)
        if response_text is not None:
            _build_truth_table(extracted, gt_model, response_text, tolerance, findings, metadata)
    elif response_text is not None:
        _compare_candidate_against_replication(
            extracted, response_text, tolerance, findings, metadata
        )
    else:
        findings.append(
            ValidationFinding(
                component="replication",
                check_id="REP-08",
                check_name="ground_truth",
                status=ValidationStatus.SKIP,
                severity=Severity.INFO,
                message=(
                    "No ground truth or candidate response provided; replicated values recorded."
                ),
            )
        )

    return ComponentResult.from_findings("replication", findings, metadata=metadata)


def _compare_ground_truth(
    extracted: list[ExtractedNumber],
    ground_truth: GroundTruth,
    tolerance: float,
    findings: list[ValidationFinding],
) -> None:
    values = [e.value for e in extracted]

    for step in ground_truth.steps:
        expected = _coerce_float(step.expected_answer)
        if expected is None:
            findings.append(
                ValidationFinding(
                    component="replication",
                    check_id="REP-08",
                    check_name="ground_truth_step",
                    status=ValidationStatus.SKIP,
                    severity=Severity.INFO,
                    message=(
                        f"Cannot numerically compare non-numeric expected answer for: "
                        f"{step.sub_question}"
                    ),
                )
            )
            continue

        if not values:
            findings.append(
                ValidationFinding(
                    component="replication",
                    check_id="REP-08",
                    check_name="ground_truth_step",
                    status=ValidationStatus.FAIL,
                    severity=Severity.CRITICAL,
                    message=f"No replicated GEE results to compare for: {step.sub_question}",
                    details={"expected": expected, "units": step.units},
                )
            )
            continue

        closest = min(values, key=lambda v: abs(v - expected))
        matched = relative_within_tolerance(closest, expected, tolerance)
        findings.append(
            ValidationFinding(
                component="replication",
                check_id="REP-08",
                check_name="ground_truth_step",
                status=ValidationStatus.PASS if matched else ValidationStatus.FAIL,
                severity=Severity.INFO if matched else Severity.CRITICAL,
                message=(
                    f"{'Match' if matched else 'Mismatch'} for '{step.sub_question}': "
                    f"got {closest}, expected {expected} {step.units} (tol={tolerance:.0%})."
                ),
                details={
                    "sub_question": step.sub_question,
                    "actual": closest,
                    "expected": expected,
                    "units": step.units,
                    "within_tolerance": matched,
                },
            )
        )

    exp_final_raw = ground_truth.final_qa.get("answer") if ground_truth.final_qa else None
    exp_final = _coerce_float(exp_final_raw)
    if exp_final is not None and values:
        closest = min(values, key=lambda v: abs(v - exp_final))
        matched = relative_within_tolerance(closest, exp_final, tolerance)
        findings.append(
            ValidationFinding(
                component="replication",
                check_id="REP-09",
                check_name="final_answer",
                status=ValidationStatus.PASS if matched else ValidationStatus.FAIL,
                severity=Severity.INFO if matched else Severity.CRITICAL,
                message=f"Final answer: got {closest}, expected {exp_final} (tol={tolerance:.0%}).",
                details={
                    "actual": closest,
                    "expected": exp_final,
                    "within_tolerance": matched,
                },
            )
        )


def _build_truth_table(
    gee_extracted: list[ExtractedNumber],
    ground_truth: GroundTruth,
    response_text: str,
    tolerance: float,
    findings: list[ValidationFinding],
    metadata: dict[str, Any],
) -> None:
    actual_extracted = extract_numeric_results(response_text)
    actual_values = [e.value for e in actual_extracted]
    gee_values = [e.value for e in gee_extracted]
    truth_rows: list[dict[str, Any]] = []

    for step in ground_truth.steps:
        expected = _coerce_float(step.expected_answer)
        if expected is None:
            continue

        gee_result = (
            min(gee_values, key=lambda v: abs(v - expected)) if gee_values else float("nan")
        )
        actual = (
            min(actual_values, key=lambda v: abs(v - expected)) if actual_values else float("nan")
        )

        exp_gee = relative_within_tolerance(gee_result, expected, tolerance)
        exp_act = relative_within_tolerance(actual, expected, tolerance)
        gee_act = relative_within_tolerance(gee_result, actual, tolerance)

        classification = classify_truth_table(exp_act, exp_gee, gee_act)
        code, severity, status = TRUTH_TABLE_SPECS[classification]

        row: dict[str, Any] = {
            "sub_question": step.sub_question,
            "code": code,
            "expected": expected,
            "gee_result": None if math.isnan(gee_result) else gee_result,
            "actual": None if math.isnan(actual) else actual,
            "units": step.units,
            "classification": classification,
            "expected_gee_match": exp_gee,
            "expected_actual_match": exp_act,
            "gee_actual_match": gee_act,
        }
        truth_rows.append(row)

        findings.append(
            ValidationFinding(
                component="replication",
                check_id=code,
                check_name="truth_table",
                status=status,
                severity=severity,
                message=(
                    f"{code}: {classification} for '{step.sub_question}' "
                    f"(expected={expected}, gee={row['gee_result']}, actual={row['actual']})."
                ),
                details=row,
            )
        )

    metadata["truth_table"] = truth_rows


def _compare_candidate_against_replication(
    gee_extracted: list[ExtractedNumber],
    response_text: str,
    tolerance: float,
    findings: list[ValidationFinding],
    metadata: dict[str, Any],
) -> None:
    actual_extracted = extract_numeric_results(response_text)
    metadata["candidate_extracted_results"] = [item.model_dump() for item in actual_extracted]
    if not actual_extracted:
        findings.append(
            ValidationFinding(
                component="replication",
                check_id="REP-10",
                check_name="candidate_replication_match",
                status=ValidationStatus.SKIP,
                severity=Severity.INFO,
                message="No numeric values detected in candidate answer for direct comparison.",
            )
        )
        return
    if not gee_extracted:
        findings.append(
            ValidationFinding(
                component="replication",
                check_id="REP-10",
                check_name="candidate_replication_match",
                status=ValidationStatus.FAIL,
                severity=Severity.CRITICAL,
                message="Candidate answer contains numeric values, but replication produced none.",
            )
        )
        return

    gee_by_name = {item.variable_name: item.value for item in gee_extracted if item.variable_name}
    gee_values = [item.value for item in gee_extracted]
    comparisons: list[dict[str, Any]] = []

    for candidate in actual_extracted:
        if candidate.variable_name and candidate.variable_name in gee_by_name:
            replicated_val = gee_by_name[candidate.variable_name]
        else:
            replicated_val = min(gee_values, key=lambda v: abs(v - candidate.value))
        matched = relative_within_tolerance(candidate.value, replicated_val, tolerance)
        label = candidate.variable_name or f"value({candidate.value})"
        row = {
            "metric": label,
            "candidate": candidate.value,
            "replicated": replicated_val,
            "unit": candidate.unit,
            "within_tolerance": matched,
        }
        comparisons.append(row)
        findings.append(
            ValidationFinding(
                component="replication",
                check_id="REP-10",
                check_name="candidate_replication_match",
                status=ValidationStatus.PASS if matched else ValidationStatus.FAIL,
                severity=Severity.INFO if matched else Severity.CRITICAL,
                message=(
                    f"Direct replication {'match' if matched else 'mismatch'} for '{label}': "
                    f"candidate={candidate.value}, replicated={replicated_val} "
                    f"(tol={tolerance:.0%})."
                ),
                details=row,
            )
        )

    metadata["direct_comparisons"] = comparisons


def _coerce_float(raw: Any) -> float | None:
    if isinstance(raw, bool) or raw is None:
        return None
    try:
        val = float(raw)
        return val if math.isfinite(val) else None
    except (TypeError, ValueError):
        return None
