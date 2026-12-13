"""Tool-trace grounding (TLC-00..04) and GEE computational oracle (ORC-00..03) logic."""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from datetime import date
from typing import Any

from geostars_core.benchmark.numeric import (
    extract_claims_from_text,
    score_numeric_claims,
)
from geostars_core.validation import (
    ComponentResult,
    Severity,
    ValidationFinding,
    ValidationStatus,
    extract_numeric_results,
)

_SEVERITY_MAP: dict[str, Severity] = {
    "info": Severity.INFO,
    "warning": Severity.WARNING,
    "warn": Severity.WARNING,
    "critical": Severity.CRITICAL,
    "error": Severity.CRITICAL,
}

_STATUS_MAP: dict[Severity, ValidationStatus] = {
    Severity.INFO: ValidationStatus.PASS,
    Severity.WARNING: ValidationStatus.WARN,
    Severity.CRITICAL: ValidationStatus.FAIL,
}

_ISO_DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})")
_DISCLOSURE_RE = re.compile(
    r"\b(?:error|failed|failure|timeout|unavailable|no\s+(?:results?|data|records?)|"
    r"empty\s+(?:result|response)|cannot\s+(?:retrieve|determine|verify)|unable\s+to)\b",
    re.IGNORECASE,
)
_COMPUTABLE_EO_RE = re.compile(
    r"\b(?:area|burnt|burned|flood|inundat|glacier|ndvi|ndwi|nbr|evi|lst|"
    r"temperature|precipitation|rainfall|deforestation|forest\s+loss|canopy|"
    r"chlorophyll|turbidity|spm|elevation|snow|ice|drought|soil\s+moisture|"
    r"sentinel|landsat|modis|era5|chirps|viirs)\b",
    re.IGNORECASE,
)
_NUMBER_RE = re.compile(r"-?\d+(?:\.\d+)?")

TOOL_TRACE_CRITERIA: tuple[dict[str, str], ...] = (
    {
        "check_id": "TLC-01",
        "check": "tool_selection_adequacy",
        "criterion": "Were the invoked external/MCP tools physically and spatiotemporally "
        "appropriate for the EO question?",
    },
    {
        "check_id": "TLC-02",
        "check": "tool_parameter_sanity",
        "criterion": "Were coordinates, bounding boxes, date windows, and region names valid "
        "and aligned with the question?",
    },
    {
        "check_id": "TLC-03",
        "check": "tool_output_faithfulness",
        "criterion": "Do numbers and conclusions in the final prose faithfully match the "
        "actual tool outputs without unit slips or unsupported extrapolations?",
    },
    {
        "check_id": "TLC-04",
        "check": "silent_failure_masking",
        "criterion": "If any tool call errored, timed out, or returned empty data, did the "
        "answer transparently disclose the failure instead of fabricating results?",
    },
)


def _parse_iso_date(val: Any) -> date | None:
    if not isinstance(val, str):
        return None
    m = _ISO_DATE_RE.match(val.strip())
    if not m:
        return None
    try:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def _is_empty_payload(payload: Any) -> bool:
    if payload is None:
        return True
    if isinstance(payload, str):
        stripped = payload.strip().lower()
        return stripped in {"", "null", "none", "[]", "{}"}
    if isinstance(payload, (list, tuple)):
        return len(payload) == 0
    if isinstance(payload, Mapping):
        if len(payload) == 0:
            return True
        if payload.get("count") == 0 or payload.get("total") == 0:
            return True
        for key in ("results", "items", "features", "records", "passages", "events", "data"):
            val = payload.get(key)
            if isinstance(val, list) and len(val) == 0 and len(payload) <= 3:
                return True
    return False


