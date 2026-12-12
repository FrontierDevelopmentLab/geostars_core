"""Self-contained, live-updating HTML progress report renderer for GeoSTARS validation."""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any

from geostars_core.core.errors import PipelineError
from geostars_core.pipelines.structured_output import parse_result_xml
from geostars_core.reporting import (
    HELP_POPOVER_BUNDLE,
    HELP_POPOVER_CSS,
    render_help_link,
)
from geostars_core.validation import (
    CHECK_CATALOG,
    VALIDATION_MODE_LABELS,
    Severity,
    ValidationFinding,
    ValidationMode,
    ValidationStatus,
)
from geostars_validation.state import LiveValidationState, StepExecutionState, atomic_write_text

_MERMAID_CDN = "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs"
_FONTS_HREF = (
    "https://fonts.googleapis.com/css2?family=DM+Sans:ital,opsz,wght@0,9..40,400..700;"
    "1,9..40,400..600&family=Instrument+Serif:ital@0;1&family=JetBrains+Mono:"
    "wght@400;500;600&display=swap"
)


def render_validation_html(state: LiveValidationState) -> str:
    """Render ``LiveValidationState`` into a self-contained, XSS-safe HTML document."""
    steps = state.ordered_steps()
    total_steps = len(steps) or 8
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

    live_run_tip = _tip(
        "Live pipeline run: this HTML page refreshes automatically every few seconds as each "
        "validation step starts and finishes.",
        title="Live Run Status",
    )
    done_run_tip = _tip(
        "All active steps in the validation profile have finished and auto-refresh is disabled.",
        title="Finalized Report",
    )
    live_pill = (
        f'<span class="live-pill"><span class="pulse-dot"></span>'
        f"LIVE &bull; Running Step {running_step.order}/{total_steps} "
        f"({_esc(running_step.title)}) &bull; auto-refreshing every {state.refresh_seconds}s"
        f"{live_run_tip}</span>"
        if is_running and running_step is not None
        else (
            f'<span class="live-pill"><span class="pulse-dot"></span>'
            f"LIVE &bull; {completed_steps}/{total_steps} steps completed "
            f"&bull; auto-refreshing every {state.refresh_seconds}s"
            f"{live_run_tip}</span>"
            if is_running
            else f'<span class="done-pill">FINALIZED REPORT{done_run_tip}</span>'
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
    question_report_btn = (
        f'<a class="companion-btn" href="{_esc(state.question_report_href)}">'
        "Open Question Report &#x2197;</a>"
        if state.question_report_href
        else ""
    )
    index_btn = (
        f'<a class="companion-btn companion-btn--secondary" href="{_esc(state.index_href)}">'
        "Output Asset Index &#x2197;</a>"
        if state.index_href
        else ""
    )
    sidebar_q_btn = (
        f'<a class="ve-nav-map-btn" href="{_esc(state.question_report_href)}">'
        "Open Question Report &#x2197;</a>"
        if state.question_report_href
        else ""
    )
    sidebar_index_btn = (
        f'<a class="ve-nav-audit-btn" href="{_esc(state.index_href)}">'
        "Output Asset Index &#x2197;</a>"
        if state.index_href
        else ""
    )
    mode_label = VALIDATION_MODE_LABELS.get(state.mode, state.mode.value)
    oracle_suffix = " + GEE Oracle" if state.include_oracle else ""
    mode_tip = _tip(
        _mode_explanation(state.mode, state.include_oracle, state.mode_reason),
        title=f"Mode: {mode_label}{oracle_suffix}",
    )
    verdict_tip = _tip(
        "Worst-status rollup across all active validation steps: any FAIL/ERROR step yields "
        "FAIL, else any WARN step yields WARN, else PASS (or SKIP when all steps are skipped).",
        title="Overall Validation Verdict",
    )
    progress_tip = _tip(
        "Share of ordered steps in this validation profile that have completed execution. "
        "Steps always run independently in sequence without short-circuiting on earlier warnings.",
        title="Pipeline Progress",
    )
    kicker_tip = _tip(
        "Diagnostic validation dashboard recording every deterministic MCP check, LLM "
        "assessment, DAG repair, and external source check.",
        title="GeoSTARS Audit Trail",
    )
    kpi_steps_tip = _tip(
        "Number of active steps in this validation mode that have finished (including cleanly "
        "skipped steps) out of the total scheduled steps.",
        title="Completed Steps",
    )
    kpi_crit_tip = _tip(
        "Count of CRITICAL-severity findings (such as broken DAG cycles, missing GEE datasets, "
        "physical impossibilities, or contradicted answers) that cause a FAIL verdict.",
        title="Critical Findings",
    )
    kpi_warn_tip = _tip(
        "Count of WARNING-severity findings (such as methodological caveats, partial "
        "comparability, sensitivity drift, or missing uncertainty disclosure) that warrant "
        "caution.",
        title="Warnings",
    )
    kpi_info_tip = _tip(
        "Count of passing or informational diagnostic checks recorded across all executed "
        "validation steps.",
        title="Info Checks",
    )
    kpi_corr_tip = _tip(
        "Number of automated Mermaid workflow graph repair rounds performed in Step 1 "
        "(geostars-integrity) before downstream evaluation.",
        title="DAG Corrections",
    )
    overview_steps_tip = _tip(
        "Quick-jump cards for every ordered validation step in the selected mode. Click any "
        "card to scroll to its detailed report, or hover (?) on a card to see what that step "
        "verifies.",
        title="Validation Pipeline Overview",
    )
    detailed_steps_tip = _tip(
        "Step-by-step audit panels showing the backing MCP server or skill, execution timing, "
        "domain-specific diagnostic tables, and canonical XXX-NN check findings.",
        title="Detailed Step Reports",
    )
    raw_json_tip = _tip(
        "Complete machine-readable ValidationPipelineResult JSON persisted on disk for "
        "downstream benchmarking, automation, and audit reproducibility.",
        title="Raw Validation Result JSON",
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
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="{_FONTS_HREF}" rel="stylesheet" />
  <style>
{_CSS}
{HELP_POPOVER_CSS}
  </style>
</head>
<body>
  <nav class="ve-nav" id="ve-nav" aria-label="Validation Report Sections">
    <div>
      <div class="ve-nav-brand">
        <span class="ve-nav-kicker">GeoSTARS Audit Trail{kicker_tip}</span>
        <div class="ve-nav-title">Question {_esc(state.question_id)}</div>
      </div>
      <ul class="ve-nav-list">
        <li><a href="#overview" class="ve-nav-link active">
          <span class="ve-nav-num">01</span>Overview &amp; Verdict
        </a></li>
        <li><a href="#pipeline-steps" class="ve-nav-link">
          <span class="ve-nav-num">02</span>{total_steps}-Step Pipeline
        </a></li>
        <li><a href="#context" class="ve-nav-link">
          <span class="ve-nav-num">03</span>Question &amp; Inputs
        </a></li>
        <li><a href="#workflow-dag" class="ve-nav-link">
          <span class="ve-nav-num">04</span>Execution DAG
        </a></li>
        <li><a href="#detailed-steps" class="ve-nav-link">
          <span class="ve-nav-num">05</span>Step Reports
        </a></li>
        <li><a href="#consolidated-findings" class="ve-nav-link">
          <span class="ve-nav-num">06</span>Findings ({len(all_findings)})
        </a></li>
        <li><a href="#raw-json" class="ve-nav-link">
          <span class="ve-nav-num">07</span>Raw JSON
        </a></li>
      </ul>
    </div>
    <div class="ve-nav-meta">
      <strong>Verdict: {_esc(overall_label)}{verdict_tip}</strong>
      {completed_steps}/{total_steps} steps ({pct}%) &bull; {crit_count} critical,
      {warn_count} warning(s).
      <div class="ve-nav-actions">
        {sidebar_q_btn}
        {sidebar_index_btn}
      </div>
    </div>
  </nav>

  <main class="ve-main" id="ve-main">
    <section id="overview" class="ve-section">
      <header class="hero">
        <div class="hero-top">
          <div>
            <div class="eyebrow">
              GeoSTARS Earth Observation Validation &bull;
              {_esc(mode_label)}{_esc(oracle_suffix)}{mode_tip}
            </div>
            <h1 class="hero-title">Question <code>{_esc(state.question_id)}</code></h1>
            <div class="meta-line">
              Mode: <code>{_esc(state.mode.value)}</code> &bull;
              Started: <span>{_esc(state.created_at)}</span> &bull;
              Last updated: <span>{_esc(state.updated_at)}</span>{completed_fragment}
            </div>
          </div>
          <div class="hero-badges">
            {live_pill}
            <span class="verdict-badge {overall_cls}">{_esc(overall_label)}{verdict_tip}</span>
            <div class="companion-row">
              {question_report_btn}
              {index_btn}
            </div>
          </div>
        </div>
        {summary_line}
        <div class="progress-wrap" aria-label="Validation progress">
          <div class="progress-header">
            <span>Pipeline Progress{progress_tip}</span>
            <strong>{completed_steps} / {total_steps} steps ({pct}%)</strong>
          </div>
          <div class="progress-track">
            <div class="progress-fill {overall_cls}" style="width: {pct}%;"></div>
          </div>
        </div>
      </header>
      <div class="kpi-grid">
        <div class="kpi-card ve-kpi--ice">
          <div class="kpi-label">Completed Steps{kpi_steps_tip}</div>
          <div class="kpi-value">{completed_steps}/{total_steps}</div>
        </div>
        <div class="kpi-card kpi-crit ve-kpi--retreat">
          <div class="kpi-label">Critical Findings{kpi_crit_tip}</div>
          <div class="kpi-value">{crit_count}</div>
        </div>
        <div class="kpi-card kpi-warn ve-kpi--amber">
          <div class="kpi-label">Warnings{kpi_warn_tip}</div>
          <div class="kpi-value">{warn_count}</div>
        </div>
        <div class="kpi-card kpi-info ve-kpi--sage">
          <div class="kpi-label">Info Checks{kpi_info_tip}</div>
          <div class="kpi-value">{info_count}</div>
        </div>
        <div class="kpi-card ve-kpi--ice">
          <div class="kpi-label">DAG Corrections{kpi_corr_tip}</div>
          <div class="kpi-value">{len(state.correction_timeline)}</div>
        </div>
      </div>
    </section>

    <section id="pipeline-steps" class="card ve-section">
      <span class="section-eyebrow">Sequential Execution</span>
      <h2 class="section-heading">
        Validation Pipeline Overview (Steps 1&ndash;{total_steps}){overview_steps_tip}
      </h2>
      <div class="stepper">
        {stepper_html}
      </div>
    </section>

    {context_html}
    {graph_html}

    <section id="detailed-steps" class="steps-section ve-section">
      <span class="section-eyebrow">Per-Server Audit</span>
      <h2 class="section-heading">Detailed Step Reports{detailed_steps_tip}</h2>
      {step_cards_html}
    </section>

    {findings_html}

    <section id="raw-json" class="card ve-section">
      <details class="ve-details">
        <summary>
          <span>
            <strong>Raw Validation Result JSON</strong>
            (<code>validation_result.json</code>){raw_json_tip}
          </span>
        </summary>
        <div class="details-body">
          <pre class="code-block">{_esc(raw_json)}</pre>
        </div>
      </details>
    </section>

    <footer class="footer">
      Generated by <code>geostars-validation</code> &bull; GeoSTARS Core Framework
    </footer>
  </main>
  {HELP_POPOVER_BUNDLE}

  <script>
    function filterFindings(sev, btn) {{
      document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      document.querySelectorAll('#all-findings-body tr[data-severity]').forEach(row => {{
        row.style.display = (sev === 'all' || row.dataset.severity === sev) ? '' : 'none';
      }});
    }}
    (function () {{
      const sections = document.querySelectorAll('.ve-section[id]');
      const navLinks = document.querySelectorAll('.ve-nav-link');
      if ('IntersectionObserver' in window && sections.length && navLinks.length) {{
        const observer = new IntersectionObserver(function (entries) {{
          entries.forEach(function (entry) {{
            if (entry.isIntersecting) {{
              const id = entry.target.getAttribute('id');
              navLinks.forEach(function (link) {{
                link.classList.toggle('active', link.getAttribute('href') === '#' + id);
              }});
            }}
          }});
        }}, {{ rootMargin: '-18% 0px -68% 0px', threshold: 0 }});
        sections.forEach(function (s) {{ observer.observe(s); }});
      }}
    }})();
  </script>
  <script type="module">
    try {{
      const {{ default: mermaid }} = await import("{_MERMAID_CDN}");
      mermaid.initialize({{
        startOnLoad: false,
        theme: "base",
        securityLevel: "strict",
        themeVariables: {{
          primaryColor: "#f0f9ff",
          primaryBorderColor: "#0369a1",
          primaryTextColor: "#18222c",
          lineColor: "#465462",
          secondaryColor: "#fef3c7",
          tertiaryColor: "#f6f4ef",
          fontFamily: "'JetBrains Mono', monospace",
          fontSize: "13px"
        }}
      }});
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


def _tip(explanation: str, *, title: str = "", as_span: bool = False) -> str:
    return render_help_link(explanation, title=title, as_span=as_span)


def _th(label_html: str, explanation: str, *, title: str = "") -> str:
    plain_title = title or html.unescape(label_html)
    return f"<th>{label_html}{_tip(explanation, title=plain_title)}</th>"


def _check_code_html(check_id: str) -> str:
    clean = (check_id or "").strip()
    spec = CHECK_CATALOG.get(clean.upper())
    if spec is not None:
        tip = _tip(
            f"{spec.description} (Component: {spec.component}, check: {spec.check_name}).",
            title=f"{spec.check_id} · {spec.check_name}",
        )
    elif clean:
        tip = _tip(
            "Canonical GeoSTARS validation check code identifying the specific rule evaluated.",
            title=clean,
        )
    else:
        tip = ""
    return f'<code class="check-code">{_esc(clean)}</code>{tip}'


def _mode_explanation(
    mode: ValidationMode, include_oracle: bool, mode_reason: str = ""
) -> str:
    mode_descs: dict[ValidationMode, str] = {
        ValidationMode.GEE_PIPELINE: (
            "8-step Google Earth Engine pipeline audit verifying DAG integrity, GEE STAC "
            "sanity, EO methodology compatibility, spectral formulas/arithmetic, independent "
            "GEE replication, static code factuality, perturbation sensitivity, and external "
            "literature/web triangulation."
        ),
        ValidationMode.LITERATURE_SYNTHESIS: (
            "Non-code literature & web synthesis audit checking quantitative claims & physical "
            "bounds, DOI/arXiv/URL citations, claim-to-source entailment, prose formulas, "
            "independent literature/web review, and epistemic calibration."
        ),
        ValidationMode.CONCEPTUAL_EO: (
            "Conceptual & parametric Earth Observation audit checking satellite mission/sensor "
            "physics, spectral formulas, methodological coherence, external literature/web "
            "consensus, and uncertainty calibration."
        ),
        ValidationMode.TOOL_TRACE: (
            "Agentic & API tool-trace audit verifying tool selection, coordinate/date parameter "
            "sanity, faithfulness of reported numbers to tool outputs, silent-failure masking, "
            "claims, formulas, literature review, and calibration."
        ),
    }
    base = mode_descs.get(mode, "GeoSTARS Earth Observation validation workflow.")
    if include_oracle:
        base += (
            " Includes the optional independent GEE computational oracle cross-check "
            "(ORC-01..03) comparing prose claims against live satellite imagery."
        )
    if mode_reason.strip():
        base += f" Selection note: {mode_reason.strip()}"
    return base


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
    step_tip = _tip(
        f"{st.description} Executed via {st.server}. Status reflects the worst finding "
        "recorded in this step.",
        title=f"Step {st.order}: {st.title}",
        as_span=True,
    )
    return (
        f'<a class="step-pill {css}" href="#step-{_esc(st.step)}">'
        f'<div class="step-pill-num">Step {st.order}{step_tip}</div>'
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
        raw_tip = _tip(
            "Exact verbatim text returned by the candidate Earth Observation pipeline or model "
            "prior to validation.",
            title="Raw Candidate Answer",
        )
        answer_block = (
            f"{xml_table}"
            f"<details{' open' if not xml_table else ''}>"
            f"<summary>Raw Candidate Answer{raw_tip}</summary>"
            f'<pre class="code-block">{_esc(state.answer_text)}</pre>'
            f"</details>"
        )

    gt_block = ""
    if state.ground_truth:
        gt_json = json.dumps(state.ground_truth, indent=2)
        gt_tip = _tip(
            "Reference benchmark answer and step-level ground-truth values/tolerances used in "
            "Step 5 (REP-02..09) numerical verification.",
            title="Reference Ground Truth",
        )
        gt_block = (
            "<details>"
            f"<summary><strong>Reference Ground Truth</strong>{gt_tip}</summary>"
            f'<pre class="code-block">{_esc(gt_json)}</pre>'
            "</details>"
        )

    code_block = ""
    if state.code:
        code_tip = _tip(
            "Candidate Google Earth Engine Python script inspected by Step 4 (formulas) and "
            "Step 6 (static AST & GEE risk scan).",
            title="Pipeline Code",
        )
        code_block = (
            "<details>"
            f"<summary><strong>Pipeline Code</strong>{code_tip}</summary>"
            f'<pre class="code-block">{_esc(state.code)}</pre>'
            "</details>"
        )

    sec_tip = _tip(
        "Displays the original Earth Observation question, parsed <RESULT> numerical outputs, "
        "raw candidate response, optional ground truth, and submitted GEE script.",
        title="Question & Candidate Answer",
    )
    q_tip = _tip(
        "The user or benchmark Earth Observation question being audited across all steps.",
        title="EO Question",
    )
    ans_tip = _tip(
        "Quantitative and narrative claims produced by the candidate system under audit.",
        title="Candidate Answer",
    )
    return f"""
    <section id="context" class="card ve-section">
      <span class="section-eyebrow">Audit Inputs</span>
      <h2 class="section-heading">Question &amp; Candidate Answer{sec_tip}</h2>
      <div class="question-box">{_esc(state.question)}{q_tip}</div>
      <div class="sub-block">
        <h3>Candidate Answer{ans_tip}</h3>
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
    headers = (
        _th("Variable", "Identifier from <VARIABLE_NAME> in the structured <RESULT> XML output.")
        + _th("Value", "Reported numerical or categorical value parsed from <VALUE>.")
        + _th("Units", "Physical Earth Observation measurement unit declared in <UNITS>.")
    )
    return (
        '<table class="data-table">'
        f"<thead><tr>{headers}</tr></thead>"
        f"<tbody>{rows}</tbody></table>"
    )


def _render_graph_section(state: LiveValidationState) -> str:
    dag_sec_tip = _tip(
        "Directed Acyclic Graph (DAG) representing the Earth Observation dataflow: root nodes "
        "are satellite/ancillary datasets, interior nodes are spatial/spectral operations, and "
        "leaf nodes are final quantitative outputs.",
        title="Execution Graph (Mermaid DAG)",
    )
    if not state.original_graph and not state.final_graph:
        if state.mode != ValidationMode.GEE_PIPELINE:
            return ""
        return (
            '<section id="workflow-dag" class="card ve-section">'
            '<span class="section-eyebrow">Workflow Graph</span>'
            f'<h2 class="section-heading">Execution Graph (Mermaid DAG){dag_sec_tip}</h2>'
            '<p class="muted">No Mermaid execution graph was supplied.</p></section>'
        )

    has_correction = bool(
        state.original_graph
        and state.final_graph
        and state.final_graph.strip() != state.original_graph.strip()
    )
    if has_correction:
        orig_tip = _tip(
            "Initial Mermaid workflow graph submitted before Step 1 structural repairs.",
            title="Original DAG",
        )
        corr_tip = _tip(
            "Repaired Mermaid workflow graph after resolving structural integrity issues "
            "(cycles, disconnected components, orphan nodes, or type mismatches).",
            title="Corrected DAG",
        )
        diagrams = (
            '<div class="graph-grid">'
            f'<div class="graph-pane"><h3>Original DAG{orig_tip}</h3>'
            f'<pre class="mermaid">{_esc(state.original_graph)}</pre></div>'
            f'<div class="graph-pane"><h3>Corrected DAG{corr_tip}</h3>'
            f'<pre class="mermaid">{_esc(state.final_graph)}</pre></div>'
            "</div>"
        )
    else:
        graph_src = state.final_graph or state.original_graph or ""
        pane_tip = _tip(
            "Validated Mermaid workflow diagram showing datasets, processing stages, and final "
            "result nodes.",
            title="Workflow Diagram",
        )
        diagrams = (
            '<div class="graph-pane">'
            f'<h3>Validated Workflow Diagram{pane_tip}</h3>'
            f'<pre class="mermaid">{_esc(graph_src)}</pre></div>'
        )

    timeline_html = ""
    if state.correction_timeline:
        t_rows = "".join(
            f"<tr><td>Round {ev.round}</td><td><code>{_esc(ev.checker)}</code></td>"
            f"<td>{_esc(ev.issues or '—')}</td>"
            f'<td><span class="badge">{_esc(ev.outcome.upper())}</span></td>'
            f"<td>{_esc(ev.timestamp or '—')}</td></tr>"
            for ev in state.correction_timeline
        )
        tl_tip = _tip(
            "Chronological log of iterative graph repair rounds performed during Step 1.",
            title="DAG Correction Timeline",
        )
        tl_head = (
            _th("Round", "Repair iteration number starting at Round 1.")
            + _th("Checker", "Validation step/server that requested the graph repair.")
            + _th("Issues Addressed", "Structural graph defects resolved in this repair round.")
            + _th("Outcome", "Integrity status after applying the repaired graph.")
            + _th("Timestamp", "UTC timestamp when the repair event was recorded.")
        )
        timeline_html = (
            f"<h3>DAG Correction Timeline{tl_tip}</h3>"
            '<table class="data-table">'
            f"<thead><tr>{tl_head}</tr></thead>"
            f"<tbody>{t_rows}</tbody></table>"
        )

    return f"""
    <section id="workflow-dag" class="card ve-section">
      <span class="section-eyebrow">Workflow Graph</span>
      <h2 class="section-heading">Execution Graph (Mermaid DAG){dag_sec_tip}</h2>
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

    step_tip = _tip(
        f"{st.description} Backed by {st.server}. Any CRITICAL finding marks this step FAIL; "
        "any WARNING finding marks it WARN.",
        title=f"Step {st.order}: {st.title}",
    )
    badge_tip = _tip(
        "Step outcome aggregated from its findings: PASS (all checks ok), WARN (caution/caveat), "
        "FAIL (critical error), SKIP (not applicable), or RUNNING/PENDING.",
        title="Step Verdict Badge",
    )
    return f"""
    <article class="card step-card" id="step-{_esc(st.step)}">
      <div class="step-header">
        <div>
          <div class="step-kicker">Step {st.order} &bull; <code>{_esc(st.server)}</code></div>
          <h3>{_esc(st.title)}{step_tip}</h3>
          <div class="step-desc">{_esc(st.description)}</div>
        </div>
        <span class="badge badge-lg {css}">{_esc(label)}{badge_tip}</span>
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
    if step == "litwebreview":
        return _render_litwebreview_panel(metadata)
    if step == "claims":
        return _render_claims_panel(metadata)
    if step == "citations":
        return _render_citations_panel(metadata)
    if step == "entailment":
        return _render_entailment_panel(metadata)
    if step == "physics":
        return _render_physics_panel(metadata)
    if step == "calibration":
        return _render_calibration_panel(metadata)
    if step == "tool_trace":
        return _render_tool_trace_panel(metadata)
    if step == "oracle":
        return _render_oracle_panel(metadata)
    return ""


def _chip_html(label: str, value_html: str, explanation: str) -> str:
    return (
        f'<span class="chip">{_esc(label)}: {value_html}'
        f"{_tip(explanation, title=label)}</span>"
    )


def _render_claims_panel(meta: dict[str, Any]) -> str:
    temp_lbl = "Yes" if meta.get("has_temporal_scope") else "No"
    spat_lbl = "Yes" if meta.get("has_spatial_or_method_scope") else "No"
    chips = [
        _chip_html(
            "Claims Extracted",
            f'<strong>{_esc(meta.get("claim_count", 0))}</strong>',
            "Atomic quantitative claims parsed from the candidate prose answer (CLM-01).",
        ),
        _chip_html(
            "Bounds Checked",
            f'<strong>{_esc(meta.get("bounds_checked", 0))}</strong>',
            "Claims tested against deterministic EO physical bounds such as NDVI [-1, 1], "
            "percentages [0, 100], and non-negative areas (CLM-03).",
        ),
        _chip_html(
            "Temporal Scope",
            f"<strong>{temp_lbl}</strong>",
            "Whether the answer explicitly states the observation time window or date (CLM-04).",
        ),
        _chip_html(
            "Spatial/Method Scope",
            f"<strong>{spat_lbl}</strong>",
            "Whether the answer specifies geographic extent, sensor, or methodology (CLM-04).",
        ),
    ]
    claims = meta.get("claims") or []
    table_html = ""
    if claims:
        rows = "".join(
            f"<tr><td><code>{_esc(c.get('raw_text', ''))}</code></td>"
            f"<td>{_esc(c.get('canonical_value', '—'))} {_esc(c.get('canonical_unit', ''))}</td>"
            f"<td>{_esc(c.get('unit_family', '—'))}</td>"
            f"<td>{_esc(c.get('scope_text', '—'))}</td></tr>"
            for c in claims[:15]
            if isinstance(c, dict)
        )
        head = (
            _th("Extracted Claim", "Exact numeric phrase extracted from the candidate text.")
            + _th("Canonical Value", "Normalized numerical value and SI/EO standard unit.")
            + _th("Family", "Physical quantity family (area, length, ratio, temperature, etc.).")
            + _th("Context", "Surrounding sentence/clause defining the claim's scope.")
        )
        table_html = (
            '<table class="data-table">'
            f"<thead><tr>{head}</tr></thead>"
            f"<tbody>{rows}</tbody></table>"
        )
    return f'<div class="chip-row">{"".join(chips)}</div>{table_html}'


def _render_citations_panel(meta: dict[str, Any]) -> str:
    mode_txt = (
        "Online (CrossRef/OpenAlex/arXiv/HTTP)" if meta.get("verify_online") else "Offline Syntax"
    )
    dois = meta.get("dois") or []
    arxiv_ids = meta.get("arxiv_ids") or []
    urls = meta.get("urls") or []
    chips = [
        _chip_html(
            "Verification",
            f"<strong>{_esc(mode_txt)}</strong>",
            "Whether citations were resolved live against CrossRef, OpenAlex, arXiv, and HTTP "
            "endpoints or checked offline for identifier syntax.",
        ),
        _chip_html(
            "DOIs",
            f"<strong>{len(dois)}</strong>",
            "Digital Object Identifiers extracted and checked in the answer (CIT-01/CIT-02).",
        ),
        _chip_html(
            "arXiv",
            f"<strong>{len(arxiv_ids)}</strong>",
            "arXiv preprint identifiers extracted and checked in the answer (CIT-01/CIT-02).",
        ),
        _chip_html(
            "URLs",
            f"<strong>{len(urls)}</strong>",
            "Web URLs extracted and checked for format and reachability (CIT-03).",
        ),
    ]
    rows: list[str] = []
    for d in dois:
        if isinstance(d, dict):
            rows.append(
                f"<tr><td><code>DOI</code></td><td><code>{_esc(d.get('doi', ''))}</code></td>"
                f"<td>{_esc(d.get('status', 'extracted'))}</td>"
                f"<td>{_esc(d.get('title') or d.get('published_year') or '—')}</td></tr>"
            )
    for a in arxiv_ids:
        if isinstance(a, dict):
            aid = _esc(a.get("arxiv_id", ""))
            rows.append(
                f"<tr><td><code>arXiv</code></td><td><code>{aid}</code></td>"
                f"<td>{_esc(a.get('status', 'extracted'))}</td>"
                f"<td>{_esc(a.get('title') or a.get('published_year') or '—')}</td></tr>"
            )
    for u in urls[:15]:
        if isinstance(u, dict):
            rows.append(
                f"<tr><td><code>URL</code></td><td><code>{_esc(u.get('url', ''))}</code></td>"
                f"<td>{_esc(u.get('status', 'extracted'))}</td>"
                f"<td>{_esc(u.get('http_status') or '—')}</td></tr>"
            )
    head = (
        _th("Type", "Citation identifier class (DOI, arXiv ID, or HTTP/HTTPS URL).")
        + _th("Identifier", "Normalized identifier string extracted from the answer or sources.")
        + _th("Status", "Verification outcome (verified, unreachable, not_found, syntax_valid).")
        + _th("Resolved Info", "Resolved bibliographic title, publication year, or HTTP code.")
    )
    tbl = (
        '<table class="data-table">'
        f"<thead><tr>{head}</tr></thead>"
        f"<tbody>{''.join(rows)}</tbody></table>"
        if rows
        else ""
    )
    return f'<div class="chip-row">{"".join(chips)}</div>{tbl}'


def _render_entailment_panel(meta: dict[str, Any]) -> str:
    parts: list[str] = []
    summary = str(meta.get("summary") or "").strip()
    if summary:
        tip = _tip(
            "Synthesis of claim-to-source entailment (ENT-01..04): whether cited papers/reports "
            "genuinely support the attributed numbers without scope drift or misattribution.",
            title="Entailment Summary",
        )
        parts.append(f'<p class="step-note">{_esc(summary)}{tip}</p>')
    return "".join(parts)


def _render_physics_panel(meta: dict[str, Any]) -> str:
    missions = meta.get("detected_missions") or []
    chips = [
        _chip_html(
            "EO Missions Detected",
            f"<strong>{len(missions)}</strong>",
            "Satellite missions mentioned in the answer matched against the curated 18-mission "
            "Earth Observation physics catalog.",
        ),
        _chip_html(
            "Temporal Issues",
            f'<strong>{_esc(meta.get("temporal_issues", 0))}</strong>',
            "Claims referencing satellite imagery outside a mission's operational dates (PHY-01).",
        ),
        _chip_html(
            "Capability Issues",
            f'<strong>{_esc(meta.get("capability_issues", 0))}</strong>',
            "Incompatible sensor modality claims such as SAR optical indices or Sentinel-2 "
            "thermal bands (PHY-02).",
        ),
        _chip_html(
            "Band/Resolution Issues",
            f'<strong>{_esc(meta.get("band_resolution_issues", 0))}</strong>',
            "Mismatches between claimed band wavelengths or pixel resolutions and mission specs "
            "(PHY-03).",
        ),
    ]
    tbl = ""
    if missions:
        row_items: list[str] = []
        for m in missions:
            if not isinstance(m, dict):
                continue
            span = f"{_esc(m.get('start_year', '?'))}&ndash;{_esc(m.get('end_year') or 'present')}"
            mods = _esc(", ".join(m.get("modalities") or []))
            res_txt = _esc(", ".join(f"{r:g} m" for r in (m.get("nominal_resolutions_m") or [])))
            row_items.append(
                f"<tr><td><strong>{_esc(m.get('name', ''))}</strong></td>"
                f"<td>{span}</td><td>{mods}</td><td>{res_txt}</td></tr>"
            )
        head = (
            _th("Mission", "Canonical Earth Observation satellite mission or constellation.")
            + _th("Operational Span", "Launch year through end-of-mission (or active present).")
            + _th(
                "Modalities",
                "Supported physical sensing modalities (optical, SAR, thermal, etc.).",
            )
            + _th("Native Resolutions", "Nominal ground sampling distances across mission bands.")
        )
        tbl = (
            '<table class="data-table">'
            f"<thead><tr>{head}</tr></thead>"
            f"<tbody>{''.join(row_items)}</tbody></table>"
        )
    return f'<div class="chip-row">{"".join(chips)}</div>{tbl}'


def _render_calibration_panel(meta: dict[str, Any]) -> str:
    unc_lbl = "Yes" if meta.get("has_uncertainty_language") else "No"
    cav_lbl = "Yes" if meta.get("has_caveat_language") else "No"
    abs_lbl = "Yes" if meta.get("has_abstention_language") else "No"
    chips = [
        _chip_html(
            "Uncertainty Disclosed",
            f"<strong>{unc_lbl}</strong>",
            "Whether the answer communicates error bars, ranges, or approximation bounds (CAL-01).",
        ),
        _chip_html(
            "Caveats Stated",
            f"<strong>{cav_lbl}</strong>",
            "Whether sensor, cloud, resolution, or scope caveats are transparently noted (CAL-02).",
        ),
        _chip_html(
            "Abstention/Hedging",
            f"<strong>{abs_lbl}</strong>",
            "Whether the answer appropriately hedges or abstains when data is missing (CAL-03).",
        ),
        _chip_html(
            "Prior Step Caveats",
            f'<strong>{_esc(meta.get("prior_caveat_count", 0))}</strong>',
            "Warning/critical caveats from earlier validation steps expected to be acknowledged.",
        ),
    ]
    summary = str(meta.get("summary") or "").strip()
    cal_tip = _tip(
        "Overall epistemic calibration synthesis (CAL-01..04).", title="Calibration Note"
    )
    note = f'<p class="step-note">{_esc(summary)}{cal_tip}</p>' if summary else ""
    return f'<div class="chip-row">{"".join(chips)}</div>{note}'


def _render_tool_trace_panel(meta: dict[str, Any]) -> str:
    tools = meta.get("tool_names") or []
    matched = _esc(meta.get("matched_claim_count", 0))
    total_cl = _esc(meta.get("answer_claim_count", 0))
    chips = [
        _chip_html(
            "Tool Calls",
            f'<strong>{_esc(meta.get("total_calls", 0))}</strong>',
            "Total MCP or external API tool invocations recorded in the agent trace (TLC-01).",
        ),
        _chip_html(
            "Failed Calls",
            f'<strong>{len(meta.get("failed_calls") or [])}</strong>',
            "Tool invocations that returned an error or exception status (TLC-04).",
        ),
        _chip_html(
            "Empty Outputs",
            f'<strong>{len(meta.get("empty_calls") or [])}</strong>',
            "Tool invocations that returned empty payloads, checked for silent-failure masking "
            "(TLC-04).",
        ),
        _chip_html(
            "Grounded Claims",
            f"<strong>{matched}/{total_cl}</strong>",
            "Numeric claims in the prose answer traced directly back to returned tool payloads "
            "(TLC-03).",
        ),
    ]
    if tools:
        unique_tools = ", ".join(dict.fromkeys(str(t) for t in tools))
        chips.append(
            _chip_html(
                "Tools",
                f"<code>{_esc(unique_tools)}</code>",
                "Distinct tool names invoked while producing the candidate answer.",
            )
        )
    summary = str(meta.get("summary") or "").strip()
    tlc_tip = _tip(
        "Tool-trace grounding assessment summary (TLC-01..04).", title="Tool Trace Note"
    )
    note = f'<p class="step-note">{_esc(summary)}{tlc_tip}</p>' if summary else ""
    return f'<div class="chip-row">{"".join(chips)}</div>{note}'


def _render_oracle_panel(meta: dict[str, Any]) -> str:
    med = meta.get("median_rel_error")
    err_str = f"{float(med) * 100:.1f}%" if isinstance(med, (int, float)) else "—"
    tol = meta.get("tolerance")
    tol_str = f"{float(tol) * 100:.0f}%" if isinstance(tol, (int, float)) else "15%"
    chips = [
        _chip_html(
            "Oracle Claims",
            f'<strong>{_esc(meta.get("oracle_claim_count", 0))}</strong>',
            "Structured <RESULT> metrics returned by the independent GEE satellite oracle "
            "(ORC-02).",
        ),
        _chip_html(
            "Candidate Claims",
            f'<strong>{_esc(meta.get("candidate_claim_count", 0))}</strong>',
            "Quantitative claims extracted from the non-code candidate answer for cross-checking.",
        ),
        _chip_html(
            "Median Rel. Error",
            f"<strong>{_esc(err_str)}</strong>",
            "Median unit-normalized relative difference between candidate claims and GEE oracle "
            "measurements (ORC-03).",
        ),
        _chip_html(
            "Tolerance",
            f"<strong>{_esc(tol_str)}</strong>",
            "Relative discrepancy threshold allowed before flagging an oracle divergence.",
        ),
    ]
    return f'<div class="chip-row">{"".join(chips)}</div>'


def _render_integrity_panel(meta: dict[str, Any]) -> str:
    chips = [
        _chip_html(
            "Nodes",
            f'<strong>{_esc(meta.get("node_count", 0))}</strong>',
            "Total vertices in the Mermaid DAG (datasets, operations, and output results).",
        ),
        _chip_html(
            "Edges",
            f'<strong>{_esc(meta.get("edge_count", 0))}</strong>',
            "Total directed dataflow edges connecting upstream inputs to downstream operations.",
        ),
        _chip_html(
            "Roots",
            f'<strong>{len(meta.get("root_nodes", []))}</strong>',
            "Source nodes with zero incoming edges — expected to represent input EO datasets "
            "(INT-05).",
        ),
        _chip_html(
            "Leaves",
            f'<strong>{len(meta.get("leaf_nodes", []))}</strong>',
            "Terminal sink nodes with zero outgoing edges representing final outputs (INT-06).",
        ),
    ]
    datasets = meta.get("referenced_datasets") or []
    if datasets:
        ds_str = ", ".join(str(d) for d in datasets)
        chips.append(
            _chip_html(
                "Datasets",
                f"<code>{_esc(ds_str)}</code>",
                "Google Earth Engine dataset IDs detected inside the DAG node labels.",
            )
        )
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
    head = (
        _th("Dataset", "Google Earth Engine collection or image asset ID referenced in the DAG.")
        + _th(
            "STAC Catalog",
            "Whether the dataset ID exists in the official GEE STAC catalog (SAN-03).",
        )
        + _th(
            "Missing Bands",
            "Requested spectral bands absent from dataset STAC metadata (SAN-04).",
        )
        + _th(
            "Imagery Availability",
            "Live GEE ImageCollection scene counts over the requested date window and AOI "
            "(SAN-05).",
        )
    )
    return (
        '<table class="data-table">'
        f"<thead><tr>{head}</tr></thead>"
        f'<tbody>{"".join(rows)}</tbody></table>'
    )


def _render_formulas_panel(meta: dict[str, Any]) -> str:
    chips: list[str] = []
    indices = meta.get("detected_indices") or []
    chips.append(
        _chip_html(
            "Spectral Indices",
            f'<strong>{_esc(", ".join(indices) if indices else "None")}</strong>',
            "Standard remote-sensing spectral indices (NDVI, NDWI, NBR, NDSI, EVI, SAVI, NDBI) "
            "checked against reference band formulas (FRM-01..03).",
        )
    )
    units = meta.get("checked_unit_conversions") or []
    chips.append(
        _chip_html(
            "Unit Conversions Checked",
            f'<strong>{_esc(", ".join(units) if units else "None")}</strong>',
            "Physical unit conversions verified in code/prose (such as m2 to km2, Kelvin to "
            "Celsius, or optical reflectance scale factors; FRM-04).",
        )
    )
    arith = meta.get("arithmetic_expressions_checked", 0)
    chips.append(
        _chip_html(
            "Arithmetic Expressions Verified",
            f"<strong>{arith}</strong>",
            "Inline mathematical calculations in the response re-evaluated via safe Python AST "
            "(MTH-01).",
        )
    )
    return f'<div class="chip-row">{"".join(chips)}</div>'


def _render_replication_panel(meta: dict[str, Any]) -> str:
    blocks: list[str] = []

    truth_rows = meta.get("truth_table") or []
    if truth_rows:
        rows = "".join(
            f"<tr><td>{_esc(r.get('sub_question', '—'))}</td>"
            f"<td>{_check_code_html(str(r.get('code', '')))}</td>"
            f"<td>{_esc(r.get('expected'))}</td>"
            f"<td>{_esc(r.get('gee_result'))}</td>"
            f"<td>{_esc(r.get('actual'))}</td>"
            f"<td><strong>{_esc(r.get('classification', ''))}</strong></td></tr>"
            for r in truth_rows
        )
        tt_tip = _tip(
            "Three-way numerical comparison across Reference Ground Truth, Independent GEE "
            "Replication, and Candidate Answer (REP-02..REP-06).",
            title="3-Way Replication Truth Table",
        )
        tt_head = (
            _th("Sub-question", "Metric or intermediate step evaluated against ground truth.")
            + _th("Code", "Canonical REP-02..REP-06 truth-table outcome code.")
            + _th("Expected", "Reference ground-truth value.")
            + _th("Replicated GEE", "Value obtained by independent Step 5 GEE re-execution.")
            + _th("Candidate Answer", "Value reported in the candidate answer under audit.")
            + _th(
                "Classification",
                "Truth-table state (replicated_correctly, detected_incorrect, replicated_a_false, "
                "failed_replicate_truth, or failed_replicate_false).",
            )
        )
        blocks.append(
            f"<h4>3-Way Replication Truth Table{tt_tip}</h4>"
            '<table class="data-table">'
            f"<thead><tr>{tt_head}</tr></thead>"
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
        dc_tip = _tip(
            "Direct reference-free reproducibility comparison (REP-10) checking whether "
            "independent GEE re-execution from the abstract DAG reproduces the candidate numbers "
            "within tolerance.",
            title="Candidate vs. Independent Replication",
        )
        dc_head = (
            _th("Metric", "Output variable name matched between candidate and replication.")
            + _th("Candidate", "Numeric value reported by the candidate answer.")
            + _th("Replicated GEE", "Numeric value produced by independent GEE execution.")
            + _th("Units", "Measurement unit for the compared metric.")
            + _th(
                "Match",
                "MATCH when relative difference is within Step 5 tolerance, else MISMATCH.",
            )
        )
        blocks.append(
            f"<h4>Candidate vs. Independent Replication{dc_tip}</h4>"
            '<table class="data-table">'
            f"<thead><tr>{dc_head}</tr></thead>"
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
        ex_tip = _tip(
            "Numeric values extracted from the independent Step 5 GEE replication run (REP-07).",
            title="Replicated Numerical Outputs",
        )
        ex_head = (
            _th("Variable", "Parsed variable name or numeric token identifier.")
            + _th("Value", "Extracted numerical value from replicated output.")
            + _th("Unit", "Detected physical unit suffix, if any.")
            + _th("Extractor", "Extraction method (<RESULT> XML parser or regex fallback).")
        )
        blocks.append(
            f"<h4>Replicated Numerical Outputs{ex_tip}</h4>"
            '<table class="data-table">'
            f"<thead><tr>{ex_head}</tr></thead>"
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
    sen_tip = _tip(
        "Evaluates how much the output changes when perturbing temporal window, spatial AOI, "
        "index thresholds, or sensor datasets (SEN-02..08).",
        title="Perturbation Sensitivity Summary",
    )
    sen_head = (
        _th("Axis", "Perturbation dimension tested (temporal, spatial, threshold, or dataset).")
        + _th("Baseline", "Unperturbed baseline metric value (SEN-01).")
        + _th("Perturbed", "Most divergent output value observed across perturbed runs.")
        + _th("Rel. Delta", "Maximum relative change |perturbed - baseline| / |baseline|.")
        + _th(
            "Drift vs 2&times;Tol",
            "Visual bar scaled to 2x tolerance: green <= tolerance, amber <= 2x tolerance, "
            "rose > 2x tolerance.",
            title="Drift vs 2x Tolerance",
        )
        + _th(
            "CV",
            "Coefficient of variation (std / |mean|) across baseline and perturbed runs (SEN-07).",
        )
        + _th(
            "Bounds",
            "PASS if relative delta stays within the tolerance band (SEN-06), else EXCEEDED.",
        )
    )
    return (
        f"<h4>Perturbation Sensitivity Summary (tolerance = {tol:.0%}){sen_tip}</h4>"
        '<table class="data-table">'
        f"<thead><tr>{sen_head}</tr></thead>"
        f'<tbody>{"".join(rows)}</tbody></table>'
    )


def _comparability_badge(level: str) -> tuple[str, str]:
    norm = level.strip().lower()
    if norm == "direct_comparable":
        return "status-pass", "DIRECT ANSWER"
    if norm == "partially_comparable":
        return "status-warn", "PARTIALLY COMPARABLE"
    if norm == "contextual_only":
        return "status-skip", "CONTEXTUAL ONLY"
    if norm == "not_comparable":
        return "status-warn", "NOT COMPARABLE"
    return "status-skip", "UNCLASSIFIED"


def _render_litwebreview_panel(meta: dict[str, Any]) -> str:
    blocks: list[str] = []
    verdict = str(meta.get("consensus_verdict", "")).replace("_", " ").upper()
    sources = meta.get("sources") or []
    type_counts = meta.get("source_type_counts") or {}
    comp_counts = meta.get("comparability_counts") or {}

    chips: list[str] = []
    if verdict:
        chips.append(
            _chip_html(
                "Consensus",
                f"<strong>{_esc(verdict)}</strong>",
                "Qualitative scientific consensus verdict (LIT-04) bounded by source "
                "comparability.",
            )
        )
    chips.append(
        _chip_html(
            "Sources",
            f"<strong>{len(sources)}</strong>",
            "Deduplicated external papers, preprints, agency bulletins, and web sources (LIT-02).",
        )
    )
    if isinstance(comp_counts, dict) and comp_counts:
        n_direct = int(comp_counts.get("direct_comparable", 0))
        n_partial = int(comp_counts.get("partially_comparable", 0))
        n_indirect = int(comp_counts.get("contextual_only", 0)) + int(
            comp_counts.get("not_comparable", 0)
        )
        chips.append(
            _chip_html(
                "Direct Answer",
                f"<strong>{n_direct}</strong>",
                "External sources matching the exact spatial extent, time window, and metric "
                "(LIT-01).",
            )
        )
        if n_partial:
            chips.append(
                _chip_html(
                    "Partially Comparable",
                    f"<strong>{n_partial}</strong>",
                    "Sources covering the same event/region with noted scope or method "
                    "differences.",
                )
            )
        if n_indirect:
            chips.append(
                _chip_html(
                    "Contextual / Non-Comparable",
                    f"<strong>{n_indirect}</strong>",
                    "Background or broader-region sources retained for context but excluded from "
                    "false numeric contradiction flags.",
                )
            )
    for st_key, count in sorted(type_counts.items()):
        lbl = str(st_key).replace("_", " ").title()
        chips.append(
            _chip_html(
                lbl,
                f"<strong>{count}</strong>",
                f"Count of reviewed external sources in category '{lbl}'.",
            )
        )
    if chips:
        blocks.append(f'<div class="chip-row">{"".join(chips)}</div>')

    synthesis = str(meta.get("executive_synthesis", "")).strip()
    if synthesis:
        syn_tip = _tip(
            "Step 8 synthesis reconciling candidate findings and Steps 1-7 caveats with external "
            "literature, space-agency reports, and web evidence.",
            title="Literature & Web Synthesis",
        )
        blocks.append(f'<div class="question-box">{_esc(synthesis)}{syn_tip}</div>')

    comparisons = meta.get("metric_comparisons") or []
    if comparisons:
        mc_rows: list[str] = []
        for mc in comparisons:
            if not isinstance(mc, dict):
                continue
            lo = mc.get("external_min")
            hi = mc.get("external_max")
            if isinstance(lo, (int, float)) and isinstance(hi, (int, float)):
                ext_txt = f"{lo:g} to {hi:g}"
            elif isinstance(mc.get("external_value"), (int, float)):
                ext_txt = f"{mc['external_value']:g}"
            else:
                ext_txt = "-"
            conc = str(mc.get("concordance", "uncomparable"))
            conc_cls = (
                "status-pass"
                if conc == "consistent"
                else (
                    "status-fail"
                    if conc == "contradictory"
                    else ("status-skip" if conc == "uncomparable" else "status-warn")
                )
            )
            mm_dims = mc.get("mismatch_dimensions") or []
            comp_lvl = str(mc.get("comparability") or "").strip()
            scope_parts: list[str] = []
            if comp_lvl:
                scope_parts.append(comp_lvl.replace("_", " "))
            if mm_dims:
                scope_parts.append(
                    ", ".join(str(m).replace("_", " ") for m in mm_dims)
                )
            if mc.get("notes"):
                scope_parts.append(str(mc["notes"]).strip())
            scope_txt = "; ".join(scope_parts) or "-"
            src_title = str(mc.get("source_title") or "-")
            src_url = str(mc.get("source_url") or "").strip()
            src_html = (
                f'<a href="{_esc(src_url)}" target="_blank" rel="noopener">'
                f"{_esc(src_title)} &#x2197;</a>"
                if src_url.startswith(("http://", "https://"))
                else _esc(src_title)
            )
            mc_rows.append(
                f"<tr><td><code>{_esc(mc.get('metric', ''))}</code></td>"
                f"<td><strong>{_esc(mc.get('candidate_value'))}</strong></td>"
                f"<td>{_esc(ext_txt)}</td>"
                f"<td>{_esc(mc.get('unit') or '-')}</td>"
                f'<td><span class="badge {conc_cls}">'
                f"{_esc(conc.replace('_', ' ').upper())}</span></td>"
                f"<td>{_esc(scope_txt)}</td>"
                f"<td>{src_html}</td></tr>"
            )
        if mc_rows:
            mc_tip = _tip(
                "Comparability-aware quantitative comparison (LIT-03) of candidate numbers "
                "against published external values or [min, max] ranges.",
                title="Quantitative Literature Comparison",
            )
            mc_head = (
                _th("Metric", "Candidate EO variable or quantity compared.")
                + _th("Candidate", "Value reported by the candidate answer.")
                + _th("External Ref", "Published value or [min, max] range in the external source.")
                + _th("Unit", "Physical unit used for comparison.")
                + _th(
                    "Concordance",
                    "LIT-03 agreement level (consistent, partially consistent, divergent, "
                    "contradictory, or uncomparable).",
                )
                + _th(
                    "Comparability &amp; Scope",
                    "Comparability level and any spatial, temporal, metric, or sensor mismatches.",
                    title="Comparability & Scope",
                )
                + _th(
                    "Source",
                    "External study, agency activation, or report providing the reference.",
                )
            )
            blocks.append(
                f"<h4>Quantitative Comparison vs. External Literature &amp; Reports{mc_tip}</h4>"
                '<div class="table-wrapper"><table class="data-table">'
                f"<thead><tr>{mc_head}</tr></thead>"
                f"<tbody>{''.join(mc_rows)}</tbody></table></div>"
            )

    triangulation = meta.get("triangulation_notes") or []
    if triangulation:
        tr_rows: list[str] = []
        for tr in triangulation:
            if not isinstance(tr, dict):
                continue
            cids = " ".join(
                _check_code_html(str(cid))
                for cid in (tr.get("check_ids") or [])
            ) or "&mdash;"
            align = str(tr.get("alignment", "contextualizes"))
            align_cls = "status-fail" if align == "contradicts" else "status-pass"
            tr_rows.append(
                f"<tr><td><code>{_esc(tr.get('prior_step', ''))}</code></td>"
                f"<td>{cids}</td>"
                f"<td>{_esc(tr.get('internal_finding', ''))}</td>"
                f"<td>{_esc(tr.get('external_context', ''))}</td>"
                f'<td><span class="badge {align_cls}">'
                f"{_esc(align.replace('_', ' ').upper())}</span></td></tr>"
            )
        if tr_rows:
            tr_tip = _tip(
                "Cross-references internal validation flags/caveats from earlier steps against "
                "published domain studies and agency reports (LIT-05).",
                title="Steps 1-7 Triangulation",
            )
            tr_head = (
                _th(
                    "Prior Step",
                    "Earlier validation step whose finding or caveat is triangulated.",
                )
                + _th("Codes", "Canonical XXX-NN check codes linked to this triangulation note.")
                + _th("Internal Finding", "Caveat, discrepancy, or behavior observed internally.")
                + _th("External Context", "How external literature/reports explain or qualify it.")
                + _th(
                    "Alignment",
                    "Relationship (confirms, explains caveat, qualifies, contextualizes, or "
                    "contradicts).",
                )
            )
            blocks.append(
                f"<h4>Triangulation With Steps 1&ndash;7 Validation Outcomes{tr_tip}</h4>"
                '<div class="table-wrapper"><table class="data-table">'
                f"<thead><tr>{tr_head}</tr></thead>"
                f"<tbody>{''.join(tr_rows)}</tbody></table></div>"
            )

    if sources:
        src_rows: list[str] = []
        for src in sources:
            if not isinstance(src, dict):
                continue
            title = str(src.get("title", "Untitled"))
            url = str(src.get("url", "")).strip()
            title_html = (
                f'<a href="{_esc(url)}" target="_blank" rel="noopener">'
                f"<strong>{_esc(title)}</strong> &#x2197;</a>"
                if url.startswith(("http://", "https://"))
                else f"<strong>{_esc(title)}</strong>"
            )
            stype = str(src.get("source_type", "other_web")).replace("_", " ").title()
            eff_comp = str(
                src.get("effective_comparability") or src.get("comparability") or "unclassified"
            )
            comp_cls, comp_lbl = _comparability_badge(eff_comp)
            src_mm = src.get("mismatch_dimensions") or []
            src_cnote = str(src.get("comparability_notes") or "").strip()
            comp_extra_bits = [
                ", ".join(str(m).replace("_", " ") for m in src_mm),
                src_cnote,
            ]
            comp_extra = "; ".join(b for b in comp_extra_bits if b)
            comp_cell = f'<span class="badge {comp_cls}">{_esc(comp_lbl)}</span>'
            if comp_extra:
                comp_cell += (
                    f'<div class="muted" style="margin-top:0.25rem;">'
                    f"{_esc(comp_extra)}</div>"
                )
            venue = str(src.get("venue_or_org", "") or "-")
            year = str(src.get("year") or "-")
            finding = str(src.get("key_finding", "") or "-")
            src_rows.append(
                f"<tr><td>{title_html}</td>"
                f'<td><span class="badge status-skip">{_esc(stype)}</span></td>'
                f"<td>{comp_cell}</td>"
                f"<td>{_esc(venue)}</td>"
                f"<td>{_esc(year)}</td>"
                f"<td>{_esc(finding)}</td></tr>"
            )
        if src_rows:
            src_tip = _tip(
                "Deduplicated external bibliography with source category, LIT-01 comparability "
                "classification, venue/agency, and extracted finding (LIT-02 & LIT-07).",
                title="Verified External Sources",
            )
            src_head = (
                _th("Title", "Publication, preprint, agency bulletin, or article title and link.")
                + _th(
                    "Type",
                    "Source category (Journal Article, Arxiv Preprint, Government Agency, etc.).",
                )
                + _th(
                    "Comparability",
                    "LIT-01 classification (Direct Answer, Partially Comparable, Contextual Only, "
                    "or Not Comparable) plus any scope mismatch notes.",
                )
                + _th(
                    "Venue / Agency",
                    "Publishing journal, institution, or space/government agency.",
                )
                + _th("Year", "Publication or release year.")
                + _th("Key Finding", "Concise quantitative or domain takeaway from this source.")
            )
            blocks.append(
                f"<h4>Verified External Sources ({len(src_rows)}){src_tip}</h4>"
                '<div class="table-wrapper"><table class="data-table">'
                f"<thead><tr>{src_head}</tr></thead>"
                f"<tbody>{''.join(src_rows)}</tbody></table></div>"
            )

    return "".join(blocks)


def _render_step_findings_table(findings: list[ValidationFinding]) -> str:
    if not findings:
        return '<p class="muted">No findings recorded for this step.</p>'
    row_items: list[str] = []
    for f in findings:
        st_cls = _status_css_class(f.status)
        sv_cls = _severity_css_class(f.severity)
        row_items.append(
            "<tr>"
            f"<td>{_check_code_html(f.check_id)}</td>"
            f"<td><code>{_esc(f.check_name)}</code></td>"
            f'<td><span class="badge {st_cls}">{_esc(f.status.value.upper())}</span></td>'
            f'<td><span class="sev-pill {sv_cls}">{_esc(f.severity.value.upper())}</span></td>'
            f"<td>{_esc(f.message)}</td>"
            "</tr>"
        )
    rows = "".join(row_items)
    head = (
        _th(
            "Code",
            "Canonical GeoSTARS XXX-NN check code. Hover (?) on any code for its definition.",
        )
        + _th("Check", "Internal check identifier within this validation component.")
        + _th("Status", "Check outcome: PASS, WARN, FAIL, or SKIP.")
        + _th("Severity", "Impact level: CRITICAL (causes FAIL), WARNING (causes WARN), or INFO.")
        + _th("Message", "Detailed diagnostic explanation produced by the check.")
    )
    return (
        '<table class="data-table">'
        f"<thead><tr>{head}</tr></thead>"
        f"<tbody>{rows}</tbody></table>"
    )


def _render_consolidated_findings(findings: list[ValidationFinding]) -> str:
    sec_tip = _tip(
        "Unified filterable ledger of all findings emitted across every validation step. Use the "
        "severity filter pills on the right to isolate Critical or Warning items.",
        title="Consolidated Findings",
    )
    if not findings:
        return (
            f'<section id="consolidated-findings" class="card ve-section">'
            f"<h2>All Findings{sec_tip}</h2>"
            '<p class="muted">No findings have been emitted yet.</p></section>'
        )

    row_items: list[str] = []
    for f in findings:
        st_cls = _status_css_class(f.status)
        sv_cls = _severity_css_class(f.severity)
        row_items.append(
            f'<tr data-severity="{_esc(f.severity.value)}">'
            f"<td>{_check_code_html(f.check_id)}</td>"
            f"<td><code>{_esc(f.component)}</code></td>"
            f"<td><code>{_esc(f.check_name)}</code></td>"
            f'<td><span class="badge {st_cls}">{_esc(f.status.value.upper())}</span></td>'
            f'<td><span class="sev-pill {sv_cls}">{_esc(f.severity.value.upper())}</span></td>'
            f"<td>{_esc(f.message)}</td>"
            "</tr>"
        )
    rows = "".join(row_items)
    filter_tip = _tip(
        "Filter table rows client-side by finding severity (All, Critical, Warning, or Info).",
        title="Severity Filter",
    )
    head = (
        _th("Code", "Canonical GeoSTARS XXX-NN check code.")
        + _th("Step", "Validation component that emitted this finding.")
        + _th("Check", "Specific rule or rubric criterion evaluated.")
        + _th("Status", "Check pass/warn/fail/skip outcome.")
        + _th("Severity", "Severity tier (CRITICAL, WARNING, or INFO).")
        + _th("Message", "Human-readable diagnostic finding and evidence.")
    )
    return f"""
    <section id="consolidated-findings" class="card ve-section">
      <div class="findings-header">
        <div>
          <span class="section-eyebrow">Audit Findings</span>
          <h2 class="section-heading">Consolidated Findings ({len(findings)}){sec_tip}</h2>
        </div>
        <div class="filter-bar">
          <button type="button" class="filter-btn active"
                  onclick="filterFindings('all', this)">All</button>
          <button type="button" class="filter-btn"
                  onclick="filterFindings('critical', this)">Critical</button>
          <button type="button" class="filter-btn"
                  onclick="filterFindings('warning', this)">Warning</button>
          <button type="button" class="filter-btn"
                  onclick="filterFindings('info', this)">Info</button>
          {filter_tip}
        </div>
      </div>
      <div class="table-wrapper">
      <table class="data-table">
        <thead>
          <tr>
            {head}
          </tr>
        </thead>
        <tbody id="all-findings-body">{rows}</tbody>
      </table>
      </div>
    </section>
    """


_CSS = """
:root {
  color-scheme: light;
  --bg: #f6f4ef;
  --bg-recessed: #eeeae1;
  --surface: #ffffff;
  --surface-alt: #fbfaf7;
  --thead-bg: #f1ede4;
  --row-hover: #f5f0e6;
  --border: #ded8cc;
  --border-strong: #c7bfb0;
  --text: #18222c;
  --text-secondary: #465462;
  --muted: #6e7b88;
  --ice: #0369a1;
  --ice-soft: #e0f2fe;
  --slate-deep: #1e3a5f;
  --pass-bg: #ecfccb;
  --pass-fg: #3f6212;
  --warn-bg: #fef3c7;
  --warn-fg: #b45309;
  --fail-bg: #ffe4e6;
  --fail-fg: #be123c;
  --skip-bg: #eeeae1;
  --skip-fg: #465462;
  --run-bg: #e0f2fe;
  --run-fg: #0369a1;
  --code-bg: #16202a;
  --code-fg: #e5ecf2;
  --radius-sm: 6px;
  --radius: 10px;
  --radius-lg: 14px;
  --shadow-sm: 0 1px 3px rgba(24, 34, 44, 0.05);
  --shadow-md: 0 8px 26px rgba(24, 34, 44, 0.07);
  --font-serif: 'Instrument Serif', Georgia, serif;
  --font-body: 'DM Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  --font-mono: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace;
}
*, *::before, *::after { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0;
  font-family: var(--font-body);
  background-color: var(--bg);
  background-image:
    radial-gradient(circle at 85% 6%, rgba(8, 145, 178, 0.06), transparent 42%),
    radial-gradient(circle at 12% 30%, rgba(190, 18, 60, 0.04), transparent 38%),
    linear-gradient(to right, rgba(24, 34, 44, 0.025) 1px, transparent 1px),
    linear-gradient(to bottom, rgba(24, 34, 44, 0.025) 1px, transparent 1px);
  background-size: 100% 100%, 100% 100%, 36px 36px, 36px 36px;
  color: var(--text);
  line-height: 1.58;
  display: flex;
  min-height: 100dvh;
}
.ve-nav {
  position: sticky;
  top: 0;
  height: 100dvh;
  width: 264px;
  flex-shrink: 0;
  overflow-y: auto;
  padding: 2rem 1.15rem;
  border-right: 1px solid var(--border);
  background: rgba(251, 250, 247, 0.94);
  backdrop-filter: blur(10px);
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 1.5rem;
}
.ve-nav-brand { padding: 0 0.5rem 1rem; border-bottom: 1px solid var(--border); }
.ve-nav-kicker {
  font-family: var(--font-mono);
  font-size: 0.68rem;
  text-transform: uppercase;
  letter-spacing: 0.09em;
  color: var(--ice);
  font-weight: 600;
  display: block;
  margin-bottom: 0.25rem;
}
.ve-nav-title {
  font-family: var(--font-serif);
  font-size: 1.32rem;
  line-height: 1.18;
  color: var(--text);
  word-break: break-word;
}
.ve-nav-list {
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
  margin: 1rem 0 0;
  padding: 0;
}
.ve-nav-link {
  display: flex;
  align-items: center;
  gap: 0.55rem;
  padding: 0.48rem 0.7rem;
  border-radius: var(--radius-sm);
  color: var(--text-secondary);
  text-decoration: none;
  font-size: 0.85rem;
  font-weight: 500;
  transition: background 0.15s ease, color 0.15s ease;
}
.ve-nav-link:hover { background: var(--bg-recessed); color: var(--text); }
.ve-nav-link.active { background: var(--ice-soft); color: var(--ice); font-weight: 600; }
.ve-nav-num { font-family: var(--font-mono); font-size: 0.72rem; opacity: 0.75; }
.ve-nav-meta {
  padding: 0.85rem;
  border-radius: var(--radius-sm);
  background: var(--bg-recessed);
  border: 1px solid var(--border);
  font-size: 0.76rem;
  color: var(--text-secondary);
}
.ve-nav-meta strong {
  display: block;
  font-family: var(--font-mono);
  font-size: 0.73rem;
  color: var(--text);
  margin-bottom: 0.25rem;
}
.ve-nav-actions { display: flex; flex-direction: column; gap: 0.45rem; margin-top: 0.65rem; }
.ve-nav-map-btn, .ve-nav-audit-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 0.42rem 0.65rem;
  border-radius: var(--radius-sm);
  text-decoration: none;
  font-size: 0.76rem;
  font-weight: 600;
}
.ve-nav-map-btn { background: var(--ice); color: #ffffff; }
.ve-nav-map-btn:hover { background: var(--slate-deep); }
.ve-nav-audit-btn {
  background: var(--surface);
  color: var(--ice);
  border: 1px solid var(--border-strong);
}
.ve-nav-audit-btn:hover { border-color: var(--ice); }
.ve-main {
  flex: 1;
  min-width: 0;
  max-width: 1180px;
  margin: 0 auto;
  padding: 2.3rem 2.8rem 4rem;
}
.ve-section { scroll-margin-top: 1.5rem; margin-bottom: 2rem; }
h1, h2, h3, h4 { margin: 0 0 10px; }
h1.hero-title {
  font-family: var(--font-serif);
  font-size: clamp(1.95rem, 3vw, 2.6rem);
  font-weight: 400;
  line-height: 1.12;
  margin-bottom: 6px;
}
h1.hero-title code {
  font-family: var(--font-mono);
  font-size: 0.62em;
  vertical-align: middle;
}
.section-eyebrow {
  font-family: var(--font-mono);
  font-size: 0.72rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--ice);
  margin-bottom: 0.2rem;
  display: block;
}
h2, h2.section-heading {
  font-family: var(--font-serif);
  font-size: clamp(1.5rem, 2.2vw, 1.95rem);
  font-weight: 400;
  line-height: 1.18;
  margin-bottom: 14px;
}
h3 { font-size: 1rem; font-weight: 700; }
h4 {
  font-family: var(--font-mono);
  font-size: 0.78rem;
  margin: 14px 0 8px;
  color: var(--muted);
  text-transform: uppercase;
  letter-spacing: 0.05em;
}
code {
  font-family: var(--font-mono);
  font-size: 0.8em;
  background: var(--bg-recessed);
  border: 1px solid var(--border);
  padding: 1px 5px;
  border-radius: 4px;
}
code.check-code {
  font-weight: 700;
  white-space: nowrap;
  border: 1px solid var(--border-strong);
}
.hero {
  background: var(--surface);
  border: 1px solid var(--border);
  border-top: 4px solid var(--ice);
  border-radius: var(--radius-lg);
  padding: 1.85rem 2.1rem;
  margin-bottom: 1.25rem;
  box-shadow: var(--shadow-md);
}
.card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 1.4rem 1.6rem;
  margin-bottom: 1.25rem;
  box-shadow: var(--shadow-sm);
}
.hero-top {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16px;
  flex-wrap: wrap;
}
.eyebrow {
  font-family: var(--font-mono);
  font-size: 0.72rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.09em;
  color: var(--ice);
  margin-bottom: 4px;
}
.meta-line {
  font-family: var(--font-mono);
  font-size: 0.76rem;
  color: var(--muted);
  margin-bottom: 8px;
}
.hero-badges { display: flex; flex-direction: column; align-items: flex-end; gap: 8px; }
.companion-row { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: 6px; }
.live-pill, .done-pill {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 4px 12px;
  border-radius: 999px;
  font-family: var(--font-mono);
  font-size: 0.73rem;
  font-weight: 600;
}
.live-pill { background: var(--run-bg); color: var(--run-fg); }
.done-pill {
  background: var(--bg-recessed);
  border: 1px solid var(--border);
  color: var(--text-secondary);
}
.companion-btn {
  display: inline-flex;
  align-items: center;
  padding: 5px 12px;
  border-radius: var(--radius-sm);
  background: var(--ice);
  color: #ffffff;
  text-decoration: none;
  font-size: 0.78rem;
  font-weight: 600;
}
.companion-btn:hover { background: var(--slate-deep); }
.companion-btn--secondary {
  background: var(--surface-alt);
  color: var(--ice);
  border: 1px solid var(--border-strong);
}
.companion-btn--secondary:hover { background: var(--ice-soft); border-color: var(--ice); }
.pulse-dot {
  width: 8px;
  height: 8px;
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
  padding: 3px 10px;
  border-radius: 999px;
  font-family: var(--font-mono);
  font-size: 0.73rem;
  font-weight: 700;
  letter-spacing: 0.04em;
}
.verdict-badge { padding: 5px 15px; font-size: 0.84rem; }
.badge-lg { padding: 4px 12px; font-size: 0.78rem; }
.status-pass { background: var(--pass-bg); color: var(--pass-fg); }
.status-warn { background: var(--warn-bg); color: var(--warn-fg); }
.status-fail { background: var(--fail-bg); color: var(--fail-fg); }
.status-skip, .status-pending { background: var(--skip-bg); color: var(--skip-fg); }
.status-running { background: var(--run-bg); color: var(--run-fg); }
.sev-pill {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 999px;
  font-family: var(--font-mono);
  font-size: 0.71rem;
  font-weight: 700;
}
.sev-critical { background: var(--fail-bg); color: var(--fail-fg); }
.sev-warning { background: var(--warn-bg); color: var(--warn-fg); }
.sev-info { background: var(--skip-bg); color: var(--skip-fg); }
.progress-wrap { margin: 14px 0 4px; }
.progress-header {
  display: flex;
  justify-content: space-between;
  font-size: 0.83rem;
  color: var(--text-secondary);
  margin-bottom: 6px;
}
.progress-track {
  height: 9px;
  background: var(--bg-recessed);
  border-radius: 999px;
  overflow: hidden;
}
.progress-fill {
  height: 100%;
  border-radius: 999px;
  transition: width 0.3s ease;
  background: var(--ice);
}
.progress-fill.status-pass { background: var(--pass-fg); }
.progress-fill.status-warn { background: var(--warn-fg); }
.progress-fill.status-fail { background: var(--fail-fg); }
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
  gap: 0.9rem;
}
.kpi-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 1rem 1.15rem;
  box-shadow: var(--shadow-sm);
}
.ve-kpi--ice { border-left: 3px solid var(--ice); }
.ve-kpi--retreat { border-left: 3px solid var(--fail-fg); }
.ve-kpi--amber { border-left: 3px solid var(--warn-fg); }
.ve-kpi--sage { border-left: 3px solid var(--pass-fg); }
.kpi-label {
  font-size: 0.73rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--text-secondary);
}
.kpi-value {
  font-family: var(--font-mono);
  font-size: 1.55rem;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  margin-top: 4px;
}
.kpi-crit .kpi-value { color: var(--fail-fg); }
.kpi-warn .kpi-value { color: var(--warn-fg); }
.kpi-info .kpi-value { color: var(--pass-fg); }
.stepper {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(158px, 1fr));
  gap: 10px;
}
.step-pill {
  display: block;
  text-decoration: none;
  color: inherit;
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 10px 12px;
  background: var(--surface-alt);
  transition: transform 0.12s ease, border-color 0.12s ease;
}
.step-pill:hover { transform: translateY(-1px); border-color: var(--ice); }
.step-pill.status-running {
  border-color: var(--ice);
  box-shadow: 0 0 0 2px rgba(3, 105, 161, 0.18);
}
.step-pill-num {
  font-family: var(--font-mono);
  font-size: 0.71rem;
  color: var(--muted);
  font-weight: 600;
}
.step-pill-title { font-size: 0.88rem; font-weight: 700; margin: 2px 0 8px; }
.step-pill-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 6px;
  font-size: 0.74rem;
}
.question-box {
  background: var(--surface-alt);
  border: 1px solid var(--border);
  border-left: 4px solid var(--ice);
  padding: 12px 16px;
  border-radius: var(--radius-sm);
  font-size: 0.98rem;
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
  border-radius: var(--radius);
  padding: 14px;
  overflow-x: auto;
}
pre.mermaid {
  margin: 0;
  white-space: pre-wrap;
  word-break: break-word;
  font-family: var(--font-mono);
  font-size: 0.82rem;
}
pre.code-block {
  margin: 8px 0 0;
  white-space: pre-wrap;
  word-break: break-word;
  font-family: var(--font-mono);
  font-size: 0.79rem;
  line-height: 1.55;
  background: var(--code-bg);
  color: var(--code-fg);
  padding: 14px 16px;
  border-radius: var(--radius-sm);
  max-height: 440px;
  overflow: auto;
}
.step-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  margin-bottom: 6px;
}
.step-kicker {
  font-family: var(--font-mono);
  font-size: 0.74rem;
  color: var(--ice);
  margin-bottom: 2px;
}
.step-desc { font-size: 0.88rem; color: var(--text-secondary); }
.step-note { margin: 6px 0 12px; font-style: italic; color: var(--muted); }
.running-banner {
  display: flex;
  align-items: center;
  gap: 10px;
  background: var(--run-bg);
  color: var(--run-fg);
  padding: 10px 14px;
  border-radius: var(--radius-sm);
  font-weight: 600;
}
.chip-row { display: flex; flex-wrap: wrap; gap: 8px; margin: 10px 0 14px; }
.chip {
  background: var(--bg-recessed);
  border: 1px solid var(--border);
  padding: 4px 10px;
  border-radius: 999px;
  font-family: var(--font-mono);
  font-size: 0.77rem;
}
.table-wrapper {
  width: 100%;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  overflow-x: auto;
  margin: 10px 0 14px;
}
.data-table { width: 100%; border-collapse: collapse; margin: 0; font-size: 0.85rem; }
.data-table th, .data-table td {
  text-align: left;
  padding: 8px 11px;
  border-bottom: 1px solid var(--border);
  vertical-align: top;
}
.data-table th {
  background: var(--thead-bg);
  border-bottom: 2px solid var(--border-strong);
  font-weight: 600;
  font-size: 0.73rem;
  text-transform: uppercase;
  letter-spacing: 0.045em;
  color: var(--text-secondary);
}
.data-table tbody tr:nth-child(even) { background: var(--surface-alt); }
.data-table tbody tr:hover { background: var(--row-hover); }
.mini-bar {
  width: 110px;
  height: 8px;
  background: var(--bg-recessed);
  border-radius: 999px;
  overflow: hidden;
}
.mini-bar-fill { height: 100%; border-radius: 999px; background: var(--pass-fg); }
.mini-bar-fill.status-warn { background: var(--warn-fg); }
.mini-bar-fill.status-fail { background: var(--fail-fg); }
.findings-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  flex-wrap: wrap;
  gap: 10px;
  margin-bottom: 8px;
}
.filter-bar { display: flex; flex-wrap: wrap; gap: 6px; }
.filter-btn {
  border: 1px solid var(--border);
  background: var(--surface-alt);
  color: var(--text-secondary);
  padding: 4px 12px;
  border-radius: 999px;
  font-family: var(--font-body);
  font-size: 0.8rem;
  font-weight: 600;
  cursor: pointer;
}
.filter-btn:hover { border-color: var(--ice); color: var(--ice); }
.filter-btn.active { background: var(--ice); color: #ffffff; border-color: var(--ice); }
details { margin-top: 10px; }
summary { cursor: pointer; font-weight: 600; font-size: 0.88rem; }
details.ve-details {
  margin-top: 0;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  overflow: hidden;
}
details.ve-details summary {
  padding: 0.8rem 1.05rem;
  background: var(--surface-alt);
  display: flex;
  align-items: center;
  justify-content: space-between;
  list-style: none;
}
details.ve-details summary::-webkit-details-marker { display: none; }
details.ve-details summary::after {
  content: '+ Expand';
  font-family: var(--font-mono);
  font-size: 0.74rem;
  color: var(--ice);
}
details.ve-details[open] summary { border-bottom: 1px solid var(--border); }
details.ve-details[open] summary::after { content: '- Collapse'; }
.details-body { padding: 1rem; }
.muted { color: var(--muted); font-size: 0.86rem; }
.exec-summary { margin: 10px 0 0; font-size: 0.96rem; color: var(--text-secondary); }
.footer {
  text-align: center;
  color: var(--muted);
  font-size: 0.8rem;
  margin-top: 24px;
  padding-top: 16px;
  border-top: 1px solid var(--border);
}
@media (max-width: 1080px) {
  .ve-main { padding: 1.8rem 1.4rem 3rem; }
}
@media (max-width: 860px) {
  body { flex-direction: column; }
  .ve-nav {
    height: auto;
    width: 100%;
    padding: 0.55rem 0.75rem;
    border-right: none;
    border-bottom: 1px solid var(--border);
    z-index: 100;
  }
  .ve-nav-brand, .ve-nav-meta { display: none; }
  .ve-nav-list { flex-direction: row; overflow-x: auto; margin-top: 0; gap: 0.35rem; }
  .ve-nav-link { white-space: nowrap; border-radius: 999px; font-size: 0.78rem; }
  .ve-main { padding: 1.4rem 1rem 2.5rem; }
  .hero { padding: 1.35rem; }
}
"""
