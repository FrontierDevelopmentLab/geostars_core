"""Containerized CLI (`valreport`) managing live GeoSTARS HTML validation reports."""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from geostars_core.validation import (
    ALL_VALIDATION_STEPS,
    ComponentResult,
    ValidationMode,
)
from geostars_validation.index_renderer import scan_output_directory, write_index_html
from geostars_validation.question_models import load_question_brief, load_sensitivity_sweep
from geostars_validation.question_renderer import write_question_report_html
from geostars_validation.renderer import write_validation_html
from geostars_validation.state import (
    LiveValidationState,
    atomic_write_text,
    ensure_host_writable_dir,
    load_question_record,
)

_VALIDATION_SUBDIR_NAMES: frozenset[str] = frozenset(
    {"validation_out", "validation", "val_out", "validation_results"}
)


def _read_optional_file(path: Path | None) -> str | None:
    if path is None:
        return None
    return path.read_text(encoding="utf-8")


def _default_report_path(state_path: Path) -> Path:
    return state_path.parent / "validation_report.html"


def _default_question_report_path(state_path: Path) -> Path:
    return state_path.parent / "question_report.html"


def _default_result_path(state_path: Path) -> Path:
    return state_path.parent / "validation_result.json"


def _resolve_initial_index_root(out_dir: Path, explicit_index_root: Path | None) -> Path:
    """Resolve top-level question folder for ``index.html``.

    When ``--index-root`` is omitted and ``--output-dir`` is a conventional validation
    subfolder (such as ``validation_out``), promote ``index_root`` to its parent folder
    (unless that parent is the filesystem root ``/``).
    """
    if explicit_index_root is not None:
        return explicit_index_root.resolve()
    resolved = out_dir.resolve()
    parent = resolved.parent
    if (
        resolved.name.lower() in _VALIDATION_SUBDIR_NAMES
        and parent != resolved
        and parent != Path("/")
    ):
        return parent
    return resolved


def _state_index_target(
    state: LiveValidationState,
    state_path: Path,
    *,
    explicit_root: Path | None = None,
    explicit_output: Path | None = None,
) -> tuple[Path, Path]:
    index_root = (
        explicit_root.resolve()
        if explicit_root is not None
        else state.resolve_index_root(state_path)
    )
    index_path = (
        explicit_output.resolve() if explicit_output is not None else (index_root / "index.html")
    )
    return index_root, index_path


def _find_state_in_tree(root_dir: Path) -> Path | None:
    direct = root_dir / "validation_state.json"
    if direct.is_file():
        return direct
    for subdir in ("validation_out", "validation", "val_out", "validation_results"):
        candidate = root_dir / subdir / "validation_state.json"
        if candidate.is_file():
            return candidate
    return None


def _relative_href(from_html: Path, to_target: Path) -> str:
    return Path(os.path.relpath(to_target.resolve(), start=from_html.resolve().parent)).as_posix()


def _emit_json(payload: dict[str, Any]) -> int:
    print(json.dumps(payload, indent=2))
    return 0


