"""Abstract pipeline runner and synchronous in-process DAG runner implementation."""

from __future__ import annotations

import heapq
import time
from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from typing import Any

from geostars_core.core.errors import (
    CycleDetectedError,
    NodeExecutionError,
    PipelineSpecError,
    RegistryError,
)
from geostars_core.core.registry import ComponentRegistry
from geostars_core.core.types import ExecutionStatus
from geostars_core.pipelines.context import BackendProvider, ExecutionContext
from geostars_core.pipelines.hooks import ExecutionHook
from geostars_core.pipelines.node import NodeOutput, PipelineNode
from geostars_core.pipelines.results import (
    NodeExecutionRecord,
    PipelineRunResult,
    PipelineValidationResult,
)
from geostars_core.pipelines.spec import NodeSpec, PipelineSpec

NodeRegistry = ComponentRegistry[PipelineNode]


class PipelineRunner(ABC):
    """Abstract interface for validating and executing a geospatial pipeline DAG."""

    @abstractmethod
    def validate(
        self,
        spec: PipelineSpec,
        *,
        nodes: Mapping[str, PipelineNode] | None = None,
    ) -> PipelineValidationResult:
        """Statically validate ``spec`` and resolve its topological execution order."""

    @abstractmethod
    def run(
        self,
        spec: PipelineSpec,
        *,
        context: ExecutionContext | None = None,
        runtime_params: Mapping[str, Any] | None = None,
        nodes: Mapping[str, PipelineNode] | None = None,
        dry_run: bool = False,
        raise_on_error: bool = True,
    ) -> PipelineRunResult:
        """Execute ``spec`` and return a structured ``PipelineRunResult``."""


