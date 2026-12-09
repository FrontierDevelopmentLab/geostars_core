"""Core shared primitives for geostars_core.

Note: This package intentionally avoids eager third-party imports in ``__init__``
so stdlib-only subpackages (such as ``geostars_core.skills`` and
``geostars_core.installer``) can import errors, logging, and registries on a
host without third-party dependencies installed.
"""

from __future__ import annotations

from geostars_core.core.errors import (
    ContainerError,
    CycleDetectedError,
    GeoStarsError,
    NodeExecutionError,
    PipelineError,
    PipelineSpecError,
    RegistryError,
    SkillSpecError,
    ValidationConfigError,
)
from geostars_core.core.logging import configure_stderr_logging
from geostars_core.core.registry import ComponentRegistry

__all__ = [
    "ComponentRegistry",
    "ContainerError",
    "CycleDetectedError",
    "GeoStarsError",
    "NodeExecutionError",
    "PipelineError",
    "PipelineSpecError",
    "RegistryError",
    "SkillSpecError",
    "ValidationConfigError",
    "configure_stderr_logging",
]
