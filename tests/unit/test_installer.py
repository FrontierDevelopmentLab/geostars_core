"""Unit tests for container.toml manifests, Docker builders, wrappers, and MCP config merge."""

from __future__ import annotations

import io
import json
import subprocess
import tomllib
from pathlib import Path

import pytest

from geostars_core.core.errors import ContainerError
from geostars_core.installer import (
    AGENT_CHOICES,
    ComponentKind,
    InstallScope,
    MCPConfigFormat,
    MountSpec,
    build_base_image_cmd,
    build_component_image_cmd,
    build_mcp_docker_args,
    discover_components,
    load_container_manifest,
    merge_mcp_config,
    merge_mcp_toml_config,
    prompt_install_targets,
    render_skill_command_wrapper,
    resolve_agent_targets,
)
from geostars_core.installer.cli import build_parser


def test_mount_spec_parsing() -> None:
    m1 = MountSpec.parse("~/.config/ee:/root/.config/ee:ro", optional=True)
    assert m1 == MountSpec("~/.config/ee", "/root/.config/ee", read_only=True, optional=True)

    m2 = MountSpec.parse("/data:/data")
    assert m2.read_only is False

    with pytest.raises(ContainerError, match="absolute path"):
        MountSpec.parse("/data:relative/path")

    with pytest.raises(ContainerError, match="Unsupported mount mode"):
        MountSpec.parse("/data:/data:invalid")


def test_discover_and_docker_commands(sample_component_repo: Path) -> None:
    components = discover_components(sample_component_repo)
    assert [(c.kind, c.name) for c in components] == [
        (ComponentKind.SKILL, "ndvi-demo"),
        (ComponentKind.MCP_SERVER, "gee-demo"),
    ]

    base_cmd = build_base_image_cmd(sample_component_repo, python_version="3.12")
    expected_dockerfile = str(sample_component_repo / "docker/base.Dockerfile")
    assert base_cmd[:4] == ["docker", "build", "-f", expected_dockerfile]
    assert "PYTHON_VERSION=3.12" in base_cmd

    skill_manifest, mcp_manifest = components
    skill_build = build_component_image_cmd(skill_manifest, sample_component_repo)
    assert skill_build is not None
    assert "geostars-skill-ndvi-demo:latest" in skill_build

    mcp_args = build_mcp_docker_args(
        mcp_manifest,
        workspace_dir=sample_component_repo,
        check_host_paths=True,
    )
    assert mcp_args[:4] == ["run", "-i", "--rm", "--init"]
    assert "-t" not in mcp_args
    assert "-it" not in mcp_args
    assert "-e" in mcp_args
    assert "EARTHENGINE_PROJECT" in mcp_args
    assert mcp_args[-5:] == [
        "geostars-mcp-gee-demo:latest",
        "python",
        "/app/server.py",
        "--transport",
        "stdio",
    ]


