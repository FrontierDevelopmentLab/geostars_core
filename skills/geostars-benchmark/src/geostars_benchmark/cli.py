"""Unified ``eobench`` CLI for the containerized ``geostars-benchmark`` skill."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from collections.abc import Sequence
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
from geostars_benchmark.io_utils import atomic_write_json, load_responses_from_paths
from geostars_benchmark.report_renderer import write_benchmark_bundle
from geostars_benchmark.scoring import (
    build_blind_judge_packets,
    compare_runs,
    summarize_benchmark,
)
from geostars_core.benchmark.dataset import (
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
    SystemSnapshot,
)
from geostars_core.core.logging import configure_stderr_logging


def _parse_csv_arg(raw: str | None) -> list[str]:
    if not raw:
        return []
    return [part.strip() for part in raw.split(",") if part.strip()]


def _emit(payload: Any) -> None:
    sys.stdout.write(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")


def _load_split(path: str | Path) -> SplitManifest:
    return SplitManifest.model_validate_json(Path(path).read_text(encoding="utf-8"))


def _cmd_dataset_inspect(args: argparse.Namespace) -> int:
    questions = load_eoqa_dataset(args.input)
    _emit(inspect_dataset(questions))
    return 0


def _cmd_dataset_sample(args: argparse.Namespace) -> int:
    questions = load_eoqa_dataset(args.input)
    split = create_stratified_split(
        questions,
        preset=args.preset,
        n=args.n,
        seed=args.seed,
        domains=_parse_csv_arg(args.domains) or None,
        collections=_parse_csv_arg(args.collections) or None,
        ids=_parse_csv_arg(args.ids) or None,
        year_min=args.year_min,
        year_max=args.year_max,
        source_path=str(args.input),
    )
    atomic_write_json(Path(args.output), split.model_dump(mode="json"))
    _emit(
        {
            "ok": True,
            "output": str(args.output),
            "split_id": split.split_id,
            "total_questions": split.total_questions,
            "collection_counts": split.collection_counts,
            "domain_counts": split.domain_counts,
            "estimated_eve_tokens_per_arm": split.estimated_eve_tokens_per_arm,
        }
    )
    return 0


def _cmd_dataset_import_custom(args: argparse.Namespace) -> int:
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
        source_path=str(args.input or "inline"),
    )
    atomic_write_json(Path(args.output), split.model_dump(mode="json"))
    _emit(
        {
            "ok": True,
            "output": str(args.output),
            "split_id": split.split_id,
            "total_questions": split.total_questions,
            "has_reference_answers": any(bool(q.reference_answer) for q in split.questions),
            "estimated_eve_tokens_per_arm": split.estimated_eve_tokens_per_arm,
        }
    )
    return 0


def _cmd_dataset_check_index(args: argparse.Namespace) -> int:
    split = _load_split(args.split)
    cols = _parse_csv_arg(args.collections) or None
    updated = asyncio.run(check_index_presence(split, collections=cols, k=args.k))
    out_path = Path(args.output or args.split)
    atomic_write_json(out_path, updated.model_dump(mode="json"))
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
            summaries.append(
                {
                    "arm_id": arm.arm_id,
                    "snapshot_id": snap.snapshot_id,
                    "eve_api_version": snap.eve_api_version,
                    "completed": len(resps),
                    "ok_count": sum(1 for r in resps if r.ok),
                    "total_tokens": sum(r.total_tokens or 0 for r in resps),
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
    split = _load_split(args.split)
    payload = export_host_tasks(split, output_path=args.output)
    _emit({"ok": True, "output": str(args.output), "total_tasks": payload["total_tasks"]})
    return 0


def _cmd_ingest_arm(args: argparse.Namespace) -> int:
    mod = ArmModality(args.modality) if args.modality else None
    if args.from_gee_dir:
        resps, snap = ingest_gee_analysis_dir(
            args.from_gee_dir,
            arm_id=args.arm,
            modality=mod,
            output_dir=args.output_dir,
            notes=args.notes or "",
        )
    elif args.from_litwebreview_dir:
        resps, snap = ingest_litwebreview_dir(
            args.from_litwebreview_dir,
            arm_id=args.arm,
            output_dir=args.output_dir,
            notes=args.notes or "",
        )
    elif args.from_jsonl:
        resps, snap = ingest_generic_jsonl(
            args.from_jsonl,
            arm_id=args.arm,
            modality=mod,
            output_dir=args.output_dir,
            notes=args.notes or "",
        )
    else:
        raise ValueError("Provide one of --from-gee-dir, --from-litwebreview-dir, or --from-jsonl.")

    _emit(
        {
            "ok": True,
            "arm_id": args.arm,
            "snapshot_id": snap.snapshot_id,
            "ingested_count": len(resps),
            "output_dir": str(args.output_dir),
        }
    )
    return 0


def _cmd_judge_prepare(args: argparse.Namespace) -> int:
    split = _load_split(args.split)
    raw_resps, _ = load_responses_from_paths(_parse_csv_arg(args.runs))
    responses = [ArmResponse.model_validate(r) for r in raw_resps]
    packets, _ = build_blind_judge_packets(
        split,
        responses,
        output_dir=args.output_dir,
        seed=args.seed,
    )
    _emit(
        {
            "ok": True,
            "output_dir": str(args.output_dir),
            "rubric_packets": len(packets["rubric_packets"]),
            "pairwise_packets": len(packets["pairwise_packets"]),
        }
    )
    return 0


def _cmd_score(args: argparse.Namespace) -> int:
    split = _load_split(args.split)
    raw_resps, raw_snaps = load_responses_from_paths(_parse_csv_arg(args.runs))
    responses = [ArmResponse.model_validate(r) for r in raw_resps]
    snapshots = [SystemSnapshot.model_validate(s) for s in raw_snaps]

    judgements = (
        json.loads(Path(args.judgements).read_text(encoding="utf-8")) if args.judgements else None
    )
    blind_key = (
        json.loads(Path(args.blind_key).read_text(encoding="utf-8")) if args.blind_key else None
    )

    summary = summarize_benchmark(
        split,
        responses,
        snapshots=snapshots,
        judgements_payload=judgements,
        blind_key=blind_key,
        benchmark_id=args.benchmark_id,
    )
    atomic_write_json(Path(args.output), summary.model_dump(mode="json"))
    _emit(
        {
            "ok": True,
            "output": str(args.output),
            "benchmark_id": summary.benchmark_id,
            "arms": [a.arm_id for a in summary.arms],
            "track_verdicts": [
                {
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
    )
    atomic_write_json(Path(args.output), summary.model_dump(mode="json"))
    tc = summary.track_comparisons[0] if summary.track_comparisons else None
    _emit(
        {
            "ok": True,
            "output": str(args.output),
            "r7_verdict": tc.r7_verdict.value if tc else None,
            "r7_summary": tc.r7_summary if tc else "",
            "n_paired": tc.n_paired if tc else 0,
        }
    )
    return 0


def _cmd_report(args: argparse.Namespace) -> int:
    summary = BenchmarkSummary.model_validate_json(Path(args.summary).read_text(encoding="utf-8"))
    split = _load_split(args.split) if args.split else None
    responses: list[ArmResponse] = []
    if args.runs:
        raw_resps, _ = load_responses_from_paths(_parse_csv_arg(args.runs))
        responses = [ArmResponse.model_validate(r) for r in raw_resps]
    written = write_benchmark_bundle(
        summary,
        output_dir=args.output_dir,
        split=split,
        responses=responses,
    )
    _emit({"ok": True, **written})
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

    ds_samp = ds_sub.add_parser("sample", help="Create a frozen stratified final_qa split.")
    ds_samp.add_argument("--input", required=True)
    ds_samp.add_argument(
        "--preset", default="smoke", choices=["smoke", "standard", "full", "custom"]
    )
    ds_samp.add_argument("--n", type=int, default=None)
    ds_samp.add_argument("--seed", type=int, default=42)
    ds_samp.add_argument("--domains", default=None, help="Comma-separated EO domain filter.")
    ds_samp.add_argument(
        "--collections", default=None, help="Comma-separated source_collection filter."
    )
    ds_samp.add_argument("--ids", default=None, help="Comma-separated explicit question IDs.")
    ds_samp.add_argument("--year-min", type=int, default=None)
    ds_samp.add_argument("--year-max", type=int, default=None)
    ds_samp.add_argument("--output", required=True)
    ds_samp.set_defaults(func=_cmd_dataset_sample)

    ds_cust = ds_sub.add_parser("import-custom", help="Import user-supplied custom EO questions.")
    ds_cust.add_argument("--input", default=None, help="Optional JSON/YAML/CSV/text file.")
    ds_cust.add_argument(
        "--question", action="append", default=[], help="Inline question (repeatable)."
    )
    ds_cust.add_argument("--domain", default="custom")
    ds_cust.add_argument("--seed", type=int, default=42)
    ds_cust.add_argument("--output", required=True)
    ds_cust.set_defaults(func=_cmd_dataset_import_custom)

    ds_idx = ds_sub.add_parser(
        "check-index", help="Tag in_eve_index via zero-token POST /retrieve."
    )
    ds_idx.add_argument("--split", required=True)
    ds_idx.add_argument("--collections", default=None)
    ds_idx.add_argument("--k", type=int, default=5)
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
    re_p.add_argument("--notes", default="")
    re_p.set_defaults(func=_cmd_run_eve)

    # export-tasks
    et_p = sub.add_parser("export-tasks", help="Export per-question prompts for external skills.")
    et_p.add_argument("--split", required=True)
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
    jp_p.set_defaults(func=_cmd_judge_prepare)

    # score
    sc_p = sub.add_parser("score", help="Compute R1-R7 scorecard across all runs and tracks.")
    sc_p.add_argument("--split", required=True)
    sc_p.add_argument("--runs", required=True, help="Comma-separated run dirs or JSONL files.")
    sc_p.add_argument("--judgements", default=None)
    sc_p.add_argument("--blind-key", default=None)
    sc_p.add_argument("--benchmark-id", default=None)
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
    cp_p.add_argument("--output", required=True)
    cp_p.set_defaults(func=_cmd_compare)

    # report
    rp_p = sub.add_parser(
        "report", help="Render benchmark_report.html, index.html, CSV & Markdown/LaTeX."
    )
    rp_p.add_argument("--summary", required=True)
    rp_p.add_argument("--split", default=None)
    rp_p.add_argument("--runs", default=None)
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