def _handle_init(args: argparse.Namespace) -> int:
    out_dir: Path = args.output_dir.resolve()
    ensure_host_writable_dir(out_dir)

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

    tool_trace: list[dict[str, Any]] | None = None
    if args.tool_trace_file is not None:
        raw_trace = json.loads(args.tool_trace_file.read_text(encoding="utf-8"))
        if isinstance(raw_trace, dict):
            raw_list = (
                raw_trace.get("tool_calls") or raw_trace.get("events") or raw_trace.get("trace")
            )
            if isinstance(raw_list, list):
                tool_trace = [item for item in raw_list if isinstance(item, dict)]
            else:
                tool_trace = [raw_trace]
        elif isinstance(raw_trace, list):
            tool_trace = [item for item in raw_trace if isinstance(item, dict)]
        else:
            raise ValueError("--tool-trace-file must contain a JSON array or object.")

    sources_input: list[dict[str, Any]] | None = None
    if args.sources_file is not None:
        raw_sources = json.loads(args.sources_file.read_text(encoding="utf-8"))
        if isinstance(raw_sources, dict) and isinstance(raw_sources.get("sources"), list):
            sources_input = [item for item in raw_sources["sources"] if isinstance(item, dict)]
        elif isinstance(raw_sources, list):
            sources_input = [item for item in raw_sources if isinstance(item, dict)]
        else:
            raise ValueError("--sources-file must contain a JSON list or {'sources': [...]}.")

    state = LiveValidationState.create_initial(
        question_id=str(question_id),
        question=str(question),
        mode=str(args.mode),
        include_oracle=bool(args.include_oracle),
        graph_raw=graph_raw,
        code=code,
        answer_text=answer_text,
        ground_truth=ground_truth,
        tool_trace=tool_trace,
        sources_input=sources_input,
        refresh_seconds=int(args.refresh_seconds),
    )

    state_path = out_dir / "validation_state.json"
    report_path = out_dir / "validation_report.html"
    index_root = _resolve_initial_index_root(out_dir, args.index_root)
    index_path = index_root / "index.html"
    state.index_root_rel = Path(os.path.relpath(index_root, start=out_dir)).as_posix()
    state.index_href = _relative_href(report_path, index_path)
    state.save(state_path)
    write_validation_html(state, report_path)
    write_index_html(index_root, index_path, state=state, state_dir=out_dir)

    return _emit_json(
        {
            "ok": True,
            "action": "init",
            "question_id": state.question_id,
            "mode": state.mode.value,
            "mode_reason": state.mode_reason,
            "include_oracle": state.include_oracle,
            "run_status": state.run_status,
            "state_file": str(state_path),
            "report_html": str(report_path),
            "report_url": report_path.as_uri(),
            "index_root": str(index_root),
            "index_html": str(index_path),
            "index_url": index_path.as_uri(),
            "steps": list(state.step_order),
        }
    )


