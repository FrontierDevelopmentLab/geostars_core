"""Declarative pipeline DAG specifications (YAML, JSON, or Python)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field, ValidationError, field_validator

from geostars_core.core.errors import PipelineSpecError
from geostars_core.pipelines.node import InputBinding


class NodeSpec(BaseModel):
    """Declarative specification for a single node in a pipeline DAG."""

    id: str = Field(..., min_length=1)
    node_type: str = Field(..., min_length=1)
    params: dict[str, Any] = Field(default_factory=dict)
    inputs: dict[str, InputBinding] = Field(default_factory=dict)
    depends_on: list[str] = Field(default_factory=list)
    description: str = ""

    @field_validator("inputs", mode="before")
    @classmethod
    def _coerce_inputs(cls, raw: Any) -> dict[str, Any]:
        if raw is None:
            return {}
        if not isinstance(raw, dict):
            raise TypeError("'inputs' must be a mapping of input_name -> binding.")
        normalized: dict[str, Any] = {}
        for key, value in raw.items():
            if isinstance(value, str):
                normalized[key] = InputBinding.from_ref(value)
            else:
                normalized[key] = value
        return normalized

    @property
    def all_dependencies(self) -> tuple[str, ...]:
        """Return deterministic, deduplicated upstream node IDs."""
        seen: set[str] = set()
        ordered: list[str] = []
        for dep in [*self.depends_on, *(b.node_id for b in self.inputs.values())]:
            if dep not in seen:
                seen.add(dep)
                ordered.append(dep)
        return tuple(ordered)


class PipelineSpec(BaseModel):
    """Declarative specification for a directed acyclic geospatial pipeline."""

    name: str = Field(..., min_length=1)
    version: str = "0.1.0"
    description: str = ""
    params: dict[str, Any] = Field(default_factory=dict)
    nodes: list[NodeSpec] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @classmethod
    def from_yaml(cls, content: str) -> PipelineSpec:
        """Parse a ``PipelineSpec`` from a YAML string."""
        try:
            raw = yaml.safe_load(content)
        except yaml.YAMLError as exc:
            raise PipelineSpecError(f"Failed to parse pipeline YAML: {exc}") from exc
        if not isinstance(raw, dict):
            raise PipelineSpecError("Pipeline YAML root must be a mapping.")
        return cls._validate_mapping(raw)

    @classmethod
    def from_json(cls, content: str) -> PipelineSpec:
        """Parse a ``PipelineSpec`` from a JSON string."""
        try:
            raw = json.loads(content)
        except json.JSONDecodeError as exc:
            raise PipelineSpecError(f"Failed to parse pipeline JSON: {exc}") from exc
        if not isinstance(raw, dict):
            raise PipelineSpecError("Pipeline JSON root must be an object.")
        return cls._validate_mapping(raw)

    @classmethod
    def from_file(cls, path: Path | str) -> PipelineSpec:
        """Load a ``PipelineSpec`` from a ``.yaml``, ``.yml``, or ``.json`` file."""
        file_path = Path(path)
        if not file_path.is_file():
            raise PipelineSpecError(f"Pipeline spec file not found: {file_path}")
        content = file_path.read_text(encoding="utf-8")
        suffix = file_path.suffix.lower()
        if suffix == ".json":
            return cls.from_json(content)
        if suffix in {".yaml", ".yml"}:
            return cls.from_yaml(content)
        raise PipelineSpecError(
            f"Unsupported pipeline spec extension '{file_path.suffix}'. "
            "Expected .yaml, .yml, or .json."
        )

    @classmethod
    def _validate_mapping(cls, raw: dict[str, Any]) -> PipelineSpec:
        try:
            return cls.model_validate(raw)
        except ValidationError as exc:
            raise PipelineSpecError(f"Invalid pipeline specification: {exc}") from exc
