"""Abstract geospatial answer validation contracts."""

from __future__ import annotations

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
from geostars_core.validation.runner import (
    CompositeValidationRunner,
    ValidationRunner,
    ValidatorRegistry,
)

__all__ = [
    "AnswerValidator",
    "CandidateAnswer",
    "CompositeValidationRunner",
    "DefaultReportAggregator",
    "QuestionSpec",
    "ReportAggregator",
    "ValidationCheckResult",
    "ValidationReport",
    "ValidationRunner",
    "ValidationStatus",
    "ValidatorRegistry",
]
