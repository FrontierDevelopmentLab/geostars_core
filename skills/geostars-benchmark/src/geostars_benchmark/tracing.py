"""Execution trace logging, secret redaction, thinking extraction, and trace JSON bundling."""

from __future__ import annotations

import json
import os
import re
from collections import Counter
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from geostars_benchmark.io_utils import append_jsonl, atomic_write_json, read_jsonl
from geostars_core.benchmark.models import (
    ArmResponse,
    BenchmarkSummary,
    BenchmarkTrace,
    SplitManifest,
    StageTiming,
    SystemSnapshot,
    TraceEvent,
    TraceEventType,
    TraceStats,
)

_BEARER_SECRET_RE = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._\-]{8,}")
_EVE_KEY_RE = re.compile(r"\beve_[A-Za-z0-9._\-]{8,}\b")
_THINK_TAG_RE = re.compile(r"<(?:think|thinking)>(.*?)</(?:think|thinking)>", re.DOTALL | re.I)

_SECRET_KEY_EXACT: frozenset[str] = frozenset(
    {
        "authorization",
        "proxy-authorization",
        "api_key",
        "apikey",
        "x-api-key",
        "eve_api_key",
        "secret",
        "client_secret",
        "password",
        "passwd",
        "private_key",
        "access_token",
        "refresh_token",
        "auth_token",
        "bearer_token",
        "id_token",
        "credential",
        "credentials",
    }
)

_SECRET_KEY_SUBSTRINGS: tuple[str, ...] = (
    "api_key",
    "apikey",
    "secret",
    "password",
    "private_key",
    "authorization",
)


def _is_secret_key(key: str) -> bool:
    low = key.strip().lower().replace("-", "_")
    if low in _SECRET_KEY_EXACT or key.strip().lower() in _SECRET_KEY_EXACT:
        return True
    return any(sub in low for sub in _SECRET_KEY_SUBSTRINGS)


def redact_secrets(value: Any) -> Any:
    """Recursively mask API keys, Bearer tokens, and secret fields in trace payloads."""
    if isinstance(value, str):
        masked = _BEARER_SECRET_RE.sub("Bearer ***REDACTED***", value)
        return _EVE_KEY_RE.sub("eve_***REDACTED***", masked)
    if isinstance(value, Mapping):
        out: dict[str, Any] = {}
        for k, v in value.items():
            key_str = str(k)
            if _is_secret_key(key_str) and v not in (None, "", False):
                out[key_str] = "***REDACTED***"
            else:
                out[key_str] = redact_secrets(v)
        return out
    if isinstance(value, list):
        return [redact_secrets(item) for item in value]
    if isinstance(value, tuple):
        return [redact_secrets(item) for item in value]
    return value


def sanitize_trace_event(event: TraceEvent) -> TraceEvent:
    """Return a copy of ``event`` with all sensitive credentials redacted."""
    return event.model_copy(
        update={
            "request": redact_secrets(event.request),
            "response": redact_secrets(event.response),
            "thinking": redact_secrets(event.thinking) if event.thinking else "",
            "tool_calls": redact_secrets(event.tool_calls),
            "tool_results": redact_secrets(event.tool_results),
            "sse_events": redact_secrets(event.sse_events),
            "provider_trace": redact_secrets(event.provider_trace),
            "error": redact_secrets(event.error) if event.error is not None else None,
            "metadata": redact_secrets(event.metadata),
        }
    )


def extract_thinking_from_text(text: str) -> str:
    """Extract concatenated ``<think>...</think>`` or ``<thinking>...</thinking>`` blocks."""
    if not text:
        return ""
    blocks = [m.strip() for m in _THINK_TAG_RE.findall(text) if m and m.strip()]
    return "\n\n".join(blocks)


