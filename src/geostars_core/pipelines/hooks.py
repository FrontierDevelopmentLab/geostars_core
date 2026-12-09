"""Lifecycle callback protocols for observing or instrumenting DAG runs."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from geostars_core.pipelines.context import ExecutionContext
    from geostars_core.pipelines.results import NodeExecutionRecord, PipelineRunResult
    from geostars_core.pipelines.spec import NodeSpec, PipelineSpec


class ExecutionHook(Protocol):
    """Observer protocol invoked at key pipeline and node execution lifecycle events."""

    def on_pipeline_start(self, spec: PipelineSpec, context: ExecutionContext) -> None: ...

    def on_node_start(self, node_spec: NodeSpec, context: ExecutionContext) -> None: ...

    def on_node_end(
        self,
        node_spec: NodeSpec,
        record: NodeExecutionRecord,
        context: ExecutionContext,
    ) -> None: ...

    def on_node_error(
        self,
        node_spec: NodeSpec,
        error: Exception,
        context: ExecutionContext,
    ) -> None: ...

    def on_pipeline_end(self, result: PipelineRunResult, context: ExecutionContext) -> None: ...


class BaseExecutionHook:
    """No-op base hook allowing subclasses to override only the events they care about."""

    def on_pipeline_start(self, spec: PipelineSpec, context: ExecutionContext) -> None:
        pass

    def on_node_start(self, node_spec: NodeSpec, context: ExecutionContext) -> None:
        pass

    def on_node_end(
        self,
        node_spec: NodeSpec,
        record: NodeExecutionRecord,
        context: ExecutionContext,
    ) -> None:
        pass

    def on_node_error(
        self,
        node_spec: NodeSpec,
        error: Exception,
        context: ExecutionContext,
    ) -> None:
        pass

    def on_pipeline_end(self, result: PipelineRunResult, context: ExecutionContext) -> None:
        pass
