"""Unit tests verifying `(?)` hover explanations across all GeoSTARS HTML and Markdown reports."""

from __future__ import annotations

import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
for _rel in (
    "skills/geostars-gee-analysis/src",
    "skills/geostars-validation/src",
    "skills/geostars-litwebreview/src",
    "skills/geostars-benchmark/src",
):
    _src = REPO_ROOT / _rel
    if str(_src) not in sys.path:
        sys.path.insert(0, str(_src))

from geostars_benchmark.report_renderer import (  # noqa: E402
    export_summary_markdown_and_latex,
    render_benchmark_index_html,
    render_benchmark_report_html,
)
from geostars_core.benchmark.models import (  # noqa: E402
    ArmComparison,
    ArmModality,
    ArmResponse,
    ArmSummary,
    BenchmarkQuestion,
    BenchmarkSummary,
    BenchmarkTrace,
    OutcomeCategory,
    PairedMetricDelta,
    RubricScores,
    SplitManifest,
    StageTiming,
    TraceStats,
    WorthwhileVerdict,
)
from geostars_core.reporting import (  # noqa: E402
    inject_html_help_overlay,
    render_help_link,
    render_md_help_link,
)
from geostars_core.validation import (  # noqa: E402
    CHECK_CATALOG,
    ComponentResult,
    Severity,
    ValidationFinding,
    ValidationStatus,
)
from geostars_gee_analysis.executor import execute_gee_python  # noqa: E402
from geostars_gee_analysis.sensitivity import _render_markdown_summary  # noqa: E402
from geostars_litwebreview.evaluator import (  # noqa: E402
    evaluate_litwebreview,
    render_litwebreview_markdown,
)
from geostars_litwebreview.models import (  # noqa: E402
    ExternalSource,
    LitWebReviewInput,
    MetricComparison,
    TriangulationNote,
)
from geostars_validation.index_renderer import render_index_html  # noqa: E402
from geostars_validation.question_models import (  # noqa: E402
    BreakdownTable,
    CaveatItem,
    ChartDataset,
    ChartSpec,
    KPIItem,
    MethodologyNote,
    QuestionBrief,
)
from geostars_validation.question_renderer import render_question_report_html  # noqa: E402
from geostars_validation.renderer import render_validation_html  # noqa: E402
from geostars_validation.state import LiveValidationState  # noqa: E402

_VOID_TAGS = frozenset(
    {
        "area",
        "base",
        "br",
        "col",
        "embed",
        "hr",
        "img",
        "input",
        "link",
        "meta",
        "param",
        "source",
        "track",
        "wbr",
    }
)


class _HelpInspectorParser(HTMLParser):
    """Inspect rendered HTML for `(?)` triggers, popover container, and valid nesting."""

    def __init__(self) -> None:
        super().__init__()
        self.stack: list[tuple[str, dict[str, str]]] = []
        self.help_triggers: list[dict[str, str]] = []
        self.has_popover_div = False
        self.nested_interactive_errors: list[str] = []
        self.th_total = 0
        self.th_with_help = 0
        self._in_th = False
        self._current_th_has_help = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = {k: (v or "") for k, v in attrs}
        classes = set(attr_map.get("class", "").split())

        if tag in {"a", "button"}:
            for anc_tag, anc_attrs in self.stack:
                if anc_tag in {"a", "button"}:
                    self.nested_interactive_errors.append(
                        f"<{tag} class='{attr_map.get('class', '')}'> nested inside "
                        f"<{anc_tag} class='{anc_attrs.get('class', '')}'>"
                    )

        if tag == "div" and attr_map.get("id") == "gs-help-popover":
            self.has_popover_div = True

        if tag == "th":
            self.th_total += 1
            self._in_th = True
            self._current_th_has_help = False

        if "gs-help" in classes:
            self.help_triggers.append(attr_map)
            if self._in_th:
                self._current_th_has_help = True

        if tag not in _VOID_TAGS:
            self.stack.append((tag, attr_map))

    def handle_endtag(self, tag: str) -> None:
        if tag == "th" and self._in_th:
            if self._current_th_has_help:
                self.th_with_help += 1
            self._in_th = False
        for idx in range(len(self.stack) - 1, -1, -1):
            if self.stack[idx][0] == tag:
                del self.stack[idx:]
                break


