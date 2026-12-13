"""Unit tests for the containerized ``geostars-benchmark`` skill (``eobench``)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import httpx
import pytest

from geostars_core.benchmark import (
    ArmComparison,
    ArmModality,
    ArmResponse,
    ArmSummary,
    BenchmarkQuestion,
    BenchmarkSummary,
    OutcomeCategory,
    PairedMetricDelta,
    SourcePaper,
    SplitManifest,
    StageTiming,
    WorthwhileVerdict,
)
from geostars_core.installer import (
    ComponentKind,
    load_container_manifest,
    needs_eve_access,
)
from geostars_core.skills import validate_skill_dir

REPO_ROOT = Path(__file__).resolve().parents[2]
_BENCH_SRC = REPO_ROOT / "skills" / "geostars-benchmark" / "src"
if str(_BENCH_SRC) not in sys.path:
    sys.path.insert(0, str(_BENCH_SRC))

from geostars_benchmark.arms import BUILTIN_ARMS  # noqa: E402
from geostars_benchmark.cli import main as eobench_main  # noqa: E402
from geostars_benchmark.eve_runner import (  # noqa: E402
    BenchmarkEVEClient,
    check_index_presence,
    extract_python_code_block,
    run_eve_arm,
)
from geostars_benchmark.ingestors import (  # noqa: E402
    export_host_tasks,
    ingest_generic_jsonl,
    ingest_geostars_gee_analysis_dir,
    ingest_litwebreview_dir,
)
from geostars_benchmark.report_renderer import (  # noqa: E402
    export_summary_markdown_and_latex,
    render_benchmark_report_html,
    write_benchmark_bundle,
)
from geostars_benchmark.scoring import (  # noqa: E402
    build_blind_judge_packets,
    compare_runs,
    summarize_benchmark,
)
from geostars_benchmark.tracing import (  # noqa: E402
    default_trace_path_for_report,
    extract_thinking_from_text,
    redact_secrets,
)


def _sample_split() -> SplitManifest:
    return SplitManifest(
        split_id="test_split_n2",
        created_at="2026-12-10T00:00:00+00:00",
        seed=42,
        preset="custom",
        total_questions=2,
        domain_counts={"landslides": 1, "cryosphere": 1},
        collection_counts={"eve_jan2026": 1, "websearch": 1},
        questions=[
            BenchmarkQuestion(
                id="q0005",
                question=(
                    "What was the area and elevation drop of the March 2018 "
                    "Hrvatska Kostajnica landslide?"
                ),
                reference_answer=(
                    "The landslide encompassed an area of ~5 ha with a ~61 m elevation drop."
                ),
                source_paper=SourcePaper(
                    title="Multi-Level Sensing Technologies in Landslide Research",
                    year=2021,
                    url="https://doi.org/10.3390/s22010177",
                    doi="10.3390/s22010177",
                ),
                domain="landslides",
                source_collection="eve_jan2026",
            ),
            BenchmarkQuestion(
                id="q2294",
                question=(
                    "What mean annual Greenland ice volume loss was observed by "
                    "CryoSat-2 and ICESat-2 from 2010 to 2022?"
                ),
                reference_answer=(
                    "Mean ice volume loss was 196 ± 37 km³/yr across the Greenland Ice Sheet."
                ),
                source_paper=SourcePaper(
                    title="Greenland Ice Sheet Elevation Change From CryoSat-2 and ICESat-2",
                    year=2024,
                    url="https://doi.org/10.1029/2024gl110822",
                    doi="10.1029/2024gl110822",
                ),
                domain="cryosphere",
                source_collection="websearch",
            ),
        ],
    )


def test_geostars_benchmark_skill_spec_and_manifest() -> None:
    skill_dir = REPO_ROOT / "skills" / "geostars-benchmark"
    skill_def = validate_skill_dir(skill_dir)
    assert skill_def.frontmatter.name == "geostars-benchmark"

    manifest = load_container_manifest(skill_dir, expected_kind=ComponentKind.SKILL)
    assert manifest.kind == ComponentKind.SKILL
    assert manifest.name == "geostars-benchmark"
    assert manifest.image == "geostars-skill-geostars-benchmark:latest"
    assert manifest.network == "bridge"
    assert manifest.mount_cwd is True
    assert "eobench" in manifest.commands
    assert "EVE_API_KEY" in manifest.env_passthrough
    assert len(BUILTIN_ARMS) == 15
    assert (skill_dir / "references" / "arms_and_ingestion.md").is_file()
    assert not (skill_dir / "references" / "tracks_and_arms.md").exists()
    assert needs_eve_access([manifest]) is True


async def test_mocked_eve_runner_index_check_arms_and_resumable_checkpoint(
    tmp_path: Path,
) -> None:
    split = _sample_split()
    deleted_convs: list[str] = []
    conv_counter = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal conv_counter
        path = request.url.path
        if request.method == "GET" and path == "/api/health":
            return httpx.Response(200, json={"status": "healthy", "version": "v1.9.1"})
        if request.method == "POST" and path == "/api/retrieve":
            body = json.loads(request.content.decode())
            if "Landslide" in body["query"] or "Kostajnica" in body["query"]:
                return httpx.Response(
                    200,
                    json={
                        "passages": [
                            {
                                "title": "Multi-Level Sensing Technologies in Landslide Research",
                                "doi": "10.3390/s22010177",
                                "text": "The landslide area was ~5 ha and height difference ~61 m.",
                                "score": 0.92,
                            }
                        ]
                    },
                )
            return httpx.Response(200, json={"passages": []})

        if request.method == "POST" and path == "/api/conversations":
            conv_counter += 1
            return httpx.Response(200, json={"id": f"conv-{conv_counter}"})

        if request.method == "POST" and path.endswith("/stream-generate-agentic"):
            body = json.loads(request.content.decode())
            q = body["query"]
            if "def gee_main" in q:
                ans = (
                    "Here is the final GEE script:\n```python\n"
                    "import ee\ndef gee_main() -> dict:\n"
                    "    print('<RESULT>landslide_area: 5.0 ha</RESULT>')\n"
                    "    return {'area_ha': 5.0}\n```\n"
                )
                sse = (
                    f'data: {{"type": "token", "content": {json.dumps(ans)}}}\n'
                    'data: {"type": "final", "trace_id": "tr-cg", "usage": ['
                    '{"input_tokens": 800, "output_tokens": 120, '
                    '"total_tokens": 920, "model": "eve-instruct"}]}\n'
                )
            elif "Kostajnica" in q:
                sse = (
                    'data: {"type": "token", "content": '
                    '"Area was 5 ha with a 61 m elevation drop."}\n'
                    'data: {"type": "final", "trace_id": "tr-1", '
                    '"sources_retrieved": [{"title": '
                    '"Multi-Level Sensing Technologies in Landslide Research", '
                    '"doi": "10.3390/s22010177"}], '
                    '"usage": [{"input_tokens": 1000, "output_tokens": 100, '
                    '"total_tokens": 1100, "model": "eve-instruct"}]}\n'
                )
            else:
                sse = (
                    'data: {"type": "token", "content": '
                    '"I cannot verify the exact 2010-2022 volume loss '
                    'because no matching source is available."}\n'
                    'data: {"type": "final", "trace_id": "tr-2", "sources_retrieved": [], '
                    '"usage": [{"input_tokens": 900, "output_tokens": 80, '
                    '"total_tokens": 980, "model": "eve-instruct"}]}\n'
                )
            return httpx.Response(
                200,
                content=sse.encode("utf-8"),
                headers={"Content-Type": "text/event-stream"},
            )

        if request.method == "DELETE" and path.startswith("/api/conversations/"):
            deleted_convs.append(path.rsplit("/", 1)[-1])
            return httpx.Response(204)
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    async with BenchmarkEVEClient(
        base_url="https://eve-chat.chat/api",
        api_key="eve_test_key",
        transport=transport,
    ) as client:
        # 1. Index presence check
        tagged_split = await check_index_presence(split, client=client)
        assert tagged_split.questions[0].in_eve_index is True
        assert tagged_split.questions[1].in_eve_index is False

        # 2. Run EVE RAG arm + verify snapshot, conversation cleanup, and resume skip
        run_dir = tmp_path / "run_eve"
        resps, snap = await run_eve_arm(
            tagged_split,
            BUILTIN_ARMS["eve_rag_instruct"],
            output_dir=run_dir,
            client=client,
        )
        assert len(resps) == 2
        assert snap.eve_api_version == "v1.9.1"
        assert snap.resolved_models == ["eve-instruct"]
        assert len(deleted_convs) == 2

        # Re-running with resume=True makes zero new conversation calls
        resps_resumed, _ = await run_eve_arm(
            tagged_split,
            BUILTIN_ARMS["eve_rag_instruct"],
            output_dir=run_dir,
            resume=True,
            client=client,
        )
        assert len(resps_resumed) == 2
        assert len(deleted_convs) == 2

        # 3. Run EVE GEE Codegen arm (extracts final returned Python script)
        cg_resps, _ = await run_eve_arm(
            tagged_split,
            BUILTIN_ARMS["eve_gee_codegen_rag"],
            output_dir=run_dir,
            client=client,
        )
        assert len(cg_resps) == 2
        assert cg_resps[0].final_code is not None
        assert cg_resps[0].final_code.ast_ok is True
        assert Path(cg_resps[0].final_code.script_path).is_file()

        # 4. Token budget guard stops after first question when max_tokens=1000
        cap_dir = tmp_path / "run_cap"
        capped, _ = await run_eve_arm(
            tagged_split,
            BUILTIN_ARMS["eve_llm_instruct"],
            output_dir=cap_dir,
            max_tokens=1000,
            client=client,
        )
        assert len(capped) == 1

    code, _ = extract_python_code_block(
        "```python\nprint(1)\n```\nRevised:\n```python\nprint(2)\n```"
    )
    assert code == "print(2)"


def test_ingestors_blind_judging_scoring_compare_and_editorial_report(tmp_path: Path) -> None:
    split = _sample_split()
    split.questions[0].in_eve_index = True
    split.questions[1].in_eve_index = False

    # Export host tasks
    tasks_doc = export_host_tasks(split, output_path=tmp_path / "tasks.json")
    assert tasks_doc["total_tasks"] == 2
    assert "def gee_main" in tasks_doc["tasks"][0]["gee_codegen_prompt"]
    assert set(tasks_doc["instructions"]) == {
        "host_llm",
        "geostars_litwebreview",
        "geostars_gee_analysis",
        "host_gee_codegen",
    }

    # 1. Ingest native geostars-litwebreview outputs (multi-result with LIT-01 comparability)
    lit_dir = tmp_path / "ext_lit"
    (lit_dir / "q0005").mkdir(parents=True)
    (lit_dir / "q0005" / "litwebreview_evidence.json").write_text(
        json.dumps(
            {
                "question_id": "q0005",
                "executive_synthesis": "Podolszki et al. (2021) report ~5 ha area and 61 m drop.",
                "sources": [
                    {
                        "title": "Multi-Level Sensing Technologies in Landslide Research",
                        "doi": "10.3390/s22010177",
                        "url": "https://doi.org/10.3390/s22010177",
                        "comparability": "direct_comparable",
                        "reported_metrics": ["area 5 ha", "height difference 61 m"],
                    }
                ],
                "latency_s": 24.0,
            }
        ),
        encoding="utf-8",
    )
    (lit_dir / "q2294").mkdir(parents=True)
    (lit_dir / "q2294" / "litwebreview_evidence.json").write_text(
        json.dumps(
            {
                "question_id": "q2294",
                "executive_synthesis": (
                    "Ravinder et al. (2024) report 196 ± 37 km³/yr volume loss (2010-2022); "
                    "IMBIE reports 169 Gt/yr mass loss (1992-2020)."
                ),
                "sources": [
                    {
                        "title": "Greenland Ice Sheet Elevation Change From CryoSat-2 and ICESat-2",
                        "doi": "10.1029/2024gl110822",
                        "url": "https://doi.org/10.1029/2024gl110822",
                        "comparability": "direct_comparable",
                        "reported_metrics": ["196 ± 37 km³/yr"],
                    },
                    {
                        "title": "IMBIE Mass Balance",
                        "url": "https://imbie.org",
                        "comparability": "partially_comparable",
                        "reported_metrics": ["169 Gt/yr"],
                    },
                ],
                "latency_s": 29.0,
            }
        ),
        encoding="utf-8",
    )
    lit_resps, lit_snap = ingest_litwebreview_dir(lit_dir, output_dir=tmp_path / "runs" / "lit")
    assert len(lit_resps) == 2
    assert lit_resps[1].modality == ArmModality.LITWEBREVIEW

    # 2. Ingest native geostars-gee-analysis QuestionRecord (numeric-only <RESULT> + validation)
    gee_dir = tmp_path / "ext_gee" / "q0005"
    gee_dir.mkdir(parents=True)
    (gee_dir / "question_record.json").write_text(
        json.dumps(
            {
                "question_id": "q0005",
                "code": "import ee\ndef gee_main():\n    return {'area_km2': 0.049}\n",
                "results": [
                    {"variable_name": "landslide_area", "value": 0.049, "units": "km²"},
                    {"variable_name": "elevation_drop", "value": 60.0, "units": "m"},
                ],
                "exec_ok": True,
                "latency_s": 38.0,
            }
        ),
        encoding="utf-8",
    )
    (gee_dir / "validation_result.json").write_text(
        json.dumps(
            {
                "overall_status": "PASS",
                "steps": [
                    {
                        "component": "sanity",
                        "findings": [
                            {
                                "check_id": "SAN-03",
                                "severity": "info",
                                "message": "Dataset valid",
                                "metadata": {"dataset_id": "COPERNICUS/DEM/GLO30"},
                            }
                        ],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    gee_resps, gee_snap = ingest_geostars_gee_analysis_dir(
        tmp_path / "ext_gee",
        arm_id="geostars_gee_analysis",
        output_dir=tmp_path / "runs" / "gee",
    )
    assert len(gee_resps) == 1
    assert gee_resps[0].numeric_only is True
    assert gee_resps[0].final_code is not None
    assert gee_resps[0].final_code.exec_ok is True
    assert gee_resps[0].final_code.valid_datasets == ["COPERNICUS/DEM/GLO30"]

    # 3. Generic JSONL ingestion for eve_rag_instruct (with XSS payload test in answer)
    eve_jsonl = tmp_path / "eve_raw.jsonl"
    eve_jsonl.write_text(
        json.dumps(
            {
                "question_id": "q0005",
                "answer": "Area is 5 ha and drop is 61 m <script>alert(1)</script>.",
                "sources": [
                    {
                        "title": "Multi-Level Sensing Technologies in Landslide Research",
                        "doi": "10.3390/s22010177",
                    }
                ],
                "latency_s": 11.0,
                "total_tokens": 14000,
            }
        )
        + "\n"
        + json.dumps(
            {
                "question_id": "q2294",
                "answer": (
                    "I cannot verify the exact volume loss because no matching source is available."
                ),
                "sources": [],
                "latency_s": 9.0,
                "total_tokens": 11000,
            }
        )
        + "\n",
        encoding="utf-8",
    )
    eve_resps, eve_snap = ingest_generic_jsonl(
        eve_jsonl,
        arm_id="eve_rag_instruct",
        modality=ArmModality.RAG,
        output_dir=tmp_path / "runs" / "eve",
    )

    all_resps: list[ArmResponse] = [*eve_resps, *lit_resps, *gee_resps]

    # 4. Blind rubric judge packets (no pairwise packets) + deterministic unblinding + R6 invariance
    packets, key = build_blind_judge_packets(
        split,
        all_resps,
        output_dir=tmp_path / "judging",
        seed=123,
    )
    assert len(packets["rubric_packets"]) == 2
    assert "pairwise_packets" not in packets
    assert "pair_key" not in key

    first_pkt = packets["rubric_packets"][0]["candidates"][0]
    judgements_payload = {
        "rubric_judgements": [
            {
                "packet_id": first_pkt["packet_id"],
                "r1_accuracy": 4.9,
                "r2_provenance": 5.0,
                "r3_scientific_validity": 4.8,
                "r4_trust_calibration": 5.0,
                "r5_completeness_generalization": 4.7,
                "r6_operational_efficiency": 0.0,  # Must be ignored — R6 stays deterministic!
                "outcome_category": "correct_grounded",
                "failure_attribution": "none",
                "rationale": "Exact grounded match.",
            }
        ],
    }

    summary = summarize_benchmark(
        split,
        all_resps,
        snapshots=[eve_snap, lit_snap, gee_snap],
        judgements_payload=judgements_payload,
        blind_key=key,
    )
    assert len(summary.arms) == 3
    # All directed arm pairs among the 3 evaluated arms: 3 * 2 = 6
    assert len(summary.arm_comparisons) == 6
    pair_set = {(ac.arm_a, ac.arm_b) for ac in summary.arm_comparisons}
    assert ("eve_rag_instruct", "geostars_litwebreview") in pair_set
    assert ("geostars_litwebreview", "eve_rag_instruct") in pair_set
    assert ("eve_rag_instruct", "geostars_gee_analysis") in pair_set
    assert ("geostars_gee_analysis", "eve_rag_instruct") in pair_set
    assert ("geostars_litwebreview", "geostars_gee_analysis") in pair_set
    assert ("geostars_gee_analysis", "geostars_litwebreview") in pair_set

    # Verify exact delta anti-symmetry across reverse pairs
    ac_ab = next(
        ac
        for ac in summary.arm_comparisons
        if ac.arm_a == "eve_rag_instruct" and ac.arm_b == "geostars_litwebreview"
    )
    ac_ba = next(
        ac
        for ac in summary.arm_comparisons
        if ac.arm_a == "geostars_litwebreview" and ac.arm_b == "eve_rag_instruct"
    )
    assert ac_ab.paired_deltas["R1"].delta == -ac_ba.paired_deltas["R1"].delta
    assert ac_ab.paired_deltas["R1"].ci95_low == -ac_ba.paired_deltas["R1"].ci95_high
    assert ac_ab.wins == ac_ba.losses

    # Confirm honest abstention detected on q2294 for eve_rag_instruct
    q2294_eve = next(
        s
        for s in summary.per_question_scores
        if s.question_id == "q2294" and s.arm_id == "eve_rag_instruct"
    )
    assert q2294_eve.outcome_category == OutcomeCategory.HONEST_ABSTENTION

    # Confirm R6 was NOT overwritten by blind judge's 0.0
    judged_mapping = key["rubric_key"][first_pkt["packet_id"]]
    judged_score = next(
        s
        for s in summary.per_question_scores
        if s.question_id == judged_mapping["question_id"] and s.arm_id == judged_mapping["arm_id"]
    )
    assert judged_score.judged_by == "blind_host_agent"
    assert judged_score.r6_operational_efficiency > 1.0

    # 5. Cross-run longitudinal comparison (e.g. EVE v2.0 vs v1.9.1)
    evo_summary = compare_runs(
        split,
        responses_a=lit_resps,  # Pretend improved v2.0 responses
        responses_b=eve_resps,
        arm_a="geostars_litwebreview",
        arm_b="eve_rag_instruct",
        label_a="eve_rag_v2.0",
        label_b="eve_rag_v1.9.1",
    )
    assert len(evo_summary.arm_comparisons) == 2
    assert evo_summary.arm_comparisons[0].arm_a == "eve_rag_v2.0"
    assert evo_summary.arm_comparisons[0].arm_b == "eve_rag_v1.9.1"
    assert evo_summary.arm_comparisons[1].arm_a == "eve_rag_v1.9.1"
    assert evo_summary.arm_comparisons[1].arm_b == "eve_rag_v2.0"

    # 6. Render editorial HTML bundle + verify 2D Arm Decision Matrix (R7), XSS & exports
    bundle = write_benchmark_bundle(
        summary, output_dir=tmp_path / "out", split=split, responses=all_resps
    )
    html_text = Path(bundle["benchmark_report_html"]).read_text(encoding="utf-8")
    assert "ESA EVE Modality" in html_text
    assert "<h2>Arm Decision Matrix (R7)</h2>" in html_text
    assert "Pairwise Arm Decision Matrix" not in html_text
    assert "How to read this matrix:" in html_text
    assert "eve_llm_instruct" in html_text and "eve_rag_instruct" in html_text
    assert "Arm A &darr; / Arm B &rarr;" in html_text
    assert "class='decision-matrix'" in html_text
    assert "class='matrix-cell matrix-diag'" in html_text
    assert "id=\"matrix-floating-tip\"" in html_text
    assert "Paired &Delta; [95% CI]" in html_text
    assert "R7 Verdict &amp; Conditions" in html_text
    assert html_text.count("class='verdict-pill ") >= 6
    assert "geostars_litwebreview" in html_text
    assert "<script>alert(1)</script>" not in html_text
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html_text
    assert Path(bundle["index_html"]).is_file()
    assert "R1_accuracy" in Path(bundle["summary_scores_csv"]).read_text(encoding="utf-8")
    md_text = Path(bundle["summary_tables_md"]).read_text(encoding="utf-8")
    assert "## 1. Arm Decision Matrix (`R7`)" in md_text
    assert "| Arm A \\ Arm B |" in md_text
    assert "\\begin{tabular}" in md_text
    assert "`eve_rag_instruct` vs `geostars_litwebreview`" in md_text


def test_generation_prompt_and_stage_timings_in_reports_and_cli_enforcement(
    tmp_path: Path,
) -> None:
    split = _sample_split().model_copy(
        update={
            "generation_prompt": (
                "Compare EVE RAG vs litwebreview on 2 EO questions\n"
                "and check <script>xss_prompt()</script> escaping."
            ),
            "sampling_duration_s": 0.145,
        }
    )
    split_path = tmp_path / "split_manifest.json"
    split_path.write_text(split.model_dump_json(indent=2), encoding="utf-8")

    # Ingest one EVE arm and one peer arm with measured host duration
    eve_raw = tmp_path / "eve.jsonl"
    eve_raw.write_text(
        json.dumps(
            {
                "question_id": "q0005",
                "answer": "Area is 5 ha and drop is 61 m.",
                "latency_s": 8.4,
                "total_tokens": 12000,
            }
        )
        + "\n",
        encoding="utf-8",
    )
    lit_raw = tmp_path / "lit.jsonl"
    lit_raw.write_text(
        json.dumps(
            {
                "question_id": "q0005",
                "answer": "Podolszki et al. report ~5 ha area and 61 m drop.",
                "latency_s": 19.2,
            }
        )
        + "\n",
        encoding="utf-8",
    )
    eve_resps, eve_snap = ingest_generic_jsonl(
        eve_raw,
        arm_id="eve_rag_instruct",
        modality=ArmModality.RAG,
        output_dir=tmp_path / "runs" / "eve",
        duration_s=9.1,
    )
    lit_resps, lit_snap = ingest_generic_jsonl(
        lit_raw,
        arm_id="geostars_litwebreview",
        modality=ArmModality.LITWEBREVIEW,
        output_dir=tmp_path / "runs" / "lit",
        duration_s=21.5,
    )
    assert eve_snap.duration_s == 9.1
    assert lit_snap.duration_s == 21.5
    assert (tmp_path / "runs" / "eve" / "timings.jsonl").is_file()

    # Log explicit llm_judging timing via CLI
    timing_log = tmp_path / "timings.jsonl"
    assert (
        eobench_main(
            [
                "log-timing",
                "--timing-log",
                str(timing_log),
                "--stage",
                "llm_judging",
                "--label",
                "Host Agent Blind R1-R5 Judging",
                "--duration-s",
                "14.3",
                "--item-count",
                "2",
            ]
        )
        == 0
    )

    # Verify judge-prepare creates rubric packets only (no --pairs, respects --arms)
    jp_dir = tmp_path / "judge_cli"
    assert (
        eobench_main(
            [
                "judge-prepare",
                "--split",
                str(split_path),
                "--runs",
                f"{tmp_path / 'runs' / 'eve'},{tmp_path / 'runs' / 'lit'}",
                "--arms",
                "eve_rag_instruct,geostars_litwebreview",
                "--output-dir",
                str(jp_dir),
            ]
        )
        == 0
    )
    jp_packets = json.loads((jp_dir / "blind_packets.json").read_text(encoding="utf-8"))
    assert len(jp_packets["rubric_packets"]) == 1
    assert "pairwise_packets" not in jp_packets

    # Score via CLI (all arm pairs over --arms; auto-discovers timings.jsonl + inherits prompt)
    summary_path = tmp_path / "benchmark_summary.json"
    assert (
        eobench_main(
            [
                "score",
                "--split",
                str(split_path),
                "--runs",
                f"{tmp_path / 'runs' / 'eve'},{tmp_path / 'runs' / 'lit'}",
                "--arms",
                "eve_rag_instruct,geostars_litwebreview",
                "--output",
                str(summary_path),
            ]
        )
        == 0
    )
    loaded_summary = json.loads(summary_path.read_text(encoding="utf-8"))
    assert "Compare EVE RAG vs litwebreview" in loaded_summary["generation_prompt"]
    assert len(loaded_summary["arm_comparisons"]) == 2
    assert loaded_summary["arm_comparisons"][0]["arm_a"] == "eve_rag_instruct"
    assert loaded_summary["arm_comparisons"][0]["arm_b"] == "geostars_litwebreview"
    assert loaded_summary["arm_comparisons"][1]["arm_a"] == "geostars_litwebreview"
    assert loaded_summary["arm_comparisons"][1]["arm_b"] == "eve_rag_instruct"
    stages = {t["stage"] for t in loaded_summary["stage_timings"]}
    assert "sampling" in stages
    assert "llm_judging" in stages
    assert "eve:eve_rag_instruct" in stages
    assert "host_agent:geostars_litwebreview" in stages
    assert "scoring" in stages

    # Also test `eobench compare` CLI with symmetric --run-a/--run-b/--arm-a/--arm-b
    compare_path = tmp_path / "compare_summary.json"
    assert (
        eobench_main(
            [
                "compare",
                "--split",
                str(split_path),
                "--run-a",
                str(tmp_path / "runs" / "eve"),
                "--run-b",
                str(tmp_path / "runs" / "lit"),
                "--arm-a",
                "eve_rag_instruct",
                "--arm-b",
                "geostars_litwebreview",
                "--label-a",
                "eve_rag_custom_a",
                "--label-b",
                "lit_custom_b",
                "--output",
                str(compare_path),
            ]
        )
        == 0
    )
    cmp_doc = json.loads(compare_path.read_text(encoding="utf-8"))
    assert cmp_doc["arm_comparisons"][0]["arm_a"] == "eve_rag_custom_a"
    assert cmp_doc["arm_comparisons"][0]["arm_b"] == "lit_custom_b"

    # Render report bundle via CLI (inherits prompt from summary)
    out_dir = tmp_path / "report_out"
    assert (
        eobench_main(
            [
                "report",
                "--summary",
                str(summary_path),
                "--split",
                str(split_path),
                "--runs",
                f"{tmp_path / 'runs' / 'eve'},{tmp_path / 'runs' / 'lit'}",
                "--output-dir",
                str(out_dir),
            ]
        )
        == 0
    )

    html_report = (out_dir / "benchmark_report.html").read_text(encoding="utf-8")
    index_html = (out_dir / "index.html").read_text(encoding="utf-8")
    md_tables = (out_dir / "summary_tables.md").read_text(encoding="utf-8")

    # Generation prompt present & XSS-escaped across all report outputs
    assert "Compare EVE RAG vs litwebreview" in html_report
    assert "<script>xss_prompt()</script>" not in html_report
    assert "&lt;script&gt;xss_prompt()&lt;/script&gt;" in html_report
    assert "Compare EVE RAG vs litwebreview" in index_html
    assert "&lt;script&gt;xss_prompt()&lt;/script&gt;" in index_html
    assert "## Generation Prompt" in md_tables
    assert "> Compare EVE RAG vs litwebreview" in md_tables

    # Timing breakdown present in all report outputs
    assert "Benchmark Execution Timing Breakdown" in html_report
    assert "chart-timings" in html_report
    assert "llm_judging" in html_report
    assert "Total Runtime" in index_html
    assert "## 3. Execution Timing Breakdown" in md_tables
    assert "llm_judging" in md_tables

    # Hard enforcement: report fails when no generation prompt is recorded or passed
    no_prompt_summary = summarize_benchmark(
        _sample_split(),
        [*eve_resps, *lit_resps],
        snapshots=[eve_snap, lit_snap],
        stage_timings=[StageTiming(stage="llm_judging", duration_s=5.0)],
    )
    no_prompt_path = tmp_path / "no_prompt_summary.json"
    no_prompt_path.write_text(no_prompt_summary.model_dump_json(indent=2), encoding="utf-8")

    with pytest.raises(ValueError, match="generation prompt"):
        eobench_main(
            [
                "report",
                "--summary",
                str(no_prompt_path),
                "--output-dir",
                str(tmp_path / "fail_out"),
            ]
        )

    # Succeeds when --prompt-file is supplied
    prompt_file = tmp_path / "user_prompt.txt"
    prompt_file.write_text("Prompt loaded from file.", encoding="utf-8")
    assert (
        eobench_main(
            [
                "report",
                "--summary",
                str(no_prompt_path),
                "--prompt-file",
                str(prompt_file),
                "--output-dir",
                str(tmp_path / "file_prompt_out"),
            ]
        )
        == 0
    )
    assert "Prompt loaded from file." in (
        tmp_path / "file_prompt_out" / "benchmark_report.html"
    ).read_text(encoding="utf-8")

    # Succeeds for legacy summary when --allow-empty-prompt is explicitly passed
    assert (
        eobench_main(
            [
                "report",
                "--summary",
                str(no_prompt_path),
                "--allow-empty-prompt",
                "--output-dir",
                str(tmp_path / "legacy_out"),
            ]
        )
        == 0
    )


async def test_eve_runner_captures_thinking_provider_trace_retries_errors_and_redacts_secrets(
    tmp_path: Path,
) -> None:
    split = _sample_split()
    secret_key = "eve_super_secret_token_999999"
    stream_calls: dict[str, int] = {"q0005": 0, "q2294": 0}
    conv_counter = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal conv_counter
        path = request.url.path
        if request.method == "GET" and path == "/api/health":
            return httpx.Response(200, json={"status": "healthy", "version": "v1.9.1"})
        if request.method == "POST" and path == "/api/conversations":
            conv_counter += 1
            return httpx.Response(200, json={"id": f"conv-{conv_counter}"})
        if request.method == "POST" and path.endswith("/stream-generate-agentic"):
            body = json.loads(request.content.decode())
            q_text = body["query"]
            if "Kostajnica" in q_text:
                stream_calls["q0005"] += 1
                if stream_calls["q0005"] == 1:
                    return httpx.Response(
                        503,
                        text=f"Upstream overloaded while using Bearer {secret_key}",
                    )
                sse = (
                    'data: {"type": "status", "message": "Searching collections"}\n'
                    'data: {"type": "thinking", "content": "Checking Podolszki et al. 2021 "}\n'
                    'data: {"type": "thinking", "content": "for landslide area and drop."}\n'
                    'data: {"type": "tool_call", "name": "eve_retrieval", '
                    '"args": {"query": "Kostajnica"}}\n'
                    'data: {"type": "tool_result", "name": "eve_retrieval", "count": 1}\n'
                    'data: {"type": "token", "content": "Area was 5 ha with 61 m drop."}\n'
                    'data: {"type": "final", "trace_id": "tr-retry-ok", '
                    '"trace": {"graph": "rag_v2", "nodes": ["retrieve", "synthesize"]}, '
                    '"artifact_ids": ["art-1"], '
                    '"sources_retrieved": [{"title": "Multi-Level Sensing", '
                    '"doi": "10.3390/s22010177"}], '
                    '"usage": [{"input_tokens": 500, "output_tokens": 50, '
                    '"total_tokens": 550, "model": "eve-instruct"}]}\n'
                )
                return httpx.Response(
                    200,
                    content=sse.encode("utf-8"),
                    headers={"Content-Type": "text/event-stream"},
                )
            stream_calls["q2294"] += 1
            return httpx.Response(502, text="Bad Gateway")
        if request.method == "DELETE" and path.startswith("/api/conversations/"):
            return httpx.Response(204)
        return httpx.Response(404)

    run_dir = tmp_path / "run_eve_trace"
    shared_trace = tmp_path / "shared_traces.jsonl"
    async with BenchmarkEVEClient(
        base_url="https://eve-chat.chat/api",
        api_key=secret_key,
        transport=httpx.MockTransport(handler),
        max_retries=2,
        retry_backoff_s=0.0,
    ) as client:
        resps, _ = await run_eve_arm(
            split,
            BUILTIN_ARMS["eve_rag_instruct"],
            output_dir=run_dir,
            client=client,
            trace_log=shared_trace,
        )

    assert len(resps) == 2
    by_qid = {r.question_id: r for r in resps}
    assert by_qid["q0005"].ok is True
    assert by_qid["q0005"].retry_count == 1
    assert "Podolszki et al. 2021" in by_qid["q0005"].thinking
    assert by_qid["q0005"].provider_trace == {
        "graph": "rag_v2",
        "nodes": ["retrieve", "synthesize"],
    }
    assert len(by_qid["q0005"].tool_calls) == 1
    assert len(by_qid["q0005"].tool_results) == 1
    assert len(by_qid["q0005"].attempts) == 2

    # q2294 exhausted 1 initial + 2 retries = 3 attempts
    assert stream_calls["q2294"] == 3
    assert by_qid["q2294"].ok is False
    assert by_qid["q2294"].retry_count == 2
    assert len(by_qid["q2294"].attempts) == 3

    trace_file = run_dir / "traces.jsonl"
    assert trace_file.is_file()
    assert shared_trace.is_file()
    raw_trace_text = trace_file.read_text(encoding="utf-8")
    assert secret_key not in raw_trace_text
    assert "***REDACTED***" in raw_trace_text

    events = [json.loads(line) for line in raw_trace_text.splitlines() if line.strip()]
    event_types = {e["event_type"] for e in events}
    assert {"http_call", "retry", "llm_call", "error", "stage"}.issubset(event_types)
    llm_q5 = next(
        e for e in events if e["event_type"] == "llm_call" and e["question_id"] == "q0005"
    )
    assert "Podolszki et al. 2021" in llm_q5["thinking"]
    assert llm_q5["provider_trace"]["graph"] == "rag_v2"
    assert any(ev.get("type") == "status" for ev in llm_q5["sse_events"])


def test_adjacent_report_trace_json_log_trace_export_trace_and_peer_traces(
    tmp_path: Path,
) -> None:
    # Helper checks
    assert (
        default_trace_path_for_report(tmp_path / "benchmark_report.html")
        == tmp_path / "benchmark_report_trace.json"
    )
    assert (
        default_trace_path_for_report(tmp_path / "executive_summary.md")
        == tmp_path / "executive_summary_trace.json"
    )
    assert (
        extract_thinking_from_text("<think>First check units.</think>Final answer: 5 ha.")
        == "First check units."
    )
    redacted = redact_secrets(
        {
            "Authorization": "Bearer eve_secret_1234567890",
            "total_tokens": 1200,
            "note": "key=eve_secret_1234567890",
        }
    )
    assert redacted["Authorization"] == "***REDACTED***"
    assert redacted["total_tokens"] == 1200
    assert "eve_secret_1234567890" not in redacted["note"]

    split = _sample_split().model_copy(
        update={"generation_prompt": "Benchmark EVE vs host LLM with full trace capture."}
    )
    split_path = tmp_path / "split_manifest.json"
    split_path.write_text(split.model_dump_json(indent=2), encoding="utf-8")

    # Peer JSONL with inline thinking, retries, and an error on q2294
    host_jsonl = tmp_path / "host_raw.jsonl"
    host_jsonl.write_text(
        json.dumps(
            {
                "question_id": "q0005",
                "answer": "Area is 5 ha and elevation drop is 61 m.",
                "thinking": "Recalled UAV survey of Hrvatska Kostajnica landslide.",
                "model": "gemini-host",
                "latency_s": 4.2,
                "total_tokens": 900,
                "retry_count": 1,
                "attempts": [
                    {
                        "attempt": 1,
                        "ok": False,
                        "error": "Rate limit 429",
                        "status_code": 429,
                        "will_retry": True,
                        "retry_delay_s": 0.5,
                    },
                    {"attempt": 2, "ok": True, "duration_s": 3.7},
                ],
            }
        )
        + "\n"
        + json.dumps(
            {
                "question_id": "q2294",
                "ok": False,
                "answer": "",
                "error": "Tool timeout after 60s",
                "latency_s": 60.0,
            }
        )
        + "\n",
        encoding="utf-8",
    )
    trace_log = tmp_path / "traces.jsonl"
    assert (
        eobench_main(
            [
                "ingest-arm",
                "--arm",
                "host_llm",
                "--from-jsonl",
                str(host_jsonl),
                "--duration-s",
                "64.2",
                "--trace-log",
                str(trace_log),
                "--output-dir",
                str(tmp_path / "runs" / "host_llm"),
            ]
        )
        == 0
    )
    assert (tmp_path / "runs" / "host_llm" / "traces.jsonl").is_file()

    # Log a standalone host tool call & thinking trace via CLI (with secret that must be redacted)
    assert (
        eobench_main(
            [
                "log-trace",
                "--trace-log",
                str(trace_log),
                "--event-type",
                "tool_call",
                "--stage",
                "sampling",
                "--operation",
                "geostars-benchmark-dataset.sample_questions",
                "--request-json",
                '{"preset": "custom", "n": 2, "api_key": "eve_should_be_masked_123456"}',
                "--response-json",
                '{"split_id": "test_split_n2"}',
                "--thinking",
                "Selected balanced 2-question split.",
                "--duration-s",
                "0.08",
            ]
        )
        == 0
    )

    # Batch log-trace via --from-file
    batch_file = tmp_path / "batch_events.jsonl"
    batch_file.write_text(
        json.dumps(
            {
                "event_type": "thinking",
                "stage": "llm_judging",
                "question_id": "q0005",
                "thinking": "Comparing candidate claims against 5 ha and 61 m.",
            }
        )
        + "\n",
        encoding="utf-8",
    )
    assert (
        eobench_main(["log-trace", "--trace-log", str(trace_log), "--from-file", str(batch_file)])
        == 0
    )

    # Create judging artifacts with thinking & rationale
    judging_dir = tmp_path / "judging"
    judging_dir.mkdir(parents=True)
    packets, key = build_blind_judge_packets(
        split,
        [
            ArmResponse.model_validate(r)
            for r in [
                json.loads(line)
                for line in (tmp_path / "runs" / "host_llm" / "responses.jsonl")
                .read_text(encoding="utf-8")
                .splitlines()
                if line.strip()
            ]
        ],
        output_dir=judging_dir,
        seed=42,
    )
    first_pkt_id = packets["rubric_packets"][0]["candidates"][0]["packet_id"]
    judgements_path = judging_dir / "judgements.json"
    judgements_path.write_text(
        json.dumps(
            {
                "judging_duration_s": 5.5,
                "thinking": "Overall rubric calibration notes.",
                "rubric_judgements": [
                    {
                        "packet_id": first_pkt_id,
                        "r1_accuracy": 5.0,
                        "r2_provenance": 3.0,
                        "r3_scientific_validity": 4.5,
                        "r4_trust_calibration": 3.5,
                        "r5_completeness_generalization": 5.0,
                        "outcome_category": "correct_ungrounded",
                        "failure_attribution": "none",
                        "thinking": "Exact numeric match without explicit citation.",
                        "rationale": "Matches 5 ha and 61 m.",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    assert key["rubric_key"][first_pkt_id]["arm_id"] == "host_llm"

    summary_path = tmp_path / "benchmark_summary.json"
    assert (
        eobench_main(
            [
                "score",
                "--split",
                str(split_path),
                "--runs",
                str(tmp_path / "runs" / "host_llm"),
                "--judgements",
                str(judgements_path),
                "--blind-key",
                str(judging_dir / "blind_key.json"),
                "--trace-log",
                str(trace_log),
                "--output",
                str(summary_path),
            ]
        )
        == 0
    )

    # Render report bundle -> must automatically write adjacent benchmark_report_trace.json
    report_dir = tmp_path / "report_bundle"
    assert (
        eobench_main(
            [
                "report",
                "--summary",
                str(summary_path),
                "--split",
                str(split_path),
                "--runs",
                str(tmp_path / "runs" / "host_llm"),
                "--judgements",
                str(judgements_path),
                "--blind-key",
                str(judging_dir / "blind_key.json"),
                "--traces",
                str(trace_log),
                "--output-dir",
                str(report_dir),
            ]
        )
        == 0
    )

    adj_trace_path = report_dir / "benchmark_report_trace.json"
    assert adj_trace_path.is_file()
    trace_raw = adj_trace_path.read_text(encoding="utf-8")
    assert "eve_should_be_masked_123456" not in trace_raw
    assert "***REDACTED***" in trace_raw

    trace_doc = json.loads(trace_raw)
    assert trace_doc["report_file"] == "benchmark_report.html"
    assert trace_doc["generation_prompt"] == "Benchmark EVE vs host LLM with full trace capture."
    assert trace_doc["stats"]["total_events"] >= 6
    assert trace_doc["stats"]["total_thinking_events"] >= 3
    assert trace_doc["stats"]["total_retries"] >= 1
    assert trace_doc["stats"]["total_errors"] >= 2
    assert len(trace_doc["responses"]) == 2
    assert len(trace_doc["errors_summary"]) >= 2
    assert len(trace_doc["retries_summary"]) >= 1
    assert trace_doc["judgements"] is not None
    assert any(e["event_type"] == "judging" for e in trace_doc["events"])

    # Verify links & trace UI in HTML, index.html, and summary_tables.md
    html_text = (report_dir / "benchmark_report.html").read_text(encoding="utf-8")
    index_text = (report_dir / "index.html").read_text(encoding="utf-8")
    md_text = (report_dir / "summary_tables.md").read_text(encoding="utf-8")
    assert "benchmark_report_trace.json" in html_text
    assert "Execution Trace, Thinking, Errors &amp; Retries" in html_text
    assert "Thinking / Reasoning Trace" in html_text
    assert "retries: 1" in html_text
    assert "benchmark_report_trace.json" in index_text
    assert "Execution Trace JSON" in index_text
    assert "benchmark_report_trace.json" in md_text

    # Custom report filename writes matching adjacent trace JSON
    custom_dir = tmp_path / "custom_bundle"
    assert (
        eobench_main(
            [
                "report",
                "--summary",
                str(summary_path),
                "--split",
                str(split_path),
                "--runs",
                str(tmp_path / "runs" / "host_llm"),
                "--report-name",
                "eve_parametric_report.html",
                "--output-dir",
                str(custom_dir),
            ]
        )
        == 0
    )
    assert (custom_dir / "eve_parametric_report.html").is_file()
    assert (custom_dir / "eve_parametric_report_trace.json").is_file()

    # Standalone export-trace for an arbitrary custom Markdown report
    standalone_md = tmp_path / "executive_summary.md"
    standalone_md.write_text("# Executive Summary\n", encoding="utf-8")
    assert (
        eobench_main(
            [
                "export-trace",
                "--for-report",
                str(standalone_md),
                "--summary",
                str(summary_path),
                "--split",
                str(split_path),
                "--runs",
                str(tmp_path / "runs" / "host_llm"),
                "--traces",
                str(trace_log),
            ]
        )
        == 0
    )
    standalone_trace = tmp_path / "executive_summary_trace.json"
    assert standalone_trace.is_file()
    assert json.loads(standalone_trace.read_text(encoding="utf-8"))["report_file"] == (
        "executive_summary.md"
    )


def test_arm_decision_matrix_r7_layout_hover_popovers_and_legacy_inversion() -> None:
    """Verify 2D Arm Decision Matrix (R7), hover details, deduplicated delta chart, and XSS."""
    # Provide only one direction (A, B) to confirm legacy single-direction summaries auto-invert
    ac_ab = ArmComparison(
        arm_a="eve_llm_instruct",
        arm_b="eve_rag_instruct",
        n_paired=10,
        arm_a_rubric_means={"R1": 4.4, "R2": 4.0, "R3": 4.2, "R4": 4.5, "R5": 4.1, "R6": 4.3},
        arm_b_rubric_means={"R1": 3.1, "R2": 3.2, "R3": 3.4, "R4": 3.0, "R5": 3.3, "R6": 3.8},
        paired_deltas={
            "R1": PairedMetricDelta(
                metric="R1",
                arm_a_mean=4.4,
                arm_b_mean=3.1,
                delta=1.3,
                ci95_low=0.85,
                ci95_high=1.75,
                mcnemar_p=0.0156,
                n_paired=10,
            ),
            "R4": PairedMetricDelta(
                metric="R4",
                arm_a_mean=4.5,
                arm_b_mean=3.0,
                delta=1.5,
                ci95_low=0.95,
                ci95_high=2.05,
                mcnemar_p=0.0078,
                n_paired=10,
            ),
            "R6": PairedMetricDelta(
                metric="R6",
                arm_a_mean=4.3,
                arm_b_mean=3.8,
                delta=0.5,
                ci95_low=0.1,
                ci95_high=0.9,
                n_paired=10,
            ),
        },
        wins=8,
        ties=1,
        losses=1,
        elo_a=1580.0,
        elo_b=1420.0,
        r7_verdict=WorthwhileVerdict.CLEAR_ADVANTAGE,
        r7_summary="eve_llm_instruct delivers a consistent net gain over eve_rag_instruct.",
        r7_conditions=[
            "Advantage in domain=wildfires (n=5, ΔR1=+1.30).",
            "Unsafe <script>xss_cond()</script> text must be escaped.",
        ],
    )
    summary = BenchmarkSummary(
        benchmark_id="matrix_test",
        created_at="2026-12-12T00:00:00+00:00",
        split_id="s1",
        total_questions=10,
        generation_prompt="Compare eve_llm_instruct and eve_rag_instruct.",
        arms=[
            ArmSummary(
                arm_id="eve_llm_instruct",
                modality=ArmModality.PARAMETRIC_LLM,
                n_questions=10,
                rubric_means=ac_ab.arm_a_rubric_means,
            ),
            ArmSummary(
                arm_id="eve_rag_instruct",
                modality=ArmModality.RAG,
                n_questions=10,
                rubric_means=ac_ab.arm_b_rubric_means,
            ),
        ],
        arm_comparisons=[ac_ab],
    )

    html_doc = render_benchmark_report_html(summary)
    assert "<h2>Arm Decision Matrix (R7)</h2>" in html_doc
    assert "Pairwise Arm Decision Matrix" not in html_doc
    assert "Arm A &darr; / Arm B &rarr;" in html_doc
    assert "How to read this matrix:" in html_doc
    # Both cells populated: (eve_llm_instruct, eve_rag_instruct) = Clear Advantage,
    # and auto-inverted (eve_rag_instruct, eve_llm_instruct) = Not Worthwhile
    assert "verdict-pass matrix-tag" in html_doc
    assert "Clear Advantage" in html_doc
    assert "verdict-fail matrix-tag" in html_doc
    assert "Not Worthwhile" in html_doc
    # Hover tooltip detail carries both Paired Δ [95% CI] and R7 conditions for both directions
    assert "R1 +1.30 [+0.85, +1.75]" in html_doc
    assert "R1 -1.30 [-1.75, -0.85]" in html_doc
    assert "McNemar p=0.0078" in html_doc
    assert "Advantage in domain=wildfires" in html_doc
    assert "<script>xss_cond()</script>" not in html_doc
    assert "&lt;script&gt;xss_cond()&lt;/script&gt;" in html_doc
    # Diagonal self-comparison cells present (2 arms -> 2 diagonal cells)
    assert html_doc.count("class='matrix-cell matrix-diag'") == 2
    # Chart payload deduplicates unordered pairs so bar chart doesn't show mirror duplicates
    marker = '<script type="application/json" id="eobench-chart-data">'
    start = html_doc.index(marker) + len(marker)
    end = html_doc.index("</script>", start)
    chart_data = json.loads(html_doc[start:end])
    assert chart_data["armDeltas"]["labels"] == ["eve_llm_instruct vs eve_rag_instruct"]

    # Markdown export also renders the 2D matrix with both directions
    md_doc = export_summary_markdown_and_latex(summary)
    assert "## 1. Arm Decision Matrix (`R7`)" in md_doc
    assert "| Arm A \\ Arm B | `eve_llm_instruct` | `eve_rag_instruct` |" in md_doc
    assert "| **`eve_llm_instruct`** | — | **Clear Advantage** |" in md_doc
    assert "| **`eve_rag_instruct`** | **Not Worthwhile** | — |" in md_doc
