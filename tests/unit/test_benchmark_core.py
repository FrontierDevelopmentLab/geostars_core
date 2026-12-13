"""Unit tests for ``geostars_core.benchmark`` (dataset, numeric matching, statistics, R7)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from geostars_core.benchmark import (
    ArmComparison,
    ArmResponse,
    BenchmarkTrace,
    ExtractedClaim,
    PairedMetricDelta,
    StageTiming,
    StratumComparison,
    TraceEvent,
    TraceEventType,
    TraceStats,
    WorthwhileVerdict,
    bradley_terry_elo,
    classify_r7_verdict,
    create_stratified_split,
    estimate_eve_tokens_breakdown,
    extract_claims_from_text,
    filter_questions,
    infer_timing_component,
    inspect_dataset,
    invert_arm_comparison,
    load_custom_questions,
    load_eoqa_dataset,
    mcnemar_test,
    paired_bootstrap_ci,
    score_numeric_claims,
    search_benchmark_questions,
    wilcoxon_signed_rank_test,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
BENCHMARK_JSON = REPO_ROOT / "data" / "eoqa_benchmark.json"


def test_load_real_eoqa_dataset_and_stratifies() -> None:
    if not BENCHMARK_JSON.is_file():
        pytest.skip("data/eoqa_benchmark.json not present")

    questions = load_eoqa_dataset(BENCHMARK_JSON)
    assert len(questions) == 4793

    # Verify flat question/answer schema with explicit spatial/temporal references and no legacy fields
    for q in questions:
        assert "steps" not in q.metadata
        assert "original_question" not in q.metadata
        assert "final_qa" not in q.metadata
        assert q.question
        assert q.reference_answer
        assert isinstance(q.metadata.get("spatial_reference"), str) and q.metadata["spatial_reference"].strip()
        assert isinstance(q.metadata.get("temporal_reference"), str) and q.metadata["temporal_reference"].strip()

    summary = inspect_dataset(questions)
    assert summary["total_questions"] == 4793
    assert summary["source_collections"] == {"eve_jan2026": 2293, "websearch": 2500}
    assert len(summary["domains"]) == 27

    smoke = create_stratified_split(questions, preset="smoke", seed=42)
    assert smoke.total_questions == 20
    assert smoke.collection_counts == {"eve_jan2026": 10, "websearch": 10}
    # Deterministic with same seed
    smoke2 = create_stratified_split(questions, preset="smoke", seed=42)
    assert [q.id for q in smoke.questions] == [q.id for q in smoke2.questions]

    standard = create_stratified_split(questions, preset="standard", seed=7)
    assert standard.total_questions == 160
    assert standard.collection_counts == {"eve_jan2026": 60, "websearch": 100}


def test_load_custom_questions_json_yaml_csv_and_inline(tmp_path: Path) -> None:
    csv_file = tmp_path / "custom.csv"
    csv_file.write_text(
        "id,question,reference_answer,domain\n"
        'u1,"What was the flood area?",12.5 km2,water\n'
        'u2,"How much ice retreated?",,cryosphere\n',
        encoding="utf-8",
    )
    loaded_csv = load_custom_questions(input_path=csv_file)
    assert len(loaded_csv) == 2
    assert loaded_csv[0].reference_answer == "12.5 km2"
    assert loaded_csv[1].reference_answer is None

    yaml_file = tmp_path / "custom.yaml"
    yaml_file.write_text(
        "questions:\n"
        "  - id: y1\n"
        "    question: Estimate burnt area in Attica 2024\n"
        "    domain: wildfires\n",
        encoding="utf-8",
    )
    loaded_yaml = load_custom_questions(
        input_path=yaml_file,
        inline_questions=["How fast did Mont Blanc retreat since 2000?"],
        domain="cryosphere",
    )
    assert len(loaded_yaml) == 2
    assert loaded_yaml[0].id == "y1"
    assert loaded_yaml[1].source_collection == "user_custom"
    assert loaded_yaml[1].reference_answer is None

    # JSON custom file with flat question & reference_answer
    json_file = tmp_path / "custom.json"
    json_file.write_text(
        json.dumps([{"id": "j1", "question": "Area of lake?", "reference_answer": "45 ha"}]),
        encoding="utf-8",
    )
    loaded_json = load_custom_questions(input_path=json_file)
    assert len(loaded_json) == 1
    assert loaded_json[0].reference_answer == "45 ha"


def test_multi_result_and_numeric_only_unit_aware_scoring() -> None:
    # 1. Numeric-only <RESULT> XML with unit conversion: 0.048 km² == 4.8 ha (4% from ~5 ha)
    ref_text = (
        "The landslide encompassed an area of ~5 ha, with a ~61 m elevation drop during 2018-2019."
    )
    ref_claims = extract_claims_from_text(ref_text, source_ref="reference")
    # Calendar years 2018-2019 must NOT be extracted as physical measurements
    assert all(c.value not in {2018.0, 2019.0, 2018.5} for c in ref_claims)
    assert len(ref_claims) == 2

    gee_xml = (
        "<RESULT>landslide_area: 0.048 km²</RESULT>\n<RESULT>elevation_drop: 59.4 m</RESULT>\n"
    )
    gee_claims = extract_claims_from_text(gee_xml, source_ref="geostars_gee_analysis")
    summary = score_numeric_claims(ref_claims, gee_claims)
    assert summary.matched_5pct == 2
    assert summary.recall_5pct == 1.0
    assert summary.unit_accuracy_rate == 1.0
    assert summary.median_rel_error is not None and summary.median_rel_error < 0.05

    # 2. Multi-result retrieval fairness: uncertainty ± and clearly labeled not_comparable extra
    ref_greenland = extract_claims_from_text(
        "CryoSat-2 and ICESat-2 from 2010 to 2022 show mean ice volume loss of "
        "196 ± 37 km³/yr and interior elevation agreement of \u22120.2 ± 1.5 cm/yr."
    )
    lit_claims = [
        *extract_claims_from_text(
            "Mean ice volume loss 210 km³/yr (within 196 ± 37 km³/yr) "
            "and interior \u22120.1 cm/yr.",
            source_ref="10.1029/2024gl110822",
            comparability="direct_comparable",
        ),
        ExtractedClaim(
            value=9999.0,
            unit="km³/yr",
            canonical_unit="km³/yr",
            canonical_value=9999.0,
            unit_family="volume_rate",
            scope_text="global cumulative 1900-2020",
            source_ref="other_paper",
            comparability="not_comparable",
        ),
    ]
    multi_summary = score_numeric_claims(ref_greenland, lit_claims)
    assert multi_summary.recall_5pct == 1.0
    assert multi_summary.median_rel_error == 0.0


def test_paired_statistics_bradley_terry_and_r7_verdicts() -> None:
    a = [4.5, 4.2, 4.0, 4.8, 3.9, 4.4, 4.1, 4.6]
    b = [3.0, 3.1, 2.8, 3.5, 2.9, 3.2, 3.0, 3.3]
    delta, lo, hi = paired_bootstrap_ci(a, b, n_resamples=1000, seed=42)
    assert delta > 1.0
    assert lo > 0.8 and hi > lo

    w_p = wilcoxon_signed_rank_test(a, b)
    assert w_p is not None and w_p < 0.05

    m_p = mcnemar_test([True] * 8, [False] * 8)
    assert m_p is not None and m_p < 0.01

    match_outcomes = [
        ("eve_rag", "litreview", "arm_a" if i < 6 else "arm_b")
        for i in range(8)
    ]
    elo = bradley_terry_elo(match_outcomes, ["eve_rag", "litreview"])
    assert elo["eve_rag"] > elo["litreview"]

    # Clear advantage
    verdict, summary_text, _ = classify_r7_verdict(
        arm_a_means={"R1": 4.3, "R4": 4.2, "R6": 3.8},
        arm_b_means={"R1": 3.1, "R4": 3.0, "R6": 3.5},
        paired_deltas={
            "R1": PairedMetricDelta(
                metric="R1", arm_a_mean=4.3, arm_b_mean=3.1, delta=1.2, ci95_low=0.9, ci95_high=1.5
            ),
            "R4": PairedMetricDelta(
                metric="R4", arm_a_mean=4.2, arm_b_mean=3.0, delta=1.2, ci95_low=0.8, ci95_high=1.6
            ),
            "R6": PairedMetricDelta(
                metric="R6", arm_a_mean=3.8, arm_b_mean=3.5, delta=0.3, ci95_low=0.0, ci95_high=0.6
            ),
        },
        strata=[],
        wins=7,
        losses=1,
        arm_a="eve_rag",
        arm_b="litreview",
    )
    assert verdict == WorthwhileVerdict.CLEAR_ADVANTAGE
    assert "eve_rag" in summary_text and "litreview" in summary_text

    # Symmetric inversion produces exact opposite deltas, swapped CI bounds, and reversed verdict
    ac_ab = ArmComparison(
        arm_a="eve_rag",
        arm_b="litreview",
        n_paired=8,
        arm_a_rubric_means={"R1": 4.3, "R4": 4.2, "R6": 3.8},
        arm_b_rubric_means={"R1": 3.1, "R4": 3.0, "R6": 3.5},
        paired_deltas={
            "R1": PairedMetricDelta(
                metric="R1",
                arm_a_mean=4.3,
                arm_b_mean=3.1,
                delta=1.2,
                ci95_low=0.9,
                ci95_high=1.5,
                mcnemar_p=0.0156,
                n_paired=8,
            ),
            "R4": PairedMetricDelta(
                metric="R4",
                arm_a_mean=4.2,
                arm_b_mean=3.0,
                delta=1.2,
                ci95_low=0.8,
                ci95_high=1.6,
                mcnemar_p=0.0312,
                n_paired=8,
            ),
            "R6": PairedMetricDelta(
                metric="R6",
                arm_a_mean=3.8,
                arm_b_mean=3.5,
                delta=0.3,
                ci95_low=0.0,
                ci95_high=0.6,
                n_paired=8,
            ),
        },
        wins=7,
        ties=0,
        losses=1,
        elo_a=1560.0,
        elo_b=1440.0,
        r7_verdict=verdict,
        r7_summary=summary_text,
        r7_conditions=[],
    )
    ac_ba = invert_arm_comparison(ac_ab)
    assert ac_ba.arm_a == "litreview"
    assert ac_ba.arm_b == "eve_rag"
    assert ac_ba.wins == 1 and ac_ba.losses == 7
    assert ac_ba.elo_a == 1440.0 and ac_ba.elo_b == 1560.0
    assert ac_ba.paired_deltas["R1"].delta == -1.2
    assert ac_ba.paired_deltas["R1"].ci95_low == -1.5
    assert ac_ba.paired_deltas["R1"].ci95_high == -0.9
    assert ac_ba.paired_deltas["R1"].mcnemar_p == 0.0156
    assert ac_ba.r7_verdict == WorthwhileVerdict.NOT_WORTHWHILE

    # Niche advantage: trails overall slightly, wins strongly in_eve_index
    verdict_niche, _, conds = classify_r7_verdict(
        arm_a_means={"R1": 3.5, "R4": 3.4, "R6": 3.6},
        arm_b_means={"R1": 3.8, "R4": 3.7, "R6": 2.7},
        paired_deltas={
            "R1": PairedMetricDelta(
                metric="R1",
                arm_a_mean=3.5,
                arm_b_mean=3.8,
                delta=-0.3,
                ci95_low=-0.6,
                ci95_high=0.05,
            ),
            "R4": PairedMetricDelta(
                metric="R4",
                arm_a_mean=3.4,
                arm_b_mean=3.7,
                delta=-0.3,
                ci95_low=-0.6,
                ci95_high=0.05,
            ),
            "R6": PairedMetricDelta(
                metric="R6", arm_a_mean=3.6, arm_b_mean=2.7, delta=0.9, ci95_low=0.6, ci95_high=1.2
            ),
        },
        strata=[
            StratumComparison(
                stratum_type="in_eve_index",
                stratum_value="true",
                n_paired=10,
                arm_a_r1=4.4,
                arm_b_r1=3.9,
                delta_r1=0.5,
                arm_a_r4=4.3,
                arm_b_r4=4.0,
                delta_r4=0.3,
            ),
            StratumComparison(
                stratum_type="in_eve_index",
                stratum_value="false",
                n_paired=10,
                arm_a_r1=2.6,
                arm_b_r1=3.7,
                delta_r1=-1.1,
                arm_a_r4=2.5,
                arm_b_r4=3.4,
                delta_r4=-0.9,
            ),
        ],
        wins=4,
        losses=5,
        arm_a="eve_rag",
        arm_b="litreview",
    )
    assert verdict_niche == WorthwhileVerdict.NICHE_ADVANTAGE
    assert any("in_eve_index=true" in c for c in conds)


def test_stage_timing_inference_and_advanced_dataset_queries() -> None:
    assert infer_timing_component("sampling") == "sampling"
    assert infer_timing_component("eve:eve_rag_instruct") == "eve"
    assert infer_timing_component("host_agent:geostars_litwebreview") == "host_agent"
    assert infer_timing_component("llm_judging") == "llm_judging"
    assert infer_timing_component("scoring") == "scoring"
    assert infer_timing_component("reporting") == "reporting"

    t = StageTiming(stage="eve:eve_rag_instruct", duration_s=12.5, item_count=10)
    assert t.component == "eve"

    tok = estimate_eve_tokens_breakdown(5, ["eve_retrieve", "eve_rag_instruct"])
    assert tok["per_arm"] == {"eve_retrieve": 0, "eve_rag_instruct": 90_000}
    assert tok["total_tokens"] == 90_000

    qs = load_custom_questions(
        inline_questions=[
            "How much glacier volume was lost in Greenland in 2022?",
            "What wildfire area burned in Greece in 2024?",
            "Why does optical NDVI saturate in dense canopies?",
        ],
        domain="wildfires",
    )
    filtered = filter_questions(qs, query="glacier", search_fields=["question"])
    assert len(filtered) == 1
    page, total = search_benchmark_questions(qs, query="wildfire", limit=5)
    assert total == 1
    assert "wildfire" in page[0].question.lower()

    split = create_stratified_split(
        qs,
        preset="custom",
        n=2,
        strategy="uniform",
        generation_prompt="Run a 2-question smoke check",
    )
    assert split.total_questions == 2
    assert split.generation_prompt == "Run a 2-question smoke check"
    assert split.sampling_duration_s is not None and split.sampling_duration_s >= 0.0


def test_trace_event_and_benchmark_trace_models() -> None:
    ev = TraceEvent(
        event_type=TraceEventType.RETRY,
        stage="eve:eve_rag_instruct",
        arm_id="eve_rag_instruct",
        question_id="q0005",
        attempt=2,
        retry_delay_s=1.5,
        ok=False,
        status_code=503,
        thinking="Evaluating transient failure",
        error="Service Unavailable",
    )
    assert ev.component == "eve"
    assert ev.is_retry is True
    assert ev.max_attempts == 2
    assert ev.event_id.startswith("evt_")

    resp = ArmResponse(
        question_id="q0005",
        arm_id="eve_rag_instruct",
        answer="5 ha",
        thinking="Step-by-step check",
        provider_trace={"steps": ["retrieve", "generate"]},
        retry_count=1,
        attempts=[{"attempt": 1, "ok": False}, {"attempt": 2, "ok": True}],
    )
    assert resp.thinking == "Step-by-step check"
    assert resp.retry_count == 1
    assert len(resp.attempts) == 2

    trace = BenchmarkTrace(
        benchmark_id="bench_1",
        split_id="split_1",
        report_file="benchmark_report.html",
        stats=TraceStats(total_events=1, total_retries=1, total_errors=1),
        events=[ev],
    )
    dumped = trace.model_dump(mode="json")
    assert dumped["report_file"] == "benchmark_report.html"
    assert dumped["stats"]["total_retries"] == 1
    assert dumped["events"][0]["event_type"] == "retry"