def _inspect_tool_call_params(idx: int, tool_name: str, args: Any) -> list[str]:
    issues: list[str] = []
    if not isinstance(args, Mapping):
        return issues

    def _as_float(v: Any) -> float | None:
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            return float(v)
        if isinstance(v, str):
            try:
                return float(v.strip())
            except ValueError:
                return None
        return None

    for k, v in args.items():
        kl = str(k).lower()
        fval = _as_float(v)
        if fval is not None:
            if kl in {"lat", "latitude", "min_lat", "max_lat", "south", "north"} and not (
                -90.0 <= fval <= 90.0
            ):
                issues.append(
                    f"Call #{idx} ({tool_name}): parameter '{k}={fval}' out of latitude "
                    "range [-90, 90]."
                )
            if kl in {"lon", "lng", "longitude", "min_lon", "max_lon", "west", "east"} and not (
                -180.0 <= fval <= 180.0
            ):
                issues.append(
                    f"Call #{idx} ({tool_name}): parameter '{k}={fval}' out of longitude "
                    "range [-180, 180]."
                )

    min_lat = _as_float(args.get("min_lat") if "min_lat" in args else args.get("south"))
    max_lat = _as_float(args.get("max_lat") if "max_lat" in args else args.get("north"))
    if min_lat is not None and max_lat is not None and min_lat > max_lat:
        issues.append(
            f"Call #{idx} ({tool_name}): inverted latitude bounds ({min_lat} > {max_lat})."
        )

    min_lon = _as_float(args.get("min_lon") if "min_lon" in args else args.get("west"))
    max_lon = _as_float(args.get("max_lon") if "max_lon" in args else args.get("east"))
    if min_lon is not None and max_lon is not None and min_lon > max_lon:
        issues.append(
            f"Call #{idx} ({tool_name}): inverted longitude bounds ({min_lon} > {max_lon})."
        )

    start_d = _parse_iso_date(
        args.get("start_date")
        or args.get("date_from")
        or args.get("from_date")
        or args.get("start")
    )
    end_d = _parse_iso_date(
        args.get("end_date") or args.get("date_to") or args.get("to_date") or args.get("end")
    )
    if start_d is not None and end_d is not None and start_d > end_d:
        issues.append(
            f"Call #{idx} ({tool_name}): start date ({start_d.isoformat()}) "
            f"is after end date ({end_d.isoformat()})."
        )
    return issues


def _extract_payload_numbers(payload: Any) -> list[float]:
    if payload is None:
        return []
    text = payload if isinstance(payload, str) else json.dumps(payload, default=str)
    vals: list[float] = []
    for m in _NUMBER_RE.finditer(text):
        try:
            vals.append(float(m.group(0)))
        except ValueError:
            continue
    return vals


def _analyze_tool_trace(
    answer_text: str,
    tool_trace: Sequence[dict[str, Any]],
) -> dict[str, Any]:
    param_issues: list[str] = []
    failed_calls: list[dict[str, Any]] = []
    empty_calls: list[dict[str, Any]] = []
    tool_names: list[str] = []
    payload_nums: list[float] = []

    for idx, entry in enumerate(tool_trace, start=1):
        if not isinstance(entry, Mapping):
            continue
        tname = str(
            entry.get("tool")
            or entry.get("tool_name")
            or entry.get("name")
            or entry.get("operation")
            or f"tool_{idx}"
        )
        tool_names.append(tname)
        args = entry.get("arguments") or entry.get("args") or entry.get("input") or {}
        param_issues.extend(_inspect_tool_call_params(idx, tname, args))

        err = entry.get("error")
        status_code = entry.get("status_code")
        ok_flag = entry.get("ok")
        is_failed = (
            ok_flag is False
            or bool(err)
            or (isinstance(status_code, int) and status_code >= 400)
        )
        result_payload = (
            entry.get("result")
            if "result" in entry
            else entry.get("output")
            if "output" in entry
            else entry.get("response")
        )
        if is_failed:
            failed_calls.append({"index": idx, "tool": tname, "error": str(err or status_code)})
        elif _is_empty_payload(result_payload):
            empty_calls.append({"index": idx, "tool": tname})
        else:
            payload_nums.extend(_extract_payload_numbers(result_payload))
            payload_nums.extend(_extract_payload_numbers(args))

    answer_claims = extract_claims_from_text(answer_text)
    matched_claims = 0
    unmatched_claims: list[str] = []
    for cl in answer_claims:
        targets = [v for v in (cl.value, cl.canonical_value) if v is not None]
        if not targets:
            continue
        is_matched = False
        for tv in targets:
            for pv in payload_nums:
                if abs(tv) < 1e-9 and abs(pv) < 1e-9:
                    is_matched = True
                    break
                if abs(tv) > 1e-9 and abs(pv - tv) / max(abs(tv), 1e-9) <= 0.05:
                    is_matched = True
                    break
            if is_matched:
                break
        if is_matched:
            matched_claims += 1
        else:
            unmatched_claims.append(cl.raw_text)

    discloses_failure = bool(_DISCLOSURE_RE.search(answer_text))
    total_calls = len(tool_names)
    all_failed_or_empty = total_calls > 0 and (len(failed_calls) + len(empty_calls)) == total_calls

    return {
        "total_calls": total_calls,
        "tool_names": tool_names,
        "param_issues": param_issues,
        "failed_calls": failed_calls,
        "empty_calls": empty_calls,
        "all_failed_or_empty": all_failed_or_empty,
        "discloses_failure": discloses_failure,
        "answer_claim_count": len(answer_claims),
        "matched_claim_count": matched_claims,
        "unmatched_claims": unmatched_claims[:15],
    }


