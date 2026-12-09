"""Abstract validation runner and minimal composite runner."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence
from typing import Any

from geostars_core.core.errors import ValidationConfigError
from geostars_core.core.registry import ComponentRegistry
from geostars_core.validation.base import (
    AnswerValidator,
    DefaultReportAggregator,
    ReportAggregator,
)
from geostars_core.validation.models import (
    CandidateAnswer,
    QuestionSpec,
    ValidationCheckResult,
    ValidationReport,
    ValidationStatus,
)

ValidatorRegistry = ComponentRegistry[AnswerValidator]


class ValidationRunner(ABC):
    """Abstract interface for orchestrating answer validation."""

    @abstractmethod
    def evaluate(
        self,
        question: QuestionSpec,
        answer: CandidateAnswer,
        *,
        context: Mapping[str, Any] | None = None,
    ) -> ValidationReport:
        """Validate ``answer`` against ``question`` and return a ``ValidationReport``."""


class CompositeValidationRunner(ValidationRunner):
    """Sequential validation runner composing an ordered set of ``AnswerValidator``s."""

    def __init__(
        self,
        validators: Sequence[AnswerValidator] = (),
        *,
        registry: ValidatorRegistry | None = None,
        validator_names: Sequence[str] | None = None,
        aggregator: ReportAggregator | None = None,
        catch_exceptions: bool = True,
    ) -> None:
        if validators and validator_names is not None:
            raise ValidationConfigError(
                "Provide either explicit 'validators' or 'validator_names', not both."
            )
        if validator_names is not None and registry is None:
            raise ValidationConfigError(
                "'registry' must be provided when selecting validators by 'validator_names'."
            )

        self._validators = tuple(validators)
        self._registry = registry
        self._validator_names = tuple(validator_names) if validator_names is not None else None
        self._aggregator: ReportAggregator = (
            aggregator if aggregator is not None else DefaultReportAggregator()
        )
        self._catch_exceptions = catch_exceptions

    def _resolve_validators(self) -> tuple[AnswerValidator, ...]:
        if self._validator_names is not None:
            assert self._registry is not None
            return tuple(self._registry.get(name) for name in self._validator_names)
        if self._validators:
            return self._validators
        if self._registry is not None:
            return tuple(v for _, v in self._registry.items())
        return ()

    def evaluate(
        self,
        question: QuestionSpec,
        answer: CandidateAnswer,
        *,
        context: Mapping[str, Any] | None = None,
    ) -> ValidationReport:
        checks: list[ValidationCheckResult] = []
        for validator in self._resolve_validators():
            validator_label = validator.name or type(validator).__name__
            try:
                result = validator.validate(question, answer, context=context)
            except Exception as exc:
                if not self._catch_exceptions:
                    raise
                result = ValidationCheckResult(
                    validator_name=validator_label,
                    status=ValidationStatus.ERROR,
                    score=0.0,
                    message=f"Validator raised {type(exc).__name__}: {exc}",
                    details={"exception_type": type(exc).__name__},
                )
            checks.append(result)
        return self._aggregator.aggregate(question, checks)
