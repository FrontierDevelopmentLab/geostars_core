"""Graph perturbation generation and statistical sensitivity evaluation (Validation Step 7)."""

from __future__ import annotations

import math
import re
import statistics
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from geostars_core.validation import (
    ComponentResult,
    Severity,
    ValidationFinding,
    ValidationStatus,
    extract_numeric_results,
    parse_validation_mermaid,
    relative_within_tolerance,
)

PERTURBATION_AXES: tuple[dict[str, Any], ...] = (
    {
        "axis": "temporal_shift",
        "description": "Shift date ranges in the DAG by +/- N years",
        "params": ["temporal_shift_years"],
    },
    {
        "axis": "spatial_shift",
        "description": "Shift bounding-box / coordinate literals by +/- N degrees",
        "params": ["spatial_shift_degrees"],
    },
    {
        "axis": "threshold_variation",
        "description": "Vary numeric threshold predicates by +/- N%",
        "params": ["threshold_variation_pct"],
    },
    {
        "axis": "dataset_substitution",
        "description": "Substitute dataset IDs with alternative equivalent EO datasets",
        "params": ["alt_datasets"],
    },
)

_DATE_RE = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
_COORD_RE = re.compile(r"(?<![A-Za-z0-9_])(-?\d+\.\d+)\b")
_THRESHOLD_RE = re.compile(r"([><=]=?\s*)(-?\d+(?:\.\d+)?)")


@dataclass(frozen=True)
class PerturbationStats:
    """Summary statistics computed across baseline + perturbed values."""

    mean: float
    variance: float
    cv: float


def compute_perturbation_stats(values: Sequence[float]) -> PerturbationStats:
    """Compute mean, sample variance, and coefficient of variation."""
    finite = [float(v) for v in values if math.isfinite(v)]
    if len(finite) < 2:
        mean = finite[0] if finite else 0.0
        return PerturbationStats(mean=mean, variance=0.0, cv=0.0)
    mean = statistics.mean(finite)
    var = statistics.variance(finite)
    cv = (math.sqrt(var) / abs(mean)) if mean != 0 else 0.0
    return PerturbationStats(mean=mean, variance=var, cv=cv)


def apply_graph_perturbation(
    graph_raw: str,
    axis: str,
    *,
    temporal_shift_years: int = 1,
    spatial_shift_degrees: float = 0.1,
    threshold_variation_pct: float = 10.0,
    alt_datasets: Mapping[str, str] | None = None,
) -> str | None:
    """Return a perturbed Mermaid graph string for ``axis``, or ``None`` if inapplicable."""
    graph = parse_validation_mermaid(graph_raw)
    raw = graph.raw
    if not raw:
        return None

    if axis == "temporal_shift":
        if not _DATE_RE.search(raw):
            return None

        def _shift_date(match: re.Match[str]) -> str:
            year = int(match.group(1)) + temporal_shift_years
            return f"{year:04d}-{match.group(2)}-{match.group(3)}"

        perturbed = _DATE_RE.sub(_shift_date, raw)
        return perturbed if perturbed != raw else None

    if axis == "spatial_shift":
        if not _COORD_RE.search(raw):
            return None

        def _shift_coord(match: re.Match[str]) -> str:
            val = float(match.group(1)) + spatial_shift_degrees
            return f"{val:.4f}"

        perturbed = _COORD_RE.sub(_shift_coord, raw)
        return perturbed if perturbed != raw else None

    if axis == "threshold_variation":
        if not _THRESHOLD_RE.search(raw):
            return None
        factor = 1.0 + (threshold_variation_pct / 100.0)

        def _vary_threshold(match: re.Match[str]) -> str:
            val = float(match.group(2)) * factor
            return f"{match.group(1)}{val:.4f}"

        perturbed = _THRESHOLD_RE.sub(_vary_threshold, raw)
        return perturbed if perturbed != raw else None

    if axis == "dataset_substitution":
        if not alt_datasets:
            return None
        perturbed = raw
        for original_ds, replacement_ds in alt_datasets.items():
            if original_ds and original_ds in perturbed:
                perturbed = perturbed.replace(original_ds, replacement_ds)
        return perturbed if perturbed != raw else None

    return None


