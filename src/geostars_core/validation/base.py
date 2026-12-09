"""Abstract validator interfaces and report aggregation protocols."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence
from typing import Any, ClassVar, Protocol

from geostars_core.validation.models import (
    CandidateAnswer,
    QuestionSpec,
    ValidationCheckResult,
    ValidationReport,
    ValidationStatus,
)


class AnswerValidator(ABC):
    """Abstract base class for pluggable geospatial answer validators."""

    name: ClassVar[str] = ""
    description: ClassVar[str] = ""

    @abstractmethod
    def validate(
        self,
        question: QuestionSpec,
        answer: CandidateAnswer,
        *,
        context: Mapping[str, Any] | None = None,
    ) -> ValidationCheckResult:
        """Evaluate ``answer`` against ``question`` and return a check result."""


class ReportAggregator(Protocol):
    """Policy that combines individual check results into a ``ValidationReport``."""

    def aggregate(
        self,
        question: QuestionSpec,
        checks: Sequence[ValidationCheckResult],
    ) -> ValidationReport: ...


class DefaultReportAggregator:
    """Default severity-precedence aggregator for validation check results."""

    def __init__(self, *, fail_on_warn: bool = False) -> None:
        self._fail_on_warn = fail_on_warn

    def aggregate(
        self,
        question: QuestionSpec,
        checks: Sequence[ValidationCheckResult],
    ) -> ValidationReport:
        check_list = list(checks)
        statuses = {c.status for c in check_list}

        if not check_list or statuses == {ValidationStatus.SKIP}:
            overall_status = ValidationStatus.SKIP
            passed = True
        elif ValidationStatus.ERROR in statuses:
            overall_status = ValidationStatus.ERROR
            passed = False
        elif ValidationStatus.FAIL in statuses:
            overall_status = ValidationStatus.FAIL
            passed = False
        elif ValidationStatus.WARN in statuses:
            overall_status = ValidationStatus.WARN
            passed = not self._fail_on_warn
        else:
            overall_status = ValidationStatus.PASS
            passed = True

        numeric_scores = [c.score for c in check_list if c.score is not None]
        overall_score = (
            sum(numeric_scores) / len(numeric_scores) if numeric_scores else None
        )

        return ValidationReport(
            question_id=question.question_id,
            status=overall_status,
            passed=passed,
            overall_score=overall_score,
            checks=check_list,
        )