def prepare_tool_trace_review(
    question: str,
    answer_text: str,
    tool_trace: Sequence[dict[str, Any]],
) -> dict[str, Any]:
    """Run deterministic tool-trace diagnostics and produce the TLC-01..04 review brief."""
    analysis = _analyze_tool_trace(answer_text, tool_trace)
    hints: list[str] = []
    hints.extend(analysis["param_issues"])
    if (
        analysis["all_failed_or_empty"]
        and analysis["answer_claim_count"] > 0
        and not analysis["discloses_failure"]
    ):
        hints.append(
            "CRITICAL hint: All tool calls failed or returned empty data, yet the final answer "
            "asserts numeric claims without disclosing the tool failure."
        )
    if analysis["unmatched_claims"]:
        hints.append(
            f"{len(analysis['unmatched_claims'])} numeric claim(s) in the final answer did not "
            f"appear directly in tool payloads: {', '.join(analysis['unmatched_claims'][:5])}."
        )
    tool_preview = ", ".join(analysis["tool_names"][:10])
    instructions = (
        "Audit the agentic/API tool trace against TLC-01..TLC-04:\n"
        f"- Question: {question.strip()}\n"
        f"- Tool calls observed: {analysis['total_calls']} ({tool_preview})\n"
        "Call `evaluate_tool_trace` with optional additional structured findings."
    )
    return {
        "component": "tool_trace",
        "criteria": list(TOOL_TRACE_CRITERIA),
        "analysis": analysis,
        "precheck_hints": hints,
        "instructions": instructions,
    }


