"""Abstract pipeline node contracts and in-memory output containers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, ClassVar

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from geostars_core.core.errors import PipelineSpecError
from geostars_core.core.types import ArtifactRef

if TYPE_CHECKING:
    from geostars_core.pipelines.context import ExecutionContext


class InputBinding(BaseModel):
    """Declares a data dependency on an upstream node's in-memory output."""

    model_config = ConfigDict(frozen=True)

    node_id: str = Field(..., min_length=1)
    output_key: str = Field(default="default", min_length=1)
    required: bool = True

    @classmethod
    def from_ref(cls, ref: str, *, required: bool = True) -> InputBinding:
        """Parse ``'<node_id>'`` or ``'<node_id>.<output_key>'`` into an InputBinding."""
        cleaned = ref.strip()
        if not cleaned:
            raise PipelineSpecError("Input binding reference cannot be empty.")
        if "." in cleaned:
            node_id, output_key = cleaned.split(".", maxsplit=1)
            if not node_id or not output_key:
                raise PipelineSpecError(f"Malformed input binding reference: {ref!r}")
            return cls(node_id=node_id, output_key=output_key, required=required)
        return cls(node_id=cleaned, output_key="default", required=required)


@dataclass
class NodeOutput:
    """In-memory and optional materialized outputs produced by a pipeline node.

    ``values`` intentionally holds arbitrary Python objects (for example, lazy
    Google Earth Engine ``ee.Image`` or ``ee.FeatureCollection`` handles) without
    forcing serialization between intermediate DAG steps.
    """

    values: dict[str, Any] = field(default_factory=dict)
    artifacts: dict[str, ArtifactRef] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_value(
        cls,
        value: Any,
        *,
        key: str = "default",
        artifacts: Mapping[str, ArtifactRef] | None = None,
        metadata: Mapping[str, Any] | None = None,
    ) -> NodeOutput:
        """Construct a ``NodeOutput`` wrapping a single value under ``key``."""
        return cls(
            values={key: value},
            artifacts=dict(artifacts) if artifacts else {},
            metadata=dict(metadata) if metadata else {},
        )


class PipelineNode(ABC):
    """Abstract base class for an executable step in a geospatial pipeline DAG."""

    node_type: ClassVar[str] = ""
    description: ClassVar[str] = ""
    params_model: ClassVar[type[BaseModel] | None] = None

    def validate_params(self, params: Mapping[str, Any]) -> Any:
        """Validate node parameters against ``params_model`` if declared."""
        if self.params_model is None:
            return dict(params)
        try:
            return self.params_model.model_validate(dict(params))
        except ValidationError as exc:
            raise PipelineSpecError(
                f"Invalid parameters for node type '{self.node_type}': {exc}"
            ) from exc

    def validate_inputs(self, inputs: Mapping[str, Any]) -> None:  # noqa: B027
        """Optional hook to validate resolved runtime inputs before execution."""

    @abstractmethod
    def execute(
        self,
        context: ExecutionContext,
        inputs: Mapping[str, Any],
        params: Any,
    ) -> NodeOutput:
        """Execute this node synchronously and return its ``NodeOutput``."""


NodeCallable = Callable[["ExecutionContext", Mapping[str, Any], Any], Any]


class FunctionNode(PipelineNode):
    """Adapter turning a plain Python callable into a ``PipelineNode``."""

    def __init__(
        self,
        node_type: str,
        fn: NodeCallable,
        *,
        description: str = "",
        params_model: type[BaseModel] | None = None,
    ) -> None:
        self._node_type = node_type
        self._fn = fn
        self._description = description
        self._params_model = params_model

    @property
    def type_name(self) -> str:
        return self._node_type

    def validate_params(self, params: Mapping[str, Any]) -> Any:
        if self._params_model is None:
            return dict(params)
        try:
            return self._params_model.model_validate(dict(params))
        except ValidationError as exc:
            raise PipelineSpecError(
                f"Invalid parameters for node type '{self._node_type}': {exc}"
            ) from exc

    def execute(
        self,
        context: ExecutionContext,
        inputs: Mapping[str, Any],
        params: Any,
    ) -> NodeOutput:
        result = self._fn(context, inputs, params)
        if isinstance(result, NodeOutput):
            return result
        return NodeOutput.from_value(result)
