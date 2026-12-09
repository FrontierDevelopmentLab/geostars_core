"""Agent Skills (https://agentskills.io/) specification models and validators (stdlib-only)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from geostars_core.core.errors import SkillSpecError

SKILL_NAME_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
MAX_NAME_LENGTH = 64
MAX_DESCRIPTION_LENGTH = 1024
MAX_COMPATIBILITY_LENGTH = 500
ALLOWED_FRONTMATTER_KEYS: frozenset[str] = frozenset(
    {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
)


@dataclass(frozen=True)
class SkillFrontmatter:
    """Validated YAML frontmatter of an agentskills.io ``SKILL.md`` document."""

    name: str
    description: str
    license: str | None = None
    compatibility: str | None = None
    metadata: dict[str, str] = field(default_factory=dict)
    allowed_tools: tuple[str, ...] = ()


@dataclass(frozen=True)
class SkillDefinition:
    """Validated agentskills.io skill directory and parsed metadata."""

    root_dir: Path
    skill_md_path: Path
    frontmatter: SkillFrontmatter
    body: str


def validate_frontmatter_dict(
    raw: dict[str, Any],
    *,
    expected_dir_name: str | None = None,
    strict_keys: bool = True,
) -> SkillFrontmatter:
    """Validate raw parsed frontmatter fields against the agentskills.io spec."""
    errors: list[str] = []

    if strict_keys:
        unknown = sorted(set(raw.keys()) - ALLOWED_FRONTMATTER_KEYS)
        if unknown:
            errors.append(
                f"Unsupported SKILL.md frontmatter key(s): {', '.join(unknown)}. "
                f"Allowed keys: {', '.join(sorted(ALLOWED_FRONTMATTER_KEYS))}."
            )

    name_val = raw.get("name")
    name = ""
    if not isinstance(name_val, str) or not name_val.strip():
        errors.append("Frontmatter 'name' is required and must be a non-empty string.")
    else:
        name = name_val.strip()
        if len(name) > MAX_NAME_LENGTH:
            errors.append(
                f"Frontmatter 'name' exceeds {MAX_NAME_LENGTH} characters ({len(name)})."
            )
        if not SKILL_NAME_PATTERN.match(name):
            errors.append(
                f"Frontmatter 'name' ({name!r}) must match {SKILL_NAME_PATTERN.pattern} "
                "(lowercase alphanumeric and single hyphens only)."
            )
        if expected_dir_name is not None and name != expected_dir_name:
            errors.append(
                f"Frontmatter 'name' ({name!r}) must match parent directory name "
                f"({expected_dir_name!r})."
            )

    desc_val = raw.get("description")
    description = ""
    if not isinstance(desc_val, str) or not desc_val.strip():
        errors.append("Frontmatter 'description' is required and must be a non-empty string.")
    else:
        description = desc_val.strip()
        if len(description) > MAX_DESCRIPTION_LENGTH:
            errors.append(
                f"Frontmatter 'description' exceeds {MAX_DESCRIPTION_LENGTH} characters "
                f"({len(description)})."
            )

    license_val = raw.get("license")
    license_str: str | None = None
    if license_val is not None:
        if not isinstance(license_val, str) or not license_val.strip():
            errors.append("Frontmatter 'license' must be a non-empty string when provided.")
        else:
            license_str = license_val.strip()

    compat_val = raw.get("compatibility")
    compat_str: str | None = None
    if compat_val is not None:
        if not isinstance(compat_val, str) or not compat_val.strip():
            errors.append("Frontmatter 'compatibility' must be a non-empty string when provided.")
        else:
            compat_str = compat_val.strip()
            if len(compat_str) > MAX_COMPATIBILITY_LENGTH:
                errors.append(
                    f"Frontmatter 'compatibility' exceeds {MAX_COMPATIBILITY_LENGTH} characters "
                    f"({len(compat_str)})."
                )

    metadata_val = raw.get("metadata")
    metadata: dict[str, str] = {}
    if metadata_val is not None:
        if not isinstance(metadata_val, dict):
            errors.append("Frontmatter 'metadata' must be a key-value mapping of strings.")
        else:
            for k, v in metadata_val.items():
                if not isinstance(k, str) or not isinstance(v, str):
                    errors.append(
                        f"Frontmatter 'metadata' entries must be string-to-string pairs "
                        f"(got {k!r}: {v!r})."
                    )
                else:
                    metadata[k] = v

    allowed_val = raw.get("allowed-tools")
    allowed_tools: tuple[str, ...] = ()
    if allowed_val is not None:
        if not isinstance(allowed_val, str):
            errors.append("Frontmatter 'allowed-tools' must be a space-delimited string.")
        else:
            allowed_tools = tuple(token for token in allowed_val.split() if token)

    if errors:
        raise SkillSpecError(
            "Invalid agentskills.io SKILL.md frontmatter:\n- " + "\n- ".join(errors),
            errors=tuple(errors),
        )

    return SkillFrontmatter(
        name=name,
        description=description,
        license=license_str,
        compatibility=compat_str,
        metadata=metadata,
        allowed_tools=allowed_tools,
    )
