"""Unit tests for agentskills.io compliance parser and validator."""

from __future__ import annotations

from pathlib import Path

import pytest

from geostars_core.core.errors import SkillSpecError
from geostars_core.skills import discover_skills, parse_skill_md, validate_skill_dir
from geostars_core.skills.loader import _parse_simple_yaml_stdlib


def test_stdlib_yaml_frontmatter_parser_matches_agentskills_features() -> None:
    raw_yaml = """
# comment line
name: my-geo-skill
description: >-
  Run geospatial workflows
  inside Docker containers.
license: "Apache-2.0"
compatibility: 'Requires Docker on host'
allowed-tools: Bash Read
metadata:
  version: "0.1.0"
  author: geostars
"""
    parsed = _parse_simple_yaml_stdlib(raw_yaml)
    assert parsed == {
        "name": "my-geo-skill",
        "description": "Run geospatial workflows inside Docker containers.",
        "license": "Apache-2.0",
        "compatibility": "Requires Docker on host",
        "allowed-tools": "Bash Read",
        "metadata": {"version": "0.1.0", "author": "geostars"},
    }


def test_validate_skill_dir_valid_and_template(tmp_path: Path, repo_root: Path) -> None:
    skill_dir = tmp_path / "water-extent"
    skill_dir.mkdir()
    (skill_dir / "SKILL.md").write_text(
        "---\n"
        "name: water-extent\n"
        "description: Estimate surface water extent from optical imagery.\n"
        "allowed-tools: Bash Read\n"
        "metadata:\n"
        "  version: '1.0'\n"
        "---\n\n"
        "# Instructions\nDo the analysis.\n",
        encoding="utf-8",
    )

    skill = validate_skill_dir(skill_dir)
    assert skill.frontmatter.name == "water-extent"
    assert skill.frontmatter.allowed_tools == ("Bash", "Read")
    assert skill.frontmatter.metadata == {"version": "1.0"}
    assert "# Instructions" in skill.body

    # Also verify our template SKILL.md parses validly against its own name
    template_content = (repo_root / "templates" / "skill" / "SKILL.md").read_text(encoding="utf-8")
    raw, _ = parse_skill_md(template_content, expected_dir_name="example-geospatial-skill")
    assert raw["name"] == "example-geospatial-skill"


@pytest.mark.parametrize(
    ("dir_name", "frontmatter", "expected_fragment"),
    [
        ("bad_name", "name: bad_name\ndescription: ok", "lowercase alphanumeric"),
        ("mismatch", "name: other-name\ndescription: ok", "must match parent directory"),
        ("no-desc", "name: no-desc\ndescription: ''", "'description' is required"),
        (
            "bad-key",
            "name: bad-key\ndescription: ok\nunknown_key: 1",
            "Unsupported SKILL.md frontmatter key",
        ),
        (
            "long-compat",
            f"name: long-compat\ndescription: ok\ncompatibility: {'x' * 501}",
            "exceeds 500 characters",
        ),
    ],
)
def test_validate_skill_dir_rejects_spec_violations(
    tmp_path: Path,
    dir_name: str,
    frontmatter: str,
    expected_fragment: str,
) -> None:
    skill_dir = tmp_path / dir_name
    skill_dir.mkdir()
    (skill_dir / "SKILL.md").write_text(f"---\n{frontmatter}\n---\n\nBody\n", encoding="utf-8")

    with pytest.raises(SkillSpecError, match=expected_fragment):
        validate_skill_dir(skill_dir)


def test_discover_skills_skips_hidden_and_underscore_dirs(tmp_path: Path) -> None:
    (tmp_path / "README.md").write_text("info", encoding="utf-8")
    (tmp_path / "_template").mkdir()
    (tmp_path / ".hidden").mkdir()
    valid = tmp_path / "valid-skill"
    valid.mkdir()
    (valid / "SKILL.md").write_text(
        "---\nname: valid-skill\ndescription: Valid.\n---\n", encoding="utf-8"
    )

    found = discover_skills(tmp_path)
    assert [s.frontmatter.name for s in found] == ["valid-skill"]
