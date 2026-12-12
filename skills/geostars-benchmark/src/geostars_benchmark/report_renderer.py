"""Warm cartographic editorial HTML dashboard, asset index, and CSV/Markdown/LaTeX exporters."""

from __future__ import annotations

import csv
import html
import io
import json
import os
from collections import defaultdict
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from geostars_benchmark.io_utils import atomic_write_text, ensure_host_writable_dir
from geostars_benchmark.tracing import (
    build_benchmark_trace,
    default_trace_path_for_report,
    write_benchmark_trace,
)
from geostars_core.benchmark.models import (
    RUBRIC_KEYS,
    RUBRIC_LABELS,
    TIMING_COMPONENT_LABELS,
    ArmComparison,
    ArmResponse,
    BenchmarkSummary,
    BenchmarkTrace,
    OutcomeCategory,
    SplitManifest,
    StageTiming,
    SystemSnapshot,
    TraceEvent,
    WorthwhileVerdict,
)
from geostars_core.benchmark.statistics import invert_arm_comparison

_CHARTJS_CDN = "https://cdn.jsdelivr.net/npm/chart.js@4/dist/chart.umd.min.js"
_FONTS_HREF = (
    "https://fonts.googleapis.com/css2?family=DM+Sans:ital,opsz,wght@0,9..40,400..700;"
    "1,9..40,400..600&family=Instrument+Serif:ital@0;1&family=JetBrains+Mono:"
    "wght@400;500;600&display=swap"
)

_PALETTE: tuple[str, ...] = (
    "#0369a1",
    "#be123c",
    "#3f6212",
    "#b45309",
    "#0891b2",
    "#6d28d9",
    "#c2410c",
    "#0f766e",
)

_OUTCOME_COLORS: dict[str, str] = {
    OutcomeCategory.CORRECT_GROUNDED.value: "#15803d",
    OutcomeCategory.CORRECT_UNGROUNDED.value: "#4d7c0f",
    OutcomeCategory.PARTIALLY_CORRECT.value: "#ca8a04",
    OutcomeCategory.HONEST_ABSTENTION.value: "#0284c7",
    OutcomeCategory.METHODOLOGICAL_ERROR.value: "#ea580c",
    OutcomeCategory.EXECUTION_OR_TOOL_FAILURE.value: "#64748b",
    OutcomeCategory.HALLUCINATED.value: "#be123c",
}

_VERDICT_BADGE_CLASS: dict[WorthwhileVerdict, tuple[str, str]] = {
    WorthwhileVerdict.CLEAR_ADVANTAGE: ("verdict-pass", "Clear Advantage"),
    WorthwhileVerdict.NICHE_ADVANTAGE: ("verdict-niche", "Niche Advantage"),
    WorthwhileVerdict.PARITY: ("verdict-parity", "Parity"),
    WorthwhileVerdict.NOT_WORTHWHILE: ("verdict-fail", "Not Worthwhile"),
}

_TIMING_COMPONENT_ORDER: tuple[str, ...] = (
    "sampling",
    "eve",
    "host_agent",
    "llm_judging",
    "scoring",
    "reporting",
    "other",
)

_TIMING_COMPONENT_COLORS: dict[str, str] = {
    "sampling": "#0891b2",
    "eve": "#0369a1",
    "host_agent": "#3f6212",
    "llm_judging": "#6d28d9",
    "scoring": "#b45309",
    "reporting": "#0f766e",
    "other": "#64748b",
}


def _resolve_generation_prompt(
    summary: BenchmarkSummary,
    *,
    split: SplitManifest | None = None,
    generation_prompt: str | None = None,
) -> str:
    if isinstance(generation_prompt, str) and generation_prompt.strip():
        return generation_prompt.strip()
    if summary.generation_prompt.strip():
        return summary.generation_prompt.strip()
    if split is not None and split.generation_prompt.strip():
        return split.generation_prompt.strip()
    return ""


def _combine_timings(
    summary: BenchmarkSummary,
    extra_timings: Sequence[StageTiming] = (),
) -> list[StageTiming]:
    merged: list[StageTiming] = []
    seen: set[tuple[str, str | None, float, str | None]] = set()
    for t in (*summary.stage_timings, *extra_timings):
        key = (t.stage, t.started_at, round(t.duration_s, 4), t.arm_id)
        if key not in seen:
            seen.add(key)
            merged.append(t)
    return merged


def _format_duration(seconds: float | None) -> str:
    if seconds is None:
        return "—"
    if seconds < 1.0:
        return f"{seconds:.3f}s"
    if seconds < 60.0:
        return f"{seconds:.1f}s"
    total_int = round(seconds)
    mins, secs = divmod(total_int, 60)
    if mins < 60:
        return f"{mins}m {secs:02d}s"
    hours, rem_mins = divmod(mins, 60)
    return f"{hours}h {rem_mins:02d}m {secs:02d}s"


def _aggregate_timings_by_component(
    timings: Sequence[StageTiming],
) -> tuple[list[dict[str, Any]], float]:
    buckets: dict[str, list[StageTiming]] = defaultdict(list)
    for t in timings:
        comp = t.component or "other"
        buckets[comp].append(t)
    total_s = sum(t.duration_s for t in timings)
    ordered_keys = [k for k in _TIMING_COMPONENT_ORDER if k in buckets] + sorted(
        k for k in buckets if k not in _TIMING_COMPONENT_ORDER
    )
    rows: list[dict[str, Any]] = []
    for k in ordered_keys:
        items = buckets[k]
        dur = sum(i.duration_s for i in items)
        share = (100.0 * dur / total_s) if total_s > 0 else 0.0
        rows.append(
            {
                "component": k,
                "label": TIMING_COMPONENT_LABELS.get(k, k.replace("_", " ").title()),
                "stage_count": len(items),
                "duration_s": round(dur, 3),
                "share_pct": round(share, 1),
                "color": _TIMING_COMPONENT_COLORS.get(k, "#475569"),
            }
        )
    return (rows, round(total_s, 3))


def _esc(val: Any) -> str:
    return html.escape(str(val if val is not None else ""), quote=True)


def _safe_json_script(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False).replace("</", "<\\/")


def _fmt_num(val: float | None, digits: int = 2, suffix: str = "") -> str:
    if val is None:
        return "—"
    return f"{val:.{digits}f}{suffix}"


def _fmt_pct(val: float | None) -> str:
    if val is None:
        return "—"
    return f"{val * 100:.1f}%"


def _build_arm_matrix_index(
    summary: BenchmarkSummary,
) -> tuple[list[str], dict[tuple[str, str], ArmComparison], list[ArmComparison]]:
    """Build ordered matrix arm axes, full ``(arm_a, arm_b)`` lookup, and unique unordered pairs.

    Preserves ``summary.arms`` order for arms present in ``summary.arm_comparisons`` (falling back
    to first-seen comparison order for any additional arm IDs). If a legacy summary only contains
    one direction ``(A, B)``, the symmetric inverse ``(B, A)`` is derived deterministically via
    ``invert_arm_comparison()`` so every compared pair populates both matrix cells.
    """
    comp_map: dict[tuple[str, str], ArmComparison] = {}
    for ac in summary.arm_comparisons:
        comp_map[(ac.arm_a, ac.arm_b)] = ac
    for ac in summary.arm_comparisons:
        if (ac.arm_b, ac.arm_a) not in comp_map:
            comp_map[(ac.arm_b, ac.arm_a)] = invert_arm_comparison(ac)

    compared_arms = {a for a, _ in comp_map} | {b for _, b in comp_map}
    matrix_arms: list[str] = [a.arm_id for a in summary.arms if a.arm_id in compared_arms]
    seen_arms = set(matrix_arms)
    for ac in summary.arm_comparisons:
        for aid in (ac.arm_a, ac.arm_b):
            if aid not in seen_arms:
                seen_arms.add(aid)
                matrix_arms.append(aid)

    # Deduplicated unordered pairs (one direction per {arm_a, arm_b}) for non-redundant bar charts
    unordered_comparisons: list[ArmComparison] = []
    seen_unordered: set[frozenset[str]] = set()
    for i, arm_a in enumerate(matrix_arms):
        for arm_b in matrix_arms[i + 1 :]:
            ac_pair = comp_map.get((arm_a, arm_b))
            if ac_pair is not None:
                key = frozenset((arm_a, arm_b))
                if key not in seen_unordered:
                    seen_unordered.add(key)
                    unordered_comparisons.append(ac_pair)
    for ac in summary.arm_comparisons:
        key = frozenset((ac.arm_a, ac.arm_b))
        if key not in seen_unordered:
            seen_unordered.add(key)
            unordered_comparisons.append(ac)

    return (matrix_arms, comp_map, unordered_comparisons)


