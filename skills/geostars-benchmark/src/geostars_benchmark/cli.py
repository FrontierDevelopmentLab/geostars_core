"""Unified ``eobench`` CLI for the containerized ``geostars-benchmark`` skill."""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import json
import os
import sys
import time
import traceback
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from geostars_benchmark.arms import BUILTIN_ARMS, resolve_arm_configs
from geostars_benchmark.eve_runner import (
    DEFAULT_MAX_RETRIES,
    DEFAULT_RETRY_BACKOFF_S,
    check_index_presence,
    run_eve_arm,
)
from geostars_benchmark.ingestors import (
    export_host_tasks,
    ingest_generic_jsonl,
    ingest_geostars_gee_analysis_dir,
    ingest_litwebreview_dir,
)
from geostars_benchmark.io_utils import (
    append_stage_timing,
    atomic_write_json,
    load_responses_from_paths,
    load_stage_timings_from_paths,
    read_jsonl,
)
from geostars_benchmark.report_renderer import write_benchmark_bundle
from geostars_benchmark.scoring import (
    build_blind_judge_packets,
    compare_runs,
    summarize_benchmark,
)
from geostars_benchmark.tracing import (
    append_trace_event,
    build_benchmark_trace,
    default_trace_path_for_report,
    discover_trace_paths,
    load_trace_events_from_paths,
    write_benchmark_trace,
)
from geostars_core.benchmark.dataset import (
    SAMPLING_STRATEGIES,
    create_stratified_split,
    estimate_eve_tokens,
    inspect_dataset,
    load_custom_questions,
    load_eoqa_dataset,
)
from geostars_core.benchmark.models import (
    ArmModality,
    ArmResponse,
    BenchmarkSummary,
    SplitManifest,
    StageTiming,
    SystemSnapshot,
    TraceEvent,
    TraceEventType,
)
from geostars_core.core.logging import configure_stderr_logging


def _parse_csv_arg(raw: str | None) -> list[str]:
    if not raw:
        return []
    return [part.strip() for part in raw.split(",") if part.strip()]


def _resolve_prompt_arg(prompt: str | None, prompt_file: str | None) -> str:
    if prompt and prompt_file:
        raise ValueError("Specify either --prompt or --prompt-file, not both.")
    if prompt_file:
        return Path(prompt_file).read_text(encoding="utf-8").strip()
    return (prompt or "").strip()


def _resolve_timing_log_path(
    explicit_log: str | None,
    *,
    default_dir: Path | None = None,
) -> Path | None:
    if explicit_log:
        return Path(explicit_log)
    env_log = os.environ.get("EOBENCH_TIMING_LOG", "").strip()
    if env_log:
        return Path(env_log)
    if default_dir is not None:
        return default_dir / "timings.jsonl"
    return None


def _resolve_trace_log_path(
    explicit_log: str | None,
    *,
    default_dir: Path | None = None,
) -> Path | None:
    if explicit_log:
        return Path(explicit_log)
    env_log = os.environ.get("EOBENCH_TRACE_LOG", "").strip()
    if env_log:
        return Path(env_log)
    if default_dir is not None:
        return default_dir / "traces.jsonl"
    return None


def _record_cli_timing(
    explicit_log: str | None,
    *,
    default_dir: Path | None,
    timing: StageTiming,
) -> str | None:
    target = _resolve_timing_log_path(explicit_log, default_dir=default_dir)
    if target is None:
        return None
    append_stage_timing(target, timing)
    return str(target)


def _record_cli_trace(
    explicit_log: str | None,
    *,
    default_dir: Path | None,
    event: TraceEvent,
) -> str | None:
    target = _resolve_trace_log_path(explicit_log, default_dir=default_dir)
    if target is None:
        return None
    append_trace_event(target, event)
    return str(target)


def _discover_timing_paths(
    explicit_timings: str | None,
    *,
    extra_paths: Sequence[str | Path | None] = (),
) -> list[Path]:
    paths: list[Path] = []
    for raw in _parse_csv_arg(explicit_timings):
        paths.append(Path(raw))
    env_log = os.environ.get("EOBENCH_TIMING_LOG", "").strip()
    if env_log:
        paths.append(Path(env_log))
    for item in extra_paths:
        if item is None:
            continue
        p = Path(item)
        if p.is_dir():
            paths.append(p / "timings.jsonl")
        else:
            paths.append(p.parent / "timings.jsonl")
    return paths


