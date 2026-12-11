"""Abstract and pipeline-level geospatial answer validation contracts."""

from __future__ import annotations

from geostars_core.validation.base import (
    AnswerValidator,
    DefaultReportAggregator,
    ReportAggregator,
)
from geostars_core.validation.check_catalog import (
    CHECK_CATALOG,
    CHECK_ID_PATTERN,
    COMPONENT_PREFIXES,
    CheckSpec,
    get_check_spec,
    list_checks,
    resolve_check_id,
)
from geostars_core.validation.extraction import (
    ExtractedNumber,
    extract_numeric_results,
    relative_within_tolerance,
)
from geostars_core.validation.graph import (
    NodeType,
    ValidationMermaidEdge,
    ValidationMermaidGraph,
    ValidationMermaidNode,
    extract_mermaid_block,
    parse_validation_mermaid,
)
from geostars_core.validation.models import (
    CandidateAnswer,
    QuestionSpec,
    ValidationCheckResult,
    ValidationReport,
    ValidationStatus,
)
from geostars_core.validation.pipeline_models import (
    VALIDATION_STEP_ORDER,
    ComponentResult,
    CorrectionEvent,
    GroundTruth,
    GroundTruthStep,
    Severity,
    ValidationFinding,
    ValidationPipelineResult,
    aggregate_component_status,
)
from geostars_core.validation.runner import (
    CompositeValidationRunner,
    ValidationRunner,
    ValidatorRegistry,
)

__all__ = [
    "CHECK_CATALOG",
    "CHECK_ID_PATTERN",
    "COMPONENT_PREFIXES",
    "VALIDATION_STEP_ORDER",
    "AnswerValidator",
    "CandidateAnswer",
    "CheckSpec",
    "ComponentResult",
    "CompositeValidationRunner",
    "CorrectionEvent",
    "DefaultReportAggregator",
    "ExtractedNumber",
    "GroundTruth",
    "GroundTruthStep",
    "NodeType",
    "QuestionSpec",
    "ReportAggregator",
    "Severity",
    "ValidationCheckResult",
    "ValidationFinding",
    "ValidationMermaidEdge",
    "ValidationMermaidGraph",
    "ValidationMermaidNode",
    "ValidationPipelineResult",
    "ValidationReport",
    "ValidationRunner",
    "ValidationStatus",
    "ValidatorRegistry",
    "aggregate_component_status",
    "extract_mermaid_block",
    "extract_numeric_results",
    "get_check_spec",
    "list_checks",
    "parse_validation_mermaid",
    "relative_within_tolerance",
    "resolve_check_id",
]
