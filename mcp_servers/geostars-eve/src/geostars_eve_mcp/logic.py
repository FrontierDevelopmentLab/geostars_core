"""Pure tool business logic for the ``geostars-eve`` MCP server (EVE API v1.9+)."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator, Sequence
from contextlib import asynccontextmanager
from typing import Any

from geostars_eve_mcp.client import EVEClient
from geostars_eve_mcp.config import (
    DEFAULT_K,
    DEFAULT_PUBLIC_COLLECTIONS,
    DEFAULT_RAG_MCP_SERVERS,
    DEFAULT_STREAM_TIMEOUT,
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def _managed_client(
    client: EVEClient | None = None,
    *,
    base_url: str | None = None,
) -> AsyncIterator[EVEClient]:
    if client is not None:
        yield client
        return
    async with EVEClient(base_url=base_url) as created:
        yield created


def _normalize_str_list(
    raw: str | Sequence[str] | None,
    *,
    default: Sequence[str] | None = None,
) -> list[str]:
    if raw is None:
        return list(default) if default is not None else []
    if isinstance(raw, str):
        items = [part.strip() for part in raw.split(",") if part.strip()]
        return items or (list(default) if default is not None else [])
    items = [str(part).strip() for part in raw if str(part).strip()]
    return items or (list(default) if default is not None else [])


async def _collect_agentic_stream(
    eve: EVEClient,
    conv_id: str,
    body: dict[str, Any],
) -> dict[str, Any]:
    """Stream ``POST /conversations/{id}/stream-generate-agentic`` and assemble full payload."""
    answer_tokens: list[str] = []
    sources: list[Any] = []
    tool_calls: list[Any] = []
    tool_results: list[Any] = []
    error_msg: str | None = None
    latencies: Any = None
    trace: Any = None
    trace_id: Any = None
    citations: Any = None
    usage: Any = None
    artifact_ids: Any = None

    async for event in eve.stream_sse(
        f"/conversations/{conv_id}/stream-generate-agentic",
        json_body=body,
        timeout=DEFAULT_STREAM_TIMEOUT,
    ):
        ev_type = str(event.get("type", ""))
        if ev_type == "token":
            answer_tokens.append(str(event.get("content", "")))
        elif ev_type == "tool_call":
            tool_calls.append(event)
        elif ev_type == "tool_result":
            tool_results.append(event)
        elif ev_type == "source":
            sources.append(event.get("data", event))
        elif ev_type == "error":
            error_msg = str(event.get("message") or event)
            break
        elif ev_type == "final":
            if not answer_tokens and event.get("content"):
                answer_tokens.append(str(event["content"]))
            if not answer_tokens and event.get("answer"):
                answer_tokens.append(str(event["answer"]))
            if not sources:
                for key in ("sources_retrieved", "documents", "citations"):
                    val = event.get(key)
                    if isinstance(val, list) and val:
                        sources.extend(val)
                        break
            latencies = event.get("latencies")
            trace = event.get("trace")
            trace_id = event.get("trace_id")
            citations = event.get("citations")
            usage = event.get("usage")
            artifact_ids = event.get("artifact_ids")
            if event.get("error") is not None and error_msg is None:
                error_msg = str(event["error"])
            break

    assembled: dict[str, Any] = {
        "ok": error_msg is None,
        "answer": "".join(answer_tokens),
        "sources": sources,
        "tool_calls": tool_calls,
        "tool_results": tool_results,
        "conversation_id": conv_id,
    }
    if trace is not None:
        assembled["trace"] = trace
    if trace_id is not None:
        assembled["trace_id"] = trace_id
    if citations is not None:
        assembled["citations"] = citations
    if latencies is not None:
        assembled["latencies"] = latencies
    if usage is not None:
        assembled["usage"] = usage
    if artifact_ids:
        assembled["artifact_ids"] = artifact_ids
    if error_msg is not None:
        assembled["error"] = error_msg
    return assembled


async def check_health(
    *,
    base_url: str | None = None,
    client: EVEClient | None = None,
) -> dict[str, Any]:
    """Check unauthenticated EVE API health status (``GET /health``)."""
    async with _managed_client(client, base_url=base_url) as eve:
        data = await eve.get("/health", auth_required=False, timeout=15.0)
        payload: dict[str, Any] = data if isinstance(data, dict) else {"raw": data}
        return {
            "ok": True,
            "base_url": eve.base_url,
            "health": payload,
        }


async def check_account(
    *,
    base_url: str | None = None,
    client: EVEClient | None = None,
) -> dict[str, Any]:
    """Verify ``EVE_API_KEY`` via ``GET /users/me`` and fetch monthly token usage."""
    async with _managed_client(client, base_url=base_url) as eve:
        me = await eve.get("/users/me", auth_required=True, timeout=15.0)
        usage: Any = None
        try:
            usage = await eve.get("/users/me/token-usage", auth_required=True, timeout=15.0)
        except Exception as exc:
            logger.warning("Could not fetch EVE token usage: %s", exc)
        return {
            "ok": True,
            "authenticated": True,
            "base_url": eve.base_url,
            "user": me,
            "token_usage": usage,
        }


async def list_collections(
    *,
    base_url: str | None = None,
    client: EVEClient | None = None,
) -> dict[str, Any]:
    """List public EO document collections (``GET /collections/public``, unauthenticated)."""
    async with _managed_client(client, base_url=base_url) as eve:
        raw = await eve.get("/collections/public", auth_required=False, timeout=20.0)
        if isinstance(raw, dict) and isinstance(raw.get("data"), list):
            items = raw["data"]
            meta = raw.get("meta")
        elif isinstance(raw, list):
            items = raw
            meta = None
        else:
            items = []
            meta = None
        return {
            "ok": True,
            "base_url": eve.base_url,
            "count": len(items),
            "collections": items,
            "meta": meta,
        }


async def retrieve_passages(
    query: str,
    *,
    collections: str | Sequence[str] | None = None,
    k: int = DEFAULT_K,
    score_threshold: float = 0.6,
    year: Sequence[int] | None = None,
    filters: dict[str, Any] | None = None,
    client: EVEClient | None = None,
) -> dict[str, Any]:
    """Retrieve ranked EO passages directly from EVE collections (``POST /retrieve``)."""
    if not query.strip():
        raise ValueError("query must be a non-empty string.")
    public_collections = _normalize_str_list(collections, default=DEFAULT_PUBLIC_COLLECTIONS)
    body: dict[str, Any] = {
        "query": query.strip(),
        "public_collections": public_collections,
        "k": int(k),
        "score_threshold": float(score_threshold),
    }
    if year is not None:
        body["year"] = [int(y) for y in year]
    if filters is not None:
        body["filters"] = dict(filters)

    async with _managed_client(client) as eve:
        raw = await eve.post("/retrieve", json_body=body, auth_required=True, timeout=60.0)
        return {
            "ok": True,
            "query": query.strip(),
            "public_collections": public_collections,
            "k": int(k),
            "result": raw,
        }


async def query_eve_rag(
    question: str,
    *,
    collections: str | Sequence[str] | None = None,
    k: int = DEFAULT_K,
    temperature: float = 0.0,
    llm_type: str | None = None,
    score_threshold: float = 0.6,
    stream: bool = True,
    client: EVEClient | None = None,
) -> dict[str, Any]:
    """Query EVE's EO RAG assistant via the forward-compatible agentic endpoint.

    Uses ``POST /conversations/{id}/stream-generate-agentic`` (or
    ``/generate-agentic`` when ``stream=False``) with ``public_mcp_servers=["eve_retrieval"]``
    and the requested ``public_collections`` — replacing EVE's deprecated
    ``/stream_messages`` route. Always deletes the temporary conversation in ``finally``.
    """
    if not question.strip():
        raise ValueError("question must be a non-empty string.")
    public_collections = _normalize_str_list(collections, default=DEFAULT_PUBLIC_COLLECTIONS)
    rag_servers = list(DEFAULT_RAG_MCP_SERVERS)

    async with _managed_client(client) as eve:
        conv = await eve.post(
            "/conversations",
            json_body={"name": "geostars-eve-query"},
            auth_required=True,
        )
        conv_id = str(conv["id"])

        body: dict[str, Any] = {
            "query": question.strip(),
            "public_collections": public_collections,
            "public_mcp_servers": rag_servers,
            "k": int(k),
            "temperature": float(temperature),
            "score_threshold": float(score_threshold),
        }
        if llm_type:
            body["llm_type"] = llm_type.strip()

        try:
            if stream:
                result = await _collect_agentic_stream(eve, conv_id, body)
                result["public_collections"] = public_collections
                result["public_mcp_servers"] = rag_servers
            else:
                msg = await eve.post(
                    f"/conversations/{conv_id}/generate-agentic",
                    json_body=body,
                    auth_required=True,
                    timeout=DEFAULT_STREAM_TIMEOUT,
                )
                payload = msg if isinstance(msg, dict) else {}
                answer = str(payload.get("answer") or payload.get("content") or "")
                sources: list[Any] = []
                for key in ("sources_retrieved", "documents", "citations"):
                    val = payload.get(key)
                    if isinstance(val, list) and val:
                        sources = list(val)
                        break
                result = {
                    "ok": payload.get("error") is None,
                    "answer": answer,
                    "sources": sources,
                    "public_collections": public_collections,
                    "public_mcp_servers": rag_servers,
                    "conversation_id": conv_id,
                }
                for opt_key in (
                    "trace",
                    "trace_id",
                    "citations",
                    "latencies",
                    "usage",
                    "artifact_ids",
                ):
                    opt_val = payload.get(opt_key)
                    if opt_val is not None and (opt_key != "artifact_ids" or bool(opt_val)):
                        result[opt_key] = opt_val
                if payload.get("error") is not None:
                    result["error"] = str(payload["error"])
        finally:
            try:
                await eve.delete(f"/conversations/{conv_id}", auth_required=True)
            except Exception as exc:
                logger.warning("Failed to delete temporary EVE conversation %s: %s", conv_id, exc)

        return result


async def list_mcp_servers(
    *,
    client: EVEClient | None = None,
) -> dict[str, Any]:
    """List hosted ESA/community MCP tool servers available inside EVE (``GET /mcp-servers``)."""
    async with _managed_client(client) as eve:
        raw = await eve.get("/mcp-servers", auth_required=True, timeout=20.0)
        if isinstance(raw, dict) and isinstance(raw.get("data"), list):
            servers = raw["data"]
            meta = raw.get("meta")
        elif isinstance(raw, list):
            servers = raw
            meta = None
        else:
            servers = []
            meta = None
        return {
            "ok": True,
            "base_url": eve.base_url,
            "count": len(servers),
            "mcp_servers": servers,
            "meta": meta,
        }


async def query_eve_agentic(
    question: str,
    *,
    mcp_servers: str | Sequence[str] | None = None,
    collections: str | Sequence[str] | None = None,
    skills: str | Sequence[str] | None = None,
    temperature: float = 0.1,
    max_new_tokens: int = 8192,
    llm_type: str | None = None,
    agent: str | None = None,
    client: EVEClient | None = None,
) -> dict[str, Any]:
    """Run EVE's agentic pipeline (``POST /conversations/{id}/stream-generate-agentic``)."""
    if not question.strip():
        raise ValueError("question must be a non-empty string.")

    selected_servers = _normalize_str_list(mcp_servers)
    selected_collections = _normalize_str_list(collections)
    selected_skills = _normalize_str_list(skills)

    async with _managed_client(client) as eve:
        conv = await eve.post(
            "/conversations",
            json_body={"name": "geostars-eve-agentic"},
            auth_required=True,
        )
        conv_id = str(conv["id"])

        body: dict[str, Any] = {
            "query": question.strip(),
            "temperature": float(temperature),
            "max_new_tokens": int(max_new_tokens),
            "public_mcp_servers": selected_servers,
        }
        if selected_collections:
            body["public_collections"] = selected_collections
        if selected_skills:
            body["skills"] = selected_skills
        if llm_type:
            body["llm_type"] = llm_type.strip()
        if agent:
            body["agent"] = agent.strip()

        try:
            result = await _collect_agentic_stream(eve, conv_id, body)
            result["public_mcp_servers"] = selected_servers
            if selected_collections:
                result["public_collections"] = selected_collections
        finally:
            try:
                await eve.delete(f"/conversations/{conv_id}", auth_required=True)
            except Exception as exc:
                logger.warning("Failed to delete temporary EVE conversation %s: %s", conv_id, exc)

        return result