def _inspect_html(doc: str) -> _HelpInspectorParser:
    parser = _HelpInspectorParser()
    parser.feed(doc)
    assert parser.has_popover_div, "Missing #gs-help-popover container in HTML report"
    assert not parser.nested_interactive_errors, (
        f"Invalid nested interactive HTML: {parser.nested_interactive_errors}"
    )
    assert len(parser.help_triggers) > 0, "Expected (?) .gs-help triggers in HTML report"
    for trig in parser.help_triggers:
        assert trig.get("data-help-body", "").strip(), f"Empty data-help-body on {trig}"
        assert trig.get("title", "").strip(), f"Missing static fallback title on {trig}"
    return parser


def test_reporting_helpers_stdlib_invariant_and_xss_escaping() -> None:
    proc = subprocess.run(
        [
            sys.executable,
            "-S",
            "-c",
            "import sys; sys.path.insert(0, 'src'); import geostars_core.reporting as r; "
            "assert '(?)' in r.render_help_link('ok')",
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr

    assert render_help_link("   ") == ""
    assert render_md_help_link("") == ""

    link_html = render_help_link(
        'Value <script>alert("x")</script>',
        title='Metric "A"',
    )
    assert "<a " in link_html
    assert "(?)</a>" in link_html
    assert "<script>" not in link_html
    assert "&lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt;" in link_html

    span_html = render_help_link("Nested safe trigger", title="Card", as_span=True)
    assert span_html.startswith('<span role="button" tabindex="0"')
    assert "(?)</span>" in span_html

    md_tip = render_md_help_link('Line 1\nLine "2"', title="Header")
    assert md_tip == '[(?)](# "Header: Line 1 Line \'2\'")'

    raw_map = "<html><head><title>Map</title></head><body><div>Leaflet</div></body></html>"
    injected = inject_html_help_overlay(raw_map, explanation="Layer guide")
    assert "gs-help-popover" in injected
    assert "gs-map-help-bar" in injected
    # Idempotent when called twice
    assert inject_html_help_overlay(injected) == injected


def test_validation_question_and_index_reports_have_universal_help_tooltips(
    tmp_path: Path,
) -> None:
    state = LiveValidationState.create_initial(
        question_id="q_help_01",
        question="What was the 2024 Sentinel-2 NDVI over the study basin?",
        graph_raw="graph TD\nA[COPERNICUS/S2_SR_HARMONIZED] --> B[NDVI] --> C[Mean]",
        code=(
            "def gee_main():\n"
            "    return '<RESULT><VARIABLE_NAME>ndvi</VARIABLE_NAME>"
            "<VALUE>0.62</VALUE><UNITS>index</UNITS></RESULT>', None\n"
        ),
        answer_text=(
            "<RESULT><VARIABLE_NAME>ndvi</VARIABLE_NAME>"
            "<VALUE>0.62</VALUE><UNITS>index</UNITS></RESULT>"
        ),
    )
    state.record_correction(
        step="integrity",
        round_number=1,
        issues="Added leaf node",
        outcome="pass",
        corrected_graph="graph TD\nA[COPERNICUS/S2_SR_HARMONIZED] --> B[NDVI] --> C[Result]",
    )
    state.finish_step(
        "integrity",
        ComponentResult(
            component="integrity",
            status=ValidationStatus.PASS,
            findings=[
                ValidationFinding(
                    component="integrity",
                    check_id="INT-02",
                    check_name="acyclicity",
                    status=ValidationStatus.PASS,
                    severity=Severity.INFO,
                    message="Graph is acyclic.",
                )
            ],
            metadata={"node_count": 3, "edge_count": 2, "root_nodes": ["A"], "leaf_nodes": ["C"]},
        ),
    )
    state.finish_step(
        "replication",
        ComponentResult(
            component="replication",
            status=ValidationStatus.PASS,
            findings=[
                ValidationFinding(
                    component="replication",
                    check_id="REP-02",
                    check_name="truth_table",
                    status=ValidationStatus.PASS,
                    severity=Severity.INFO,
                    message="Matched ground truth.",
                )
            ],
            metadata={
                "truth_table": [
                    {
                        "sub_question": "Basin NDVI",
                        "code": "REP-02",
                        "expected": 0.61,
                        "gee_result": 0.62,
                        "actual": 0.62,
                        "classification": "replicated_correctly",
                    }
                ]
            },
        ),
    )
    state.finish_step(
        "sensitivity",
        ComponentResult(
            component="sensitivity",
            status=ValidationStatus.WARN,
            findings=[
                ValidationFinding(
                    component="sensitivity",
                    check_id="SEN-06",
                    check_name="bounds_check",
                    status=ValidationStatus.WARN,
                    severity=Severity.WARNING,
                    message="Temporal shift drifted 18%.",
                )
            ],
            metadata={
                "tolerance": 0.15,
                "perturbation_results": {
                    "temporal_shift": {
                        "baseline": 0.62,
                        "worst_value": 0.51,
                        "relative_delta": 0.18,
                        "cv": 0.08,
                        "within_tolerance": False,
                    }
                },
            },
        ),
    )
    lit_res = evaluate_litwebreview(
        LitWebReviewInput(
            question=state.question,
            queries_executed=["study basin NDVI Sentinel-2"],
            sources=[
                ExternalSource(
                    title="Basin NDVI Assessment",
                    url="https://example.org/ndvi-paper",
                    doi="10.1016/j.rse.2024.001",
                    source_type="journal_article",
                    authority_tier="tier1_authoritative",
                    comparability="direct_comparable",
                    key_finding="Summer NDVI averaged 0.61.",
                )
            ],
            metric_comparisons=[
                MetricComparison(
                    metric="ndvi",
                    candidate_value=0.62,
                    external_value=0.61,
                    unit="index",
                    source_title="Basin NDVI Assessment",
                    source_url="https://example.org/ndvi-paper",
                    comparability="direct_comparable",
                )
            ],
            triangulation_notes=[
                TriangulationNote(
                    prior_step="sensitivity",
                    check_ids=["SEN-06"],
                    internal_finding="18% seasonal NDVI shift",
                    external_context="Phenological peak shifts between June and August.",
                    alignment="explains_caveat",
                )
            ],
        )
    )
    state.finish_step("litwebreview", lit_res)
    state.finalize(summary="Completed test audit.")

    # 1. Inspect validation_report.html
    val_html = render_validation_html(state)
    val_parsed = _inspect_html(val_html)
    assert val_parsed.th_total > 0
    assert val_parsed.th_with_help == val_parsed.th_total
    # Canonical CHECK_CATALOG description wired onto check-code (?) tooltip
    assert CHECK_CATALOG["INT-02"].description in val_html
    assert CHECK_CATALOG["REP-02"].description in val_html

    # 2. Inspect question_report.html (with custom brief explanation + XSS test)
    brief = QuestionBrief(
        title="Basin NDVI Study",
        kpis=[
            KPIItem(
                label="Mean Basin NDVI",
                value="0.62",
                unit="index",
                explanation="Custom KPI explanation <script>evil()</script>",
            )
        ],
        charts=[
            ChartSpec(
                title="Seasonal NDVI Curve",
                chart_type="line",
                labels=["Jun", "Jul", "Aug"],
                datasets=[ChartDataset(label="NDVI", data=[0.52, 0.62, 0.58])],
                explanation="Custom chart explanation",
            )
        ],
        breakdown_tables=[
            BreakdownTable(
                title="Monthly Table",
                columns=["Month", "NDVI"],
                numeric_columns=[1],
                rows=[["Jul", "0.62"]],
                explanation="Custom table explanation",
            )
        ],
        methodology_notes=[
            MethodologyNote(
                title="Cloud Masking",
                body="Used Cloud Score+.",
                explanation="Custom methodology note explanation",
            )
        ],
        caveats=[
            CaveatItem(
                title="Phenology Timing",
                body="Sensitive to summer window.",
                check_ids=["SEN-06"],
                explanation="Custom caveat explanation",
            )
        ],
    )
    q_html = render_question_report_html(state, brief=brief)
    q_parsed = _inspect_html(q_html)
    assert q_parsed.th_total > 0
    assert q_parsed.th_with_help == q_parsed.th_total
    assert "<script>evil()</script>" not in q_html
    assert "Custom KPI explanation &lt;script&gt;evil()&lt;/script&gt;" in q_html
    assert "Custom chart explanation" in q_html
    assert "Custom table explanation" in q_html

    # 3. Inspect validation index.html
    (tmp_path / "validation_report.html").write_text(val_html, encoding="utf-8")
    (tmp_path / "question_report.html").write_text(q_html, encoding="utf-8")
    (tmp_path / "analysis.py").write_text("def gee_main():\n    pass\n", encoding="utf-8")
    idx_html = render_index_html(tmp_path, state=state, brief=brief)
    idx_parsed = _inspect_html(idx_html)
    assert idx_parsed.th_total > 0
    assert idx_parsed.th_with_help == idx_parsed.th_total


def test_benchmark_gee_and_litwebreview_reports_have_help_tooltips(tmp_path: Path) -> None:
    split = SplitManifest(
        split_id="sp_help",
        created_at="2026-12-12T00:00:00+00:00",
        seed=1,
        preset="custom",
        total_questions=1,
        generation_prompt="Benchmark EVE RAG vs geostars_gee_analysis on NDVI.",
        questions=[
            BenchmarkQuestion(
                id="q1",
                question="What was the 2024 NDVI?",
                reference_answer="0.62",
                domain="agriculture",
                source_collection="eve_jan2026",
                in_eve_index=True,
            )
        ],
    )
    summary = BenchmarkSummary(
        benchmark_id="bm_help",
        split_id="sp_help",
        created_at="2026-12-12T00:00:00+00:00",
        total_questions=1,
        has_reference_answers=True,
        generation_prompt="Benchmark EVE RAG vs geostars_gee_analysis on NDVI.",
        arms=[
            ArmSummary(
                arm_id="eve_rag_instruct",
                modality=ArmModality.RAG,
                n_questions=1,
                rubric_means={"R1": 4.2, "R2": 4.5, "R3": 4.0, "R4": 5.0, "R5": 4.0, "R6": 4.3},
                outcome_counts={OutcomeCategory.CORRECT_GROUNDED.value: 1},
                domain_r1={"agriculture": 4.2},
            ),
            ArmSummary(
                arm_id="geostars_gee_analysis",
                modality=ArmModality.GEE_EXECUTION,
                n_questions=1,
                rubric_means={"R1": 4.8, "R2": 4.6, "R3": 4.7, "R4": 5.0, "R5": 4.5, "R6": 3.4},
                outcome_counts={OutcomeCategory.CORRECT_GROUNDED.value: 1},
                domain_r1={"agriculture": 4.8},
                exec_ok_rate=1.0,
            ),
        ],
        arm_comparisons=[
            ArmComparison(
                arm_a="geostars_gee_analysis",
                arm_b="eve_rag_instruct",
                n_paired=1,
                wins=1,
                ties=0,
                losses=0,
                paired_deltas={
                    "R1": PairedMetricDelta(
                        metric="R1",
                        arm_a_mean=4.8,
                        arm_b_mean=4.2,
                        delta=0.6,
                        ci95_low=0.6,
                        ci95_high=0.6,
                    )
                },
                r7_verdict=WorthwhileVerdict.CLEAR_ADVANTAGE,
                r7_summary="GEE execution is more accurate.",
            )
        ],
        per_question_scores=[
            RubricScores(
                question_id="q1",
                arm_id="eve_rag_instruct",
                r1_accuracy=4.2,
                r2_provenance=4.5,
                r3_scientific_validity=4.0,
                r4_trust_calibration=5.0,
                r5_completeness_generalization=4.0,
                r6_operational_efficiency=4.3,
                outcome_category=OutcomeCategory.CORRECT_GROUNDED,
            ),
            RubricScores(
                question_id="q1",
                arm_id="geostars_gee_analysis",
                r1_accuracy=4.8,
                r2_provenance=4.6,
                r3_scientific_validity=4.7,
                r4_trust_calibration=5.0,
                r5_completeness_generalization=4.5,
                r6_operational_efficiency=3.4,
                outcome_category=OutcomeCategory.CORRECT_GROUNDED,
            ),
        ],
        stage_timings=[
            StageTiming(stage="sampling", component="sampling", duration_s=0.2),
            StageTiming(stage="eve:eve_rag_instruct", component="eve", duration_s=2.4),
        ],
    )
    trace = BenchmarkTrace(
        benchmark_id="bm_help",
        split_id="sp_help",
        report_file="benchmark_report.html",
        created_at="2026-12-12T00:00:00+00:00",
        generation_prompt="Benchmark EVE RAG vs geostars_gee_analysis on NDVI.",
        stats=TraceStats(total_events=3, total_llm_calls=2),
    )
    responses = [
        ArmResponse(
            question_id="q1",
            arm_id="eve_rag_instruct",
            modality=ArmModality.RAG,
            answer="NDVI was 0.61.",
            thinking="Checked retrieved passages.",
        )
    ]

    bench_html = render_benchmark_report_html(
        summary,
        split=split,
        responses=responses,
        trace=trace,
        trace_href="benchmark_report_trace.json",
    )
    bench_parsed = _inspect_html(bench_html)
    assert bench_parsed.th_total > 0
    assert bench_parsed.th_with_help == bench_parsed.th_total

    (tmp_path / "benchmark_report.html").write_text(bench_html, encoding="utf-8")
    bench_idx_html = render_benchmark_index_html(
        tmp_path,
        summary,
        split=split,
        trace=trace,
        trace_href="benchmark_report_trace.json",
    )
    bench_idx_parsed = _inspect_html(bench_idx_html)
    assert bench_idx_parsed.th_total == 3
    assert bench_idx_parsed.th_with_help == 3

    # Benchmark Markdown + LaTeX export: (?) in Markdown, zero (?) inside LaTeX block
    bench_md = export_summary_markdown_and_latex(
        summary, split=split, trace=trace, trace_href="benchmark_report_trace.json"
    )
    assert '[(?)](# "' in bench_md
    latex_part = bench_md.split("```latex", 1)[1].split("```", 1)[0]
    assert "[(?)" not in latex_part

    # geostars-gee-analysis sensitivity Markdown & geemap HTML map export
    sens_md = _render_markdown_summary(
        question="What is the NDVI?",
        sampled_specs=[
            {
                "name": "cloud_pct",
                "value": 20.0,
                "type": "float",
                "value_range": (5.0, 40.0),
                "sample_values": [10.0, 30.0],
                "estimated_impact": "MEDIUM",
                "explanation": "Cloud threshold",
                "estimated_impact_justification": "",
            }
        ],
        output_vars=["ndvi"],
        output_units={"ndvi": "index"},
        output_meanings={"ndvi": "Mean NDVI"},
        plot_filename="sensitivity_plot.png",
        errors=[{"variable": "cloud_pct", "value": 40.0, "error": "Timeout"}],
    )
    assert sens_md.count('[(?)](# "') >= 8

    map_path = tmp_path / "exported_map.html"
    map_code = (
        "class _DummyMap:\n"
        "    def to_html(self, path: str) -> None:\n"
        "        with open(path, 'w', encoding='utf-8') as f:\n"
        "            f.write(\n"
        "                '<!DOCTYPE html><html><head></head><body><div>Map</div></body></html>'\n"
        "            )\n"
        "def gee_main():\n"
        "    xml = (\n"
        "        '<RESULT><VARIABLE_NAME>ndvi</VARIABLE_NAME>'\n"
        "        '<VALUE>0.62</VALUE><UNITS>index</UNITS></RESULT>'\n"
        "    )\n"
        "    return xml, _DummyMap()\n"
    )
    exec_res = execute_gee_python(map_code, save_map_path=map_path, init_gee=False)
    assert exec_res.status == "ok"
    map_html = map_path.read_text(encoding="utf-8")
    _inspect_html(map_html)
    assert "ndvi=0.62 index" in map_html

    # geostars-litwebreview Markdown dossier
    lit_res = evaluate_litwebreview(
        LitWebReviewInput(
            question="What was the 2024 NDVI?",
            queries_executed=["2024 NDVI Sentinel-2"],
            sources=[
                ExternalSource(
                    title="NDVI Study",
                    url="https://example.org/study",
                    source_type="journal_article",
                    authority_tier="tier1_authoritative",
                    comparability="direct_comparable",
                )
            ],
            metric_comparisons=[
                MetricComparison(
                    metric="ndvi",
                    candidate_value=0.62,
                    external_value=0.61,
                    unit="index",
                    source_title="NDVI Study",
                    comparability="direct_comparable",
                )
            ],
            triangulation_notes=[
                TriangulationNote(
                    prior_step="sanity",
                    check_ids=["SAN-05"],
                    internal_finding="12 scenes",
                    external_context="Cloud-free summer coverage",
                    alignment="confirms",
                )
            ],
        )
    )
    lit_md = render_litwebreview_markdown(lit_res, question="What was the 2024 NDVI?")
    assert lit_md.count('[(?)](# "') >= 15
