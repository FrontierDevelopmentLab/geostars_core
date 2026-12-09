"""Execution context and pluggable backend resource lifecycle protocol."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol
from uuid import uuid4

from geostars_core.core.errors import PipelineError
from geostars_core.core.types import ArtifactRef
from geostars_core.pipelines.node import NodeOutput


class BackendProvider(Protocol):
    """Lifecycle hook for initializing/tearing down backend sessions (e.g., GEE)."""

    def setup(self, context: ExecutionContext) -> None:
        """Initialize backend resources and attach them to ``context``."""
        ...

    def teardown(self, context: ExecutionContext) -> None:
        """Clean up backend resources after pipeline execution completes or fails."""
        ...


@dataclass
class ExecutionContext:
    """Mutable per-run execution state shared across nodes in an in-process DAG run.

    Holds backend session handles (for instance an initialized Google Earth
    Engine session), pipeline-level parameters, in-memory node outputs, and
    optional materialized artifact references.
    """

    pipeline_name: str
    run_id: str = field(default_factory=lambda: uuid4().hex)
    params: dict[str, Any] = field(default_factory=dict)
    workdir: Path | None = None
    resources: dict[str, Any] = field(default_factory=dict)
    outputs: dict[str, NodeOutput] = field(default_factory=dict)
    artifacts: dict[str, ArtifactRef] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)

    def set_resource(self, name: str, resource: Any) -> None:
        """Attach a named backend client or shared resource."""
        self.resources[name] = resource

    def get_resource(self, name: str) -> Any:
        """Retrieve a named resource, raising ``PipelineError`` if absent."""
        if name not in self.resources:
            available = ", ".join(sorted(self.resources)) or "<none>"
            raise PipelineError(
                f"Backend resource '{name}' not found in execution context. Available: {available}."
            )
        return self.resources[name]

    def has_resource(self, name: str) -> bool:
        """Return whether a named backend resource is attached."""
        return name in self.resources

    def record_output(self, node_id: str, output: NodeOutput) -> None:
        """Store a node's ``NodeOutput`` and index any emitted ``ArtifactRef``s."""
        self.outputs[node_id] = output
        for key, artifact in output.artifacts.items():
            self.artifacts[f"{node_id}.{key}"] = artifact

    def get_output_value(self, node_id: str, output_key: str = "default") -> Any:
        """Resolve an upstream node's in-memory output value."""
        if node_id not in self.outputs:
            raise PipelineError(f"No recorded output for upstream node '{node_id}'.")
        node_output = self.outputs[node_id]
        if output_key not in node_output.values:
            available = ", ".join(sorted(node_output.values)) or "<none>"
            raise PipelineError(
                f"Upstream node '{node_id}' did not emit output key '{output_key}'. "
                f"Available keys: {available}."
            )
        return node_output.values[output_key]
