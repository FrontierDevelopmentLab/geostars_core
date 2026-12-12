"""Deterministic spectral formula, unit conversion, and safe arithmetic checks (Step 4 + Step 8)."""

from __future__ import annotations

import ast
import math
import operator
import re
from collections.abc import Callable
from typing import Any

from geostars_core.validation import (
    ComponentResult,
    Severity,
    ValidationFinding,
    ValidationStatus,
    parse_validation_mermaid,
)

SPECTRAL_INDICES: dict[str, dict[str, Any]] = {
    "NDVI": {
        "formula": "(NIR - RED) / (NIR + RED)",
        "bands": {"NIR": "B8", "RED": "B4"},
        "band_aliases": {
            "NIR": ("B8", "B8A", "SR_B5", "B5", "NIR", "sur_refl_b02"),
            "RED": ("B4", "SR_B4", "RED", "sur_refl_b01"),
        },
    },
    "NDWI": {
        "formula": "(GREEN - NIR) / (GREEN + NIR)",
        "bands": {"GREEN": "B3", "NIR": "B8"},
        "band_aliases": {
            "GREEN": ("B3", "SR_B3", "GREEN"),
            "NIR": ("B8", "B8A", "SR_B5", "B5", "NIR"),
        },
    },
    "EVI": {
        "formula": "2.5 * (NIR - RED) / (NIR + 6*RED - 7.5*BLUE + 1)",
        "bands": {"NIR": "B8", "RED": "B4", "BLUE": "B2"},
        "band_aliases": {
            "NIR": ("B8", "B8A", "SR_B5", "B5", "NIR"),
            "RED": ("B4", "SR_B4", "RED"),
            "BLUE": ("B2", "SR_B2", "BLUE"),
        },
    },
    "NBR": {
        "formula": "(NIR - SWIR2) / (NIR + SWIR2)",
        "bands": {"NIR": "B8", "SWIR2": "B12"},
        "band_aliases": {
            "NIR": ("B8", "B8A", "SR_B5", "B5", "NIR"),
            "SWIR2": ("B12", "SR_B7", "B7", "SWIR2"),
        },
    },
    "NDBI": {
        "formula": "(SWIR1 - NIR) / (SWIR1 + NIR)",
        "bands": {"SWIR1": "B11", "NIR": "B8"},
        "band_aliases": {
            "SWIR1": ("B11", "SR_B6", "B6", "SWIR1"),
            "NIR": ("B8", "B8A", "SR_B5", "B5", "NIR"),
        },
    },
    "SAVI": {
        "formula": "1.5 * (NIR - RED) / (NIR + RED + 0.5)",
        "bands": {"NIR": "B8", "RED": "B4"},
        "band_aliases": {
            "NIR": ("B8", "B8A", "SR_B5", "B5", "NIR"),
            "RED": ("B4", "SR_B4", "RED"),
        },
    },
}

UNIT_CONVERSIONS: dict[str, dict[str, Any]] = {
    "kelvin_to_celsius": {
        "pattern": r"273\.15",
        "unit_hint": re.compile(r"°C|celsius", re.IGNORECASE),
        "description": "Kelvin to Celsius: subtract 273.15",
    },
    "m2_to_km2": {
        "pattern": r"1e-6|1E-6|0\.000001|1_000_000|1000000|multiply.*pixelArea|pixelArea.*divide",
        "unit_hint": re.compile(r"km²|km2", re.IGNORECASE),
        "description": "m² to km²: multiply by 1e-6 (or divide by 1e6)",
    },
    "reflectance_scaling": {
        "pattern": r"0\.0001|1e-4|0\.0000275",
        "unit_hint": re.compile(r"reflectance|scale", re.IGNORECASE),
        "description": "Reflectance scaling: multiply by 0.0001 (or Collection 2 scale factor)",
    },
}

_INDEX_NAME_RE = re.compile(r"\b(" + "|".join(SPECTRAL_INDICES) + r")\b", re.IGNORECASE)
_EXPR_RE = re.compile(r"(-?\d+\.?\d*(?:\s*[+\-*/]\s*-?\d+\.?\d*)+)\s*=\s*(-?\d+\.?\d*)")
_OUTLIER_HINTS: tuple[str, ...] = ("outlier", "skew", "extreme", "anomal")

_BIN_OPS: dict[type[ast.operator], Callable[[float, float], float]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}
_UNARY_OPS: dict[type[ast.unaryop], Callable[[float], float]] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def safe_eval_arithmetic(expr: str) -> float | None:
    """Safely evaluate a pure numeric arithmetic expression using Python AST (never ``eval``)."""
    try:
        tree = ast.parse(expr.strip(), mode="eval")
        value = _eval_ast_node(tree.body)
        return value if math.isfinite(value) else None
    except Exception:
        return None


