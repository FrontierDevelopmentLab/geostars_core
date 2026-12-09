"""Containerized CLI (`valreport`) managing live GeoSTARS HTML validation reports."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from geostars_core.validation import (
    VALIDATION_STEP_ORDER,
    ComponentResult,
)
from geostars_validation.renderer import write_validation_html
from geostars_validation.state import (
    LiveValidationState,
    atomic_write_text,
    load_question_record,
)


def _read_optional_file(path: Path | None) -> str | None:
    if path is None:
        return None
    return path.read_text(encoding="utf-8")


def _default_report_path(state_path: Path) -> Path:
    return state_path.parent / "validation_report.html"


def _default_result_path(state_path: Path) -> Path:
    return state_path.parent / "validation_result.json"


def _emit_json(payload: dict[str, Any]) -> int:
    print(json.dumps(payload, indent=2))
    return 0


def _handle_init(args: argparse.Namespace) -> int:
    out_dir: Path = args.output_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    record_data: dict[str, Any] = {}
    if args.record_file is not None:
        record_data = load_question_record(args.record_file)

    question_id = args.question_id or record_data.get("question_id") or "q001"
    question = (
        args.question
        or _read_optional_file(args.question_file)
        or record_data.get("question")
        or ""
    )
    if not str(question).strip():
        raise ValueError(
            "A question must be provided via --question, --question-file, or --record-file."
        )

    graph_raw = _read_optional_file(args.graph_file) or record_data.get("graph_raw")
    code = _read_optional_file(args.code_file) or record_data.get("code")
    answer_text = _read_optional_file(args.answer_file) or record_data.get("answer_text")

    ground_truth: dict[str, Any] | None = record_data.get("ground_truth")
    if args.ground_truth_file is not None:
        loaded_gt = json.loads(args.ground_truth_file.read_text(encoding="utf-8"))
        if not isinstance(loaded_gt, dict):
            raise ValueError("--ground-truth-file must contain a JSON object.")
        ground_truth = loaded_gt

    state = LiveValidationState.create_initial(
        question_id=str(question_id),
        question=str(question),
        graph_raw=graph_raw,
        code=code,
        answer_text=answer_text,
        ground_truth=ground_truth,
        refresh_seconds=int(args.refresh_seconds),
    )

    state_path = out_dir / "validation_state.json"
    report_path = out_dir / "validation_report.html"
    state.save(state_path)
    write_validation_html(state, report_path)

    return _emit_json(
        {
            "ok": True,
            "action": "init",
            "question_id": state.question_id,
            "run_status": state.run_status,
            "state_file": str(state_path),
            "report_html": str(report_path),
            "report_url": report_path.as_uri(),
            "steps": list(VALIDATION_STEP_ORDER),
        }
    )


def _handle_start_step(args: argparse.Namespace) -> int:
    state_path: Path = args.state.resolve()
    state = LiveValidationState.load(state_path)
    st = state.start_step(args.step, note=args.note or "")
    report_path = args.output.resolve() if args.output else _default_report_path(state_path)
    state.save(state_path)
    write_validation_html(state, report_path)
    return _emit_json(
        {
            "ok": True,
            "action": "start-step",
            "step": st.step,
            "run_state": st.run_state,
            "started_at": st.started_at,
            "report_html": str(report_path),
        }
    )


def _handle_finish_step(args: argparse.Namespace) -> int:
    state_path: Path = args.state.resolve()
    state = LiveValidationState.load(state_path)

    raw_payload: str
    if args.result_json is not None:
        raw_payload = args.result_json
    elif args.result_file is not None:
        if str(args.result_file) == "-":
            raw_payload = sys.stdin.read()
        else:
            raw_payload = args.result_file.read_text(encoding="utf-8")
    else:
        raise ValueError("Provide either --result-file or --result-json.")

    parsed = json.loads(raw_payload)
    if not isinstance(parsed, dict):
        raise ValueError("ComponentResult payload must be a JSON object.")

    # Normalize finding objects from either to_component_dict() or model_dump()
    parsed = dict(parsed)
    parsed.setdefault("component", args.step)
    normalized_findings = []
    for item in parsed.get("findings", []):
        if isinstance(item, dict):
            f_copy = dict(item)
            f_copy.setdefault("component", parsed["component"])
            normalized_findings.append(f_copy)
    parsed["findings"] = normalized_findings
    result = ComponentResult.model_validate(parsed)

    corrected_graph = _read_optional_file(args.corrected_graph_file)
    st = state.finish_step(
        args.step,
        result,
        corrected_graph=corrected_graph,
        note=args.note or "",
    )
    report_path = args.output.resolve() if args.output else _default_report_path(state_path)
    state.save(state_path)
    write_validation_html(state, report_path)

    return _emit_json(
        {
            "ok": True,
            "action": "finish-step",
            "step": st.step,
            "status": st.status.value if st.status else None,
            "findings_count": len(result.findings),
            "duration_seconds": st.duration_seconds,
            "report_html": str(report_path),
        }
    )


def _handle_skip_step(args: argparse.Namespace) -> int:
    state_path: Path = args.state.resolve()
    state = LiveValidationState.load(state_path)
    st = state.skip_step(args.step, reason=args.reason or "")
    report_path = args.output.resolve() if args.output else _default_report_path(state_path)
    state.save(state_path)
    write_validation_html(state, report_path)
    return _emit_json(
        {
            "ok": True,
            "action": "skip-step",
            "step": st.step,
            "status": "skip",
            "reason": args.reason or "",
            "report_html": str(report_path),
        }
    )


def _handle_record_correction(args: argparse.Namespace) -> int:
    state_path: Path = args.state.resolve()
    state = LiveValidationState.load(state_path)
    corrected_graph = _read_optional_file(args.corrected_graph_file)
    event = state.record_correction(
        step=args.step,
        round_number=int(args.round_number),
        issues=args.issues or "",
        outcome=args.outcome,
        corrected_graph=corrected_graph,
    )
    report_path = args.output.resolve() if args.output else _default_report_path(state_path)
    state.save(state_path)
    write_validation_html(state, report_path)
    return _emit_json(
        {
            "ok": True,
            "action": "record-correction",
            "event": event.model_dump(),
            "report_html": str(report_path),
        }
    )


def _handle_finalize(args: argparse.Namespace) -> int:
    state_path: Path = args.state.resolve()
    state = LiveValidationState.load(state_path)
    pipeline_result = state.finalize(summary=args.summary or "")

    report_path = args.output.resolve() if args.output else _default_report_path(state_path)
    result_path = (
        args.result_output.resolve() if args.result_output else _default_result_path(state_path)
    )

    state.save(state_path)
    atomic_write_text(
        result_path,
        json.dumps(pipeline_result.to_pipeline_dict(), indent=2) + "\n",
    )
    write_validation_html(state, report_path)

    return _emit_json(
        {
            "ok": True,
            "action": "finalize",
            "question_id": state.question_id,
            "overall_status": pipeline_result.overall_status.value,
            "summary": pipeline_result.build_summary(),
            "result_json": str(result_path),
            "report_html": str(report_path),
            "report_url": report_path.as_uri(),
        }
    )


def _handle_render(args: argparse.Namespace) -> int:
    state_path: Path = args.state.resolve()
    state = LiveValidationState.load(state_path)
    report_path = args.output.resolve() if args.output else _default_report_path(state_path)
    write_validation_html(state, report_path)
    return _emit_json(
        {
            "ok": True,
            "action": "render",
            "report_html": str(report_path),
            "report_url": report_path.as_uri(),
        }
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="valreport",
        description=(
            "Manage live-updating HTML progress reports for the 7-step GeoSTARS validation."
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Initialize validation state and live HTML report.")
    p_init.add_argument("--output-dir", type=Path, required=True)
    p_init.add_argument("--question-id", default=None)
    p_init.add_argument("--question", default=None)
    p_init.add_argument("--question-file", type=Path, default=None)
    p_init.add_argument("--graph-file", type=Path, default=None)
    p_init.add_argument("--code-file", type=Path, default=None)
    p_init.add_argument("--answer-file", type=Path, default=None)
    p_init.add_argument("--ground-truth-file", type=Path, default=None)
    p_init.add_argument("--record-file", type=Path, default=None)
    p_init.add_argument("--refresh-seconds", type=int, default=3)
    p_init.set_defaults(handler=_handle_init)

    p_start = sub.add_parser("start-step", help="Mark a validation step running and refresh HTML.")
    p_start.add_argument("--state", type=Path, required=True)
    p_start.add_argument("--step", choices=list(VALIDATION_STEP_ORDER), required=True)
    p_start.add_argument("--note", default="")
    p_start.add_argument("--output", type=Path, default=None)
    p_start.set_defaults(handler=_handle_start_step)

    p_fin = sub.add_parser("finish-step", help="Record ComponentResult JSON and refresh HTML.")
    p_fin.add_argument("--state", type=Path, required=True)
    p_fin.add_argument("--step", choices=list(VALIDATION_STEP_ORDER), required=True)
    p_fin.add_argument("--result-file", type=Path, default=None)
    p_fin.add_argument("--result-json", default=None)
    p_fin.add_argument("--corrected-graph-file", type=Path, default=None)
    p_fin.add_argument("--note", default="")
    p_fin.add_argument("--output", type=Path, default=None)
    p_fin.set_defaults(handler=_handle_finish_step)

    p_skip = sub.add_parser("skip-step", help="Record a skipped step with reason and refresh HTML.")
    p_skip.add_argument("--state", type=Path, required=True)
    p_skip.add_argument("--step", choices=list(VALIDATION_STEP_ORDER), required=True)
    p_skip.add_argument("--reason", default="")
    p_skip.add_argument("--output", type=Path, default=None)
    p_skip.set_defaults(handler=_handle_skip_step)

    p_corr = sub.add_parser("record-correction", help="Record a DAG repair round in timeline.")
    p_corr.add_argument("--state", type=Path, required=True)
    p_corr.add_argument("--step", choices=list(VALIDATION_STEP_ORDER), default="integrity")
    p_corr.add_argument("--round", dest="round_number", type=int, required=True)
    p_corr.add_argument("--issues", default="")
    p_corr.add_argument("--outcome", required=True)
    p_corr.add_argument("--corrected-graph-file", type=Path, default=None)
    p_corr.add_argument("--output", type=Path, default=None)
    p_corr.set_defaults(handler=_handle_record_correction)

    p_final = sub.add_parser("finalize", help="Finalize run, write JSON result, stop auto-refresh.")
    p_final.add_argument("--state", type=Path, required=True)
    p_final.add_argument("--summary", default="")
    p_final.add_argument("--output", type=Path, default=None)
    p_final.add_argument("--result-output", type=Path, default=None)
    p_final.set_defaults(handler=_handle_finalize)

    p_render = sub.add_parser("render", help="Re-render HTML report from an existing state JSON.")
    p_render.add_argument("--state", type=Path, required=True)
    p_render.add_argument("--output", type=Path, default=None)
    p_render.set_defaults(handler=_handle_render)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    try:
        handler = args.handler
        return int(handler(args))
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, indent=2), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
