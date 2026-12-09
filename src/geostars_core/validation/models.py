"""Minimal, extensible base models for geospatial answer validation."""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ValidationStatus(StrEnum):
    """Outcome status for an individual validation check or aggregated report."""

    PASS = "pass"
    FAIL = "fail"
    WARN = "warn"
    ERROR = "error"
    SKIP = "skip"

    @property
    def rank(self) -> int:
        """Numeric severity ordering: ``PASS < SKIP < WARN < FAIL < ERROR``."""
        return _STATUS_RANK[self]


_STATUS_RANK: dict[ValidationStatus, int] = {
    ValidationStatus.PASS: 0,
    ValidationStatus.SKIP: 1,
    ValidationStatus.WARN: 2,
    ValidationStatus.FAIL: 3,
    ValidationStatus.ERROR: 4,
}


class QuestionSpec(BaseModel):
    """Open-ended container representing a geospatial question and its constraints.

    Extra fields are permitted so future validation implementations can attach
    arbitrary structured constraints, reference values, or rubrics without
    modifying ``geostars_core``.
    """

    model_config = ConfigDict(extra="allow")

    question_id: str = Field(..., min_length=1)
    prompt: str = ""
    payload: Any = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class CandidateAnswer(BaseModel):
    """Open-ended container representing a candidate answer to be validated."""

    model_config = ConfigDict(extra="allow")

    question_id: str | None = None
    payload: Any = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class ValidationCheckResult(BaseModel):
    """Structured result emitted by a single ``AnswerValidator``."""

    validator_name: str = Field(..., min_length=1)
    status: ValidationStatus
    score: float | None = Field(default=None, ge=0.0, le=1.0)
    message: str = ""
    details: dict[str, Any] = Field(default_factory=dict)


class ValidationReport(BaseModel):
    """Aggregated validation outcome across one or more ``AnswerValidator`` checks."""

    question_id: str = Field(..., min_length=1)
    status: ValidationStatus
    passed: bool
    overall_score: float | None = Field(default=None, ge=0.0, le=1.0)
    checks: list[ValidationCheckResult] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