class SyncInProcessDAGRunner(PipelineRunner):
    """Synchronous in-process DAG runner supporting lazy in-memory backend objects.

    Nodes are resolved either from ``nodes`` passed at invocation time (matched
    by node ``id`` first, then ``node_type``) or from the runner's
    ``NodeRegistry``. Execution order is computed deterministically via Kahn's
    algorithm while preserving declaration order among ready nodes.
    """

    def __init__(
        self,
        registry: NodeRegistry | None = None,
        *,
        hooks: Sequence[ExecutionHook] = (),
        backends: Sequence[BackendProvider] = (),
    ) -> None:
        self._registry = (
            registry if registry is not None else ComponentRegistry[PipelineNode]("node")
        )
        self._hooks: tuple[ExecutionHook, ...] = tuple(hooks)
        self._backends: tuple[BackendProvider, ...] = tuple(backends)

    @property
    def registry(self) -> NodeRegistry:
        """Return the runner's node registry."""
        return self._registry

    def validate(
        self,
        spec: PipelineSpec,
        *,
        nodes: Mapping[str, PipelineNode] | None = None,
    ) -> PipelineValidationResult:
        """Validate graph structure, node bindings, parameter schemas, and acyclicity."""
        errors: list[str] = []
        seen_ids: set[str] = set()
        node_map: dict[str, NodeSpec] = {}

        for node_spec in spec.nodes:
            if node_spec.id in seen_ids:
                errors.append(f"Duplicate node id '{node_spec.id}'.")
            else:
                seen_ids.add(node_spec.id)
                node_map[node_spec.id] = node_spec

        # Check dependency references
        for node_spec in spec.nodes:
            for dep_id in node_spec.all_dependencies:
                if dep_id == node_spec.id:
                    errors.append(f"Node '{node_spec.id}' cannot depend on itself.")
                elif dep_id not in node_map:
                    errors.append(
                        f"Node '{node_spec.id}' references unknown dependency '{dep_id}'."
                    )

        # Check node resolution and parameter schemas
        for node_spec in spec.nodes:
            try:
                node_impl = self._resolve_node(node_spec, nodes)
            except RegistryError as exc:
                errors.append(f"Node '{node_spec.id}': {exc}")
                continue

            try:
                node_impl.validate_params(node_spec.params)
            except PipelineSpecError as exc:
                errors.append(f"Node '{node_spec.id}': {exc}")

        execution_order: list[str] = []
        if not errors:
            try:
                execution_order = _topological_sort(spec.nodes)
            except CycleDetectedError as exc:
                errors.append(str(exc))

        return PipelineValidationResult(
            valid=not errors,
            execution_order=execution_order,
            errors=errors,
        )

    def run(
        self,
        spec: PipelineSpec,
        *,
        context: ExecutionContext | None = None,
        runtime_params: Mapping[str, Any] | None = None,
        nodes: Mapping[str, PipelineNode] | None = None,
        dry_run: bool = False,
        raise_on_error: bool = True,
    ) -> PipelineRunResult:
        """Execute ``spec`` synchronously in topological order."""
        validation = self.validate(spec, nodes=nodes)
        if not validation.valid:
            # Preserve CycleDetectedError specifically when a cycle is the structural fault
            node_ids = {n.id for n in spec.nodes}
            if len(node_ids) == len(spec.nodes) and all(
                dep in node_ids for n in spec.nodes for dep in n.all_dependencies
            ):
                _topological_sort(spec.nodes)
            raise PipelineSpecError(
                f"Pipeline '{spec.name}' failed validation:\n- " + "\n- ".join(validation.errors)
            )

        merged_params: dict[str, Any] = dict(spec.params)
        if context is not None:
            merged_params.update(context.params)
        if runtime_params is not None:
            merged_params.update(runtime_params)

        exec_ctx = (
            context
            if context is not None
            else ExecutionContext(pipeline_name=spec.name, params=merged_params)
        )
        exec_ctx.params = merged_params

        node_specs = {n.id: n for n in spec.nodes}
        started_at = datetime.now(UTC)
        start_monotonic = time.monotonic()

        if dry_run:
            dry_records = {
                node_id: NodeExecutionRecord(
                    node_id=node_id,
                    node_type=node_specs[node_id].node_type,
                    status=ExecutionStatus.DRY_RUN,
                )
                for node_id in validation.execution_order
            }
            finished_at = datetime.now(UTC)
            return PipelineRunResult(
                run_id=exec_ctx.run_id,
                pipeline_name=spec.name,
                status=ExecutionStatus.DRY_RUN,
                dry_run=True,
                execution_order=validation.execution_order,
                started_at=started_at,
                finished_at=finished_at,
                duration_seconds=time.monotonic() - start_monotonic,
                node_records=dry_records,
                metadata=dict(spec.metadata),
            )

        records: dict[str, NodeExecutionRecord] = {}
        initialized_backends: list[BackendProvider] = []
        run_status = ExecutionStatus.SUCCEEDED
        run_error: str | None = None
        raised_error: NodeExecutionError | None = None

        try:
            for backend in self._backends:
                backend.setup(exec_ctx)
                initialized_backends.append(backend)

            for hook in self._hooks:
                hook.on_pipeline_start(spec, exec_ctx)

            for index, node_id in enumerate(validation.execution_order):
                node_spec = node_specs[node_id]
                node_impl = self._resolve_node(node_spec, nodes)
                node_started = datetime.now(UTC)
                node_t0 = time.monotonic()

                for hook in self._hooks:
                    hook.on_node_start(node_spec, exec_ctx)

                try:
                    validated_params = node_impl.validate_params(node_spec.params)
                    resolved_inputs = _resolve_inputs(node_spec, exec_ctx)
                    node_impl.validate_inputs(resolved_inputs)
                    output = node_impl.execute(exec_ctx, resolved_inputs, validated_params)
                    if not isinstance(output, NodeOutput):
                        raise TypeError(
                            f"Node '{node_spec.id}' must return NodeOutput, "
                            f"got {type(output).__name__}."
                        )
                    exec_ctx.record_output(node_spec.id, output)
                except Exception as exc:
                    node_finished = datetime.now(UTC)
                    node_err = (
                        exc
                        if isinstance(exc, NodeExecutionError)
                        else NodeExecutionError(
                            node_spec.id,
                            node_spec.node_type,
                            str(exc),
                            original_error=exc,
                        )
                    )
                    records[node_id] = NodeExecutionRecord(
                        node_id=node_id,
                        node_type=node_spec.node_type,
                        status=ExecutionStatus.FAILED,
                        started_at=node_started,
                        finished_at=node_finished,
                        duration_seconds=time.monotonic() - node_t0,
                        error=str(node_err),
                    )
                    for remaining_id in validation.execution_order[index + 1 :]:
                        rem_spec = node_specs[remaining_id]
                        records[remaining_id] = NodeExecutionRecord(
                            node_id=remaining_id,
                            node_type=rem_spec.node_type,
                            status=ExecutionStatus.SKIPPED,
                        )
                    for hook in self._hooks:
                        hook.on_node_error(node_spec, node_err, exec_ctx)
                    run_status = ExecutionStatus.FAILED
                    run_error = str(node_err)
                    raised_error = node_err
                    break

                node_finished = datetime.now(UTC)
                record = NodeExecutionRecord(
                    node_id=node_id,
                    node_type=node_spec.node_type,
                    status=ExecutionStatus.SUCCEEDED,
                    started_at=node_started,
                    finished_at=node_finished,
                    duration_seconds=time.monotonic() - node_t0,
                    output_keys=sorted(output.values.keys()),
                    artifacts=dict(output.artifacts),
                    metadata=dict(output.metadata),
                )
                records[node_id] = record
                for hook in self._hooks:
                    hook.on_node_end(node_spec, record, exec_ctx)

            finished_at = datetime.now(UTC)
            result = PipelineRunResult(
                run_id=exec_ctx.run_id,
                pipeline_name=spec.name,
                status=run_status,
                dry_run=False,
                execution_order=validation.execution_order,
                started_at=started_at,
                finished_at=finished_at,
                duration_seconds=time.monotonic() - start_monotonic,
                node_records=records,
                artifacts=dict(exec_ctx.artifacts),
                error=run_error,
                metadata={**spec.metadata, **exec_ctx.metadata},
                in_memory_outputs=dict(exec_ctx.outputs),
            )
            for hook in self._hooks:
                hook.on_pipeline_end(result, exec_ctx)
        finally:
            teardown_errors: list[Exception] = []
            for backend in reversed(initialized_backends):
                try:
                    backend.teardown(exec_ctx)
                except Exception as exc:  # pragma: no cover - defensive cleanup
                    teardown_errors.append(exc)
            if teardown_errors and raised_error is None and run_status == ExecutionStatus.SUCCEEDED:
                raise teardown_errors[0]

        if raised_error is not None and raise_on_error:
            raise raised_error
        return result

    def _resolve_node(
        self,
        node_spec: NodeSpec,
        inline_nodes: Mapping[str, PipelineNode] | None,
    ) -> PipelineNode:
        if inline_nodes is not None:
            if node_spec.id in inline_nodes:
                return inline_nodes[node_spec.id]
            if node_spec.node_type in inline_nodes:
                return inline_nodes[node_spec.node_type]
        return self._registry.get(node_spec.node_type)


