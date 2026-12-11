"""Unified ``eobench`` CLI for the containerized ``geostars-benchmark`` skill."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from geostars_benchmark.arms import BUILTIN_ARMS, resolve_arm_configs
from geostars_benchmark.eve_runner import check_index_presence, run_eve_arm
from geostars_benchmark.ingestors import (
    export_host_tasks,
    ingest_gee_analysis_dir,
    ingest_generic_jsonl,
    ingest_litwebreview_dir,
)
from geostars_benchmark.io_utils import (
    append_stage_timing,
    atomic_write_json,
    load_responses_from_paths,
    load_stage_timings_from_paths,
)
from geostars_benchmark.report_renderer import write_benchmark_bundle
from geostars_benchmark.scoring import (
    build_blind_judge_packets,
    compare_runs,
    summarize_benchmark,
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
    BenchmarkTrack,
    SplitManifest,
    StageTiming,
    SystemSnapshot,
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


def _emit(payload: Any) -> None:
    sys.stdout.write(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")


def _load_split(path: str | Path) -> SplitManifest:
    return SplitManifest.model_validate_json(Path(path).read_text(encoding="utf-8"))


def _cmd_dataset_inspect(args: argparse.Namespace) -> int:
    questions = load_eoqa_dataset(args.input)
    _emit(inspect_dataset(questions))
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
            ended_at=datetime.now(UTC).isoformat(),
            item_count=split.total_questions,
            source="measured",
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
            ended_at=datetime.now(UTC).isoformat(),
            item_count=split.total_questions,
            source="measured",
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
        }
    )
    return 0


def _cmd_dataset_check_index(args: argparse.Namespace) -> int:
    started_at = datetime.now(UTC).isoformat()
    t0 = time.perf_counter()
    split = _load_split(args.split)
    cols = _parse_csv_arg(args.collections) or None
    updated = asyncio.run(check_index_presence(split, collections=cols, k=args.k))
    out_path = Path(args.output or args.split)
    atomic_write_json(out_path, updated.model_dump(mode="json"))
    elapsed_s = round(time.perf_counter() - t0, 3)
    timing_path = _record_cli_timing(
        args.timing_log,
        default_dir=out_path.parent,
        timing=StageTiming(
            stage="index_check",
            component="sampling",
            label="EVE Qdrant Index Presence Check",
            duration_s=elapsed_s,
            started_at=started_at,
            ended_at=datetime.now(UTC).isoformat(),
            item_count=len(updated.questions),
            source="measured",
        ),
    )
    in_cnt = sum(1 for q in updated.questions if q.in_eve_index is True)
    out_cnt = sum(1 for q in updated.questions if q.in_eve_index is False)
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
        }
    )
    return 0


def _cmd_run_eve(args: argparse.Namespace) -> int:
    split = _load_split(args.split)
    arm_ids = _parse_csv_arg(args.arms)
    arms = resolve_arm_configs(arm_ids or None, arms_file=args.arms_file)
    out_dir = Path(args.output_dir)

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
                    "total_tokens": sum(r.total_tokens or 0 for r in resps),
                    "duration_s": snap.duration_s,
                }
            )
        return summaries

    arm_reports = asyncio.run(_run_all())
    _emit(
        {
            "ok": True,
            "split_id": split.split_id,
            "output_dir": str(out_dir),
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
    _record_cli_timing(
        args.timing_log,
        default_dir=out_path.parent,
        timing=StageTiming(
            stage="export_tasks",
            component="host_agent",
            label="Export Host Peer Task Prompts",
            duration_s=elapsed_s,
            started_at=started_at,
            ended_at=datetime.now(UTC).isoformat(),
            item_count=payload["total_tasks"],
            source="measured",
        ),
    )
    _emit(
        {
            "ok": True,
            "output": str(out_path),
            "total_tasks": payload["total_tasks"],
            "duration_s": elapsed_s,
        }
    )
    return 0


def _cmd_ingest_arm(args: argparse.Namespace) -> int:
    mod = ArmModality(args.modality) if args.modality else None
    out_dir = Path(args.output_dir)
    if args.from_gee_dir:
        resps, snap = ingest_gee_analysis_dir(
            args.from_gee_dir,
            arm_id=args.arm,
            modality=mod,
            output_dir=out_dir,
            notes=args.notes or "",
            duration_s=args.duration_s,
        )
    elif args.from_litwebreview_dir:
        resps, snap = ingest_litwebreview_dir(
            args.from_litwebreview_dir,
            arm_id=args.arm,
            output_dir=out_dir,
            notes=args.notes or "",
            duration_s=args.duration_s,
        )
    elif args.from_jsonl:
        resps, snap = ingest_generic_jsonl(
            args.from_jsonl,
            arm_id=args.arm,
            modality=mod,
            output_dir=out_dir,
            notes=args.notes or "",
            duration_s=args.duration_s,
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

    _emit(
        {
            "ok": True,
            "arm_id": args.arm,
            "snapshot_id": snap.snapshot_id,
            "ingested_count": len(resps),
            "duration_s": snap.duration_s,
            "output_dir": str(out_dir),
        }
    )
    return 0


def _cmd_judge_prepare(args: argparse.Namespace) -> int:
    started_at = datetime.now(UTC).isoformat()
    t0 = time.perf_counter()
    split = _load_split(args.split)
    raw_resps, _ = load_responses_from_paths(_parse_csv_arg(args.runs))
    responses = [ArmResponse.model_validate(r) for r in raw_resps]
    out_dir = Path(args.output_dir)
    packets, _ = build_blind_judge_packets(
        split,
        responses,
        output_dir=out_dir,
        seed=args.seed,
    )
    elapsed_s = round(time.perf_counter() - t0, 4)
    _record_cli_timing(
        args.timing_log,
        default_dir=out_dir,
        timing=StageTiming(
            stage="judge_prepare",
            component="llm_judging",
            label="Prepare Blinded Judging Packets",
            duration_s=elapsed_s,
            started_at=started_at,
            ended_at=datetime.now(UTC).isoformat(),
            item_count=len(packets["rubric_packets"]),
            source="measured",
        ),
    )
    _emit(
        {
            "ok": True,
            "output_dir": str(out_dir),
            "rubric_packets": len(packets["rubric_packets"]),
            "pairwise_packets": len(packets["pairwise_packets"]),
            "duration_s": elapsed_s,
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


def _cmd_score(args: argparse.Namespace) -> int:
    split = _load_split(args.split)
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
        snapshots=snapshots,
        judgements_payload=judgements,
        blind_key=blind_key,
        benchmark_id=args.benchmark_id,
        generation_prompt=prompt_text or None,
        stage_timings=loaded_timings,
    )
    out_path = Path(args.output)
    atomic_write_json(out_path, summary.model_dump(mode="json"))
    _emit(
        {
            "ok": True,
            "output": str(out_path),
            "benchmark_id": summary.benchmark_id,
            "arms": [a.arm_id for a in summary.arms],
            "generation_prompt_recorded": bool(summary.generation_prompt),
            "stage_timings_count": len(summary.stage_timings),
            "track_verdicts": [
                {
                    "matchup_id": tc.matchup_id,
                    "track": tc.track.value,
                    "eve_arm": tc.eve_arm,
                    "peer_arm": tc.peer_arm,
                    "r7_verdict": tc.r7_verdict.value,
                }
                for tc in summary.track_comparisons
            ],
        }
    )
    return 0


def _cmd_compare(args: argparse.Namespace) -> int:
    split = _load_split(args.split)
    raw_a, snaps_a = load_responses_from_paths([args.eve_run])
    raw_b, snaps_b = load_responses_from_paths([args.peer_run])
    resps_a = [ArmResponse.model_validate(r) for r in raw_a]
    resps_b = [ArmResponse.model_validate(r) for r in raw_b]
    snap_a = next(
        (SystemSnapshot.model_validate(s) for s in snaps_a if s.get("arm_id") == args.eve_arm),
        None,
    )
    snap_b = next(
        (SystemSnapshot.model_validate(s) for s in snaps_b if s.get("arm_id") == args.peer_arm),
        None,
    )
    prompt_text = _resolve_prompt_arg(args.prompt, args.prompt_file)
    timing_paths = _discover_timing_paths(
        args.timings,
        extra_paths=[args.split, args.eve_run, args.peer_run, args.output, args.timing_log],
    )
    loaded_timings = load_stage_timings_from_paths(timing_paths)

    summary = compare_runs(
        split,
        eve_responses=resps_a,
        peer_responses=resps_b,
        eve_arm=args.eve_arm,
        peer_arm=args.peer_arm,
        track=BenchmarkTrack(args.track),
        eve_label=args.eve_label,
        peer_label=args.peer_label,
        eve_snapshot=snap_a,
        peer_snapshot=snap_b,
        generation_prompt=prompt_text or None,
        stage_timings=loaded_timings,
    )
    atomic_write_json(Path(args.output), summary.model_dump(mode="json"))
    tc = summary.track_comparisons[0] if summary.track_comparisons else None
    _emit(
        {
            "ok": True,
            "output": str(args.output),
            "matchup_id": tc.matchup_id if tc else None,
            "r7_verdict": tc.r7_verdict.value if tc else None,
            "r7_summary": tc.r7_summary if tc else "",
            "n_paired": tc.n_paired if tc else 0,
            "generation_prompt_recorded": bool(summary.generation_prompt),
            "stage_timings_count": len(summary.stage_timings),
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
    if run_paths:
        raw_resps, _ = load_responses_from_paths(run_paths)
        responses = [ArmResponse.model_validate(r) for r in raw_resps]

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
    written = write_benchmark_bundle(
        summary,
        output_dir=args.output_dir,
        split=split,
        responses=responses,
        generation_prompt=effective_prompt,
        extra_timings=extra_timings,
    )
    elapsed_s = round(time.perf_counter() - t0, 4)
    _record_cli_timing(
        args.timing_log,
        default_dir=Path(args.output_dir),
        timing=StageTiming(
            stage="reporting",
            component="reporting",
            label="Render HTML Dashboard, Index, CSV & Markdown/LaTeX",
            duration_s=elapsed_s,
            started_at=started_at,
            ended_at=datetime.now(UTC).isoformat(),
            item_count=summary.total_questions,
            source="measured",
        ),
    )
    _emit(
        {
            "ok": True,
            "generation_prompt_recorded": bool(effective_prompt),
            "render_duration_s": elapsed_s,
            **written,
        }
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Construct the ``eobench`` CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="eobench",
        description=(
            "GeoSTARS EOQA benchmarking CLI (EVE modalities vs. paired peers & evolutions)."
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
    ds_cust.add_argument("--output", required=True)
    ds_cust.set_defaults(func=_cmd_dataset_import_custom)

    ds_idx = ds_sub.add_parser(
        "check-index", help="Tag in_eve_index via zero-token POST /retrieve."
    )
    ds_idx.add_argument("--split", required=True)
    ds_idx.add_argument("--collections", default=None)
    ds_idx.add_argument("--k", type=int, default=5)
    ds_idx.add_argument("--timing-log", default=None, help="Optional JSONL timing log file.")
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
    re_p.add_argument("--timing-log", default=None, help="Optional shared JSONL timing log file.")
    re_p.add_argument("--notes", default="")
    re_p.set_defaults(func=_cmd_run_eve)

    # export-tasks
    et_p = sub.add_parser("export-tasks", help="Export per-question prompts for external skills.")
    et_p.add_argument("--split", required=True)
    et_p.add_argument("--timing-log", default=None, help="Optional JSONL timing log file.")
    et_p.add_argument("--output", required=True)
    et_p.set_defaults(func=_cmd_export_tasks)

    # ingest-arm
    ia_p = sub.add_parser(
        "ingest-arm", help="Ingest native gee-analysis, litwebreview, or JSONL outputs."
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
    ia_p.add_argument("--notes", default="")
    ia_p.set_defaults(func=_cmd_ingest_arm)

    # judge-prepare
    jp_p = sub.add_parser(
        "judge-prepare", help="Create blinded randomized packets for host-agent judging."
    )
    jp_p.add_argument("--split", required=True)
    jp_p.add_argument("--runs", required=True, help="Comma-separated run dirs or JSONL files.")
    jp_p.add_argument("--output-dir", required=True)
    jp_p.add_argument("--seed", type=int, default=42)
    jp_p.add_argument("--timing-log", default=None, help="Optional JSONL timing log file.")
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

    # score
    sc_p = sub.add_parser("score", help="Compute R1-R7 scorecard across all runs and tracks.")
    sc_p.add_argument("--split", required=True)
    sc_p.add_argument("--runs", required=True, help="Comma-separated run dirs or JSONL files.")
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
    sc_p.add_argument("--output", required=True)
    sc_p.set_defaults(func=_cmd_score)

    # compare
    cp_p = sub.add_parser(
        "compare", help="Compare two separate runs (e.g. Track 5 EVE evolutions)."
    )
    cp_p.add_argument("--split", required=True)
    cp_p.add_argument("--eve-run", required=True)
    cp_p.add_argument("--peer-run", required=True)
    cp_p.add_argument("--eve-arm", required=True)
    cp_p.add_argument("--peer-arm", required=True)
    cp_p.add_argument("--eve-label", default=None)
    cp_p.add_argument("--peer-label", default=None)
    cp_p.add_argument(
        "--track",
        default=BenchmarkTrack.TRACK5_EVOLUTION.value,
        choices=[t.value for t in BenchmarkTrack],
    )
    cp_p.add_argument("--prompt", default=None, help="Verbatim user generation prompt.")
    cp_p.add_argument(
        "--prompt-file", default=None, help="Path to UTF-8 file containing the generation prompt."
    )
    cp_p.add_argument(
        "--timings", default=None, help="Comma-separated timing JSONL/JSON files or dirs."
    )
    cp_p.add_argument("--timing-log", default=None, help="Optional timing log file to include.")
    cp_p.add_argument("--output", required=True)
    cp_p.set_defaults(func=_cmd_compare)

    # report
    rp_p = sub.add_parser(
        "report", help="Render benchmark_report.html, index.html, CSV & Markdown/LaTeX."
    )
    rp_p.add_argument("--summary", required=True)
    rp_p.add_argument("--split", default=None)
    rp_p.add_argument("--runs", default=None)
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
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
