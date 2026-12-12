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
from geostars_core.validation.eo_missions import (
    EO_MISSION_BY_ID,
    EO_MISSION_CATALOG,
    EO_PHYSICAL_BOUNDS,
    EOMissionSpec,
    PhysicalBoundSpec,
    list_eo_missions,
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
    ALL_VALIDATION_STEPS,
    VALIDATION_MODE_LABELS,
    VALIDATION_MODE_STEPS,
    VALIDATION_STEP_ORDER,
    ComponentResult,
    CorrectionEvent,
    GroundTruth,
    GroundTruthStep,
    Severity,
    ValidationFinding,
    ValidationMode,
    ValidationPipelineResult,
    aggregate_component_status,
    infer_validation_mode,
    resolve_mode_steps,
)
from geostars_core.validation.runner import (
    CompositeValidationRunner,
    ValidationRunner,
    ValidatorRegistry,
)

__all__ = [
    "ALL_VALIDATION_STEPS",
    "CHECK_CATALOG",
    "CHECK_ID_PATTERN",
    "COMPONENT_PREFIXES",
    "EO_MISSION_BY_ID",
    "EO_MISSION_CATALOG",
    "EO_PHYSICAL_BOUNDS",
    "VALIDATION_MODE_LABELS",
    "VALIDATION_MODE_STEPS",
    "VALIDATION_STEP_ORDER",
    "AnswerValidator",
    "CandidateAnswer",
    "CheckSpec",
    "ComponentResult",
    "CompositeValidationRunner",
    "CorrectionEvent",
    "DefaultReportAggregator",
    "EOMissionSpec",
    "ExtractedNumber",
    "GroundTruth",
    "GroundTruthStep",
    "NodeType",
    "PhysicalBoundSpec",
    "QuestionSpec",
    "ReportAggregator",
    "Severity",
    "ValidationCheckResult",
    "ValidationFinding",
    "ValidationMermaidEdge",
    "ValidationMermaidGraph",
    "ValidationMermaidNode",
    "ValidationMode",
    "ValidationPipelineResult",
    "ValidationReport",
    "ValidationRunner",
    "ValidationStatus",
    "ValidatorRegistry",
    "aggregate_component_status",
    "extract_mermaid_block",
    "extract_numeric_results",
    "get_check_spec",
    "infer_validation_mode",
    "list_checks",
    "list_eo_missions",
    "parse_validation_mermaid",
    "relative_within_tolerance",
    "resolve_check_id",
    "resolve_mode_steps",
]