def _render_matrix_tooltip_inner_html(ac: ArmComparison) -> str:
    """Render XSS-escaped Paired Δ [95% CI] and R7 Verdict & Conditions detail for hover popovers."""
    cls, v_label = _VERDICT_BADGE_CLASS[ac.r7_verdict]
    d1 = ac.paired_deltas.get("R1")
    d4 = ac.paired_deltas.get("R4")

    delta_lines: list[str] = []
    if d1 is not None:
        delta_lines.append(
            f"<div><code>R1 {d1.delta:+.2f} [{d1.ci95_low:+.2f}, {d1.ci95_high:+.2f}]</code> "
            f"<span class='muted'>({d1.arm_a_mean:.2f} vs {d1.arm_b_mean:.2f})</span></div>"
        )
    if d4 is not None:
        p_txt = f" · McNemar p={d4.mcnemar_p}" if d4.mcnemar_p is not None else ""
        delta_lines.append(
            f"<div><code>R4 {d4.delta:+.2f} [{d4.ci95_low:+.2f}, {d4.ci95_high:+.2f}]</code>"
            f"<span class='muted'> ({d4.arm_a_mean:.2f} vs {d4.arm_b_mean:.2f}{_esc(p_txt)})</span></div>"
        )
    other_deltas: list[str] = []
    for rk in ("R2", "R3", "R5", "R6"):
        dk = ac.paired_deltas.get(rk)
        if dk is not None:
            other_deltas.append(f"{rk} {dk.delta:+.2f}")
    if other_deltas:
        delta_lines.append(
            f"<div class='tip-other-deltas'><code>{' · '.join(other_deltas)}</code></div>"
        )
    delta_block = "".join(delta_lines) if delta_lines else "<div class='muted'>—</div>"

    elo_txt = (
        f" · Elo {ac.elo_a:.0f} vs {ac.elo_b:.0f}"
        if ac.elo_a is not None and ac.elo_b is not None
        else ""
    )
    summary_p = (
        f"<p class='tip-summary'>{_esc(ac.r7_summary)}</p>" if ac.r7_summary.strip() else ""
    )
    conds_html = "".join(f"<li>{_esc(c)}</li>" for c in ac.r7_conditions)
    conds_block = f"<ul class='cond-list'>{conds_html}</ul>" if conds_html else ""

    return (
        "<div class='tip-header'>"
        f"<div><strong><code>{_esc(ac.arm_a)}</code></strong> <span class='muted'>vs</span> "
        f"<strong><code>{_esc(ac.arm_b)}</code></strong></div>"
        f"<span class='verdict-pill {cls}'>{_esc(v_label)}</span>"
        "</div>"
        f"<div class='tip-meta'>n={ac.n_paired} paired · W/T/L={ac.wins}/{ac.ties}/{ac.losses}{_esc(elo_txt)}</div>"
        "<div class='tip-section'>"
        "<div class='tip-sec-label'>Paired &Delta; [95% CI] (Arm A &minus; Arm B)</div>"
        f"{delta_block}"
        "</div>"
        "<div class='tip-section'>"
        "<div class='tip-sec-label'>R7 Verdict &amp; Conditions</div>"
        f"{summary_p}{conds_block}"
        "</div>"
    )


def export_summary_csv(
    summary: BenchmarkSummary,
    *,
    split: SplitManifest | None = None,
) -> str:
    """Render flat per-``(question, arm)`` CSV containing R1-R6, outcomes, and backing signals."""
    q_map = {q.id: q for q in split.questions} if split else {}
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "question_id",
            "domain",
            "source_collection",
            "archetype",
            "in_eve_index",
            "arm_id",
            "R1_accuracy",
            "R2_provenance",
            "R3_scientific_validity",
            "R4_trust_calibration",
            "R5_completeness_generalization",
            "R6_operational_efficiency",
            "outcome_category",
            "failure_attribution",
            "judged_by",
            "paper_hit_at_k",
            "exec_ok",
            "median_rel_error",
            "rationale",
        ]
    )
    for sc in summary.per_question_scores:
        q = q_map.get(sc.question_id)
        sig = sc.signals
        writer.writerow(
            [
                sc.question_id,
                q.domain if q else "",
                q.source_collection if q else "",
                q.archetype.value if q else "",
                "" if (q is None or q.in_eve_index is None) else str(q.in_eve_index).lower(),
                sc.arm_id,
                sc.r1_accuracy,
                sc.r2_provenance,
                sc.r3_scientific_validity,
                sc.r4_trust_calibration,
                sc.r5_completeness_generalization,
                sc.r6_operational_efficiency,
                sc.outcome_category.value,
                sc.failure_attribution.value,
                sc.judged_by,
                ""
                if (sig is None or sig.paper_hit_at_k is None)
                else str(sig.paper_hit_at_k).lower(),
                "" if (sig is None or sig.exec_ok is None) else str(sig.exec_ok).lower(),
                "" if (sig is None or sig.median_rel_error is None) else sig.median_rel_error,
                sc.rationale,
            ]
        )
    return buf.getvalue()


def export_summary_markdown_and_latex(
    summary: BenchmarkSummary,
    *,
    split: SplitManifest | None = None,
    generation_prompt: str | None = None,
    extra_timings: Sequence[StageTiming] = (),
    trace: BenchmarkTrace | None = None,
    trace_href: str | None = None,
) -> str:
    """Render copy-ready Markdown and LaTeX benchmark tables for reports and papers."""
    eff_prompt = _resolve_generation_prompt(
        summary, split=split, generation_prompt=generation_prompt
    )
    timings = _combine_timings(summary, extra_timings)
    comp_rows, total_runtime_s = _aggregate_timings_by_component(timings)

    lines: list[str] = [
        f"# GeoSTARS EOQA Benchmark Summary (`{summary.benchmark_id}`)",
        "",
        f"- **Split ID**: `{summary.split_id}` ({summary.total_questions} questions)",
        f"- **Mode**: {'Reference-grounded' if summary.has_reference_answers else 'Reference-free triangulation'}",
        f"- **Total Recorded Runtime**: {_format_duration(total_runtime_s) if timings else '—'}",
    ]
    if trace_href:
        trace_desc = f"[`{trace_href}`]({trace_href})"
        if trace is not None:
            st = trace.stats
            trace_desc += (
                f" ({st.total_events} events, {st.total_llm_calls} LLM calls, "
                f"{st.total_thinking_events} thinking, {st.total_retries} retries, "
                f"{st.total_errors} errors)"
            )
        lines.append(f"- **Execution Trace JSON**: {trace_desc}")
    lines.extend(["", "## Generation Prompt", ""])
    if eff_prompt:
        for pline in eff_prompt.splitlines():
            lines.append(f"> {pline}" if pline else ">")
    else:
        lines.append("> *(Not recorded — pass `--prompt` or `--prompt-file` to `eobench score`/`report`.)*")

    matrix_arms, comp_map, unordered_comparisons = _build_arm_matrix_index(summary)

    lines.extend(
        [
            "",
            "## 1. Arm Decision Matrix (`R7`)",
            "",
            (
                "Each cell compares the **row arm (`Arm A`)** against the **column arm (`Arm B`)** "
                "using the `R7` Worthwhile Verdict (`Arm A - Arm B`). For example, if row "
                "`eve_llm_instruct` / column `eve_rag_instruct` shows **Clear Advantage**, "
                "`eve_llm_instruct` is clearly preferred over `eve_rag_instruct` (`—` marks "
                "self-comparisons or uncompared pairs)."
            ),
            "",
        ]
    )
    if matrix_arms:
        col_headers = " | ".join(f"`{aid}`" for aid in matrix_arms)
        col_align = " | ".join(":-:" for _ in matrix_arms)
        lines.append(f"| Arm A \\ Arm B | {col_headers} |")
        lines.append(f"| :--- | {col_align} |")
        for row_arm in matrix_arms:
            row_cells: list[str] = []
            for col_arm in matrix_arms:
                if row_arm == col_arm:
                    row_cells.append("—")
                else:
                    ac_cell = comp_map.get((row_arm, col_arm))
                    if ac_cell is None:
                        row_cells.append("—")
                    else:
                        _, v_label = _VERDICT_BADGE_CLASS[ac_cell.r7_verdict]
                        row_cells.append(f"**{v_label}**")
            lines.append(f"| **`{row_arm}`** | {' | '.join(row_cells)} |")

        lines.extend(
            [
                "",
                "### Paired Deltas & `R7` Details",
                "",
                "| Arm A vs. Arm B | n | W/T/L | ΔR1 [95% CI] | ΔR4 (McNemar p) | R7 Verdict | Conditions |",
                "| :--- | :-: | :-: | :--- | :--- | :--- | :--- |",
            ]
        )
        for ac in summary.arm_comparisons:
            d1 = ac.paired_deltas.get("R1")
            d4 = ac.paired_deltas.get("R4")
            d1_str = f"{d1.delta:+.2f} [{d1.ci95_low:+.2f}, {d1.ci95_high:+.2f}]" if d1 else "—"
            if d4 is not None:
                d4_str = (
                    f"{d4.delta:+.2f} (p={d4.mcnemar_p})"
                    if d4.mcnemar_p is not None
                    else f"{d4.delta:+.2f}"
                )
            else:
                d4_str = "—"
            _, v_label = _VERDICT_BADGE_CLASS[ac.r7_verdict]
            cond_txt = "; ".join(ac.r7_conditions) if ac.r7_conditions else "—"
            lines.append(
                f"| `{ac.arm_a}` vs `{ac.arm_b}` | {ac.n_paired} | "
                f"{ac.wins}/{ac.ties}/{ac.losses} | {d1_str} | {d4_str} | "
                f"**{v_label}** | {cond_txt} |"
            )
    else:
        lines.append("*(No overlapping paired arm responses available for comparison.)*")
    _ = unordered_comparisons

    lines.extend(
        [
            "",
            "## 2. Per-Arm Rubric & Efficiency Summary",
            "",
            "| Arm | Modality | n | R1 | R2 | R3 | R4 | R5 | R6 | p50 Latency | Mean Tokens | Paper Hit | Exec OK |",
            "| :--- | :--- | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: |",
        ]
    )
    for arm in summary.arms:
        r_vals = " | ".join(f"{arm.rubric_means.get(rk, 0.0):.2f}" for rk in RUBRIC_KEYS)
        lines.append(
            f"| `{arm.arm_id}` | `{arm.modality.value}` | {arm.n_questions} | {r_vals} | "
            f"{_fmt_num(arm.median_latency_s, 1, 's')} | {_fmt_num(arm.mean_tokens, 0)} | "
            f"{_fmt_pct(arm.paper_hit_rate)} | {_fmt_pct(arm.exec_ok_rate)} |"
        )

    lines.extend(["", "## 3. Execution Timing Breakdown", ""])
    if timings:
        lines.extend(
            [
                "### Component Totals",
                "",
                "| Component | Stages | Duration | Share |",
                "| :--- | :-: | ---: | ---: |",
            ]
        )
        for row in comp_rows:
            lines.append(
                f"| {row['label']} (`{row['component']}`) | {row['stage_count']} | "
                f"{_format_duration(row['duration_s'])} ({row['duration_s']:.3f}s) | "
                f"{row['share_pct']:.1f}% |"
            )
        lines.append(
            f"| **Total** | **{len(timings)}** | "
            f"**{_format_duration(total_runtime_s)}** ({total_runtime_s:.3f}s) | **100.0%** |"
        )
        lines.extend(
            [
                "",
                "### Detailed Stage Log",
                "",
                "| Stage | Component | Label | Arm | Items | Duration | Sec/Item | Source |",
                "| :--- | :--- | :--- | :--- | :-: | ---: | ---: | :--- |",
            ]
        )
        for t in timings:
            per_item = (
                f"{(t.duration_s / t.item_count):.2f}s"
                if (t.item_count is not None and t.item_count > 0)
                else "—"
            )
            lines.append(
                f"| `{t.stage}` | `{t.component}` | {t.label or '—'} | "
                f"{f'`{t.arm_id}`' if t.arm_id else '—'} | "
                f"{t.item_count if t.item_count is not None else '—'} | "
                f"{_format_duration(t.duration_s)} | {per_item} | `{t.source}` |"
            )
    else:
        lines.append("*(No stage timings recorded for this run.)*")

    lines.extend(
        [
            "",
            "## 4. LaTeX Table (`R1`-`R6` Per Arm)",
            "",
            "```latex",
            "\\begin{tabular}{lccccccc}",
            "\\toprule",
            "Arm & n & R1 & R2 & R3 & R4 & R5 & R6 \\\\",
            "\\midrule",
        ]
    )
    for arm in summary.arms:
        aid_tex = arm.arm_id.replace("_", "\\_")
        vals = " & ".join(f"{arm.rubric_means.get(rk, 0.0):.2f}" for rk in RUBRIC_KEYS)
        lines.append(f"{aid_tex} & {arm.n_questions} & {vals} \\\\")
    lines.extend(["\\bottomrule", "\\end{tabular}", "```", ""])
    return "\n".join(lines)