def extract_thinking_from_payload(payload: Any) -> str:
    """Extract thinking/reasoning text from structured LLM/EVE payloads or trace objects."""
    parts: list[str] = []

    def _collect(obj: Any, depth: int = 0) -> None:
        if depth > 4 or obj is None:
            return
        if isinstance(obj, Mapping):
            for key in (
                "thinking",
                "reasoning",
                "reasoning_content",
                "thought",
                "chain_of_thought",
            ):
                val = obj.get(key)
                if isinstance(val, str) and val.strip():
                    if val.strip() not in parts:
                        parts.append(val.strip())
                elif isinstance(val, list):
                    for item in val:
                        if isinstance(item, str) and item.strip() and item.strip() not in parts:
                            parts.append(item.strip())
                        elif isinstance(item, Mapping):
                            _collect(item, depth + 1)
            for nested_key in ("trace", "steps", "messages", "events"):
                nested = obj.get(nested_key)
                if isinstance(nested, (Mapping, list)):
                    _collect(nested, depth + 1)
        elif isinstance(obj, list):
            for item in obj:
                if isinstance(item, Mapping):
                    _collect(item, depth + 1)

    _collect(payload)
    return "\n\n".join(parts)


def default_trace_path_for_report(report_path: str | Path) -> Path:
    """Compute the adjacent JSON trace file path for any report path.

    Examples:
        - ``bench_out/benchmark_report.html`` -> ``bench_out/benchmark_report_trace.json``
        - ``bench_out/custom_eval.md`` -> ``bench_out/custom_eval_trace.json``
    """
    p = Path(report_path)
    stem = p.stem
    if stem.endswith("_trace"):
        return p.with_name(f"{stem}.json")
    return p.with_name(f"{stem}_trace.json")


def append_trace_event(path: Path, event: TraceEvent) -> TraceEvent:
    """Sanitize and append a single ``TraceEvent`` line to a JSONL trace log."""
    clean = sanitize_trace_event(event)
    append_jsonl(path, clean.model_dump(mode="json"))
    return clean


def discover_trace_paths(
    explicit_traces: str | None = None,
    *,
    extra_paths: Sequence[str | Path | None] = (),
) -> list[Path]:
    """Discover ``traces.jsonl`` / trace JSON paths across CLI args, env, and sibling dirs."""
    paths: list[Path] = []
    if explicit_traces:
        for part in explicit_traces.split(","):
            cleaned = part.strip()
            if cleaned:
                paths.append(Path(cleaned))
    env_log = os.environ.get("EOBENCH_TRACE_LOG", "").strip()
    if env_log:
        paths.append(Path(env_log))
    for item in extra_paths:
        if item is None:
            continue
        p = Path(item)
        if p.is_dir():
            paths.append(p / "traces.jsonl")
            if (p / "judging" / "traces.jsonl").is_file():
                paths.append(p / "judging" / "traces.jsonl")
        else:
            paths.append(p.parent / "traces.jsonl")
            if (p.parent / "judging" / "traces.jsonl").is_file():
                paths.append(p.parent / "judging" / "traces.jsonl")
    return paths


def load_trace_events_from_paths(
    paths: Sequence[str | Path],
) -> tuple[list[TraceEvent], list[str]]:
    """Load validated ``TraceEvent`` records from JSONL files, JSON arrays, or trace JSON files."""
    events: list[TraceEvent] = []
    sources: list[str] = []
    seen_files: set[Path] = set()
    seen_ids: set[str] = set()

    for raw in paths:
        p = Path(raw)
        target = (p / "traces.jsonl") if p.is_dir() else p
        if not target.is_file():
            continue
        resolved = target.resolve()
        if resolved in seen_files:
            continue
        seen_files.add(resolved)
        text = target.read_text(encoding="utf-8").strip()
        if not text:
            continue

        loaded_records: list[dict[str, Any]] = []
        if text.startswith("{"):
            parsed_obj: Any = None
            try:
                parsed_obj = json.loads(text)
            except json.JSONDecodeError:
                parsed_obj = None
            if isinstance(parsed_obj, dict) and isinstance(parsed_obj.get("events"), list):
                loaded_records = [item for item in parsed_obj["events"] if isinstance(item, dict)]
            elif isinstance(parsed_obj, dict) and "event_type" in parsed_obj:
                loaded_records = [parsed_obj]
            else:
                loaded_records = read_jsonl(target)
        else:
            loaded_records = read_jsonl(target)

        file_added = 0
        for rec in loaded_records:
            if not isinstance(rec, dict):
                continue
            if "event_type" not in rec and "operation" not in rec and "stage" not in rec:
                continue
            ev = TraceEvent.model_validate(rec)
            if ev.event_id not in seen_ids:
                seen_ids.add(ev.event_id)
                events.append(ev)
                file_added += 1
        if file_added > 0:
            sources.append(str(target))

    return (events, sources)


