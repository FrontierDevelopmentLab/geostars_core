"""Configuration models for local and HTTP MCP servers."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class MCPTransport(StrEnum):
    """Supported Model Context Protocol server transports."""

    STDIO = "stdio"
    STREAMABLE_HTTP = "streamable-http"


class MCPServerConfig(BaseModel):
    """Declarative runtime configuration for an ``MCPServer`` / ``FastMCP`` instance."""

    model_config = ConfigDict(frozen=True)

    name: str = Field(..., min_length=1)
    instructions: str | None = None
    transport: MCPTransport = MCPTransport.STDIO
    host: str = "127.0.0.1"
    port: int = Field(default=8000, ge=1, le=65535)
    log_level: str = "INFO"