def generate_graph_perturbations(
    graph_raw: str,
    *,
    axes: Sequence[str] | None = None,
    temporal_shift_years: int = 1,
    spatial_shift_degrees: float = 0.1,
    threshold_variation_pct: float = 10.0,
    alt_datasets: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Generate perturbed Mermaid graphs for all requested (or default 4) sensitivity axes."""
    requested = list(axes) if axes else [str(item["axis"]) for item in PERTURBATION_AXES]
    axis_descriptions = {str(item["axis"]): str(item["description"]) for item in PERTURBATION_AXES}

    entries: list[dict[str, Any]] = []
    applicable_axes: list[str] = []
    for axis in requested:
        perturbed = apply_graph_perturbation(
            graph_raw,
            axis,
            temporal_shift_years=temporal_shift_years,
            spatial_shift_degrees=spatial_shift_degrees,
            threshold_variation_pct=threshold_variation_pct,
            alt_datasets=alt_datasets,
        )
        applicable = perturbed is not None
        if applicable:
            applicable_axes.append(axis)
        entries.append(
            {
                "axis": axis,
                "description": axis_descriptions.get(axis, axis),
                "applicable": applicable,
                "perturbed_graph": perturbed,
            }
        )

    return {
        "component": "sensitivity",
        "applicable_axes": applicable_axes,
        "perturbations": entries,
        "next_call": (
            "Execute each applicable perturbed_graph (e.g., via geostars-gee-analysis) if runnable "
            "code is available, then call evaluate_sensitivity(baseline_value=..., "
            "axis_results=...)."
        ),
    }


def evaluate_sensitivity_results(
    *,
    baseline_value: float | None = None,
    baseline_output: str | None = None,
    axis_results: Mapping[str, Any] | None = None,
    tolerance: float = 0.15,
    unavailable_reason: str | None = None,
) -> ComponentResult:
    """Evaluate perturbation runs against baseline using bounds, variance (CV), and convergence."""
    if unavailable_reason:
        return ComponentResult.skip("sensitivity", unavailable_reason)

    findings: list[ValidationFinding] = []
    metadata: dict[str, Any] = {
        "tolerance": tolerance,
        "perturbation_results": {},
    }

    resolved_baseline = _resolve_baseline(baseline_value, baseline_output)
    if resolved_baseline is None:
        findings.append(
            ValidationFinding(
                component="sensitivity",
                check_id="SEN-01",
                check_name="baseline",
                status=ValidationStatus.SKIP,
                severity=Severity.INFO,
                message="No baseline value available; sensitivity analysis skipped.",
            )
        )
        return ComponentResult(
            component="sensitivity",
            status=ValidationStatus.SKIP,
            findings=findings,
            metadata=metadata,
        )

    metadata["baseline_value"] = resolved_baseline
    findings.append(
        ValidationFinding(
            component="sensitivity",
            check_id="SEN-01",
            check_name="baseline",
            status=ValidationStatus.PASS,
            severity=Severity.INFO,
            message=f"Baseline value: {resolved_baseline}",
            details={"baseline": resolved_baseline},
        )
    )

    raw_axes = dict(axis_results or {})
    ordered_axes = [str(item["axis"]) for item in PERTURBATION_AXES]
    for extra_axis in raw_axes:
        if extra_axis not in ordered_axes:
            ordered_axes.append(extra_axis)

    any_evaluated = False
    for axis in ordered_axes:
        raw_val = raw_axes.get(axis)
        perturbed_vals = _parse_axis_values(raw_val)
        if not perturbed_vals:
            reason = (
                f"Perturbation axis '{axis}' is not applicable or produced no numeric output."
                if axis in raw_axes
                else f"Perturbation axis '{axis}' was not evaluated."
            )
            findings.append(
                ValidationFinding(
                    component="sensitivity",
                    check_name=f"{axis}_perturbation",
                    status=ValidationStatus.SKIP,
                    severity=Severity.INFO,
                    message=reason,
                )
            )
            metadata["perturbation_results"][axis] = None
            continue

        any_evaluated = True
        all_values = [resolved_baseline, *perturbed_vals]
        stats = compute_perturbation_stats(all_values)

        worst_perturbed = max(
            perturbed_vals,
            key=lambda v: _relative_delta(v, resolved_baseline),
        )
        rel_delta = _relative_delta(worst_perturbed, resolved_baseline)
        within_tol = relative_within_tolerance(worst_perturbed, resolved_baseline, tolerance)
        far_outside = rel_delta > (2.0 * tolerance)

        metadata["perturbation_results"][axis] = {
            "baseline": resolved_baseline,
            "perturbations": [{"param": axis, "value": v} for v in perturbed_vals],
            "worst_value": worst_perturbed,
            "relative_delta": rel_delta,
            "within_tolerance": within_tol,
            "mean": stats.mean,
            "variance": stats.variance,
            "cv": stats.cv,
        }

        _emit_bounds_check(
            axis,
            within_tol=within_tol,
            far_outside=far_outside,
            baseline=resolved_baseline,
            perturbed=worst_perturbed,
            rel_delta=rel_delta,
            tolerance=tolerance,
            findings=findings,
        )
        _emit_variance_check(axis, stats, tolerance=tolerance, findings=findings)
        _emit_convergence_check(axis, stats, tolerance=tolerance, findings=findings)

    if not any_evaluated:
        findings.append(
            ValidationFinding(
                component="sensitivity",
                check_id="SEN-09",
                check_name="no_results",
                status=ValidationStatus.SKIP,
                severity=Severity.INFO,
                message="No perturbation axes produced results; sensitivity analysis skipped.",
            )
        )
        return ComponentResult(
            component="sensitivity",
            status=ValidationStatus.SKIP,
            findings=findings,
            metadata=metadata,
        )

    return ComponentResult.from_findings("sensitivity", findings, metadata=metadata)


def _resolve_baseline(
    baseline_value: float | None,
    baseline_output: str | None,
) -> float | None:
    if baseline_value is not None and math.isfinite(float(baseline_value)):
        return float(baseline_value)
    if baseline_output:
        extracted = extract_numeric_results(baseline_output)
        if extracted:
            return extracted[0].value
    return None


def _parse_axis_values(raw_val: Any) -> list[float]:
    if raw_val is None or isinstance(raw_val, bool):
        return []
    if isinstance(raw_val, (int, float)):
        fval = float(raw_val)
        return [fval] if math.isfinite(fval) else []
    if isinstance(raw_val, str):
        return [item.value for item in extract_numeric_results(raw_val)]
    if isinstance(raw_val, dict):
        if "value" in raw_val:
            return _parse_axis_values(raw_val["value"])
        if "output" in raw_val:
            return _parse_axis_values(raw_val["output"])
        return []
    if isinstance(raw_val, list):
        out: list[float] = []
        for entry in raw_val:
            out.extend(_parse_axis_values(entry))
        return out
    return []


def _relative_delta(perturbed: float, baseline: float) -> float:
    if baseline == 0:
        return abs(perturbed)
    return abs(perturbed - baseline) / abs(baseline)


def _emit_bounds_check(
    axis: str,
    *,
    within_tol: bool,
    far_outside: bool,
    baseline: float,
    perturbed: float,
    rel_delta: float,
    tolerance: float,
    findings: list[ValidationFinding],
) -> None:
    details = {
        "axis": axis,
        "baseline": baseline,
        "perturbed": perturbed,
        "relative_delta": rel_delta,
        "tolerance": tolerance,
    }
    if far_outside:
        findings.append(
            ValidationFinding(
                component="sensitivity",
                check_id="SEN-06",
                check_name="bounds_check",
                status=ValidationStatus.FAIL,
                severity=Severity.CRITICAL,
                message=(
                    f"Axis '{axis}': perturbed value {perturbed} is far outside tolerance "
                    f"band (>{2 * tolerance:.0%}) from baseline {baseline}."
                ),
                details=details,
            )
        )
    elif not within_tol:
        findings.append(
            ValidationFinding(
                component="sensitivity",
                check_id="SEN-06",
                check_name="bounds_check",
                status=ValidationStatus.WARN,
                severity=Severity.WARNING,
                message=(
                    f"Axis '{axis}': perturbed value {perturbed} is outside tolerance "
                    f"band ({tolerance:.0%}) from baseline {baseline}."
                ),
                details=details,
            )
        )
    else:
        findings.append(
            ValidationFinding(
                component="sensitivity",
                check_id="SEN-06",
                check_name="bounds_check",
                status=ValidationStatus.PASS,
                severity=Severity.INFO,
                message=(
                    f"Axis '{axis}': perturbed value {perturbed} is within tolerance "
                    f"({tolerance:.0%}) of baseline {baseline}."
                ),
                details=details,
            )
        )


def _emit_variance_check(
    axis: str,
    stats: PerturbationStats,
    *,
    tolerance: float,
    findings: list[ValidationFinding],
) -> None:
    details = {"axis": axis, "cv": stats.cv, "variance": stats.variance}
    if stats.cv > tolerance:
        findings.append(
            ValidationFinding(
                component="sensitivity",
                check_id="SEN-07",
                check_name="variance_check",
                status=ValidationStatus.WARN,
                severity=Severity.WARNING,
                message=f"Axis '{axis}': CV {stats.cv:.4f} exceeds tolerance {tolerance:.0%}.",
                details=details,
            )
        )
    else:
        findings.append(
            ValidationFinding(
                component="sensitivity",
                check_id="SEN-07",
                check_name="variance_check",
                status=ValidationStatus.PASS,
                severity=Severity.INFO,
                message=f"Axis '{axis}': CV {stats.cv:.4f} is within tolerance {tolerance:.0%}.",
                details=details,
            )
        )


def _emit_convergence_check(
    axis: str,
    stats: PerturbationStats,
    *,
    tolerance: float,
    findings: list[ValidationFinding],
) -> None:
    details = {"axis": axis, "cv": stats.cv, "mean": stats.mean}
    if stats.cv < (tolerance / 2.0):
        message = (
            f"Axis '{axis}': values cluster tightly (CV={stats.cv:.4f} < {tolerance / 2:.4f})."
        )
    else:
        message = f"Axis '{axis}': moderate spread (CV={stats.cv:.4f})."
    findings.append(
        ValidationFinding(
            component="sensitivity",
            check_id="SEN-08",
            check_name="convergence_check",
            status=ValidationStatus.PASS,
            severity=Severity.INFO,
            message=message,
            details=details,
        )
    )
