"""Structured exception hierarchy for geostars_core (stdlib-only)."""

from __future__ import annotations


class GeoStarsError(Exception):
    """Base exception for all geostars_core errors."""


class RegistryError(GeoStarsError):
    """Raised when registering or resolving a component fails."""


class PipelineError(GeoStarsError):
    """Base exception for pipeline specification and execution errors."""


class PipelineSpecError(PipelineError):
    """Raised when a pipeline DAG specification is structurally or semantically invalid."""


class CycleDetectedError(PipelineSpecError):
    """Raised when a cycle is detected in a pipeline DAG."""

    def __init__(self, cycle: tuple[str, ...]) -> None:
        self.cycle = cycle
        cycle_repr = " -> ".join(cycle)
        super().__init__(f"Cycle detected in pipeline DAG: {cycle_repr}")


class NodeExecutionError(PipelineError):
    """Raised when a pipeline node fails during execution."""

    def __init__(
        self,
        node_id: str,
        node_type: str,
        message: str,
        *,
        original_error: Exception | None = None,
    ) -> None:
        self.node_id = node_id
        self.node_type = node_type
        self.original_error = original_error
        super().__init__(f"Node '{node_id}' ({node_type}) failed: {message}")


class ValidationConfigError(GeoStarsError):
    """Raised when answer validation components are misconfigured."""


class SkillSpecError(GeoStarsError):
    """Raised when a skill directory violates the agentskills.io specification."""

    def __init__(self, message: str, *, errors: tuple[str, ...] = ()) -> None:
        self.errors = errors
        super().__init__(message)


class ContainerError(GeoStarsError):
    """Raised when container manifest parsing, Docker builds, or installation fails."""
