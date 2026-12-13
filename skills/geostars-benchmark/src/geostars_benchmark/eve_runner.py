"""Async ESA EVE runner, index-presence checker, retries, and full execution tracing."""

from __future__ import annotations

import ast
import asyncio
import json
import logging
import os
import re
import time
from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx

from geostars_benchmark.arms import (
    DEFAULT_PUBLIC_COLLECTIONS,
    GEE_CODEGEN_PROMPT_TEMPLATE,
    prompt_hash,
)
from geostars_benchmark.io_utils import (
    append_jsonl,
    append_stage_timing,
    atomic_write_json,
    atomic_write_text,
    ensure_host_writable_dir,
    read_jsonl,
)
from geostars_benchmark.tracing import (
    append_trace_event,
    extract_thinking_from_payload,
    extract_thinking_from_text,
)
from geostars_core.benchmark.dataset import extract_doi
from geostars_core.benchmark.models import (
    ArmConfig,
    ArmModality,
    ArmResponse,
    BenchmarkQuestion,
    FinalCodeArtifact,
    SplitManifest,
    StageTiming,
    SystemSnapshot,
    TraceEvent,
    TraceEventType,
)
from geostars_core.benchmark.numeric import extract_claims_from_text

logger = logging.getLogger(__name__)

DEFAULT_EVE_BASE_URL = "https://eve-chat.chat/api"
DEFAULT_TIMEOUT = 120.0
DEFAULT_STREAM_TIMEOUT = 240.0
DEFAULT_MAX_RETRIES = 2
DEFAULT_RETRY_BACKOFF_S = 1.0
RETRYABLE_STATUS_CODES: frozenset[int] = frozenset({408, 429, 500, 502, 503, 504})

_THINKING_EVENT_TYPES: frozenset[str] = frozenset(
    {"thinking", "reasoning", "thought", "reasoning_content", "reasoning_token"}
)
_PY_FENCE_RE = re.compile(r"```(?:python|py)\s*\n(.*?)```", re.DOTALL | re.IGNORECASE)
_ANY_FENCE_RE = re.compile(r"```\s*\n(.*?)```", re.DOTALL)
_MERMAID_FENCE_RE = re.compile(r"```mermaid\s*\n(.*?)```", re.DOTALL | re.IGNORECASE)


def _utc_now() -> str:
    return datetime.now(UTC).isoformat()


def _make_trace_emitter(
    *log_paths: Path | None,
) -> Callable[[TraceEvent], None] | None:
    targets: list[Path] = []
    seen: set[Path] = set()
    for p in log_paths:
        if p is None:
            continue
        resolved = p.resolve()
        if resolved not in seen:
            seen.add(resolved)
            targets.append(p)
    if not targets:
        return None

    def _emit(event: TraceEvent) -> None:
        for target in targets:
            append_trace_event(target, event)

    return _emit


def _retry_delay_seconds(
    attempt: int,
    base_backoff_s: float,
    response: httpx.Response | None = None,
) -> float:
    if response is not None:
        raw_after = response.headers.get("Retry-After")
        if raw_after:
            try:
                parsed = float(raw_after.strip())
                if parsed >= 0:
                    return round(min(parsed, 60.0), 3)
            except ValueError:
                pass
    if base_backoff_s <= 0:
        return 0.0
    factor = float(2 ** max(0, attempt - 1))
    return round(min(base_backoff_s * factor, 60.0), 3)


