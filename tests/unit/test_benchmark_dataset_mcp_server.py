"""Unit tests for the ``geostars-benchmark-dataset`` local containerized MCP server."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from geostars_core.installer import (
    ComponentKind,
    load_container_manifest,
    needs_eve_access,
    needs_gee_access,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
_MCP_SRC = REPO_ROOT / "mcp_servers" / "geostars-benchmark-dataset" / "src"
if str(_MCP_SRC) not in sys.path:
    sys.path.insert(0, str(_MCP_SRC))

from geostars_benchmark_dataset_mcp.logic import (  # noqa: E402
    check_output_path_mounted,
    count_benchmark_questions,
    estimate_benchmark_token_budget,
    get_benchmark_question,
    get_benchmark_questions,
    inspect_benchmark_dataset,
    list_benchmark_domains,
    sample_benchmark_questions,
    search_benchmark_dataset,
)
from geostars_benchmark_dataset_mcp.server import server as dataset_mcp_server  # noqa: E402
from geostars_benchmark_dataset_mcp.store import DatasetStore, resolve_dataset_path  # noqa: E402

BENCHMARK_JSON = REPO_ROOT / "data" / "eoqa_benchmark.json"


def _write_synthetic_dataset(path: Path) -> Path:
    records = [
        {
            "id": "q0001",
            "source_paper": {
                "title": "Sentinel-1 InSAR Landslide Monitoring in Piedmont",
                "authors": "Alice Smith, Bob Jones",
                "year": 2024,
                "url": "https://doi.org/10.3390/s24113327",
            },
            "question": "What was the landslide area and displacement monitored by Sentinel-1?",
            "answer": "The landslide area was 5 ha with 120 mm displacement.",
            "domain": "landslides",
            "source_collection": "eve_jan2026",
        },
        {
            "id": "q0002",
            "source_paper": {
                "title": "River Basin Flood Extent Mapping With SAR and Optical Imagery",
                "authors": "Clara Lee",
                "year": 2022,
                "url": "https://doi.org/10.1016/j.rse.2022.100001",
            },
            "question": "Combining SAR and optical imagery, what flood extent occurred in 2021?",
            "answer": "Flood extent reached 420 km².",
            "domain": "water",
            "source_collection": "eve_jan2026",
        },
        {
            "id": "q0003",
            "source_paper": {
                "title": "Active Wildfire Burnt Area Detection in Mediterranean Forests",
                "authors": "Diego Ruiz",
                "year": 2025,
                "url": "https://example.org/wildfire-report",
            },
            "question": "What was the active burnt area reported by EFFIS in August 2025?",
            "answer": "Burnt area totaled 14,000 ha.",
            "domain": "wildfires",
            "source_collection": "eve_jan2026",
        },
        {
            "id": "q0004",
            "source_paper": {
                "title": "Greenland Ice Sheet Volume Loss From CryoSat-2 and ICESat-2",
                "authors": "Elena Patel",
                "year": 2024,
                "url": "https://doi.org/10.1029/2024gl110822",
            },
            "question": (
                "Combining CryoSat-2 and ICESat-2, what was mean annual Greenland ice volume loss?"
            ),
            "answer": "Mean volume loss was 196 ± 37 km³/yr.",
            "domain": "cryosphere",
            "source_collection": "websearch",
        },
        {
            "id": "q0005",
            "source_paper": {
                "title": "Why Optical Indices Saturate in Dense Tropical Canopies",
                "authors": "Frank Chen",
                "year": 2019,
                "url": "https://doi.org/10.1016/j.rse.2019.00005",
            },
            "question": "Why does NDVI saturate and what are the limitations in dense forests?",
            "answer": "Red reflectance saturates at high leaf area index.",
            "domain": "forests",
            "source_collection": "websearch",
        },
        {
            "id": "q0006",
            "source_paper": {
                "title": "Post-Fire Mediterranean Pine Recovery in Spain",
                "authors": "Alba Viana-Soto",
                "year": 2022,
                "url": "https://doi.org/10.1016/j.rse.2022.113239",
            },
            "question": "How much area burned in the 2017 Yeste wildfire?",
            "answer": "Over 3,200 ha burned in 2017.",
            "domain": "wildfires",
            "source_collection": "websearch",
        },
    ]
    path.write_text(json.dumps(records, indent=2), encoding="utf-8")
    return path


def test_benchmark_dataset_mcp_manifest() -> None:
    mcp_dir = REPO_ROOT / "mcp_servers" / "geostars-benchmark-dataset"
    manifest = load_container_manifest(mcp_dir, expected_kind=ComponentKind.MCP_SERVER)
    assert manifest.kind == ComponentKind.MCP_SERVER
    assert manifest.name == "geostars-benchmark-dataset"
    assert manifest.image == "geostars-mcp-geostars-benchmark-dataset:latest"
    assert manifest.build_context == "repo_root"
    assert manifest.network == "none"
    assert "GEOSTARS_BENCHMARK_DATASET" in manifest.env_passthrough
    assert needs_eve_access([manifest]) is False
    assert needs_gee_access([manifest]) is False


def test_dataset_store_caching_and_path_resolution(tmp_path: Path) -> None:
    ds_file = _write_synthetic_dataset(tmp_path / "mini.json")
    resolved = resolve_dataset_path(env={"GEOSTARS_BENCHMARK_DATASET": str(ds_file)})
    assert resolved == ds_file.resolve()

    store = DatasetStore()
    idx1, hit1 = store.get(ds_file)
    assert hit1 is False
    assert len(idx1.questions) == 6
    assert "q0001" in idx1.by_id

    idx2, hit2 = store.get(ds_file)
    assert hit2 is True
    assert idx2 is idx1


def test_inspect_domains_count_search_and_lookup(tmp_path: Path) -> None:
    ds_file = _write_synthetic_dataset(tmp_path / "mini.json")
    store = DatasetStore()

    ins = inspect_benchmark_dataset(ds_file, store=store)
    assert ins["ok"] is True
    assert ins["total_questions"] == 6
    assert ins["with_doi"] == 5
    assert ins["timing"]["cache_hit"] is False
    assert "quota" in ins["available_strategies"]

    doms = list_benchmark_domains(collections="websearch", dataset_path=ds_file, store=store)
    assert doms["ok"] is True
    assert doms["total_questions"] == 3
    assert doms["timing"]["cache_hit"] is True
    assert {d["domain"] for d in doms["domains"]} == {"cryosphere", "forests", "wildfires"}

    cnt = count_benchmark_questions(
        domains=["wildfires", "landslides"],
        year_min=2022,
        dataset_path=ds_file,
        store=store,
    )
    assert cnt["matching_questions"] == 3
    assert cnt["by_collection"] == {"eve_jan2026": 2, "websearch": 1}

    # O(1) single question lookup + numeric claims extraction
    q1 = get_benchmark_question(
        "q0001", include_numeric_claims=True, dataset_path=ds_file, store=store
    )
    assert q1["ok"] is True
    assert q1["found"] is True
    assert q1["question"]["id"] == "q0001"
    assert len(q1["question"]["reference_numeric_claims"]) == 2

    q_miss = get_benchmark_question("q9999", dataset_path=ds_file, store=store)
    assert q_miss["ok"] is False
    assert q_miss["found"] is False

    # Batch lookup + SplitManifest creation
    batch = get_benchmark_questions(
        ["q0004", "q0001", "q9999"],
        as_split_manifest=True,
        generation_prompt="Benchmark q0001 and q0004",
        output_path=tmp_path / "batch_split.json",
        dataset_path=ds_file,
        store=store,
    )
    assert batch["found_count"] == 2
    assert batch["missing_ids"] == ["q9999"]
    assert batch["split_manifest"]["generation_prompt"] == "Benchmark q0001 and q0004"
    assert (tmp_path / "batch_split.json").is_file()

    # Search with DOI, author, query, pagination, snippets
    s_doi = search_benchmark_dataset(
        doi="10.1029/2024gl110822", dataset_path=ds_file, store=store
    )
    assert s_doi["total_matches"] == 1
    assert s_doi["results"][0]["id"] == "q0004"

    s_kw = search_benchmark_dataset(
        query="wildfire",
        search_fields="all",
        limit=1,
        offset=0,
        snippet_chars=40,
        dataset_path=ds_file,
        store=store,
    )
    assert s_kw["total_matches"] == 2
    assert s_kw["returned"] == 1
    assert s_kw["has_more"] is True


def test_sampling_strategies_quotas_truncation_and_tokens(tmp_path: Path) -> None:
    ds_file = _write_synthetic_dataset(tmp_path / "mini.json")
    store = DatasetStore()

    # Explicit per_collection quota (passed as JSON string to test coercion)
    q_res = sample_benchmark_questions(
        per_collection='{"eve_jan2026": 2, "websearch": 1}',
        seed=7,
        generation_prompt="Sample 2 eve_jan2026 and 1 websearch",
        output_path=tmp_path / "quota_split.json",
        dataset_path=ds_file,
        store=store,
    )
    assert q_res["ok"] is True
    assert q_res["total_questions"] == 3
    assert q_res["collection_counts"] == {"eve_jan2026": 2, "websearch": 1}
    assert q_res["split_manifest"]["generation_prompt"] == "Sample 2 eve_jan2026 and 1 websearch"
    assert q_res["split_manifest"]["sampling_duration_s"] is not None
    assert (tmp_path / "quota_split.json").is_file()

    # Disjoint sampling using exclude_ids
    disjoint = sample_benchmark_questions(
        preset="full",
        exclude_ids=q_res["question_ids"],
        dataset_path=ds_file,
        store=store,
    )
    assert set(disjoint["question_ids"]).isdisjoint(set(q_res["question_ids"]))
    assert disjoint["total_questions"] == 3

    # k_per_domain
    kdom = sample_benchmark_questions(
        k_per_domain=1,
        seed=42,
        dataset_path=ds_file,
        store=store,
    )
    assert kdom["total_questions"] == 5
    assert all(c == 1 for c in kdom["domain_counts"].values())

    # balanced_by_collection & uniform & proportional
    for strat in ("uniform", "proportional", "balanced_by_collection", "balanced_by_domain"):
        res = sample_benchmark_questions(
            preset="custom",
            n=4,
            strategy=strat,
            seed=42,
            dataset_path=ds_file,
            store=store,
        )
        assert res["total_questions"] == 4

    # Context-window truncation guard
    trunc = sample_benchmark_questions(
        preset="full",
        max_inline_questions=2,
        include_answers=False,
        dataset_path=ds_file,
        store=store,
    )
    assert trunc["total_questions"] == 6
    assert trunc["truncated"] is True
    assert trunc["inline_questions_count"] == 2
    assert len(trunc["question_ids"]) == 6
    assert trunc["split_manifest"]["questions"][0]["reference_answer"] is None

    # Token budget estimation (filtered subset)
    tok = estimate_benchmark_token_budget(
        collections=["eve_jan2026"],
        arms=["eve_rag_instruct", "eve_agentic"],
        dataset_path=ds_file,
        store=store,
    )
    assert tok["n_questions"] == 3
    assert tok["per_arm"] == {"eve_rag_instruct": 54_000, "eve_agentic": 78_000}
    assert tok["total_tokens"] == 132_000


def test_real_dataset_sampling_via_mcp_logic() -> None:
    if not BENCHMARK_JSON.is_file():
        pytest.skip("data/eoqa_benchmark.json not present")
    store = DatasetStore()
    res = sample_benchmark_questions(
        k_per_domain=1,
        seed=42,
        include_questions=False,
        dataset_path=BENCHMARK_JSON,
        store=store,
    )
    assert res["total_questions"] == 27
    assert len(res["domain_counts"]) == 27
    assert res["inline_questions_count"] == 0


async def test_mcp_server_exposes_all_eight_tools() -> None:
    tools = await dataset_mcp_server.list_tools()
    names = {t.name for t in tools}
    assert names == {
        "inspect_dataset",
        "list_domains",
        "count_questions",
        "sample_questions",
        "get_question",
        "get_questions",
        "search_questions",
        "estimate_benchmark_tokens",
    }


def test_check_output_path_mounted_guards_unmounted_container_writes(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Outside container: always writable
    ok_host, warn_host = check_output_path_mounted(tmp_path / "out.json", in_container=False)
    assert ok_host is True
    assert warn_host is None

    unmounted_proc = (
        "overlay / overlay rw,relatime 0 0\n"
        "/dev/sda1 /etc/hosts ext4 rw,relatime 0 0\n"
        "tmpfs /tmp tmpfs rw,nosuid 0 0\n"
    )
    ok_unmounted, warn_unmounted = check_output_path_mounted(
        Path("/workspace/split.json"),
        in_container=True,
        proc_mounts_text=unmounted_proc,
    )
    assert ok_unmounted is False
    assert warn_unmounted is not None
    assert "--workspace-dir" in warn_unmounted

    ok_tmp, warn_tmp = check_output_path_mounted(
        Path("/tmp/ephemeral.json"),
        in_container=True,
        proc_mounts_text=unmounted_proc,
    )
    assert ok_tmp is False
    assert warn_tmp is not None

    mounted_rw_proc = unmounted_proc + "/dev/sda1 /workspace ext4 rw,relatime 0 0\n"
    ok_rw, warn_rw = check_output_path_mounted(
        Path("/workspace/bench_out/split.json"),
        in_container=True,
        proc_mounts_text=mounted_rw_proc,
    )
    assert ok_rw is True
    assert warn_rw is None

    mounted_ro_proc = unmounted_proc + "/dev/sda1 /workspace ext4 ro,relatime 0 0\n"
    ok_ro, warn_ro = check_output_path_mounted(
        Path("/workspace/bench_out/split.json"),
        in_container=True,
        proc_mounts_text=mounted_ro_proc,
    )
    assert ok_ro is False
    assert warn_ro is not None
    assert "read-only" in warn_ro

    # End-to-end tool behavior: refuse trapped writes but still return split_manifest cleanly
    ds_file = _write_synthetic_dataset(tmp_path / "mini.json")
    store = DatasetStore()
    trapped_target = tmp_path / "should_not_exist.json"
    monkeypatch.setattr(
        "geostars_benchmark_dataset_mcp.logic.check_output_path_mounted",
        lambda _p: (False, "Refused: /workspace is not bind-mounted."),
    )

    s_res = sample_benchmark_questions(
        preset="custom",
        n=2,
        seed=1,
        output_path=trapped_target,
        dataset_path=ds_file,
        store=store,
    )
    assert s_res["ok"] is True
    assert s_res["output_path"] is None
    assert s_res["output_written"] is False
    assert "not bind-mounted" in s_res["output_warning"]
    assert len(s_res["split_manifest"]["questions"]) == 2
    assert not trapped_target.exists()

    g_res = get_benchmark_questions(
        ["q0001", "q0002"],
        as_split_manifest=True,
        output_path=trapped_target,
        dataset_path=ds_file,
        store=store,
    )
    assert g_res["ok"] is True
    assert g_res["output_path"] is None
    assert g_res["output_written"] is False
    assert "not bind-mounted" in g_res["output_warning"]
    assert not trapped_target.exists()
