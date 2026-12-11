"""GeoSTARS MCP server for the European Space Agency Earth Virtual Expert (EVE) API."""

from geostars_eve_mcp.client import (
    EVEAPIError,
    EVEAuthError,
    EVEClient,
    EVEClientError,
    EVEStreamError,
)
from geostars_eve_mcp.config import (
    DEFAULT_EVE_BASE_URL,
    DEFAULT_K,
    DEFAULT_PUBLIC_COLLECTIONS,
    DEFAULT_RAG_MCP_SERVERS,
    EVEConfig,
    resolve_eve_config,
)
from geostars_eve_mcp.logic import (
    check_account,
    check_health,
    list_collections,
    list_mcp_servers,
    list_models,
    query_eve_agentic,
    query_eve_llm,
    query_eve_rag,
    retrieve_passages,
)

__all__ = [
    "DEFAULT_EVE_BASE_URL",
    "DEFAULT_K",
    "DEFAULT_PUBLIC_COLLECTIONS",
    "DEFAULT_RAG_MCP_SERVERS",
    "EVEAPIError",
    "EVEAuthError",
    "EVEClient",
    "EVEClientError",
    "EVEConfig",
    "EVEStreamError",
    "check_account",
    "check_health",
    "list_collections",
    "list_mcp_servers",
    "list_models",
    "query_eve_agentic",
    "query_eve_llm",
    "query_eve_rag",
    "resolve_eve_config",
    "retrieve_passages",
]
