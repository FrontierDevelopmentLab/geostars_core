"""Coding-agent target presets and interactive installation scope prompts (stdlib-only)."""

from __future__ import annotations

import sys
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import TextIO

from geostars_core.core.errors import ContainerError


class InstallScope(StrEnum):
    """Installation scope for skills and MCP server configurations."""

    GLOBAL = "global"
    LOCAL = "local"


class MCPConfigFormat(StrEnum):
    """Target MCP configuration persistence format."""

    JSON = "json"
    OPENCODE_JSON = "opencode_json"
    TOML = "toml"
    STDOUT_JSON = "stdout_json"


@dataclass(frozen=True)
class AgentTarget:
    """Path and configuration conventions for a supported coding agent."""

    id: str
    display_name: str
    global_skills_rel: str
    local_skills_rel: str
    global_mcp_rel: str | None
    local_mcp_rel: str | None
    mcp_format: MCPConfigFormat
    mcp_config_key: str = "mcpServers"


@dataclass(frozen=True)
class ResolvedInstallTargets:
    """Concrete resolved filesystem destinations for an installation run."""

    agent_id: str
    agent_name: str
    scope: InstallScope
    skills_dir: Path
    mcp_config: Path | None
    mcp_format: MCPConfigFormat
    mcp_config_key: str
    project_dir: Path | None = None


AGENT_TARGETS: tuple[AgentTarget, ...] = (
    AgentTarget(
        id="antigravity",
        display_name="Antigravity",
        global_skills_rel=".gemini/config/skills",
        local_skills_rel=".agents/skills",
        global_mcp_rel=".gemini/config/mcp_config.json",
        local_mcp_rel=None,
        mcp_format=MCPConfigFormat.JSON,
        mcp_config_key="mcpServers",
    ),
    AgentTarget(
        id="claude",
        display_name="Claude Code",
        global_skills_rel=".claude/skills",
        local_skills_rel=".claude/skills",
        global_mcp_rel=".claude.json",
        local_mcp_rel=".mcp.json",
        mcp_format=MCPConfigFormat.JSON,
        mcp_config_key="mcpServers",
    ),
    AgentTarget(
        id="codex",
        display_name="Codex CLI",
        global_skills_rel=".codex/skills",
        local_skills_rel=".agents/skills",
        global_mcp_rel=".codex/config.toml",
        local_mcp_rel=".codex/config.toml",
        mcp_format=MCPConfigFormat.TOML,
        mcp_config_key="mcp_servers",
    ),
    AgentTarget(
        id="cursor",
        display_name="Cursor",
        global_skills_rel=".cursor/skills",
        local_skills_rel=".cursor/skills",
        global_mcp_rel=".cursor/mcp.json",
        local_mcp_rel=".cursor/mcp.json",
        mcp_format=MCPConfigFormat.JSON,
        mcp_config_key="mcpServers",
    ),
    AgentTarget(
        id="opencode",
        display_name="OpenCode",
        global_skills_rel=".config/opencode/skills",
        local_skills_rel=".opencode/skills",
        global_mcp_rel=".config/opencode/opencode.json",
        local_mcp_rel="opencode.json",
        mcp_format=MCPConfigFormat.OPENCODE_JSON,
        mcp_config_key="mcp",
    ),
    AgentTarget(
        id="generic",
        display_name="Cross-agent generic (.agents/skills)",
        global_skills_rel=".agents/skills",
        local_skills_rel=".agents/skills",
        global_mcp_rel=None,
        local_mcp_rel=None,
        mcp_format=MCPConfigFormat.STDOUT_JSON,
        mcp_config_key="mcpServers",
    ),
)

AGENT_TARGETS_BY_ID: dict[str, AgentTarget] = {t.id: t for t in AGENT_TARGETS}
AGENT_CHOICES: tuple[str, ...] = tuple(t.id for t in AGENT_TARGETS)


def get_agent_target(agent_id: str) -> AgentTarget:
    """Look up a supported ``AgentTarget`` by its identifier."""
    normalized = agent_id.strip().lower()
    target = AGENT_TARGETS_BY_ID.get(normalized)
    if target is None:
        valid = ", ".join(AGENT_CHOICES)
        raise ContainerError(f"Unknown coding agent '{agent_id}'. Supported agents: {valid}.")
    return target


