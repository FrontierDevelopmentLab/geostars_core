"""Unit tests for abstract validation contracts in geostars_core.validation."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import pytest

from geostars_core.core.errors import ValidationConfigError
from geostars_core.validation import (
    AnswerValidator,
    CandidateAnswer,
    CompositeValidationRunner,
    DefaultReportAggregator,
    QuestionSpec,
    ValidationCheckResult,
    ValidationStatus,
    ValidatorRegistry,
)


class _StaticValidator(AnswerValidator):
    def __init__(
        self,
        name: str,
        status: ValidationStatus,
        score: float | None = None,
        *,
        explode: bool = False,
    ) -> None:
        self._name = name
        self._status = status
        self._score = score
        self._explode = explode

    @property
    def name(self) -> str:  # type: ignore[override]
        return self._name

    def validate(
        self,
        question: QuestionSpec,
        answer: CandidateAnswer,
        *,
        context: Mapping[str, Any] | None = None,
    ) -> ValidationCheckResult:
        if self._explode:
            raise ValueError("validator crash")
        return ValidationCheckResult(
            validator_name=self._name,
            status=self._status,
            score=self._score,
            message=f"checked {question.question_id}",
        )


def test_open_ended_question_and_answer_models_preserve_extra_fields() -> None:
    q = QuestionSpec(question_id="q1", prompt="Mean NDVI?", expected_crs="EPSG:4326")
    a = CandidateAnswer(question_id="q1", payload={"mean": 0.55}, raw_text="0.55")

    assert q.model_dump()["expected_crs"] == "EPSG:4326"
    assert a.model_dump()["raw_text"] == "0.55"


def test_composite_runner_registry_and_severity_precedence() -> None:
    registry = ValidatorRegistry("validator")
    registry.register("pass_check", _StaticValidator("pass_check", ValidationStatus.PASS, 1.0))
    registry.register("warn_check", _StaticValidator("warn_check", ValidationStatus.WARN, 0.5))
    registry.register("fail_check", _StaticValidator("fail_check", ValidationStatus.FAIL, 0.0))

    q = QuestionSpec(question_id="q-42")
    a = CandidateAnswer(question_id="q-42", payload=123)

    # Pass + Warn -> WARN (passes by default, fails when fail_on_warn=True)
    warn_runner = CompositeValidationRunner(
        registry=registry, validator_names=["pass_check", "warn_check"]
    )
    warn_report = warn_runner.evaluate(q, a)
    assert warn_report.status == ValidationStatus.WARN
    assert warn_report.passed is True
    assert warn_report.overall_score == pytest.approx(0.75)

    strict_warn_runner = CompositeValidationRunner(
        registry=registry,
        validator_names=["pass_check", "warn_check"],
        aggregator=DefaultReportAggregator(fail_on_warn=True),
    )
    assert strict_warn_runner.evaluate(q, a).passed is False

    # Fail overrides Pass/Warn
    fail_runner = CompositeValidationRunner(registry=registry)
    fail_report = fail_runner.evaluate(q, a)
    assert fail_report.status == ValidationStatus.FAIL
    assert fail_report.passed is False
    assert fail_report.overall_score == pytest.approx(0.5)


def test_composite_runner_exception_handling_and_config_guards() -> None:
    q = QuestionSpec(question_id="q-err")
    a = CandidateAnswer(payload="x")

    crashing = _StaticValidator("boom", ValidationStatus.PASS, explode=True)
    runner = CompositeValidationRunner([crashing], catch_exceptions=True)
    report = runner.evaluate(q, a)
    assert report.status == ValidationStatus.ERROR
    assert report.passed is False
    assert report.checks[0].details["exception_type"] == "ValueError"

    uncaught_runner = CompositeValidationRunner([crashing], catch_exceptions=False)
    with pytest.raises(ValueError, match="validator crash"):
        uncaught_runner.evaluate(q, a)

    with pytest.raises(ValidationConfigError):
        CompositeValidationRunner(validator_names=["a"])