def _eval_ast_node(node: ast.AST) -> float:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        if isinstance(node.value, bool):
            raise ValueError("Boolean literals are not arithmetic values.")
        return float(node.value)
    if isinstance(node, ast.UnaryOp):
        unary_fn = _UNARY_OPS.get(type(node.op))
        if unary_fn is None:
            raise ValueError(f"Unsupported unary operator: {type(node.op).__name__}")
        return unary_fn(_eval_ast_node(node.operand))
    if isinstance(node, ast.BinOp):
        bin_fn = _BIN_OPS.get(type(node.op))
        if bin_fn is None:
            raise ValueError(f"Unsupported binary operator: {type(node.op).__name__}")
        right = _eval_ast_node(node.right)
        if isinstance(node.op, ast.Div) and right == 0:
            raise ZeroDivisionError("Division by zero.")
        return bin_fn(_eval_ast_node(node.left), right)
    raise ValueError(f"Unsupported expression node: {type(node).__name__}")


def check_formulas_and_maths(
    question: str,
    graph_raw: str = "",
    *,
    code: str | None = None,
    response_text: str | None = None,
    check_arithmetic: bool = True,
) -> ComponentResult:
    """Verify spectral index definitions, band usage, unit conversions, and inline arithmetic."""
    has_pipeline = bool(graph_raw.strip()) or bool(code and code.strip())
    graph = parse_validation_mermaid(graph_raw) if graph_raw.strip() else None
    findings: list[ValidationFinding] = []
    corpus = _build_corpus(
        question,
        graph.raw if graph is not None else "",
        [n.label for n in graph.nodes] if graph is not None else [],
        code,
        response_text,
    )

    detected_indices = _check_indices(corpus, code, findings)
    checked_units = _check_units(question, corpus, findings, has_pipeline=has_pipeline)

    arithmetic_checked = 0
    if check_arithmetic and response_text is not None:
        arithmetic_checked = _check_arithmetic_into(response_text, findings, component="formulas")

    metadata: dict[str, Any] = {
        "detected_indices": detected_indices,
        "checked_unit_conversions": checked_units,
        "arithmetic_expressions_checked": arithmetic_checked,
        "prose_only_mode": not has_pipeline,
    }
    return ComponentResult.from_findings("formulas", findings, metadata=metadata)


def check_response_arithmetic(response_text: str) -> ComponentResult:
    """Standalone Step 8 arithmetic and statistical operation appropriateness check."""
    findings: list[ValidationFinding] = []
    count = _check_arithmetic_into(response_text, findings, component="formulas")
    return ComponentResult.from_findings(
        "formulas",
        findings,
        metadata={"arithmetic_expressions_checked": count},
    )


def get_reference_tables() -> dict[str, Any]:
    """Return serializable reference tables for spectral indices and unit conversions."""
    return {
        "spectral_indices": {
            name: {
                "formula": spec["formula"],
                "default_bands": spec["bands"],
                "accepted_aliases": {k: list(v) for k, v in spec["band_aliases"].items()},
            }
            for name, spec in SPECTRAL_INDICES.items()
        },
        "unit_conversions": {
            name: {
                "pattern": spec["pattern"],
                "description": spec["description"],
            }
            for name, spec in UNIT_CONVERSIONS.items()
        },
    }


def _check_indices(
    corpus: str,
    code: str | None,
    findings: list[ValidationFinding],
) -> list[str]:
    found = sorted({match.upper() for match in _INDEX_NAME_RE.findall(corpus)})
    is_landsat = "landsat" in corpus.lower() or "lc08" in corpus.lower() or "lc09" in corpus.lower()

    for upper in found:
        spec = SPECTRAL_INDICES[upper]
        findings.append(
            ValidationFinding(
                component="formulas",
                check_id="FRM-01",
                check_name="index_known",
                status=ValidationStatus.PASS,
                severity=Severity.INFO,
                message=f"Spectral index {upper} matches reference table ({spec['formula']}).",
                details={"formula": spec["formula"], "bands": spec["bands"]},
            )
        )
        if code:
            _check_formula_bands(upper, code, is_landsat=is_landsat, findings=findings)

    if not found:
        findings.append(
            ValidationFinding(
                component="formulas",
                check_id="FRM-01",
                check_name="no_indices",
                status=ValidationStatus.PASS,
                severity=Severity.INFO,
                message="No standard spectral indices detected.",
            )
        )
    return found