def _extract_tokens_from_usage(usage: Any) -> int:
    if isinstance(usage, Mapping):
        tot = usage.get("total_tokens")
        if isinstance(tot, (int, float)):
            return int(tot)
        inp = usage.get("input_tokens")
        out = usage.get("output_tokens")
        if isinstance(inp, (int, float)) or isinstance(out, (int, float)):
            return int(inp or 0) + int(out or 0)
        return 0
    if isinstance(usage, list):
        return sum(_extract_tokens_from_usage(item) for item in usage)
    return 0


def _synthesize_response_events(
    responses: Sequence[ArmResponse],
    existing_events: Sequence[TraceEvent],
    *,
    q_map: Mapping[str, Any],
) -> list[TraceEvent]:
    """Ensure every ``ArmResponse`` has trace coverage even if run without live ``traces.jsonl``."""
    covered_pairs: set[tuple[str, str]] = {
        (e.arm_id, e.question_id)
        for e in existing_events
        if e.arm_id
        and e.question_id
        and e.event_type in {TraceEventType.LLM_CALL, TraceEventType.HTTP_CALL}
    }
    synthesized: list[TraceEvent] = []
    for resp in responses:
        pair = (resp.arm_id, resp.question_id)
        if pair in covered_pairs:
            continue
        q_obj = q_map.get(resp.question_id)
        q_text = getattr(q_obj, "question", "") if q_obj is not None else ""
        comp = "eve" if resp.arm_id.startswith("eve_") else "host_agent"
        thinking = resp.thinking or extract_thinking_from_text(resp.answer)
        if not thinking and resp.provider_trace is not None:
            thinking = extract_thinking_from_payload(resp.provider_trace)

        # Synthesize per-attempt retry/error events when captured on ArmResponse
        total_attempts = max(1, len(resp.attempts), resp.retry_count + 1)
        for idx, att in enumerate(resp.attempts, start=1):
            if not isinstance(att, Mapping):
                continue
            att_num = int(att.get("attempt") or idx)
            att_ok = bool(att.get("ok", True))
            att_err = str(att["error"]) if att.get("error") else None
            if att_num > 1 or not att_ok:
                synthesized.append(
                    TraceEvent(
                        event_id=f"resp_att_{resp.arm_id}_{resp.question_id}_{att_num}",
                        event_type=(
                            TraceEventType.RETRY if att.get("will_retry") else TraceEventType.ERROR
                        )
                        if not att_ok
                        else TraceEventType.RETRY,
                        stage=f"{comp}:{resp.arm_id}",
                        component=comp,
                        arm_id=resp.arm_id,
                        question_id=resp.question_id,
                        provider=comp,
                        operation=f"{resp.modality.value}_attempt",
                        attempt=att_num,
                        max_attempts=total_attempts,
                        is_retry=att_num > 1 or bool(att.get("will_retry")),
                        retry_delay_s=float(att["retry_delay_s"])
                        if isinstance(att.get("retry_delay_s"), (int, float))
                        else None,
                        duration_s=float(att["duration_s"])
                        if isinstance(att.get("duration_s"), (int, float))
                        else None,
                        ok=att_ok,
                        status_code=int(att["status_code"])
                        if isinstance(att.get("status_code"), int)
                        else None,
                        error_type=str(att["error_type"]) if att.get("error_type") else None,
                        error=att_err,
                        metadata={"synthesized_from": "responses.jsonl"},
                    )
                )

        synthesized.append(
            TraceEvent(
                event_id=f"resp_{resp.arm_id}_{resp.question_id}",
                event_type=TraceEventType.LLM_CALL,
                stage=f"{comp}:{resp.arm_id}",
                component=comp,
                arm_id=resp.arm_id,
                question_id=resp.question_id,
                provider=comp,
                operation=resp.modality.value,
                attempt=total_attempts,
                max_attempts=total_attempts,
                is_retry=resp.retry_count > 0,
                duration_s=resp.latency_s,
                ok=resp.ok,
                request={"question": q_text} if q_text else None,
                response={
                    "answer": resp.answer,
                    "numeric_only": resp.numeric_only,
                    "sources_count": len(resp.sources),
                    "citations_count": len(resp.citations),
                    "final_code": (
                        resp.final_code.model_dump(mode="json")
                        if resp.final_code is not None
                        else None
                    ),
                },
                thinking=thinking,
                tool_calls=list(resp.tool_calls),
                tool_results=list(resp.tool_results),
                provider_trace=resp.provider_trace,
                trace_id=resp.trace_id,
                usage=resp.usage
                if resp.usage is not None
                else (
                    {
                        "input_tokens": resp.input_tokens,
                        "output_tokens": resp.output_tokens,
                        "reasoning_tokens": resp.reasoning_tokens,
                        "total_tokens": resp.total_tokens,
                    }
                    if resp.total_tokens is not None
                    else None
                ),
                latencies=resp.latencies,
                error=resp.error,
                metadata={
                    "synthesized_from": "responses.jsonl",
                    "snapshot_id": resp.snapshot_id,
                    "retry_count": resp.retry_count,
                },
            )
        )
    return synthesized


