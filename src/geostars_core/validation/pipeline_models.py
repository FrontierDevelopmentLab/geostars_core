"""Shared Pydantic models for the 8-step GeoSTARS EO validation pipeline."""

from __future__ import annotations

import re
from collections.abc import Sequence
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from geostars_core.validation.check_catalog import resolve_check_id
from geostars_core.validation.models import ValidationStatus

VALIDATION_STEP_ORDER: tuple[str, ...] = (
    "integrity",
    "sanity",
    "compatibility",
    "formulas",
    "replication",
    "factuality",
    "sensitivity",
    "litwebreview",
)


class ValidationMode(StrEnum):
    """Supported GeoSTARS validation workflow profiles (code and non-code answers)."""

    GEE_PIPELINE = "gee_pipeline"
    LITERATURE_SYNTHESIS = "literature_synthesis"
    CONCEPTUAL_EO = "conceptual_eo"
    TOOL_TRACE = "tool_trace"


VALIDATION_MODE_LABELS: dict[ValidationMode, str] = {
    ValidationMode.GEE_PIPELINE: "GEE Pipeline (8-Step Code + DAG Audit)",
    ValidationMode.LITERATURE_SYNTHESIS: "Literature & Web Synthesis Audit",
    ValidationMode.CONCEPTUAL_EO: "Conceptual & Scientific EO Audit",
    ValidationMode.TOOL_TRACE: "Agentic / API Tool-Trace Audit",
}

VALIDATION_MODE_STEPS: dict[ValidationMode, tuple[str, ...]] = {
    ValidationMode.GEE_PIPELINE: VALIDATION_STEP_ORDER,
    ValidationMode.LITERATURE_SYNTHESIS: (
        "claims",
        "citations",
        "entailment",
        "formulas",
        "litwebreview",
        "calibration",
    ),
    ValidationMode.CONCEPTUAL_EO: (
        "physics",
        "formulas",
        "compatibility",
        "litwebreview",
        "calibration",
    ),
    ValidationMode.TOOL_TRACE: (
        "tool_trace",
        "claims",
        "formulas",
        "litwebreview",
        "calibration",
    ),
}

ALL_VALIDATION_STEPS: tuple[str, ...] = (
    "integrity",
    "sanity",
    "compatibility",
    "formulas",
    "replication",
    "factuality",
    "sensitivity",
    "litwebreview",
    "claims",
    "citations",
    "entailment",
    "physics",
    "calibration",
    "tool_trace",
    "oracle",
)

_CITATION_HINT_RE = re.compile(
    r"(?:https?://|10\.\d{4,9}/[^\s]+|arXiv:\s*\d{4}\.\d{4,5}|\bet\s+al\.|\(\d{4}\)|\[\d+\])",
    re.IGNORECASE,
)


def resolve_mode_steps(
    mode: ValidationMode | str,
    *,
    has_graph: bool = False,
    include_oracle: bool = False,
) -> tuple[str, ...]:
    """Resolve the ordered validation step list for ``mode`` and optional flags."""
    resolved_mode = ValidationMode(mode) if not isinstance(mode, ValidationMode) else mode
    steps = list(VALIDATION_MODE_STEPS[resolved_mode])
    if resolved_mode == ValidationMode.CONCEPTUAL_EO and has_graph and "integrity" not in steps:
        steps.insert(0, "integrity")
    if (
        include_oracle
        and resolved_mode != ValidationMode.GEE_PIPELINE
        and "oracle" not in steps
    ):
        if "calibration" in steps:
            steps.insert(steps.index("calibration"), "oracle")
        else:
            steps.append("oracle")
    return tuple(steps)


def infer_validation_mode(
    *,
    has_code: bool = False,
    has_graph: bool = False,
    has_tool_trace: bool = False,
    has_sources: bool = False,
    answer_text: str | None = None,
) -> tuple[ValidationMode, str]:
    """Heuristically select the most appropriate ``ValidationMode`` from supplied inputs."""
    if has_code:
        return (
            ValidationMode.GEE_PIPELINE,
            "Executable GEE code provided -> selected full gee_pipeline validation.",
        )
    if has_tool_trace:
        return (
            ValidationMode.TOOL_TRACE,
            "Structured tool/API execution trace provided without GEE code -> selected tool_trace.",
        )
    if has_sources or (answer_text and _CITATION_HINT_RE.search(answer_text)):
        return (
            ValidationMode.LITERATURE_SYNTHESIS,
            "Citations, DOIs, URLs, or source list detected without GEE code -> "
            "selected literature_synthesis.",
        )
    if has_graph:
        return (
            ValidationMode.CONCEPTUAL_EO,
            "Mermaid DAG provided without runnable GEE code -> "
            "selected conceptual_eo (with DAG integrity).",
        )
    return (
        ValidationMode.CONCEPTUAL_EO,
        "Non-code EO prose answer without citations or tool trace -> selected conceptual_eo.",
    )


class Severity(StrEnum):
    """Finding severity level used across GeoSTARS validation components."""

    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class ValidationFinding(BaseModel):
    """Single atomic finding emitted by a GeoSTARS validation component."""

    model_config = ConfigDict(extra="allow")

    component: str = Field(..., min_length=1)
    check_id: str = ""
    check_name: str = Field(..., min_length=1)
    status: ValidationStatus
    severity: Severity
    message: str = ""
    details: dict[str, Any] | None = None

    @model_validator(mode="after")
    def _ensure_check_id(self) -> ValidationFinding:
        resolved = resolve_check_id(
            self.component,
            self.check_name,
            explicit_id=self.check_id or None,
        )
        self.check_id = resolved
        return self

    def to_finding_dict(self) -> dict[str, Any]:
        """Serialize to the canonical finding dictionary format."""
        return {
            "check_id": self.check_id,
            "check_name": self.check_name,
            "status": self.status.value,
            "severity": self.severity.value,
            "message": self.message,
            "details": self.details,
        }


