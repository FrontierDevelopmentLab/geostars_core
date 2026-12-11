"""Containerized CLI (``litreview``) for Step 8 literature & web review validation."""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from geostars_core.core.logging import configure_stderr_logging
from geostars_litwebreview.evaluator import (
    evaluate_litwebreview,
    prepare_review_context,
    render_litwebreview_markdown,
)
from geostars_litwebreview.models import LitWebReviewInput
from geostars_litwebreview.search_clients import search_scholarly_sources


def _find_non_root_owner(start: Path) -> tuple[int, int] | None:
    current = start.resolve()
    while True:
        with contextlib.suppress(OSError):
            st = current.stat()
            if st.st_uid != 0 or st.st_gid != 0:
                return st.st_uid, st.st_gid
        if current.parent == current:
            return None
        current = current.parent


def _atomic_write_text(path: Path, content: str) -> None:
    resolved_dir = path.resolve().parent
    missing: list[Path] = []
    probe = resolved_dir
    while not probe.exists() and probe.parent != probe:
        missing.append(probe)
        probe = probe.parent
    resolved_dir.mkdir(parents=True, exist_ok=True)

    is_root = hasattr(os, "geteuid") and os.geteuid() == 0
    owner = _find_non_root_owner(probe) if is_root else None
    if owner is not None:
        for created in reversed(missing):
            with contextlib.suppress(OSError):
                os.chown(created, owner[0], owner[1])

    fd, tmp_name = tempfile.mkstemp(dir=resolved_dir, prefix=".litreview_", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
        os.chmod(tmp_name, 0o644)
        if owner is not None:
            with contextlib.suppress(OSError):
                os.chown(tmp_name, owner[0], owner[1])
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def _load_optional_json(path: Path | None) -> dict[str, Any] | None:
    if path is None:
        return None
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"Expected JSON object in '{path}'.")
    return raw


def _read_optional_text(path: Path | None) -> str | None:
    if path is None:
        return None
    return path.read_text(encoding="utf-8")


def _emit_json(payload: dict[str, Any]) -> int:
    print(json.dumps(payload, indent=2))
    return 0


def _handle_prepare(args: argparse.Namespace) -> int:
    prior_state = _load_optional_json(args.state) or _load_optional_json(args.validation_result)
    question = (
        args.question
        or _read_optional_text(args.question_file)
        or (str(prior_state.get("question") or "") if prior_state else "")
    )
    if not question.strip():
        raise ValueError(
            "Provide a question via --question, --question-file, --state, or --validation-result."
        )
    question_id = (
        args.question_id
        or (str(prior_state.get("question_id") or "") if prior_state else "")
        or "q001"
    )
    answer_text = _read_optional_text(args.answer_file) or (
        str(prior_state.get("answer_text") or "") if prior_state else None
    )
    graph_raw = _read_optional_text(args.graph_file) or (
        str(prior_state.get("final_graph") or prior_state.get("original_graph") or "")
        if prior_state
        else None
    )

    context = prepare_review_context(
        question=question,
        question_id=question_id,
        answer_text=answer_text,
        graph_raw=graph_raw,
        prior_state=prior_state,
        include_eve=bool(args.include_eve),
    )
    if args.output is not None:
        _atomic_write_text(args.output, json.dumps(context, indent=2) + "\n")
        context["output_file"] = str(args.output.resolve())
    return _emit_json(context)


def _handle_search(args: argparse.Namespace) -> int:
    backends = [b.strip() for b in args.sources.split(",") if b.strip()]
    result = search_scholarly_sources(
        args.query,
        backends=backends,
        max_results=int(args.max_results),
        from_year=args.from_year,
        timeout=int(args.timeout),
    )
    if args.output is not None:
        _atomic_write_text(args.output, json.dumps(result, indent=2) + "\n")
        result["output_file"] = str(args.output.resolve())
    return _emit_json(result)


def _handle_evaluate(args: argparse.Namespace) -> int:
    if args.evidence_file is not None:
        if str(args.evidence_file) == "-":
            raw_evidence = sys.stdin.read()
        else:
            raw_evidence = args.evidence_file.read_text(encoding="utf-8")
        review = LitWebReviewInput.model_validate_json(raw_evidence)
    elif args.unavailable_reason:
        review = LitWebReviewInput(unavailable_reason=args.unavailable_reason)
    else:
        raise ValueError("Provide --evidence-file (or --unavailable-reason to skip cleanly).")

    prior_state = _load_optional_json(args.state) or _load_optional_json(args.validation_result)
    result = evaluate_litwebreview(
        review,
        prior_state=prior_state,
        tolerance=float(args.tolerance),
    )
    payload = result.to_component_dict()

    if args.output is not None:
        _atomic_write_text(args.output, json.dumps(payload, indent=2) + "\n")
    if args.markdown_output is not None:
        q_text = review.question or (str(prior_state.get("question") or "") if prior_state else "")
        md_text = render_litwebreview_markdown(result, question=q_text)
        _atomic_write_text(args.markdown_output, md_text)

    return _emit_json(payload)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="litreview",
        description=(
            "GeoSTARS Step 8 literature & web review CLI "
            "(journals, arXiv, government/space agencies, scientific communities, news & web)."
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_prep = sub.add_parser(
        "prepare",
        help="Build structured search brief from question, candidate answer, and Steps 1-7 state.",
    )
    p_prep.add_argument("--state", type=Path, default=None)
    p_prep.add_argument("--validation-result", type=Path, default=None)
    p_prep.add_argument("--question-id", default=None)
    p_prep.add_argument("--question", default=None)
    p_prep.add_argument("--question-file", type=Path, default=None)
    p_prep.add_argument("--answer-file", type=Path, default=None)
    p_prep.add_argument("--graph-file", type=Path, default=None)
    p_prep.add_argument(
        "--include-eve",
        action="store_true",
        default=False,
        help=(
            "Opt-in flag enabling optional ESA EVE (`geostars-eve` MCP) search guidance "
            "(off by default)."
        ),
    )
    p_prep.add_argument("--output", type=Path, default=None)
    p_prep.set_defaults(handler=_handle_prepare)

    p_search = sub.add_parser(
        "search",
        help="Query keyless OpenAlex, arXiv, and CrossRef scholarly APIs deterministically.",
    )
    p_search.add_argument("--query", required=True)
    p_search.add_argument("--sources", default="openalex,arxiv,crossref")
    p_search.add_argument("--max-results", type=int, default=8)
    p_search.add_argument("--from-year", type=int, default=None)
    p_search.add_argument("--timeout", type=int, default=20)
    p_search.add_argument("--output", type=Path, default=None)
    p_search.set_defaults(handler=_handle_search)

    p_eval = sub.add_parser(
        "evaluate",
        help="Evaluate merged literature/web evidence into canonical ComponentResult JSON.",
    )
    p_eval.add_argument("--evidence-file", type=Path, default=None)
    p_eval.add_argument("--state", type=Path, default=None)
    p_eval.add_argument("--validation-result", type=Path, default=None)
    p_eval.add_argument("--tolerance", type=float, default=0.25)
    p_eval.add_argument("--unavailable-reason", default="")
    p_eval.add_argument("--output", type=Path, default=None)
    p_eval.add_argument("--markdown-output", type=Path, default=None)
    p_eval.set_defaults(handler=_handle_evaluate)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    configure_stderr_logging()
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
