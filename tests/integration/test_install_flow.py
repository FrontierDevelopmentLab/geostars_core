"""Integration tests for the interactive and shortcut Docker installer flow."""

from __future__ import annotations

import io
import json
import os
import stat
import subprocess
import tomllib
from pathlib import Path

from geostars_core.installer.cli import main as installer_main
from geostars_core.installer.eve_setup import EVEAccessCheckResult, discover_eve_credentials
from geostars_core.installer.gee_setup import GEEAccessCheckResult, discover_gee_credentials
from geostars_core.skills import validate_skill_dir


def test_end_to_end_install_flow_interactive_and_shortcuts(
    sample_component_repo: Path,
    tmp_path: Path,
) -> None:
    fake_home = tmp_path / "fake_home"
    project_dir = tmp_path / "my_project"
    project_dir.mkdir()

    # 1. --list works without prompting
    assert installer_main(["--repo-root", str(sample_component_repo), "--list"]) == 0

    # 2. --dry-run with non-interactive shortcut flags does not create target files
    assert (
        installer_main(
            [
                "--repo-root",
                str(sample_component_repo),
                "--dry-run",
                "--agent",
                "claude",
                "--scope",
                "local",
                "--project-dir",
                str(project_dir),
            ],
            home_dir=fake_home,
        )
        == 0
    )
    assert not (project_dir / ".claude").exists()
    assert not (project_dir / ".mcp.json").exists()

    # 3. Full interactive installation for Claude Code (project-local), declining GEE setup
    prompt_answers = iter(["2", "2", str(project_dir), "n"])
    exit_code = installer_main(
        [
            "--repo-root",
            str(sample_component_repo),
            "--no-build",
        ],
        input_fn=lambda _: next(prompt_answers),
        home_dir=fake_home,
        cwd=tmp_path,
        prompt_out=io.StringIO(),
        env={},
    )
    assert exit_code == 0

    installed_skill_dir = project_dir / ".claude" / "skills" / "ndvi-demo"
    validated = validate_skill_dir(installed_skill_dir)
    assert validated.frontmatter.name == "ndvi-demo"

    # Only agentskills.io payload + generated wrapper scripts are copied
    # (no Dockerfile, container.toml, or src/)
    assert (installed_skill_dir / "references" / "guide.md").is_file()
    assert (installed_skill_dir / "assets" / "palette.json").is_file()
    assert not (installed_skill_dir / "Dockerfile").exists()
    assert not (installed_skill_dir / "container.toml").exists()
    assert not (installed_skill_dir / "src").exists()

    wrapper = installed_skill_dir / "scripts" / "compute"
    assert wrapper.is_file()
    assert bool(wrapper.stat().st_mode & stat.S_IXUSR)

    # MCP config JSON is valid and mounts the chosen project directory as workspace
    mcp_json = json.loads((project_dir / ".mcp.json").read_text(encoding="utf-8"))
    entry = mcp_json["mcpServers"]["gee-demo"]
    assert entry["command"] == "docker"
    assert entry["args"][:4] == ["run", "-i", "--rm", "--init"]
    assert f"{project_dir.resolve()}:/workspace" in entry["args"]

    # 4. Non-interactive global installation for Codex CLI writes TOML MCP config
    codex_exit = installer_main(
        [
            "--repo-root",
            str(sample_component_repo),
            "--no-build",
            "--skip-gee-check",
            "--agent",
            "codex",
            "--scope",
            "global",
        ],
        home_dir=fake_home,
    )
    assert codex_exit == 0
    assert (fake_home / ".codex" / "skills" / "ndvi-demo" / "SKILL.md").is_file()
    codex_toml = tomllib.loads((fake_home / ".codex" / "config.toml").read_text(encoding="utf-8"))
    assert codex_toml["mcp_servers"]["gee-demo"]["command"] == "docker"

    # 5. OpenCode project-local install writes native opencode.json schema and preserves settings
    opencode_proj = tmp_path / "opencode_project"
    opencode_proj.mkdir()
    (opencode_proj / "opencode.json").write_text(
        json.dumps(
            {
                "model": "anthropic/claude-sonnet-4-5",
                "mcp": {"existing": {"type": "local"}},
            }
        ),
        encoding="utf-8",
    )
    opencode_exit = installer_main(
        [
            "--repo-root",
            str(sample_component_repo),
            "--no-build",
            "--skip-gee-check",
            "--agent",
            "opencode",
            "--scope",
            "local",
            "--project-dir",
            str(opencode_proj),
        ],
        home_dir=fake_home,
    )
    assert opencode_exit == 0
    assert (opencode_proj / ".opencode" / "skills" / "ndvi-demo" / "SKILL.md").is_file()
    oc_cfg = json.loads((opencode_proj / "opencode.json").read_text(encoding="utf-8"))
    assert oc_cfg["$schema"] == "https://opencode.ai/config.json"
    assert oc_cfg["model"] == "anthropic/claude-sonnet-4-5"
    assert "existing" in oc_cfg["mcp"]
    oc_entry = oc_cfg["mcp"]["gee-demo"]
    assert oc_entry["type"] == "local"
    assert oc_entry["enabled"] is True
    assert oc_entry["command"][:5] == ["docker", "run", "-i", "--rm", "--init"]
    assert f"{opencode_proj.resolve()}:/workspace" in oc_entry["command"]

    # 6. Interactive GEE setup during install persists credentials BEFORE MCP config mount check
    fresh_home = tmp_path / "fresh_home"
    fresh_home.mkdir()
    mcp_with_ee = sample_component_repo / "mcp_servers" / "gee-demo" / "container.toml"
    mcp_with_ee.write_text(
        mcp_with_ee.read_text(encoding="utf-8").replace(
            "~/.nonexistent_geostars_mount:/opt/missing:ro",
            "~/.config/earthengine:/root/.config/earthengine:ro",
        ),
        encoding="utf-8",
    )
    gee_answers = iter(["y", "1", "fresh-gee-proj", "1//04freshToken7777", "", "y"])
    gee_out = io.StringIO()

    def _local_fake_probe(
        *,
        home_dir: Path | None = None,
        env: dict[str, str] | None = None,
        dry_run: bool = False,
    ) -> GEEAccessCheckResult:
        disc = discover_gee_credentials(home_dir=home_dir, env=env)
        ok = disc.found and disc.has_secret_material and bool(disc.project)
        return GEEAccessCheckResult(
            has_access=ok,
            probe_mode="docker_live",
            discovered=disc,
            verified_project=disc.project if ok else None,
            error=None if ok else "No credentials found.",
        )

    gee_exit = installer_main(
        [
            "--repo-root",
            str(sample_component_repo),
            "--no-build",
            "--agent",
            "claude",
            "--scope",
            "global",
        ],
        input_fn=lambda _: next(gee_answers),
        home_dir=fresh_home,
        prompt_out=gee_out,
        env={},
        gee_probe_fn=_local_fake_probe,
    )
    assert gee_exit == 0
    ee_cred = fresh_home / ".config" / "earthengine" / "credentials"
    assert ee_cred.is_file()
    claude_cfg = json.loads((fresh_home / ".claude.json").read_text(encoding="utf-8"))
    args_list = claude_cfg["mcpServers"]["gee-demo"]["args"]
    expected_mount = (
        f"{(fresh_home / '.config' / 'earthengine').resolve()}:/root/.config/earthengine:ro"
    )
    assert expected_mount in args_list

    # 7. Interactive EVE setup during install persists ~/.config/eve BEFORE MCP config mount check
    eve_home = tmp_path / "eve_home"
    eve_home.mkdir()
    eve_mcp_dir = sample_component_repo / "mcp_servers" / "geostars-eve"
    eve_mcp_dir.mkdir(parents=True)
    (eve_mcp_dir / "container.toml").write_text(
        '[component]\nkind = "mcp_server"\nname = "geostars-eve"\n\n'
        '[docker]\nimage = "geostars-mcp-geostars-eve:latest"\nworkdir = "/workspace"\n\n'
        '[env]\npassthrough = ["EVE_API_KEY", "EVE_BASE_URL"]\n\n'
        '[mounts]\noptional = ["~/.config/eve:/root/.config/eve:ro"]\n\n'
        '[mcp]\ncommand = ["python", "/app/server.py", "--transport", "stdio"]\n',
        encoding="utf-8",
    )

    def _local_fake_eve_probe(
        *,
        home_dir: Path | None = None,
        env: dict[str, str] | None = None,
        dry_run: bool = False,
    ) -> EVEAccessCheckResult:
        disc = discover_eve_credentials(home_dir=home_dir, env=env)
        ok = disc.found and disc.parse_error is None
        return EVEAccessCheckResult(
            has_access=ok,
            probe_mode="live_http",
            discovered=disc,
            user_email="tester@esa.int" if ok else None,
            error=None if ok else "No EVE API key found.",
        )

    eve_answers = iter(["y", "", "eve_persisted_test_key_1234", "y"])
    eve_exit = installer_main(
        [
            "--repo-root",
            str(sample_component_repo),
            "--no-build",
            "--kind",
            "mcp",
            "--only",
            "geostars-eve",
            "--agent",
            "claude",
            "--scope",
            "global",
        ],
        input_fn=lambda _: next(eve_answers),
        home_dir=eve_home,
        prompt_out=io.StringIO(),
        env={},
        eve_probe_fn=_local_fake_eve_probe,
    )
    assert eve_exit == 0
    assert (eve_home / ".config" / "eve" / "credentials.json").is_file()
    eve_claude_cfg = json.loads((eve_home / ".claude.json").read_text(encoding="utf-8"))
    eve_args = eve_claude_cfg["mcpServers"]["geostars-eve"]["args"]
    expected_eve_mount = f"{(eve_home / '.config' / 'eve').resolve()}:/root/.config/eve:ro"
    assert expected_eve_mount in eve_args


