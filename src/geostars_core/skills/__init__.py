"""Agent Skills (https://agentskills.io/) specification helpers (stdlib-only)."""

from __future__ import annotations

from geostars_core.skills.loader import discover_skills, parse_skill_md, validate_skill_dir
from geostars_core.skills.spec import (
    ALLOWED_FRONTMATTER_KEYS,
    SKILL_NAME_PATTERN,
    SkillDefinition,
    SkillFrontmatter,
    validate_frontmatter_dict,
)

__all__ = [
    "ALLOWED_FRONTMATTER_KEYS",
    "SKILL_NAME_PATTERN",
    "SkillDefinition",
    "SkillFrontmatter",
    "discover_skills",
    "parse_skill_md",
    "validate_frontmatter_dict",
    "validate_skill_dir",
]
