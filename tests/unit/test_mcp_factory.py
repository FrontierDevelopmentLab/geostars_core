"""Unit tests for reusable local MCP server factory and stderr logging guard."""

from __future__ import annotations

import inspect
import logging
import sys

import pytest

from geostars_core.mcp import (
    MCPServerConfig,
    MCPTransport,
    create_mcp_server,
    format_tool_error,
    parse_mcp_args,
)


@pytest.mark.asyncio
async def test_create_mcp_server_configures_stderr_and_registers_tools() -> None:
    root = logging.getLogger()
    stdout_handler = logging.StreamHandler(sys.stdout)
    root.addHandler(stdout_handler)

    server = create_mcp_server(
        MCPServerConfig(name="test-local-mcp", instructions="Test server", log_level="WARNING")
    )

    # Confirm no root handler writes to stdout
    assert all(
        not (isinstance(h, logging.StreamHandler) and h.stream is sys.stdout)
        for h in root.handlers
    )
    assert any(
        isinstance(h, logging.StreamHandler) and h.stream is sys.stderr
        for h in root.handlers
    )

    @server.tool()
    def echo(msg: str) -> dict[str, str]:
        return {"echo": msg}

    maybe_tools = server.list_tools()
    tools = await maybe_tools if inspect.isawaitable(maybe_tools) else maybe_tools
    assert [t.name for t in tools] == ["echo"]


def test_parse_mcp_args_and_format_tool_error() -> None:
    cfg = parse_mcp_args(
        [
            "--transport",
            "streamable-http",
            "--host",
            "0.0.0.0",
            "--port",
            "9090",
            "--log-level",
            "DEBUG",
        ],
        default_config=MCPServerConfig(name="geo-srv"),
    )
    assert cfg.name == "geo-srv"
    assert cfg.transport == MCPTransport.STREAMABLE_HTTP
    assert cfg.host == "0.0.0.0"
    assert cfg.port == 9090
    assert cfg.log_level == "DEBUG"

    err = format_tool_error(RuntimeError("bad CRS"), code="CRS_ERROR")
    assert err == {"ok": False, "error": {"code": "CRS_ERROR", "message": "bad CRS"}}
