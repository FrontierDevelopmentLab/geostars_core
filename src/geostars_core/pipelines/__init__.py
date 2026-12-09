"""Abstract geospatial pipeline DAG execution subsystem."""

from __future__ import annotations

from geostars_core.pipelines.context import BackendProvider, ExecutionContext
from geostars_core.pipelines.hooks import BaseExecutionHook, ExecutionHook
from geostars_core.pipelines.mermaid import (
    MermaidDAG,
    MermaidEdge,
    MermaidNode,
    MermaidValidationResult,
    parse_mermaid_dag,
    strip_mermaid_wrappers,
    validate_mermaid_dag,
)
from geostars_core.pipelines.node import FunctionNode, InputBinding, NodeOutput, PipelineNode
from geostars_core.pipelines.results import (
    NodeExecutionRecord,
    PipelineRunResult,
    PipelineValidationResult,
)
from geostars_core.pipelines.runner import NodeRegistry, PipelineRunner, SyncInProcessDAGRunner
from geostars_core.pipelines.spec import NodeSpec, PipelineSpec
from geostars_core.pipelines.structured_output import (
    StructuredResultItem,
    extract_xml_tag,
    format_result_xml,
    parse_result_xml,
)

__all__ = [
    "BackendProvider",
    "BaseExecutionHook",
    "ExecutionContext",
    "ExecutionHook",
    "FunctionNode",
    "InputBinding",
    "MermaidDAG",
    "MermaidEdge",
    "MermaidNode",
    "MermaidValidationResult",
    "NodeExecutionRecord",
    "NodeOutput",
    "NodeRegistry",
    "NodeSpec",
    "PipelineNode",
    "PipelineRunResult",
    "PipelineRunner",
    "PipelineSpec",
    "PipelineValidationResult",
    "StructuredResultItem",
    "SyncInProcessDAGRunner",
    "extract_xml_tag",
    "format_result_xml",
    "parse_mermaid_dag",
    "parse_result_xml",
    "strip_mermaid_wrappers",
    "validate_mermaid_dag",
]