def _synthesize_judging_events(
    *,
    judgements_payload: Mapping[str, Any] | None,
    blind_key: Mapping[str, Any] | None,
    summary: BenchmarkSummary | None,
    existing_events: Sequence[TraceEvent],
) -> list[TraceEvent]:
    """Extract blind LLM judging traces, thinking, and rationales into ``TraceEvent``s."""
    existing_judging_keys: set[str] = {
        str(e.metadata.get("packet_id") or e.metadata.get("pair_id") or e.event_id)
        for e in existing_events
        if e.event_type == TraceEventType.JUDGING
    }
    out: list[TraceEvent] = []
    rubric_key = (
        blind_key.get("rubric_key")
        if isinstance(blind_key, Mapping) and isinstance(blind_key.get("rubric_key"), Mapping)
        else {}
    )
    pair_key = (
        blind_key.get("pair_key")
        if isinstance(blind_key, Mapping) and isinstance(blind_key.get("pair_key"), Mapping)
        else {}
    )

    if isinstance(judgements_payload, Mapping):
        top_thinking = extract_thinking_from_payload(judgements_payload)
        if top_thinking and "judging_top_thinking" not in existing_judging_keys:
            out.append(
                TraceEvent(
                    event_id="judging_top_thinking",
                    event_type=TraceEventType.THINKING,
                    stage="llm_judging",
                    component="llm_judging",
                    provider="host_agent",
                    operation="blind_judging_overview",
                    thinking=top_thinking,
                    metadata={"source": "judgements.json"},
                )
            )

        raw_trace = judgements_payload.get("judging_trace") or judgements_payload.get("trace")
        if isinstance(raw_trace, list):
            for idx, item in enumerate(raw_trace):
                if isinstance(item, Mapping):
                    rec = dict(item)
                    rec.setdefault("event_id", f"judging_trace_{idx + 1}")
                    rec.setdefault("event_type", TraceEventType.JUDGING.value)
                    rec.setdefault("stage", "llm_judging")
                    rec.setdefault("component", "llm_judging")
                    rec.setdefault("provider", "host_agent")
                    ev = TraceEvent.model_validate(rec)
                    if ev.event_id not in existing_judging_keys:
                        out.append(ev)

        for idx, j in enumerate(judgements_payload.get("rubric_judgements") or []):
            if not isinstance(j, Mapping):
                continue
            pkt_id = str(j.get("packet_id") or f"rubric_{idx + 1}")
            if pkt_id in existing_judging_keys:
                continue
            mapping = rubric_key.get(pkt_id) if isinstance(rubric_key, Mapping) else None
            qid = (
                str(mapping.get("question_id"))
                if isinstance(mapping, Mapping) and mapping.get("question_id")
                else str(j.get("question_id") or "")
            ) or None
            aid = (
                str(mapping.get("arm_id"))
                if isinstance(mapping, Mapping) and mapping.get("arm_id")
                else str(j.get("arm_id") or "")
            ) or None
            thinking = extract_thinking_from_payload(j)
            out.append(
                TraceEvent(
                    event_id=f"judge_rubric_{pkt_id}",
                    event_type=TraceEventType.JUDGING,
                    stage="llm_judging",
                    component="llm_judging",
                    arm_id=aid,
                    question_id=qid,
                    provider=str(j.get("judged_by") or "blind_host_agent"),
                    operation="blind_rubric_judgement",
                    request={"packet_id": pkt_id, "candidate_label": j.get("candidate_label")},
                    response={
                        k: v
                        for k, v in j.items()
                        if k not in {"thinking", "reasoning", "reasoning_content", "thought"}
                    },
                    thinking=thinking,
                    metadata={"packet_id": pkt_id, "source": "judgements.json"},
                )
            )

        for idx, p in enumerate(judgements_payload.get("pairwise_judgements") or []):
            if not isinstance(p, Mapping):
                continue
            pair_id = str(p.get("pair_id") or f"pair_{idx + 1}")
            if pair_id in existing_judging_keys:
                continue
            pmap = pair_key.get(pair_id) if isinstance(pair_key, Mapping) else None
            qid = (
                str(pmap.get("question_id"))
                if isinstance(pmap, Mapping) and pmap.get("question_id")
                else str(p.get("question_id") or "")
            ) or None
            thinking = extract_thinking_from_payload(p)
            out.append(
                TraceEvent(
                    event_id=f"judge_pair_{pair_id}",
                    event_type=TraceEventType.JUDGING,
                    stage="llm_judging",
                    component="llm_judging",
                    question_id=qid,
                    provider="blind_host_agent",
                    operation="blind_pairwise_judgement",
                    request={"pair_id": pair_id, "matchup_id": p.get("matchup_id")},
                    response={
                        k: v
                        for k, v in p.items()
                        if k not in {"thinking", "reasoning", "reasoning_content", "thought"}
                    },
                    thinking=thinking,
                    metadata={"pair_id": pair_id, "source": "judgements.json"},
                )
            )
    elif summary is not None and not existing_judging_keys:
        for sc in summary.per_question_scores:
            if sc.judged_by == "deterministic":
                continue
            out.append(
                TraceEvent(
                    event_id=f"judge_score_{sc.arm_id}_{sc.question_id}",
                    event_type=TraceEventType.JUDGING,
                    stage="llm_judging",
                    component="llm_judging",
                    arm_id=sc.arm_id,
                    question_id=sc.question_id,
                    provider=sc.judged_by,
                    operation="rubric_judgement",
                    response={
                        "scores": sc.as_rubric_dict(),
                        "outcome_category": sc.outcome_category.value,
                        "failure_attribution": sc.failure_attribution.value,
                        "rationale": sc.rationale,
                    },
                    metadata={"source": "benchmark_summary.json"},
                )
            )
        for pj in summary.pairwise_judgements:
            out.append(
                TraceEvent(
                    event_id=f"judge_pair_{pj.matchup_id or pj.track.value}_{pj.question_id}",
                    event_type=TraceEventType.JUDGING,
                    stage="llm_judging",
                    component="llm_judging",
                    question_id=pj.question_id,
                    provider="blind_host_agent",
                    operation="pairwise_judgement",
                    response=pj.model_dump(mode="json"),
                    metadata={"source": "benchmark_summary.json"},
                )
            )
    return out


