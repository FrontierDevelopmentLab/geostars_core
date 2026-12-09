"""Structured validation and execution results for pipeline DAG runs."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from geostars_core.core.errors import PipelineError
from geostars_core.core.types import ArtifactRef, ExecutionStatus
from geostars_core.pipelines.node import NodeOutput


class NodeExecutionRecord(BaseModel):
    """Serializable provenance and timing record for a single node execution."""

    node_id: str
    node_type: str
    status: ExecutionStatus
    started_at: datetime | None = None
    finished_at: datetime | None = None
    duration_seconds: float | None = None
    output_keys: list[str] = Field(default_factory=list)
    artifacts: dict[str, ArtifactRef] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)
    error: str | None = None


class PipelineValidationResult(BaseModel):
    """Static validation outcome and topological execution plan for a ``PipelineSpec``."""

    valid: bool
    execution_order: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)


class PipelineRunResult(BaseModel):
    """Serializable run summary with non-serialized access to live in-memory node outputs."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    run_id: str
    pipeline_name: str
    status: ExecutionStatus
    dry_run: bool = False
    execution_order: list[str] = Field(default_factory=list)
    started_at: datetime
    finished_at: datetime
    duration_seconds: float
    node_records: dict[str, NodeExecutionRecord] = Field(default_factory=dict)
    artifacts: dict[str, ArtifactRef] = Field(default_factory=dict)
    error: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    in_memory_outputs: dict[str, NodeOutput] = Field(
        default_factory=dict,
        exclude=True,
        repr=False,
    )

    @property
    def succeeded(self) -> bool:
        """Return ``True`` when the pipeline completed successfully (or dry-ran cleanly)."""
        return self.status in {ExecutionStatus.SUCCEEDED, ExecutionStatus.DRY_RUN}

    def get_value(self, node_id: str, output_key: str = "default") -> Any:
        """Retrieve a live in-memory output value produced during this run."""
        if node_id not in self.in_memory_outputs:
            raise PipelineError(f"No in-memory output recorded for node '{node_id}'.")
        values = self.in_memory_outputs[node_id].values
        if output_key not in values:
            available = ", ".join(sorted(values)) or "<none>"
            raise PipelineError(
                f"Node '{node_id}' did not emit output key '{output_key}'. Available: {available}."
            )
        return values[output_key]
