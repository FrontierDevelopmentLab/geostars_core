"""Container manifest (container.toml) models and component discovery (stdlib-only)."""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import Any

from geostars_core.core.errors import ContainerError
from geostars_core.skills.loader import validate_skill_dir

COMPONENT_NAME_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
COMMAND_NAME_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
ENV_VAR_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
MANIFEST_FILENAME = "container.toml"


class ComponentKind(StrEnum):
    """Supported containerized component types."""

    SKILL = "skill"
    MCP_SERVER = "mcp_server"


@dataclass(frozen=True)
class MountSpec:
    """Host-to-container bind mount specification."""

    host_path: str
    container_path: str
    read_only: bool = False
    optional: bool = False

    @classmethod
    def parse(cls, spec: str, *, optional: bool = False) -> MountSpec:
        """Parse ``'host_path:container_path[:ro|rw]'`` into a ``MountSpec``."""
        parts = spec.split(":")
        if len(parts) not in {2, 3}:
            raise ContainerError(
                f"Invalid mount spec {spec!r}. Expected 'host_path:container_path[:ro|rw]'."
            )
        host_path = parts[0].strip()
        container_path = parts[1].strip()
        if not host_path or not container_path:
            raise ContainerError(
                f"Mount spec {spec!r} must have non-empty host and container paths."
            )
        if not container_path.startswith("/"):
            raise ContainerError(
                f"Mount container path {container_path!r} must be an absolute path."
            )

        read_only = False
        if len(parts) == 3:
            mode = parts[2].strip().lower()
            if mode == "ro":
                read_only = True
            elif mode == "rw":
                read_only = False
            else:
                raise ContainerError(
                    f"Unsupported mount mode {parts[2]!r} in {spec!r}. Expected 'ro' or 'rw'."
                )
        return cls(
            host_path=host_path,
            container_path=container_path,
            read_only=read_only,
            optional=optional,
        )


@dataclass(frozen=True)
class ContainerManifest:
    """Parsed ``container.toml`` manifest for a containerized skill or MCP server."""

    kind: ComponentKind
    name: str
    source_dir: Path
    image: str
    dockerfile: str | None = None
    build_context: str = "."
    workdir: str = "/workspace"
    mount_cwd: bool = False
    network: str = "bridge"
    env_passthrough: tuple[str, ...] = ()
    env_file_mounts: tuple[str, ...] = ()
    mounts: tuple[MountSpec, ...] = ()
    commands: dict[str, tuple[str, ...]] = field(default_factory=dict)
    mcp_command: tuple[str, ...] = ()