def build_benchmark_trace(
    *,
    summary: BenchmarkSummary | None = None,
    split: SplitManifest | None = None,
    responses: Sequence[ArmResponse] = (),
    snapshots: Sequence[SystemSnapshot] = (),
    trace_events: Sequence[TraceEvent] = (),
    stage_timings: Sequence[StageTiming] = (),
    judgements_payload: Mapping[str, Any] | None = None,
    blind_key: Mapping[str, Any] | None = None,
    report_file: str = "benchmark_report.html",
    generation_prompt: str | None = None,
    source_files: Sequence[str] = (),
) -> BenchmarkTrace:
    """Compile a consolidated, secret-redacted ``BenchmarkTrace`` for an adjacent JSON report."""
    q_map = {q.id: q for q in split.questions} if split is not None else {}

    # Deduplicate snapshots by arm_id (prefer explicit snapshots + summary.arms snapshots)
    snap_by_arm: dict[str, SystemSnapshot] = {}
    if summary is not None:
        for arm in summary.arms:
            if arm.snapshot is not None:
                snap_by_arm[arm.arm_id] = arm.snapshot
    for snap in snapshots:
        snap_by_arm[snap.arm_id] = snap

    # Deduplicate responses by (question_id, arm_id)
    resp_dedup: dict[tuple[str, str], ArmResponse] = {}
    for r in responses:
        resp_dedup[(r.question_id, r.arm_id)] = r
    ordered_responses = sorted(resp_dedup.values(), key=lambda r: (r.arm_id, r.question_id))

    # Deduplicate explicit trace events by event_id
    ev_by_id: dict[str, TraceEvent] = {}
    for ev in trace_events:
        ev_by_id[ev.event_id] = sanitize_trace_event(ev)

    # Synthesize coverage for any responses/judgements not already logged live
    for synth in _synthesize_response_events(
        ordered_responses, list(ev_by_id.values()), q_map=q_map
    ):
        ev_by_id.setdefault(synth.event_id, sanitize_trace_event(synth))
    for synth in _synthesize_judging_events(
        judgements_payload=judgements_payload,
        blind_key=blind_key,
        summary=summary,
        existing_events=list(ev_by_id.values()),
    ):
        ev_by_id.setdefault(synth.event_id, sanitize_trace_event(synth))

    ordered_events = sorted(ev_by_id.values(), key=lambda e: (e.timestamp, e.event_id))

    # Combine timings
    merged_timings: list[StageTiming] = []
    seen_t: set[tuple[str, str | None, float, str | None]] = set()
    base_timings: Sequence[StageTiming] = summary.stage_timings if summary is not None else ()
    for t in (*base_timings, *stage_timings):
        tkey = (t.stage, t.started_at, round(t.duration_s, 4), t.arm_id)
        if tkey not in seen_t:
            seen_t.add(tkey)
            merged_timings.append(t)

    # Build stats & quick-inspection error/retry summaries
    by_type = Counter(e.event_type.value for e in ordered_events)
    by_comp = Counter(e.component or "other" for e in ordered_events)
    by_arm = Counter(e.arm_id for e in ordered_events if e.arm_id)

    call_types = {
        TraceEventType.CLI_COMMAND,
        TraceEventType.HTTP_CALL,
        TraceEventType.LLM_CALL,
        TraceEventType.TOOL_CALL,
        TraceEventType.JUDGING,
    }
    total_calls = sum(1 for e in ordered_events if e.event_type in call_types)
    llm_types = {TraceEventType.LLM_CALL, TraceEventType.JUDGING}
    total_llm_calls = sum(1 for e in ordered_events if e.event_type in llm_types)
    total_tool_calls = sum(
        1 if e.event_type == TraceEventType.TOOL_CALL else len(e.tool_calls)
        for e in ordered_events
    )
    total_thinking = sum(
        1
        for e in ordered_events
        if e.event_type == TraceEventType.THINKING or bool(e.thinking.strip())
    )

    errors_summary: list[dict[str, Any]] = []
    retries_summary: list[dict[str, Any]] = []
    for e in ordered_events:
        is_err = (
            e.event_type == TraceEventType.ERROR or (not e.ok) or bool(e.error and e.error.strip())
        )
        if is_err:
            errors_summary.append(
                {
                    "event_id": e.event_id,
                    "timestamp": e.timestamp,
                    "event_type": e.event_type.value,
                    "stage": e.stage,
                    "component": e.component,
                    "arm_id": e.arm_id,
                    "question_id": e.question_id,
                    "operation": e.operation,
                    "attempt": e.attempt,
                    "max_attempts": e.max_attempts,
                    "status_code": e.status_code,
                    "error_type": e.error_type,
                    "error": e.error,
                }
            )
        if e.event_type == TraceEventType.RETRY or e.is_retry:
            retries_summary.append(
                {
                    "event_id": e.event_id,
                    "timestamp": e.timestamp,
                    "event_type": e.event_type.value,
                    "stage": e.stage,
                    "component": e.component,
                    "arm_id": e.arm_id,
                    "question_id": e.question_id,
                    "operation": e.operation,
                    "attempt": e.attempt,
                    "max_attempts": e.max_attempts,
                    "retry_delay_s": e.retry_delay_s,
                    "ok": e.ok,
                    "status_code": e.status_code,
                    "error": e.error,
                }
            )

    if ordered_responses:
        total_tokens = sum(r.total_tokens or 0 for r in ordered_responses)
    else:
        total_tokens = sum(
            _extract_tokens_from_usage(e.usage)
            for e in ordered_events
            if e.event_type == TraceEventType.LLM_CALL
        )

    stats = TraceStats(
        total_events=len(ordered_events),
        events_by_type=dict(sorted(by_type.items())),
        events_by_component=dict(sorted(by_comp.items())),
        events_by_arm=dict(sorted(by_arm.items())),
        total_calls=total_calls,
        total_llm_calls=total_llm_calls,
        total_tool_calls=total_tool_calls,
        total_thinking_events=total_thinking,
        total_errors=len(errors_summary),
        total_retries=len(retries_summary),
        total_tokens=total_tokens,
    )

    eff_prompt = (
        generation_prompt.strip()
        if isinstance(generation_prompt, str) and generation_prompt.strip()
        else (
            summary.generation_prompt.strip()
            if summary is not None and summary.generation_prompt.strip()
            else (split.generation_prompt.strip() if split is not None else "")
        )
    )

    redacted_responses = [redact_secrets(r.model_dump(mode="json")) for r in ordered_responses]
    judgements_block: dict[str, Any] | None = None
    if judgements_payload is not None:
        judgements_block = redact_secrets(dict(judgements_payload))
    elif summary is not None and (
        any(s.judged_by != "deterministic" for s in summary.per_question_scores)
        or summary.pairwise_judgements
    ):
        judgements_block = {
            "rubric_judgements": [
                {
                    "question_id": s.question_id,
                    "arm_id": s.arm_id,
                    "judged_by": s.judged_by,
                    "scores": s.as_rubric_dict(),
                    "outcome_category": s.outcome_category.value,
                    "failure_attribution": s.failure_attribution.value,
                    "rationale": s.rationale,
                }
                for s in summary.per_question_scores
                if s.judged_by != "deterministic"
            ],
            "pairwise_judgements": [
                pj.model_dump(mode="json") for pj in summary.pairwise_judgements
            ],
        }

    return BenchmarkTrace(
        schema_version="1.0",
        benchmark_id=summary.benchmark_id if summary is not None else "",
        split_id=(
            summary.split_id
            if summary is not None and summary.split_id
            else (split.split_id if split is not None else "")
        ),
        generated_at=datetime.now(UTC).isoformat(),
        report_file=report_file,
        generation_prompt=eff_prompt,
        source_files=sorted(set(source_files)),
        stats=stats,
        snapshots=[snap_by_arm[k] for k in sorted(snap_by_arm)],
        stage_timings=merged_timings,
        events=ordered_events,
        responses=redacted_responses,
        judgements=judgements_block,
        errors_summary=errors_summary,
        retries_summary=retries_summary,
    )


def write_benchmark_trace(trace: BenchmarkTrace, path: str | Path) -> Path:
    """Atomically write a ``BenchmarkTrace`` JSON artifact with host-UID ``0o644`` permissions."""
    return atomic_write_json(Path(path), trace.model_dump(mode="json"))