class ComponentResult(BaseModel):
    """Aggregated outcome produced by one of the 8 validation steps."""

    model_config = ConfigDict(extra="allow")

    component: str = Field(..., min_length=1)
    status: ValidationStatus
    findings: list[ValidationFinding] = Field(default_factory=list)
    corrections: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @classmethod
    def from_findings(
        cls,
        component: str,
        findings: Sequence[ValidationFinding],
        metadata: dict[str, Any] | None = None,
        corrections: Sequence[str] = (),
    ) -> ComponentResult:
        """Compute component status from finding severities.

        Precedence: any ``CRITICAL`` finding -> ``FAIL``; else any ``WARNING``
        finding -> ``WARN``; else ``PASS``.
        """
        finding_list = list(findings)
        has_critical = any(
            f.severity == Severity.CRITICAL or f.status == ValidationStatus.FAIL
            for f in finding_list
        )
        has_warning = any(
            f.severity == Severity.WARNING or f.status == ValidationStatus.WARN
            for f in finding_list
        )
        if has_critical:
            status = ValidationStatus.FAIL
        elif has_warning:
            status = ValidationStatus.WARN
        elif finding_list and all(f.status == ValidationStatus.SKIP for f in finding_list):
            status = ValidationStatus.SKIP
        else:
            status = ValidationStatus.PASS

        return cls(
            component=component,
            status=status,
            findings=finding_list,
            corrections=list(corrections),
            metadata=dict(metadata) if metadata is not None else {},
        )

    @classmethod
    def skip(cls, component: str, reason: str = "") -> ComponentResult:
        """Create a skipped component result with an optional informational reason."""
        findings: list[ValidationFinding] = []
        if reason:
            findings.append(
                ValidationFinding(
                    component=component,
                    check_id=resolve_check_id(component, "skipped"),
                    check_name="skipped",
                    status=ValidationStatus.SKIP,
                    severity=Severity.INFO,
                    message=reason,
                )
            )
        return cls(
            component=component,
            status=ValidationStatus.SKIP,
            findings=findings,
            metadata={"skip_reason": reason} if reason else {},
        )

    def to_component_dict(self) -> dict[str, Any]:
        """Serialize to the canonical component dictionary format."""
        return {
            "component": self.component,
            "status": self.status.value,
            "findings": [f.to_finding_dict() for f in self.findings],
            "corrections": list(self.corrections),
            "metadata": dict(self.metadata),
        }


class GroundTruthStep(BaseModel):
    """Single reference intermediate or final answer step for replication checks."""

    sub_question: str = Field(..., min_length=1)
    expected_answer: float | int | str
    units: str = ""


class GroundTruth(BaseModel):
    """Optional reference ground-truth bundle for replication evaluation."""

    steps: list[GroundTruthStep] = Field(default_factory=list)
    final_qa: dict[str, Any] = Field(default_factory=dict)


class CorrectionEvent(BaseModel):
    """Single graph-repair round recorded during validation."""

    round: int = Field(..., ge=1)
    checker: str = Field(..., min_length=1)
    issues: str = ""
    outcome: str = ""
    timestamp: str = ""


def aggregate_component_status(components: Sequence[ComponentResult]) -> ValidationStatus:
    """Return the worst ``ValidationStatus`` across components using ``status.rank``."""
    if not components:
        return ValidationStatus.SKIP
    return max((c.status for c in components), key=lambda s: s.rank)


class ValidationPipelineResult(BaseModel):
    """Full end-to-end validation summary across all active validation components."""

    question_id: str = Field(..., min_length=1)
    question: str
    mode: str = ValidationMode.GEE_PIPELINE.value
    overall_status: ValidationStatus
    components: list[ComponentResult] = Field(default_factory=list)
    corrections_applied: list[str] = Field(default_factory=list)
    original_graph: str | None = None
    final_graph: str | None = None
    correction_timeline: list[CorrectionEvent] = Field(default_factory=list)
    summary: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)

    def build_summary(self) -> str:
        """Render a concise one-line summary matching GeoSTARS conventions."""
        if self.summary:
            return self.summary
        parts = [f"{c.component}={c.status.value}" for c in self.components]
        joined = ", ".join(parts) if parts else "no components"
        return f"[{self.overall_status.value.upper()}] {self.question_id}: {joined}"

    def to_pipeline_dict(self) -> dict[str, Any]:
        """Serialize to the canonical validation pipeline dictionary layout."""
        return {
            "question_id": self.question_id,
            "question": self.question,
            "mode": self.mode,
            "overall_status": self.overall_status.value,
            "components": [c.to_component_dict() for c in self.components],
            "corrections_applied": list(self.corrections_applied),
            "graphs": {
                "original": self.original_graph,
                "corrected": (
                    self.final_graph
                    if self.final_graph and self.final_graph != self.original_graph
                    else None
                ),
            },
            "correction_timeline": [ev.model_dump() for ev in self.correction_timeline],
            "summary": self.build_summary(),
            "metadata": dict(self.metadata),
        }
