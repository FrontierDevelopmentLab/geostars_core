"""Containerized GeoSTARS EOQA benchmarking skill (``eobench``)."""

from geostars_benchmark.arms import (
    BUILTIN_ARMS,
    DEFAULT_TRACK_PAIRS,
    GEE_CODEGEN_PROMPT_TEMPLATE,
    resolve_arm_configs,
)
from geostars_benchmark.eve_runner import (
    capture_eve_snapshot,
    check_index_presence,
    extract_python_code_block,
    run_eve_arm,
)
from geostars_benchmark.ingestors import (
    export_host_tasks,
    ingest_gee_analysis_dir,
    ingest_generic_jsonl,
    ingest_litwebreview_dir,
)
from geostars_benchmark.report_renderer import (
    export_summary_csv,
    export_summary_markdown_and_latex,
    render_benchmark_index_html,
    render_benchmark_report_html,
    write_benchmark_bundle,
)
from geostars_benchmark.scoring import (
    apply_blind_judgements,
    build_blind_judge_packets,
    compare_runs,
    compute_deterministic_signals,
    score_response,
    summarize_benchmark,
)
from geostars_benchmark.tracing import (
    append_trace_event,
    build_benchmark_trace,
    default_trace_path_for_report,
    discover_trace_paths,
    extract_thinking_from_payload,
    extract_thinking_from_text,
    load_trace_events_from_paths,
    redact_secrets,
    write_benchmark_trace,
)

__all__ = [
    "BUILTIN_ARMS",
    "DEFAULT_TRACK_PAIRS",
    "GEE_CODEGEN_PROMPT_TEMPLATE",
    "append_trace_event",
    "apply_blind_judgements",
    "build_benchmark_trace",
    "build_blind_judge_packets",
    "capture_eve_snapshot",
    "check_index_presence",
    "compare_runs",
    "compute_deterministic_signals",
    "default_trace_path_for_report",
    "discover_trace_paths",
    "export_host_tasks",
    "export_summary_csv",
    "export_summary_markdown_and_latex",
    "extract_python_code_block",
    "extract_thinking_from_payload",
    "extract_thinking_from_text",
    "ingest_gee_analysis_dir",
    "ingest_generic_jsonl",
    "ingest_litwebreview_dir",
    "load_trace_events_from_paths",
    "redact_secrets",
    "render_benchmark_index_html",
    "render_benchmark_report_html",
    "resolve_arm_configs",
    "run_eve_arm",
    "score_response",
    "summarize_benchmark",
    "write_benchmark_bundle",
    "write_benchmark_trace",
]
