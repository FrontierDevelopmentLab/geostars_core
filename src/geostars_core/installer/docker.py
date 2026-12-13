"""Docker build and container-run command construction (stdlib-only)."""

from __future__ import annotations

import os
import shlex
import shutil
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

from geostars_core.core.errors import ContainerError
from geostars_core.installer.manifest import ContainerManifest

DEFAULT_BASE_IMAGE = "geostars-core:base"
BASE_DOCKERFILE_REL = Path("docker/base.Dockerfile")


def build_base_image_cmd(
    repo_root: Path,
    *,
    base_image: str = DEFAULT_BASE_IMAGE,
    python_version: str | None = None,
) -> list[str]:
    """Construct the ``docker build`` command for the shared ``geostars_core`` base image."""
    dockerfile = repo_root / BASE_DOCKERFILE_REL
    if not dockerfile.is_file():
        raise ContainerError(f"Base Dockerfile not found at {dockerfile}.")

    cmd = ["docker", "build", "-f", str(dockerfile)]
    if python_version is not None:
        cmd.extend(["--build-arg", f"PYTHON_VERSION={python_version}"])
    cmd.extend(["-t", base_image, str(repo_root)])
    return cmd


def build_component_image_cmd(
    manifest: ContainerManifest,
    repo_root: Path,
    *,
    base_image: str = DEFAULT_BASE_IMAGE,
) -> list[str] | None:
    """Construct ``docker build`` args for a component if it defines a Dockerfile."""
    if manifest.dockerfile is None:
        return None

    dockerfile_path = manifest.source_dir / manifest.dockerfile
    context_path = (
        repo_root
        if manifest.build_context == "repo_root"
        else (manifest.source_dir / manifest.build_context).resolve()
    )
    if not context_path.is_dir():
        raise ContainerError(
            f"Docker build context '{context_path}' does not exist for '{manifest.name}'."
        )

    return [
        "docker",
        "build",
        "-f",
        str(dockerfile_path),
        "--build-arg",
        f"BASE_IMAGE={base_image}",
        "-t",
        manifest.image,
        str(context_path),
    ]


def resolve_host_path(raw_path: str, *, home_dir: Path | None = None) -> Path:
    """Expand ``~`` and environment variables in a host mount path."""
    if home_dir is not None:
        base_home = home_dir.expanduser().resolve()
        if raw_path == "~":
            return base_home
        if raw_path.startswith("~/"):
            return (base_home / os.path.expandvars(raw_path[2:])).resolve()
    expanded = os.path.expandvars(os.path.expanduser(raw_path))
    return Path(expanded).resolve()


def build_mcp_docker_args(
    manifest: ContainerManifest,
    *,
    workspace_dir: Path | None = None,
    check_host_paths: bool = True,
    home_dir: Path | None = None,
) -> list[str]:
    """Construct ``args`` for ``command: "docker"`` in an agent-agnostic MCP config entry.

    Uses ``docker run -i --rm --init`` (explicitly omitting ``-t`` to preserve
    clean JSON-RPC framing over stdio).
    """
    args: list[str] = ["run", "-i", "--rm", "--init"]
    if manifest.network:
        args.extend(["--network", manifest.network])
    if manifest.workdir:
        args.extend(["-w", manifest.workdir])

    if workspace_dir is not None:
        args.extend(["-v", f"{workspace_dir.resolve()}:{manifest.workdir}"])

    for mount in manifest.mounts:
        host_path = resolve_host_path(mount.host_path, home_dir=home_dir)
        exists = host_path.exists()
        if mount.optional and check_host_paths and not exists:
            continue
        if not mount.optional and check_host_paths and not exists:
            raise ContainerError(
                f"Required mount host path '{host_path}' does not exist for '{manifest.name}'."
            )
        suffix = ":ro" if mount.read_only else ""
        args.extend(["-v", f"{host_path}:{mount.container_path}{suffix}"])

    for env_var in manifest.env_passthrough:
        args.extend(["-e", env_var])

    for file_var in manifest.env_file_mounts:
        raw_file = os.environ.get(file_var)
        if raw_file:
            host_file = resolve_host_path(raw_file, home_dir=home_dir)
            if host_file.is_file():
                container_secret = f"/run/geostars_secrets/{file_var}"
                args.extend(["-v", f"{host_file}:{container_secret}:ro"])
                args.extend(["-e", f"{file_var}={container_secret}"])

    args.append(manifest.image)
    args.extend(manifest.mcp_command)
    return args


def run_docker_command(cmd: Sequence[str], *, dry_run: bool = False) -> None:
    """Execute a Docker CLI command, or log it to stderr when ``dry_run`` is enabled."""
    rendered = " ".join(shlex.quote(part) for part in cmd)
    if dry_run:
        print(f"[dry-run] {rendered}", file=sys.stderr)
        return

    if shutil.which("docker") is None:
        raise ContainerError(
            "Docker executable not found on PATH. Install Docker before running the installer."
        )

    print(f"[docker] {rendered}", file=sys.stderr)
    proc_env: dict[str, str] | None = None
    if len(cmd) >= 2 and cmd[0] == "docker" and cmd[1] == "build":
        proc_env = dict(os.environ)
        proc_env.setdefault("DOCKER_BUILDKIT", "1")
    try:
        subprocess.run(list(cmd), check=True, env=proc_env)
    except subprocess.CalledProcessError as exc:
        raise ContainerError(
            f"Docker command failed with exit code {exc.returncode}: {rendered}"
        ) from exc