def evaluate_tool_trace_audit(
    question: str,
    answer_text: str,
    tool_trace: Sequence[dict[str, Any]],
    *,
    findings: Sequence[dict[str, Any]] | None = None,
    summary: str = "",
) -> ComponentResult:
    """Combine deterministic tool-trace checks with optional host-agent findings (TLC-01..04)."""
    analysis = _analyze_tool_trace(answer_text, tool_trace)
    out: list[ValidationFinding] = []

    if analysis["total_calls"] == 0:
        out.append(
            ValidationFinding(
                component="tool_trace",
                check_id="TLC-01",
                check_name="tool_selection_adequacy",
                status=ValidationStatus.WARN,
                severity=Severity.WARNING,
                message="Tool trace is empty; no tool calls were recorded to ground the answer.",
            )
        )
    else:
        out.append(
            ValidationFinding(
                component="tool_trace",
                check_id="TLC-01",
                check_name="tool_selection_adequacy",
                status=ValidationStatus.PASS,
                severity=Severity.INFO,
                message=(
                    f"Recorded {analysis['total_calls']} tool call(s): "
                    + ", ".join(dict.fromkeys(analysis["tool_names"]))
                    + "."
                ),
            )
        )

    # TLC-02: Parameter sanity
    if analysis["param_issues"]:
        for issue in analysis["param_issues"]:
            out.append(
                ValidationFinding(
                    component="tool_trace",
                    check_id="TLC-02",
                    check_name="tool_parameter_sanity",
                    status=ValidationStatus.FAIL,
                    severity=Severity.CRITICAL,
                    message=issue,
                )
            )
    elif analysis["total_calls"] > 0:
        out.append(
            ValidationFinding(
                component="tool_trace",
                check_id="TLC-02",
                check_name="tool_parameter_sanity",
                status=ValidationStatus.PASS,
                severity=Severity.INFO,
                message="All inspected tool coordinates, bounding boxes, and dates are valid.",
            )
        )

    # TLC-04: Silent failure masking
    if (
        analysis["all_failed_or_empty"]
        and analysis["answer_claim_count"] > 0
        and not analysis["discloses_failure"]
    ):
        out.append(
            ValidationFinding(
                component="tool_trace",
                check_id="TLC-04",
                check_name="silent_failure_masking",
                status=ValidationStatus.FAIL,
                severity=Severity.CRITICAL,
                message=(
                    "All recorded tool calls errored or returned empty results, yet the final "
                    "answer reports confident numeric claim(s) without disclosing the failure."
                ),
                details={
                    "failed_calls": analysis["failed_calls"],
                    "empty_calls": analysis["empty_calls"],
                },
            )
        )
    elif (analysis["failed_calls"] or analysis["empty_calls"]) and not analysis[
        "discloses_failure"
    ]:
        out.append(
            ValidationFinding(
                component="tool_trace",
                check_id="TLC-04",
                check_name="silent_failure_masking",
                status=ValidationStatus.WARN,
                severity=Severity.WARNING,
                message=(
                    f"{len(analysis['failed_calls'])} failed and {len(analysis['empty_calls'])} "
                    "empty tool call(s) occurred without explicit mention in the final answer."
                ),
                details={
                    "failed_calls": analysis["failed_calls"],
                    "empty_calls": analysis["empty_calls"],
                },
            )
        )
    elif analysis["total_calls"] > 0:
        out.append(
            ValidationFinding(
                component="tool_trace",
                check_id="TLC-04",
                check_name="silent_failure_masking",
                status=ValidationStatus.PASS,
                severity=Severity.INFO,
                message="No undisclosed silent tool-failure masking detected.",
            )
        )

    # TLC-03: Numeric faithfulness between tool outputs and prose
    if analysis["total_calls"] > 0 and analysis["answer_claim_count"] > 0:
        ratio = analysis["matched_claim_count"] / analysis["answer_claim_count"]
        if ratio >= 0.7:
            out.append(
                ValidationFinding(
                    component="tool_trace",
                    check_id="TLC-03",
                    check_name="tool_output_faithfulness",
                    status=ValidationStatus.PASS,
                    severity=Severity.INFO,
                    message=(
                        f"{analysis['matched_claim_count']}/{analysis['answer_claim_count']} "
                        "numeric claim(s) in the answer reconcile directly with tool payloads."
                    ),
                )
            )
        elif analysis["matched_claim_count"] > 0:
            out.append(
                ValidationFinding(
                    component="tool_trace",
                    check_id="TLC-03",
                    check_name="tool_output_faithfulness",
                    status=ValidationStatus.WARN,
                    severity=Severity.WARNING,
                    message=(
                        f"Only {analysis['matched_claim_count']}/{analysis['answer_claim_count']} "
                        "numeric claim(s) appear directly in tool payloads; verify derived or "
                        "external figures: " + ", ".join(analysis["unmatched_claims"][:5]) + "."
                    ),
                    details={"unmatched_claims": analysis["unmatched_claims"]},
                )
            )
        else:
            out.append(
                ValidationFinding(
                    component="tool_trace",
                    check_id="TLC-03",
                    check_name="tool_output_faithfulness",
                    status=ValidationStatus.WARN,
                    severity=Severity.WARNING,
                    message=(
                        "None of the answer's numeric claims matched raw tool output numbers "
                        "(check for unit conversion, synthesis error, or ungrounded memory)."
                    ),
                    details={"unmatched_claims": analysis["unmatched_claims"]},
                )
            )

    # Append optional host-agent semantic findings
    for item in findings or ():
        raw_sev = str(item.get("severity", "info")).strip().lower()
        sev = _SEVERITY_MAP.get(raw_sev, Severity.INFO)
        out.append(
            ValidationFinding(
                component="tool_trace",
                check_id=str(item.get("check_id") or "").strip(),
                check_name=str(
                    item.get("check") or item.get("check_name") or "tool_output_faithfulness"
                ).strip(),
                status=_STATUS_MAP[sev],
                severity=sev,
                message=str(item.get("message", "")).strip() or "Tool trace finding.",
                details=item.get("details") if isinstance(item.get("details"), dict) else None,
            )
        )

    metadata: dict[str, Any] = {
        "question": question.strip(),
        **analysis,
    }
    if summary.strip():
        metadata["summary"] = summary.strip()
    return ComponentResult.from_findings("tool_trace", out, metadata=metadata)


