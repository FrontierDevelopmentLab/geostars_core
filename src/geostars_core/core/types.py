"""Shared Pydantic domain metadata types."""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ExecutionStatus(StrEnum):
    """Lifecycle status of a pipeline or pipeline node execution."""

    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    SKIPPED = "skipped"
    DRY_RUN = "dry_run"


class ArtifactRef(BaseModel):
    """Reference to an optional materialized artifact produced by a pipeline node."""

    model_config = ConfigDict(frozen=True)

    artifact_id: str = Field(..., min_length=1)
    uri: str = Field(..., min_length=1)
    media_type: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
