"""Editorial, interactive question-specific scientific HTML report renderer.

Inspired by alpine/cartographic scientific monographs: warm paper palette, sticky
sidebar navigation, hero KPI answer cards, Chart.js answer and sensitivity graphs,
zoomable/pannable Mermaid v11 EO pipeline DAG, surfaced validation caveats, and
cross-linked workspace artifacts.
"""

from __future__ import annotations

import html
import json
import math
from pathlib import Path
from typing import Any

from geostars_core.core.errors import PipelineError
from geostars_core.pipelines.structured_output import StructuredResultItem, parse_result_xml
from geostars_core.reporting import (
    HELP_POPOVER_BUNDLE,
    HELP_POPOVER_CSS,
    render_help_link,
)
from geostars_core.validation import (
    CHECK_CATALOG,
    VALIDATION_MODE_LABELS,
    Severity,
    ValidationMode,
    ValidationStatus,
)
from geostars_validation.question_models import (
    ArtifactItem,
    BadgeTone,
    BreakdownTable,
    CaveatItem,
    ChartDataset,
    ChartSpec,
    KPIAccent,
    KPIItem,
    MethodologyNote,
    QuestionBrief,
)
from geostars_validation.state import LiveValidationState, StepExecutionState, atomic_write_text

_CHARTJS_CDN = "https://cdn.jsdelivr.net/npm/chart.js@4/dist/chart.umd.min.js"
_MERMAID_CDN = "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs"
_FONTS_HREF = (
    "https://fonts.googleapis.com/css2?family=DM+Sans:ital,opsz,wght@0,9..40,400..700;"
    "1,9..40,400..600&family=Instrument+Serif:ital@0;1&family=JetBrains+Mono:"
    "wght@400;500;600&display=swap"
)

_PALETTE: tuple[str, ...] = (
    "#0369a1",
    "#be123c",
    "#b45309",
    "#3f6212",
    "#0891b2",
    "#c2410c",
)


def render_question_report_html(
    state: LiveValidationState,
    *,
    brief: QuestionBrief | None = None,
    sensitivity_sweep: dict[str, Any] | None = None,
    validation_report_href: str = "validation_report.html",
    index_href: str | None = None,
) -> str:
    """Render a question-specific editorial HTML report from state and optional brief/sweep."""
    effective_brief = brief or QuestionBrief()
    steps = state.ordered_steps()
    parsed_answers = _parse_candidate_results(state.answer_text)
    overall = state.overall_status or state.current_overall_status()

    title = effective_brief.title.strip() or _derive_title(state)
    kicker = effective_brief.kicker.strip() or "GeoSTARS EO Analysis Report"
    pills = effective_brief.metadata_pills or _derive_metadata_pills(state, overall)
    exec_summary = effective_brief.executive_summary.strip() or _derive_executive_summary(
        state, parsed_answers, overall
    )

    kpis = effective_brief.kpis or _derive_kpis(state, parsed_answers, sensitivity_sweep)

    chart_registry: list[dict[str, Any]] = []
    sec2_html = _render_section_breakdown(
        state,
        effective_brief,
        parsed_answers,
        sensitivity_sweep,
        chart_registry,
    )
    sec3_html = _render_section_dag(state, effective_brief)
    sec4_html = _render_section_sensitivity(
        state,
        effective_brief,
        sensitivity_sweep,
        chart_registry,
    )
    sec5_html = _render_section_caveats(
        state,
        effective_brief,
        steps,
        validation_report_href,
    )
    sec6_html, map_artifact = _render_section_artifacts(
        state,
        effective_brief,
        sensitivity_sweep,
        validation_report_href,
    )

    sidebar_title = (
        effective_brief.sidebar_summary_title.strip()
        or f"Validation: {overall.value.upper()}"
    )
    sidebar_body = (
        effective_brief.sidebar_summary_body.strip()
        or _derive_sidebar_body(state, steps)
    )
    sidebar_map_btn = (
        f'<a class="ve-nav-map-btn" href="{_esc(map_artifact.href)}" '
        f'target="_blank" rel="noopener">Open Interactive Map &#x2197;</a>'
        if map_artifact is not None
        else ""
    )
    sidebar_audit_btn = (
        f'<a class="ve-nav-audit-btn" href="{_esc(validation_report_href)}">'
        f"Validation Audit Report &#x2197;</a>"
    )
    resolved_index_href = index_href if index_href is not None else state.index_href
    sidebar_index_btn = (
        f'<a class="ve-nav-audit-btn" href="{_esc(resolved_index_href)}">'
        f"Output Asset Index &#x2197;</a>"
        if resolved_index_href
        else ""
    )

    pills_html = "".join(
        f'<span class="meta-pill{" meta-pill--accent" if idx == 0 else ""}">{_esc(p)}</span>'
        for idx, p in enumerate(pills)
    )
    pills_tip = _tip(
        "Context pills summarizing validation outcome, question ID, satellite datasets, and "
        "observation timeframe.",
        title="Study Metadata",
    )
    exec_tip = _tip(
        "Headline scientific synthesis answering the Earth Observation question alongside "
        "overall GeoSTARS validation status.",
        title="Executive Summary",
    )
    sidebar_kicker_tip = _tip(
        "Reader-facing scientific monograph synthesizing headline EO metrics, verification "
        "charts, workflow DAG, parameter sensitivity, caveats, and reproducible artifacts.",
        title="Scientific Question Report",
    )
    sidebar_sum_tip = _tip(
        "Pass, warning, failure, and skip counts across all steps in the companion validation "
        "audit.",
        title="Validation Rollup",
    )
    kpis_html = _render_kpi_grid(kpis)
    chart_json = _safe_json_for_script(chart_registry)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{_esc(title)} &mdash; GeoSTARS Scientific Report</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="{_FONTS_HREF}" rel="stylesheet" />
  <script src="{_CHARTJS_CDN}"></script>
  <style>
{_CSS}
{HELP_POPOVER_CSS}
  </style>
</head>
<body>
  <nav class="ve-nav" id="ve-nav" aria-label="Report Sections">
    <div>
      <div class="ve-nav-brand">
        <span class="ve-nav-kicker">{_esc(kicker)}{sidebar_kicker_tip}</span>
        <div class="ve-nav-title">{_esc(title)}</div>
      </div>
      <ul class="ve-nav-list">
        <li><a href="#overview" class="ve-nav-link active">
          <span class="ve-nav-num">01</span>Answer &amp; KPIs
        </a></li>
        <li><a href="#breakdown" class="ve-nav-link">
          <span class="ve-nav-num">02</span>Answer Breakdown
        </a></li>
        <li><a href="#pipeline-dag" class="ve-nav-link">
          <span class="ve-nav-num">03</span>EO Pipeline DAG
        </a></li>
        <li><a href="#sensitivity-analysis" class="ve-nav-link">
          <span class="ve-nav-num">04</span>Sensitivity Analysis
        </a></li>
        <li><a href="#caveats-audit" class="ve-nav-link">
          <span class="ve-nav-num">05</span>Caveats &amp; Audit
        </a></li>
        <li><a href="#artifacts" class="ve-nav-link">
          <span class="ve-nav-num">06</span>Code &amp; Artifacts
        </a></li>
      </ul>
    </div>
    <div class="ve-nav-meta">
      <strong>{_esc(sidebar_title)}{sidebar_sum_tip}</strong>
      {_esc(sidebar_body)}
      <div class="ve-nav-actions">
        {sidebar_map_btn}
        {sidebar_audit_btn}
        {sidebar_index_btn}
      </div>
    </div>
  </nav>

  <main class="ve-main" id="ve-main">
    <section id="overview" class="ve-section">
      <div class="hero-banner">
        <div class="hero-meta-row">
          {pills_html}{pills_tip}
        </div>
        <h1 class="hero-title">{_esc(title)}</h1>
        <p class="hero-question"><strong>Question:</strong> {_esc(state.question)}</p>
        <p class="hero-subtitle">{_esc(exec_summary)}{exec_tip}</p>
      </div>
      {kpis_html}
    </section>

    {sec2_html}
    {sec3_html}
    {sec4_html}
    {sec5_html}
    {sec6_html}

    <footer class="ve-footer">
      Generated by <code>geostars-validation</code> &bull; Question ID
      <code>{_esc(state.question_id)}</code> &bull; Updated {_esc(state.updated_at)}
    </footer>
  </main>
  {HELP_POPOVER_BUNDLE}

  <script id="geostars-chart-data" type="application/json">{chart_json}</script>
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
        }},
        flowchart: {{ htmlLabels: false, curve: "basis", padding: 16 }}
      }});
      await mermaid.run({{ querySelector: ".mermaid" }});
    }} catch (_err) {{
      // Offline fallback: <pre class="mermaid"> displays clean raw Mermaid syntax.
    }}
  </script>
  <script>
{_CLIENT_JS}
  </script>
