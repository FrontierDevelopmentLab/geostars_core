"""Unit tests for container.toml manifests, Docker builders, wrappers, and MCP config merge."""

from __future__ import annotations

import io
import json
import os
import stat
import subprocess
import tomllib
from pathlib import Path
from typing import Any

import pytest

from geostars_core.core.errors import ContainerError
from geostars_core.installer import (
    AGENT_CHOICES,
    CONTAINER_HOME,
    ComponentKind,
    ContainerManifest,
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
    run_docker_command,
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
    assert 'docker_args+=(--user "$(id -u):$(id -g)")' in script
    assert f"docker_args+=(-e HOME={CONTAINER_HOME})" in script
    assert f"docker_args+=(-e XDG_CONFIG_HOME={CONTAINER_HOME}/.config)" in script
    assert "docker_args+=(-e XDG_CACHE_HOME=/tmp/geostars_cache)" in script
    assert "docker_args+=(-e MPLCONFIGDIR=/tmp/geostars_mpl)" in script
    assert 'docker_args+=(-v "${PWD}:/workspace")' in script
    assert 'if [ -e "${HOME}/.config/earthengine" ]; then' in script
    expected_mount = (
        f'"${{HOME}}/.config/earthengine:{CONTAINER_HOME}/.config/earthengine:ro"'
    )
    assert expected_mount in script
    assert "/root/.config/earthengine" not in script
    assert 'if [ -n "${EARTHENGINE_PROJECT+x}" ]; then' in script
    assert 'exec docker "${docker_args[@]}"' in script

    script_file = tmp_path / "compute"
    script_file.write_text(script, encoding="utf-8")
    proc = subprocess.run(["bash", "-n", str(script_file)], capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr


def test_skill_wrapper_rewrites_pwd_absolute_paths_and_handles_edge_cases(
    sample_component_repo: Path,
    tmp_path: Path,
) -> None:
    """Execute the rendered wrapper with a fake docker shim to verify runtime arg rewriting."""
    manifest = load_container_manifest(sample_component_repo / "skills" / "ndvi-demo")
    script = render_skill_command_wrapper(manifest, "compute", manifest.commands["compute"])

    wrapper = tmp_path / "compute"
    wrapper.write_text(script, encoding="utf-8")
    wrapper.chmod(wrapper.stat().st_mode | stat.S_IXUSR)

    fake_bin = tmp_path / "fake_bin"
    fake_bin.mkdir()
    fake_docker = fake_bin / "docker"
    fake_docker.write_text(
        "#!/usr/bin/env python3\n"
        "import json, sys\n"
        "print(json.dumps(sys.argv[1:]))\n",
        encoding="utf-8",
    )
    fake_docker.chmod(0o755)

    real_ws = tmp_path / "real ws"
    real_ws.mkdir()
    link_ws = tmp_path / "link_ws"
    link_ws.symlink_to(real_ws)

    env = dict(os.environ)
    env["PATH"] = f"{fake_bin}:{env.get('PATH', '')}"
    env["HOME"] = str(tmp_path / "empty_home")

    # 1. Zero args under set -euo pipefail
    p_empty = subprocess.run(
        [str(wrapper)],
        cwd=real_ws,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    empty_argv = json.loads(p_empty.stdout)
    assert "--user" in empty_argv
    assert f"{os.getuid()}:{os.getgid()}" in empty_argv
    assert empty_argv[-3:] == ["geostars-skill-ndvi-demo:latest", "python", "/app/src/main.py"]

    # 2. Mixed relative, logical/physical absolute, --flag=path, boundary prefix, multiline
    sibling_path = f"{real_ws}_other/file.py"
    multiline = "What was mean NDVI?\n"
    test_args = [
        "rel/input.py",
        str(real_ws),
        f"{real_ws}/",
        str(real_ws / "sub dir" / "script.py"),
        f"--output-dir={real_ws / 'val_out'}",
        f"--phys={link_ws / 'linked.json'}",
        sibling_path,
        multiline,
    ]
    # Run with logical PWD set to the symlink to test both logical and physical rewriting
    p_link = subprocess.run(
        [
            "bash",
            "-c",
            'cd "$1" && shift && exec "$0" "$@"',
            str(wrapper),
            str(link_ws),
            *test_args,
        ],
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    passed = json.loads(p_link.stdout)
    tail = passed[passed.index("/app/src/main.py") + 1 :]
    assert tail == [
        "rel/input.py",
        "/workspace",
        "/workspace",
        "/workspace/sub dir/script.py",
        "--output-dir=/workspace/val_out",
        "--phys=/workspace/linked.json",
        sibling_path,
        multiline,
    ]

    # 3. mount_cwd = False does not rewrite host PWD paths
    no_mount = ContainerManifest(
        kind=ComponentKind.SKILL,
        name="no-mount",
        source_dir=tmp_path,
        image="img:latest",
        mount_cwd=False,
        commands={"run": ("python", "/app/run.py")},
    )
    no_mount_script = render_skill_command_wrapper(no_mount, "run", no_mount.commands["run"])
    assert "_geostars_rewrite_arg" not in no_mount_script


def test_run_docker_command_defaults_buildkit_for_build(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, Any] = {}

    def _fake_run(cmd: list[str], *, check: bool, env: dict[str, str] | None = None) -> None:
        captured["cmd"] = cmd
        captured["check"] = check
        captured["env"] = env

    monkeypatch.setattr("shutil.which", lambda _: "/usr/bin/docker")
    monkeypatch.setattr("subprocess.run", _fake_run)
    monkeypatch.delenv("DOCKER_BUILDKIT", raising=False)

    run_docker_command(["docker", "build", "-t", "demo:latest", "."])
    assert captured["env"] is not None
    assert captured["env"]["DOCKER_BUILDKIT"] == "1"

    # Explicit user DOCKER_BUILDKIT=0 is respected
    monkeypatch.setenv("DOCKER_BUILDKIT", "0")
    run_docker_command(["docker", "build", "-t", "demo:latest", "."])
    assert captured["env"]["DOCKER_BUILDKIT"] == "0"

    # Non-build docker commands leave env as None
    run_docker_command(["docker", "run", "--rm", "demo:latest"])
    assert captured["env"] is None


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
