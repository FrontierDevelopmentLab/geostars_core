"""Reusable MCP server factory, CLI runner, and stderr-safe helpers.

Supports both ``mcp`` 2.x (``mcp.server.mcpserver.MCPServer``) and ``mcp`` 1.x
(``mcp.server.fastmcp.FastMCP``) transparently.
"""

from __future__ import annotations

import argparse
import importlib
from collections.abc import Callable, Sequence
from typing import Any, Literal, Protocol, TypeVar, cast

from geostars_core.core.logging import configure_stderr_logging
from geostars_core.mcp.config import MCPServerConfig, MCPTransport

_TransportLiteral = Literal["stdio", "sse", "streamable-http"]
_LogLevelLiteral = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
_VALID_LOG_LEVELS: frozenset[str] = frozenset({"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"})
_F = TypeVar("_F", bound=Callable[..., Any])


class MCPServerLike(Protocol):
    """Typed protocol satisfied by both ``mcp`` 2.x ``MCPServer`` and 1.x ``FastMCP``."""

    name: str
    instructions: str | None
    settings: Any

    def tool(self, *args: Any, **kwargs: Any) -> Callable[[_F], _F]: ...

    def resource(self, *args: Any, **kwargs: Any) -> Callable[[_F], _F]: ...

    def prompt(self, *args: Any, **kwargs: Any) -> Callable[[_F], _F]: ...

    def run(self, *args: Any, **kwargs: Any) -> Any: ...

    async def list_tools(self) -> Sequence[Any]: ...

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> Any: ...


def _load_server_class() -> tuple[Any, bool]:
    """Load ``MCPServer`` (mcp 2.x) or fall back to ``FastMCP`` (mcp 1.x)."""
    try:
        mod_v2 = importlib.import_module("mcp.server.mcpserver")
        return mod_v2.MCPServer, True
    except (ImportError, AttributeError):
        mod_v1 = importlib.import_module("mcp.server.fastmcp")
        return mod_v1.FastMCP, False


def _normalize_log_level(level: str) -> _LogLevelLiteral:
    upper = level.upper()
    if upper not in _VALID_LOG_LEVELS:
        raise ValueError(
            f"Unsupported MCP log level {level!r}. Expected one of: {sorted(_VALID_LOG_LEVELS)}."
        )
    return upper  # type: ignore[return-value]


def create_mcp_server(config: MCPServerConfig) -> MCPServerLike:
    """Create a configured ``MCPServer`` (mcp 2.x) or ``FastMCP`` (mcp 1.x) with stderr logging."""
    log_level = _normalize_log_level(config.log_level)
    configure_stderr_logging(log_level)
    server_cls, is_v2 = _load_server_class()
    if is_v2:
        return cast(
            MCPServerLike,
            server_cls(
                name=config.name,
                instructions=config.instructions,
                log_level=log_level,
            ),
        )
    return cast(
        MCPServerLike,
        server_cls(
            name=config.name,
            instructions=config.instructions,
            host=config.host,
            port=config.port,
            log_level=log_level,
        ),
    )


def parse_mcp_args(
    argv: Sequence[str] | None = None,
    *,
    default_config: MCPServerConfig | None = None,
) -> MCPServerConfig:
    """Parse standard transport and logging CLI arguments for an MCP server."""
    base = default_config or MCPServerConfig(name="geostars-mcp")
    parser = argparse.ArgumentParser(description=f"Run MCP server '{base.name}'.")
    parser.add_argument(
        "--transport",
        choices=[t.value for t in MCPTransport],
        default=base.transport.value,
        help="MCP transport protocol (default: stdio).",
    )
    parser.add_argument(
        "--host",
        default=base.host,
        help="Bind host when using streamable-http transport.",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=base.port,
        help="Bind port when using streamable-http transport.",
    )
    parser.add_argument(
        "--log-level",
        default=base.log_level,
        choices=sorted(_VALID_LOG_LEVELS),
        help="Logging verbosity emitted to stderr.",
    )
    parsed = parser.parse_args(list(argv) if argv is not None else None)
    return MCPServerConfig(
        name=base.name,
        instructions=base.instructions,
        transport=MCPTransport(parsed.transport),
        host=parsed.host,
        port=parsed.port,
        log_level=parsed.log_level,
    )


def run_mcp_server(
    server: Any,
    *,
    config: MCPServerConfig | None = None,
    argv: Sequence[str] | None = None,
) -> None:
    """Configure stderr logging and run an MCP server over the selected transport."""
    effective = (
        config
        if config is not None and argv is None
        else parse_mcp_args(argv, default_config=config or MCPServerConfig(name=server.name))
    )
    log_level = _normalize_log_level(effective.log_level)
    configure_stderr_logging(log_level)

    server.settings.log_level = log_level
    transport: _TransportLiteral = (
        "streamable-http"
        if effective.transport == MCPTransport.STREAMABLE_HTTP
        else "stdio"
    )

    _, is_v2 = _load_server_class()
    if is_v2:
        if transport == "streamable-http":
            server.run(transport=transport, host=effective.host, port=effective.port)
        else:
            server.run(transport=transport)
    else:
        server.settings.host = effective.host
        server.settings.port = effective.port
        server.run(transport=transport)


def format_tool_error(exc: Exception, *, code: str | None = None) -> dict[str, Any]:
    """Return a consistent JSON-serializable error payload for MCP tool handlers."""
    return {
        "ok": False,
        "error": {
            "code": code or type(exc).__name__,
            "message": str(exc),
        },
    }
