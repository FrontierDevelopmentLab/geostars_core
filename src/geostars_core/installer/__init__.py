"""Container manifest, coding-agent targets, and Docker installer (stdlib-only)."""

from __future__ import annotations

from geostars_core.installer.agents import (
    AGENT_CHOICES,
    AGENT_TARGETS,
    AGENT_TARGETS_BY_ID,
    AgentTarget,
    InstallScope,
    MCPConfigFormat,
    ResolvedInstallTargets,
    get_agent_target,
    prompt_install_targets,
    resolve_agent_targets,
)
from geostars_core.installer.cli import (
    build_mcp_config_entries,
    filter_components,
    install_skill,
    main,
    merge_mcp_config,
    merge_mcp_toml_config,
)
from geostars_core.installer.docker import (
    BASE_DOCKERFILE_REL,
    DEFAULT_BASE_IMAGE,
    build_base_image_cmd,
    build_component_image_cmd,
    build_mcp_docker_args,
    run_docker_command,
)
from geostars_core.installer.manifest import (
    MANIFEST_FILENAME,
    ComponentKind,
    ContainerManifest,
    MountSpec,
    discover_components,
    load_container_manifest,
)
from geostars_core.installer.wrappers import render_skill_command_wrapper

__all__ = [
    "AGENT_CHOICES",
    "AGENT_TARGETS",
    "AGENT_TARGETS_BY_ID",
    "BASE_DOCKERFILE_REL",
    "DEFAULT_BASE_IMAGE",
    "MANIFEST_FILENAME",
    "AgentTarget",
    "ComponentKind",
    "ContainerManifest",
    "InstallScope",
    "MCPConfigFormat",
    "MountSpec",
    "ResolvedInstallTargets",
    "build_base_image_cmd",
    "build_component_image_cmd",
    "build_mcp_config_entries",
    "build_mcp_docker_args",
    "discover_components",
    "filter_components",
    "get_agent_target",
    "install_skill",
    "load_container_manifest",
    "main",
    "merge_mcp_config",
    "merge_mcp_toml_config",
    "prompt_install_targets",
    "render_skill_command_wrapper",
    "resolve_agent_targets",
    "run_docker_command",
]