async def list_models(
    *,
    client: EVEClient | None = None,
) -> dict[str, Any]:
    """List platform, provider, and custom models exposed by EVE (``GET /models``)."""
    async with _managed_client(client) as eve:
        raw = await eve.get("/models", auth_required=True, timeout=20.0)
        payload = raw if isinstance(raw, dict) else {"raw": raw}
        raw_platform = payload.get("platform")
        platform: list[Any] = raw_platform if isinstance(raw_platform, list) else []
        return {
            "ok": True,
            "base_url": eve.base_url,
            "platform_count": len(platform),
            "models": payload,
        }


async def query_eve_llm(
    question: str,
    *,
    llm_type: str = "eve_jsc",
    custom_model_id: str | None = None,
    temperature: float = 0.0,
    max_new_tokens: int = 4096,
    client: EVEClient | None = None,
) -> dict[str, Any]:
    """Query an EVE platform model directly with no RAG collections and no MCP servers.

    Uses ``POST /conversations/{id}/stream-generate-agentic`` with empty
    ``public_collections=[]`` and ``public_mcp_servers=[]`` (avoiding the legacy
    ``/generate-llm`` route) and always deletes the temporary conversation in ``finally``.
    """
    if not question.strip():
        raise ValueError("question must be a non-empty string.")

    async with _managed_client(client) as eve:
        conv = await eve.post(
            "/conversations",
            json_body={"name": "geostars-eve-llm"},
            auth_required=True,
        )
        conv_id = str(conv["id"])

        body: dict[str, Any] = {
            "query": question.strip(),
            "public_collections": [],
            "public_mcp_servers": [],
            "temperature": float(temperature),
            "max_new_tokens": int(max_new_tokens),
        }
        if llm_type.strip():
            body["llm_type"] = llm_type.strip()
        if custom_model_id and custom_model_id.strip():
            body["custom_model_id"] = custom_model_id.strip()

        try:
            result = await _collect_agentic_stream(eve, conv_id, body)
            result["llm_type"] = body.get("llm_type")
            result["public_collections"] = []
            result["public_mcp_servers"] = []
        finally:
            try:
                await eve.delete(f"/conversations/{conv_id}", auth_required=True)
            except Exception as exc:
                logger.warning("Failed to delete temporary EVE conversation %s: %s", conv_id, exc)

        return result