def resolve_eve_credentials(
    *,
    base_url: str | None = None,
    api_key: str | None = None,
    home_dir: Path | None = None,
    env: Mapping[str, str] | None = None,
) -> tuple[str, str | None]:
    """Resolve ``(base_url, api_key)`` following ``geostars-eve`` precedence."""
    environ = env if env is not None else os.environ
    home = (home_dir or Path.home()).expanduser()
    cred_path = home / ".config" / "eve" / "credentials.json"

    file_key: str | None = None
    file_url: str | None = None
    if cred_path.is_file():
        try:
            loaded = json.loads(cred_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                raw_k = loaded.get("api_key")
                raw_u = loaded.get("base_url")
                if isinstance(raw_k, str) and raw_k.strip():
                    file_key = raw_k.strip()
                if isinstance(raw_u, str) and raw_u.strip():
                    file_url = raw_u.strip().rstrip("/")
        except (OSError, json.JSONDecodeError) as exc:
            logger.warning("Could not parse EVE credentials at %s: %s", cred_path, exc)

    resolved_key = (
        (api_key.strip() if api_key else None)
        or (environ.get("EVE_API_KEY", "").strip() or None)
        or file_key
    )
    resolved_url = (
        (base_url.strip().rstrip("/") if base_url else None)
        or (environ.get("EVE_BASE_URL", "").strip().rstrip("/") or None)
        or file_url
        or DEFAULT_EVE_BASE_URL
    )
    return (resolved_url, resolved_key)


class BenchmarkEVEClient:
    """Thin async HTTP + SSE client for ESA EVE v1.9+ runs with retries and trace hooks."""

    def __init__(
        self,
        *,
        base_url: str | None = None,
        api_key: str | None = None,
        timeout: float = DEFAULT_TIMEOUT,
        transport: httpx.AsyncBaseTransport | None = None,
        max_retries: int = DEFAULT_MAX_RETRIES,
        retry_backoff_s: float = DEFAULT_RETRY_BACKOFF_S,
        trace_sink: Callable[[TraceEvent], None] | None = None,
    ) -> None:
        resolved_url, resolved_key = resolve_eve_credentials(base_url=base_url, api_key=api_key)
        self.base_url = resolved_url
        self.api_key = resolved_key
        self._timeout = timeout
        self._transport = transport
        self.max_retries = max(0, int(max_retries))
        self.retry_backoff_s = max(0.0, float(retry_backoff_s))
        self._trace_sink = trace_sink
        self._http: httpx.AsyncClient | None = None

    async def __aenter__(self) -> BenchmarkEVEClient:
        self._http = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=self._timeout,
            transport=self._transport,
            headers={"Accept": "application/json"},
        )
        return self

    async def __aexit__(self, *_: Any) -> None:
        if self._http is not None:
            await self._http.aclose()
            self._http = None

    def _emit_trace(
        self,
        event: TraceEvent,
        sink: Callable[[TraceEvent], None] | None = None,
    ) -> None:
        active_sink = sink or self._trace_sink
        if active_sink is not None:
            active_sink(event)

    def _headers(self, *, auth: bool = True, accept: str = "application/json") -> dict[str, str]:
        hdrs = {"Accept": accept}
        if auth:
            if not self.api_key:
                raise RuntimeError(
                    "EVE API key is required (set EVE_API_KEY or run ./scripts/install.sh "
                    "to save ~/.config/eve/credentials.json)."
                )
            hdrs["Authorization"] = f"Bearer {self.api_key}"
        return hdrs

    async def _request_json_with_retries(
        self,
        method: str,
        path: str,
        *,
        json_body: dict[str, Any] | None = None,
        auth: bool = True,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int | None = None,
        ok_status_codes: frozenset[int] = frozenset(),
        stage: str = "eve",
        arm_id: str | None = None,
        question_id: str | None = None,
        trace_sink: Callable[[TraceEvent], None] | None = None,
        attempts_out: list[dict[str, Any]] | None = None,
    ) -> Any:
        assert self._http is not None
        retries_allowed = self.max_retries if max_retries is None else max(0, int(max_retries))
        max_attempts = retries_allowed + 1
        op = f"{method} {path}"
        req_payload: dict[str, Any] = {"method": method, "url": f"{self.base_url}{path}"}
        if json_body is not None:
            req_payload["body"] = json_body

        for attempt in range(1, max_attempts + 1):
            started_at = _utc_now()
            t0 = time.monotonic()
            resp: httpx.Response | None = None
            try:
                resp = await self._http.request(
                    method,
                    path,
                    json=json_body,
                    headers=self._headers(auth=auth),
                    timeout=timeout,
                )
                elapsed = round(time.monotonic() - t0, 3)
                ended_at = _utc_now()
                if resp.status_code in ok_status_codes:
                    att_rec: dict[str, Any] = {
                        "attempt": attempt,
                        "ok": True,
                        "status_code": resp.status_code,
                        "duration_s": elapsed,
                    }
                    if attempts_out is not None:
                        attempts_out.append(att_rec)
                    self._emit_trace(
                        TraceEvent(
                            event_type=TraceEventType.HTTP_CALL,
                            started_at=started_at,
                            ended_at=ended_at,
                            duration_s=elapsed,
                            stage=stage,
                            arm_id=arm_id,
                            question_id=question_id,
                            provider="eve",
                            operation=op,
                            attempt=attempt,
                            max_attempts=max_attempts,
                            ok=True,
                            status_code=resp.status_code,
                            request=req_payload,
                            response=None,
                        ),
                        sink=trace_sink,
                    )
                    return None

                if resp.status_code in RETRYABLE_STATUS_CODES and attempt < max_attempts:
                    delay_s = _retry_delay_seconds(attempt, self.retry_backoff_s, resp)
                    err_text = resp.text[:500] if resp.content else f"HTTP {resp.status_code}"
                    att_rec = {
                        "attempt": attempt,
                        "ok": False,
                        "status_code": resp.status_code,
                        "error_type": "HTTPStatusError",
                        "error": err_text,
                        "duration_s": elapsed,
                        "will_retry": True,
                        "retry_delay_s": delay_s,
                    }
                    if attempts_out is not None:
                        attempts_out.append(att_rec)
                    self._emit_trace(
                        TraceEvent(
                            event_type=TraceEventType.RETRY,
                            started_at=started_at,
                            ended_at=ended_at,
                            duration_s=elapsed,
                            stage=stage,
                            arm_id=arm_id,
                            question_id=question_id,
                            provider="eve",
                            operation=op,
                            attempt=attempt,
                            max_attempts=max_attempts,
                            is_retry=True,
                            retry_delay_s=delay_s,
                            ok=False,
                            status_code=resp.status_code,
                            request=req_payload,
                            error_type="HTTPStatusError",
                            error=err_text,
                        ),
                        sink=trace_sink,
                    )
                    if delay_s > 0:
                        await asyncio.sleep(delay_s)
                    continue

                resp.raise_for_status()
                parsed = resp.json() if resp.content else None
                att_rec = {
                    "attempt": attempt,
                    "ok": True,
                    "status_code": resp.status_code,
                    "duration_s": elapsed,
                }
                if attempts_out is not None:
                    attempts_out.append(att_rec)
                self._emit_trace(
                    TraceEvent(
                        event_type=TraceEventType.HTTP_CALL,
                        started_at=started_at,
                        ended_at=ended_at,
                        duration_s=elapsed,
                        stage=stage,
                        arm_id=arm_id,
                        question_id=question_id,
                        provider="eve",
                        operation=op,
                        attempt=attempt,
                        max_attempts=max_attempts,
                        ok=True,
                        status_code=resp.status_code,
                        request=req_payload,
                        response=parsed,
                    ),
                    sink=trace_sink,
                )
                return parsed
            except (httpx.TransportError, httpx.TimeoutException) as exc:
                elapsed = round(time.monotonic() - t0, 3)
                ended_at = _utc_now()
                will_retry = attempt < max_attempts
                retry_wait_s: float | None = (
                    _retry_delay_seconds(attempt, self.retry_backoff_s) if will_retry else None
                )
                att_rec = {
                    "attempt": attempt,
                    "ok": False,
                    "error_type": type(exc).__name__,
                    "error": str(exc),
                    "duration_s": elapsed,
                    "will_retry": will_retry,
                    "retry_delay_s": retry_wait_s,
                }
                if attempts_out is not None:
                    attempts_out.append(att_rec)
                self._emit_trace(
                    TraceEvent(
                        event_type=TraceEventType.RETRY if will_retry else TraceEventType.ERROR,
                        started_at=started_at,
                        ended_at=ended_at,
                        duration_s=elapsed,
                        stage=stage,
                        arm_id=arm_id,
                        question_id=question_id,
                        provider="eve",
                        operation=op,
                        attempt=attempt,
                        max_attempts=max_attempts,
                        is_retry=will_retry or attempt > 1,
                        retry_delay_s=retry_wait_s,
                        ok=False,
                        request=req_payload,
                        error_type=type(exc).__name__,
                        error=str(exc),
                    ),
                    sink=trace_sink,
                )
                if will_retry:
                    if retry_wait_s and retry_wait_s > 0:
                        await asyncio.sleep(retry_wait_s)
                    continue
                raise
            except httpx.HTTPStatusError as exc:
                elapsed = round(time.monotonic() - t0, 3)
                ended_at = _utc_now()
                status_code = exc.response.status_code if exc.response is not None else None
                err_body = (
                    exc.response.text[:1000]
                    if exc.response is not None and exc.response.content
                    else None
                )
                att_rec = {
                    "attempt": attempt,
                    "ok": False,
                    "status_code": status_code,
                    "error_type": type(exc).__name__,
                    "error": str(exc),
                    "duration_s": elapsed,
                    "will_retry": False,
                }
                if attempts_out is not None:
                    attempts_out.append(att_rec)
                self._emit_trace(
                    TraceEvent(
                        event_type=TraceEventType.ERROR,
                        started_at=started_at,
                        ended_at=ended_at,
                        duration_s=elapsed,
                        stage=stage,
                        arm_id=arm_id,
                        question_id=question_id,
                        provider="eve",
                        operation=op,
                        attempt=attempt,
                        max_attempts=max_attempts,
                        ok=False,
                        status_code=status_code,
                        request=req_payload,
                        response=err_body,
                        error_type=type(exc).__name__,
                        error=str(exc),
                    ),
                    sink=trace_sink,
                )
                raise
        raise RuntimeError(f"Exhausted retries for {op}")

    async def get(
        self,
        path: str,
        *,
        auth: bool = True,
        timeout: float = 20.0,
        stage: str = "eve",
        arm_id: str | None = None,
        question_id: str | None = None,
        trace_sink: Callable[[TraceEvent], None] | None = None,
    ) -> Any:
        return await self._request_json_with_retries(
            "GET",
            path,
            auth=auth,
            timeout=timeout,
            stage=stage,
            arm_id=arm_id,
            question_id=question_id,
            trace_sink=trace_sink,
        )

    async def post(
        self,
        path: str,
        *,
        json_body: dict[str, Any],
        auth: bool = True,
        timeout: float = DEFAULT_TIMEOUT,
        stage: str = "eve",
        arm_id: str | None = None,
        question_id: str | None = None,
        trace_sink: Callable[[TraceEvent], None] | None = None,
        attempts_out: list[dict[str, Any]] | None = None,
    ) -> Any:
        return await self._request_json_with_retries(
            "POST",
            path,
            json_body=json_body,
            auth=auth,
            timeout=timeout,
            stage=stage,
            arm_id=arm_id,
            question_id=question_id,
            trace_sink=trace_sink,
            attempts_out=attempts_out,
        )

    async def delete(
        self,
        path: str,
        *,
        auth: bool = True,
        timeout: float = 20.0,
        stage: str = "eve",
        arm_id: str | None = None,
        question_id: str | None = None,
        trace_sink: Callable[[TraceEvent], None] | None = None,
    ) -> None:
        await self._request_json_with_retries(
            "DELETE",
            path,
            auth=auth,
            timeout=timeout,
            max_retries=0,
            ok_status_codes=frozenset({200, 204, 404}),
            stage=stage,
            arm_id=arm_id,
            question_id=question_id,
            trace_sink=trace_sink,
        )

    async def stream_agentic(
        self,
        conv_id: str,
        body: dict[str, Any],
        *,
        timeout: float = DEFAULT_STREAM_TIMEOUT,
        stage: str = "eve",
        arm_id: str | None = None,
        question_id: str | None = None,
        trace_sink: Callable[[TraceEvent], None] | None = None,
        attempts_out: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Stream ``POST /conversations/{id}/stream-generate-agentic`` with retries & tracing."""
        assert self._http is not None
        path = f"/conversations/{conv_id}/stream-generate-agentic"
        op = f"POST {path}"
        max_attempts = self.max_retries + 1
        attempts: list[dict[str, Any]] = attempts_out if attempts_out is not None else []

        for attempt in range(1, max_attempts + 1):
            started_at = _utc_now()
            t0 = time.monotonic()
            tokens: list[str] = []
            thinking_chunks: list[str] = []
            sources: list[dict[str, Any]] = []
            tool_calls: list[dict[str, Any]] = []
            tool_results: list[dict[str, Any]] = []
            citations: list[dict[str, Any]] = []
            sse_events: list[dict[str, Any]] = []
            latencies: dict[str, Any] | None = None
            usage: list[dict[str, Any]] | None = None
            trace_id: str | None = None
            provider_trace: Any = None
            artifact_ids: list[Any] = []
            error_msg: str | None = None
            ttft: float | None = None
            status_code: int | None = None
            token_chunk_count = 0
            thinking_chunk_count = 0

            try:
                async with self._http.stream(
                    "POST",
                    path,
                    json=body,
                    headers=self._headers(auth=True, accept="text/event-stream"),
                    timeout=timeout,
                ) as response:
                    status_code = response.status_code
                    if status_code >= 400:
                        await response.aread()
                        if status_code in RETRYABLE_STATUS_CODES and attempt < max_attempts:
                            elapsed = round(time.monotonic() - t0, 3)
                            delay_s = _retry_delay_seconds(
                                attempt, self.retry_backoff_s, response
                            )
                            err_text = (
                                response.text[:500]
                                if response.content
                                else f"HTTP {status_code}"
                            )
                            attempts.append(
                                {
                                    "attempt": attempt,
                                    "ok": False,
                                    "status_code": status_code,
                                    "error_type": "HTTPStatusError",
                                    "error": err_text,
                                    "duration_s": elapsed,
                                    "will_retry": True,
                                    "retry_delay_s": delay_s,
                                }
                            )
                            self._emit_trace(
                                TraceEvent(
                                    event_type=TraceEventType.RETRY,
                                    started_at=started_at,
                                    ended_at=_utc_now(),
                                    duration_s=elapsed,
                                    stage=stage,
                                    arm_id=arm_id,
                                    question_id=question_id,
                                    provider="eve",
                                    operation=op,
                                    attempt=attempt,
                                    max_attempts=max_attempts,
                                    is_retry=True,
                                    retry_delay_s=delay_s,
                                    ok=False,
                                    status_code=status_code,
                                    request={"url": f"{self.base_url}{path}", "body": body},
                                    error_type="HTTPStatusError",
                                    error=err_text,
                                ),
                                sink=trace_sink,
                            )
                            if delay_s > 0:
                                await asyncio.sleep(delay_s)
                            continue
                        response.raise_for_status()

                    async for line in response.aiter_lines():
                        stripped = line.strip()
                        if not stripped or not stripped.startswith("data:"):
                            continue
                        payload_str = stripped[5:].strip()
                        if not payload_str or payload_str == "[DONE]":
                            break
                        ev = json.loads(payload_str)
                        if not isinstance(ev, dict):
                            continue
                        ev_type = str(ev.get("type", ""))
                        if ev_type == "token":
                            if ttft is None:
                                ttft = time.monotonic() - t0
                            token_chunk_count += 1
                            tokens.append(str(ev.get("content", "")))
                        elif ev_type in _THINKING_EVENT_TYPES:
                            thinking_chunk_count += 1
                            chunk = str(
                                ev.get("content")
                                or ev.get("thinking")
                                or ev.get("reasoning")
                                or ev.get("text")
                                or ""
                            )
                            if chunk:
                                thinking_chunks.append(chunk)
                        elif ev_type == "tool_call":
                            tool_calls.append(ev)
                            sse_events.append(ev)
                        elif ev_type == "tool_result":
                            tool_results.append(ev)
                            sse_events.append(ev)
                        elif ev_type == "source":
                            data = ev.get("data", ev)
                            sources.append(
                                data if isinstance(data, dict) else {"text": str(data)}
                            )
                            sse_events.append(ev)
                        elif ev_type == "error":
                            error_msg = str(ev.get("message") or ev)
                            sse_events.append(ev)
                            break
                        elif ev_type == "final":
                            if not tokens and ev.get("content"):
                                tokens.append(str(ev["content"]))
                            if not tokens and ev.get("answer"):
                                tokens.append(str(ev["answer"]))
                            if not sources:
                                for key in ("sources_retrieved", "documents", "citations"):
                                    val = ev.get(key)
                                    if isinstance(val, list) and val:
                                        sources.extend(
                                            item
                                            if isinstance(item, dict)
                                            else {"text": str(item)}
                                            for item in val
                                        )
                                        break
                            raw_cits = ev.get("citations")
                            if isinstance(raw_cits, list):
                                citations = [
                                    c if isinstance(c, dict) else {"citation": str(c)}
                                    for c in raw_cits
                                ]
                            if isinstance(ev.get("latencies"), dict):
                                latencies = ev["latencies"]
                            if isinstance(ev.get("usage"), list):
                                usage = [u for u in ev["usage"] if isinstance(u, dict)]
                            if ev.get("trace_id") is not None:
                                trace_id = str(ev["trace_id"])
                            if ev.get("trace") is not None:
                                provider_trace = ev["trace"]
                            if isinstance(ev.get("artifact_ids"), list):
                                artifact_ids = list(ev["artifact_ids"])
                            final_think = extract_thinking_from_payload(ev)
                            if final_think and not thinking_chunks:
                                thinking_chunks.append(final_think)
                            if ev.get("error") is not None and error_msg is None:
                                error_msg = str(ev["error"])
                            sse_events.append(
                                {
                                    "type": "final",
                                    "trace_id": trace_id,
                                    "artifact_ids": artifact_ids,
                                    "sources_count": len(sources),
                                    "citations_count": len(citations),
                                    "has_trace": provider_trace is not None,
                                    "error": error_msg,
                                }
                            )
                            break
                        else:
                            sse_events.append(ev)

                elapsed = round(time.monotonic() - t0, 3)
                ended_at = _utc_now()
                if latencies and isinstance(latencies.get("first_token_latency"), (int, float)):
                    ttft = float(latencies["first_token_latency"])

                answer_text = "".join(tokens)
                thinking_text = "".join(thinking_chunks).strip()
                if not thinking_text:
                    thinking_text = extract_thinking_from_text(answer_text)
                if not thinking_text and provider_trace is not None:
                    thinking_text = extract_thinking_from_payload(provider_trace)

                attempts.append(
                    {
                        "attempt": attempt,
                        "ok": error_msg is None,
                        "status_code": status_code,
                        "duration_s": elapsed,
                        "error": error_msg,
                    }
                )
                _, _, _, _, models_used = _extract_token_totals(usage)
                self._emit_trace(
                    TraceEvent(
                        event_type=TraceEventType.LLM_CALL,
                        started_at=started_at,
                        ended_at=ended_at,
                        duration_s=elapsed,
                        stage=stage,
                        arm_id=arm_id,
                        question_id=question_id,
                        provider="eve",
                        model=models_used[0] if models_used else body.get("llm_type"),
                        operation=op,
                        attempt=attempt,
                        max_attempts=max_attempts,
                        is_retry=attempt > 1,
                        ok=error_msg is None,
                        status_code=status_code,
                        request={"url": f"{self.base_url}{path}", "body": body},
                        response={
                            "answer": answer_text,
                            "sources": sources,
                            "citations": citations,
                            "artifact_ids": artifact_ids,
                        },
                        thinking=thinking_text,
                        tool_calls=tool_calls,
                        tool_results=tool_results,
                        sse_events=sse_events,
                        provider_trace=provider_trace,
                        trace_id=trace_id,
                        usage=usage,
                        latencies=latencies,
                        error_type="EVEStreamError" if error_msg is not None else None,
                        error=error_msg,
                        metadata={
                            "conversation_id": conv_id,
                            "token_chunk_count": token_chunk_count,
                            "thinking_chunk_count": thinking_chunk_count,
                            "retry_count": max(0, attempt - 1),
                            "ttft_s": round(ttft, 3) if ttft is not None else None,
                        },
                    ),
                    sink=trace_sink,
                )

                return {
                    "ok": error_msg is None,
                    "answer": answer_text,
                    "thinking": thinking_text,
                    "sources": sources,
                    "citations": citations,
                    "tool_calls": tool_calls,
                    "tool_results": tool_results,
                    "sse_events": sse_events,
                    "provider_trace": provider_trace,
                    "artifact_ids": artifact_ids,
                    "latencies": latencies,
                    "usage": usage,
                    "trace_id": trace_id,
                    "latency_s": elapsed,
                    "ttft_s": round(ttft, 3) if ttft is not None else None,
                    "retry_count": max(0, attempt - 1),
                    "attempts": attempts,
                    "error": error_msg,
                }
            except (httpx.TransportError, httpx.TimeoutException) as exc:
                elapsed = round(time.monotonic() - t0, 3)
                ended_at = _utc_now()
                will_retry = attempt < max_attempts
                retry_wait_s: float | None = (
                    _retry_delay_seconds(attempt, self.retry_backoff_s) if will_retry else None
                )
                attempts.append(
                    {
                        "attempt": attempt,
                        "ok": False,
                        "status_code": status_code,
                        "error_type": type(exc).__name__,
                        "error": str(exc),
                        "duration_s": elapsed,
                        "will_retry": will_retry,
                        "retry_delay_s": retry_wait_s,
                    }
                )
                self._emit_trace(
                    TraceEvent(
                        event_type=TraceEventType.RETRY if will_retry else TraceEventType.ERROR,
                        started_at=started_at,
                        ended_at=ended_at,
                        duration_s=elapsed,
                        stage=stage,
                        arm_id=arm_id,
                        question_id=question_id,
                        provider="eve",
                        model=body.get("llm_type"),
                        operation=op,
                        attempt=attempt,
                        max_attempts=max_attempts,
                        is_retry=will_retry or attempt > 1,
                        retry_delay_s=retry_wait_s,
                        ok=False,
                        status_code=status_code,
                        request={"url": f"{self.base_url}{path}", "body": body},
                        error_type=type(exc).__name__,
                        error=str(exc),
                    ),
                    sink=trace_sink,
                )
                if will_retry:
                    if retry_wait_s and retry_wait_s > 0:
                        await asyncio.sleep(retry_wait_s)
                    continue
                raise
            except httpx.HTTPStatusError as exc:
                elapsed = round(time.monotonic() - t0, 3)
                ended_at = _utc_now()
                sc = exc.response.status_code if exc.response is not None else status_code
                err_body = (
                    exc.response.text[:1000]
                    if exc.response is not None and exc.response.content
                    else None
                )
                attempts.append(
                    {
                        "attempt": attempt,
                        "ok": False,
                        "status_code": sc,
                        "error_type": type(exc).__name__,
                        "error": str(exc),
                        "duration_s": elapsed,
                        "will_retry": False,
                    }
                )
                self._emit_trace(
                    TraceEvent(
                        event_type=TraceEventType.ERROR,
                        started_at=started_at,
                        ended_at=ended_at,
                        duration_s=elapsed,
                        stage=stage,
                        arm_id=arm_id,
                        question_id=question_id,
                        provider="eve",
                        model=body.get("llm_type"),
                        operation=op,
                        attempt=attempt,
                        max_attempts=max_attempts,
                        is_retry=attempt > 1,
                        ok=False,
                        status_code=sc,
                        request={"url": f"{self.base_url}{path}", "body": body},
                        response=err_body,
                        error_type=type(exc).__name__,
                        error=str(exc),
                    ),
                    sink=trace_sink,
                )
                raise
        raise RuntimeError(f"Exhausted retries for {op}")


def extract_python_code_block(text: str) -> tuple[str, str]:
    """Extract the final Python script and optional Mermaid block from a model response."""
    if not text:
        return ("", "")
    mermaid = ""
    m_matches = _MERMAID_FENCE_RE.findall(text)
    if m_matches:
        mermaid = m_matches[-1].strip()

    py_matches = _PY_FENCE_RE.findall(text)
    if py_matches:
        # Prefer the final python block (in case model revised code inline)
        return (py_matches[-1].strip(), mermaid)

    any_matches = _ANY_FENCE_RE.findall(text)
    for block in reversed(any_matches):
        if "def gee_main" in block or "import ee" in block:
            return (block.strip(), mermaid)
    if "def gee_main" in text and "import ee" in text:
        return (text.strip(), mermaid)
    return ("", mermaid)


def _check_python_ast(code: str) -> tuple[bool, str | None]:
    if not code.strip():
        return (False, "No Python code block returned.")
    try:
        ast.parse(code)
    except SyntaxError as exc:
        return (False, f"SyntaxError line {exc.lineno}: {exc.msg}")
    return (True, None)


def _extract_token_totals(
    usage: list[dict[str, Any]] | None,
) -> tuple[int | None, int | None, int | None, int | None, list[str]]:
    if not usage:
        return (None, None, None, None, [])
    inp = 0
    out = 0
    reas = 0
    tot = 0
    models: list[str] = []
    seen_any = False
    for entry in usage:
        if not isinstance(entry, dict):
            continue
        i_val = entry.get("input_tokens")
        o_val = entry.get("output_tokens")
        t_val = entry.get("total_tokens")
        if isinstance(i_val, (int, float)):
            inp += int(i_val)
            seen_any = True
        if isinstance(o_val, (int, float)):
            out += int(o_val)
            seen_any = True
        if isinstance(t_val, (int, float)):
            tot += int(t_val)
            seen_any = True
        o_det = entry.get("output_token_details")
        if isinstance(o_det, dict) and isinstance(o_det.get("reasoning"), (int, float)):
            reas += int(o_det["reasoning"])
        model = entry.get("model")
        if isinstance(model, str) and model.strip() and model.strip() not in models:
            models.append(model.strip())
    if not seen_any:
        return (None, None, None, None, models)
    if tot == 0 and (inp or out):
        tot = inp + out
    return (inp, out, reas, tot, models)


def _match_source_paper_in_passages(
    question: BenchmarkQuestion,
    passages: Sequence[dict[str, Any]],
) -> tuple[bool, float | None]:
    """Return ``(hit, top_score)`` if ``question.source_paper`` matches retrieved passages."""
    if not passages or question.source_paper is None:
        return (False, None)
    target_doi = (question.source_paper.doi or extract_doi(question.source_paper.url)).lower()
    target_title = re.sub(r"[^a-z0-9\s]", " ", question.source_paper.title.lower()).strip()
    target_tokens = {tok for tok in target_title.split() if len(tok) >= 4}

    top_score: float | None = None
    for passage in passages:
        raw_score = passage.get("reranking_score")
        if not isinstance(raw_score, (int, float)):
            raw_score = passage.get("score")
        if isinstance(raw_score, (int, float)):
            s_val = float(raw_score)
            if top_score is None or s_val > top_score:
                top_score = s_val
        blob = json.dumps(passage, ensure_ascii=False).lower()
        if target_doi and target_doi in blob:
            return (True, top_score)
        if target_title and len(target_title) >= 20 and target_title in blob:
            return (True, top_score)
        if len(target_tokens) >= 4:
            blob_tokens = set(re.findall(r"[a-z0-9]{4,}", blob))
            overlap = len(target_tokens & blob_tokens) / len(target_tokens)
            if overlap >= 0.72:
                return (True, top_score)
    return (False, top_score)


def _extract_retrieve_passages(raw: Any) -> list[dict[str, Any]]:
    if isinstance(raw, list):
        return [x if isinstance(x, dict) else {"text": str(x)} for x in raw]
    if isinstance(raw, dict):
        for key in ("retrieved_docs", "passages", "documents", "results", "data", "chunks"):
            val = raw.get(key)
            if isinstance(val, list):
                return [x if isinstance(x, dict) else {"text": str(x)} for x in val]
    return []


async def capture_eve_snapshot(
    client: BenchmarkEVEClient,
    arm: ArmConfig,
    *,
    split_id: str = "",
    notes: str = "",
    trace_sink: Callable[[TraceEvent], None] | None = None,
) -> SystemSnapshot:
    """Query ``GET /health`` and construct an immutable ``SystemSnapshot`` for ``arm``."""
    eve_version: str | None = None
    try:
        health = await client.get(
            "/health",
            auth=False,
            timeout=15.0,
            stage=f"eve:{arm.arm_id}",
            arm_id=arm.arm_id,
            trace_sink=trace_sink,
        )
        if isinstance(health, dict):
            raw_v = health.get("version") or health.get("app_version")
            if raw_v is not None:
                eve_version = str(raw_v)
    except Exception as exc:
        logger.warning("Could not query EVE /health for snapshot: %s", exc)

    p_hash = (
        prompt_hash(GEE_CODEGEN_PROMPT_TEMPLATE)
        if arm.modality == ArmModality.GEE_CODEGEN
        else prompt_hash("raw_question")
    )
    ts = datetime.now(UTC)
    snap_id = f"{arm.arm_id}_{eve_version or 'unknown'}_{ts.strftime('%Y%m%dT%H%M%SZ')}"
    return SystemSnapshot(
        snapshot_id=snap_id,
        captured_at=ts.isoformat(),
        arm_id=arm.arm_id,
        provider=arm.provider,
        eve_api_version=eve_version,
        eve_base_url=client.base_url,
        llm_type=arm.llm_type,
        custom_model_id=arm.custom_model_id,
        public_collections=list(arm.public_collections),
        public_mcp_servers=list(arm.public_mcp_servers),
        skills=list(arm.skills),
        agent=arm.agent,
        k=arm.k,
        score_threshold=arm.score_threshold,
        temperature=arm.temperature,
        prompt_template_hash=p_hash,
        split_id=split_id,
        notes=notes,
    )


async def check_index_presence(
    split: SplitManifest,
    *,
    collections: Sequence[str] | None = None,
    k: int = 5,
    client: BenchmarkEVEClient | None = None,
    trace_log: Path | None = None,
    max_retries: int = DEFAULT_MAX_RETRIES,
    retry_backoff_s: float = DEFAULT_RETRY_BACKOFF_S,
) -> SplitManifest:
    """Tag each question in ``split`` with ``in_eve_index`` via zero-token ``POST /retrieve``."""
    pub_cols = list(collections) if collections else list(DEFAULT_PUBLIC_COLLECTIONS)
    sink = _make_trace_emitter(trace_log)
    owned = client is None
    eve = client or BenchmarkEVEClient(
        max_retries=max_retries,
        retry_backoff_s=retry_backoff_s,
        trace_sink=sink,
    )
    if owned:
        await eve.__aenter__()
    try:
        updated_questions: list[BenchmarkQuestion] = []
        for q in split.questions:
            if q.source_paper is None or not (q.source_paper.title or q.source_paper.doi):
                updated_questions.append(q)
                continue
            query_str = q.source_paper.title or q.source_paper.doi
            try:
                raw = await eve.post(
                    "/retrieve",
                    json_body={
                        "query": query_str,
                        "public_collections": pub_cols,
                        "k": int(k),
                        "score_threshold": 0.4,
                    },
                    auth=True,
                    timeout=60.0,
                    stage="index_check",
                    question_id=q.id,
                    trace_sink=sink,
                )
                passages = _extract_retrieve_passages(raw)
                hit, top_score = _match_source_paper_in_passages(q, passages)
                updated_questions.append(
                    q.model_copy(
                        update={
                            "in_eve_index": hit,
                            "index_check_top_score": round(top_score, 4)
                            if top_score is not None
                            else None,
                        }
                    )
                )
            except Exception as exc:
                logger.warning("Index check failed for %s: %s", q.id, exc)
                updated_questions.append(q)
        return split.model_copy(update={"questions": updated_questions})
    finally:
        if owned:
            await eve.__aexit__(None, None, None)


async def run_eve_arm(
    split: SplitManifest,
    arm: ArmConfig,
    *,
    output_dir: Path,
    resume: bool = True,
    max_tokens: int | None = None,
    concurrency: int = 1,
    notes: str = "",
    client: BenchmarkEVEClient | None = None,
    trace_log: Path | None = None,
    max_retries: int = DEFAULT_MAX_RETRIES,
    retry_backoff_s: float = DEFAULT_RETRY_BACKOFF_S,
) -> tuple[list[ArmResponse], SystemSnapshot]:
    """Execute one EVE benchmark arm across ``split`` with resumable JSONL & full trace logs."""
    ensure_host_writable_dir(output_dir)
    resp_path = output_dir / "responses.jsonl"
    snap_path = output_dir / "snapshots.json"
    sink = _make_trace_emitter(output_dir / "traces.jsonl", trace_log)

    existing: dict[tuple[str, str], ArmResponse] = {}
    if resume and resp_path.exists():
        for rec in read_jsonl(resp_path):
            parsed = ArmResponse.model_validate(rec)
            existing[(parsed.question_id, parsed.arm_id)] = parsed

    owned = client is None
    eve = client or BenchmarkEVEClient(
        max_retries=max_retries,
        retry_backoff_s=retry_backoff_s,
        trace_sink=sink,
    )
    if owned:
        await eve.__aenter__()

    try:
        arm_started_at = _utc_now()
        t_arm0 = time.monotonic()
        snapshot = await capture_eve_snapshot(
            eve,
            arm,
            split_id=split.split_id,
            notes=notes,
            trace_sink=sink,
        )
        if sink is not None:
            sink(
                TraceEvent(
                    event_type=TraceEventType.STAGE,
                    started_at=arm_started_at,
                    stage=f"eve:{arm.arm_id}",
                    component="eve",
                    arm_id=arm.arm_id,
                    provider="eve",
                    operation="arm_start",
                    metadata={
                        "snapshot_id": snapshot.snapshot_id,
                        "eve_api_version": snapshot.eve_api_version,
                        "total_questions": len(split.questions),
                        "resume": resume,
                        "max_tokens": max_tokens,
                        "max_retries": eve.max_retries,
                    },
                )
            )
        resolved_models_seen: set[str] = set()
        tokens_spent = 0
        sem = asyncio.Semaphore(max(1, concurrency))
        results: list[ArmResponse] = []

        async def _run_one(q: BenchmarkQuestion) -> ArmResponse | None:
            nonlocal tokens_spent
            key = (q.id, arm.arm_id)
            if key in existing:
                if sink is not None:
                    sink(
                        TraceEvent(
                            event_type=TraceEventType.STAGE,
                            stage=f"eve:{arm.arm_id}",
                            component="eve",
                            arm_id=arm.arm_id,
                            question_id=q.id,
                            provider="eve",
                            operation="resume_skip",
                            metadata={"reason": "already_in_responses_jsonl"},
                        )
                    )
                return existing[key]
            if max_tokens is not None and tokens_spent >= max_tokens:
                logger.warning(
                    "Token budget cap (%d) reached; pausing %s before %s.",
                    max_tokens,
                    arm.arm_id,
                    q.id,
                )
                if sink is not None:
                    sink(
                        TraceEvent(
                            event_type=TraceEventType.STAGE,
                            stage=f"eve:{arm.arm_id}",
                            component="eve",
                            arm_id=arm.arm_id,
                            question_id=q.id,
                            provider="eve",
                            operation="token_budget_paused",
                            metadata={
                                "max_tokens": max_tokens,
                                "tokens_spent": tokens_spent,
                            },
                        )
                    )
                return None

            async with sem:
                resp = await _execute_single_question(
                    eve,
                    q,
                    arm,
                    snapshot,
                    output_dir=output_dir,
                    trace_sink=sink,
                )
                if resp.total_tokens:
                    tokens_spent += resp.total_tokens
                if resp.usage:
                    for u in resp.usage:
                        m = u.get("model")
                        if isinstance(m, str) and m.strip():
                            resolved_models_seen.add(m.strip())
                append_jsonl(resp_path, resp.model_dump(mode="json"))
                return resp

        if concurrency <= 1:
            for q in split.questions:
                res = await _run_one(q)
                if res is None:
                    break
                results.append(res)
        else:
            gathered = await asyncio.gather(*[_run_one(q) for q in split.questions])
            results = [r for r in gathered if r is not None]

        arm_duration_s = round(time.monotonic() - t_arm0, 3)
        arm_ended_at = _utc_now()
        snap_updates: dict[str, Any] = {"duration_s": arm_duration_s}
        if resolved_models_seen:
            snap_updates["resolved_models"] = sorted(resolved_models_seen)
        snapshot = snapshot.model_copy(update=snap_updates)

        # Merge snapshot into snapshots.json
        all_snaps: list[dict[str, Any]] = []
        if snap_path.exists():
            loaded = json.loads(snap_path.read_text(encoding="utf-8"))
            if isinstance(loaded, list):
                all_snaps = [
                    s for s in loaded if isinstance(s, dict) and s.get("arm_id") != arm.arm_id
                ]
        all_snaps.append(snapshot.model_dump(mode="json"))
        atomic_write_json(snap_path, all_snaps)
        append_stage_timing(
            output_dir / "timings.jsonl",
            StageTiming(
                stage=f"eve:{arm.arm_id}",
                component="eve",
                label=arm.label or arm.arm_id,
                duration_s=arm_duration_s,
                started_at=arm_started_at,
                ended_at=arm_ended_at,
                item_count=len(results),
                arm_id=arm.arm_id,
                source="measured",
                notes=notes,
            ),
        )
        if sink is not None:
            sink(
                TraceEvent(
                    event_type=TraceEventType.STAGE,
                    started_at=arm_started_at,
                    ended_at=arm_ended_at,
                    duration_s=arm_duration_s,
                    stage=f"eve:{arm.arm_id}",
                    component="eve",
                    arm_id=arm.arm_id,
                    provider="eve",
                    operation="arm_end",
                    metadata={
                        "completed": len(results),
                        "ok_count": sum(1 for r in results if r.ok),
                        "error_count": sum(1 for r in results if not r.ok),
                        "total_retries": sum(r.retry_count for r in results),
                        "tokens_spent": tokens_spent,
                        "resolved_models": sorted(resolved_models_seen),
                    },
                )
            )
        return (results, snapshot)
    finally:
        if owned:
            await eve.__aexit__(None, None, None)


async def _execute_single_question(
    eve: BenchmarkEVEClient,
    q: BenchmarkQuestion,
    arm: ArmConfig,
    snapshot: SystemSnapshot,
    *,
    output_dir: Path,
    trace_sink: Callable[[TraceEvent], None] | None = None,
) -> ArmResponse:
    t0 = time.monotonic()
    stage = f"eve:{arm.arm_id}"

    if arm.modality == ArmModality.RETRIEVAL_ONLY:
        attempts: list[dict[str, Any]] = []
        try:
            raw = await eve.post(
                "/retrieve",
                json_body={
                    "query": q.question,
                    "public_collections": arm.public_collections
                    or list(DEFAULT_PUBLIC_COLLECTIONS),
                    "k": arm.k,
                    "score_threshold": arm.score_threshold,
                },
                auth=True,
                timeout=60.0,
                stage=stage,
                arm_id=arm.arm_id,
                question_id=q.id,
                trace_sink=trace_sink,
                attempts_out=attempts,
            )
            passages = _extract_retrieve_passages(raw)
            joined_text = "\n\n".join(
                str(p.get("text") or p.get("content") or p.get("snippet") or "") for p in passages
            )
            return ArmResponse(
                question_id=q.id,
                arm_id=arm.arm_id,
                modality=arm.modality,
                snapshot_id=snapshot.snapshot_id,
                ok=True,
                answer=joined_text,
                claims=extract_claims_from_text(joined_text, source_ref="eve_retrieve"),
                sources=passages,
                latency_s=round(time.monotonic() - t0, 3),
                total_tokens=0,
                retry_count=max(0, len(attempts) - 1),
                attempts=attempts,
            )
        except Exception as exc:
            return ArmResponse(
                question_id=q.id,
                arm_id=arm.arm_id,
                modality=arm.modality,
                snapshot_id=snapshot.snapshot_id,
                ok=False,
                latency_s=round(time.monotonic() - t0, 3),
                retry_count=max(0, len(attempts) - 1),
                attempts=attempts,
                error=str(exc),
            )

    query_text = (
        GEE_CODEGEN_PROMPT_TEMPLATE.format(question=q.question)
        if arm.modality == ArmModality.GEE_CODEGEN
        else q.question
    )

    conv_id: str | None = None
    conv_attempts: list[dict[str, Any]] = []
    stream_attempts: list[dict[str, Any]] = []
    try:
        conv = await eve.post(
            "/conversations",
            json_body={"name": f"eobench-{arm.arm_id}-{q.id}"},
            auth=True,
            timeout=30.0,
            stage=stage,
            arm_id=arm.arm_id,
            question_id=q.id,
            trace_sink=trace_sink,
            attempts_out=conv_attempts,
        )
        conv_id = str(conv["id"])

        body: dict[str, Any] = {
            "query": query_text,
            "public_collections": list(arm.public_collections),
            "public_mcp_servers": list(arm.public_mcp_servers),
            "k": int(arm.k),
            "score_threshold": float(arm.score_threshold),
            "temperature": float(arm.temperature),
            "max_new_tokens": int(arm.max_new_tokens),
        }
        if arm.llm_type:
            body["llm_type"] = arm.llm_type
        if arm.custom_model_id:
            body["custom_model_id"] = arm.custom_model_id
        if arm.skills:
            body["skills"] = list(arm.skills)
        if arm.agent:
            body["agent"] = arm.agent

        streamed = await eve.stream_agentic(
            conv_id,
            body,
            stage=stage,
            arm_id=arm.arm_id,
            question_id=q.id,
            trace_sink=trace_sink,
            attempts_out=stream_attempts,
        )
        inp, out, reas, tot, _ = _extract_token_totals(streamed.get("usage"))
        answer = str(streamed.get("answer") or "")
        thinking = str(streamed.get("thinking") or "")
        total_retry_count = int(streamed.get("retry_count") or 0) + max(
            0, len(conv_attempts) - 1
        )
        final_code: FinalCodeArtifact | None = None

        if arm.modality == ArmModality.GEE_CODEGEN:
            code, mermaid = extract_python_code_block(answer)
            ast_ok, ast_err = _check_python_ast(code)
            script_path_str = ""
            if code:
                script_file = output_dir / "codegen" / arm.arm_id / f"{q.id}.py"
                atomic_write_text(script_file, code + "\n")
                script_path_str = str(script_file)
            final_code = FinalCodeArtifact(
                script_code=code,
                script_path=script_path_str,
                mermaid_dag=mermaid,
                ast_ok=ast_ok,
                exec_ok=None,  # Populated once executed in geostars-gee-analysis container
                error=ast_err,
            )

        return ArmResponse(
            question_id=q.id,
            arm_id=arm.arm_id,
            modality=arm.modality,
            snapshot_id=snapshot.snapshot_id,
            ok=bool(streamed.get("ok")),
            answer=answer,
            thinking=thinking,
            numeric_only=False,
            claims=extract_claims_from_text(answer, source_ref=arm.arm_id),
            sources=list(streamed.get("sources") or []),
            citations=list(streamed.get("citations") or []),
            tool_calls=list(streamed.get("tool_calls") or []),
            tool_results=list(streamed.get("tool_results") or []),
            final_code=final_code,
            latency_s=streamed.get("latency_s"),
            ttft_s=streamed.get("ttft_s"),
            input_tokens=inp,
            output_tokens=out,
            reasoning_tokens=reas,
            total_tokens=tot,
            latencies=streamed.get("latencies"),
            usage=streamed.get("usage"),
            trace_id=streamed.get("trace_id"),
            provider_trace=streamed.get("provider_trace"),
            retry_count=total_retry_count,
            attempts=stream_attempts,
            error=streamed.get("error"),
        )
    except Exception as exc:
        if trace_sink is not None and not isinstance(
            exc, (httpx.HTTPStatusError, httpx.TransportError, httpx.TimeoutException)
        ):
            trace_sink(
                TraceEvent(
                    event_type=TraceEventType.ERROR,
                    duration_s=round(time.monotonic() - t0, 3),
                    stage=stage,
                    arm_id=arm.arm_id,
                    question_id=q.id,
                    provider="eve",
                    operation="execute_single_question",
                    ok=False,
                    error_type=type(exc).__name__,
                    error=str(exc),
                )
            )
        final_attempts = stream_attempts if stream_attempts else conv_attempts
        retry_cnt = max(0, len(conv_attempts) - 1) + max(0, len(stream_attempts) - 1)
        return ArmResponse(
            question_id=q.id,
            arm_id=arm.arm_id,
            modality=arm.modality,
            snapshot_id=snapshot.snapshot_id,
            ok=False,
            latency_s=round(time.monotonic() - t0, 3),
            retry_count=retry_cnt,
            attempts=final_attempts,
            error=str(exc),
        )
    finally:
        if conv_id is not None:
            try:
                await eve.delete(
                    f"/conversations/{conv_id}",
                    auth=True,
                    stage=stage,
                    arm_id=arm.arm_id,
                    question_id=q.id,
                    trace_sink=trace_sink,
                )
            except Exception as exc:
                logger.warning("Failed to delete temporary EVE conversation %s: %s", conv_id, exc)