def load_container_manifest(
    component_dir: Path | str,
    *,
    expected_kind: ComponentKind | None = None,
) -> ContainerManifest:
    """Load and validate ``container.toml`` inside ``component_dir``."""
    root = Path(component_dir).resolve()
    manifest_path = root / MANIFEST_FILENAME
    if not manifest_path.is_file():
        raise ContainerError(
            f"Component directory '{root.name}' is missing required {MANIFEST_FILENAME}."
        )

    try:
        data = tomllib.loads(manifest_path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        raise ContainerError(f"Failed to parse {manifest_path}: {exc}") from exc

    component_sec = _require_table(data, "component", manifest_path)
    raw_kind = component_sec.get("kind")
    if not isinstance(raw_kind, str):
        raise ContainerError(
            f"Invalid component.kind {raw_kind!r} in {manifest_path}. "
            f"Expected one of {[k.value for k in ComponentKind]}."
        )
    try:
        kind = ComponentKind(raw_kind)
    except ValueError as exc:
        raise ContainerError(
            f"Invalid component.kind {raw_kind!r} in {manifest_path}. "
            f"Expected one of {[k.value for k in ComponentKind]}."
        ) from exc

    if expected_kind is not None and kind != expected_kind:
        raise ContainerError(
            f"{manifest_path} declares kind={kind.value!r}, expected {expected_kind.value!r}."
        )

    name = component_sec.get("name")
    if not isinstance(name, str) or not COMPONENT_NAME_PATTERN.match(name):
        raise ContainerError(
            f"component.name ({name!r}) in {manifest_path} must match "
            f"{COMPONENT_NAME_PATTERN.pattern}."
        )
    if name != root.name:
        raise ContainerError(
            f"component.name ({name!r}) in {manifest_path} must match "
            f"directory name ({root.name!r})."
        )

    docker_sec = _require_table(data, "docker", manifest_path)
    image = docker_sec.get("image")
    if not isinstance(image, str) or not image.strip():
        raise ContainerError(f"docker.image must be a non-empty string in {manifest_path}.")

    dockerfile = docker_sec.get("dockerfile")
    if dockerfile is not None:
        if not isinstance(dockerfile, str) or not dockerfile.strip():
            raise ContainerError(
                f"docker.dockerfile must be a non-empty string in {manifest_path}."
            )
        dockerfile_path = root / dockerfile
        if not dockerfile_path.is_file():
            raise ContainerError(
                f"Configured Dockerfile '{dockerfile}' not found in {root}."
            )

    build_context = docker_sec.get("context", ".")
    if not isinstance(build_context, str) or not build_context.strip():
        raise ContainerError(f"docker.context must be a non-empty string in {manifest_path}.")

    workdir = docker_sec.get("workdir", "/workspace")
    if not isinstance(workdir, str) or not workdir.startswith("/"):
        raise ContainerError(f"docker.workdir must be an absolute path in {manifest_path}.")

    default_mount_cwd = kind == ComponentKind.SKILL
    mount_cwd = docker_sec.get("mount_cwd", default_mount_cwd)
    if not isinstance(mount_cwd, bool):
        raise ContainerError(f"docker.mount_cwd must be a boolean in {manifest_path}.")

    network = docker_sec.get("network", "bridge")
    if not isinstance(network, str) or not network.strip():
        raise ContainerError(f"docker.network must be a non-empty string in {manifest_path}.")

    env_sec = _optional_table(data, "env", manifest_path)
    raw_passthrough = env_sec.get("passthrough", [])
    if not isinstance(raw_passthrough, list) or not all(
        isinstance(v, str) and ENV_VAR_PATTERN.match(v) for v in raw_passthrough
    ):
        raise ContainerError(
            f"env.passthrough must be a list of valid environment variable names "
            f"in {manifest_path}."
        )

    raw_file_mounts = env_sec.get("file_mounts", [])
    if not isinstance(raw_file_mounts, list) or not all(
        isinstance(v, str) and ENV_VAR_PATTERN.match(v) for v in raw_file_mounts
    ):
        raise ContainerError(
            f"env.file_mounts must be a list of valid environment variable names "
            f"in {manifest_path}."
        )

    mounts_sec = _optional_table(data, "mounts", manifest_path)
    mounts: list[MountSpec] = []
    required_mounts = _require_str_list(
        mounts_sec.get("required", []), "mounts.required", manifest_path
    )
    for raw_mount in required_mounts:
        mounts.append(MountSpec.parse(raw_mount, optional=False))
    optional_mounts = _require_str_list(
        mounts_sec.get("optional", []), "mounts.optional", manifest_path
    )
    for raw_mount in optional_mounts:
        mounts.append(MountSpec.parse(raw_mount, optional=True))

    commands: dict[str, tuple[str, ...]] = {}
    mcp_command: tuple[str, ...] = ()

    if kind == ComponentKind.SKILL:
        cmd_sec = _optional_table(data, "commands", manifest_path)
        for cmd_name, argv in cmd_sec.items():
            if not COMMAND_NAME_PATTERN.match(cmd_name):
                raise ContainerError(
                    f"Invalid skill command name {cmd_name!r} in {manifest_path}."
                )
            argv_list = _require_str_list(argv, f"commands.{cmd_name}", manifest_path)
            if not argv_list:
                raise ContainerError(
                    f"commands.{cmd_name} in {manifest_path} cannot be empty."
                )
            commands[cmd_name] = tuple(argv_list)
    else:
        mcp_sec = _optional_table(data, "mcp", manifest_path)
        if "command" in mcp_sec:
            mcp_command = tuple(
                _require_str_list(mcp_sec["command"], "mcp.command", manifest_path)
            )

    return ContainerManifest(
        kind=kind,
        name=name,
        source_dir=root,
        image=image.strip(),
        dockerfile=dockerfile.strip() if isinstance(dockerfile, str) else None,
        build_context=build_context.strip(),
        workdir=workdir,
        mount_cwd=mount_cwd,
        network=network.strip(),
        env_passthrough=tuple(raw_passthrough),
        env_file_mounts=tuple(raw_file_mounts),
        mounts=tuple(mounts),
        commands=commands,
        mcp_command=mcp_command,
    )


def discover_components(repo_root: Path | str) -> list[ContainerManifest]:
    """Discover and validate all containerized skills and MCP servers under ``repo_root``."""
    root = Path(repo_root).resolve()
    discovered: list[ContainerManifest] = []

    skills_dir = root / "skills"
    if skills_dir.is_dir():
        for entry in sorted(skills_dir.iterdir(), key=lambda p: p.name):
            if not entry.is_dir() or entry.name.startswith((".", "_")):
                continue
            validate_skill_dir(entry)
            discovered.append(load_container_manifest(entry, expected_kind=ComponentKind.SKILL))

    mcp_dir = root / "mcp_servers"
    if mcp_dir.is_dir():
        for entry in sorted(mcp_dir.iterdir(), key=lambda p: p.name):
            if not entry.is_dir() or entry.name.startswith((".", "_")):
                continue
            discovered.append(
                load_container_manifest(entry, expected_kind=ComponentKind.MCP_SERVER)
            )

    return discovered


def _require_table(data: dict[str, Any], key: str, path: Path) -> dict[str, Any]:
    val = data.get(key)
    if not isinstance(val, dict):
        raise ContainerError(f"Missing or invalid [{key}] table in {path}.")
    return val


def _optional_table(data: dict[str, Any], key: str, path: Path) -> dict[str, Any]:
    val = data.get(key)
    if val is None:
        return {}
    if not isinstance(val, dict):
        raise ContainerError(f"[{key}] must be a TOML table in {path}.")
    return val


def _require_str_list(value: Any, field_name: str, path: Path) -> list[str]:
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise ContainerError(f"{field_name} must be a list of strings in {path}.")
    return value
