"""Unit tests for the containerized ``geostars-benchmark`` skill (``eobench``)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import httpx
import pytest

from geostars_core.benchmark import (
    ArmModality,
    ArmResponse,
    BenchmarkQuestion,
    BenchmarkTrack,
    OutcomeCategory,
    SourcePaper,
    SplitManifest,
    StageTiming,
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

from geostars_benchmark.arms import BUILTIN_ARMS, DEFAULT_TRACK_PAIRS, MATCHUPS_BY_ID  # noqa: E402
from geostars_benchmark.cli import main as eobench_main  # noqa: E402
from geostars_benchmark.eve_runner import (  # noqa: E402
    BenchmarkEVEClient,
    check_index_presence,
    extract_python_code_block,
    run_eve_arm,
)
from geostars_benchmark.ingestors import (  # noqa: E402
    export_host_tasks,
    ingest_gee_analysis_dir,
    ingest_generic_jsonl,
    ingest_litwebreview_dir,
)
from geostars_benchmark.report_renderer import write_benchmark_bundle  # noqa: E402
from geostars_benchmark.scoring import (  # noqa: E402
    build_blind_judge_packets,
    compare_runs,
    summarize_benchmark,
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
    assert len(DEFAULT_TRACK_PAIRS) == 12
    assert len(MATCHUPS_BY_ID) == 12
    assert MATCHUPS_BY_ID["track1_finetuned_vs_fallback"].track == BenchmarkTrack.TRACK1_FINETUNED
    assert MATCHUPS_BY_ID["track2_rag_vs_litwebreview"].track == BenchmarkTrack.TRACK2_RAG
    assert MATCHUPS_BY_ID["track3_agentic_vs_gee_analysis"].track == BenchmarkTrack.TRACK3_AGENTIC
    assert (
        MATCHUPS_BY_ID["track4_geecodegen_rag_vs_host"].track == BenchmarkTrack.TRACK4_GEECODEGEN
    )
    assert needs_eve_access([manifest]) is True


async def test_mocked_eve_runner_index_check_tracks_and_resumable_checkpoint(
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

        # 3. Run Track 4 EVE GEE Codegen arm (extracts final returned Python script)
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


def test_ingestors_blind_judging_scoring_track5_and_editorial_report(tmp_path: Path) -> None:
    split = _sample_split()
    split.questions[0].in_eve_index = True
    split.questions[1].in_eve_index = False

    # Export host tasks
    tasks_doc = export_host_tasks(split, output_path=tmp_path / "tasks.json")
    assert tasks_doc["total_tasks"] == 2
    assert "def gee_main" in tasks_doc["tasks"][0]["gee_codegen_prompt"]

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

    # 2. Ingest native gee-analysis QuestionRecord (numeric-only <RESULT> + validation_result.json)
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
    gee_resps, gee_snap = ingest_gee_analysis_dir(
        tmp_path / "ext_gee",
        arm_id="gee_analysis",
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

    # 4. Blind judge packets + deterministic unblinding + R6 invariance
    packets, key = build_blind_judge_packets(
        split, all_resps, output_dir=tmp_path / "judging", seed=123
    )
    assert len(packets["rubric_packets"]) == 2
    assert len(packets["pairwise_packets"]) == 2

    first_pkt = packets["rubric_packets"][0]["candidates"][0]
    first_pair = packets["pairwise_packets"][0]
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
        "pairwise_judgements": [
            {
                "pair_id": first_pair["pair_id"],
                "winner": "Candidate_A",
                "rationale": "Stronger provenance.",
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
    assert len(summary.track_comparisons) == 1
    assert summary.track_comparisons[0].track == BenchmarkTrack.TRACK2_RAG
    assert summary.track_comparisons[0].matchup_id == "track2_rag_vs_litwebreview"
    assert first_pair["matchup_id"] == "track2_rag_vs_litwebreview"
    assert first_pair["pair_id"].startswith("pair_track2_rag_vs_litwebreview_")
    assert summary.pairwise_judgements[0].matchup_id == "track2_rag_vs_litwebreview"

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

    # 5. Track 5 longitudinal comparison (e.g. EVE v2.0 vs v1.9.1)
    evo_summary = compare_runs(
        split,
        eve_responses=lit_resps,  # Pretend improved v2.0 responses
        peer_responses=eve_resps,
        eve_arm="geostars_litwebreview",
        peer_arm="eve_rag_instruct",
        track=BenchmarkTrack.TRACK5_EVOLUTION,
        eve_label="eve_rag_v2.0",
        peer_label="eve_rag_v1.9.1",
    )
    assert len(evo_summary.track_comparisons) == 1
    assert evo_summary.track_comparisons[0].track == BenchmarkTrack.TRACK5_EVOLUTION

    # 6. Render editorial HTML bundle + verify XSS escaping + CSV/MD/LaTeX
    bundle = write_benchmark_bundle(
        summary, output_dir=tmp_path / "out", split=split, responses=all_resps
    )
    html_text = Path(bundle["benchmark_report_html"]).read_text(encoding="utf-8")
    assert "ESA EVE Modality" in html_text
    assert "track2_rag_vs_litwebreview" in html_text
    assert "<script>alert(1)</script>" not in html_text
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html_text
    assert Path(bundle["index_html"]).is_file()
    assert "R1_accuracy" in Path(bundle["summary_scores_csv"]).read_text(encoding="utf-8")
    md_text = Path(bundle["summary_tables_md"]).read_text(encoding="utf-8")
    assert "\\begin{tabular}" in md_text
    assert "track2_rag_vs_litwebreview" in md_text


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

    # Score via CLI (auto-discovers timings.jsonl from runs and split parent dir + inherits prompt)
    summary_path = tmp_path / "benchmark_summary.json"
    assert (
        eobench_main(
            [
                "score",
                "--split",
                str(split_path),
                "--runs",
                f"{tmp_path / 'runs' / 'eve'},{tmp_path / 'runs' / 'lit'}",
                "--output",
                str(summary_path),
            ]
        )
        == 0
    )
    loaded_summary = json.loads(summary_path.read_text(encoding="utf-8"))
    assert "Compare EVE RAG vs litwebreview" in loaded_summary["generation_prompt"]
    stages = {t["stage"] for t in loaded_summary["stage_timings"]}
    assert "sampling" in stages
    assert "llm_judging" in stages
    assert "eve:eve_rag_instruct" in stages
    assert "host_agent:geostars_litwebreview" in stages
    assert "scoring" in stages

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