def test_render_skill_wrapper_is_valid_bash(sample_component_repo: Path, tmp_path: Path) -> None:
    manifest = load_container_manifest(sample_component_repo / "skills" / "ndvi-demo")
    script = render_skill_command_wrapper(manifest, "compute", manifest.commands["compute"])

    assert script.startswith("#!/usr/bin/env bash")
    assert 'docker_args+=(-v "${PWD}:/workspace")' in script
    assert 'if [ -e "${HOME}/.config/earthengine" ]; then' in script
    assert 'if [ -n "${EARTHENGINE_PROJECT+x}" ]; then' in script
    assert 'exec docker "${docker_args[@]}"' in script

    script_file = tmp_path / "compute"
    script_file.write_text(script, encoding="utf-8")
    proc = subprocess.run(["bash", "-n", str(script_file)], capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr


def test_merge_mcp_config_preserves_existing_entries(tmp_path: Path) -> None:
    cfg_path = tmp_path / "mcp.json"
    cfg_path.write_text(
        json.dumps(
            {
                "otherSetting": True,
                "mcpServers": {"existing": {"command": "echo", "args": ["hi"]}},
            }
        ),
        encoding="utf-8",
    )

    merged = merge_mcp_config(
        cfg_path,
        {"gee-demo": {"command": "docker", "args": ["run", "-i", "--rm", "img"]}},
    )
    assert merged["otherSetting"] is True
    assert "existing" in merged["mcpServers"]
    assert "gee-demo" in merged["mcpServers"]

    persisted = json.loads(cfg_path.read_text(encoding="utf-8"))
    assert persisted == merged


def test_file_mounts_in_manifest_and_wrapper(tmp_path: Path) -> None:
    skill_dir = tmp_path / "sec-skill"
    skill_dir.mkdir()
    (skill_dir / "container.toml").write_text(
        '[component]\nkind = "skill"\nname = "sec-skill"\n\n'
        '[docker]\nimage = "img:latest"\n\n'
        '[env]\npassthrough = ["GEE_PROJECT"]\n'
        'file_mounts = ["GOOGLE_APPLICATION_CREDENTIALS"]\n\n'
        '[commands]\nrun = ["python", "-m", "demo"]\n',
        encoding="utf-8",
    )
    manifest = load_container_manifest(skill_dir)
    assert manifest.env_file_mounts == ("GOOGLE_APPLICATION_CREDENTIALS",)

    script = render_skill_command_wrapper(manifest, "run", manifest.commands["run"])
    assert "/run/geostars_secrets/GOOGLE_APPLICATION_CREDENTIALS:ro" in script
    expected_env = (
        "GOOGLE_APPLICATION_CREDENTIALS=/run/geostars_secrets/GOOGLE_APPLICATION_CREDENTIALS"
    )
    assert expected_env in script

    script_file = tmp_path / "run"
    script_file.write_text(script, encoding="utf-8")
    proc = subprocess.run(["bash", "-n", str(script_file)], capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr


def test_agent_targets_and_interactive_prompt_resolution(tmp_path: Path) -> None:
    assert AGENT_CHOICES == ("antigravity", "claude", "codex", "cursor", "opencode", "generic")
    assert "gemini" not in AGENT_CHOICES

    home = tmp_path / "home"
    proj = tmp_path / "proj"

    ag_global = resolve_agent_targets("antigravity", InstallScope.GLOBAL, home_dir=home)
    assert ag_global.skills_dir == (home / ".gemini/config/skills").resolve()
    assert ag_global.mcp_config == (home / ".gemini/config/mcp_config.json").resolve()
    assert ag_global.mcp_format == MCPConfigFormat.JSON

    ag_local = resolve_agent_targets("antigravity", InstallScope.LOCAL, project_dir=proj)
    assert ag_local.skills_dir == (proj / ".agents/skills").resolve()
    assert ag_local.mcp_config is None
    assert ag_local.mcp_format == MCPConfigFormat.STDOUT_JSON

    claude_local = resolve_agent_targets("claude", "local", project_dir=proj)
    assert claude_local.skills_dir == (proj / ".claude/skills").resolve()
    assert claude_local.mcp_config == (proj / ".mcp.json").resolve()

    codex_global = resolve_agent_targets("codex", "global", home_dir=home)
    assert codex_global.skills_dir == (home / ".codex/skills").resolve()
    assert codex_global.mcp_config == (home / ".codex/config.toml").resolve()
    assert codex_global.mcp_format == MCPConfigFormat.TOML
    assert codex_global.mcp_config_key == "mcp_servers"

    oc_global = resolve_agent_targets("opencode", "global", home_dir=home)
    assert oc_global.skills_dir == (home / ".config/opencode/skills").resolve()
    assert oc_global.mcp_config == (home / ".config/opencode/opencode.json").resolve()
    assert oc_global.mcp_format == MCPConfigFormat.OPENCODE_JSON
    assert oc_global.mcp_config_key == "mcp"

    oc_local = resolve_agent_targets("opencode", "local", project_dir=proj)
    assert oc_local.skills_dir == (proj / ".opencode/skills").resolve()
    assert oc_local.mcp_config == (proj / "opencode.json").resolve()
    assert oc_local.mcp_format == MCPConfigFormat.OPENCODE_JSON
    assert oc_local.mcp_config_key == "mcp"

    # Interactive prompt with retry on invalid input + default CWD acceptance
    answers = iter(["99", "2", "invalid", "2", ""])
    buf = io.StringIO()
    resolved = prompt_install_targets(
        cwd=proj,
        home_dir=home,
        input_fn=lambda _: next(answers),
        out=buf,
    )
    assert resolved.agent_id == "claude"
    assert resolved.scope == InstallScope.LOCAL
    assert resolved.project_dir == proj.resolve()
    assert "Invalid selection" in buf.getvalue()

    # Partial shortcut (--agent supplied, only prompts for scope)
    partial_answers = iter(["1"])
    partial = prompt_install_targets(
        agent="cursor",
        home_dir=home,
        input_fn=lambda _: next(partial_answers),
        out=io.StringIO(),
    )
    assert partial.agent_id == "cursor"
    assert partial.scope == InstallScope.GLOBAL
    assert partial.mcp_config == (home / ".cursor/mcp.json").resolve()


def test_removed_cli_flags_are_rejected() -> None:
    parser = build_parser()
    with pytest.raises(SystemExit) as exc_skills:
        parser.parse_args(["--skills-dir", "/tmp/x"])
    assert exc_skills.value.code == 2

    with pytest.raises(SystemExit) as exc_mcp:
        parser.parse_args(["--mcp-config", "/tmp/mcp.json"])
    assert exc_mcp.value.code == 2


def test_merge_mcp_toml_config_upserts_and_preserves_other_settings(tmp_path: Path) -> None:
    cfg = tmp_path / "config.toml"
    cfg.write_text(
        'model = "o3"\n\n'
        "[mcp_servers.other]\n"
        'command = "echo"\n'
        'args = ["hi"]\n\n'
        "[mcp_servers.gee-demo]\n"
        'command = "old"\n'
        'args = ["stale"]\n',
        encoding="utf-8",
    )

    merge_mcp_toml_config(
        cfg,
        {"gee-demo": {"command": "docker", "args": ["run", "-i", "--rm", "--init", "img"]}},
    )
    parsed = tomllib.loads(cfg.read_text(encoding="utf-8"))
    assert parsed["model"] == "o3"
    assert parsed["mcp_servers"]["other"]["command"] == "echo"
    assert parsed["mcp_servers"]["gee-demo"]["command"] == "docker"
    assert parsed["mcp_servers"]["gee-demo"]["args"] == ["run", "-i", "--rm", "--init", "img"]