def resolve_agent_targets(
    agent_id: str,
    scope: InstallScope | str,
    *,
    home_dir: Path | None = None,
    project_dir: Path | None = None,
) -> ResolvedInstallTargets:
    """Resolve concrete skills directory and MCP config paths for ``agent_id`` and ``scope``."""
    target = get_agent_target(agent_id)
    try:
        resolved_scope = (
            scope if isinstance(scope, InstallScope) else InstallScope(scope.strip().lower())
        )
    except ValueError as exc:
        raise ContainerError(
            f"Unknown installation scope '{scope}'. Expected 'global' or 'local'."
        ) from exc

    if resolved_scope == InstallScope.GLOBAL:
        home = (home_dir or Path.home()).expanduser().resolve()
        skills_dir = home / target.global_skills_rel
        mcp_config = home / target.global_mcp_rel if target.global_mcp_rel is not None else None
        resolved_project: Path | None = None
    else:
        resolved_project = (project_dir or Path.cwd()).expanduser().resolve()
        skills_dir = resolved_project / target.local_skills_rel
        mcp_config = (
            resolved_project / target.local_mcp_rel if target.local_mcp_rel is not None else None
        )

    effective_format = (
        target.mcp_format if mcp_config is not None else MCPConfigFormat.STDOUT_JSON
    )
    return ResolvedInstallTargets(
        agent_id=target.id,
        agent_name=target.display_name,
        scope=resolved_scope,
        skills_dir=skills_dir,
        mcp_config=mcp_config,
        mcp_format=effective_format,
        mcp_config_key=target.mcp_config_key,
        project_dir=resolved_project,
    )


def prompt_install_targets(
    *,
    agent: str | None = None,
    scope: str | None = None,
    project_dir: Path | None = None,
    cwd: Path | None = None,
    home_dir: Path | None = None,
    input_fn: Callable[[str], str] | None = None,
    out: TextIO | None = None,
) -> ResolvedInstallTargets:
    """Resolve install targets, prompting interactively for any omitted option."""
    stream = out if out is not None else sys.stderr
    read_line = input_fn if input_fn is not None else input
    default_cwd = (cwd or Path.cwd()).expanduser().resolve()

    chosen_agent = (
        get_agent_target(agent).id
        if agent is not None
        else _prompt_agent(read_line, stream)
    )
    chosen_scope = (
        InstallScope(scope.strip().lower())
        if scope is not None
        else _prompt_scope(read_line, stream)
    )

    chosen_project = project_dir
    if chosen_scope == InstallScope.LOCAL and chosen_project is None:
        chosen_project = _prompt_project_dir(default_cwd, read_line, stream)

    return resolve_agent_targets(
        chosen_agent,
        chosen_scope,
        home_dir=home_dir,
        project_dir=chosen_project,
    )


def _read_prompt(prompt: str, read_line: Callable[[str], str], stream: TextIO) -> str:
    stream.write(prompt)
    stream.flush()
    try:
        return read_line("").strip()
    except (EOFError, KeyboardInterrupt) as exc:
        stream.write("\n")
        stream.flush()
        raise ContainerError("Installation cancelled before target selection completed.") from exc


def _prompt_agent(read_line: Callable[[str], str], stream: TextIO) -> str:
    stream.write("\nSelect target coding agent:\n")
    for idx, target in enumerate(AGENT_TARGETS, start=1):
        stream.write(f"  {idx}) {target.display_name} [{target.id}]\n")
    while True:
        choice = _read_prompt(f"Choice [1-{len(AGENT_TARGETS)}]: ", read_line, stream)
        if choice.isdigit():
            num = int(choice)
            if 1 <= num <= len(AGENT_TARGETS):
                return AGENT_TARGETS[num - 1].id
        elif choice.lower() in AGENT_TARGETS_BY_ID:
            return choice.lower()
        stream.write(
            f"Invalid selection {choice!r}. Enter 1-{len(AGENT_TARGETS)} or an agent id.\n"
        )


def _prompt_scope(read_line: Callable[[str], str], stream: TextIO) -> InstallScope:
    stream.write("\nSelect installation scope:\n")
    stream.write("  1) Global (user-wide)\n")
    stream.write("  2) Project-local\n")
    while True:
        choice = _read_prompt("Choice [1-2]: ", read_line, stream).lower()
        if choice in {"1", "global", "g"}:
            return InstallScope.GLOBAL
        if choice in {"2", "local", "project", "project-local", "l"}:
            return InstallScope.LOCAL
        stream.write(f"Invalid selection {choice!r}. Enter 1 (global) or 2 (local).\n")


def _prompt_project_dir(
    default_cwd: Path,
    read_line: Callable[[str], str],
    stream: TextIO,
) -> Path:
    raw = _read_prompt(
        f"\nTarget project directory [default: {default_cwd}]: ",
        read_line,
        stream,
    )
    return Path(raw).expanduser().resolve() if raw else default_cwd