def _handle_start_step(args: argparse.Namespace) -> int:
    state_path: Path = args.state.resolve()
    state = LiveValidationState.load(state_path)
    st = state.start_step(args.step, note=args.note or "")
    report_path = args.output.resolve() if args.output else _default_report_path(state_path)
    index_root, index_path = _state_index_target(state, state_path)
    state.index_href = _relative_href(report_path, index_path)
    state.save(state_path)
    write_validation_html(state, report_path)
    write_index_html(index_root, index_path, state=state, state_dir=state_path.parent)
    return _emit_json(
        {
            "ok": True,
            "action": "start-step",
            "step": st.step,
            "run_state": st.run_state,
            "started_at": st.started_at,
            "report_html": str(report_path),
            "index_html": str(index_path),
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
    index_root, index_path = _state_index_target(state, state_path)
    state.index_href = _relative_href(report_path, index_path)
    state.save(state_path)
    write_validation_html(state, report_path)
    write_index_html(index_root, index_path, state=state, state_dir=state_path.parent)

    return _emit_json(
        {
            "ok": True,
            "action": "finish-step",
            "step": st.step,
            "status": st.status.value if st.status else None,
            "findings_count": len(result.findings),
            "duration_seconds": st.duration_seconds,
            "report_html": str(report_path),
            "index_html": str(index_path),
        }
    )


def _handle_skip_step(args: argparse.Namespace) -> int:
    state_path: Path = args.state.resolve()
    state = LiveValidationState.load(state_path)
    st = state.skip_step(args.step, reason=args.reason or "")
    report_path = args.output.resolve() if args.output else _default_report_path(state_path)
    index_root, index_path = _state_index_target(state, state_path)
    state.index_href = _relative_href(report_path, index_path)
    state.save(state_path)
    write_validation_html(state, report_path)
    write_index_html(index_root, index_path, state=state, state_dir=state_path.parent)
    return _emit_json(
        {
            "ok": True,
            "action": "skip-step",
            "step": st.step,
            "status": "skip",
            "reason": args.reason or "",
            "report_html": str(report_path),
            "index_html": str(index_path),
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
    index_root, index_path = _state_index_target(state, state_path)
    state.index_href = _relative_href(report_path, index_path)
    state.save(state_path)
    write_validation_html(state, report_path)
    write_index_html(index_root, index_path, state=state, state_dir=state_path.parent)
    return _emit_json(
        {
            "ok": True,
            "action": "record-correction",
            "event": event.model_dump(),
            "report_html": str(report_path),
            "index_html": str(index_path),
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
    index_root: Path | None = None
    index_path: Path | None = None
    if not args.no_index:
        if args.index_root is not None:
            resolved_root = args.index_root.resolve()
            state.index_root_rel = Path(
                os.path.relpath(resolved_root, start=state_path.parent)
            ).as_posix()
        index_root, index_path = _state_index_target(
            state,
            state_path,
            explicit_root=args.index_root,
            explicit_output=args.index_output,
        )
        state.index_href = _relative_href(report_path, index_path)
    else:
        state.index_href = None

    brief = load_question_brief(args.narrative_file) if args.narrative_file else None
    question_report_path: Path | None = None
    if not args.no_question_report:
        question_report_path = (
            args.question_report.resolve()
            if args.question_report
            else _default_question_report_path(state_path)
        )
        sweep = (
            load_sensitivity_sweep(args.sensitivity_sweep_file)
            if args.sensitivity_sweep_file
            else None
        )
        state.question_report_href = _relative_href(report_path, question_report_path)
        q_index_href = (
            _relative_href(question_report_path, index_path) if index_path is not None else None
        )
        write_question_report_html(
            state,
            question_report_path,
            brief=brief,
            sensitivity_sweep=sweep,
            validation_report_href=_relative_href(question_report_path, report_path),
            index_href=q_index_href,
        )

    state.save(state_path)
    atomic_write_text(
        result_path,
        json.dumps(pipeline_result.to_pipeline_dict(), indent=2) + "\n",
    )
    write_validation_html(state, report_path)

    # Generate index.html last at the top-level question folder so all assets are indexed.
    if index_path is not None and index_root is not None:
        write_index_html(
            index_root,
            index_path,
            state=state,
            brief=brief,
            state_dir=state_path.parent,
        )

    payload: dict[str, Any] = {
        "ok": True,
        "action": "finalize",
        "question_id": state.question_id,
        "overall_status": pipeline_result.overall_status.value,
        "summary": pipeline_result.build_summary(),
        "result_json": str(result_path),
        "report_html": str(report_path),
        "report_url": report_path.as_uri(),
    }
    if question_report_path is not None:
        payload["question_report_html"] = str(question_report_path)
        payload["question_report_url"] = question_report_path.as_uri()
    if index_path is not None and index_root is not None:
        payload["index_root"] = str(index_root)
        payload["index_html"] = str(index_path)
        payload["index_url"] = index_path.as_uri()
    return _emit_json(payload)


def _handle_build_question_report(args: argparse.Namespace) -> int:
    state_path: Path = args.state.resolve()
    state = LiveValidationState.load(state_path)
    report_path = (
        args.validation_report.resolve()
        if args.validation_report
        else _default_report_path(state_path)
    )
    question_report_path = (
        args.output.resolve() if args.output else _default_question_report_path(state_path)
    )
    index_root, index_path = _state_index_target(state, state_path)
    brief = load_question_brief(args.narrative_file) if args.narrative_file else None
    sweep = (
        load_sensitivity_sweep(args.sensitivity_sweep_file)
        if args.sensitivity_sweep_file
        else None
    )

    state.question_report_href = _relative_href(report_path, question_report_path)
    state.index_href = _relative_href(report_path, index_path)
    write_question_report_html(
        state,
        question_report_path,
        brief=brief,
        sensitivity_sweep=sweep,
        validation_report_href=_relative_href(question_report_path, report_path),
        index_href=_relative_href(question_report_path, index_path),
    )
    state.save(state_path)
    write_validation_html(state, report_path)
    write_index_html(
        index_root,
        index_path,
        state=state,
        brief=brief,
        state_dir=state_path.parent,
    )

    return _emit_json(
        {
            "ok": True,
            "action": "build-question-report",
            "question_id": state.question_id,
            "question_report_html": str(question_report_path),
            "question_report_url": question_report_path.as_uri(),
            "report_html": str(report_path),
            "index_root": str(index_root),
            "index_html": str(index_path),
            "index_url": index_path.as_uri(),
        }
    )


def _handle_build_index(args: argparse.Namespace) -> int:
    state_path: Path | None = args.state.resolve() if args.state else None
    state: LiveValidationState | None = (
        LiveValidationState.load(state_path) if state_path and state_path.is_file() else None
    )

    if args.output_dir is not None:
        out_dir = args.output_dir.resolve()
        if state_path is None:
            found = _find_state_in_tree(out_dir)
            if found is not None:
                state_path = found
                state = LiveValidationState.load(state_path)
    elif state is not None and state_path is not None:
        out_dir = state.resolve_index_root(state_path)
    else:
        raise ValueError("Provide either --output-dir or --state.")

    brief = load_question_brief(args.narrative_file) if args.narrative_file else None
    index_path = args.output.resolve() if args.output else (out_dir / "index.html")
    state_dir = state_path.parent if state_path is not None else None

    write_index_html(
        out_dir,
        index_path,
        state=state,
        brief=brief,
        state_dir=state_dir,
        title=args.title,
    )
    assets = scan_output_directory(
        out_dir,
        index_path=index_path,
        state=state,
        brief=brief,
        state_dir=state_dir,
    )

    return _emit_json(
        {
            "ok": True,
            "action": "build-index",
            "output_dir": str(out_dir),
            "index_html": str(index_path),
            "index_url": index_path.as_uri(),
            "asset_count": len(assets),
        }
    )


def _handle_render(args: argparse.Namespace) -> int:
    state_path: Path = args.state.resolve()
    state = LiveValidationState.load(state_path)
    report_path = args.output.resolve() if args.output else _default_report_path(state_path)
    index_root, index_path = _state_index_target(state, state_path)
    state.index_href = _relative_href(report_path, index_path)
    write_validation_html(state, report_path)
    write_index_html(index_root, index_path, state=state, state_dir=state_path.parent)
    return _emit_json(
        {
            "ok": True,
            "action": "render",
            "report_html": str(report_path),
            "report_url": report_path.as_uri(),
            "index_root": str(index_root),
            "index_html": str(index_path),
            "index_url": index_path.as_uri(),
        }
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="valreport",
        description=(
            "Manage live-updating HTML progress reports for the 8-step GeoSTARS validation."
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Initialize validation state and live HTML report.")
    p_init.add_argument("--output-dir", type=Path, required=True)
    p_init.add_argument("--index-root", type=Path, default=None)
    p_init.add_argument("--question-id", default=None)
    p_init.add_argument("--question", default=None)
    p_init.add_argument("--question-file", type=Path, default=None)
    p_init.add_argument(
        "--mode",
        choices=[*(m.value for m in ValidationMode), "auto"],
        default=ValidationMode.GEE_PIPELINE.value,
        help="Validation workflow profile (default: gee_pipeline; 'auto' infers from inputs).",
    )
    p_init.add_argument(
        "--include-oracle",
        action="store_true",
        help="Add optional independent GEE oracle cross-check step on non-code modes.",
    )
    p_init.add_argument("--graph-file", type=Path, default=None)
    p_init.add_argument("--code-file", type=Path, default=None)
    p_init.add_argument("--answer-file", type=Path, default=None)
    p_init.add_argument("--ground-truth-file", type=Path, default=None)
    p_init.add_argument("--tool-trace-file", type=Path, default=None)
    p_init.add_argument("--sources-file", type=Path, default=None)
    p_init.add_argument("--record-file", type=Path, default=None)
    p_init.add_argument("--refresh-seconds", type=int, default=3)
    p_init.set_defaults(handler=_handle_init)

    p_start = sub.add_parser("start-step", help="Mark a validation step running and refresh HTML.")
    p_start.add_argument("--state", type=Path, required=True)
    p_start.add_argument("--step", choices=list(ALL_VALIDATION_STEPS), required=True)
    p_start.add_argument("--note", default="")
    p_start.add_argument("--output", type=Path, default=None)
    p_start.set_defaults(handler=_handle_start_step)

    p_fin = sub.add_parser("finish-step", help="Record ComponentResult JSON and refresh HTML.")
    p_fin.add_argument("--state", type=Path, required=True)
    p_fin.add_argument("--step", choices=list(ALL_VALIDATION_STEPS), required=True)
    p_fin.add_argument("--result-file", type=Path, default=None)
    p_fin.add_argument("--result-json", default=None)
    p_fin.add_argument("--corrected-graph-file", type=Path, default=None)
    p_fin.add_argument("--note", default="")
    p_fin.add_argument("--output", type=Path, default=None)
    p_fin.set_defaults(handler=_handle_finish_step)

    p_skip = sub.add_parser("skip-step", help="Record a skipped step with reason and refresh HTML.")
    p_skip.add_argument("--state", type=Path, required=True)
    p_skip.add_argument("--step", choices=list(ALL_VALIDATION_STEPS), required=True)
    p_skip.add_argument("--reason", default="")
    p_skip.add_argument("--output", type=Path, default=None)
    p_skip.set_defaults(handler=_handle_skip_step)

    p_corr = sub.add_parser("record-correction", help="Record a DAG repair round in timeline.")
    p_corr.add_argument("--state", type=Path, required=True)
    p_corr.add_argument("--step", choices=list(ALL_VALIDATION_STEPS), default="integrity")
    p_corr.add_argument("--round", dest="round_number", type=int, required=True)
    p_corr.add_argument("--issues", default="")
    p_corr.add_argument("--outcome", required=True)
    p_corr.add_argument("--corrected-graph-file", type=Path, default=None)
    p_corr.add_argument("--output", type=Path, default=None)
    p_corr.set_defaults(handler=_handle_record_correction)

    p_final = sub.add_parser(
        "finalize",
        help="Finalize run, write JSON result, stop refresh, build question report & index.html.",
    )
    p_final.add_argument("--state", type=Path, required=True)
    p_final.add_argument("--summary", default="")
    p_final.add_argument("--output", type=Path, default=None)
    p_final.add_argument("--result-output", type=Path, default=None)
    p_final.add_argument("--narrative-file", type=Path, default=None)
    p_final.add_argument("--sensitivity-sweep-file", type=Path, default=None)
    p_final.add_argument("--question-report", type=Path, default=None)
    p_final.add_argument("--no-question-report", action="store_true")
    p_final.add_argument("--index-root", type=Path, default=None)
    p_final.add_argument("--index-output", type=Path, default=None)
    p_final.add_argument("--no-index", action="store_true")
    p_final.set_defaults(handler=_handle_finalize)

    p_qrep = sub.add_parser(
        "build-question-report",
        help="Build or regenerate the editorial question-specific HTML scientific report.",
    )
    p_qrep.add_argument("--state", type=Path, required=True)
    p_qrep.add_argument("--narrative-file", type=Path, default=None)
    p_qrep.add_argument("--sensitivity-sweep-file", type=Path, default=None)
    p_qrep.add_argument("--output", type=Path, default=None)
    p_qrep.add_argument("--validation-report", type=Path, default=None)
    p_qrep.set_defaults(handler=_handle_build_question_report)

    p_idx = sub.add_parser(
        "build-index",
        help="Scan output directory and build/refresh structured editorial index.html.",
    )
    p_idx.add_argument("--output-dir", type=Path, default=None)
    p_idx.add_argument("--state", type=Path, default=None)
    p_idx.add_argument("--narrative-file", type=Path, default=None)
    p_idx.add_argument("--output", type=Path, default=None)
    p_idx.add_argument("--title", default=None)
    p_idx.set_defaults(handler=_handle_build_index)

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
