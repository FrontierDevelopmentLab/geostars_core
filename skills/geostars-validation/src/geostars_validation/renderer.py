"""Self-contained, live-updating HTML progress report renderer for GeoSTARS validation."""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any

from geostars_core.core.errors import PipelineError
from geostars_core.pipelines.structured_output import parse_result_xml
from geostars_core.validation import Severity, ValidationFinding, ValidationStatus
from geostars_validation.state import LiveValidationState, StepExecutionState, atomic_write_text

_MERMAID_CDN = "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs"


def render_validation_html(state: LiveValidationState) -> str:
    """Render ``LiveValidationState`` into a self-contained, XSS-safe HTML document."""
    steps = state.ordered_steps()
    total_steps = len(steps) or 7
    completed_steps = sum(1 for st in steps if st.run_state == "completed")
    running_step = next((st for st in steps if st.run_state == "running"), None)
    pct = round((completed_steps / total_steps) * 100)

    all_findings = _collect_all_findings(steps)
    crit_count = sum(1 for f in all_findings if f.severity == Severity.CRITICAL)
    warn_count = sum(1 for f in all_findings if f.severity == Severity.WARNING)
    info_count = sum(1 for f in all_findings if f.severity == Severity.INFO)

    is_running = state.run_status == "running"
    refresh_meta = (
        f'<meta http-equiv="refresh" content="{state.refresh_seconds}">'
        if is_running and state.refresh_seconds > 0
        else ""
    )

    overall_label = (
        "IN PROGRESS"
        if is_running
        else (state.overall_status.value.upper() if state.overall_status else "SKIP")
    )
    overall_cls = (
        "status-running"
        if is_running
        else _status_css_class(state.overall_status or ValidationStatus.SKIP)
    )

    live_pill = (
        f'<span class="live-pill"><span class="pulse-dot"></span>'
        f"LIVE &bull; Running Step {running_step.order}/{total_steps} "
        f"({_esc(running_step.title)}) &bull; auto-refreshing every {state.refresh_seconds}s</span>"
        if is_running and running_step is not None
        else (
            f'<span class="live-pill"><span class="pulse-dot"></span>'
            f"LIVE &bull; {completed_steps}/{total_steps} steps completed "
            f"&bull; auto-refreshing every {state.refresh_seconds}s</span>"
            if is_running
            else '<span class="done-pill">FINALIZED REPORT</span>'
        )
    )

    stepper_html = "".join(_render_stepper_item(st) for st in steps)
    context_html = _render_context_section(state)
    graph_html = _render_graph_section(state)
    step_cards_html = "".join(_render_step_card(st) for st in steps)
    findings_html = _render_consolidated_findings(all_findings)
    raw_json = json.dumps(state.to_pipeline_result().to_pipeline_dict(), indent=2)

    completed_fragment = (
        f" &bull; Completed: <span>{_esc(state.completed_at)}</span>"
        if state.completed_at
        else ""
    )
    summary_line = (
        f'<p class="exec-summary">{_esc(state.summary)}</p>'
        if state.summary
        else ""
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  {refresh_meta}
  <title>GeoSTARS Validation Report &mdash; {_esc(state.question_id)}</title>
  <style>
{_CSS}
  </style>
</head>
<body>
  <div class="container">
    <header class="hero">
      <div class="hero-top">
        <div>
          <div class="eyebrow">GeoSTARS Earth Observation Validation Pipeline</div>
          <h1>Question <code>{_esc(state.question_id)}</code></h1>
          <div class="meta-line">
            Started: <span>{_esc(state.created_at)}</span> &bull;
            Last updated: <span>{_esc(state.updated_at)}</span>{completed_fragment}
          </div>
        </div>
        <div class="hero-badges">
          {live_pill}
          <span class="verdict-badge {overall_cls}">{_esc(overall_label)}</span>
        </div>
      </div>
      {summary_line}
      <div class="progress-wrap" aria-label="Validation progress">
        <div class="progress-header">
          <span>Pipeline Progress</span>
          <strong>{completed_steps} / {total_steps} steps ({pct}%)</strong>
        </div>
        <div class="progress-track">
          <div class="progress-fill {overall_cls}" style="width: {pct}%;"></div>
        </div>
      </div>
      <div class="kpi-grid">
        <div class="kpi-card">
          <div class="kpi-label">Completed Steps</div>
          <div class="kpi-value">{completed_steps}/{total_steps}</div>
        </div>
        <div class="kpi-card kpi-crit">
          <div class="kpi-label">Critical Findings</div>
          <div class="kpi-value">{crit_count}</div>
        </div>
        <div class="kpi-card kpi-warn">
          <div class="kpi-label">Warnings</div>
          <div class="kpi-value">{warn_count}</div>
        </div>
        <div class="kpi-card kpi-info">
          <div class="kpi-label">Info Checks</div>
          <div class="kpi-value">{info_count}</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">DAG Corrections</div>
          <div class="kpi-value">{len(state.correction_timeline)}</div>
        </div>
      </div>
    </header>

    <section class="card">
      <h2>Validation Pipeline Overview (Steps 1&ndash;7)</h2>
      <div class="stepper">
        {stepper_html}
      </div>
    </section>

    {context_html}
    {graph_html}

    <section class="steps-section">
      <h2>Detailed Step Reports</h2>
      {step_cards_html}
    </section>

    {findings_html}

    <section class="card">
      <details>
        <summary>
          <strong>Raw Validation Result JSON</strong> (<code>validation_result.json</code>)
        </summary>
        <pre class="code-block">{_esc(raw_json)}</pre>
      </details>
    </section>

    <footer class="footer">
      Generated by <code>geostars-validation</code> &bull; GeoSTARS Core Framework
    </footer>
  </div>

  <script>
    function filterFindings(sev, btn) {{
      document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      document.querySelectorAll('#all-findings-body tr[data-severity]').forEach(row => {{
        row.style.display = (sev === 'all' || row.dataset.severity === sev) ? '' : 'none';
      }});
    }}
  </script>
  <script type="module">
    try {{
      const {{ default: mermaid }} = await import("{_MERMAID_CDN}");
      mermaid.initialize({{ startOnLoad: false, theme: "default", securityLevel: "strict" }});
      await mermaid.run({{ querySelector: ".mermaid" }});
    }} catch (_err) {{
      // Offline fallback: <pre class="mermaid"> displays clean raw Mermaid syntax.
    }}
  </script>
</body>
</html>
"""


def write_validation_html(state: LiveValidationState, output_path: Path) -> Path:
    """Render and atomically write the live HTML report to ``output_path``."""
    rendered = render_validation_html(state)
    atomic_write_text(output_path, rendered)
    return output_path


def _esc(value: Any) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def _status_css_class(status: ValidationStatus | None) -> str:
    if status == ValidationStatus.PASS:
        return "status-pass"
    if status == ValidationStatus.WARN:
        return "status-warn"
    if status in {ValidationStatus.FAIL, ValidationStatus.ERROR}:
        return "status-fail"
    return "status-skip"


def _severity_css_class(severity: Severity) -> str:
    if severity == Severity.CRITICAL:
        return "sev-critical"
    if severity == Severity.WARNING:
        return "sev-warning"
    return "sev-info"


def _step_badge(st: StepExecutionState) -> tuple[str, str]:
    if st.run_state == "running":
        return "RUNNING", "status-running"
    if st.run_state == "pending" or st.status is None:
        return "PENDING", "status-pending"
    return st.status.value.upper(), _status_css_class(st.status)


def _collect_all_findings(steps: list[StepExecutionState]) -> list[ValidationFinding]:
    collected: list[ValidationFinding] = []
    for st in steps:
        if st.result is not None:
            collected.extend(st.result.findings)
    return collected


def _render_stepper_item(st: StepExecutionState) -> str:
    label, css = _step_badge(st)
    dur = f"{st.duration_seconds:.2f}s" if st.duration_seconds is not None else "&mdash;"
    finding_count = len(st.result.findings) if st.result is not None else 0
    return (
        f'<a class="step-pill {css}" href="#step-{_esc(st.step)}">'
        f'<div class="step-pill-num">Step {st.order}</div>'
        f'<div class="step-pill-title">{_esc(st.title)}</div>'
        f'<div class="step-pill-meta">'
        f'<span class="badge {css}">{_esc(label)}</span>'
        f'<span class="muted">{finding_count} check(s) &bull; {dur}</span>'
        f"</div>"
        f"</a>"
    )


def _render_context_section(state: LiveValidationState) -> str:
    answer_block = '<p class="muted">No candidate answer provided.</p>'
    if state.answer_text:
        xml_table = _render_structured_results_table(state.answer_text)
        answer_block = (
            f"{xml_table}"
            f"<details{' open' if not xml_table else ''}>"
            f"<summary>Raw Candidate Answer</summary>"
            f'<pre class="code-block">{_esc(state.answer_text)}</pre>'
            f"</details>"
        )

    gt_block = ""
    if state.ground_truth:
        gt_json = json.dumps(state.ground_truth, indent=2)
        gt_block = (
            "<details>"
            "<summary><strong>Reference Ground Truth</strong></summary>"
            f'<pre class="code-block">{_esc(gt_json)}</pre>'
            "</details>"
        )

    code_block = ""
    if state.code:
        code_block = (
            "<details>"
            "<summary><strong>Pipeline Code</strong></summary>"
            f'<pre class="code-block">{_esc(state.code)}</pre>'
            "</details>"
        )

    return f"""
    <section class="card">
      <h2>Question &amp; Candidate Answer</h2>
      <div class="question-box">{_esc(state.question)}</div>
      <div class="sub-block">
        <h3>Candidate Answer</h3>
        {answer_block}
      </div>
      {gt_block}
      {code_block}
    </section>
    """


def _render_structured_results_table(answer_text: str) -> str:
    if "<RESULT>" not in answer_text:
        return ""
    try:
        items = parse_result_xml(answer_text)
    except PipelineError:
        return ""
    if not items:
        return ""
    rows = "".join(
        f"<tr><td><code>{_esc(it.variable_name)}</code></td>"
        f"<td><strong>{_esc(it.value)}</strong></td>"
        f"<td>{_esc(it.units or '—')}</td></tr>"
        for it in items
    )
    return (
        '<table class="data-table">'
        "<thead><tr><th>Variable</th><th>Value</th><th>Units</th></tr></thead>"
        f"<tbody>{rows}</tbody></table>"
    )


def _render_graph_section(state: LiveValidationState) -> str:
    if not state.original_graph and not state.final_graph:
        return (
            '<section class="card"><h2>Execution Graph (Mermaid DAG)</h2>'
            '<p class="muted">No Mermaid execution graph was supplied.</p></section>'
        )

    has_correction = bool(
        state.original_graph
        and state.final_graph
        and state.final_graph.strip() != state.original_graph.strip()
    )
    if has_correction:
        diagrams = (
            '<div class="graph-grid">'
            '<div class="graph-pane"><h3>Original DAG</h3>'
            f'<pre class="mermaid">{_esc(state.original_graph)}</pre></div>'
            '<div class="graph-pane"><h3>Corrected DAG</h3>'
            f'<pre class="mermaid">{_esc(state.final_graph)}</pre></div>'
            "</div>"
        )
    else:
        graph_src = state.final_graph or state.original_graph or ""
        diagrams = f'<div class="graph-pane"><pre class="mermaid">{_esc(graph_src)}</pre></div>'

    timeline_html = ""
    if state.correction_timeline:
        t_rows = "".join(
            f"<tr><td>Round {ev.round}</td><td><code>{_esc(ev.checker)}</code></td>"
            f"<td>{_esc(ev.issues or '—')}</td>"
            f'<td><span class="badge">{_esc(ev.outcome.upper())}</span></td>'
            f"<td>{_esc(ev.timestamp or '—')}</td></tr>"
            for ev in state.correction_timeline
        )
        timeline_html = (
            "<h3>DAG Correction Timeline</h3>"
            '<table class="data-table">'
            "<thead><tr><th>Round</th><th>Checker</th><th>Issues Addressed</th>"
            "<th>Outcome</th><th>Timestamp</th></tr></thead>"
            f"<tbody>{t_rows}</tbody></table>"
        )

    return f"""
    <section class="card">
      <h2>Execution Graph (Mermaid DAG)</h2>
      {diagrams}
      {timeline_html}
    </section>
    """


def _render_step_card(st: StepExecutionState) -> str:
    label, css = _step_badge(st)
    timing = []
    if st.started_at:
        timing.append(f"Started: {_esc(st.started_at)}")
    if st.finished_at:
        timing.append(f"Finished: {_esc(st.finished_at)}")
    if st.duration_seconds is not None:
        timing.append(f"Duration: {st.duration_seconds:.2f}s")
    timing_html = " &bull; ".join(timing) if timing else "Awaiting execution..."

    note_html = f'<p class="step-note">{_esc(st.note)}</p>' if st.note else ""

    body_html = ""
    if st.run_state == "pending":
        body_html = '<p class="muted">Pending execution in pipeline queue.</p>'
    elif st.run_state == "running":
        body_html = (
            '<div class="running-banner"><span class="pulse-dot"></span>'
            f"Executing <code>{_esc(st.server)}</code>...</div>"
        )
    elif st.result is not None:
        special = _render_step_special_panel(st.step, st.result.metadata)
        findings_tbl = _render_step_findings_table(st.result.findings)
        body_html = f"{special}{findings_tbl}"

    return f"""
    <article class="card step-card" id="step-{_esc(st.step)}">
      <div class="step-header">
        <div>
          <div class="step-kicker">Step {st.order} &bull; <code>{_esc(st.server)}</code></div>
          <h3>{_esc(st.title)}</h3>
          <div class="step-desc">{_esc(st.description)}</div>
        </div>
        <span class="badge badge-lg {css}">{_esc(label)}</span>
      </div>
      <div class="meta-line">{timing_html}</div>
      {note_html}
      {body_html}
    </article>
    """


def _render_step_special_panel(step: str, metadata: dict[str, Any]) -> str:
    if not metadata:
        return ""
    if step == "integrity":
        return _render_integrity_panel(metadata)
    if step == "sanity":
        return _render_sanity_panel(metadata)
    if step == "formulas":
        return _render_formulas_panel(metadata)
    if step == "replication":
        return _render_replication_panel(metadata)
    if step == "sensitivity":
        return _render_sensitivity_panel(metadata)
    return ""


def _render_integrity_panel(meta: dict[str, Any]) -> str:
    chips = [
        f'<span class="chip">Nodes: <strong>{_esc(meta.get("node_count", 0))}</strong></span>',
        f'<span class="chip">Edges: <strong>{_esc(meta.get("edge_count", 0))}</strong></span>',
        f'<span class="chip">Roots: <strong>{len(meta.get("root_nodes", []))}</strong></span>',
        f'<span class="chip">Leaves: <strong>{len(meta.get("leaf_nodes", []))}</strong></span>',
    ]
    datasets = meta.get("referenced_datasets") or []
    if datasets:
        ds_str = ", ".join(str(d) for d in datasets)
        chips.append(f'<span class="chip">Datasets: <code>{_esc(ds_str)}</code></span>')
    return f'<div class="chip-row">{"".join(chips)}</div>'


def _render_sanity_panel(meta: dict[str, Any]) -> str:
    checks = meta.get("dataset_checks") or []
    if not checks:
        return ""
    rows = []
    for item in checks:
        ds = _esc(item.get("dataset", ""))
        stac = _esc(str(item.get("stac_status", "skip")).upper())
        missing = ", ".join(str(b) for b in item.get("missing_bands", [])) or "None"
        avail_parts = []
        for av in item.get("availability", []):
            if "error" in av:
                avail_parts.append(f"{av.get('from')}..{av.get('to')}: error")
            else:
                avail_parts.append(
                    f"{av.get('from')}..{av.get('to')}: {av.get('image_count', 0)} img(s)"
                )
        avail_str = "; ".join(avail_parts) or "Skipped / N/A"
        rows.append(
            f"<tr><td><code>{ds}</code></td><td>{stac}</td>"
            f"<td>{_esc(missing)}</td><td>{_esc(avail_str)}</td></tr>"
        )
    return (
        '<table class="data-table">'
        "<thead><tr><th>Dataset</th><th>STAC Catalog</th><th>Missing Bands</th>"
        "<th>Imagery Availability</th></tr></thead>"
        f'<tbody>{"".join(rows)}</tbody></table>'
    )


def _render_formulas_panel(meta: dict[str, Any]) -> str:
    chips: list[str] = []
    indices = meta.get("detected_indices") or []
    chips.append(
        f'<span class="chip">Spectral Indices: <strong>'
        f'{_esc(", ".join(indices) if indices else "None")}</strong></span>'
    )
    units = meta.get("checked_unit_conversions") or []
    chips.append(
        f'<span class="chip">Unit Conversions Checked: <strong>'
        f'{_esc(", ".join(units) if units else "None")}</strong></span>'
    )
    arith = meta.get("arithmetic_expressions_checked", 0)
    chips.append(
        f'<span class="chip">Arithmetic Expressions Verified: <strong>{arith}</strong></span>'
    )
    return f'<div class="chip-row">{"".join(chips)}</div>'


def _render_replication_panel(meta: dict[str, Any]) -> str:
    blocks: list[str] = []

    truth_rows = meta.get("truth_table") or []
    if truth_rows:
        rows = "".join(
            f"<tr><td>{_esc(r.get('sub_question', '—'))}</td>"
            f"<td><code>{_esc(r.get('code', ''))}</code></td>"
            f"<td>{_esc(r.get('expected'))}</td>"
            f"<td>{_esc(r.get('gee_result'))}</td>"
            f"<td>{_esc(r.get('actual'))}</td>"
            f"<td><strong>{_esc(r.get('classification', ''))}</strong></td></tr>"
            for r in truth_rows
        )
        blocks.append(
            "<h4>3-Way Replication Truth Table</h4>"
            '<table class="data-table">'
            "<thead><tr><th>Sub-question</th><th>Code</th><th>Expected</th>"
            "<th>Replicated GEE</th><th>Candidate Answer</th><th>Classification</th></tr></thead>"
            f"<tbody>{rows}</tbody></table>"
        )

    direct_rows = meta.get("direct_comparisons") or []
    if direct_rows:
        row_items: list[str] = []
        for r in direct_rows:
            matched = bool(r.get("within_tolerance"))
            badge_cls = "status-pass" if matched else "status-fail"
            badge_txt = "MATCH" if matched else "MISMATCH"
            row_items.append(
                f"<tr><td><code>{_esc(r.get('metric', ''))}</code></td>"
                f"<td>{_esc(r.get('candidate'))}</td>"
                f"<td>{_esc(r.get('replicated'))}</td>"
                f"<td>{_esc(r.get('unit') or '—')}</td>"
                f'<td><span class="badge {badge_cls}">{badge_txt}</span></td></tr>'
            )
        rows = "".join(row_items)
        blocks.append(
            "<h4>Candidate vs. Independent Replication</h4>"
            '<table class="data-table">'
            "<thead><tr><th>Metric</th><th>Candidate</th><th>Replicated GEE</th>"
            "<th>Units</th><th>Match</th></tr></thead>"
            f"<tbody>{rows}</tbody></table>"
        )

    extracted = meta.get("extracted_results") or []
    if extracted and not truth_rows and not direct_rows:
        rows = "".join(
            f"<tr><td><code>{_esc(e.get('variable_name') or 'value')}</code></td>"
            f"<td><strong>{_esc(e.get('value'))}</strong></td>"
            f"<td>{_esc(e.get('unit') or '—')}</td>"
            f"<td>{_esc(e.get('source', ''))}</td></tr>"
            for e in extracted[:12]
        )
        blocks.append(
            "<h4>Replicated Numerical Outputs</h4>"
            '<table class="data-table">'
            "<thead><tr><th>Variable</th><th>Value</th><th>Unit</th><th>Extractor</th></tr></thead>"
            f"<tbody>{rows}</tbody></table>"
        )

    return "".join(blocks)


def _render_sensitivity_panel(meta: dict[str, Any]) -> str:
    pert = meta.get("perturbation_results") or {}
    if not isinstance(pert, dict) or not pert:
        return ""
    tol = float(meta.get("tolerance", 0.15))
    rows = []
    for axis, info in pert.items():
        if not isinstance(info, dict):
            rows.append(
                f"<tr><td><code>{_esc(axis)}</code></td>"
                '<td colspan="6" class="muted">Not applicable / skipped</td></tr>'
            )
            continue
        base = info.get("baseline")
        worst = info.get("worst_value")
        rel_delta = float(info.get("relative_delta", 0.0))
        bar_pct = min(100, round((rel_delta / max(tol * 2.0, 1e-9)) * 100))
        within = bool(info.get("within_tolerance", False))
        if within:
            bar_cls = "status-pass"
        elif rel_delta > 2 * tol:
            bar_cls = "status-fail"
        else:
            bar_cls = "status-warn"
        rows.append(
            f"<tr><td><code>{_esc(axis)}</code></td>"
            f"<td>{_esc(base)}</td>"
            f"<td>{_esc(worst)}</td>"
            f"<td>{rel_delta * 100:.1f}%</td>"
            f'<td><div class="mini-bar"><div class="mini-bar-fill {bar_cls}" '
            f'style="width:{bar_pct}%"></div></div></td>'
            f"<td>{float(info.get('cv', 0.0)):.4f}</td>"
            f'<td><span class="badge {bar_cls}">{"PASS" if within else "EXCEEDED"}</span></td></tr>'
        )
    return (
        f"<h4>Perturbation Sensitivity Summary (tolerance = {tol:.0%})</h4>"
        '<table class="data-table">'
        "<thead><tr><th>Axis</th><th>Baseline</th><th>Perturbed</th><th>Rel. Delta</th>"
        "<th>Drift vs 2&times;Tol</th><th>CV</th><th>Bounds</th></tr></thead>"
        f'<tbody>{"".join(rows)}</tbody></table>'
    )


def _render_step_findings_table(findings: list[ValidationFinding]) -> str:
    if not findings:
        return '<p class="muted">No findings recorded for this step.</p>'
    row_items: list[str] = []
    for f in findings:
        st_cls = _status_css_class(f.status)
        sv_cls = _severity_css_class(f.severity)
        row_items.append(
            "<tr>"
            f"<td><code>{_esc(f.check_name)}</code></td>"
            f'<td><span class="badge {st_cls}">{_esc(f.status.value.upper())}</span></td>'
            f'<td><span class="sev-pill {sv_cls}">{_esc(f.severity.value.upper())}</span></td>'
            f"<td>{_esc(f.message)}</td>"
            "</tr>"
        )
    rows = "".join(row_items)
    return (
        '<table class="data-table">'
        "<thead><tr><th>Check</th><th>Status</th><th>Severity</th><th>Message</th></tr></thead>"
        f"<tbody>{rows}</tbody></table>"
    )


def _render_consolidated_findings(findings: list[ValidationFinding]) -> str:
    if not findings:
        return (
            '<section class="card"><h2>All Findings</h2>'
            '<p class="muted">No findings have been emitted yet.</p></section>'
        )

    row_items: list[str] = []
    for f in findings:
        st_cls = _status_css_class(f.status)
        sv_cls = _severity_css_class(f.severity)
        row_items.append(
            f'<tr data-severity="{_esc(f.severity.value)}">'
            f"<td><code>{_esc(f.component)}</code></td>"
            f"<td><code>{_esc(f.check_name)}</code></td>"
            f'<td><span class="badge {st_cls}">{_esc(f.status.value.upper())}</span></td>'
            f'<td><span class="sev-pill {sv_cls}">{_esc(f.severity.value.upper())}</span></td>'
            f"<td>{_esc(f.message)}</td>"
            "</tr>"
        )
    rows = "".join(row_items)
    return f"""
    <section class="card">
      <div class="findings-header">
        <h2>Consolidated Findings ({len(findings)})</h2>
        <div class="filter-bar">
          <button type="button" class="filter-btn active"
                  onclick="filterFindings('all', this)">All</button>
          <button type="button" class="filter-btn"
                  onclick="filterFindings('critical', this)">Critical</button>
          <button type="button" class="filter-btn"
                  onclick="filterFindings('warning', this)">Warning</button>
          <button type="button" class="filter-btn"
                  onclick="filterFindings('info', this)">Info</button>
        </div>
      </div>
      <table class="data-table">
        <thead>
          <tr><th>Step</th><th>Check</th><th>Status</th><th>Severity</th><th>Message</th></tr>
        </thead>
        <tbody id="all-findings-body">{rows}</tbody>
      </table>
    </section>
    """


_CSS = """
:root {
  --bg: #f6f8fb;
  --surface: #ffffff;
  --surface-alt: #f0f4f9;
  --border: #dce3ee;
  --text: #162033;
  --muted: #5a677d;
  --pass-bg: #e6f6ec;
  --pass-fg: #146c3a;
  --warn-bg: #fff5df;
  --warn-fg: #9a5b00;
  --fail-bg: #fdeaea;
  --fail-fg: #b42318;
  --skip-bg: #eef2f6;
  --skip-fg: #4b5563;
  --run-bg: #e6f0ff;
  --run-fg: #1d4ed8;
  --radius: 12px;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: #0f141e;
    --surface: #171e2b;
    --surface-alt: #1f2839;
    --border: #2a3548;
    --text: #edf2f7;
    --muted: #9aa7bd;
    --pass-bg: #113624;
    --pass-fg: #6ee7b7;
    --warn-bg: #3b2a09;
    --warn-fg: #fcd34d;
    --fail-bg: #3f1518;
    --fail-fg: #fca5a5;
    --skip-bg: #252f40;
    --skip-fg: #cbd5e1;
    --run-bg: #162b52;
    --run-fg: #93c5fd;
  }
}
* { box-sizing: border-box; }
body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
  background: var(--bg);
  color: var(--text);
  line-height: 1.5;
}
.container { max-width: 1180px; margin: 0 auto; padding: 24px 20px 56px; }
h1, h2, h3, h4 { margin: 0 0 10px; }
h1 { font-size: 1.65rem; }
h2 { font-size: 1.2rem; margin-bottom: 14px; }
h3 { font-size: 1.05rem; }
h4 {
  font-size: 0.92rem;
  margin: 14px 0 8px;
  color: var(--muted);
  text-transform: uppercase;
  letter-spacing: 0.04em;
}
code {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 0.88em;
  background: var(--surface-alt);
  padding: 2px 6px;
  border-radius: 5px;
}
.hero, .card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 20px 22px;
  margin-bottom: 18px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
}
.hero-top {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16px;
  flex-wrap: wrap;
}
.eyebrow {
  font-size: 0.78rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--run-fg);
  margin-bottom: 4px;
}
.meta-line { font-size: 0.85rem; color: var(--muted); margin-bottom: 12px; }
.hero-badges { display: flex; flex-direction: column; align-items: flex-end; gap: 8px; }
.live-pill, .done-pill {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 5px 12px;
  border-radius: 999px;
  font-size: 0.8rem;
  font-weight: 600;
}
.live-pill { background: var(--run-bg); color: var(--run-fg); }
.done-pill { background: var(--surface-alt); color: var(--muted); }
.pulse-dot {
  width: 9px;
  height: 9px;
  border-radius: 50%;
  background: var(--run-fg);
  display: inline-block;
  animation: pulse 1.3s ease-in-out infinite;
}
@keyframes pulse {
  0%, 100% { opacity: 1; transform: scale(1); }
  50% { opacity: 0.35; transform: scale(0.8); }
}
.verdict-badge, .badge {
  display: inline-block;
  padding: 4px 10px;
  border-radius: 999px;
  font-size: 0.76rem;
  font-weight: 700;
  letter-spacing: 0.04em;
}
.verdict-badge { padding: 6px 16px; font-size: 0.9rem; }
.badge-lg { padding: 5px 12px; font-size: 0.82rem; }
.status-pass { background: var(--pass-bg); color: var(--pass-fg); }
.status-warn { background: var(--warn-bg); color: var(--warn-fg); }
.status-fail { background: var(--fail-bg); color: var(--fail-fg); }
.status-skip, .status-pending { background: var(--skip-bg); color: var(--skip-fg); }
.status-running { background: var(--run-bg); color: var(--run-fg); }
.sev-pill {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 6px;
  font-size: 0.74rem;
  font-weight: 700;
}
.sev-critical { background: var(--fail-bg); color: var(--fail-fg); }
.sev-warning { background: var(--warn-bg); color: var(--warn-fg); }
.sev-info { background: var(--skip-bg); color: var(--skip-fg); }
.progress-wrap { margin: 14px 0 18px; }
.progress-header {
  display: flex;
  justify-content: space-between;
  font-size: 0.86rem;
  margin-bottom: 6px;
}
.progress-track {
  height: 10px;
  background: var(--surface-alt);
  border-radius: 999px;
  overflow: hidden;
}
.progress-fill {
  height: 100%;
  border-radius: 999px;
  transition: width 0.3s ease;
  background: var(--run-fg);
}
.progress-fill.status-pass { background: var(--pass-fg); }
.progress-fill.status-warn { background: var(--warn-fg); }
.progress-fill.status-fail { background: var(--fail-fg); }
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 12px;
}
.kpi-card {
  background: var(--surface-alt);
  border-radius: 10px;
  padding: 12px 14px;
}
.kpi-label { font-size: 0.78rem; color: var(--muted); }
.kpi-value { font-size: 1.4rem; font-weight: 700; margin-top: 2px; }
.kpi-crit .kpi-value { color: var(--fail-fg); }
.kpi-warn .kpi-value { color: var(--warn-fg); }
.stepper {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 10px;
}
.step-pill {
  display: block;
  text-decoration: none;
  color: inherit;
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 10px 12px;
  background: var(--surface-alt);
  transition: transform 0.12s ease, border-color 0.12s ease;
}
.step-pill:hover { transform: translateY(-1px); border-color: var(--run-fg); }
.step-pill.status-running {
  border-color: var(--run-fg);
  box-shadow: 0 0 0 2px rgba(29, 78, 216, 0.18);
}
.step-pill-num { font-size: 0.74rem; color: var(--muted); font-weight: 600; }
.step-pill-title { font-size: 0.9rem; font-weight: 700; margin: 2px 0 8px; }
.step-pill-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 6px;
  font-size: 0.75rem;
}
.question-box {
  background: var(--surface-alt);
  border-left: 4px solid var(--run-fg);
  padding: 12px 16px;
  border-radius: 6px;
  font-size: 1rem;
  margin-bottom: 14px;
}
.sub-block { margin-bottom: 12px; }
.graph-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
  gap: 16px;
}
.graph-pane {
  background: var(--surface-alt);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 14px;
  overflow-x: auto;
}
pre.mermaid, pre.code-block {
  margin: 0;
  white-space: pre-wrap;
  word-break: break-word;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 0.84rem;
}
pre.code-block {
  background: var(--surface-alt);
  padding: 12px 14px;
  border-radius: 8px;
  margin-top: 8px;
  max-height: 420px;
  overflow: auto;
}
.step-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  margin-bottom: 6px;
}
.step-kicker { font-size: 0.78rem; color: var(--muted); margin-bottom: 2px; }
.step-desc { font-size: 0.88rem; color: var(--muted); }
.step-note { margin: 6px 0 12px; font-style: italic; color: var(--muted); }
.running-banner {
  display: flex;
  align-items: center;
  gap: 10px;
  background: var(--run-bg);
  color: var(--run-fg);
  padding: 10px 14px;
  border-radius: 8px;
  font-weight: 600;
}
.chip-row { display: flex; flex-wrap: wrap; gap: 8px; margin: 10px 0 14px; }
.chip {
  background: var(--surface-alt);
  border: 1px solid var(--border);
  padding: 4px 10px;
  border-radius: 8px;
  font-size: 0.83rem;
}
.data-table { width: 100%; border-collapse: collapse; margin: 10px 0 14px; font-size: 0.88rem; }
.data-table th, .data-table td {
  text-align: left;
  padding: 8px 10px;
  border-bottom: 1px solid var(--border);
  vertical-align: top;
}
.data-table th {
  background: var(--surface-alt);
  font-weight: 600;
  font-size: 0.82rem;
  color: var(--muted);
}
.mini-bar {
  width: 110px;
  height: 8px;
  background: var(--surface-alt);
  border-radius: 999px;
  overflow: hidden;
}
.mini-bar-fill { height: 100%; border-radius: 999px; background: var(--pass-fg); }
.mini-bar-fill.status-warn { background: var(--warn-fg); }
.mini-bar-fill.status-fail { background: var(--fail-fg); }
.findings-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
}
.filter-bar { display: flex; gap: 6px; }
.filter-btn {
  border: 1px solid var(--border);
  background: var(--surface-alt);
  color: var(--text);
  padding: 4px 10px;
  border-radius: 8px;
  font-size: 0.82rem;
  cursor: pointer;
}
.filter-btn.active { background: var(--run-fg); color: #fff; border-color: var(--run-fg); }
details { margin-top: 10px; }
summary { cursor: pointer; }
.muted { color: var(--muted); font-size: 0.88rem; }
.exec-summary { margin: 10px 0 0; font-size: 0.96rem; }
.footer { text-align: center; color: var(--muted); font-size: 0.82rem; margin-top: 24px; }
"""
