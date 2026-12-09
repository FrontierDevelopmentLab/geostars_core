"""Shared pytest fixtures for geostars_core tests."""

from __future__ import annotations

from pathlib import Path

import pytest


@pytest.fixture
def repo_root() -> Path:
    """Return the workspace repository root path."""
    return Path(__file__).resolve().parents[1]


@pytest.fixture
def sample_component_repo(tmp_path: Path) -> Path:
    """Build a temporary repository with base Dockerfile, one skill, and one MCP server."""
    (tmp_path / "docker").mkdir()
    (tmp_path / "docker" / "base.Dockerfile").write_text(
        "FROM python:3.12-slim\n", encoding="utf-8"
    )

    skill_dir = tmp_path / "skills" / "ndvi-demo"
    (skill_dir / "references").mkdir(parents=True)
    (skill_dir / "assets").mkdir(parents=True)
    (skill_dir / "src").mkdir(parents=True)
    (skill_dir / "SKILL.md").write_text(
        "---\n"
        "name: ndvi-demo\n"
        "description: >-\n"
        "  Compute NDVI statistics for a region of interest using a containerized runner.\n"
        "license: Apache-2.0\n"
        "compatibility: Requires Docker.\n"
        "metadata:\n"
        "  version: \"0.1.0\"\n"
        "  domain: remote-sensing\n"
        "---\n\n"
        "# NDVI Demo\n\nRun `./scripts/compute` inside the container.\n",
        encoding="utf-8",
    )
    (skill_dir / "Dockerfile").write_text(
        "ARG BASE_IMAGE=geostars-core:base\nFROM ${BASE_IMAGE}\n", encoding="utf-8"
    )
    (skill_dir / "references" / "guide.md").write_text("# Reference\n", encoding="utf-8")
    (skill_dir / "assets" / "palette.json").write_text('{"colors": []}\n', encoding="utf-8")
    (skill_dir / "src" / "main.py").write_text("print('ok')\n", encoding="utf-8")
    (skill_dir / "container.toml").write_text(
        '[component]\nkind = "skill"\nname = "ndvi-demo"\n\n'
        '[docker]\nimage = "geostars-skill-ndvi-demo:latest"\n'
        'dockerfile = "Dockerfile"\nworkdir = "/workspace"\nmount_cwd = true\n\n'
        '[env]\npassthrough = ["EARTHENGINE_PROJECT"]\n\n'
        '[mounts]\noptional = ["~/.config/earthengine:/root/.config/earthengine:ro"]\n\n'
        '[commands]\ncompute = ["python", "/app/src/main.py"]\n',
        encoding="utf-8",
    )

    mcp_dir = tmp_path / "mcp_servers" / "gee-demo"
    mcp_dir.mkdir(parents=True)
    (mcp_dir / "Dockerfile").write_text(
        "ARG BASE_IMAGE=geostars-core:base\nFROM ${BASE_IMAGE}\n", encoding="utf-8"
    )
    (mcp_dir / "container.toml").write_text(
        '[component]\nkind = "mcp_server"\nname = "gee-demo"\n\n'
        '[docker]\nimage = "geostars-mcp-gee-demo:latest"\n'
        'dockerfile = "Dockerfile"\nworkdir = "/workspace"\n\n'
        '[env]\npassthrough = ["GOOGLE_APPLICATION_CREDENTIALS", "EARTHENGINE_PROJECT"]\n\n'
        '[mounts]\noptional = ["~/.nonexistent_geostars_mount:/opt/missing:ro"]\n\n'
        '[mcp]\ncommand = ["python", "/app/server.py", "--transport", "stdio"]\n',
        encoding="utf-8",
    )

    return tmp_path