def _check_formula_bands(
    index_name: str,
    code: str,
    *,
    is_landsat: bool,
    findings: list[ValidationFinding],
) -> None:
    spec = SPECTRAL_INDICES[index_name]
    default_bands: dict[str, str] = spec["bands"]
    aliases: dict[str, tuple[str, ...]] = spec["band_aliases"]

    missing: list[str] = []
    for role, default_band in default_bands.items():
        candidates = aliases[role] if is_landsat else (default_band, role)
        if not any(re.search(rf"\b{re.escape(cand)}\b", code) for cand in candidates):
            missing.append(default_band if not is_landsat else f"{role} ({'/'.join(candidates)})")

    if missing:
        findings.append(
            ValidationFinding(
                component="formulas",
                check_id="FRM-03",
                check_name="formula_bands",
                status=ValidationStatus.WARN,
                severity=Severity.WARNING,
                message=f"{index_name}: expected bands {missing} not found in code.",
                details={"index": index_name, "expected": default_bands, "missing": missing},
            )
        )


def _check_units(
    question: str,
    corpus: str,
    findings: list[ValidationFinding],
    *,
    has_pipeline: bool = True,
) -> list[str]:
    checked: list[str] = []
    for key, conv in UNIT_CONVERSIONS.items():
        hint_re: re.Pattern[str] = conv["unit_hint"]
        if not hint_re.search(question):
            continue
        checked.append(key)
        pattern: str = conv["pattern"]
        if re.search(pattern, corpus):
            findings.append(
                ValidationFinding(
                    component="formulas",
                    check_id="FRM-04",
                    check_name="unit_conversion",
                    status=ValidationStatus.PASS,
                    severity=Severity.INFO,
                    message=f"Unit conversion '{key}' detected.",
                    details={"conversion": key, "description": conv["description"]},
                )
            )
        elif has_pipeline:
            findings.append(
                ValidationFinding(
                    component="formulas",
                    check_id="FRM-04",
                    check_name="unit_conversion",
                    status=ValidationStatus.WARN,
                    severity=Severity.WARNING,
                    message=(
                        f"Question requires '{conv['description']}' but conversion pattern "
                        "was not found."
                    ),
                    details={"conversion": key, "description": conv["description"]},
                )
            )
    return checked


def _check_arithmetic_into(
    response_text: str,
    findings: list[ValidationFinding],
    *,
    component: str,
) -> int:
    if not response_text.strip():
        findings.append(
            ValidationFinding(
                component=component,
                check_id="MTH-01",
                check_name="calculation_replication",
                status=ValidationStatus.PASS,
                severity=Severity.INFO,
                message="No response text to check for arithmetic.",
            )
        )
        return 0

    matches = _EXPR_RE.findall(response_text)
    mismatches = 0
    for expr, stated in matches:
        computed = safe_eval_arithmetic(expr)
        stated_val = float(stated)
        if computed is not None and abs(computed - stated_val) > 1e-6:
            mismatches += 1
            findings.append(
                ValidationFinding(
                    component=component,
                    check_id="MTH-01",
                    check_name="calculation_replication",
                    status=ValidationStatus.FAIL,
                    severity=Severity.CRITICAL,
                    message=(
                        f"Arithmetic mismatch: {expr.strip()} = {computed:g}, "
                        f"but response states {stated}."
                    ),
                    details={
                        "expression": expr.strip(),
                        "computed": computed,
                        "stated": stated_val,
                    },
                )
            )

    lower_resp = response_text.lower()
    if "mean" in lower_resp and any(hint in lower_resp for hint in _OUTLIER_HINTS):
        findings.append(
            ValidationFinding(
                component=component,
                check_id="MTH-02",
                check_name="operation_appropriateness",
                status=ValidationStatus.WARN,
                severity=Severity.WARNING,
                message=(
                    "Response uses 'mean' in the context of outlier/skewed/extreme data; "
                    "consider using 'median' instead."
                ),
            )
        )

    if not matches:
        findings.append(
            ValidationFinding(
                component=component,
                check_id="MTH-01",
                check_name="calculation_replication",
                status=ValidationStatus.PASS,
                severity=Severity.INFO,
                message="No inline arithmetic expressions found in response.",
            )
        )
    elif mismatches == 0:
        findings.append(
            ValidationFinding(
                component=component,
                check_id="MTH-01",
                check_name="calculation_replication",
                status=ValidationStatus.PASS,
                severity=Severity.INFO,
                message=f"All {len(matches)} inline arithmetic expression(s) verified.",
            )
        )
    return len(matches)


def _build_corpus(
    question: str,
    graph_raw: str,
    node_labels: list[str],
    code: str | None,
    response_text: str | None = None,
) -> str:
    parts = [question, graph_raw, *node_labels]
    if code:
        parts.append(code)
    if response_text:
        parts.append(response_text)
    return "\n".join(parts)