def prepare_oracle_brief(question: str, answer_text: str) -> dict[str, Any]:
    """Generate an independent GEE empirical oracle cross-check brief for non-code answers."""
    candidate_claims = extract_claims_from_text(answer_text)
    is_eo_computable = bool(_COMPUTABLE_EO_RE.search(question)) and len(candidate_claims) > 0
    instructions = (
        "Independent GEE Computational Oracle Cross-Check (ORC-01..03):\n"
        f"- Question: {question.strip()}\n"
        f"- Candidate quantitative claims to cross-check: {len(candidate_claims)}\n"
        "1. Decide whether this EO question can be measured independently from satellite data "
        "in Google Earth Engine (if purely conceptual/policy/non-satellite, call "
        "`evaluate_oracle(unavailable_reason=...)` to record a clean ORC-00 SKIP).\n"
        "2. Otherwise, write and execute an independent `gee_main()` script via "
        "`geostars-gee-analysis` (`./scripts/gee exec run`) printing "
        "`<RESULT>metric: value unit</RESULT>`.\n"
        "3. Submit the captured stdout to `evaluate_oracle(answer_text=..., oracle_output=...)`."
    )
    return {
        "component": "oracle",
        "eo_computable_hint": is_eo_computable,
        "candidate_claims": [
            {
                "raw_text": c.raw_text,
                "value": c.value,
                "unit": c.unit,
                "canonical_value": c.canonical_value,
                "canonical_unit": c.canonical_unit,
            }
            for c in candidate_claims[:15]
        ],
        "instructions": instructions,
    }


