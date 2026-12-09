"""Parser and directory validator for agentskills.io skills (stdlib-only)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from geostars_core.core.errors import SkillSpecError
from geostars_core.skills.spec import SkillDefinition, validate_frontmatter_dict


def parse_skill_md(
    content: str,
    *,
    expected_dir_name: str | None = None,
    strict_keys: bool = True,
) -> tuple[dict[str, Any], str]:
    """Split a ``SKILL.md`` file into its parsed YAML frontmatter mapping and Markdown body."""
    lines = content.splitlines()
    if not lines or lines[0].strip() != "---":
        raise SkillSpecError(
            "SKILL.md must begin with a YAML frontmatter block delimited by '---'.",
            errors=("Missing opening '---' frontmatter delimiter.",),
        )

    closing_idx: int | None = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            closing_idx = idx
            break

    if closing_idx is None:
        raise SkillSpecError(
            "SKILL.md frontmatter is missing a closing '---' delimiter.",
            errors=("Missing closing '---' frontmatter delimiter.",),
        )

    frontmatter_text = "\n".join(lines[1:closing_idx])
    body = "\n".join(lines[closing_idx + 1 :]).lstrip("\n")

    raw = _parse_frontmatter_yaml(frontmatter_text)
    # Validate early if caller requested directory match check
    if expected_dir_name is not None:
        validate_frontmatter_dict(raw, expected_dir_name=expected_dir_name, strict_keys=strict_keys)
    return raw, body


def validate_skill_dir(skill_dir: Path | str, *, strict_keys: bool = True) -> SkillDefinition:
    """Validate a directory against the agentskills.io specification."""
    root = Path(skill_dir).resolve()
    if not root.is_dir():
        raise SkillSpecError(
            f"Skill path is not a directory: {root}",
            errors=(f"Directory does not exist: {root}",),
        )

    skill_md = root / "SKILL.md"
    if not skill_md.is_file():
        raise SkillSpecError(
            f"Skill directory '{root.name}' is missing required SKILL.md.",
            errors=("Missing required file SKILL.md.",),
        )

    content = skill_md.read_text(encoding="utf-8")
    raw, body = parse_skill_md(content, strict_keys=strict_keys)
    frontmatter = validate_frontmatter_dict(
        raw,
        expected_dir_name=root.name,
        strict_keys=strict_keys,
    )
    return SkillDefinition(
        root_dir=root,
        skill_md_path=skill_md,
        frontmatter=frontmatter,
        body=body,
    )


def discover_skills(skills_root: Path | str, *, strict_keys: bool = True) -> list[SkillDefinition]:
    """Discover and validate all agentskills.io skill directories under ``skills_root``."""
    root = Path(skills_root)
    if not root.exists():
        return []

    definitions: list[SkillDefinition] = []
    for entry in sorted(root.iterdir(), key=lambda p: p.name):
        if not entry.is_dir():
            continue
        if entry.name.startswith(".") or entry.name.startswith("_"):
            continue
        definitions.append(validate_skill_dir(entry, strict_keys=strict_keys))
    return definitions


def _parse_frontmatter_yaml(text: str) -> dict[str, Any]:
    """Parse YAML frontmatter using PyYAML if available, else a strict stdlib parser."""
    try:
        import yaml
    except ImportError:
        return _parse_simple_yaml_stdlib(text)

    try:
        loaded = yaml.safe_load(text)
    except Exception as exc:
        raise SkillSpecError(
            f"Failed to parse SKILL.md YAML frontmatter: {exc}",
            errors=(str(exc),),
        ) from exc

    if loaded is None:
        return {}
    if not isinstance(loaded, dict):
        raise SkillSpecError(
            "SKILL.md YAML frontmatter must be a mapping.",
            errors=("Frontmatter root must be a YAML mapping.",),
        )
    return loaded


def _parse_simple_yaml_stdlib(text: str) -> dict[str, Any]:
    """Stdlib-only YAML subset parser for agentskills.io SKILL.md frontmatter.

    Supports top-level scalars, quoted strings, folded/literal block scalars
    (``>``, ``>-``, ``|``, ``|-``), comments, and one-level nested mappings
    (such as ``metadata:``).
    """
    result: dict[str, Any] = {}
    lines = text.splitlines()
    idx = 0

    while idx < len(lines):
        line = lines[idx]
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            idx += 1
            continue

        if line[0].isspace():
            raise SkillSpecError(
                f"Unexpected indentation in SKILL.md frontmatter at line {idx + 1}: {line!r}",
                errors=(f"Unexpected indentation at line {idx + 1}.",),
            )

        if ":" not in line:
            raise SkillSpecError(
                f"Malformed YAML line {idx + 1} in SKILL.md frontmatter: {line!r}",
                errors=(f"Expected 'key: value' at line {idx + 1}.",),
            )

        key, raw_val = line.split(":", maxsplit=1)
        key = key.strip()
        val_stripped = raw_val.strip()

        if val_stripped in {">", ">-", "|", "|-"}:
            folded = val_stripped.startswith(">")
            idx += 1
            block_lines: list[str] = []
            block_indent: int | None = None
            while idx < len(lines):
                sub = lines[idx]
                if not sub.strip():
                    block_lines.append("")
                    idx += 1
                    continue
                indent = len(sub) - len(sub.lstrip(" "))
                if indent == 0:
                    break
                if block_indent is None:
                    block_indent = indent
                block_lines.append(sub[min(block_indent, indent) :])
                idx += 1

            while block_lines and block_lines[-1] == "":
                block_lines.pop()

            if folded:
                paragraphs: list[str] = []
                current: list[str] = []
                for bl in block_lines:
                    if bl == "":
                        if current:
                            paragraphs.append(" ".join(current))
                            current = []
                    else:
                        current.append(bl.strip())
                if current:
                    paragraphs.append(" ".join(current))
                result[key] = "\n\n".join(paragraphs)
            else:
                result[key] = "\n".join(block_lines)
            continue

        if val_stripped == "":
            # One-level nested mapping (e.g., metadata:)
            idx += 1
            nested: dict[str, str] = {}
            while idx < len(lines):
                sub = lines[idx]
                sub_stripped = sub.strip()
                if not sub_stripped or sub_stripped.startswith("#"):
                    idx += 1
                    continue
                if not sub[0].isspace():
                    break
                if ":" not in sub_stripped:
                    raise SkillSpecError(
                        f"Malformed nested mapping line {idx + 1}: {sub!r}",
                        errors=(f"Expected nested 'key: value' at line {idx + 1}.",),
                    )
                nk, nv = sub_stripped.split(":", maxsplit=1)
                nested[nk.strip()] = _unquote_scalar(nv.strip())
                idx += 1
            result[key] = nested
            continue

        result[key] = _unquote_scalar(val_stripped)
        idx += 1

    return result


def _unquote_scalar(value: str) -> str:
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        inner = value[1:-1]
        if value[0] == '"':
            return inner.replace('\\"', '"').replace("\\n", "\n")
        return inner.replace("''", "'")
    return value