</body>
</html>
"""


def write_question_report_html(
    state: LiveValidationState,
    output_path: Path,
    *,
    brief: QuestionBrief | None = None,
    sensitivity_sweep: dict[str, Any] | None = None,
    validation_report_href: str = "validation_report.html",
    index_href: str | None = None,
) -> Path:
    """Render and atomically write ``question_report.html`` with ``0o644`` permissions."""
    rendered = render_question_report_html(
        state,
        brief=brief,
        sensitivity_sweep=sensitivity_sweep,
        validation_report_href=validation_report_href,
        index_href=index_href,
    )
    atomic_write_text(output_path, rendered)
    return output_path


# ------------------------------------------------------------------
# Section builders
# ------------------------------------------------------------------


def _render_kpi_grid(kpis: list[KPIItem]) -> str:
    if not kpis:
        return ""
    cards: list[str] = []
    for idx, kpi in enumerate(kpis):
        accent_cls = _kpi_accent_class(kpi.accent, idx)
        val_cls = _kpi_value_class(kpi.accent)
        range_html = (
            f'<div class="kpi-range">{_esc(kpi.sensitivity_range)}</div>'
            if kpi.sensitivity_range
            else ""
        )
        sub_html = f'<p class="kpi-sub">{_esc(kpi.subtitle)}</p>' if kpi.subtitle else ""
        unit_html = f'<span class="kpi-unit">{_esc(kpi.unit)}</span>' if kpi.unit else ""
        kpi_expl = kpi.explanation.strip() or (
            f"Headline quantitative Earth Observation output '{kpi.label}'"
            + (f" measured in {kpi.unit}." if kpi.unit else ".")
            + (f" {kpi.subtitle}" if kpi.subtitle else "")
            + (
                f" Observed parameter sensitivity span: {kpi.sensitivity_range}."
                if kpi.sensitivity_range
                else ""
            )
        )
        kpi_tip = _tip(kpi_expl, title=kpi.label)
        cards.append(
            f'<article class="ve-kpi {accent_cls}">'
            f'<span class="kpi-label">{_esc(kpi.label)}{kpi_tip}</span>'
            f'<div class="kpi-value-row">'
            f'<span class="kpi-value {val_cls}">{_esc(kpi.value)}</span>'
            f"{unit_html}"
            f"</div>"
            f"{sub_html}"
            f"{range_html}"
            f"</article>"
        )
    col_cls = "kpi-grid--two" if len(kpis) <= 2 else ""
    return f'<div class="kpi-grid {col_cls}">{"".join(cards)}</div>'


def _render_section_breakdown(
    state: LiveValidationState,
    brief: QuestionBrief,
    parsed_answers: list[StructuredResultItem],
    sensitivity_sweep: dict[str, Any] | None,
    chart_registry: list[dict[str, Any]],
) -> str:
    lead = brief.breakdown_lead.strip() or (
        "Quantitative outputs extracted from the Earth Engine analysis alongside independent "
        "replication measurements and reference ground-truth checks where available."
    )

    charts_to_render = list(brief.charts)
    if not charts_to_render:
        auto_rep_chart = _build_auto_replication_chart(state)
        if auto_rep_chart is not None:
            charts_to_render.append(auto_rep_chart)

    charts_html = _render_chart_cards(charts_to_render, chart_registry, prefix="bd")

    tables_html_parts = [_render_custom_table(tbl) for tbl in brief.breakdown_tables]
    if not tables_html_parts:
        auto_tbl = _render_auto_answers_table(state, parsed_answers, sensitivity_sweep)
        if auto_tbl:
            tables_html_parts.append(auto_tbl)

    raw_answer_details = ""
    if state.answer_text:
        raw_tip = _tip(
            "Complete unedited output text (including <RESULT> XML blocks or prose) emitted by "
            "the candidate EO pipeline.",
            title="Raw Candidate Answer",
        )
        raw_answer_details = (
            '<details class="ve-details">'
            f"<summary><span>View Full Raw Candidate Answer Text{raw_tip}</span></summary>"
            f'<div class="details-body"><pre class="ve-code">{_esc(state.answer_text)}</pre></div>'
            "</details>"
        )

    body = "".join([charts_html, *tables_html_parts, raw_answer_details])
    if not body:
        body = (
            '<div class="callout">No structured numerical outputs were supplied for '
            "breakdown tabulation.</div>"
        )

    sec_tip = _tip(
        "Compares reported quantitative EO metrics against independent Step 5 GEE replication "
        "runs, ground-truth references, and parameter sensitivity spans.",
        title="Quantitative Answer Breakdown",
    )
    return f"""
    <section id="breakdown" class="ve-section">
      <span class="section-eyebrow">02 &middot; Quantitative Answer Breakdown</span>
      <h2 class="section-heading">Extracted Answers &amp; Verification Comparisons{sec_tip}</h2>
      <p class="section-lead">{_esc(lead)}</p>
      {body}
    </section>
    """


def _render_section_dag(state: LiveValidationState, brief: QuestionBrief) -> str:
    lead = brief.dag_lead.strip() or (
        "Abstract Earth Observation computation DAG verified for structural integrity "
        "(INT-01..08), dataset STAC availability (SAN-01..05), and scientific ordering."
    )
    graph_src = state.final_graph or state.original_graph
    dag_ctrl_tip = _tip(
        "Interactive Mermaid workflow diagram: drag to pan, scroll to zoom, click 1:1 to fit, "
        "or click the fullscreen icon. Root nodes represent GEE datasets, intermediate nodes "
        "represent spatial/spectral operations, and leaf nodes represent final outputs.",
        title="Interactive EO Workflow DAG",
    )
    if graph_src:
        dag_html = f"""
      <div class="diagram-shell" id="dag-shell">
        <div class="mermaid-wrap">
          <div class="zoom-controls">
            <button type="button" data-action="zoom-in" title="Zoom in">+</button>
            <button type="button" data-action="zoom-out" title="Zoom out">&minus;</button>
            <button type="button" data-action="reset" title="Fit to view">1:1</button>
            <button type="button" data-action="expand" title="Toggle fullscreen">&#x26F6;</button>
            {dag_ctrl_tip}
          </div>
          <div class="mermaid-viewport" id="dag-viewport">
            <div class="mermaid-canvas" id="dag-canvas">
              <pre class="mermaid">{_esc(graph_src)}</pre>
            </div>
          </div>
        </div>
      </div>"""
    else:
        dag_html = (
            '<div class="callout callout--amber"><strong>No Mermaid DAG supplied:</strong> '
            "The pipeline was evaluated without an execution graph.</div>"
        )

    notes = brief.methodology_notes or _derive_methodology_notes(state)
    notes_html = ""
    if notes:
        cards = []
        for note in notes[:3]:
            note_expl = note.explanation.strip() or (
                f"Methodological design rationale and validation summary for '{note.title}'."
            )
            cards.append(
                '<div class="ve-card--recessed">'
                f'<div class="card-title"><span>{_esc(note.title)}'
                f"{_tip(note_expl, title=note.title)}</span></div>"
                f'<p class="note-body">{_esc(note.body)}</p>'
                "</div>"
            )
        notes_html = f'<div class="ve-grid-3">{"".join(cards)}</div>'

    sec_tip = _tip(
        "Visualizes the validated Earth Observation processing pipeline from raw satellite "
        "collections through cloud masking, spectral indices, and spatial reductions.",
        title="EO Computation Graph",
    )
    return f"""
    <section id="pipeline-dag" class="ve-section">
      <span class="section-eyebrow">03 &middot; Validated Earth Observation Pipeline</span>
      <h2 class="section-heading">Computation Graph &amp; Methodological Choices{sec_tip}</h2>
      <p class="section-lead">{_esc(lead)}</p>
      {dag_html}
      {notes_html}
    </section>
    """


def _render_section_sensitivity(
    state: LiveValidationState,
    brief: QuestionBrief,
    sensitivity_sweep: dict[str, Any] | None,
    chart_registry: list[dict[str, Any]],
) -> str:
    lead = brief.sensitivity_lead.strip() or (
        "Perturbation and parameter sensitivity evaluation quantifying how sensitive the "
        "reported answers are to temporal, spatial, threshold, and dataset assumptions."
    )

    blocks: list[str] = []

    # 1. geostars-gee-analysis multi-parameter sweep (if provided)
    if sensitivity_sweep and isinstance(sensitivity_sweep.get("sensitivity"), dict):
        sweep_charts = _build_sweep_charts(sensitivity_sweep)
        if sweep_charts:
            blocks.append(
                _render_chart_cards(sweep_charts, chart_registry, prefix="sweep", compact=True)
            )
        sweep_table = _render_sweep_table(sensitivity_sweep)
        if sweep_table:
            blocks.append(sweep_table)
        plot_ref = _find_sensitivity_plot_href(brief, sensitivity_sweep)
        if plot_ref:
            plot_tip = _tip(
                "Static Matplotlib grid figure generated inside the geostars-gee-analysis "
                "container plotting each output metric (rows) against each perturbed input "
                "parameter "
                "(columns), with red dots marking baseline values.",
                title="Multi-Variable Sensitivity Grid",
            )
            blocks.append(
                '<details class="ve-details">'
                "<summary><span>View Container-Generated Multi-Variable Sensitivity Plot "
                f"(<code>{_esc(plot_ref)}</code>){plot_tip}</span></summary>"
                '<div class="details-body">'
                f'<img src="{_esc(plot_ref)}" alt="Sensitivity sweep grid plot" loading="lazy" />'
                "</div></details>"
            )

    # 2. Step 7 geostars-sensitivity perturbation results
    sens_step = state.steps.get("sensitivity")
    sens_meta = (
        sens_step.result.metadata
        if sens_step is not None and sens_step.result is not None
        else {}
    )
    pert_map = sens_meta.get("perturbation_results")
    if isinstance(pert_map, dict) and any(isinstance(v, dict) for v in pert_map.values()):
        tol = float(sens_meta.get("tolerance", 0.15))
        pert_charts = _build_step7_perturbation_charts(pert_map, tol)
        blocks.append(
            _render_chart_cards(pert_charts, chart_registry, prefix="pert", compact=True)
        )
        blocks.append(_render_step7_perturbation_table(pert_map, tol))
    elif not blocks:
        skip_reason = (
            sens_meta.get("skip_reason")
            or (sens_step.note if sens_step is not None and sens_step.note else "")
            or "No perturbation runs or parameter sweep results were recorded."
        )
        blocks.append(
            '<div class="callout callout--amber">'
            "<strong>Sensitivity Analysis Skipped / Unavailable:</strong> "
            f"{_esc(skip_reason)}</div>"
        )

    sec_tip = _tip(
        "Quantifies numerical stability when varying tunable parameters (thresholds, cloud "
        "cutoffs, buffers) or perturbing time windows, spatial bounds, and datasets.",
        title="Sensitivity & Robustness Analysis",
    )
    return f"""
    <section id="sensitivity-analysis" class="ve-section">
      <span class="section-eyebrow">04 &middot; Sensitivity &amp; Robustness Analysis</span>
      <h2 class="section-heading">Response of Key Metrics Under Perturbations{sec_tip}</h2>
      <p class="section-lead">{_esc(lead)}</p>
      {"".join(blocks)}
    </section>
    """


def _render_section_caveats(
    state: LiveValidationState,
    brief: QuestionBrief,
    steps: list[StepExecutionState],
    validation_report_href: str,
) -> str:
    lead = brief.caveats_lead.strip() or (
        "Scientific limitations, methodological assumptions, external literature/web context, "
        "and validation findings surfaced across Steps 1-8 that frame how the reported numbers "
        "should be interpreted."
    )

    caveats = list(brief.caveats)
    covered_ids = {cid.upper() for item in caveats for cid in item.check_ids}
    auto_caveats = _derive_caveats_from_findings(steps, covered_ids)
    all_caveats = [*caveats, *auto_caveats]

    if all_caveats:
        cards: list[str] = []
        for idx, cav in enumerate(all_caveats, start=1):
            badge_cls = _badge_tone_class(cav.badge_tone)
            ids_html = (
                '<div class="check-id-row">'
                + "".join(_check_code_html(cid) for cid in cav.check_ids)
                + "</div>"
                if cav.check_ids
                else ""
            )
            interp_cls = "callout--amber" if cav.badge_tone in {"moderate", "alert"} else ""
            interp_html = (
                f'<div class="callout {interp_cls}" style="margin-top:0.8rem;">'
                f"<strong>Interpretation:</strong> {_esc(cav.interpretation)}</div>"
                if cav.interpretation
                else ""
            )
            cav_expl = cav.explanation.strip() or (
                f"Scientific caveat or automated validation flag ({cav.badge}) affecting how "
                "the reported EO measurements should be interpreted."
            )
            cards.append(
                '<div class="ve-card">'
                '<div class="card-title">'
                f"<span>{idx}. {_esc(cav.title)}{_tip(cav_expl, title=cav.title)}</span>"
                f'<span class="badge {badge_cls}"><span class="badge__dot"></span>'
                f"{_esc(cav.badge)}</span>"
                "</div>"
                f"{ids_html}"
                f'<p class="caveat-body">{_esc(cav.body)}</p>'
                f"{interp_html}"
                "</div>"
            )
        caveats_html = f'<div class="ve-grid-2">{"".join(cards)}</div>'
    else:
        caveats_html = (
            '<div class="callout"><strong>No critical or warning caveats surfaced:</strong> '
            "All executed validation checks passed without domain or implementation flags.</div>"
        )

    lit_card_html = _render_litwebreview_summary_card(steps)

    scorecard_items = []
    for st in steps:
        st_label = st.status.value.upper() if st.status else st.run_state.upper()
        tone = _status_to_badge_tone(st.status)
        st_tip = _tip(
            f"{st.description} Executed via {st.server} (status: {st_label}).",
            title=f"Step {st.order}: {st.title}",
        )
        scorecard_items.append(
            '<div class="scorecard-item">'
            f'<span class="scorecard-step">Step {st.order} &middot; {_esc(st.title)}{st_tip}</span>'
            f'<span class="badge {_badge_tone_class(tone)}">'
            f'<span class="badge__dot"></span>{_esc(st_label)}</span>'
            "</div>"
        )
    mode_tag = (
        f" &middot; {_esc(VALIDATION_MODE_LABELS.get(state.mode, state.mode.value))}"
        if state.mode != ValidationMode.GEE_PIPELINE
        else ""
    )
    sc_tip = _tip(
        "Step-by-step pass/warn/fail/skip scorecard across the GeoSTARS validation workflow. "
        "Click 'Inspect Full Audit Report' to view every underlying check code and table.",
        title="Validation Scorecard",
    )
    scorecard_html = (
        '<div class="ve-card scorecard-card">'
        '<div class="card-title">'
        f"<span>{len(steps)}-Step GeoSTARS Validation Scorecard{mode_tag}{sc_tip}</span>"
        f'<a class="inline-link" href="{_esc(validation_report_href)}">'
        "Inspect Full Audit Report &#x2197;</a>"
        "</div>"
        f'<div class="scorecard-grid">{"".join(scorecard_items)}</div>'
        "</div>"
    )

    sec_tip = _tip(
        "Consolidates domain caveats, uncovered WARNING/CRITICAL validation findings, Step 8 "
        "external literature/web triangulation, and the full validation scorecard.",
        title="Caveats & Validation Audit",
    )
    return f"""
    <section id="caveats-audit" class="ve-section">
      <span class="section-eyebrow">05 &middot; Scientific Caveats &amp; Validation Audit</span>
      <h2 class="section-heading">Assumptions, Caveats &amp; Quality Summary{sec_tip}</h2>
      <p class="section-lead">{_esc(lead)}</p>
      {caveats_html}
      {lit_card_html}
      {scorecard_html}
    </section>
    """


def _render_litwebreview_summary_card(steps: list[StepExecutionState]) -> str:
    lit_step = next((s for s in steps if s.step == "litwebreview"), None)
    if lit_step is None or lit_step.result is None:
        return ""
    meta = lit_step.result.metadata
    sources = meta.get("sources") or []
    synthesis = str(meta.get("executive_synthesis", "")).strip()
    if not sources and not synthesis:
        return ""

    verdict = str(meta.get("consensus_verdict", "inconclusive"))
    tone: BadgeTone = (
        "robust"
        if verdict in {"strongly_supported", "broadly_consistent"}
        else ("alert" if verdict == "contradicted" else "moderate")
    )
    verdict_tip = _tip(
        "LIT-04 qualitative consensus verdict bounded by LIT-01 source comparability "
        "(Strongly Supported, Broadly Consistent, Partially Consistent, Inconclusive, "
        "Divergent, or Contradicted).",
        title="Consensus Verdict",
    )
    badge_html = (
        f'<span class="badge {_badge_tone_class(tone)}"><span class="badge__dot"></span>'
        f"{_esc(verdict.replace('_', ' ').title())}{verdict_tip}</span>"
    )
    synth_html = f'<p class="caveat-body">{_esc(synthesis)}</p>' if synthesis else ""

    source_items: list[str] = []
    for src in sources[:8]:
        if not isinstance(src, dict):
            continue
        title = str(src.get("title", "Untitled"))
        url = str(src.get("url", "")).strip()
        stype = str(src.get("source_type", "other_web")).replace("_", " ").title()
        eff_comp = str(
            src.get("effective_comparability") or src.get("comparability") or ""
        ).replace("_", " ").title()
        src_mm = src.get("mismatch_dimensions") or []
        if eff_comp and src_mm:
            mm_str = ", ".join(str(m).replace("_", " ") for m in src_mm)
            comp_txt = f"{eff_comp} ({mm_str})"
        else:
            comp_txt = eff_comp
        venue = str(src.get("venue_or_org", "")).strip()
        year = src.get("year")
        meta_txt = " | ".join(
            p for p in (stype, comp_txt, venue, str(year) if year else "") if p
        )
        finding = str(src.get("key_finding", "")).strip()
        sub = f"{meta_txt} - {finding}" if finding else meta_txt
        src_expl = (
            f"External {stype} reference ({comp_txt or 'Unclassified comparability'}). "
            f"{finding or 'Used for Step 8 literature & web triangulation.'}"
        )
        if url.startswith(("http://", "https://")):
            src_tip = _tip(src_expl, title=title, as_span=True)
            source_items.append(
                f'<a class="artifact-link" href="{_esc(url)}" target="_blank" rel="noopener">'
                f"<strong>{_esc(title)} &#x2197;{src_tip}</strong>"
                f"<span>{_esc(sub)}</span></a>"
            )
        else:
            src_tip = _tip(src_expl, title=title)
            source_items.append(
                '<div class="artifact-link">'
                f"<strong>{_esc(title)}{src_tip}</strong>"
                f"<span>{_esc(sub)}</span></div>"
            )
    sources_grid = (
        f'<div class="artifact-list" style="margin-top:0.85rem;">{"".join(source_items)}</div>'
        if source_items
        else ""
    )
    card_tip = _tip(
        "Summary of Step 8 (geostars-litwebreview) cross-checking candidate answers and Steps "
        "1-7 caveats against peer-reviewed journals, arXiv preprints, space/government "
        "agencies, scientific networks, and news.",
        title="External Literature & Web Evidence",
    )
    return (
        '<div class="ve-card scorecard-card">'
        '<div class="card-title">'
        f"<span>External Literature &amp; Web Evidence (Step 8){card_tip}</span>"
        f"{badge_html}"
        "</div>"
        f"{synth_html}"
        f"{sources_grid}"
        "</div>"
    )


def _render_section_artifacts(
    state: LiveValidationState,
    brief: QuestionBrief,
    sensitivity_sweep: dict[str, Any] | None,
    validation_report_href: str,
) -> tuple[str, ArtifactItem | None]:
    lead = brief.artifacts_lead.strip() or (
        "Companion audit outputs, scripts, interactive maps, and structured JSON artifacts "
        "supporting full reproducibility of this analysis."
    )

    artifacts = list(brief.artifacts)
    existing_hrefs = {a.href for a in artifacts}
    if validation_report_href not in existing_hrefs:
        artifacts.insert(
            0,
            ArtifactItem(
                title="validation_report.html",
                href=validation_report_href,
                description=(
                    "Complete 8-step GeoSTARS validation audit dashboard with check codes "
                    "(INT/SAN/CMP/FRM/MTH/REP/FAC/SEN/LIT), DAG corrections, truth tables, "
                    "and external literature/web citations."
                ),
            ),
        )
    if "validation_result.json" not in existing_hrefs:
        artifacts.append(
            ArtifactItem(
                title="validation_result.json",
                href="validation_result.json",
                description="Canonical JSON validation pipeline output for downstream automation.",
            )
        )

    map_artifact = next((a for a in artifacts if a.is_map), None)

    card_items: list[str] = []
    for art in artifacts:
        art_expl = art.explanation.strip() or (
            art.description.strip()
            or f"Persisted workspace deliverable '{art.title}' linked for reproducibility."
        )
        art_tip = _tip(art_expl, title=art.title, as_span=True)
        card_items.append(
            f'<a class="artifact-link" href="{_esc(art.href)}" target="_blank" rel="noopener">'
            f"<strong>{_esc(art.title)} &#x2197;{art_tip}</strong>"
            f"<span>{_esc(art.description)}</span>"
            "</a>"
        )
    cards_html = "".join(card_items)

    code_details = ""
    if state.code:
        code_tip = _tip(
            "Exact Google Earth Engine Python script (`gee_main()`) audited during validation.",
            title="Validated GEE Code",
        )
        code_details = (
            '<details class="ve-details">'
            f"<summary><span>Inspect Validated Earth Engine Analysis Code"
            f"{code_tip}</span></summary>"
            f'<div class="details-body"><pre class="ve-code">{_esc(state.code)}</pre></div>'
            "</details>"
        )

    sec_tip = _tip(
        "Links to companion reports, interactive maps, JSON validation outputs, and executable "
        "Earth Engine code generated in this workspace.",
        title="Reproducibility & Persisted Artifacts",
    )
    section_html = f"""
    <section id="artifacts" class="ve-section">
      <span class="section-eyebrow">06 &middot; Reproducibility &amp; Persisted Artifacts</span>
      <h2 class="section-heading">Code &amp; Linked Workspace Files{sec_tip}</h2>
      <p class="section-lead">{_esc(lead)}</p>
      <div class="artifact-list">{cards_html}</div>
      {code_details}
    </section>
    """
    return section_html, map_artifact


# ------------------------------------------------------------------
# Auto-derivation & Chart.js builders
# ------------------------------------------------------------------


def _parse_candidate_results(answer_text: str | None) -> list[StructuredResultItem]:
    if not answer_text or "<RESULT>" not in answer_text:
        return []
    try:
        return parse_result_xml(answer_text)
    except PipelineError:
        return []


def _derive_title(state: LiveValidationState) -> str:
    q = " ".join(state.question.split()).strip().rstrip("?")
    if len(q) > 84:
        q = q[:81].rstrip() + "..."
    return q or f"GeoSTARS Analysis Report ({state.question_id})"


def _derive_metadata_pills(
    state: LiveValidationState,
    overall: ValidationStatus,
) -> list[str]:
    pills = [f"Validation: {overall.value.upper()}", f"ID: {state.question_id}"]
    sanity = state.steps.get("sanity")
    if sanity and sanity.result:
        extractions = sanity.result.metadata.get("extractions") or []
        for entry in extractions[:3]:
            if isinstance(entry, dict) and entry.get("dataset"):
                pills.append(str(entry["dataset"]))
    if len(pills) == 2:
        integrity = state.steps.get("integrity")
        if integrity and integrity.result:
            for ds in (integrity.result.metadata.get("referenced_datasets") or [])[:3]:
                pills.append(str(ds))
    return pills


def _derive_executive_summary(
    state: LiveValidationState,
    parsed_answers: list[StructuredResultItem],
    overall: ValidationStatus,
) -> str:
    if state.summary:
        return state.summary
    if parsed_answers:
        highlights = "; ".join(
            f"{_pretty_var_name(it.variable_name)}: {it.value} {it.units}".strip()
            for it in parsed_answers[:4]
        )
        return (
            f"Primary Earth Engine outputs: {highlights}. "
            f"Overall 8-step GeoSTARS validation status: {overall.value.upper()}."
        )
    if state.answer_text:
        condensed = " ".join(state.answer_text.split())
        if len(condensed) > 360:
            condensed = condensed[:357].rstrip() + "..."
        return condensed
    return f"GeoSTARS validation completed with overall status {overall.value.upper()}."


def _derive_kpis(
    state: LiveValidationState,
    parsed_answers: list[StructuredResultItem],
    sensitivity_sweep: dict[str, Any] | None,
) -> list[KPIItem]:
    sweep_ranges = _compute_sweep_ranges(sensitivity_sweep)
    accents: tuple[KPIAccent, ...] = ("primary", "alert", "warn", "robust")
    kpis: list[KPIItem] = []

    for idx, item in enumerate(parsed_answers[:4]):
        span_text = sweep_ranges.get(item.variable_name, "")
        val_text = _format_number(item.value)
        kpis.append(
            KPIItem(
                label=_pretty_var_name(item.variable_name),
                value=val_text,
                unit=item.units,
                subtitle=f"Structured output ({item.variable_name})",
                sensitivity_range=span_text,
                accent=accents[idx % len(accents)],
            )
        )

    if kpis:
        return kpis

    # Fallback KPI from replication baseline when no <RESULT> XML blocks exist
    rep = state.steps.get("replication")
    if rep and rep.result and rep.result.metadata.get("baseline_value") is not None:
        base_val = rep.result.metadata["baseline_value"]
        kpis.append(
            KPIItem(
                label="Replicated GEE Metric",
                value=_format_number(base_val),
                subtitle="Primary numerical value from independent Step 5 GEE execution.",
                accent="primary",
            )
        )
    return kpis


def _derive_sidebar_body(
    state: LiveValidationState,
    steps: list[StepExecutionState],
) -> str:
    passed = sum(1 for st in steps if st.status == ValidationStatus.PASS)
    warned = sum(1 for st in steps if st.status == ValidationStatus.WARN)
    failed = sum(1 for st in steps if st.status in {ValidationStatus.FAIL, ValidationStatus.ERROR})
    skipped = sum(1 for st in steps if st.status == ValidationStatus.SKIP)
    return f"{passed} pass, {warned} warn, {failed} fail, {skipped} skip across {len(steps)} steps."


def _derive_methodology_notes(state: LiveValidationState) -> list[MethodologyNote]:
    notes: list[MethodologyNote] = []
    integ = state.steps.get("integrity")
    if integ and integ.result:
        meta = integ.result.metadata
        notes.append(
            MethodologyNote(
                title="DAG Structure (INT)",
                body=(
                    f"Validated {meta.get('node_count', 0)} nodes and "
                    f"{meta.get('edge_count', 0)} edges with "
                    f"{len(state.correction_timeline)} repair round(s)."
                ),
            )
        )
    san = state.steps.get("sanity")
    if san and san.result:
        checks = san.result.metadata.get("dataset_checks") or []
        found = sum(1 for c in checks if isinstance(c, dict) and c.get("stac_status") == "found")
        notes.append(
            MethodologyNote(
                title="Dataset Verification (SAN)",
                body=(
                    f"{found}/{len(checks)} referenced dataset(s) verified against "
                    "Google Earth Engine STAC metadata."
                    if checks
                    else f"Sanity step outcome: {san.result.status.value.upper()}."
                ),
            )
        )
    frm = state.steps.get("formulas")
    if frm and frm.result:
        indices = frm.result.metadata.get("detected_indices") or []
        arith = frm.result.metadata.get("arithmetic_expressions_checked", 0)
        idx_str = ", ".join(str(x) for x in indices) if indices else "no standard indices"
        notes.append(
            MethodologyNote(
                title="Formulas & Arithmetic (FRM/MTH)",
                body=(
                    f"Checked {idx_str} and verified {arith} inline arithmetic expression(s)."
                ),
            )
        )
    return notes


def _derive_caveats_from_findings(
    steps: list[StepExecutionState],
    covered_ids: set[str],
) -> list[CaveatItem]:
    derived: list[CaveatItem] = []
    for st in steps:
        if st.result is None:
            continue
        for finding in st.result.findings:
            if finding.severity not in {Severity.CRITICAL, Severity.WARNING}:
                continue
            if finding.check_id.upper() in covered_ids:
                continue
            tone: BadgeTone = "alert" if finding.severity == Severity.CRITICAL else "moderate"
            label = (
                "Critical Flag" if finding.severity == Severity.CRITICAL else "Validation Warning"
            )
            derived.append(
                CaveatItem(
                    title=f"{st.title}: {_pretty_var_name(finding.check_name)}",
                    badge=label,
                    badge_tone=tone,
                    body=finding.message,
                    interpretation=(
                        "Flagged during automated GeoSTARS validation; account for this "
                        "limitation when interpreting or acting on the reported answers."
                    ),
                    check_ids=[finding.check_id] if finding.check_id else [],
                )
            )
    return derived


def _build_auto_replication_chart(state: LiveValidationState) -> ChartSpec | None:
    rep = state.steps.get("replication")
    if rep is None or rep.result is None:
        return None
    meta = rep.result.metadata

    truth_rows = meta.get("truth_table") or []
    if truth_rows:
        labels = [str(r.get("sub_question") or f"Step {i + 1}") for i, r in enumerate(truth_rows)]
        return ChartSpec(
            title="Candidate vs. Replicated GEE vs. Ground Truth",
            subtitle="Step 5 three-way replication comparison (REP-02..REP-06)",
            badge=f"{len(truth_rows)} metric(s)",
            badge_tone="ice",
            chart_type="bar",
            labels=labels,
            datasets=[
                ChartDataset(
                    label="Expected (Ground Truth)",
                    data=[_opt_float(r.get("expected")) for r in truth_rows],
                    color="#3f6212",
                ),
                ChartDataset(
                    label="Replicated GEE",
                    data=[_opt_float(r.get("gee_result")) for r in truth_rows],
                    color="#0369a1",
                ),
                ChartDataset(
                    label="Candidate Answer",
                    data=[_opt_float(r.get("actual")) for r in truth_rows],
                    color="#be123c",
                ),
            ],
            y_axis_label="Value",
            explanation=(
                "Grouped bar chart comparing Expected Ground Truth (green), Independent Step 5 "
                "GEE Replication (blue), and Candidate Answer (rose) across evaluated metrics. "
                "Matching bar heights confirm reproducible accuracy (REP-02)."
            ),
        )

    direct = meta.get("direct_comparisons") or []
    if direct:
        labels = [str(r.get("metric") or f"Metric {i + 1}") for i, r in enumerate(direct)]
        return ChartSpec(
            title="Candidate Answer vs. Independent GEE Replication",
            subtitle="Direct numerical replication check (REP-10)",
            badge=f"{len(direct)} metric(s)",
            badge_tone="ice",
            chart_type="bar",
            labels=labels,
            datasets=[
                ChartDataset(
                    label="Candidate Answer",
                    data=[_opt_float(r.get("candidate")) for r in direct],
                    color="#0369a1",
                ),
                ChartDataset(
                    label="Independent GEE Replication",
                    data=[_opt_float(r.get("replicated")) for r in direct],
                    color="#be123c",
                ),
            ],
            y_axis_label="Value",
            explanation=(
                "Reference-free replication comparison (REP-10) showing reported candidate "
                "numbers alongside independent GEE re-execution from the abstract DAG."
            ),
        )
    return None


def _build_sweep_charts(sweep: dict[str, Any]) -> list[ChartSpec]:
    matrix = sweep.get("sensitivity") or {}
    out_vars = sweep.get("output_variables") or []
    in_vars = sweep.get("input_variables") or []
    if not isinstance(matrix, dict) or not out_vars:
        return []

    charts: list[ChartSpec] = []
    for out_info in out_vars[:4]:
        if not isinstance(out_info, dict):
            continue
        ov_name = str(out_info.get("name", ""))
        ov_units = str(out_info.get("units", ""))
        per_input = matrix.get(ov_name)
        if not isinstance(per_input, dict) or not per_input:
            continue

        max_len = max(
            (len(v.get("samples", [])) for v in per_input.values() if isinstance(v, dict)),
            default=0,
        )
        if max_len < 2:
            continue

        labels = _sample_index_labels(max_len)
        datasets: list[ChartDataset] = []
        all_vals: list[float] = []
        for idx, in_info in enumerate(in_vars):
            in_name = str(in_info.get("name", "")) if isinstance(in_info, dict) else ""
            entry = per_input.get(in_name)
            if not isinstance(entry, dict):
                continue
            samples = entry.get("samples") or []
            ys = [_opt_float(s.get("output")) for s in samples if isinstance(s, dict)]
            xs = [s.get("input") for s in samples if isinstance(s, dict)]
            if not any(v is not None for v in ys):
                continue
            all_vals.extend(v for v in ys if v is not None)
            x_desc = ", ".join(_format_number(x) for x in xs[:5])
            datasets.append(
                ChartDataset(
                    label=f"Varying {in_name} [{x_desc}]",
                    data=ys,
                    color=_PALETTE[idx % len(_PALETTE)],
                    dashed=(idx % 2 == 1),
                )
            )

        if not datasets:
            continue
        span_pct = _relative_span_pct(all_vals)
        badge_tone: BadgeTone = (
            "robust" if span_pct <= 5.0 else ("moderate" if span_pct <= 15.0 else "alert")
        )
        delta = (max(all_vals) - min(all_vals)) if all_vals else 0.0
        charts.append(
            ChartSpec(
                title=f"{_pretty_var_name(ov_name)} Sensitivity",
                subtitle=f"Response of {ov_name} across deterministic parameter sweep",
                badge=f"Span = {delta:.3g} {ov_units} ({span_pct:.1f}%)".strip(),
                badge_tone=badge_tone,
                chart_type="line",
                labels=labels,
                datasets=datasets,
                y_axis_label=f"{_pretty_var_name(ov_name)} ({ov_units})"
                if ov_units
                else _pretty_var_name(ov_name),
                explanation=(
                    f"Response curves showing how '{ov_name}' changes as each input parameter is "
                    "varied across its plausible range around the baseline. Flat curves (<=5% "
                    "span) indicate high parameter robustness; steep curves (>15% span) indicate "
                    "strong sensitivity to parameter choices."
                ),
            )
        )
    return charts


def _build_step7_perturbation_charts(
    pert_map: dict[str, Any],
    tolerance: float,
) -> list[ChartSpec]:
    active = [(axis, info) for axis, info in pert_map.items() if isinstance(info, dict)]
    if not active:
        return []

    labels = [_pretty_var_name(axis) for axis, _ in active]
    baselines = [_opt_float(info.get("baseline")) for _, info in active]
    perturbed = [_opt_float(info.get("worst_value")) for _, info in active]
    drifts_pct = [round(float(info.get("relative_delta", 0.0)) * 100.0, 2) for _, info in active]
    drifts_data: list[float | None] = list(drifts_pct)
    tol_line: list[float | None] = [round(tolerance * 100.0, 2) for _ in active]

    max_drift = max(drifts_pct, default=0.0)
    drift_tone: BadgeTone = (
        "robust"
        if max_drift <= tolerance * 100.0
        else ("moderate" if max_drift <= tolerance * 200.0 else "alert")
    )

    return [
        ChartSpec(
            title="Baseline vs. Perturbed Output by Axis",
            subtitle="Step 7 DAG perturbation response (SEN-02..SEN-05)",
            badge=f"{len(active)} active axis/axes",
            badge_tone="ice",
            chart_type="bar",
            labels=labels,
            datasets=[
                ChartDataset(label="Baseline", data=baselines, color="#0369a1"),
                ChartDataset(label="Perturbed (Worst)", data=perturbed, color="#be123c"),
            ],
            y_axis_label="Metric Value",
            explanation=(
                "Compares the unperturbed baseline output (blue) against the most divergent "
                "perturbed output (rose) across temporal shift, spatial shift, threshold "
                "variation, and dataset substitution axes."
            ),
        ),
        ChartSpec(
            title="Relative Output Drift vs. Tolerance Band",
            subtitle=f"Absolute % drift compared to {tolerance:.0%} tolerance threshold (SEN-06)",
            badge=f"Max drift: {max_drift:.1f}%",
            badge_tone=drift_tone,
            chart_type="bar",
            labels=labels,
            datasets=[
                ChartDataset(label="Relative Drift (%)", data=drifts_data, color="#c2410c"),
                ChartDataset(
                    label=f"Tolerance ({tolerance:.0%})",
                    data=tol_line,
                    color="#3f6212",
                    dashed=True,
                ),
            ],
            y_axis_label="Relative Drift (%)",
            y_min=0.0,
            explanation=(
                f"Percentage drift |perturbed - baseline| / |baseline| on each perturbation axis "
                f"compared against the Step 7 tolerance threshold ({tolerance:.0%}, SEN-06). "
                f"Drifts above {2 * tolerance:.0%} trigger critical sensitivity flags."
            ),
        ),
    ]


def _render_chart_cards(
    charts: list[ChartSpec],
    chart_registry: list[dict[str, Any]],
    *,
    prefix: str,
    compact: bool = False,
) -> str:
    if not charts:
        return ""
    cards: list[str] = []
    box_cls = "chart-box--compact" if compact else "chart-box"
    for spec in charts:
        cid = f"chart-{prefix}-{len(chart_registry)}"
        chart_registry.append(
            {
                "id": cid,
                "type": spec.chart_type,
                "labels": spec.labels,
                "datasets": [
                    {
                        "label": ds.label,
                        "data": ds.data,
                        "color": ds.color or _PALETTE[i % len(_PALETTE)],
                        "dashed": ds.dashed,
                        "fill": ds.fill,
                        "yAxisID": ds.y_axis_id,
                    }
                    for i, ds in enumerate(spec.datasets)
                ],
                "yAxisLabel": spec.y_axis_label,
                "yMin": spec.y_min,
                "yMax": spec.y_max,
                "yRightLabel": spec.y_right_label,
                "yRightMin": spec.y_right_min,
                "yRightMax": spec.y_right_max,
            }
        )
        badge_html = (
            f'<span class="badge {_badge_tone_class(spec.badge_tone)}">'
            f'<span class="badge__dot"></span>{_esc(spec.badge)}</span>'
            if spec.badge
            else ""
        )
        sub_html = f'<p class="card-subtitle">{_esc(spec.subtitle)}</p>' if spec.subtitle else ""
        series_names = ", ".join(ds.label for ds in spec.datasets[:4])
        chart_expl = spec.explanation.strip() or (
            f"Interactive {spec.chart_type} chart '{spec.title}'"
            + (f" ({spec.subtitle})." if spec.subtitle else ".")
            + (f" Series plotted: {series_names}." if series_names else "")
            + " Hover over data points or bars to inspect exact values."
        )
        cards.append(
            '<div class="ve-card">'
            f'<div class="card-title"><span>{_esc(spec.title)}'
            f"{_tip(chart_expl, title=spec.title)}</span>{badge_html}</div>"
            f"{sub_html}"
            f'<div class="{box_cls}"><canvas id="{cid}"></canvas></div>'
            "</div>"
        )
    grid_cls = "ve-grid-1" if len(charts) == 1 else "ve-grid-2"
    return f'<div class="{grid_cls}" style="margin-bottom:1.25rem;">{"".join(cards)}</div>'


def _render_custom_table(table: BreakdownTable) -> str:
    if not table.columns:
        return ""
    num_set = set(table.numeric_columns)
    ths = "".join(
        _th(
            _esc(col),
            f"Column '{col}' in breakdown table '{table.title or 'Quantitative Breakdown'}'.",
            cls="num" if i in num_set else "",
            title=col,
        )
        for i, col in enumerate(table.columns)
    )
    trs = []
    for row in table.rows:
        tds = "".join(
            f'<td class="{"num" if i in num_set else ""}">{_esc(cell)}</td>'
            for i, cell in enumerate(row)
        )
        trs.append(f"<tr>{tds}</tr>")
    footer = ""
    if table.footer_left or table.footer_right:
        footer = (
            '<div class="table-footer">'
            f"<span>{_esc(table.footer_left)}</span>"
            f"<span>{_esc(table.footer_right)}</span>"
            "</div>"
        )
    tbl_expl = table.explanation.strip() or (
        f"Structured quantitative breakdown table '{table.title or 'Answer Breakdown'}' "
        "detailing Earth Observation sub-metrics and comparisons."
    )
    if table.title:
        heading = (
            f'<h3 class="sub-heading">{_esc(table.title)}'
            f"{_tip(tbl_expl, title=table.title)}</h3>"
        )
    else:
        heading = (
            f'<h3 class="sub-heading">Breakdown Table{_tip(tbl_expl, title="Breakdown Table")}</h3>'
        )
    return (
        f"{heading}"
        '<div class="table-wrapper">'
        f"<table><thead><tr>{ths}</tr></thead><tbody>{''.join(trs)}</tbody></table>"
        f"{footer}</div>"
    )


def _render_auto_answers_table(
    state: LiveValidationState,
    parsed_answers: list[StructuredResultItem],
    sensitivity_sweep: dict[str, Any] | None,
) -> str:
    if not parsed_answers:
        return ""
    sweep_ranges = _compute_sweep_ranges(sensitivity_sweep)
    rep = state.steps.get("replication")
    rep_direct: dict[str, dict[str, Any]] = {}
    if rep and rep.result:
        for row in rep.result.metadata.get("direct_comparisons") or []:
            if isinstance(row, dict) and row.get("metric"):
                rep_direct[str(row["metric"])] = row

    rows_html: list[str] = []
    for item in parsed_answers:
        direct = rep_direct.get(item.variable_name)
        rep_val = _format_number(direct["replicated"]) if direct else "—"
        if direct:
            matched = bool(direct.get("within_tolerance"))
            badge = (
                '<span class="badge badge--robust">'
                '<span class="badge__dot"></span>Replicated</span>'
                if matched
                else '<span class="badge badge--retreat"><span class="badge__dot"></span>'
                "Diverged</span>"
            )
        else:
            badge = '<span class="badge badge--ice"><span class="badge__dot"></span>Reported</span>'
        span = sweep_ranges.get(item.variable_name, "—")
        rows_html.append(
            "<tr>"
            f'<td><span class="metric-name">{_esc(_pretty_var_name(item.variable_name))}</span>'
            f'<span class="metric-code">{_esc(item.variable_name)}</span></td>'
            f'<td class="num"><strong>{_esc(_format_number(item.value))}</strong></td>'
            f"<td>{_esc(item.units or '—')}</td>"
            f'<td class="num">{_esc(rep_val)}</td>'
            f'<td class="num">{_esc(span)}</td>'
            f"<td>{badge}</td>"
            "</tr>"
        )
    head = (
        _th("Output Metric", "Human-readable name and <VARIABLE_NAME> code from <RESULT> XML.")
        + _th(
            "Reported Value",
            "Primary numerical value reported by the candidate Earth Engine analysis.",
            cls="num",
        )
        + _th("Units", "Physical Earth Observation measurement unit.")
        + _th(
            "Replicated GEE",
            "Independent Step 5 GEE re-execution output (or '—' when not run).",
            cls="num",
        )
        + _th(
            "Sensitivity Span",
            "Min-to-max output range observed across deterministic parameter sweeps.",
            cls="num",
        )
        + _th(
            "Verification",
            "Replicated (within Step 5 tolerance), Diverged (outside tolerance), or Reported.",
        )
    )
    return (
        '<div class="table-wrapper">'
        f"<table><thead><tr>{head}</tr></thead><tbody>{''.join(rows_html)}</tbody></table>"
        "</div>"
    )


def _render_sweep_table(sweep: dict[str, Any]) -> str:
    matrix = sweep.get("sensitivity") or {}
    out_vars = sweep.get("output_variables") or []
    in_vars = sweep.get("input_variables") or []
    if not isinstance(matrix, dict) or not out_vars:
        return ""

    # Discover distinct perturbed (param, sample_val) columns
    col_specs: list[tuple[str, Any, str]] = []
    for in_info in in_vars:
        if not isinstance(in_info, dict):
            continue
        in_name = str(in_info.get("name", ""))
        first_ov = str(out_vars[0].get("name", "")) if isinstance(out_vars[0], dict) else ""
        samples = (matrix.get(first_ov) or {}).get(in_name, {}).get("samples") or []
        for s in samples:
            if isinstance(s, dict) and not s.get("is_baseline"):
                lbl = f"{in_name}={_format_number(s.get('input'))}"
                col_specs.append((in_name, s.get("input"), lbl))

    ths = (
        _th("Output Variable", "Target <RESULT> metric measured across the parameter sweep.")
        + _th("Baseline", "Output value at the default baseline parameter setting.", cls="num")
        + "".join(
            _th(
                _esc(lbl),
                f"Output value when input parameter '{in_n}' is perturbed to "
                f"{_format_number(val)}.",
                cls="num",
                title=lbl,
            )
            for in_n, val, lbl in col_specs
        )
        + _th(
            "Min &ndash; Max Span",
            "Total range (max - min) and percentage span relative to baseline across all samples.",
            cls="num",
            title="Min - Max Span",
        )
        + _th(
            "Stability",
            "Qualitative stability tier: Invariant (<=0.1%), Highly Robust (<=2%), Stable "
            "(<=5%), Moderate (<=15%), or Sensitive (>15%).",
        )
    )

    trs: list[str] = []
    for out_info in out_vars:
        if not isinstance(out_info, dict):
            continue
        ov_name = str(out_info.get("name", ""))
        ov_units = str(out_info.get("units", ""))
        base_val = out_info.get("baseline_value")
        per_in = matrix.get(ov_name) or {}

        vals: list[float] = []
        bf = _opt_float(base_val)
        if bf is not None:
            vals.append(bf)

        tds = [
            f'<td><span class="metric-name">{_esc(_pretty_var_name(ov_name))}</span>'
            f'<span class="metric-code">{_esc(ov_name)}'
            f'{f" ({_esc(ov_units)})" if ov_units else ""}</span></td>',
            f'<td class="num"><strong>{_esc(_format_number(base_val))}</strong></td>',
        ]
        for in_name, target_x, _ in col_specs:
            samples = (per_in.get(in_name) or {}).get("samples") or []
            matched_y = next(
                (
                    s.get("output")
                    for s in samples
                    if isinstance(s, dict) and s.get("input") == target_x
                ),
                None,
            )
            mf = _opt_float(matched_y)
            if mf is not None:
                vals.append(mf)
            tds.append(f'<td class="num">{_esc(_format_number(matched_y))}</td>')

        span_pct = _relative_span_pct(vals)
        delta = (max(vals) - min(vals)) if vals else 0.0
        span_str = f"{delta:.3g} {ov_units} ({span_pct:.1f}%)".strip()
        stab_label, stab_cls = _stability_badge(span_pct)
        tds.append(f'<td class="num">{_esc(span_str)}</td>')
        tds.append(
            f'<td><span class="badge {stab_cls}"><span class="badge__dot"></span>'
            f"{_esc(stab_label)}</span></td>"
        )
        trs.append(f"<tr>{''.join(tds)}</tr>")

    return (
        '<div class="table-wrapper">'
        f"<table><thead><tr>{ths}</tr></thead><tbody>{''.join(trs)}</tbody></table>"
        '<div class="table-footer">'
        f"<span>Deterministic parameter sweep across {len(out_vars)} output variable(s)</span>"
        "<span>Source: <code>sensitivity_results.json</code></span>"
        "</div></div>"
    )


def _render_step7_perturbation_table(pert_map: dict[str, Any], tolerance: float) -> str:
    rows: list[str] = []
    for axis, info in pert_map.items():
        if not isinstance(info, dict):
            rows.append(
                f"<tr><td><code>{_esc(axis)}</code></td>"
                '<td colspan="5" class="muted">Not applicable / skipped</td></tr>'
            )
            continue
        delta_pct = float(info.get("relative_delta", 0.0)) * 100.0
        within = bool(info.get("within_tolerance", False))
        if within:
            badge_cls, badge_lbl = "badge--robust", "Within Tolerance"
        elif delta_pct > tolerance * 200.0:
            badge_cls, badge_lbl = "badge--retreat", "Exceeded (>2x Tol)"
        else:
            badge_cls, badge_lbl = "badge--moderate", "Outside Tolerance"
        rows.append(
            "<tr>"
            f'<td><span class="metric-name">{_esc(_pretty_var_name(axis))}</span>'
            f'<span class="metric-code">{_esc(axis)}</span></td>'
            f'<td class="num">{_esc(_format_number(info.get("baseline")))}</td>'
            f'<td class="num">{_esc(_format_number(info.get("worst_value")))}</td>'
            f'<td class="num">{delta_pct:.1f}%</td>'
            f'<td class="num">{float(info.get("cv", 0.0)):.4f}</td>'
            f'<td><span class="badge {badge_cls}"><span class="badge__dot"></span>'
            f"{badge_lbl}</span></td>"
            "</tr>"
        )
    head = (
        _th(
            "Perturbation Axis",
            "Step 7 DAG perturbation axis (temporal_shift, spatial_shift, threshold_variation, "
            "or dataset_substitution).",
        )
        + _th("Baseline", "Unperturbed baseline metric value (SEN-01).", cls="num")
        + _th("Perturbed", "Worst-case output value observed on this axis.", cls="num")
        + _th(
            "Relative Drift",
            "Percentage deviation |perturbed - baseline| / |baseline|.",
            cls="num",
        )
        + _th(
            "CV",
            "Coefficient of variation (standard deviation / |mean|) measuring spread (SEN-07).",
            cls="num",
        )
        + _th(
            "Bounds (SEN-06)",
            f"Whether relative drift stays within +/-{tolerance:.0%} tolerance "
            f"(critical above +/-{2 * tolerance:.0%}).",
        )
    )
    return (
        '<div class="table-wrapper">'
        f"<table><thead><tr>{head}</tr></thead><tbody>{''.join(rows)}</tbody></table>"
        '<div class="table-footer">'
        f"<span>Tolerance band: &plusmn;{tolerance:.0%} "
        f"(critical above &plusmn;{2 * tolerance:.0%})</span>"
        "<span>Source: <code>geostars-sensitivity</code> (Step 7)</span>"
        "</div></div>"
    )


# ------------------------------------------------------------------
# Utility helpers
# ------------------------------------------------------------------


def _esc(value: Any) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def _tip(explanation: str, *, title: str = "", as_span: bool = False) -> str:
    return render_help_link(explanation, title=title, as_span=as_span)


def _th(label_html: str, explanation: str, *, cls: str = "", title: str = "") -> str:
    plain_title = title or html.unescape(label_html)
    cls_attr = f' class="{cls}"' if cls else ""
    return f"<th{cls_attr}>{label_html}{_tip(explanation, title=plain_title)}</th>"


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
            "Canonical GeoSTARS validation check code identifying the rule evaluated.",
            title=clean,
        )
    else:
        tip = ""
    return f'<code class="check-code">{_esc(clean)}</code>{tip}'


def _safe_json_for_script(payload: Any) -> str:
    return (
        json.dumps(payload, separators=(",", ":"))
        .replace("</", "<\\/")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def _pretty_var_name(name: str) -> str:
    return " ".join(part.capitalize() for part in name.replace("-", "_").split("_") if part)


def _format_number(val: Any) -> str:
    if val is None:
        return "—"
    if isinstance(val, (int, float)) and not isinstance(val, bool):
        fval = float(val)
        if not math.isfinite(fval):
            return str(val)
        if abs(fval) >= 1000 or fval == int(fval):
            return f"{fval:,.2f}" if fval != int(fval) else f"{int(fval):,}"
        return f"{fval:.4g}"
    return str(val)


def _opt_float(val: Any) -> float | None:
    if val is None or isinstance(val, bool):
        return None
    try:
        fval = float(val)
        return fval if math.isfinite(fval) else None
    except (TypeError, ValueError):
        return None


def _relative_span_pct(values: list[float]) -> float:
    if len(values) < 2:
        return 0.0
    span = max(values) - min(values)
    denom = abs(values[0]) if values[0] != 0 else max((abs(v) for v in values), default=1.0)
    return (span / denom) * 100.0 if denom > 0 else 0.0


def _compute_sweep_ranges(sweep: dict[str, Any] | None) -> dict[str, str]:
    if not sweep or not isinstance(sweep.get("sensitivity"), dict):
        return {}
    units_by_var = {
        str(v.get("name", "")): str(v.get("units", ""))
        for v in (sweep.get("output_variables") or [])
        if isinstance(v, dict)
    }
    ranges: dict[str, str] = {}
    for ov_name, per_in in sweep["sensitivity"].items():
        if not isinstance(per_in, dict):
            continue
        vals: list[float] = []
        for entry in per_in.values():
            if not isinstance(entry, dict):
                continue
            for sample in entry.get("samples") or []:
                if isinstance(sample, dict):
                    fv = _opt_float(sample.get("output"))
                    if fv is not None:
                        vals.append(fv)
        if len(vals) >= 2:
            unit = units_by_var.get(ov_name, "")
            u_str = f" {unit}" if unit else ""
            ranges[ov_name] = (
                f"Sensitivity range: {_format_number(min(vals))} to "
                f"{_format_number(max(vals))}{u_str}"
            )
    return ranges


def _find_sensitivity_plot_href(
    brief: QuestionBrief,
    sweep: dict[str, Any],
) -> str | None:
    for art in brief.artifacts:
        if art.is_sensitivity_plot:
            return art.href
    raw_plot = (sweep.get("artifacts") or {}).get("plot_png")
    if isinstance(raw_plot, str) and raw_plot.strip():
        return Path(raw_plot).name
    return None


def _sample_index_labels(count: int) -> list[str]:
    if count == 3:
        return ["Low Sample", "Baseline", "High Sample"]
    return [f"Sample {i + 1}" for i in range(count)]


def _stability_badge(span_pct: float) -> tuple[str, str]:
    if span_pct <= 0.1:
        return "Invariant", "badge--robust"
    if span_pct <= 2.0:
        return "Highly Robust", "badge--robust"
    if span_pct <= 5.0:
        return "Stable", "badge--robust"
    if span_pct <= 15.0:
        return "Moderate", "badge--moderate"
    return "Sensitive", "badge--retreat"


def _kpi_accent_class(accent: KPIAccent, index: int) -> str:
    mapping = {
        "primary": "ve-kpi--ice",
        "alert": "ve-kpi--retreat",
        "warn": "ve-kpi--amber",
        "robust": "ve-kpi--sage",
    }
    cycle = ("ve-kpi--ice", "ve-kpi--retreat", "ve-kpi--amber", "ve-kpi--sage")
    return mapping.get(accent, cycle[index % 4])


def _kpi_value_class(accent: KPIAccent) -> str:
    return {
        "primary": "kpi-value--ice",
        "alert": "kpi-value--retreat",
        "warn": "kpi-value--warm",
        "robust": "kpi-value--sage",
    }.get(accent, "")


def _badge_tone_class(tone: BadgeTone) -> str:
    return {
        "robust": "badge--robust",
        "moderate": "badge--moderate",
        "alert": "badge--retreat",
        "ice": "badge--ice",
    }.get(tone, "badge--ice")


def _status_to_badge_tone(status: ValidationStatus | None) -> BadgeTone:
    if status == ValidationStatus.PASS:
        return "robust"
    if status == ValidationStatus.WARN:
        return "moderate"
    if status in {ValidationStatus.FAIL, ValidationStatus.ERROR}:
        return "alert"
    return "ice"


_CLIENT_JS = """
(function () {
  'use strict';
  const monoFont = "'JetBrains Mono', monospace";
  const bodyFont = "'DM Sans', sans-serif";

  // 1. Render all declarative Chart.js figures safely from JSON script tag
  const dataEl = document.getElementById('geostars-chart-data');
  if (dataEl && typeof Chart !== 'undefined') {
    Chart.defaults.font.family = bodyFont;
    Chart.defaults.color = '#465462';
    let specs = [];
    try { specs = JSON.parse(dataEl.textContent || '[]'); } catch (_e) { specs = []; }
    specs.forEach(function (spec) {
      const canvas = document.getElementById(spec.id);
      if (!canvas) return;
      const hasRight = Boolean(spec.yRightLabel);
      const datasets = (spec.datasets || []).map(function (ds) {
        const isLine = spec.type === 'line';
        return {
          label: ds.label,
          data: ds.data,
          borderColor: ds.color,
          backgroundColor: isLine ? (ds.fill ? ds.color + '1a' : ds.color) : ds.color + 'cc',
          borderWidth: isLine ? 2.2 : 1,
          borderDash: ds.dashed ? [5, 4] : [],
          fill: Boolean(ds.fill),
          tension: isLine ? 0.22 : 0,
          pointRadius: isLine ? 4.5 : 0,
          borderRadius: isLine ? 0 : 5,
          yAxisID: ds.yAxisID || 'y'
        };
      });
      const scales = {
        y: {
          type: 'linear',
          position: 'left',
          title: {
            display: Boolean(spec.yAxisLabel),
            text: spec.yAxisLabel || '',
            font: { family: monoFont, size: 10, weight: '600' }
          },
          grid: { color: 'rgba(24, 34, 44, 0.06)' }
        },
        x: {
          ticks: { font: { family: monoFont, size: 10 } },
          grid: { display: false }
        }
      };
      if (spec.yMin !== null && spec.yMin !== undefined) scales.y.min = spec.yMin;
      if (spec.yMax !== null && spec.yMax !== undefined) scales.y.max = spec.yMax;
      if (hasRight) {
        scales.yRight = {
          type: 'linear',
          position: 'right',
          title: {
            display: true,
            text: spec.yRightLabel,
            font: { family: monoFont, size: 10, weight: '600' }
          },
          grid: { drawOnChartArea: false }
        };
        if (spec.yRightMin !== null && spec.yRightMin !== undefined) {
          scales.yRight.min = spec.yRightMin;
        }
        if (spec.yRightMax !== null && spec.yRightMax !== undefined) {
          scales.yRight.max = spec.yRightMax;
        }
      }
      new Chart(canvas, {
        type: spec.type || 'bar',
        data: { labels: spec.labels || [], datasets: datasets },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          interaction: { mode: 'index', intersect: false },
          plugins: {
            legend: { position: 'bottom', labels: { usePointStyle: true, boxWidth: 8 } }
          },
          scales: scales
        }
      });
    });
  }

  // 2. Mermaid Zoom / Pan / Fullscreen Controls
  const shell = document.getElementById('dag-shell');
  const viewport = document.getElementById('dag-viewport');
  const canvas = document.getElementById('dag-canvas');
  if (shell && viewport && canvas) {
    const controls = shell.querySelector('.zoom-controls');
    let scale = 1, transX = 0, transY = 0;
    const ZOOM_STEP = 0.15, MIN_SCALE = 0.3, MAX_SCALE = 3.0;

    function applyTransform(animate) {
      if (!animate) canvas.classList.add('no-transition');
      canvas.style.transform = `translate(${transX}px, ${transY}px) scale(${scale})`;
      if (!animate) {
        void canvas.offsetHeight;
        canvas.classList.remove('no-transition');
      }
    }
    function zoomTo(newScale, animate) {
      const vpRect = viewport.getBoundingClientRect();
      const cx = vpRect.width / 2, cy = vpRect.height / 2;
      const ratio = newScale / scale;
      transX = cx - ratio * (cx - transX);
      transY = cy - ratio * (cy - transY);
      scale = newScale;
      applyTransform(animate !== false);
    }
    function fitToViewport() {
      const svg = canvas.querySelector('svg');
      if (!svg) return;
      const vpRect = viewport.getBoundingClientRect();
      const svgRect = svg.getBoundingClientRect();
      const realW = svgRect.width / scale, realH = svgRect.height / scale;
      if (!realW || !realH) return;
      const pad = 40;
      const fitScale = Math.min((vpRect.width - pad) / realW, (vpRect.height - pad) / realH, 1.35);
      scale = Math.max(fitScale, MIN_SCALE);
      transX = (vpRect.width - realW * scale) / 2;
      transY = (vpRect.height - realH * scale) / 2;
      applyTransform(true);
    }
    if (controls) {
      controls.addEventListener('click', function (e) {
        const btn = e.target.closest('button');
        if (!btn) return;
        const action = btn.dataset.action;
        if (action === 'zoom-in') zoomTo(Math.min(scale + ZOOM_STEP, MAX_SCALE));
        if (action === 'zoom-out') zoomTo(Math.max(scale - ZOOM_STEP, MIN_SCALE));
        if (action === 'reset') fitToViewport();
        if (action === 'expand') {
          shell.classList.toggle('fullscreen');
          setTimeout(fitToViewport, 120);
        }
      });
    }
    let dragging = false, lastX = 0, lastY = 0;
    viewport.addEventListener('mousedown', function (e) {
      if (e.button !== 0) return;
      dragging = true; lastX = e.clientX; lastY = e.clientY;
      viewport.classList.add('grabbing');
    });
    window.addEventListener('mousemove', function (e) {
      if (!dragging) return;
      transX += e.clientX - lastX; transY += e.clientY - lastY;
      lastX = e.clientX; lastY = e.clientY;
      applyTransform(false);
    });
    window.addEventListener('mouseup', function () {
      dragging = false; viewport.classList.remove('grabbing');
    });
    viewport.addEventListener('wheel', function (e) {
      e.preventDefault();
      const delta = e.deltaY > 0 ? -ZOOM_STEP : ZOOM_STEP;
      const newScale = Math.max(MIN_SCALE, Math.min(MAX_SCALE, scale + delta));
      const vpRect = viewport.getBoundingClientRect();
      const cx = e.clientX - vpRect.left, cy = e.clientY - vpRect.top;
      const ratio = newScale / scale;
      transX = cx - ratio * (cx - transX);
      transY = cy - ratio * (cy - transY);
      scale = newScale;
      applyTransform(false);
    }, { passive: false });

    const observer = new MutationObserver(function () {
      if (canvas.querySelector('svg')) {
        setTimeout(fitToViewport, 180);
        observer.disconnect();
      }
    });
    observer.observe(canvas, { childList: true, subtree: true });
  }

  // 3. Sticky Navigation Active Section Highlighting
  const sections = document.querySelectorAll('.ve-section');
  const navLinks = document.querySelectorAll('.ve-nav-link');
  if ('IntersectionObserver' in window && sections.length) {
    const navObserver = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          const id = entry.target.getAttribute('id');
          navLinks.forEach(function (link) {
            const active = link.getAttribute('href') === '#' + id;
            link.classList.toggle('active', active);
          });
        }
      });
    }, { rootMargin: '-18% 0px -68% 0px', threshold: 0 });
    sections.forEach(function (s) { navObserver.observe(s); });
  }
})();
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
  --text-dim: #6e7b88;
  --ice: #0369a1;
  --ice-soft: #e0f2fe;
  --retreat: #be123c;
  --retreat-warm: #c2410c;
  --retreat-soft: #ffe4e6;
  --sage: #3f6212;
  --sage-soft: #ecfccb;
  --amber: #b45309;
  --amber-soft: #fef3c7;
  --slate-deep: #1e3a5f;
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
*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
html { scroll-behavior: smooth; }
body {
  font-family: var(--font-body);
  color: var(--text);
  background-color: var(--bg);
  background-image:
    radial-gradient(circle at 85% 6%, rgba(8, 145, 178, 0.06), transparent 42%),
    radial-gradient(circle at 12% 30%, rgba(190, 18, 60, 0.04), transparent 38%),
    linear-gradient(to right, rgba(24, 34, 44, 0.025) 1px, transparent 1px),
    linear-gradient(to bottom, rgba(24, 34, 44, 0.025) 1px, transparent 1px);
  background-size: 100% 100%, 100% 100%, 36px 36px, 36px 36px;
  display: flex;
  min-height: 100dvh;
  line-height: 1.6;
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
}
.ve-nav-list {
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
  margin-top: 1rem;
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
  padding: 2.5rem 3rem 4rem;
}
.ve-section { scroll-margin-top: 1.5rem; margin-bottom: 3.2rem; }
.section-eyebrow {
  font-family: var(--font-mono);
  font-size: 0.74rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--ice);
  margin-bottom: 0.3rem;
  display: block;
}
.section-heading {
  font-family: var(--font-serif);
  font-size: clamp(1.7rem, 2.5vw, 2.2rem);
  font-weight: 400;
  line-height: 1.18;
  margin-bottom: 0.5rem;
}
.sub-heading { font-size: 1rem; margin: 1rem 0 0.5rem; }
.section-lead {
  color: var(--text-secondary);
  font-size: 0.95rem;
  max-width: 78ch;
  margin-bottom: 1.35rem;
}
.hero-banner {
  background: var(--surface);
  border: 1px solid var(--border);
  border-top: 4px solid var(--ice);
  border-radius: var(--radius-lg);
  padding: 2rem 2.25rem;
  box-shadow: var(--shadow-md);
  margin-bottom: 1.4rem;
}
.hero-meta-row { display: flex; flex-wrap: wrap; gap: 0.5rem; margin-bottom: 0.95rem; }
.meta-pill {
  font-family: var(--font-mono);
  font-size: 0.72rem;
  padding: 0.22rem 0.6rem;
  border-radius: 999px;
  background: var(--bg);
  border: 1px solid var(--border);
  color: var(--text-secondary);
}
.meta-pill--accent {
  background: var(--ice-soft);
  border-color: rgba(3, 105, 161, 0.25);
  color: var(--ice);
  font-weight: 600;
}
.hero-title {
  font-family: var(--font-serif);
  font-size: clamp(2rem, 3.4vw, 2.85rem);
  font-weight: 400;
  line-height: 1.1;
  margin-bottom: 0.75rem;
}
.hero-question {
  font-size: 0.9rem;
  color: var(--text-dim);
  margin-bottom: 0.75rem;
}
.hero-subtitle { font-size: 1.02rem; color: var(--text-secondary); max-width: 78ch; }
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 1.05rem;
}
.kpi-grid--two { grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); }
.ve-kpi {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 1.25rem 1.35rem;
  box-shadow: var(--shadow-sm);
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}
.ve-kpi--ice { border-left: 3px solid var(--ice); }
.ve-kpi--retreat { border-left: 3px solid var(--retreat); }
.ve-kpi--amber { border-left: 3px solid var(--amber); }
.ve-kpi--sage { border-left: 3px solid var(--sage); }
.kpi-label {
  font-size: 0.76rem;
  font-weight: 600;
  color: var(--text-secondary);
  text-transform: uppercase;
  letter-spacing: 0.04em;
}
.kpi-value-row { display: flex; align-items: baseline; gap: 0.45rem; margin: 0.5rem 0 0.3rem; }
.kpi-value {
  font-family: var(--font-mono);
  font-size: 1.75rem;
  font-weight: 600;
  letter-spacing: -0.02em;
  font-variant-numeric: tabular-nums;
}
.kpi-value--retreat { color: var(--retreat); }
.kpi-value--warm { color: var(--retreat-warm); }
.kpi-value--ice { color: var(--ice); }
.kpi-value--sage { color: var(--sage); }
.kpi-unit { font-family: var(--font-mono); font-size: 0.8rem; color: var(--text-dim); }
.kpi-sub { font-size: 0.8rem; color: var(--text-secondary); line-height: 1.4; }
.kpi-range {
  margin-top: 0.55rem;
  padding-top: 0.48rem;
  border-top: 1px dashed var(--border);
  font-family: var(--font-mono);
  font-size: 0.72rem;
  color: var(--text-dim);
}
.ve-grid-1 { display: grid; grid-template-columns: 1fr; gap: 1.2rem; }
.ve-grid-2 { display: grid; grid-template-columns: repeat(2, 1fr); gap: 1.2rem; }
.ve-grid-3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 1.1rem; }
.ve-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 1.35rem 1.45rem;
  box-shadow: var(--shadow-sm);
}
.ve-card--recessed {
  background: var(--bg-recessed);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 1.2rem 1.35rem;
}
.card-title {
  font-size: 0.96rem;
  font-weight: 700;
  margin-bottom: 0.25rem;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  flex-wrap: wrap;
}
.card-subtitle { font-size: 0.81rem; color: var(--text-dim); margin-bottom: 0.9rem; }
.note-body, .caveat-body { font-size: 0.86rem; color: var(--text-secondary); line-height: 1.5; }
.check-id-row { display: flex; flex-wrap: wrap; gap: 0.35rem; margin: 0.35rem 0 0.55rem; }
.chart-box { position: relative; height: 270px; width: 100%; }
.chart-box--compact { position: relative; height: 220px; width: 100%; }
.callout {
  margin-top: 1rem;
  padding: 0.95rem 1.2rem;
  border-radius: var(--radius);
  border: 1px solid var(--border);
  border-left: 4px solid var(--ice);
  background: var(--surface);
  font-size: 0.86rem;
  color: var(--text-secondary);
}
.callout strong { color: var(--text); }
.callout--amber { border-left-color: var(--amber); background: #fffdf7; }
.table-wrapper {
  width: 100%;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  overflow-x: auto;
  box-shadow: var(--shadow-sm);
  margin-top: 1.15rem;
}
table { width: 100%; min-width: 640px; border-collapse: collapse; font-size: 0.84rem; }
thead th {
  background: var(--thead-bg);
  border-bottom: 2px solid var(--border-strong);
  padding: 0.7rem 0.9rem;
  text-align: left;
  font-weight: 600;
  font-size: 0.73rem;
  text-transform: uppercase;
  letter-spacing: 0.045em;
  color: var(--text-secondary);
  white-space: nowrap;
}
thead th.num { text-align: right; }
tbody tr { background: var(--surface); border-bottom: 1px solid var(--border); }
tbody tr:nth-child(even) { background: var(--surface-alt); }
tbody tr:hover { background: var(--row-hover); }
tbody td { padding: 0.62rem 0.9rem; vertical-align: middle; }
tbody td.num {
  text-align: right;
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
  font-size: 0.8rem;
  white-space: nowrap;
}
.metric-name { font-weight: 600; display: block; }
.metric-code { font-family: var(--font-mono); font-size: 0.72rem; color: var(--text-dim); }
code {
  font-family: var(--font-mono);
  font-size: 0.77rem;
  background: var(--bg-recessed);
  border: 1px solid var(--border);
  padding: 0.08rem 0.35rem;
  border-radius: 4px;
}
code.check-code { font-weight: 700; white-space: nowrap; }
.badge {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  font-size: 0.73rem;
  font-weight: 600;
  padding: 0.18rem 0.55rem;
  border-radius: 999px;
  white-space: nowrap;
}
.badge__dot { width: 7px; height: 7px; border-radius: 50%; display: inline-block; }
.badge--robust { color: var(--sage); background: var(--sage-soft); }
.badge--robust .badge__dot { background: var(--sage); }
.badge--moderate { color: var(--amber); background: var(--amber-soft); }
.badge--moderate .badge__dot { background: var(--amber); }
.badge--retreat { color: var(--retreat); background: var(--retreat-soft); }
.badge--retreat .badge__dot { background: var(--retreat); }
.badge--ice { color: var(--ice); background: var(--ice-soft); }
.badge--ice .badge__dot { background: var(--ice); }
.table-footer {
  padding: 0.62rem 0.95rem;
  background: var(--surface-alt);
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 0.5rem;
  font-size: 0.77rem;
  color: var(--text-dim);
}
.diagram-shell {
  width: 100%;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  overflow: hidden;
  box-shadow: var(--shadow-sm);
  margin-bottom: 1.2rem;
}
.mermaid-wrap { position: relative; }
.zoom-controls {
  position: absolute;
  top: 0.75rem;
  right: 0.75rem;
  z-index: 10;
  display: flex;
  gap: 0.25rem;
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 0.2rem;
}
.zoom-controls button {
  width: 30px;
  height: 30px;
  border: none;
  background: transparent;
  color: var(--text);
  font-family: var(--font-mono);
  font-size: 0.82rem;
  border-radius: 4px;
  cursor: pointer;
}
.zoom-controls button:hover { background: var(--ice-soft); color: var(--ice); }
.mermaid-viewport { overflow: hidden; position: relative; min-height: 360px; cursor: grab; }
.mermaid-viewport.grabbing { cursor: grabbing; }
.mermaid-canvas {
  transform-origin: 0 0;
  transition: transform 0.15s ease;
  padding: 1.8rem;
  display: flex;
  justify-content: center;
}
.mermaid-canvas.no-transition { transition: none; }
pre.mermaid {
  font-family: var(--font-mono);
  font-size: 0.82rem;
  white-space: pre-wrap;
  background: transparent;
  border: none;
}
.diagram-shell.fullscreen {
  position: fixed;
  inset: 0;
  max-width: none;
  border-radius: 0;
  z-index: 1000;
}
.diagram-shell.fullscreen .mermaid-viewport { min-height: 100dvh; }
.scorecard-card { margin-top: 1.25rem; }
.scorecard-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 0.65rem;
  margin-top: 0.8rem;
}
.scorecard-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  padding: 0.55rem 0.75rem;
  border-radius: var(--radius-sm);
  background: var(--surface-alt);
  border: 1px solid var(--border);
  font-size: 0.82rem;
}
.inline-link { color: var(--ice); font-size: 0.82rem; font-weight: 600; text-decoration: none; }
.inline-link:hover { text-decoration: underline; }
details.ve-details {
  margin-top: 1.15rem;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  overflow: hidden;
}
details.ve-details summary {
  padding: 0.85rem 1.15rem;
  font-weight: 600;
  font-size: 0.87rem;
  cursor: pointer;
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
.details-body { padding: 1.15rem; }
.details-body img {
  max-width: 100%;
  height: auto;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border);
  display: block;
}
pre.ve-code {
  background: var(--code-bg);
  color: var(--code-fg);
  padding: 1.1rem 1.3rem;
  border-radius: var(--radius-sm);
  font-family: var(--font-mono);
  font-size: 0.79rem;
  line-height: 1.55;
  overflow-x: auto;
}
.artifact-list {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
  gap: 0.85rem;
}
.artifact-link {
  display: block;
  padding: 0.9rem 1rem;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  text-decoration: none;
  color: var(--text);
  transition: border-color 0.15s ease, transform 0.15s ease;
}
.artifact-link:hover { border-color: var(--ice); transform: translateY(-1px); }
.artifact-link strong {
  font-family: var(--font-mono);
  font-size: 0.8rem;
  color: var(--ice);
  display: block;
  margin-bottom: 0.2rem;
}
.artifact-link span { font-size: 0.79rem; color: var(--text-secondary); }
.muted { color: var(--text-dim); font-size: 0.86rem; }
.ve-footer {
  margin-top: 2rem;
  padding-top: 1.25rem;
  border-top: 1px solid var(--border);
  font-size: 0.8rem;
  color: var(--text-dim);
  text-align: center;
}
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
}
@media (max-width: 1080px) {
  .ve-grid-3 { grid-template-columns: 1fr; }
  .ve-main { padding: 2rem 1.5rem 3rem; }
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
  .ve-grid-2 { grid-template-columns: 1fr; }
  .ve-main { padding: 1.4rem 1rem 2.5rem; }
  .hero-banner { padding: 1.4rem; }
}
"""