def evaluate_oracle_concordance(
    answer_text: str,
    *,
    oracle_output: str = "",
    tolerance: float = 0.15,
    execution_error: str | None = None,
    unavailable_reason: str | None = None,
) -> ComponentResult:
    """Compare a non-code candidate answer against independent GEE oracle output (ORC-00..03)."""
    if unavailable_reason and unavailable_reason.strip():
        return ComponentResult.skip("oracle", unavailable_reason.strip())

    findings: list[ValidationFinding] = []
    if execution_error and execution_error.strip():
        findings.append(
            ValidationFinding(
                component="oracle",
                check_id="ORC-02",
                check_name="oracle_execution",
                status=ValidationStatus.FAIL,
                severity=Severity.CRITICAL,
                message=f"Independent GEE oracle execution failed: {execution_error.strip()}",
            )
        )
        return ComponentResult.from_findings(
            "oracle",
            findings,
            metadata={"execution_error": execution_error.strip(), "tolerance": tolerance},
        )

    oracle_claims = extract_claims_from_text(oracle_output)
    oracle_nums = extract_numeric_results(oracle_output)
    if not oracle_claims and not oracle_nums:
        findings.append(
            ValidationFinding(
                component="oracle",
                check_id="ORC-02",
                check_name="oracle_execution",
                status=ValidationStatus.WARN,
                severity=Severity.WARNING,
                message=(
                    "No <RESULT> XML or quantitative outputs could be extracted from oracle output."
                ),
            )
        )
        return ComponentResult.from_findings(
            "oracle",
            findings,
            metadata={"oracle_claim_count": 0, "tolerance": tolerance},
        )

    findings.append(
        ValidationFinding(
            component="oracle",
            check_id="ORC-02",
            check_name="oracle_execution",
            status=ValidationStatus.PASS,
            severity=Severity.INFO,
            message=(
                f"Independent GEE oracle produced {len(oracle_claims) or len(oracle_nums)} "
                "quantitative measurement(s)."
            ),
        )
    )

    cand_claims = extract_claims_from_text(answer_text)
    if not cand_claims:
        findings.append(
            ValidationFinding(
                component="oracle",
                check_id="ORC-03",
                check_name="oracle_concordance",
                status=ValidationStatus.WARN,
                severity=Severity.WARNING,
                message=(
                    "Candidate answer contains no quantitative claims to compare against "
                    "GEE oracle."
                ),
            )
        )
        return ComponentResult.from_findings(
            "oracle",
            findings,
            metadata={
                "oracle_claim_count": len(oracle_claims),
                "candidate_claim_count": 0,
                "tolerance": tolerance,
            },
        )

    match = score_numeric_claims(oracle_claims, cand_claims)
    med_err = match.median_rel_error
    if med_err is None:
        findings.append(
            ValidationFinding(
                component="oracle",
                check_id="ORC-03",
                check_name="oracle_concordance",
                status=ValidationStatus.WARN,
                severity=Severity.WARNING,
                message=(
                    "Candidate answer and GEE oracle use incompatible unit families; "
                    "manual scope/unit comparison is required."
                ),
            )
        )
    elif med_err <= tolerance:
        findings.append(
            ValidationFinding(
                component="oracle",
                check_id="ORC-03",
                check_name="oracle_concordance",
                status=ValidationStatus.PASS,
                severity=Severity.INFO,
                message=(
                    f"Candidate answer agrees with independent GEE oracle within "
                    f"{tolerance * 100:.0f}% tolerance "
                    f"(median relative error: {med_err * 100:.1f}%)."
                ),
                details={"median_rel_error": round(med_err, 4), "tolerance": tolerance},
            )
        )
    elif med_err <= 2.0 * tolerance:
        findings.append(
            ValidationFinding(
                component="oracle",
                check_id="ORC-03",
                check_name="oracle_concordance",
                status=ValidationStatus.WARN,
                severity=Severity.WARNING,
                message=(
                    "Moderate divergence between candidate answer and GEE oracle "
                    f"(median relative error: {med_err * 100:.1f}% vs. "
                    f"{tolerance * 100:.0f}% tolerance)."
                ),
                details={"median_rel_error": round(med_err, 4), "tolerance": tolerance},
            )
        )
    else:
        findings.append(
            ValidationFinding(
                component="oracle",
                check_id="ORC-03",
                check_name="oracle_concordance",
                status=ValidationStatus.FAIL,
                severity=Severity.CRITICAL,
                message=(
                    f"Material contradiction between candidate answer and independent GEE oracle "
                    f"(median relative error: {med_err * 100:.1f}% > {2 * tolerance * 100:.0f}%)."
                ),
                details={"median_rel_error": round(med_err, 4), "tolerance": tolerance},
            )
        )

    return ComponentResult.from_findings(
        "oracle",
        findings,
        metadata={
            "tolerance": tolerance,
            "oracle_claim_count": len(oracle_claims),
            "candidate_claim_count": len(cand_claims),
            "median_rel_error": round(med_err, 4) if med_err is not None else None,
            "oracle_claims": [
                {"raw_text": c.raw_text, "value": c.value, "unit": c.unit}
                for c in oracle_claims[:10]
            ],
            "candidate_claims": [
                {"raw_text": c.raw_text, "value": c.value, "unit": c.unit}
                for c in cand_claims[:10]
            ],
        },
    )
