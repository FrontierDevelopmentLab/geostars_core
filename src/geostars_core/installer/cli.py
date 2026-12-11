"""Interactive & shortcut CLI installer for containerized skills and local MCP servers."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import stat
import sys
import tempfile
import tomllib
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any, TextIO

from geostars_core.core.errors import ContainerError, GeoStarsError
from geostars_core.installer.agents import (
    AGENT_CHOICES,
    InstallScope,
    MCPConfigFormat,
    prompt_install_targets,
)
from geostars_core.installer.docker import (
    DEFAULT_BASE_IMAGE,
    build_base_image_cmd,
    build_component_image_cmd,
    build_mcp_docker_args,
    run_docker_command,
)
from geostars_core.installer.eve_setup import (
    EVEAccessCheckResult,
    ensure_eve_access,
)
from geostars_core.installer.gee_setup import (
    GEEAccessCheckResult,
    ensure_gee_access,
)
from geostars_core.installer.manifest import (
    ComponentKind,
    ContainerManifest,
    discover_components,
)
from geostars_core.installer.wrappers import render_skill_command_wrapper

SKILL_PAYLOAD_DIRS = ("references", "assets")
OPENCODE_SCHEMA_URL = "https://opencode.ai/config.json"
_TOML_BARE_KEY_RE = re.compile(r"^[A-Za-z0-9_-]+$")
_TOML_SECTION_HEADER_RE = re.compile(r"^\s*\[(.+)\]\s*(?:#.*)?$")


def install_skill(
    manifest: ContainerManifest,
    skills_dir: Path,
    *,
    dry_run: bool = False,
) -> Path:
    """Install an agentskills.io skill payload and container-executing command wrappers."""
    if manifest.kind != ComponentKind.SKILL:
        raise ContainerError(f"Expected a skill manifest, got {manifest.kind.value!r}.")

    dest_dir = skills_dir.expanduser().resolve() / manifest.name
    if dry_run:
        print(f"[dry-run] install skill '{manifest.name}' -> {dest_dir}", file=sys.stderr)
        for cmd_name in sorted(manifest.commands):
            print(
                f"[dry-run]   wrapper: {dest_dir / 'scripts' / cmd_name}",
                file=sys.stderr,
            )
        return dest_dir

    dest_dir.parent.mkdir(parents=True, exist_ok=True)
    if dest_dir.exists():
        shutil.rmtree(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)

    shutil.copy2(manifest.source_dir / "SKILL.md", dest_dir / "SKILL.md")

    for subdir in SKILL_PAYLOAD_DIRS:
        src_sub = manifest.source_dir / subdir
        if src_sub.is_dir():
            shutil.copytree(src_sub, dest_dir / subdir)

    if manifest.commands:
        scripts_dir = dest_dir / "scripts"
        scripts_dir.mkdir(parents=True, exist_ok=True)
        for cmd_name, argv in sorted(manifest.commands.items()):
            wrapper_path = scripts_dir / cmd_name
            wrapper_path.write_text(
                render_skill_command_wrapper(manifest, cmd_name, argv),
                encoding="utf-8",
            )
            current_mode = wrapper_path.stat().st_mode
            wrapper_path.chmod(current_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    print(f"[installed] skill '{manifest.name}' -> {dest_dir}", file=sys.stderr)
    return dest_dir


def build_mcp_config_entries(
    manifests: Sequence[ContainerManifest],
    *,
    workspace_dir: Path | None = None,
    check_host_paths: bool = True,
    mcp_format: MCPConfigFormat = MCPConfigFormat.JSON,
    home_dir: Path | None = None,
) -> dict[str, dict[str, Any]]:
    """Build standard MCP server config entries executing each server inside Docker."""
    entries: dict[str, dict[str, Any]] = {}
    for manifest in manifests:
        if manifest.kind != ComponentKind.MCP_SERVER:
            raise ContainerError(
                f"Expected an mcp_server manifest, got {manifest.kind.value!r}."
            )
        docker_args = build_mcp_docker_args(
            manifest,
            workspace_dir=workspace_dir,
            check_host_paths=check_host_paths,
            home_dir=home_dir,
        )
        if mcp_format == MCPConfigFormat.OPENCODE_JSON:
            entries[manifest.name] = {
                "type": "local",
                "command": ["docker", *docker_args],
                "enabled": True,
            }
        else:
            entries[manifest.name] = {
                "command": "docker",
                "args": docker_args,
            }
    return entries


def merge_mcp_config(
    config_path: Path,
    entries: Mapping[str, dict[str, Any]],
    *,
    config_key: str = "mcpServers",
    schema_url: str | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Merge containerized MCP server entries into a JSON config file atomically."""
    resolved = config_path.expanduser().resolve()
    existing: dict[str, Any] = {}

    if resolved.exists():
        try:
            loaded = json.loads(resolved.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ContainerError(
                f"Existing MCP config '{resolved}' is not valid JSON: {exc}"
            ) from exc
        if not isinstance(loaded, dict):
            raise ContainerError(f"Existing MCP config '{resolved}' root must be a JSON object.")
        existing = loaded

    servers = existing.get(config_key)
    if servers is None:
        servers = {}
    elif not isinstance(servers, dict):
        raise ContainerError(
            f"Key '{config_key}' in '{resolved}' must be a JSON object."
        )

    merged_servers = dict(servers)
    merged_servers.update(entries)
    merged: dict[str, Any] = {}
    if schema_url and "$schema" not in existing:
        merged["$schema"] = schema_url
    merged.update(existing)
    merged[config_key] = merged_servers

    if dry_run:
        print(f"[dry-run] merge {len(entries)} MCP server(s) into {resolved}", file=sys.stderr)
        return merged

    _atomic_write_text(resolved, json.dumps(merged, indent=2) + "\n")
    print(f"[installed] merged {len(entries)} MCP server(s) -> {resolved}", file=sys.stderr)
    return merged


def merge_mcp_toml_config(
    config_path: Path,
    entries: Mapping[str, dict[str, Any]],
    *,
    config_key: str = "mcp_servers",
    dry_run: bool = False,
) -> str:
    """Merge containerized MCP server entries into a TOML config file (e.g., Codex CLI)."""
    resolved = config_path.expanduser().resolve()
    existing_text = ""
    if resolved.exists():
        existing_text = resolved.read_text(encoding="utf-8")
        try:
            tomllib.loads(existing_text)
        except tomllib.TOMLDecodeError as exc:
            raise ContainerError(
                f"Existing MCP TOML config '{resolved}' is invalid TOML: {exc}"
            ) from exc

    target_headers = {
        f"{config_key}.{name}" for name in entries
    } | {
        f'{config_key}."{name}"' for name in entries
    }

    kept_lines: list[str] = []
    skipping = False
    for line in existing_text.splitlines():
        header_match = _TOML_SECTION_HEADER_RE.match(line)
        if header_match is not None:
            header_name = header_match.group(1).strip()
            skipping = header_name in target_headers or any(
                header_name.startswith(f"{h}.") for h in target_headers
            )
        if not skipping:
            kept_lines.append(line)

    base = "\n".join(kept_lines).rstrip()
    rendered_blocks = [
        _render_toml_mcp_section(config_key, name, spec) for name, spec in entries.items()
    ]
    pieces = [p for p in [base, *rendered_blocks] if p]
    final_text = "\n\n".join(pieces) + "\n"

    # Self-verify resulting TOML parses cleanly before mutating disk
    try:
        tomllib.loads(final_text)
    except tomllib.TOMLDecodeError as exc:  # pragma: no cover - defensive guard
        raise ContainerError(f"Generated invalid TOML for '{resolved}': {exc}") from exc

    if dry_run:
        print(
            f"[dry-run] merge {len(entries)} MCP server(s) into TOML {resolved}",
            file=sys.stderr,
        )
        return final_text

    _atomic_write_text(resolved, final_text)
    print(f"[installed] merged {len(entries)} MCP server(s) -> {resolved}", file=sys.stderr)
    return final_text


def _render_toml_mcp_section(config_key: str, name: str, spec: Mapping[str, Any]) -> str:
    key_part = name if _TOML_BARE_KEY_RE.match(name) else json.dumps(name)
    cmd_val = json.dumps(str(spec["command"]))
    args_val = json.dumps([str(a) for a in spec.get("args", ())])
    return f"[{config_key}.{key_part}]\ncommand = {cmd_val}\nargs = {args_val}"


def _atomic_write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=".geostars_cfg_", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def filter_components(
    components: Sequence[ContainerManifest],
    *,
    kind: str = "all",
    only: Sequence[str] = (),
) -> list[ContainerManifest]:
    """Filter discovered components by kind and optional explicit name list."""
    selected = list(components)
    if kind == "skills":
        selected = [c for c in selected if c.kind == ComponentKind.SKILL]
    elif kind == "mcp":
        selected = [c for c in selected if c.kind == ComponentKind.MCP_SERVER]

    if only:
        requested = {token.strip() for raw in only for token in raw.split(",") if token.strip()}
        available = {c.name for c in selected}
        missing = sorted(requested - available)
        if missing:
            raise ContainerError(
                f"Unknown component(s) requested via --only: {', '.join(missing)}."
            )
        selected = [c for c in selected if c.name in requested]

    return selected


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="geostars-install",
        description=(
            "Build local Docker images for geostars_core skills and MCP servers "
            "and install them for your chosen coding agent (global or project-local)."
        ),
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=None,
        help="Repository root containing docker/, skills/, and mcp_servers/.",
    )
    parser.add_argument(
        "--agent",
        choices=list(AGENT_CHOICES),
        default=None,
        help="Target coding agent shortcut (prompts interactively if omitted).",
    )
    parser.add_argument(
        "--scope",
        choices=[s.value for s in InstallScope],
        default=None,
        help="Installation scope: global or local (prompts interactively if omitted).",
    )
    parser.add_argument(
        "--project-dir",
        type=Path,
        default=None,
        help="Target project directory for project-local installation (prompts if omitted).",
    )
    parser.add_argument(
        "--workspace-dir",
        type=Path,
        default=None,
        help="Optional host workspace directory mounted into MCP server containers.",
    )
    parser.add_argument(
        "--kind",
        choices=["all", "skills", "mcp"],
        default="all",
        help="Which component types to process (default: all).",
    )
    parser.add_argument(
        "--only",
        action="append",
        default=[],
        help="Install only specific component name(s) (repeatable or comma-separated).",
    )
    parser.add_argument(
        "--base-image",
        default=DEFAULT_BASE_IMAGE,
        help=f"Tag for the locally built geostars_core base image (default: {DEFAULT_BASE_IMAGE}).",
    )
    parser.add_argument(
        "--python-version",
        default=None,
        help="Optional PYTHON_VERSION build-arg override for docker/base.Dockerfile.",
    )
    parser.add_argument(
        "--no-build",
        action="store_true",
        help="Skip building Docker images locally.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print planned actions without running Docker or modifying files.",
    )
    parser.add_argument(
        "--skip-gee-check",
        action="store_true",
        help="Skip Google Earth Engine access check and interactive credential setup.",
    )
    parser.add_argument(
        "--skip-eve-check",
        action="store_true",
        help="Skip ESA EVE API access check and interactive credential setup.",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        dest="list_only",
        help="List discovered skills and MCP servers and exit.",
    )
    return parser