def test_shell_install_script_runs_with_stdlib_only_host_python(
    repo_root: Path,
    tmp_path: Path,
) -> None:
    """Verify scripts/install.sh works with plain host python3 (no virtualenv)."""
    env = dict(os.environ)
    env.pop("VIRTUAL_ENV", None)
    env.pop("PYTHONPATH", None)

    proc = subprocess.run(
        [str(repo_root / "scripts" / "install.sh"), "--list"],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    assert payload == {
        "skills": [
            "geostars-benchmark",
            "geostars-gee-analysis",
            "geostars-litwebreview",
            "geostars-validation",
        ],
        "mcp_servers": [
            "geostars-benchmark-dataset",
            "geostars-citations",
            "geostars-claims",
            "geostars-compatibility",
            "geostars-eve",
            "geostars-factuality",
            "geostars-formulas",
            "geostars-grounding",
            "geostars-integrity",
            "geostars-replication",
            "geostars-sanity",
            "geostars-sensitivity",
        ],
    }

    # Also smoke-test interactive stdin piping in dry-run mode
    dry_proc = subprocess.run(
        [str(repo_root / "scripts" / "install.sh"), "--dry-run"],
        input=f"1\n2\n{tmp_path}\n",
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert dry_proc.returncode == 0, dry_proc.stderr
    assert "agent=Antigravity" in dry_proc.stderr
    assert str((tmp_path / ".agents" / "skills").resolve()) in dry_proc.stderr


def test_installer_and_skills_import_with_stdlib_only(repo_root: Path) -> None:
    """Confirm installer and skills subpackages load under ``python3 -S`` (no site-packages)."""
    proc = subprocess.run(
        [
            "python3",
            "-S",
            "-c",
            (
                f"import sys; sys.path.insert(0, {str(repo_root / 'src')!r}); "
                "import geostars_core.installer, geostars_core.skills, geostars_core.core"
            ),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