def _resolve_inputs(node_spec: NodeSpec, context: ExecutionContext) -> dict[str, Any]:
    resolved: dict[str, Any] = {}
    for input_name, binding in node_spec.inputs.items():
        if binding.node_id in context.outputs:
            node_out = context.outputs[binding.node_id]
            if binding.output_key in node_out.values:
                resolved[input_name] = node_out.values[binding.output_key]
                continue
        if binding.required:
            resolved[input_name] = context.get_output_value(binding.node_id, binding.output_key)
        else:
            resolved[input_name] = None
    return resolved


def _topological_sort(nodes: Sequence[NodeSpec]) -> list[str]:
    """Deterministic Kahn's topological sort preserving declaration order among ready nodes."""
    index_by_id = {node.id: idx for idx, node in enumerate(nodes)}
    dependents: dict[str, list[str]] = {node.id: [] for node in nodes}
    in_degree: dict[str, int] = {node.id: 0 for node in nodes}

    for node in nodes:
        for dep_id in node.all_dependencies:
            if dep_id == node.id:
                raise CycleDetectedError((node.id, node.id))
            dependents[dep_id].append(node.id)
            in_degree[node.id] += 1

    ready_heap: list[tuple[int, str]] = [
        (index_by_id[node_id], node_id) for node_id, deg in in_degree.items() if deg == 0
    ]
    heapq.heapify(ready_heap)

    order: list[str] = []
    while ready_heap:
        _, current = heapq.heappop(ready_heap)
        order.append(current)
        for nxt in dependents[current]:
            in_degree[nxt] -= 1
            if in_degree[nxt] == 0:
                heapq.heappush(ready_heap, (index_by_id[nxt], nxt))

    if len(order) != len(nodes):
        remaining = {node_id for node_id, deg in in_degree.items() if deg > 0}
        cycle = _extract_cycle(nodes, remaining)
        raise CycleDetectedError(cycle)

    return order


def _extract_cycle(nodes: Sequence[NodeSpec], remaining: set[str]) -> tuple[str, ...]:
    """Find an explicit cycle path within the nodes left unresolved by Kahn's algorithm."""
    deps_map = {
        node.id: [dep for dep in node.all_dependencies if dep in remaining]
        for node in nodes
        if node.id in remaining
    }
    state: dict[str, int] = {}  # 0 = unvisited, 1 = visiting, 2 = visited
    stack: list[str] = []

    def _dfs(node_id: str) -> tuple[str, ...] | None:
        state[node_id] = 1
        stack.append(node_id)
        for dep in deps_map.get(node_id, ()):
            dep_state = state.get(dep, 0)
            if dep_state == 1:
                idx = stack.index(dep)
                # Reverse to show execution order direction: A -> ... -> A
                cycle_nodes = [dep, *reversed(stack[idx:])]
                return tuple(cycle_nodes)
            if dep_state == 0:
                found = _dfs(dep)
                if found is not None:
                    return found
        stack.pop()
        state[node_id] = 2
        return None

    for node in nodes:
        if node.id in remaining and state.get(node.id, 0) == 0:
            found = _dfs(node.id)
            if found is not None:
                return found

    return tuple(sorted(remaining))