def _discover_judgements_and_key(
    explicit_judgements: str | None,
    explicit_blind_key: str | None,
    *,
    search_dirs: Sequence[Path] = (),
) -> tuple[dict[str, Any] | None, dict[str, Any] | None, list[str]]:
    judgements: dict[str, Any] | None = None
    blind_key: dict[str, Any] | None = None
    found_files: list[str] = []

    j_path: Path | None = Path(explicit_judgements) if explicit_judgements else None
    if j_path is None:
        for base in search_dirs:
            for cand in (base / "judging" / "judgements.json", base / "judgements.json"):
                if cand.is_file():
                    j_path = cand
                    break
            if j_path is not None:
                break
    if j_path is not None and j_path.is_file():
        loaded = json.loads(j_path.read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            judgements = loaded
            found_files.append(str(j_path))

    k_path: Path | None = Path(explicit_blind_key) if explicit_blind_key else None
    if k_path is None:
        cand_dirs = [j_path.parent] if j_path is not None else []
        for base in (*cand_dirs, *search_dirs):
            for cand in (base / "blind_key.json", base / "judging" / "blind_key.json"):
                if cand.is_file():
                    k_path = cand
                    break
            if k_path is not None:
                break
    if k_path is not None and k_path.is_file():
        loaded_k = json.loads(k_path.read_text(encoding="utf-8"))
        if isinstance(loaded_k, dict):
            blind_key = loaded_k
            found_files.append(str(k_path))

    return (judgements, blind_key, found_files)


def _emit(payload: Any) -> None:
    sys.stdout.write(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")


def _load_split(path: str | Path) -> SplitManifest:
    return SplitManifest.model_validate_json(Path(path).read_text(encoding="utf-8"))


def _resolve_value_arg(
    raw_text: str | None,
    file_path: str | None,
    json_str: str | None,
) -> Any:
    if json_str is not None:
        return json.loads(json_str)
    if file_path is not None:
        content = Path(file_path).read_text(encoding="utf-8")
        if Path(file_path).suffix.lower() == ".json":
            try:
                return json.loads(content)
            except json.JSONDecodeError:
                return content
        return content
    return raw_text


def _cmd_dataset_inspect(args: argparse.Namespace) -> int:
    started_at = datetime.now(UTC).isoformat()
    t0 = time.perf_counter()
    questions = load_eoqa_dataset(args.input)
    result = inspect_dataset(questions)
    elapsed_s = round(time.perf_counter() - t0, 4)
    _record_cli_trace(
        args.trace_log,
        default_dir=None,
        event=TraceEvent(
            event_type=TraceEventType.CLI_COMMAND,
            started_at=started_at,
            ended_at=datetime.now(UTC).isoformat(),
            duration_s=elapsed_s,
            stage="sampling",
            component="sampling",
            provider="eobench",
            operation="eobench dataset inspect",
            request={"input": str(args.input)},
            response={"total_questions": result.get("total_questions")},
        ),
    )
    _emit(result)
    return 0


def _cmd_dataset_sample(args: argparse.Namespace) -> int:
    started_at = datetime.now(UTC).isoformat()
    t0 = time.perf_counter()
    prompt_text = _resolve_prompt_arg(args.prompt, args.prompt_file)
    questions = load_eoqa_dataset(args.input)
    split = create_stratified_split(
        questions,
        preset=args.preset,
        n=args.n,
        seed=args.seed,
        domains=_parse_csv_arg(args.domains) or None,
        exclude_domains=_parse_csv_arg(args.exclude_domains) or None,
        collections=_parse_csv_arg(args.collections) or None,
        archetypes=_parse_csv_arg(args.archetypes) or None,
        exclude_archetypes=_parse_csv_arg(args.exclude_archetypes) or None,
        ids=_parse_csv_arg(args.ids) or None,
        exclude_ids=_parse_csv_arg(args.exclude_ids) or None,
        year_min=args.year_min,
        year_max=args.year_max,
        query=args.query,
        strategy=args.strategy,
        generation_prompt=prompt_text,
        source_path=str(args.input),
    )
    elapsed_s = round(time.perf_counter() - t0, 4)
    ended_at = datetime.now(UTC).isoformat()
    split = split.model_copy(update={"sampling_duration_s": elapsed_s})
    out_path = Path(args.output)
    atomic_write_json(out_path, split.model_dump(mode="json"))
    timing_path = _record_cli_timing(
        args.timing_log,
        default_dir=out_path.parent,
        timing=StageTiming(
            stage="sampling",
            component="sampling",
            label=f"Dataset Sample ({args.preset}, strategy={args.strategy})",
            duration_s=elapsed_s,
            started_at=started_at,
            ended_at=ended_at,
            item_count=split.total_questions,
            source="measured",
        ),
    )
    trace_path = _record_cli_trace(
        args.trace_log,
        default_dir=out_path.parent,
        event=TraceEvent(
            event_type=TraceEventType.CLI_COMMAND,
            started_at=started_at,
            ended_at=ended_at,
            duration_s=elapsed_s,
            stage="sampling",
            component="sampling",
            provider="eobench",
            operation="eobench dataset sample",
            request={
                "input": str(args.input),
                "preset": args.preset,
                "n": args.n,
                "seed": args.seed,
                "strategy": args.strategy,
                "domains": args.domains,
                "collections": args.collections,
            },
            response={
                "split_id": split.split_id,
                "total_questions": split.total_questions,
                "collection_counts": split.collection_counts,
                "output": str(out_path),
            },
        ),
    )
    _emit(
        {
            "ok": True,
            "output": str(out_path),
            "split_id": split.split_id,
            "total_questions": split.total_questions,
            "collection_counts": split.collection_counts,
            "domain_counts": split.domain_counts,
            "estimated_eve_tokens_per_arm": split.estimated_eve_tokens_per_arm,
            "generation_prompt_recorded": bool(prompt_text),
            "duration_s": elapsed_s,
            "timing_log": timing_path,
            "trace_log": trace_path,
        }
    )
    return 0


def _cmd_dataset_import_custom(args: argparse.Namespace) -> int:
    started_at = datetime.now(UTC).isoformat()
    t0 = time.perf_counter()
    prompt_text = _resolve_prompt_arg(args.prompt, args.prompt_file)
    questions = load_custom_questions(
        input_path=args.input,
        inline_questions=args.question or [],
        domain=args.domain,
    )
    if not questions:
        raise ValueError("No custom questions provided (use --input and/or --question).")
    split = create_stratified_split(
        questions,
        preset="full",
        seed=args.seed,
        generation_prompt=prompt_text,
        source_path=str(args.input or "inline"),
    )
    elapsed_s = round(time.perf_counter() - t0, 4)
    ended_at = datetime.now(UTC).isoformat()
    split = split.model_copy(update={"sampling_duration_s": elapsed_s})
    out_path = Path(args.output)
    atomic_write_json(out_path, split.model_dump(mode="json"))
    timing_path = _record_cli_timing(
        args.timing_log,
        default_dir=out_path.parent,
        timing=StageTiming(
            stage="sampling",
            component="sampling",
            label=f"Custom Question Import (n={split.total_questions})",
            duration_s=elapsed_s,
            started_at=started_at,
            ended_at=ended_at,
            item_count=split.total_questions,
            source="measured",
        ),
    )
    trace_path = _record_cli_trace(
        args.trace_log,
        default_dir=out_path.parent,
        event=TraceEvent(
            event_type=TraceEventType.CLI_COMMAND,
            started_at=started_at,
            ended_at=ended_at,
            duration_s=elapsed_s,
            stage="sampling",
            component="sampling",
            provider="eobench",
            operation="eobench dataset import-custom",
            request={
                "input": str(args.input) if args.input else None,
                "inline_count": len(args.question or []),
                "domain": args.domain,
            },
            response={
                "split_id": split.split_id,
                "total_questions": split.total_questions,
                "output": str(out_path),
            },
        ),
    )
    _emit(
        {
            "ok": True,
            "output": str(out_path),
            "split_id": split.split_id,
            "total_questions": split.total_questions,
            "has_reference_answers": any(bool(q.reference_answer) for q in split.questions),
            "estimated_eve_tokens_per_arm": split.estimated_eve_tokens_per_arm,
            "generation_prompt_recorded": bool(prompt_text),
            "duration_s": elapsed_s,
            "timing_log": timing_path,
            "trace_log": trace_path,
        }
    )
    return 0


def _cmd_dataset_check_index(args: argparse.Namespace) -> int:
    started_at = datetime.now(UTC).isoformat()
    t0 = time.perf_counter()
    split = _load_split(args.split)
    cols = _parse_csv_arg(args.collections) or None
    out_path = Path(args.output or args.split)
    trace_target = _resolve_trace_log_path(args.trace_log, default_dir=out_path.parent)
    updated = asyncio.run(
        check_index_presence(
            split,
            collections=cols,
            k=args.k,
            trace_log=trace_target,
            max_retries=args.max_retries,
            retry_backoff_s=args.retry_backoff_s,
        )
    )
    atomic_write_json(out_path, updated.model_dump(mode="json"))
    elapsed_s = round(time.perf_counter() - t0, 3)
    ended_at = datetime.now(UTC).isoformat()
    timing_path = _record_cli_timing(
        args.timing_log,
        default_dir=out_path.parent,
        timing=StageTiming(
            stage="index_check",
            component="sampling",
            label="EVE Qdrant Index Presence Check",
            duration_s=elapsed_s,
            started_at=started_at,
            ended_at=ended_at,
            item_count=len(updated.questions),
            source="measured",
        ),
    )
    in_cnt = sum(1 for q in updated.questions if q.in_eve_index is True)
    out_cnt = sum(1 for q in updated.questions if q.in_eve_index is False)
    trace_path = _record_cli_trace(
        args.trace_log,
        default_dir=out_path.parent,
        event=TraceEvent(
            event_type=TraceEventType.CLI_COMMAND,
            started_at=started_at,
            ended_at=ended_at,
            duration_s=elapsed_s,
            stage="index_check",
            component="sampling",
            provider="eobench",
            operation="eobench dataset check-index",
            request={"split": str(args.split), "collections": cols, "k": args.k},
            response={
                "total_questions": len(updated.questions),
                "in_eve_index": in_cnt,
                "not_in_eve_index": out_cnt,
            },
        ),
    )
    _emit(
        {
            "ok": True,
            "output": str(out_path),
            "total_questions": len(updated.questions),
            "in_eve_index": in_cnt,
            "not_in_eve_index": out_cnt,
            "unknown": len(updated.questions) - in_cnt - out_cnt,
            "duration_s": elapsed_s,
            "timing_log": timing_path,
            "trace_log": trace_path,
        }
    )
    return 0


def _cmd_run_eve(args: argparse.Namespace) -> int:
    started_at = datetime.now(UTC).isoformat()
    t0 = time.perf_counter()
    split = _load_split(args.split)
    arm_ids = _parse_csv_arg(args.arms)
    arms = resolve_arm_configs(arm_ids or None, arms_file=args.arms_file)
    out_dir = Path(args.output_dir)
    extra_trace_log = _resolve_trace_log_path(args.trace_log, default_dir=None)

    async def _run_all() -> list[dict[str, Any]]:
        summaries = []
        for arm in arms:
            resps, snap = await run_eve_arm(
                split,
                arm,
                output_dir=out_dir,
                resume=not args.no_resume,
                max_tokens=args.max_tokens,
                concurrency=args.concurrency,
                notes=args.notes or "",
                trace_log=extra_trace_log,
                max_retries=args.max_retries,
                retry_backoff_s=args.retry_backoff_s,
            )
            if args.timing_log and snap.duration_s is not None:
                target = Path(args.timing_log)
                if target.resolve() != (out_dir / "timings.jsonl").resolve():
                    append_stage_timing(
                        target,
                        StageTiming(
                            stage=f"eve:{arm.arm_id}",
                            component="eve",
                            label=arm.label or arm.arm_id,
                            duration_s=snap.duration_s,
                            item_count=len(resps),
                            arm_id=arm.arm_id,
                            source="measured",
                            notes=args.notes or "",
                        ),
                    )
            summaries.append(
                {
                    "arm_id": arm.arm_id,
                    "snapshot_id": snap.snapshot_id,
                    "eve_api_version": snap.eve_api_version,
                    "completed": len(resps),
                    "ok_count": sum(1 for r in resps if r.ok),
                    "error_count": sum(1 for r in resps if not r.ok),
                    "total_retries": sum(r.retry_count for r in resps),
                    "total_tokens": sum(r.total_tokens or 0 for r in resps),
                    "duration_s": snap.duration_s,
                }
            )
        return summaries

    arm_reports = asyncio.run(_run_all())
    elapsed_s = round(time.perf_counter() - t0, 3)
    ended_at = datetime.now(UTC).isoformat()
    trace_path = _record_cli_trace(
        args.trace_log,
        default_dir=out_dir,
        event=TraceEvent(
            event_type=TraceEventType.CLI_COMMAND,
            started_at=started_at,
            ended_at=ended_at,
            duration_s=elapsed_s,
            stage="eve",
            component="eve",
            provider="eobench",
            operation="eobench run-eve",
            request={
                "split": str(args.split),
                "arms": [a.arm_id for a in arms],
                "max_tokens": args.max_tokens,
                "max_retries": args.max_retries,
                "concurrency": args.concurrency,
            },
            response={"arms": arm_reports},
        ),
    )
    _emit(
        {
            "ok": True,
            "split_id": split.split_id,
            "output_dir": str(out_dir),
            "trace_log": trace_path,
            "estimated_tokens_requested": estimate_eve_tokens(
                len(split.questions), [a.arm_id for a in arms]
            ),
            "arms": arm_reports,
        }
    )
    return 0


def _cmd_export_tasks(args: argparse.Namespace) -> int:
    started_at = datetime.now(UTC).isoformat()
    t0 = time.perf_counter()
    split = _load_split(args.split)
    out_path = Path(args.output)
    payload = export_host_tasks(split, output_path=out_path)
    elapsed_s = round(time.perf_counter() - t0, 4)
    ended_at = datetime.now(UTC).isoformat()
    _record_cli_timing(
        args.timing_log,
        default_dir=out_path.parent,
        timing=StageTiming(
            stage="export_tasks",
            component="host_agent",
            label="Export Host Peer Task Prompts",
            duration_s=elapsed_s,
            started_at=started_at,
            ended_at=ended_at,
            item_count=payload["total_tasks"],
            source="measured",
        ),
    )
    trace_path = _record_cli_trace(
        args.trace_log,
        default_dir=out_path.parent,
        event=TraceEvent(
            event_type=TraceEventType.CLI_COMMAND,
            started_at=started_at,
            ended_at=ended_at,
            duration_s=elapsed_s,
            stage="export_tasks",
            component="host_agent",
            provider="eobench",
            operation="eobench export-tasks",
            request={"split": str(args.split)},
            response={"output": str(out_path), "total_tasks": payload["total_tasks"]},
        ),
    )
    _emit(
        {
            "ok": True,
            "output": str(out_path),
            "total_tasks": payload["total_tasks"],
            "duration_s": elapsed_s,
            "trace_log": trace_path,
        }
    )
    return 0


def _cmd_ingest_arm(args: argparse.Namespace) -> int:
    started_at = datetime.now(UTC).isoformat()
    t0 = time.perf_counter()
    mod = ArmModality(args.modality) if args.modality else None
    out_dir = Path(args.output_dir)
    extra_trace_log = _resolve_trace_log_path(args.trace_log, default_dir=None)
    if args.from_gee_dir:
        resps, snap = ingest_geostars_gee_analysis_dir(
            args.from_gee_dir,
            arm_id=args.arm,
            modality=mod,
            output_dir=out_dir,
            notes=args.notes or "",
            duration_s=args.duration_s,
            trace_log=extra_trace_log,
        )
    elif args.from_litwebreview_dir:
        resps, snap = ingest_litwebreview_dir(
            args.from_litwebreview_dir,
            arm_id=args.arm,
            output_dir=out_dir,
            notes=args.notes or "",
            duration_s=args.duration_s,
            trace_log=extra_trace_log,
        )
    elif args.from_jsonl:
        resps, snap = ingest_generic_jsonl(
            args.from_jsonl,
            arm_id=args.arm,
            modality=mod,
            output_dir=out_dir,
            notes=args.notes or "",
            duration_s=args.duration_s,
            trace_log=extra_trace_log,
        )
    else:
        raise ValueError("Provide one of --from-gee-dir, --from-litwebreview-dir, or --from-jsonl.")

    if args.timing_log and args.duration_s is not None:
        target = Path(args.timing_log)
        if target.resolve() != (out_dir / "timings.jsonl").resolve():
            comp = "eve" if snap.provider == "eve" or args.arm.startswith("eve_") else "host_agent"
            append_stage_timing(
                target,
                StageTiming(
                    stage=f"{comp}:{args.arm}",
                    component=comp,
                    label=args.arm,
                    duration_s=round(max(0.0, float(args.duration_s)), 3),
                    item_count=len(resps),
                    arm_id=args.arm,
                    source="measured",
                    notes=args.notes or "",
                ),
            )

    elapsed_s = round(time.perf_counter() - t0, 4)
    _record_cli_trace(
        args.trace_log,
        default_dir=out_dir,
        event=TraceEvent(
            event_type=TraceEventType.CLI_COMMAND,
            started_at=started_at,
            ended_at=datetime.now(UTC).isoformat(),
            duration_s=elapsed_s,
            stage=f"ingest:{args.arm}",
            component="host_agent",
            arm_id=args.arm,
            provider="eobench",
            operation="eobench ingest-arm",
            request={
                "arm": args.arm,
                "from_gee_dir": args.from_gee_dir,
                "from_litwebreview_dir": args.from_litwebreview_dir,
                "from_jsonl": args.from_jsonl,
            },
            response={
                "ingested_count": len(resps),
                "snapshot_id": snap.snapshot_id,
                "output_dir": str(out_dir),
            },
        ),
    )

    _emit(
        {
            "ok": True,
            "arm_id": args.arm,
            "snapshot_id": snap.snapshot_id,
            "ingested_count": len(resps),
            "duration_s": snap.duration_s,
            "output_dir": str(out_dir),
            "trace_log": str(extra_trace_log or (out_dir / "traces.jsonl")),
        }
    )
    return 0


def _cmd_judge_prepare(args: argparse.Namespace) -> int:
    started_at = datetime.now(UTC).isoformat()
    t0 = time.perf_counter()
    split = _load_split(args.split)
    arms_filter = _parse_csv_arg(args.arms) or None
    raw_resps, _ = load_responses_from_paths(_parse_csv_arg(args.runs))
    responses = [ArmResponse.model_validate(r) for r in raw_resps]
    out_dir = Path(args.output_dir)
    packets, _ = build_blind_judge_packets(
        split,
        responses,
        output_dir=out_dir,
        arms=arms_filter,
        seed=args.seed,
    )
    elapsed_s = round(time.perf_counter() - t0, 4)
    ended_at = datetime.now(UTC).isoformat()
    _record_cli_timing(
        args.timing_log,
        default_dir=out_dir,
        timing=StageTiming(
            stage="judge_prepare",
            component="llm_judging",
            label="Prepare Blinded Judging Packets",
            duration_s=elapsed_s,
            started_at=started_at,
            ended_at=ended_at,
            item_count=len(packets["rubric_packets"]),
            source="measured",
        ),
    )
    trace_path = _record_cli_trace(
        args.trace_log,
        default_dir=out_dir,
        event=TraceEvent(
            event_type=TraceEventType.CLI_COMMAND,
            started_at=started_at,
            ended_at=ended_at,
            duration_s=elapsed_s,
            stage="judge_prepare",
            component="llm_judging",
            provider="eobench",
            operation="eobench judge-prepare",
            request={
                "split": str(args.split),
                "arms": arms_filter,
                "seed": args.seed,
            },
            response={
                "rubric_packets": len(packets["rubric_packets"]),
            },
        ),
    )
    _emit(
        {
            "ok": True,
            "output_dir": str(out_dir),
            "arms": arms_filter,
            "rubric_packets": len(packets["rubric_packets"]),
            "duration_s": elapsed_s,
            "trace_log": trace_path,
        }
    )
    return 0


def _cmd_log_timing(args: argparse.Namespace) -> int:
    duration_s: float | None = args.duration_s
    if duration_s is None:
        if args.started_at and args.ended_at:
            t_start = datetime.fromisoformat(args.started_at.replace("Z", "+00:00"))
            t_end = datetime.fromisoformat(args.ended_at.replace("Z", "+00:00"))
            duration_s = max(0.0, round((t_end - t_start).total_seconds(), 4))
        else:
            raise ValueError(
                "Provide --duration-s or both --started-at and --ended-at ISO-8601 timestamps."
            )
    entry = StageTiming(
        stage=args.stage,
        component=args.component or "",
        label=args.label or "",
        duration_s=round(max(0.0, float(duration_s)), 4),
        started_at=args.started_at,
        ended_at=args.ended_at,
        item_count=args.item_count,
        arm_id=args.arm_id,
        source=args.source,
        notes=args.notes or "",
    )
    target = Path(args.timing_log)
    append_stage_timing(target, entry)
    _emit({"ok": True, "timing_log": str(target), "entry": entry.model_dump(mode="json")})
    return 0


def _cmd_log_trace(args: argparse.Namespace) -> int:
    target = Path(args.trace_log)
    if args.from_file:
        src = Path(args.from_file)
        text = src.read_text(encoding="utf-8").strip()
        records: list[dict[str, Any]]
        if text.startswith("{"):
            parsed_obj: Any = None
            try:
                parsed_obj = json.loads(text)
            except json.JSONDecodeError:
                parsed_obj = None
            if isinstance(parsed_obj, dict) and isinstance(parsed_obj.get("events"), list):
                records = [r for r in parsed_obj["events"] if isinstance(r, dict)]
            elif isinstance(parsed_obj, dict):
                records = [parsed_obj]
            else:
                records = read_jsonl(src)
        else:
            records = read_jsonl(src)
        logged_ids: list[str] = []
        for rec in records:
            ev = TraceEvent.model_validate(rec)
            written = append_trace_event(target, ev)
            logged_ids.append(written.event_id)
        _emit(
            {
                "ok": True,
                "trace_log": str(target),
                "logged_count": len(logged_ids),
                "event_ids": logged_ids,
            }
        )
        return 0

    duration_s: float | None = args.duration_s
    if duration_s is None and args.started_at and args.ended_at:
        t_start = datetime.fromisoformat(args.started_at.replace("Z", "+00:00"))
        t_end = datetime.fromisoformat(args.ended_at.replace("Z", "+00:00"))
        duration_s = max(0.0, round((t_end - t_start).total_seconds(), 4))

    req_val = _resolve_value_arg(args.request, args.request_file, args.request_json)
    resp_val = _resolve_value_arg(args.response, args.response_file, args.response_json)
    thinking_val = _resolve_value_arg(args.thinking, args.thinking_file, None)
    thinking_str = str(thinking_val) if thinking_val is not None else ""
    tool_calls = json.loads(args.tool_calls_json) if args.tool_calls_json else []
    tool_results = json.loads(args.tool_results_json) if args.tool_results_json else []
    usage = json.loads(args.usage_json) if args.usage_json else None
    metadata = json.loads(args.metadata_json) if args.metadata_json else {}

    ev = TraceEvent(
        event_type=TraceEventType(args.event_type),
        started_at=args.started_at,
        ended_at=args.ended_at,
        duration_s=round(max(0.0, float(duration_s)), 4) if duration_s is not None else None,
        stage=args.stage or "",
        component=args.component or "",
        arm_id=args.arm_id,
        question_id=args.question_id,
        provider=args.provider or "host_agent",
        model=args.model,
        operation=args.operation or "",
        attempt=args.attempt,
        max_attempts=args.max_attempts,
        retry_delay_s=args.retry_delay_s,
        ok=not bool(args.failed) and not bool(args.error),
        status_code=args.status_code,
        request=req_val,
        response=resp_val,
        thinking=thinking_str,
        tool_calls=tool_calls if isinstance(tool_calls, list) else [],
        tool_results=tool_results if isinstance(tool_results, list) else [],
        usage=usage,
        trace_id=args.trace_id,
        error_type=args.error_type,
        error=args.error,
        metadata=metadata if isinstance(metadata, dict) else {},
    )
    written = append_trace_event(target, ev)
    _emit({"ok": True, "trace_log": str(target), "event": written.model_dump(mode="json")})
    return 0


def _cmd_score(args: argparse.Namespace) -> int:
    started_at = datetime.now(UTC).isoformat()
    t0 = time.perf_counter()
    split = _load_split(args.split)
    arms_filter = _parse_csv_arg(args.arms) or None
    run_paths = _parse_csv_arg(args.runs)
    raw_resps, raw_snaps = load_responses_from_paths(run_paths)
    responses = [ArmResponse.model_validate(r) for r in raw_resps]
    snapshots = [SystemSnapshot.model_validate(s) for s in raw_snaps]

    judgements = (
        json.loads(Path(args.judgements).read_text(encoding="utf-8")) if args.judgements else None
    )
    blind_key = (
        json.loads(Path(args.blind_key).read_text(encoding="utf-8")) if args.blind_key else None
    )

    prompt_text = _resolve_prompt_arg(args.prompt, args.prompt_file)
    timing_paths = _discover_timing_paths(
        args.timings,
        extra_paths=[
            args.split,
            args.judgements,
            args.output,
            args.timing_log,
            *run_paths,
        ],
    )
    loaded_timings = load_stage_timings_from_paths(timing_paths)

    summary = summarize_benchmark(
        split,
        responses,
        arms=arms_filter,
        snapshots=snapshots,
        judgements_payload=judgements,
        blind_key=blind_key,
        benchmark_id=args.benchmark_id,
        generation_prompt=prompt_text or None,
        stage_timings=loaded_timings,
    )
    out_path = Path(args.output)
    atomic_write_json(out_path, summary.model_dump(mode="json"))
    elapsed_s = round(time.perf_counter() - t0, 4)
    trace_path = _record_cli_trace(
        args.trace_log,
        default_dir=out_path.parent,
        event=TraceEvent(
            event_type=TraceEventType.CLI_COMMAND,
            started_at=started_at,
            ended_at=datetime.now(UTC).isoformat(),
            duration_s=elapsed_s,
            stage="scoring",
            component="scoring",
            provider="eobench",
            operation="eobench score",
            request={
                "split": str(args.split),
                "runs": run_paths,
                "arms": arms_filter,
                "judgements": args.judgements,
            },
            response={
                "benchmark_id": summary.benchmark_id,
                "arms": [a.arm_id for a in summary.arms],
                "arm_comparisons": len(summary.arm_comparisons),
            },
        ),
    )
    _emit(
        {
            "ok": True,
            "output": str(out_path),
            "benchmark_id": summary.benchmark_id,
            "arms": [a.arm_id for a in summary.arms],
            "generation_prompt_recorded": bool(summary.generation_prompt),
            "stage_timings_count": len(summary.stage_timings),
            "trace_log": trace_path,
            "arm_comparisons": [
                {
                    "arm_a": ac.arm_a,
                    "arm_b": ac.arm_b,
                    "n_paired": ac.n_paired,
                    "r7_verdict": ac.r7_verdict.value,
                }
                for ac in summary.arm_comparisons
            ],
        }
    )
    return 0


def _cmd_compare(args: argparse.Namespace) -> int:
    started_at = datetime.now(UTC).isoformat()
    t0 = time.perf_counter()
    split = _load_split(args.split)
    raw_a, snaps_a = load_responses_from_paths([args.run_a])
    raw_b, snaps_b = load_responses_from_paths([args.run_b])
    resps_a = [ArmResponse.model_validate(r) for r in raw_a]
    resps_b = [ArmResponse.model_validate(r) for r in raw_b]
    snap_a = next(
        (SystemSnapshot.model_validate(s) for s in snaps_a if s.get("arm_id") == args.arm_a),
        None,
    )
    snap_b = next(
        (SystemSnapshot.model_validate(s) for s in snaps_b if s.get("arm_id") == args.arm_b),
        None,
    )
    prompt_text = _resolve_prompt_arg(args.prompt, args.prompt_file)
    timing_paths = _discover_timing_paths(
        args.timings,
        extra_paths=[args.split, args.run_a, args.run_b, args.output, args.timing_log],
    )
    loaded_timings = load_stage_timings_from_paths(timing_paths)

    summary = compare_runs(
        split,
        responses_a=resps_a,
        responses_b=resps_b,
        arm_a=args.arm_a,
        arm_b=args.arm_b,
        label_a=args.label_a,
        label_b=args.label_b,
        snapshot_a=snap_a,
        snapshot_b=snap_b,
        generation_prompt=prompt_text or None,
        stage_timings=loaded_timings,
    )
    out_path = Path(args.output)
    atomic_write_json(out_path, summary.model_dump(mode="json"))
    ac = summary.arm_comparisons[0] if summary.arm_comparisons else None
    elapsed_s = round(time.perf_counter() - t0, 4)
    trace_path = _record_cli_trace(
        args.trace_log,
        default_dir=out_path.parent,
        event=TraceEvent(
            event_type=TraceEventType.CLI_COMMAND,
            started_at=started_at,
            ended_at=datetime.now(UTC).isoformat(),
            duration_s=elapsed_s,
            stage="compare",
            component="scoring",
            provider="eobench",
            operation="eobench compare",
            request={
                "arm_a": args.arm_a,
                "arm_b": args.arm_b,
                "label_a": args.label_a,
                "label_b": args.label_b,
            },
            response={
                "arm_a": ac.arm_a if ac else None,
                "arm_b": ac.arm_b if ac else None,
                "r7_verdict": ac.r7_verdict.value if ac else None,
                "n_paired": ac.n_paired if ac else 0,
            },
        ),
    )
    _emit(
        {
            "ok": True,
            "output": str(out_path),
            "arm_a": ac.arm_a if ac else None,
            "arm_b": ac.arm_b if ac else None,
            "r7_verdict": ac.r7_verdict.value if ac else None,
            "r7_summary": ac.r7_summary if ac else "",
            "n_paired": ac.n_paired if ac else 0,
            "generation_prompt_recorded": bool(summary.generation_prompt),
            "stage_timings_count": len(summary.stage_timings),
            "trace_log": trace_path,
        }
    )
    return 0


def _cmd_report(args: argparse.Namespace) -> int:
    started_at = datetime.now(UTC).isoformat()
    t0 = time.perf_counter()
    summary = BenchmarkSummary.model_validate_json(Path(args.summary).read_text(encoding="utf-8"))
    split = _load_split(args.split) if args.split else None
    run_paths = _parse_csv_arg(args.runs) if args.runs else []
    responses: list[ArmResponse] = []
    snapshots: list[SystemSnapshot] = []
    if run_paths:
        raw_resps, raw_snaps = load_responses_from_paths(run_paths)
        responses = [ArmResponse.model_validate(r) for r in raw_resps]
        snapshots = [SystemSnapshot.model_validate(s) for s in raw_snaps]

    cli_prompt = _resolve_prompt_arg(args.prompt, args.prompt_file)
    effective_prompt = (
        cli_prompt
        or summary.generation_prompt.strip()
        or (split.generation_prompt.strip() if split is not None else "")
    )
    if not effective_prompt and not args.allow_empty_prompt:
        raise ValueError(
            "All generated benchmark reports must include the generation prompt. "
            "Pass --prompt '...' or --prompt-file <path> (or record it on dataset sample / score; "
            "pass --allow-empty-prompt only for legacy summaries without a recorded prompt)."
        )

    timing_paths = _discover_timing_paths(
        args.timings,
        extra_paths=[args.summary, args.split, args.output_dir, args.timing_log, *run_paths],
    )
    extra_timings = load_stage_timings_from_paths(timing_paths)

    search_dirs: list[Path] = [Path(args.output_dir), Path(args.summary).parent]
    if args.split:
        search_dirs.append(Path(args.split).parent)
    judgements, blind_key, judge_files = _discover_judgements_and_key(
        args.judgements,
        args.blind_key,
        search_dirs=search_dirs,
    )
    trace_paths = discover_trace_paths(
        args.traces,
        extra_paths=[
            args.summary,
            args.split,
            args.output_dir,
            args.trace_log,
            args.judgements,
            *run_paths,
        ],
    )
    loaded_events, trace_sources = load_trace_events_from_paths(trace_paths)
    all_trace_sources = [*trace_sources, *judge_files, *run_paths]

    written = write_benchmark_bundle(
        summary,
        output_dir=args.output_dir,
        split=split,
        responses=responses,
        generation_prompt=effective_prompt,
        extra_timings=extra_timings,
        report_filename=args.report_name,
        trace_output_path=args.trace_output,
        trace_events=loaded_events,
        snapshots=snapshots,
        judgements_payload=judgements,
        blind_key=blind_key,
        trace_source_files=all_trace_sources,
    )
    elapsed_s = round(time.perf_counter() - t0, 4)
    ended_at = datetime.now(UTC).isoformat()
    _record_cli_timing(
        args.timing_log,
        default_dir=Path(args.output_dir),
        timing=StageTiming(
            stage="reporting",
            component="reporting",
            label="Render HTML Dashboard, Trace JSON, Index, CSV & Markdown/LaTeX",
            duration_s=elapsed_s,
            started_at=started_at,
            ended_at=ended_at,
            item_count=summary.total_questions,
            source="measured",
        ),
    )
    _record_cli_trace(
        args.trace_log,
        default_dir=Path(args.output_dir),
        event=TraceEvent(
            event_type=TraceEventType.CLI_COMMAND,
            started_at=started_at,
            ended_at=ended_at,
            duration_s=elapsed_s,
            stage="reporting",
            component="reporting",
            provider="eobench",
            operation="eobench report",
            request={"summary": str(args.summary), "report_name": args.report_name},
            response=written,
        ),
    )
    trace_stats = json.loads(
        Path(written["benchmark_report_trace_json"]).read_text(encoding="utf-8")
    ).get("stats")
    _emit(
        {
            "ok": True,
            "generation_prompt_recorded": bool(effective_prompt),
            "render_duration_s": elapsed_s,
            "trace_stats": trace_stats,
            **written,
        }
    )
    return 0


def _cmd_export_trace(args: argparse.Namespace) -> int:
    if not args.for_report and not args.output:
        raise ValueError("Specify --for-report <report_path> and/or --output <trace_json_path>.")

    report_path = Path(args.for_report) if args.for_report else None
    out_path = (
        Path(args.output)
        if args.output
        else default_trace_path_for_report(report_path or Path("benchmark_report.html"))
    )
    report_name = report_path.name if report_path is not None else out_path.stem

    summary = (
        BenchmarkSummary.model_validate_json(Path(args.summary).read_text(encoding="utf-8"))
        if args.summary
        else None
    )
    split = _load_split(args.split) if args.split else None
    run_paths = _parse_csv_arg(args.runs) if args.runs else []
    responses: list[ArmResponse] = []
    snapshots: list[SystemSnapshot] = []
    if run_paths:
        raw_resps, raw_snaps = load_responses_from_paths(run_paths)
        responses = [ArmResponse.model_validate(r) for r in raw_resps]
        snapshots = [SystemSnapshot.model_validate(s) for s in raw_snaps]

    search_dirs: list[Path] = [out_path.parent]
    if report_path is not None:
        search_dirs.append(report_path.parent)
    if args.summary:
        search_dirs.append(Path(args.summary).parent)
    if args.split:
        search_dirs.append(Path(args.split).parent)

    judgements, blind_key, judge_files = _discover_judgements_and_key(
        args.judgements,
        args.blind_key,
        search_dirs=search_dirs,
    )
    timing_paths = _discover_timing_paths(
        args.timings,
        extra_paths=[
            args.summary,
            args.split,
            args.for_report,
            args.output,
            args.timing_log,
            *run_paths,
        ],
    )
    loaded_timings = load_stage_timings_from_paths(timing_paths)
    trace_paths = discover_trace_paths(
        args.traces,
        extra_paths=[
            args.summary,
            args.split,
            args.for_report,
            args.output,
            args.trace_log,
            args.judgements,
            *run_paths,
        ],
    )
    loaded_events, trace_sources = load_trace_events_from_paths(trace_paths)
    prompt_text = _resolve_prompt_arg(args.prompt, args.prompt_file)

    trace_doc = build_benchmark_trace(
        summary=summary,
        split=split,
        responses=responses,
        snapshots=snapshots,
        trace_events=loaded_events,
        stage_timings=loaded_timings,
        judgements_payload=judgements,
        blind_key=blind_key,
        report_file=report_name,
        generation_prompt=prompt_text or None,
        source_files=[*trace_sources, *judge_files, *run_paths],
    )
    write_benchmark_trace(trace_doc, out_path)
    _emit(
        {
            "ok": True,
            "trace_json": str(out_path),
            "report_file": report_name,
            "stats": trace_doc.stats.model_dump(mode="json"),
        }
    )
    return 0


def _resolve_error_trace_log(args: argparse.Namespace) -> Path | None:
    explicit = getattr(args, "trace_log", None)
    if explicit:
        return Path(explicit)
    env_log = os.environ.get("EOBENCH_TRACE_LOG", "").strip()
    if env_log:
        return Path(env_log)
    for attr in ("output_dir", "output", "for_report"):
        val = getattr(args, attr, None)
        if val:
            p = Path(val)
            return (p / "traces.jsonl") if attr == "output_dir" else (p.parent / "traces.jsonl")
    return None


def build_parser() -> argparse.ArgumentParser:
    """Construct the ``eobench`` CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="eobench",
        description=(
            "GeoSTARS EOQA benchmarking CLI (user-specified arm comparisons & R1-R7 scorecard)."
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # dataset
    ds = sub.add_parser(
        "dataset", help="Inspect, sample, import custom questions, or check EVE index."
    )
    ds_sub = ds.add_subparsers(dest="ds_cmd", required=True)

    ds_ins = ds_sub.add_parser("inspect", help="Inspect eoqa_benchmark.json distributions.")
    ds_ins.add_argument("--input", required=True)
    ds_ins.add_argument("--trace-log", default=None, help="Optional JSONL trace log file.")
    ds_ins.set_defaults(func=_cmd_dataset_inspect)

    ds_samp = ds_sub.add_parser("sample", help="Create a frozen stratified split.")
    ds_samp.add_argument("--input", required=True)
    ds_samp.add_argument(
        "--preset", default="smoke", choices=["smoke", "standard", "full", "custom"]
    )
    ds_samp.add_argument("--n", type=int, default=None)
    ds_samp.add_argument("--seed", type=int, default=42)
    ds_samp.add_argument("--domains", default=None, help="Comma-separated EO domain filter.")
    ds_samp.add_argument(
        "--exclude-domains", default=None, help="Comma-separated EO domains to exclude."
    )
    ds_samp.add_argument(
        "--collections", default=None, help="Comma-separated source_collection filter."
    )
    ds_samp.add_argument(
        "--archetypes", default=None, help="Comma-separated QuestionArchetype filter."
    )
    ds_samp.add_argument(
        "--exclude-archetypes", default=None, help="Comma-separated archetypes to exclude."
    )
    ds_samp.add_argument("--ids", default=None, help="Comma-separated explicit question IDs.")
    ds_samp.add_argument(
        "--exclude-ids", default=None, help="Comma-separated question IDs to exclude."
    )
    ds_samp.add_argument("--year-min", type=int, default=None)
    ds_samp.add_argument("--year-max", type=int, default=None)
    ds_samp.add_argument("--query", default=None, help="Optional keyword substring filter.")
    ds_samp.add_argument(
        "--strategy",
        default="stratified",
        choices=list(SAMPLING_STRATEGIES),
        help="Sampling strategy.",
    )
    ds_samp.add_argument("--prompt", default=None, help="Verbatim user generation prompt.")
    ds_samp.add_argument(
        "--prompt-file", default=None, help="Path to UTF-8 file containing the generation prompt."
    )
    ds_samp.add_argument("--timing-log", default=None, help="Optional JSONL timing log file.")
    ds_samp.add_argument("--trace-log", default=None, help="Optional JSONL trace log file.")
    ds_samp.add_argument("--output", required=True)
    ds_samp.set_defaults(func=_cmd_dataset_sample)

    ds_cust = ds_sub.add_parser("import-custom", help="Import user-supplied custom EO questions.")
    ds_cust.add_argument("--input", default=None, help="Optional JSON/YAML/CSV/text file.")
    ds_cust.add_argument(
        "--question", action="append", default=[], help="Inline question (repeatable)."
    )
    ds_cust.add_argument("--domain", default="custom")
    ds_cust.add_argument("--seed", type=int, default=42)
    ds_cust.add_argument("--prompt", default=None, help="Verbatim user generation prompt.")
    ds_cust.add_argument(
        "--prompt-file", default=None, help="Path to UTF-8 file containing the generation prompt."
    )
    ds_cust.add_argument("--timing-log", default=None, help="Optional JSONL timing log file.")
    ds_cust.add_argument("--trace-log", default=None, help="Optional JSONL trace log file.")
    ds_cust.add_argument("--output", required=True)
    ds_cust.set_defaults(func=_cmd_dataset_import_custom)

    ds_idx = ds_sub.add_parser(
        "check-index", help="Tag in_eve_index via zero-token POST /retrieve."
    )
    ds_idx.add_argument("--split", required=True)
    ds_idx.add_argument("--collections", default=None)
    ds_idx.add_argument("--k", type=int, default=5)
    ds_idx.add_argument("--max-retries", type=int, default=DEFAULT_MAX_RETRIES)
    ds_idx.add_argument("--retry-backoff-s", type=float, default=DEFAULT_RETRY_BACKOFF_S)
    ds_idx.add_argument("--timing-log", default=None, help="Optional JSONL timing log file.")
    ds_idx.add_argument("--trace-log", default=None, help="Optional JSONL trace log file.")
    ds_idx.add_argument("--output", default=None)
    ds_idx.set_defaults(func=_cmd_dataset_check_index)

    # run-eve
    re_p = sub.add_parser("run-eve", help="Run selected EVE arms with resumable JSONL checkpoints.")
    re_p.add_argument("--split", required=True)
    re_p.add_argument(
        "--arms",
        default="eve_rag_instruct",
        help=f"Comma-separated arm IDs (built-ins: {', '.join(sorted(BUILTIN_ARMS))}).",
    )
    re_p.add_argument("--arms-file", default=None, help="Optional custom arms JSON file.")
    re_p.add_argument("--output-dir", required=True)
    re_p.add_argument("--no-resume", action="store_true")
    re_p.add_argument("--max-tokens", type=int, default=None)
    re_p.add_argument("--concurrency", type=int, default=1)
    re_p.add_argument(
        "--max-retries",
        type=int,
        default=DEFAULT_MAX_RETRIES,
        help="Automatic retries on transient EVE HTTP/network errors (default: 2).",
    )
    re_p.add_argument(
        "--retry-backoff-s",
        type=float,
        default=DEFAULT_RETRY_BACKOFF_S,
        help="Initial exponential retry backoff in seconds (default: 1.0).",
    )
    re_p.add_argument("--timing-log", default=None, help="Optional shared JSONL timing log file.")
    re_p.add_argument("--trace-log", default=None, help="Optional shared JSONL trace log file.")
    re_p.add_argument("--notes", default="")
    re_p.set_defaults(func=_cmd_run_eve)

    # export-tasks
    et_p = sub.add_parser("export-tasks", help="Export per-question prompts for external skills.")
    et_p.add_argument("--split", required=True)
    et_p.add_argument("--timing-log", default=None, help="Optional JSONL timing log file.")
    et_p.add_argument("--trace-log", default=None, help="Optional JSONL trace log file.")
    et_p.add_argument("--output", required=True)
    et_p.set_defaults(func=_cmd_export_tasks)

    # ingest-arm
    ia_p = sub.add_parser(
        "ingest-arm",
        help="Ingest native geostars-gee-analysis, litwebreview, or JSONL outputs.",
    )
    ia_p.add_argument("--arm", required=True)
    ia_p.add_argument("--modality", default=None, choices=[m.value for m in ArmModality])
    ia_p.add_argument("--from-gee-dir", default=None)
    ia_p.add_argument("--from-litwebreview-dir", default=None)
    ia_p.add_argument("--from-jsonl", default=None)
    ia_p.add_argument("--output-dir", required=True)
    ia_p.add_argument(
        "--duration-s",
        type=float,
        default=None,
        help="Optional measured wall-clock seconds spent executing this peer arm.",
    )
    ia_p.add_argument("--timing-log", default=None, help="Optional shared JSONL timing log file.")
    ia_p.add_argument("--trace-log", default=None, help="Optional shared JSONL trace log file.")
    ia_p.add_argument("--notes", default="")
    ia_p.set_defaults(func=_cmd_ingest_arm)

    # judge-prepare
    jp_p = sub.add_parser(
        "judge-prepare",
        help="Create blinded randomized rubric packets for host-agent judging.",
    )
    jp_p.add_argument("--split", required=True)
    jp_p.add_argument("--runs", required=True, help="Comma-separated run dirs or JSONL files.")
    jp_p.add_argument(
        "--arms",
        default=None,
        help="Optional comma-separated arm IDs to restrict rubric judging packets.",
    )
    jp_p.add_argument("--output-dir", required=True)
    jp_p.add_argument("--seed", type=int, default=42)
    jp_p.add_argument("--timing-log", default=None, help="Optional JSONL timing log file.")
    jp_p.add_argument("--trace-log", default=None, help="Optional JSONL trace log file.")
    jp_p.set_defaults(func=_cmd_judge_prepare)

    # log-timing
    lt_p = sub.add_parser(
        "log-timing",
        help="Append a wall-clock stage/component timing record (e.g. llm_judging, host_agent).",
    )
    lt_p.add_argument("--timing-log", required=True, help="Target JSONL timing log path.")
    lt_p.add_argument(
        "--stage",
        required=True,
        help="Stage ID (e.g. sampling, eve:eve_rag_instruct, host_agent:host_llm, llm_judging).",
    )
    lt_p.add_argument(
        "--component",
        default=None,
        help="Component bucket (sampling, eve, host_agent, llm_judging, scoring, reporting).",
    )
    lt_p.add_argument("--label", default="", help="Human-readable stage label.")
    lt_p.add_argument("--duration-s", type=float, default=None, help="Elapsed wall-clock seconds.")
    lt_p.add_argument("--started-at", default=None, help="Optional ISO-8601 UTC start timestamp.")
    lt_p.add_argument("--ended-at", default=None, help="Optional ISO-8601 UTC end timestamp.")
    lt_p.add_argument("--item-count", type=int, default=None, help="Optional items processed.")
    lt_p.add_argument("--arm-id", default=None, help="Optional arm ID associated with this timing.")
    lt_p.add_argument("--source", default="measured")
    lt_p.add_argument("--notes", default="")
    lt_p.set_defaults(func=_cmd_log_timing)

    # log-trace
    tr_p = sub.add_parser(
        "log-trace",
        help="Append host-side call, LLM response, thinking, tool, retry, or error trace event(s).",
    )
    tr_p.add_argument("--trace-log", required=True, help="Target JSONL trace log path.")
    tr_p.add_argument(
        "--from-file",
        default=None,
        help="Optional JSONL or JSON file of TraceEvent dicts to append in batch.",
    )
    tr_p.add_argument(
        "--event-type",
        default=TraceEventType.LLM_CALL.value,
        choices=[t.value for t in TraceEventType],
    )
    tr_p.add_argument("--stage", default="")
    tr_p.add_argument("--component", default=None)
    tr_p.add_argument("--arm-id", default=None)
    tr_p.add_argument("--question-id", default=None)
    tr_p.add_argument("--provider", default="host_agent")
    tr_p.add_argument("--model", default=None)
    tr_p.add_argument("--operation", default="")
    tr_p.add_argument("--attempt", type=int, default=1)
    tr_p.add_argument("--max-attempts", type=int, default=1)
    tr_p.add_argument("--retry-delay-s", type=float, default=None)
    tr_p.add_argument("--failed", action="store_true", help="Mark event ok=False.")
    tr_p.add_argument("--status-code", type=int, default=None)
    tr_p.add_argument("--duration-s", type=float, default=None)
    tr_p.add_argument("--started-at", default=None)
    tr_p.add_argument("--ended-at", default=None)
    tr_p.add_argument("--request", default=None)
    tr_p.add_argument("--request-file", default=None)
    tr_p.add_argument("--request-json", default=None)
    tr_p.add_argument("--response", default=None)
    tr_p.add_argument("--response-file", default=None)
    tr_p.add_argument("--response-json", default=None)
    tr_p.add_argument("--thinking", default=None)
    tr_p.add_argument("--thinking-file", default=None)
    tr_p.add_argument("--tool-calls-json", default=None)
    tr_p.add_argument("--tool-results-json", default=None)
    tr_p.add_argument("--usage-json", default=None)
    tr_p.add_argument("--trace-id", default=None)
    tr_p.add_argument("--error-type", default=None)
    tr_p.add_argument("--error", default=None)
    tr_p.add_argument("--metadata-json", default=None)
    tr_p.set_defaults(func=_cmd_log_trace)

    # export-trace
    xt_p = sub.add_parser(
        "export-trace",
        help="Compile and write an adjacent *_trace.json file for any generated report.",
    )
    xt_p.add_argument(
        "--for-report",
        default=None,
        help="Report path (e.g. ./bench_out/custom.md -> ./bench_out/custom_trace.json).",
    )
    xt_p.add_argument("--output", default=None, help="Explicit output path for trace JSON.")
    xt_p.add_argument("--summary", default=None)
    xt_p.add_argument("--split", default=None)
    xt_p.add_argument("--runs", default=None)
    xt_p.add_argument("--traces", default=None, help="Comma-separated trace JSONL/JSON paths/dirs.")
    xt_p.add_argument("--trace-log", default=None)
    xt_p.add_argument("--judgements", default=None)
    xt_p.add_argument("--blind-key", default=None)
    xt_p.add_argument("--timings", default=None)
    xt_p.add_argument("--timing-log", default=None)
    xt_p.add_argument("--prompt", default=None)
    xt_p.add_argument("--prompt-file", default=None)
    xt_p.set_defaults(func=_cmd_export_trace)

    # score
    sc_p = sub.add_parser(
        "score", help="Compute R1-R7 scorecard and all-pairs R7 comparisons across evaluated arms."
    )
    sc_p.add_argument("--split", required=True)
    sc_p.add_argument("--runs", required=True, help="Comma-separated run dirs or JSONL files.")
    sc_p.add_argument(
        "--arms",
        default=None,
        help=(
            "Optional comma-separated arm IDs to filter/order evaluated arms "
            "(all pairs among them are compared)."
        ),
    )
    sc_p.add_argument("--judgements", default=None)
    sc_p.add_argument("--blind-key", default=None)
    sc_p.add_argument("--benchmark-id", default=None)
    sc_p.add_argument("--prompt", default=None, help="Verbatim user generation prompt.")
    sc_p.add_argument(
        "--prompt-file", default=None, help="Path to UTF-8 file containing the generation prompt."
    )
    sc_p.add_argument(
        "--timings", default=None, help="Comma-separated timing JSONL/JSON files or dirs."
    )
    sc_p.add_argument("--timing-log", default=None, help="Optional timing log file to include.")
    sc_p.add_argument("--trace-log", default=None, help="Optional JSONL trace log file.")
    sc_p.add_argument("--output", required=True)
    sc_p.set_defaults(func=_cmd_score)

    # compare
    cp_p = sub.add_parser(
        "compare", help="Compare two separate runs (e.g. longitudinal snapshots or arm dirs)."
    )
    cp_p.add_argument("--split", required=True)
    cp_p.add_argument("--run-a", required=True, help="Run directory or JSONL for arm A.")
    cp_p.add_argument("--run-b", required=True, help="Run directory or JSONL for arm B.")
    cp_p.add_argument("--arm-a", required=True, help="Arm ID to extract from --run-a.")
    cp_p.add_argument("--arm-b", required=True, help="Arm ID to extract from --run-b.")
    cp_p.add_argument("--label-a", default=None, help="Optional display label for arm A.")
    cp_p.add_argument("--label-b", default=None, help="Optional display label for arm B.")
    cp_p.add_argument("--prompt", default=None, help="Verbatim user generation prompt.")
    cp_p.add_argument(
        "--prompt-file", default=None, help="Path to UTF-8 file containing the generation prompt."
    )
    cp_p.add_argument(
        "--timings", default=None, help="Comma-separated timing JSONL/JSON files or dirs."
    )
    cp_p.add_argument("--timing-log", default=None, help="Optional timing log file to include.")
    cp_p.add_argument("--trace-log", default=None, help="Optional JSONL trace log file.")
    cp_p.add_argument("--output", required=True)
    cp_p.set_defaults(func=_cmd_compare)

    # report
    rp_p = sub.add_parser(
        "report",
        help="Render benchmark_report.html, adjacent benchmark_report_trace.json, index, CSV & MD.",
    )
    rp_p.add_argument("--summary", required=True)
    rp_p.add_argument("--split", default=None)
    rp_p.add_argument("--runs", default=None)
    rp_p.add_argument(
        "--report-name",
        default="benchmark_report.html",
        help="HTML report filename inside --output-dir (default: benchmark_report.html).",
    )
    rp_p.add_argument(
        "--trace-output",
        default=None,
        help="Explicit trace JSON path (default: <report_stem>_trace.json adjacent to report).",
    )
    rp_p.add_argument(
        "--traces",
        default=None,
        help="Comma-separated extra trace JSONL/JSON files or directories to merge.",
    )
    rp_p.add_argument("--trace-log", default=None, help="Optional JSONL trace log file.")
    rp_p.add_argument(
        "--judgements", default=None, help="Optional judgements.json to include in trace."
    )
    rp_p.add_argument(
        "--blind-key", default=None, help="Optional blind_key.json for unblinding trace."
    )
    rp_p.add_argument("--prompt", default=None, help="Verbatim user generation prompt.")
    rp_p.add_argument(
        "--prompt-file", default=None, help="Path to UTF-8 file containing the generation prompt."
    )
    rp_p.add_argument(
        "--allow-empty-prompt",
        action="store_true",
        help="Allow rendering legacy summaries with no recorded generation prompt.",
    )
    rp_p.add_argument(
        "--timings", default=None, help="Comma-separated extra timing JSONL/JSON files or dirs."
    )
    rp_p.add_argument("--timing-log", default=None, help="Optional JSONL timing log file.")
    rp_p.add_argument("--output-dir", required=True)
    rp_p.set_defaults(func=_cmd_report)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    configure_stderr_logging()
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except Exception as exc:
        err_trace = _resolve_error_trace_log(args)
        if err_trace is not None:
            with contextlib.suppress(Exception):
                append_trace_event(
                    err_trace,
                    TraceEvent(
                        event_type=TraceEventType.ERROR,
                        stage=str(getattr(args, "command", "cli") or "cli"),
                        provider="eobench",
                        operation=f"eobench {getattr(args, 'command', '')}".strip(),
                        ok=False,
                        error_type=type(exc).__name__,
                        error=str(exc),
                        metadata={"traceback": traceback.format_exc()[-2000:]},
                    ),
                )
        raise


if __name__ == "__main__":
    raise SystemExit(main())
