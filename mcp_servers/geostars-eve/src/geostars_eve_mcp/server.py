"""Local MCP server exposing the ESA Earth Virtual Expert (EVE) API v1.9+."""

from __future__ import annotations

from typing import Any

from geostars_core.mcp import MCPServerConfig, create_mcp_server, format_tool_error, run_mcp_server
from geostars_eve_mcp.config import DEFAULT_K
from geostars_eve_mcp.logic import (
    check_account,
    check_health,
    list_collections,
    list_mcp_servers,
    list_models,
    query_eve_rag,
    retrieve_passages,
)
from geostars_eve_mcp.logic import (
    query_eve_agentic as run_eve_agentic,
)
from geostars_eve_mcp.logic import (
    query_eve_llm as run_eve_llm,
)

server = create_mcp_server(
    MCPServerConfig(
        name="geostars-eve",
        instructions=(
            "European Space Agency Earth Virtual Expert (EVE) MCP server: provides health and "
            "account/quota checks, public EO collection discovery, direct RAG passage retrieval "
            "(ESA EO Knowledge Base, EVE open access, Wiley AI Gateway, Wikipedia EO), RAG "
            "question answering, hosted EVE MCP tool server discovery, and agentic queries."
        ),
    )
)


@server.tool()
async def check_eve_health(base_url: str | None = None) -> dict[str, Any]:
    """Check ESA EVE API health, version, and environment status (unauthenticated)."""
    try:
        return await check_health(base_url=base_url)
    except Exception as exc:
        return format_tool_error(exc, code="eve_health_failed")


@server.tool()
async def check_eve_account() -> dict[str, Any]:
    """Verify configured EVE API key via GET /users/me and inspect monthly token budget."""
    try:
        return await check_account()
    except Exception as exc:
        return format_tool_error(exc, code="eve_account_failed")


@server.tool()
async def list_eve_collections(base_url: str | None = None) -> dict[str, Any]:
    """List publicly available ESA EVE Earth Observation document collections (unauthenticated)."""
    try:
        return await list_collections(base_url=base_url)
    except Exception as exc:
        return format_tool_error(exc, code="eve_collections_failed")


@server.tool()
async def retrieve_eve_passages(
    query: str,
    collections: str | list[str] | None = None,
    k: int = DEFAULT_K,
    score_threshold: float = 0.6,
    year: list[int] | None = None,
) -> dict[str, Any]:
    """Retrieve ranked EO literature and knowledge-base passages directly from EVE (POST /retrieve)
    without running LLM generation."""
    try:
        return await retrieve_passages(
            query,
            collections=collections,
            k=k,
            score_threshold=score_threshold,
            year=year,
        )
    except Exception as exc:
        return format_tool_error(exc, code="eve_retrieve_failed")


@server.tool()
async def query_eve(
    question: str,
    collections: str | list[str] | None = None,
    k: int = DEFAULT_K,
    temperature: float = 0.0,
    llm_type: str | None = None,
    score_threshold: float = 0.6,
) -> dict[str, Any]:
    """Query the ESA EVE EO RAG assistant via /stream-generate-agentic with eve_retrieval
    and return the assembled answer, sources/citations, trace, and latencies.
    Uses a temporary conversation that is automatically deleted after the query."""
    try:
        return await query_eve_rag(
            question,
            collections=collections,
            k=k,
            temperature=temperature,
            llm_type=llm_type,
            score_threshold=score_threshold,
        )
    except Exception as exc:
        return format_tool_error(exc, code="eve_query_failed")


@server.tool()
async def list_eve_mcp_servers() -> dict[str, Any]:
    """List ESA and community MCP tool servers hosted inside EVE (GET /mcp-servers)."""
    try:
        return await list_mcp_servers()
    except Exception as exc:
        return format_tool_error(exc, code="eve_mcp_servers_failed")


@server.tool()
async def query_eve_agentic(
    question: str,
    mcp_servers: str | list[str] | None = None,
    collections: str | list[str] | None = None,
    skills: str | list[str] | None = None,
    temperature: float = 0.1,
    max_new_tokens: int = 8192,
    llm_type: str | None = None,
    agent: str | None = None,
) -> dict[str, Any]:
    """Run ESA EVE's agentic pipeline with selected hosted MCP servers (e.g., gdacs, effis,
    geocode) and return the final answer, tool/reasoning trace, citations, usage, and sources."""
    try:
        return await run_eve_agentic(
            question,
            mcp_servers=mcp_servers,
            collections=collections,
            skills=skills,
            temperature=temperature,
            max_new_tokens=max_new_tokens,
            llm_type=llm_type,
            agent=agent,
        )
    except Exception as exc:
        return format_tool_error(exc, code="eve_agentic_failed")


@server.tool()
async def list_eve_models() -> dict[str, Any]:
    """List platform, provider, and custom models available in ESA EVE (GET /models)."""
    try:
        return await list_models()
    except Exception as exc:
        return format_tool_error(exc, code="eve_models_failed")


@server.tool()
async def query_eve_llm(
    question: str,
    llm_type: str = "eve_jsc",
    custom_model_id: str | None = None,
    temperature: float = 0.0,
    max_new_tokens: int = 4096,
) -> dict[str, Any]:
    """Query an ESA EVE model directly with no RAG collections and no MCP servers
    (e.g. llm_type='eve_jsc', 'fallback', or 'jsc_large') for pure-model evaluation."""
    try:
        return await run_eve_llm(
            question,
            llm_type=llm_type,
            custom_model_id=custom_model_id,
            temperature=temperature,
            max_new_tokens=max_new_tokens,
        )
    except Exception as exc:
        return format_tool_error(exc, code="eve_llm_failed")


def main() -> None:
    """Run the geostars-eve MCP server."""
    run_mcp_server(server)


if __name__ == "__main__":
    main()