def _default_repo_root() -> Path:
    candidate = Path(__file__).resolve().parents[3]
    if (candidate / "pyproject.toml").is_file():
        return candidate
    return Path.cwd().resolve()


def main(
    argv: Sequence[str] | None = None,
    *,
    input_fn: Callable[[str], str] | None = None,
    secret_input_fn: Callable[[str], str] | None = None,
    home_dir: Path | None = None,
    cwd: Path | None = None,
    prompt_out: TextIO | None = None,
    env: Mapping[str, str] | None = None,
    gee_probe_fn: Callable[..., GEEAccessCheckResult] | None = None,
    eve_probe_fn: Callable[..., EVEAccessCheckResult] | None = None,
) -> int:
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)

    try:
        repo_root = (args.repo_root or _default_repo_root()).resolve()
        all_components = discover_components(repo_root)
        selected = filter_components(all_components, kind=args.kind, only=args.only)

        if args.list_only:
            payload = {
                "skills": [c.name for c in selected if c.kind == ComponentKind.SKILL],
                "mcp_servers": [c.name for c in selected if c.kind == ComponentKind.MCP_SERVER],
            }
            print(json.dumps(payload, indent=2))
            return 0

        targets = prompt_install_targets(
            agent=args.agent,
            scope=args.scope,
            project_dir=args.project_dir,
            cwd=cwd,
            home_dir=home_dir,
            input_fn=input_fn,
            out=prompt_out,
        )
        print(
            f"[target] agent={targets.agent_name} scope={targets.scope.value} "
            f"skills_dir={targets.skills_dir} "
            f"mcp_config={targets.mcp_config or 'stdout'}",
            file=sys.stderr,
        )

        if not args.no_build:
            base_cmd = build_base_image_cmd(
                repo_root,
                base_image=args.base_image,
                python_version=args.python_version,
            )
            run_docker_command(base_cmd, dry_run=args.dry_run)
            for comp in selected:
                comp_cmd = build_component_image_cmd(comp, repo_root, base_image=args.base_image)
                if comp_cmd is not None:
                    run_docker_command(comp_cmd, dry_run=args.dry_run)

        ensure_gee_access(
            components=selected,
            home_dir=home_dir,
            env=env,
            dry_run=args.dry_run,
            skip_check=args.skip_gee_check,
            input_fn=input_fn,
            secret_input_fn=secret_input_fn,
            probe_fn=gee_probe_fn,
            out=prompt_out,
        )

        ensure_eve_access(
            components=selected,
            home_dir=home_dir,
            env=env,
            dry_run=args.dry_run,
            skip_check=args.skip_eve_check,
            input_fn=input_fn,
            secret_input_fn=secret_input_fn,
            probe_fn=eve_probe_fn,
            out=prompt_out,
        )

        skills = [c for c in selected if c.kind == ComponentKind.SKILL]
        mcp_servers = [c for c in selected if c.kind == ComponentKind.MCP_SERVER]

        for skill in skills:
            install_skill(skill, targets.skills_dir, dry_run=args.dry_run)

        if mcp_servers:
            effective_workspace = args.workspace_dir or targets.project_dir
            entries = build_mcp_config_entries(
                mcp_servers,
                workspace_dir=effective_workspace,
                check_host_paths=not args.dry_run,
                mcp_format=targets.mcp_format,
                home_dir=home_dir,
            )
            if targets.mcp_config is not None:
                if targets.mcp_format == MCPConfigFormat.TOML:
                    merge_mcp_toml_config(
                        targets.mcp_config,
                        entries,
                        config_key=targets.mcp_config_key,
                        dry_run=args.dry_run,
                    )
                else:
                    schema_url = (
                        OPENCODE_SCHEMA_URL
                        if targets.mcp_format == MCPConfigFormat.OPENCODE_JSON
                        else None
                    )
                    merge_mcp_config(
                        targets.mcp_config,
                        entries,
                        config_key=targets.mcp_config_key,
                        schema_url=schema_url,
                        dry_run=args.dry_run,
                    )
            else:
                print(json.dumps({targets.mcp_config_key: entries}, indent=2))

        if not selected:
            print(
                "[info] No skills or MCP servers found under skills/ or mcp_servers/. "
                "Base image build step completed.",
                file=sys.stderr,
            )
        return 0
    except GeoStarsError as exc:
        print(f"[error] {exc}", file=sys.stderr)
        return 1