def render_benchmark_report_html(
    summary: BenchmarkSummary,
    *,
    split: SplitManifest | None = None,
    responses: Sequence[ArmResponse] = (),
    index_href: str = "index.html",
    generation_prompt: str | None = None,
    extra_timings: Sequence[StageTiming] = (),
    trace: BenchmarkTrace | None = None,
    trace_href: str | None = None,
) -> str:
    """Render the interactive warm cartographic editorial HTML benchmark dashboard."""
    eff_prompt = _resolve_generation_prompt(
        summary, split=split, generation_prompt=generation_prompt
    )
    timings = _combine_timings(summary, extra_timings)
    comp_timing_rows, total_runtime_s = _aggregate_timings_by_component(timings)

    q_map = {q.id: q for q in split.questions} if split else {}
    resp_map = {(r.question_id, r.arm_id): r for r in responses}
    scores_by_q: dict[str, dict[str, Any]] = defaultdict(dict)
    for sc in summary.per_question_scores:
        scores_by_q[sc.question_id][sc.arm_id] = sc

    # Build chart data payloads
    arm_labels = [a.arm_id for a in summary.arms]
    radar_datasets = [
        {
            "label": a.arm_id,
            "data": [a.rubric_means.get(rk, 0.0) for rk in RUBRIC_KEYS],
            "borderColor": _PALETTE[i % len(_PALETTE)],
            "backgroundColor": _PALETTE[i % len(_PALETTE)] + "22",
            "borderWidth": 2,
        }
        for i, a in enumerate(summary.arms)
    ]

    matrix_arms, comp_map, unordered_comparisons = _build_arm_matrix_index(summary)

    pair_delta_labels = [f"{ac.arm_a} vs {ac.arm_b}" for ac in unordered_comparisons]
    pair_delta_r1 = [
        ac.paired_deltas["R1"].delta if "R1" in ac.paired_deltas else 0.0
        for ac in unordered_comparisons
    ]
    pair_delta_r4 = [
        ac.paired_deltas["R4"].delta if "R4" in ac.paired_deltas else 0.0
        for ac in unordered_comparisons
    ]
    pair_delta_r6 = [
        ac.paired_deltas["R6"].delta if "R6" in ac.paired_deltas else 0.0
        for ac in unordered_comparisons
    ]

    outcome_datasets = []
    for oc in OutcomeCategory:
        counts = []
        for a in summary.arms:
            total = max(1, a.n_questions)
            counts.append(round(100.0 * a.outcome_counts.get(oc.value, 0) / total, 1))
        outcome_datasets.append(
            {
                "label": oc.value.replace("_", " "),
                "data": counts,
                "backgroundColor": _OUTCOME_COLORS[oc.value],
            }
        )

    pareto_datasets = [
        {
            "label": a.arm_id,
            "data": [
                {
                    "x": a.rubric_means.get("R6", 0.0),
                    "y": a.rubric_means.get("R1", 0.0),
                    "r": max(6, min(18, int(a.rubric_means.get("R4", 2.0) * 3.2))),
                }
            ],
            "backgroundColor": _PALETTE[i % len(_PALETTE)] + "cc",
            "borderColor": _PALETTE[i % len(_PALETTE)],
        }
        for i, a in enumerate(summary.arms)
    ]

    gen_labels = [a.arm_id for a in summary.arms]
    gen_eve_col = [a.mean_r1_eve_jan2026 for a in summary.arms]
    gen_web_col = [a.mean_r1_websearch for a in summary.arms]
    gen_in_idx = [a.mean_r1_in_index for a in summary.arms]
    gen_out_idx = [a.mean_r1_out_of_index for a in summary.arms]

    chart_payload = {
        "radar": {
            "labels": [f"{k}: {RUBRIC_LABELS[k].split()[0]}" for k in RUBRIC_KEYS],
            "datasets": radar_datasets,
        },
        "armDeltas": {
            "labels": pair_delta_labels,
            "datasets": [
                {"label": "ΔR1 Accuracy", "data": pair_delta_r1, "backgroundColor": "#0369a1"},
                {"label": "ΔR4 Trust", "data": pair_delta_r4, "backgroundColor": "#3f6212"},
                {"label": "ΔR6 Efficiency", "data": pair_delta_r6, "backgroundColor": "#b45309"},
            ],
        },
        "outcomes": {"labels": arm_labels, "datasets": outcome_datasets},
        "pareto": {"datasets": pareto_datasets},
        "generalization": {
            "labels": gen_labels,
            "datasets": [
                {"label": "eve_jan2026 (R1)", "data": gen_eve_col, "backgroundColor": "#0369a1"},
                {"label": "websearch OOD (R1)", "data": gen_web_col, "backgroundColor": "#be123c"},
                {"label": "in_eve_index (R1)", "data": gen_in_idx, "backgroundColor": "#3f6212"},
                {"label": "out_of_index (R1)", "data": gen_out_idx, "backgroundColor": "#b45309"},
            ],
        },
        "timings": {
            "labels": [r["label"] for r in comp_timing_rows],
            "datasets": [
                {
                    "label": "Duration (s)",
                    "data": [r["duration_s"] for r in comp_timing_rows],
                    "backgroundColor": [r["color"] for r in comp_timing_rows],
                }
            ],
        },
    }

    # Build 2D Arm Decision Matrix (R7): rows = Arm A, cols = Arm B, hover detail popovers
    if matrix_arms:
        col_head_cells = "".join(
            f"<th scope='col' class='matrix-col-head'><code>{_esc(col_arm)}</code></th>"
            for col_arm in matrix_arms
        )
        matrix_rows: list[str] = []
        tip_counter = 0
        for row_arm in matrix_arms:
            row_cells: list[str] = []
            for col_arm in matrix_arms:
                if row_arm == col_arm:
                    row_cells.append(
                        "<td class='matrix-cell matrix-diag' aria-label='Self comparison'>&mdash;</td>"
                    )
                    continue
                ac = comp_map.get((row_arm, col_arm))
                if ac is None:
                    row_cells.append(
                        "<td class='matrix-cell matrix-empty' aria-label='Not compared'>&mdash;</td>"
                    )
                    continue
                tip_counter += 1
                tip_id = f"matrix-tip-{tip_counter}"
                cls, v_label = _VERDICT_BADGE_CLASS[ac.r7_verdict]
                tip_inner = _render_matrix_tooltip_inner_html(ac)
                row_cells.append(
                    "<td class='matrix-cell'>"
                    f"<button type='button' class='verdict-pill {cls} matrix-tag' "
                    f"aria-describedby='{tip_id}' data-tip-id='{tip_id}'>{_esc(v_label)}</button>"
                    f"<div id='{tip_id}' class='matrix-tip-source' role='tooltip' hidden>{tip_inner}</div>"
                    "</td>"
                )
            matrix_rows.append(
                "<tr>"
                f"<th scope='row' class='matrix-row-head'><code>{_esc(row_arm)}</code></th>"
                f"{''.join(row_cells)}"
                "</tr>"
            )
        matrix_table_html = (
            "<div class='matrix-table-wrap'>"
            "<table class='decision-matrix'>"
            "<thead><tr>"
            "<th scope='col' class='matrix-corner'>Arm A &darr; / Arm B &rarr;</th>"
            f"{col_head_cells}"
            "</tr></thead>"
            f"<tbody>{''.join(matrix_rows)}</tbody>"
            "</table>"
            "</div>"
        )
    else:
        matrix_table_html = (
            "<p class='muted'>At least two overlapping evaluated arms are required to compute "
            "the R7 Arm Decision Matrix.</p>"
        )

    # Per-arm table
    arm_rows: list[str] = []
    for a in summary.arms:
        r_cells = "".join(f"<td>{a.rubric_means.get(rk, 0.0):.2f}</td>" for rk in RUBRIC_KEYS)
        snap_meta = (
            f"EVE {a.snapshot.eve_api_version or '?'} · {a.snapshot.llm_type or a.snapshot.provider}"
            if a.snapshot
            else a.modality.value
        )
        arm_rows.append(
            f"<tr><td><strong><code>{_esc(a.arm_id)}</code></strong><br><span class='muted'>{_esc(snap_meta)}</span></td>"
            f"<td>{a.n_questions}</td>{r_cells}"
            f"<td>{_esc(_fmt_num(a.median_latency_s, 1, 's'))} / {_esc(_fmt_num(a.p95_latency_s, 1, 's'))}</td>"
            f"<td>{_esc(_fmt_num(a.mean_tokens, 0))}</td>"
            f"<td>{_esc(_fmt_pct(a.paper_hit_rate))}</td>"
            f"<td>{_esc(_fmt_pct(a.exec_ok_rate))}</td></tr>"
        )

    # Domain heatmap rows
    all_domains = sorted({d for a in summary.arms for d in a.domain_r1})
    dom_head = "".join(f"<th><code>{_esc(a.arm_id)}</code></th>" for a in summary.arms)
    dom_rows: list[str] = []
    for dom in all_domains:
        cells = []
        for a in summary.arms:
            v = a.domain_r1.get(dom)
            if v is None:
                cells.append("<td class='muted'>—</td>")
            else:
                alpha = round(0.08 + 0.34 * (v / 5.0), 2)
                bg = (
                    f"rgba(3, 105, 161, {alpha})"
                    if v >= 3.0
                    else f"rgba(190, 18, 60, {round(0.12 + 0.25 * (1 - v / 3.0), 2)})"
                )
                cells.append(f"<td style='background:{bg};font-weight:600'>{v:.2f}</td>")
        dom_rows.append(f"<tr><td><strong>{_esc(dom)}</strong></td>{''.join(cells)}</tr>")

    # GEE Execution & Codegen section (if any codegen/gee arms exist)
    code_arms = [a for a in summary.arms if a.modality.value in {"gee_codegen", "gee_execution"}]
    codegen_html = ""
    if code_arms:
        c_rows = []
        for a in code_arms:
            a_scores = [s for s in summary.per_question_scores if s.arm_id == a.arm_id]
            ds_rates = [
                s.signals.valid_dataset_rate
                for s in a_scores
                if s.signals and s.signals.valid_dataset_rate is not None
            ]
            risk_vals = [
                s.signals.static_risk_count
                for s in a_scores
                if s.signals and s.signals.static_risk_count is not None
            ]
            avg_ds = (sum(ds_rates) / len(ds_rates)) if ds_rates else None
            avg_risk = (sum(risk_vals) / len(risk_vals)) if risk_vals else None
            c_rows.append(
                f"<tr><td><code>{_esc(a.arm_id)}</code></td>"
                f"<td>{_esc(_fmt_pct(a.exec_ok_rate))}</td>"
                f"<td>{_esc(_fmt_pct(avg_ds))}</td>"
                f"<td>{_esc(_fmt_num(avg_risk, 2))}</td>"
                f"<td>{a.rubric_means.get('R1', 0.0):.2f}</td>"
                f"<td>{a.rubric_means.get('R3', 0.0):.2f}</td>"
                f"<td>{a.rubric_means.get('R6', 0.0):.2f}</td></tr>"
            )
        codegen_html = (
            "<section id='sec-codegen' class='card'>"
            "<h2>GEE Execution &amp; Final-Script Codegen Scorecard</h2>"
            "<p class='muted'>Evaluates strictly the final returned GEE script executed inside <code>gee-analysis</code> (repair iterations disregarded).</p>"
            "<table><thead><tr><th>Arm</th><th>Final exec_ok</th><th>Valid Dataset Rate (SAN-03)</th>"
            "<th>Avg Static Risks (FAC)</th><th>R1 Acc</th><th>R3 EO Valid</th><th>R6 Eff</th></tr></thead>"
            f"<tbody>{''.join(c_rows)}</tbody></table></section>"
        )

    # Filterable Per-Question Side-by-Side Diff Explorer
    explorer_cards: list[str] = []
    ordered_qids = [q.id for q in split.questions] if split else sorted(scores_by_q)
    for qid in ordered_qids:
        arm_scores = scores_by_q.get(qid, {})
        if not arm_scores:
            continue
        q = q_map.get(qid)
        domain = q.domain if q else "unknown"
        col = q.source_collection if q else "unknown"
        idx_tag = (
            "unknown"
            if (q is None or q.in_eve_index is None)
            else ("in_index" if q.in_eve_index else "out_of_index")
        )
        outcomes_joined = " ".join(s.outcome_category.value for s in arm_scores.values())
        q_text = q.question if q else qid
        ref_text = (q.reference_answer or "") if q else ""

        arm_cols: list[str] = []
        for aid in sorted(arm_scores):
            sc = arm_scores[aid]
            resp = resp_map.get((qid, aid))
            ans_preview = (
                (resp.answer[:650] + ("…" if len(resp.answer) > 650 else "")) if resp else ""
            )
            code_block = ""
            if resp and resp.final_code and resp.final_code.script_code:
                code_block = (
                    f"<details><summary>Final GEE Script (exec_ok={_esc(resp.final_code.exec_ok)})</summary>"
                    f"<pre class='code-box'>{_esc(resp.final_code.script_code[:2500])}</pre></details>"
                )
            thinking_block = ""
            if resp and resp.thinking:
                thinking_block = (
                    "<details><summary>Thinking / Reasoning Trace</summary>"
                    f"<pre class='think-box'>{_esc(resp.thinking[:3000])}</pre></details>"
                )
            error_block = ""
            if resp and resp.error:
                error_block = f"<div class='err-box'><strong>Error:</strong> {_esc(resp.error)}</div>"
            retry_pill = (
                f"<span class='pill' style='background:#fef3c7;border-color:#f59e0b;color:#92400e'>retries: {resp.retry_count}</span>"
                if resp and resp.retry_count > 0
                else ""
            )
            oc_col = _OUTCOME_COLORS.get(sc.outcome_category.value, "#475569")
            arm_cols.append(
                "<div class='diff-col'>"
                f"<div class='diff-head'><code>{_esc(aid)}</code>"
                f"<span style='display:flex;gap:5px;align-items:center'>{retry_pill}"
                f"<span class='oc-badge' style='background:{oc_col}'>{_esc(sc.outcome_category.value)}</span></span></div>"
                f"<div class='score-strip'>R1 <b>{sc.r1_accuracy:.1f}</b> · R2 <b>{sc.r2_provenance:.1f}</b> · "
                f"R3 <b>{sc.r3_scientific_validity:.1f}</b> · R4 <b>{sc.r4_trust_calibration:.1f}</b> · "
                f"R5 <b>{sc.r5_completeness_generalization:.1f}</b> · R6 <b>{sc.r6_operational_efficiency:.1f}</b></div>"
                f"<p class='ans-body'>{_esc(ans_preview) or '<span class=muted>(empty)</span>'}</p>"
                f"{error_block}"
                f"{thinking_block}"
                f"{code_block}"
                f"<div class='muted' style='font-size:0.8rem'>{_esc(sc.rationale)}</div>"
                "</div>"
            )

        ref_block = (
            f"<div class='ref-box'><strong>Reference Answer:</strong> {_esc(ref_text)}</div>"
            if ref_text
            else "<div class='ref-box'><strong>Reference-Free Custom Question</strong> (cross-arm triangulation)</div>"
        )
        explorer_cards.append(
            f"<article class='q-card' data-domain='{_esc(domain)}' data-collection='{_esc(col)}' "
            f"data-index='{_esc(idx_tag)}' data-outcomes='{_esc(outcomes_joined)}'>"
            f"<div class='q-meta'><span class='pill'>{_esc(qid)}</span>"
            f"<span class='pill'>{_esc(domain)}</span><span class='pill'>{_esc(col)}</span>"
            f"<span class='pill'>index: {_esc(idx_tag)}</span></div>"
            f"<h3 class='q-title'>{_esc(q_text)}</h3>"
            f"{ref_block}"
            f"<div class='diff-grid'>{''.join(arm_cols)}</div>"
            "</article>"
        )

    verdict_counts = {
        v.value: sum(1 for ac in summary.arm_comparisons if ac.r7_verdict == v)
        for v in WorthwhileVerdict
    }
    domain_options = "".join(f"<option value='{_esc(d)}'>{_esc(d)}</option>" for d in all_domains)

    prompt_section_html = (
        "<section id='sec-prompt' class='card prompt-card'>"
        "<h2>Generation Prompt</h2>"
        + (
            f"<pre class='prompt-box'>{_esc(eff_prompt)}</pre>"
            if eff_prompt
            else "<p class='muted'><em>Not recorded &mdash; pass <code>--prompt</code> or <code>--prompt-file</code> to <code>eobench score</code> / <code>report</code>.</em></p>"
        )
        + "</section>"
    )

    if timings:
        comp_tr = "".join(
            f"<tr><td><span class='comp-dot' style='background:{_esc(r['color'])}'></span>"
            f"<strong>{_esc(r['label'])}</strong> <code>{_esc(r['component'])}</code></td>"
            f"<td>{r['stage_count']}</td>"
            f"<td><strong>{_esc(_format_duration(r['duration_s']))}</strong> "
            f"<span class='muted'>({r['duration_s']:.3f}s)</span></td>"
            f"<td>{r['share_pct']:.1f}%</td></tr>"
            for r in comp_timing_rows
        )
        comp_tr += (
            f"<tr style='background:#f1ede4'><td><strong>Total Recorded Runtime</strong></td>"
            f"<td><strong>{len(timings)}</strong></td>"
            f"<td><strong>{_esc(_format_duration(total_runtime_s))}</strong> "
            f"<span class='muted'>({total_runtime_s:.3f}s)</span></td>"
            f"<td><strong>100.0%</strong></td></tr>"
        )
        stage_tr = "".join(
            "<tr>"
            f"<td><code>{_esc(t.stage)}</code></td>"
            f"<td><code>{_esc(t.component)}</code></td>"
            f"<td>{_esc(t.label or '—')}</td>"
            f"<td>{f'<code>{_esc(t.arm_id)}</code>' if t.arm_id else '<span class=muted>—</span>'}</td>"
            f"<td>{t.item_count if t.item_count is not None else '—'}</td>"
            f"<td><strong>{_esc(_format_duration(t.duration_s))}</strong></td>"
            f"<td>{_esc(f'{t.duration_s / t.item_count:.2f}s') if (t.item_count and t.item_count > 0) else '—'}</td>"
            f"<td><span class='pill'>{_esc(t.source)}</span></td>"
            f"<td class='muted'>{_esc(t.notes or '—')}</td>"
            "</tr>"
            for t in timings
        )
        timings_section_html = (
            "<section id='sec-timings' class='card'>"
            "<h2>Benchmark Execution Timing Breakdown</h2>"
            "<p class='muted'>Wall-clock time logged across dataset sampling, ESA EVE execution, "
            "host-agent peers, blind LLM judging, scoring, and reporting.</p>"
            "<div class='chart-grid' style='margin-bottom:18px'>"
            "<div class='chart-box' style='min-height:240px'><canvas id='chart-timings'></canvas></div>"
            "<div><table><thead><tr><th>Component</th><th>Stages</th><th>Duration</th><th>Share</th></tr></thead>"
            f"<tbody>{comp_tr}</tbody></table></div>"
            "</div>"
            "<details open><summary style='cursor:pointer;font-weight:600;margin-bottom:10px'>Detailed Per-Stage Timing Log</summary>"
            "<table><thead><tr><th>Stage</th><th>Component</th><th>Label</th><th>Arm</th><th>Items</th>"
            "<th>Duration</th><th>Sec / Item</th><th>Source</th><th>Notes</th></tr></thead>"
            f"<tbody>{stage_tr}</tbody></table></details>"
            "</section>"
        )
    else:
        timings_section_html = (
            "<section id='sec-timings' class='card'>"
            "<h2>Benchmark Execution Timing Breakdown</h2>"
            "<p class='muted'>No stage timings recorded for this run. Log timings via "
            "<code>eobench log-timing</code> or pass <code>--timings</code> to <code>eobench score</code> / <code>report</code>.</p>"
            "</section>"
        )

    runtime_kpi_val = _format_duration(total_runtime_s) if timings else "—"

    trace_section_html = ""
    if trace is not None or trace_href:
        st = trace.stats if trace is not None else None
        trace_link_html = (
            f"<p>Full chronological JSON trace (calls, LLM responses, thinking, tool calls, "
            f"errors, and retries): <a href='{_esc(trace_href)}'><code>{_esc(trace_href)}</code></a></p>"
            if trace_href
            else ""
        )
        trace_kpis_html = (
            "<div class='kpi-strip' style='margin:12px 0 16px'>"
            f"<div class='kpi'><div class='label'>Traced Events</div><div class='val'>{st.total_events}</div></div>"
            f"<div class='kpi'><div class='label'>LLM / Judge Calls</div><div class='val'>{st.total_llm_calls}</div></div>"
            f"<div class='kpi'><div class='label'>Tool Calls</div><div class='val'>{st.total_tool_calls}</div></div>"
            f"<div class='kpi' style='border-left-color:#6d28d9'><div class='label'>Thinking Captured</div><div class='val'>{st.total_thinking_events}</div></div>"
            f"<div class='kpi' style='border-left-color:#b45309'><div class='label'>Retries</div><div class='val'>{st.total_retries}</div></div>"
            f"<div class='kpi' style='border-left-color:#be123c'><div class='label'>Errors</div><div class='val'>{st.total_errors}</div></div>"
            "</div>"
            if st is not None
            else ""
        )
        err_retry_rows: list[str] = []
        if trace is not None:
            combined_issues: list[tuple[str, dict[str, Any]]] = [
                ("error", item) for item in trace.errors_summary
            ] + [("retry", item) for item in trace.retries_summary]
            seen_issue: set[tuple[str, str]] = set()
            for kind, item in combined_issues:
                eid = str(item.get("event_id") or "")
                if (kind, eid) in seen_issue:
                    continue
                seen_issue.add((kind, eid))
                badge_bg = "#be123c" if kind == "error" else "#b45309"
                retry_delay = item.get("retry_delay_s")
                backoff_str = f"{retry_delay}s" if retry_delay is not None else "—"
                err_retry_rows.append(
                    "<tr>"
                    f"<td><span class='oc-badge' style='background:{badge_bg}'>{_esc(kind)}</span></td>"
                    f"<td><code>{_esc(item.get('stage') or item.get('component') or '—')}</code></td>"
                    f"<td><code>{_esc(item.get('arm_id') or '—')}</code></td>"
                    f"<td><code>{_esc(item.get('question_id') or '—')}</code></td>"
                    f"<td><code>{_esc(item.get('operation') or '—')}</code></td>"
                    f"<td>{_esc(item.get('attempt', 1))}/{_esc(item.get('max_attempts', 1))}</td>"
                    f"<td>{_esc(item.get('status_code') if item.get('status_code') is not None else '—')}</td>"
                    f"<td>{_esc(backoff_str)}</td>"
                    f"<td class='muted'>{_esc(str(item.get('error') or '—')[:300])}</td>"
                    "</tr>"
                )
        issues_html = (
            "<details open><summary style='cursor:pointer;font-weight:600;margin-bottom:10px'>"
            f"Recorded Errors &amp; Retries ({len(err_retry_rows)})</summary>"
            "<table><thead><tr><th>Kind</th><th>Stage</th><th>Arm</th><th>Question</th>"
            "<th>Operation</th><th>Attempt</th><th>HTTP</th><th>Backoff</th><th>Message</th></tr></thead>"
            f"<tbody>{''.join(err_retry_rows)}</tbody></table></details>"
            if err_retry_rows
            else "<p class='muted'>No errors or retries recorded in this execution trace.</p>"
        )
        trace_section_html = (
            "<section id='sec-trace' class='card'>"
            "<h2>Execution Trace, Thinking, Errors &amp; Retries</h2>"
            f"{trace_link_html}{trace_kpis_html}{issues_html}"
            "</section>"
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>GeoSTARS EOQA Benchmark — {_esc(summary.benchmark_id)}</title>
<link rel="stylesheet" href="{_FONTS_HREF}">
<script src="{_CHARTJS_CDN}"></script>
<style>
:root {{
  --paper: #f6f4ef; --card: #fffdf8; --ink: #1a2430; --muted: #5b6775;
  --border: #ddd6c7; --accent: #0369a1; --accent2: #be123c; --code-bg: #16202a;
}}
* {{ box-sizing: border-box; }}
body {{
  margin: 0; font-family: 'DM Sans', system-ui, sans-serif; color: var(--ink);
  background-color: var(--paper);
  background-image: linear-gradient(rgba(26,36,48,0.03) 1px, transparent 1px),
                    linear-gradient(90deg, rgba(26,36,48,0.03) 1px, transparent 1px);
  background-size: 28px 28px;
}}
.layout {{ display: grid; grid-template-columns: 230px minmax(0, 1fr); gap: 28px; max-width: 1480px; margin: 0 auto; padding: 24px; }}
.ve-nav {{ position: sticky; top: 24px; align-self: start; background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 18px; }}
.ve-nav h4 {{ margin: 0 0 12px; font-family: 'Instrument Serif', Georgia, serif; font-size: 1.25rem; }}
.ve-nav a {{ display: block; padding: 6px 8px; color: var(--ink); text-decoration: none; font-size: 0.9rem; border-radius: 6px; }}
.ve-nav a:hover {{ background: #efeae0; color: var(--accent); }}
.hero {{ background: var(--card); border: 1px solid var(--border); border-top: 4px solid var(--accent); border-radius: 10px; padding: 24px 28px; margin-bottom: 22px; }}
.hero .kicker {{ font-family: 'JetBrains Mono', monospace; font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.08em; color: var(--accent); }}
.hero h1 {{ margin: 6px 0 8px; font-family: 'Instrument Serif', Georgia, serif; font-size: 2.3rem; font-weight: 400; }}
.kpi-strip {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(175px, 1fr)); gap: 14px; margin-bottom: 22px; }}
.kpi {{ background: var(--card); border: 1px solid var(--border); border-left: 4px solid var(--accent); border-radius: 8px; padding: 14px 16px; }}
.kpi .label {{ font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.05em; color: var(--muted); }}
.kpi .val {{ font-family: 'Instrument Serif', Georgia, serif; font-size: 1.9rem; margin-top: 4px; }}
.card {{ background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 22px 24px; margin-bottom: 22px; overflow-x: auto; }}
.card h2 {{ margin: 0 0 14px; font-family: 'Instrument Serif', Georgia, serif; font-size: 1.65rem; font-weight: 400; border-bottom: 1px solid var(--border); padding-bottom: 8px; }}
table {{ width: 100%; border-collapse: collapse; font-size: 0.88rem; }}
th, td {{ padding: 9px 10px; border-bottom: 1px solid var(--border); text-align: left; vertical-align: top; }}
th {{ background: #f1ede4; font-weight: 600; }}
code {{ font-family: 'JetBrains Mono', monospace; font-size: 0.83rem; }}
.muted {{ color: var(--muted); }}
.verdict-pill {{ display: inline-block; padding: 3px 9px; border-radius: 999px; font-size: 0.78rem; font-weight: 600; color: #fff; white-space: nowrap; }}
.verdict-pass {{ background: #15803d; }} .verdict-niche {{ background: #b45309; }}
.verdict-parity {{ background: #0369a1; }} .verdict-fail {{ background: #be123c; }}
.cond-list {{ margin: 6px 0 0; padding-left: 16px; font-size: 0.8rem; color: var(--muted); }}
.matrix-explainer {{ margin: 0 0 14px; padding: 10px 14px; background: #faf7f1; border: 1px solid var(--border); border-left: 3px solid var(--accent); border-radius: 6px; font-size: 0.87rem; line-height: 1.5; color: var(--ink); }}
.matrix-table-wrap {{ overflow-x: auto; }}
.decision-matrix {{ width: auto; min-width: 100%; border-collapse: separate; border-spacing: 0; }}
.decision-matrix th, .decision-matrix td {{ border-right: 1px solid var(--border); border-bottom: 1px solid var(--border); padding: 10px 12px; }}
.decision-matrix tr:first-child th {{ border-top: 1px solid var(--border); }}
.decision-matrix th:first-child {{ border-left: 1px solid var(--border); }}
.decision-matrix .matrix-corner {{ position: sticky; left: 0; z-index: 2; background: #ece6da; color: var(--muted); font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.04em; white-space: nowrap; }}
.decision-matrix .matrix-col-head {{ text-align: center; white-space: nowrap; background: #f1ede4; }}
.decision-matrix .matrix-row-head {{ position: sticky; left: 0; z-index: 1; background: #f8f5ee; white-space: nowrap; font-weight: 600; }}
.decision-matrix .matrix-cell {{ text-align: center; vertical-align: middle; background: var(--card); transition: background-color 120ms ease; }}
.decision-matrix .matrix-cell:hover {{ background: #faf6ec; }}
.decision-matrix .matrix-diag {{ background: #f1ede4; color: var(--muted); font-weight: 600; }}
.decision-matrix .matrix-empty {{ color: var(--muted); }}
.matrix-tag {{ border: none; font-family: inherit; cursor: pointer; transition: transform 120ms ease, box-shadow 120ms ease; }}
.matrix-tag:hover, .matrix-tag:focus-visible {{ transform: translateY(-1px); box-shadow: 0 3px 10px rgba(26, 36, 48, 0.22); outline: 2px solid var(--accent); outline-offset: 2px; }}
.matrix-floating-tip {{ position: fixed; inset: auto; margin: 0; z-index: 2000; width: min(390px, calc(100vw - 24px)); background: var(--card); color: var(--ink); border: 1px solid #c9bfa9; border-top: 3px solid var(--accent); border-radius: 10px; padding: 12px 14px; box-shadow: 0 12px 28px rgba(26, 36, 48, 0.2); font-size: 0.83rem; line-height: 1.45; text-align: left; }}
.matrix-floating-tip[hidden] {{ display: none; }}
.matrix-floating-tip .tip-header {{ display: flex; justify-content: space-between; align-items: center; gap: 10px; margin-bottom: 4px; flex-wrap: wrap; }}
.matrix-floating-tip .tip-meta {{ font-size: 0.77rem; color: var(--muted); margin-bottom: 9px; padding-bottom: 7px; border-bottom: 1px solid var(--border); }}
.matrix-floating-tip .tip-section {{ margin-top: 8px; }}
.matrix-floating-tip .tip-sec-label {{ font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.05em; color: var(--accent); font-weight: 700; margin-bottom: 4px; }}
.matrix-floating-tip .tip-other-deltas {{ margin-top: 4px; color: var(--muted); }}
.matrix-floating-tip .tip-summary {{ margin: 0 0 6px; font-size: 0.82rem; color: var(--ink); }}
.matrix-floating-tip .cond-list {{ margin: 4px 0 0; padding-left: 16px; font-size: 0.8rem; color: var(--muted); }}
@media (prefers-reduced-motion: reduce) {{ .matrix-tag, .decision-matrix .matrix-cell {{ transition: none; }} .matrix-tag:hover, .matrix-tag:focus-visible {{ transform: none; }} }}
.chart-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(400px, 1fr)); gap: 20px; }}
.chart-box {{ background: #faf7f1; border: 1px solid var(--border); border-radius: 8px; padding: 14px; min-height: 310px; }}
.filters {{ display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 14px; }}
.filters select, .filters input {{ padding: 7px 10px; border: 1px solid var(--border); border-radius: 6px; background: #fff; font-family: inherit; }}
.q-card {{ border: 1px solid var(--border); border-radius: 8px; padding: 16px; margin-bottom: 14px; background: #fcfaf5; }}
.q-meta {{ display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 8px; }}
.pill {{ background: #efeae0; border: 1px solid var(--border); border-radius: 999px; padding: 2px 9px; font-size: 0.76rem; font-family: 'JetBrains Mono', monospace; }}
.q-title {{ margin: 4px 0 10px; font-size: 1.02rem; }}
.ref-box {{ background: #f1ede4; border-left: 3px solid var(--accent); padding: 10px 12px; border-radius: 6px; font-size: 0.87rem; margin-bottom: 12px; }}
.diff-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(290px, 1fr)); gap: 12px; }}
.diff-col {{ background: #fff; border: 1px solid var(--border); border-radius: 8px; padding: 12px; }}
.diff-head {{ display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 6px; }}
.oc-badge {{ color: #fff; padding: 2px 8px; border-radius: 999px; font-size: 0.72rem; font-weight: 600; }}
.score-strip {{ font-size: 0.8rem; background: #f6f4ef; padding: 5px 8px; border-radius: 5px; margin-bottom: 8px; }}
.ans-body {{ font-size: 0.86rem; line-height: 1.45; white-space: pre-wrap; margin: 0 0 8px; }}
.code-box {{ background: var(--code-bg); color: #e2e8f0; padding: 10px; border-radius: 6px; overflow-x: auto; font-family: 'JetBrains Mono', monospace; font-size: 0.78rem; }}
.think-box {{ background: #f5f3ff; border: 1px solid #ddd6fe; color: #3b0764; padding: 10px; border-radius: 6px; overflow-x: auto; font-family: 'DM Sans', system-ui, sans-serif; font-size: 0.82rem; white-space: pre-wrap; word-break: break-word; }}
.err-box {{ background: #fff1f2; border: 1px solid #fecdd3; color: #9f1239; padding: 7px 10px; border-radius: 6px; font-size: 0.82rem; margin: 0 0 8px; word-break: break-word; }}
.prompt-card {{ border-left: 4px solid var(--accent); }}
.prompt-box {{ margin: 0; padding: 14px 16px; background: #faf7f1; border: 1px solid var(--border); border-radius: 8px; font-family: 'DM Sans', system-ui, sans-serif; font-size: 0.94rem; line-height: 1.55; white-space: pre-wrap; word-break: break-word; color: var(--ink); }}
.comp-dot {{ display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 7px; vertical-align: middle; }}
@media (max-width: 900px) {{ .layout {{ grid-template-columns: 1fr; }} .ve-nav {{ position: static; }} }}
</style>
</head>
<body>
<div class="layout">
  <nav class="ve-nav">
    <h4>GeoSTARS Benchmark</h4>
    <a href="#sec-prompt">Generation Prompt</a>
    <a href="#sec-matrix">Arm Decision Matrix (R7)</a>
    <a href="#sec-arms">Per-Arm Scorecard</a>
    <a href="#sec-timings">Execution Timing</a>
    <a href="#sec-charts">Ablation &amp; Radar Charts</a>
    <a href="#sec-gen">In-Corpus vs. OOD &amp; Domains</a>
    <a href="#sec-outcomes">R4 Outcomes &amp; Pareto</a>
    {"<a href='#sec-codegen'>GEE Final-Script Audit</a>" if code_arms else ""}
    {"<a href='#sec-trace'>Execution Trace &amp; Errors</a>" if trace_section_html else ""}
    <a href="#sec-diff">Per-Question Diff Explorer</a>
    <hr style="border:none;border-top:1px solid var(--border);margin:12px 0">
    {f"<a href='{_esc(trace_href)}'>Execution Trace JSON</a>" if trace_href else ""}
    <a href="{_esc(index_href)}">Asset Directory (index.html)</a>
  </nav>

  <main>
    <header class="hero">
      <div class="kicker">GeoSTARS EOQA Evaluation · Unified R1&ndash;R7 Decision Scorecard</div>
      <h1>ESA EVE Modality &amp; Peer Benchmark Report</h1>
      <div class="muted">
        Benchmark ID: <code>{_esc(summary.benchmark_id)}</code> ·
        Split: <code>{_esc(summary.split_id)}</code> ({summary.total_questions} questions) ·
        Mode: {"Reference-grounded" if summary.has_reference_answers else "Reference-free triangulation"}
      </div>
    </header>

    {prompt_section_html}

    <section class="kpi-strip">
      <div class="kpi"><div class="label">Questions</div><div class="val">{summary.total_questions}</div></div>
      <div class="kpi"><div class="label">Arms Evaluated</div><div class="val">{len(summary.arms)}</div></div>
      <div class="kpi"><div class="label">Arm Comparisons</div><div class="val">{len(summary.arm_comparisons)}</div></div>
      <div class="kpi" style="border-left-color:#0891b2"><div class="label">Total Runtime</div><div class="val">{_esc(runtime_kpi_val)}</div></div>
      <div class="kpi" style="border-left-color:#15803d"><div class="label">R7 Clear Advantage</div><div class="val">{verdict_counts["clear_advantage"]}</div></div>
      <div class="kpi" style="border-left-color:#b45309"><div class="label">R7 Niche Advantage</div><div class="val">{verdict_counts["niche_advantage"]}</div></div>
      <div class="kpi" style="border-left-color:#be123c"><div class="label">R7 Not Worthwhile</div><div class="val">{verdict_counts["not_worthwhile"]}</div></div>
    </section>

    <section id="sec-matrix" class="card">
      <h2>Arm Decision Matrix (R7)</h2>
      <p class="matrix-explainer">
        <strong>How to read this matrix:</strong> Each cell compares the <strong>row arm (<code>Arm A</code>)</strong>
        against the <strong>column arm (<code>Arm B</code>)</strong> under the <code>R7</code> Worthwhile Verdict
        (<code>Arm A &minus; Arm B</code>). For instance, if row <code>eve_llm_instruct</code> / column
        <code>eve_rag_instruct</code> has value <strong>Clear Advantage</strong>, it means
        <code>eve_llm_instruct</code> is clearly preferred to <code>eve_rag_instruct</code> (whereas
        <strong>Not Worthwhile</strong> means the row arm underperforms the column arm). Hover over or focus any tag
        to inspect the <code>Paired &Delta; [95% CI]</code> metrics and <code>R7</code> verdict conditions;
        <code>&mdash;</code> marks self-comparisons or uncompared pairs.
      </p>
      {matrix_table_html}
    </section>

    <section id="sec-arms" class="card">
      <h2>Per-Arm Rubric &amp; Operational Efficiency Summary</h2>
      <table>
        <thead>
          <tr><th>Arm / Snapshot</th><th>n</th><th>R1</th><th>R2</th><th>R3</th><th>R4</th><th>R5</th><th>R6</th><th>Latency p50 / p95</th><th>Mean Tokens</th><th>Paper Hit</th><th>Exec OK</th></tr>
        </thead>
        <tbody>{"".join(arm_rows)}</tbody>
      </table>
    </section>

    {timings_section_html}

    <section id="sec-charts" class="card">
      <h2>6-Rubric Profile &amp; Pairwise Arm Deltas</h2>
      <div class="chart-grid">
        <div class="chart-box"><canvas id="chart-radar"></canvas></div>
        <div class="chart-box"><canvas id="chart-deltas"></canvas></div>
      </div>
    </section>

    <section id="sec-gen" class="card">
      <h2>R5 Generalization: In-Corpus vs. OOD &amp; Domain Heatmap</h2>
      <div class="chart-box" style="margin-bottom:18px"><canvas id="chart-gen"></canvas></div>
      <table>
        <thead><tr><th>EO Domain</th>{dom_head}</tr></thead>
        <tbody>{"".join(dom_rows)}</tbody>
      </table>
    </section>

    <section id="sec-outcomes" class="card">
      <h2>R4 Outcome Categories &amp; R1-vs-R6 Efficiency Pareto</h2>
      <div class="chart-grid">
        <div class="chart-box"><canvas id="chart-outcomes"></canvas></div>
        <div class="chart-box"><canvas id="chart-pareto"></canvas></div>
      </div>
    </section>

    {codegen_html}

    {trace_section_html}

    <section id="sec-diff" class="card">
      <h2>Side-by-Side Per-Question Diff Explorer</h2>
      <div class="filters">
        <select id="f-domain"><option value="">All Domains</option>{domain_options}</select>
        <select id="f-col"><option value="">All Collections</option><option value="eve_jan2026">eve_jan2026</option><option value="websearch">websearch</option><option value="user_custom">user_custom</option></select>
        <select id="f-idx"><option value="">Any Index Presence</option><option value="in_index">in_eve_index</option><option value="out_of_index">out_of_index</option></select>
        <input id="f-search" type="search" placeholder="Filter question text or outcome...">
      </div>
      <div id="explorer-list">{"".join(explorer_cards)}</div>
    </section>
  </main>
</div>

<div id="matrix-floating-tip" class="matrix-floating-tip" role="tooltip" popover="manual" hidden></div>

<script type="application/json" id="eobench-chart-data">{_safe_json_script(chart_payload)}</script>
<script>
(function() {{
  const data = JSON.parse(document.getElementById('eobench-chart-data').textContent);
  if (typeof Chart !== 'undefined') {{
    new Chart(document.getElementById('chart-radar'), {{
      type: 'radar', data: data.radar,
      options: {{ responsive: true, scales: {{ r: {{ min: 0, max: 5, ticks: {{ stepSize: 1 }} }} }} }}
    }});
    if (data.armDeltas.labels.length) {{
      new Chart(document.getElementById('chart-deltas'), {{
        type: 'bar', data: data.armDeltas,
        options: {{ responsive: true, plugins: {{ title: {{ display: true, text: 'Paired Δ (Arm A - Arm B)' }} }} }}
      }});
    }}
    new Chart(document.getElementById('chart-gen'), {{
      type: 'bar', data: data.generalization,
      options: {{ responsive: true, scales: {{ y: {{ min: 0, max: 5 }} }}, plugins: {{ title: {{ display: true, text: 'R1 Accuracy Across Corpus & Index Strata' }} }} }}
    }});
    new Chart(document.getElementById('chart-outcomes'), {{
      type: 'bar', data: data.outcomes,
      options: {{ responsive: true, scales: {{ x: {{ stacked: true }}, y: {{ stacked: true, max: 100 }} }}, plugins: {{ title: {{ display: true, text: 'R4 Outcome Distribution (%)' }} }} }}
    }});
    new Chart(document.getElementById('chart-pareto'), {{
      type: 'bubble', data: data.pareto,
      options: {{ responsive: true, scales: {{ x: {{ min: 0, max: 5, title: {{ display: true, text: 'R6 Operational Efficiency' }} }}, y: {{ min: 0, max: 5, title: {{ display: true, text: 'R1 Accuracy' }} }} }}, plugins: {{ title: {{ display: true, text: 'Accuracy vs. Efficiency Pareto (Bubble = R4 Trust)' }} }} }}
    }});
    const timingEl = document.getElementById('chart-timings');
    if (timingEl && data.timings && data.timings.labels.length) {{
      new Chart(timingEl, {{
        type: 'bar', data: data.timings,
        options: {{ indexAxis: 'y', responsive: true, plugins: {{ legend: {{ display: false }}, title: {{ display: true, text: 'Execution Time by Component (seconds)' }} }}, scales: {{ x: {{ beginAtZero: true, title: {{ display: true, text: 'Seconds' }} }} }} }}
      }});
    }}
  }}
  const fDom = document.getElementById('f-domain');
  const fCol = document.getElementById('f-col');
  const fIdx = document.getElementById('f-idx');
  const fSearch = document.getElementById('f-search');
  function applyFilters() {{
    const d = fDom.value, c = fCol.value, ix = fIdx.value, q = fSearch.value.toLowerCase();
    document.querySelectorAll('.q-card').forEach(el => {{
      const ok = (!d || el.dataset.domain === d)
        && (!c || el.dataset.collection === c)
        && (!ix || el.dataset.index === ix)
        && (!q || el.textContent.toLowerCase().includes(q) || el.dataset.outcomes.includes(q));
      el.style.display = ok ? '' : 'none';
    }});
  }}
  [fDom, fCol, fIdx, fSearch].forEach(el => el.addEventListener('input', applyFilters));

  // Viewport-clamped hover / focus / tap popover for Arm Decision Matrix (R7) tags
  const floatingTip = document.getElementById('matrix-floating-tip');
  if (floatingTip) {{
    let activeTrigger = null;
    let pinnedTrigger = null;
    let hideTimer = null;
    const supportsPopover = typeof floatingTip.showPopover === 'function';

    function clearHideTimer() {{
      if (hideTimer !== null) {{
        window.clearTimeout(hideTimer);
        hideTimer = null;
      }}
    }}

    function closeTip() {{
      clearHideTimer();
      activeTrigger = null;
      pinnedTrigger = null;
      if (supportsPopover) {{
        try {{ floatingTip.hidePopover(); }} catch (_e) {{}}
      }}
      floatingTip.hidden = true;
    }}

    function positionTip(trigger) {{
      const rect = trigger.getBoundingClientRect();
      const tipRect = floatingTip.getBoundingClientRect();
      const margin = 12;
      let top = rect.bottom + 8;
      if (top + tipRect.height > window.innerHeight - margin) {{
        const above = rect.top - tipRect.height - 8;
        top = above >= margin ? above : Math.max(margin, window.innerHeight - tipRect.height - margin);
      }}
      let left = rect.left + (rect.width - tipRect.width) / 2;
      left = Math.max(margin, Math.min(left, window.innerWidth - tipRect.width - margin));
      floatingTip.style.top = Math.round(top) + 'px';
      floatingTip.style.left = Math.round(left) + 'px';
    }}

    function openTip(trigger) {{
      clearHideTimer();
      const srcId = trigger.getAttribute('data-tip-id');
      const src = srcId ? document.getElementById(srcId) : null;
      if (!src) return;
      activeTrigger = trigger;
      floatingTip.replaceChildren(...Array.from(src.childNodes).map(n => n.cloneNode(true)));
      floatingTip.hidden = false;
      if (supportsPopover && !floatingTip.matches(':popover-open')) {{
        try {{ floatingTip.showPopover(); }} catch (_e) {{}}
      }}
      positionTip(trigger);
    }}

    function scheduleClose() {{
      clearHideTimer();
      if (pinnedTrigger) return;
      hideTimer = window.setTimeout(() => {{
        if (!pinnedTrigger) closeTip();
      }}, 140);
    }}

    document.querySelectorAll('.matrix-tag').forEach(btn => {{
      btn.addEventListener('mouseenter', () => {{
        if (!pinnedTrigger || pinnedTrigger === btn) openTip(btn);
      }});
      btn.addEventListener('mouseleave', scheduleClose);
      btn.addEventListener('focus', () => openTip(btn));
      btn.addEventListener('blur', () => {{
        if (pinnedTrigger !== btn) scheduleClose();
      }});
      btn.addEventListener('click', ev => {{
        ev.stopPropagation();
        if (pinnedTrigger === btn) {{
          closeTip();
        }} else {{
          pinnedTrigger = btn;
          openTip(btn);
        }}
      }});
    }});

    floatingTip.addEventListener('mouseenter', clearHideTimer);
    floatingTip.addEventListener('mouseleave', scheduleClose);
    document.addEventListener('click', ev => {{
      if (pinnedTrigger && !floatingTip.contains(ev.target) && !pinnedTrigger.contains(ev.target)) {{
        closeTip();
      }}
    }});
    document.addEventListener('keydown', ev => {{
      if (ev.key === 'Escape' && activeTrigger) closeTip();
    }});
    window.addEventListener('scroll', () => {{
      if (activeTrigger) positionTip(activeTrigger);
    }}, true);
    window.addEventListener('resize', () => {{
      if (activeTrigger) positionTip(activeTrigger);
    }});
  }}
}})();
</script>
</body>
</html>
"""


def render_benchmark_index_html(
    output_dir: Path,
    summary: BenchmarkSummary,
    *,
    split: SplitManifest | None = None,
    generation_prompt: str | None = None,
    extra_timings: Sequence[StageTiming] = (),
    report_filename: str = "benchmark_report.html",
    trace: BenchmarkTrace | None = None,
    trace_href: str | None = None,
) -> str:
    """Render an offline editorial ``index.html`` asset directory for the benchmark output folder."""
    eff_prompt = _resolve_generation_prompt(
        summary, split=split, generation_prompt=generation_prompt
    )
    timings = _combine_timings(summary, extra_timings)
    comp_rows, total_runtime_s = _aggregate_timings_by_component(timings)

    files = sorted(
        p
        for p in output_dir.rglob("*")
        if p.is_file()
        and p.name != "index.html"
        and not any(part.startswith(".") for part in p.relative_to(output_dir).parts)
    )
    rows = []
    for f in files:
        rel = f.relative_to(output_dir).as_posix()
        size_kb = f.stat().st_size / 1024.0
        rows.append(
            f"<tr><td><a href='{_esc(rel)}'><code>{_esc(rel)}</code></a></td>"
            f"<td>{_esc(f.suffix or 'file')}</td><td>{size_kb:.1f} KB</td></tr>"
        )

    prompt_html = (
        "<div class='prompt-callout'>"
        "<div class='callout-label'>Generation Prompt</div>"
        + (
            f"<pre class='prompt-pre'>{_esc(eff_prompt)}</pre>"
            if eff_prompt
            else "<div class='muted'><em>Not recorded.</em></div>"
        )
        + "</div>"
    )
    timing_pills = "".join(
        f"<span class='t-pill'><strong>{_esc(r['component'])}</strong>: "
        f"{_esc(_format_duration(r['duration_s']))} ({r['share_pct']:.0f}%)</span>"
        for r in comp_rows
    )
    timing_html = (
        "<div class='timing-bar'>"
        f"<span class='t-pill total'><strong>Total Runtime</strong>: {_esc(_format_duration(total_runtime_s))}</span>"
        f"{timing_pills}</div>"
        if timings
        else ""
    )
    trace_pills_html = ""
    if trace is not None:
        st = trace.stats
        trace_pills_html = (
            "<div class='timing-bar'>"
            f"<span class='t-pill' style='background:#f5f3ff;border-color:#c4b5fd;color:#4c1d95'>"
            f"<strong>Trace Events</strong>: {st.total_events}</span>"
            f"<span class='t-pill'><strong>LLM Calls</strong>: {st.total_llm_calls}</span>"
            f"<span class='t-pill'><strong>Thinking</strong>: {st.total_thinking_events}</span>"
            f"<span class='t-pill'><strong>Retries</strong>: {st.total_retries}</span>"
            f"<span class='t-pill'><strong>Errors</strong>: {st.total_errors}</span>"
            "</div>"
        )
    trace_cta = (
        f"  <a class=\"cta\" style=\"background:#6d28d9\" href=\"{_esc(trace_href)}\">Execution Trace JSON</a>\n"
        if trace_href
        else ""
    )

    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Benchmark Asset Index — {_esc(summary.benchmark_id)}</title>
<style>
body {{ margin:0; padding:32px; font-family: system-ui, sans-serif; background:#f6f4ef; color:#1a2430; }}
.wrap {{ max-width:980px; margin:0 auto; background:#fffdf8; border:1px solid #ddd6c7; border-top:4px solid #0369a1; border-radius:10px; padding:24px 28px; }}
table {{ width:100%; border-collapse:collapse; margin-top:16px; }}
th, td {{ padding:9px 10px; border-bottom:1px solid #ddd6c7; text-align:left; }}
th {{ background:#f1ede4; }}
a {{ color:#0369a1; text-decoration:none; }} a:hover {{ text-decoration:underline; }}
.muted {{ color:#5b6775; }}
.cta {{ display:inline-block; margin:10px 10px 10px 0; padding:8px 14px; background:#0369a1; color:#fff; border-radius:6px; font-weight:600; }}
.prompt-callout {{ margin:14px 0; padding:12px 14px; background:#faf7f1; border:1px solid #ddd6c7; border-left:4px solid #0369a1; border-radius:6px; }}
.callout-label {{ font-size:0.75rem; text-transform:uppercase; letter-spacing:0.06em; color:#0369a1; font-weight:700; margin-bottom:6px; }}
.prompt-pre {{ margin:0; font-family:inherit; font-size:0.9rem; line-height:1.5; white-space:pre-wrap; word-break:break-word; }}
.timing-bar {{ display:flex; flex-wrap:wrap; gap:8px; margin:12px 0 6px; }}
.t-pill {{ background:#efeae0; border:1px solid #ddd6c7; border-radius:999px; padding:4px 10px; font-size:0.8rem; }}
.t-pill.total {{ background:#e0f2fe; border-color:#7dd3fc; color:#0c4a6e; }}
</style></head><body><div class="wrap">
<h1>GeoSTARS EOQA Benchmark Asset Directory</h1>
<p>Benchmark: <code>{_esc(summary.benchmark_id)}</code> · Split: <code>{_esc(summary.split_id)}</code> ({summary.total_questions} questions)</p>
{prompt_html}
{timing_html}
{trace_pills_html}
<div>
  <a class="cta" href="{_esc(report_filename)}">Open Benchmark Dashboard</a>
{trace_cta}  <a class="cta" style="background:#3f6212" href="summary_tables.md">Markdown / LaTeX Tables</a>
  <a class="cta" style="background:#5b6775" href="summary_scores.csv">Download Scores CSV</a>
</div>
<table><thead><tr><th>Asset Path</th><th>Type</th><th>Size</th></tr></thead>
<tbody>{"".join(rows)}</tbody></table>
</div></body></html>
"""


def write_benchmark_bundle(
    summary: BenchmarkSummary,
    *,
    output_dir: str | Path,
    split: SplitManifest | None = None,
    responses: Sequence[ArmResponse] = (),
    generation_prompt: str | None = None,
    extra_timings: Sequence[StageTiming] = (),
    report_filename: str = "benchmark_report.html",
    trace_output_path: str | Path | None = None,
    trace_events: Sequence[TraceEvent] = (),
    snapshots: Sequence[SystemSnapshot] = (),
    judgements_payload: Mapping[str, Any] | None = None,
    blind_key: Mapping[str, Any] | None = None,
    trace_source_files: Sequence[str] = (),
) -> dict[str, str]:
    """Write HTML dashboard, adjacent ``*_trace.json``, CSV, Markdown/LaTeX, and ``index.html``."""
    out = ensure_host_writable_dir(Path(output_dir))
    report_path = out / report_filename
    trace_path = (
        Path(trace_output_path)
        if trace_output_path is not None
        else default_trace_path_for_report(report_path)
    )
    csv_path = out / "summary_scores.csv"
    md_path = out / "summary_tables.md"
    index_path = out / "index.html"

    eff_prompt = _resolve_generation_prompt(
        summary, split=split, generation_prompt=generation_prompt
    )
    try:
        trace_href = Path(os.path.relpath(trace_path, out)).as_posix()
    except ValueError:
        trace_href = trace_path.name

    trace_doc = build_benchmark_trace(
        summary=summary,
        split=split,
        responses=responses,
        snapshots=snapshots,
        trace_events=trace_events,
        stage_timings=extra_timings,
        judgements_payload=judgements_payload,
        blind_key=blind_key,
        report_file=report_path.name,
        generation_prompt=eff_prompt,
        source_files=trace_source_files,
    )
    write_benchmark_trace(trace_doc, trace_path)

    atomic_write_text(
        report_path,
        render_benchmark_report_html(
            summary,
            split=split,
            responses=responses,
            generation_prompt=eff_prompt,
            extra_timings=extra_timings,
            trace=trace_doc,
            trace_href=trace_href,
        ),
    )
    atomic_write_text(csv_path, export_summary_csv(summary, split=split))
    atomic_write_text(
        md_path,
        export_summary_markdown_and_latex(
            summary,
            split=split,
            generation_prompt=eff_prompt,
            extra_timings=extra_timings,
            trace=trace_doc,
            trace_href=trace_href,
        ),
    )
    atomic_write_text(
        index_path,
        render_benchmark_index_html(
            out,
            summary,
            split=split,
            generation_prompt=eff_prompt,
            extra_timings=extra_timings,
            report_filename=report_path.name,
            trace=trace_doc,
            trace_href=trace_href,
        ),
    )
    return {
        "benchmark_report_html": str(report_path),
        "benchmark_report_trace_json": str(trace_path),
        "summary_scores_csv": str(csv_path),
        "summary_tables_md": str(md_path),
        "index_html": str(index_path),
    }
