"""Pure deterministic tool logic for the ``geostars-benchmark-dataset`` MCP server."""

from __future__ import annotations

import contextlib
import json
import os
import tempfile
import time
from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from geostars_benchmark_dataset_mcp.store import DEFAULT_STORE, DatasetStore
from geostars_core.benchmark.dataset import (
    SAMPLING_STRATEGIES,
    VALID_SEARCH_FIELDS,
    create_stratified_split,
    estimate_eve_tokens_breakdown,
    extract_doi,
    filter_questions,
    inspect_dataset,
    search_benchmark_questions,
)
from geostars_core.benchmark.models import BenchmarkQuestion, QuestionArchetype
from geostars_core.benchmark.numeric import extract_claims_from_text

PRESET_DESCRIPTIONS: dict[str, str] = {
    "smoke": "20 balanced items (10 eve_jan2026 + 10 websearch OOD, stratified by domain)",
    "standard": "160 balanced items (60 eve_jan2026 + 100 websearch OOD, stratified by domain)",
    "full": "All questions matching the active filters",
    "custom": "Exact count n (or explicit quota / k_per_*) sampled via selected strategy",
}


def _coerce_str_list(raw: Sequence[str] | str | None) -> list[str] | None:
    if raw is None:
        return None
    if isinstance(raw, str):
        parts = [p.strip() for p in raw.split(",") if p.strip()]
        return parts or None
    out = [str(item).strip() for item in raw if str(item).strip()]
    return out or None


def _coerce_int_mapping(raw: Mapping[str, int] | str | None) -> dict[str, int] | None:
    if raw is None:
        return None
    if isinstance(raw, str):
        cleaned = raw.strip()
        if not cleaned:
            return None
        parsed = json.loads(cleaned)
        if not isinstance(parsed, dict):
            raise ValueError(
                f"Quota JSON string must decode to an object, got {type(parsed).__name__}."
            )
        return {str(k): int(v) for k, v in parsed.items()}
    out = {str(k): int(v) for k, v in raw.items()}
    return out or None


def _atomic_write_json(path: Path, payload: Any) -> Path:
    """Write UTF-8 pretty JSON atomically with host-UID alignment when running in Docker."""
    owner: tuple[int, int] | None = None
    if os.geteuid() == 0:
        for cand in (path.parent, *path.parent.parents):
            if cand.exists():
                st = cand.stat()
                if st.st_uid != 0 or st.st_gid != 0:
                    owner = (st.st_uid, st.st_gid)
                    break

    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
        os.chmod(tmp_path, 0o644)
        if owner is not None and os.geteuid() == 0:
            with contextlib.suppress(OSError):
                os.chown(tmp_path, owner[0], owner[1])
        os.replace(tmp_path, path)
    except Exception:
        with contextlib.suppress(OSError):
            tmp_path.unlink()
        raise
    return path


def _serialize_question(
    q: BenchmarkQuestion,
    *,
    include_answer: bool = True,
    snippet_chars: int | None = None,
    include_numeric_claims: bool = False,
) -> dict[str, Any]:
    data = q.model_dump(mode="json")
    if not include_answer:
        data["reference_answer"] = None
    elif snippet_chars is not None and snippet_chars > 0 and data.get("reference_answer"):
        ans = str(data["reference_answer"])
        if len(ans) > snippet_chars:
            data["reference_answer"] = ans[:snippet_chars].rstrip() + "…"
    if snippet_chars is not None and snippet_chars > 0 and len(q.question) > snippet_chars:
        data["question"] = q.question[:snippet_chars].rstrip() + "…"
    if include_numeric_claims:
        claims = (
            extract_claims_from_text(q.reference_answer, source_ref="reference")
            if q.reference_answer
            else []
        )
        data["reference_numeric_claims"] = [c.model_dump(mode="json") for c in claims]
    return data


def _timing_block(t0: float, *, cache_hit: bool, load_duration_s: float) -> dict[str, Any]:
    return {
        "stage": "sampling",
        "duration_s": round(time.perf_counter() - t0, 4),
        "cache_hit": cache_hit,
        "dataset_load_duration_s": load_duration_s,
    }


def _collection_domain_matrix(questions: Sequence[BenchmarkQuestion]) -> dict[str, dict[str, int]]:
    grid: dict[str, Counter[str]] = defaultdict(Counter)
    for q in questions:
        grid[q.domain][q.source_collection] += 1
    return {
        dom: dict(sorted(counts.items()))
        for dom, counts in sorted(grid.items(), key=lambda x: (-sum(x[1].values()), x[0]))
    }


def inspect_benchmark_dataset(
    dataset_path: str | Path | None = None,
    *,
    store: DatasetStore = DEFAULT_STORE,
) -> dict[str, Any]:
    """Return full dataset overview, cross-tabs, presets, and supported sampling strategies."""
    t0 = time.perf_counter()
    idx, cache_hit = store.get(dataset_path)
    base = inspect_dataset(idx.questions)
    with_doi = sum(
        1
        for q in idx.questions
        if q.source_paper is not None
        and bool((q.source_paper.doi or "").strip() or extract_doi(q.source_paper.url))
    )
    arch_by_col: dict[str, dict[str, int]] = defaultdict(dict)
    for q in idx.questions:
        col = q.source_collection
        arch = q.archetype.value
        arch_by_col[col][arch] = arch_by_col[col].get(arch, 0) + 1

    return {
        "ok": True,
        "dataset_path": str(idx.path),
        **base,
        "with_doi": with_doi,
        "domain_by_collection": _collection_domain_matrix(idx.questions),
        "archetypes_by_collection": dict(arch_by_col),
        "available_presets": PRESET_DESCRIPTIONS,
        "available_strategies": list(SAMPLING_STRATEGIES),
        "available_archetypes": [a.value for a in QuestionArchetype],
        "valid_search_fields": [*VALID_SEARCH_FIELDS, "all"],
        "timing": _timing_block(t0, cache_hit=cache_hit, load_duration_s=idx.load_duration_s),
    }


def list_benchmark_domains(
    *,
    collections: Sequence[str] | str | None = None,
    archetypes: Sequence[str] | str | None = None,
    dataset_path: str | Path | None = None,
    store: DatasetStore = DEFAULT_STORE,
) -> dict[str, Any]:
    """List EO domains with per-collection counts, totals, and dataset shares."""
    t0 = time.perf_counter()
    idx, cache_hit = store.get(dataset_path)
    filtered = filter_questions(
        idx.questions,
        collections=_coerce_str_list(collections),
        archetypes=_coerce_str_list(archetypes),
    )
    total = len(filtered)
    all_cols = sorted({q.source_collection for q in filtered})
    grid: dict[str, Counter[str]] = defaultdict(Counter)
    for q in filtered:
        grid[q.domain][q.source_collection] += 1

    rows = []
    for dom, counts in sorted(grid.items(), key=lambda x: (-sum(x[1].values()), x[0])):
        dom_total = sum(counts.values())
        rows.append(
            {
                "domain": dom,
                "total": dom_total,
                "share_pct": round(100.0 * dom_total / total, 2) if total else 0.0,
                "by_collection": {c: counts.get(c, 0) for c in all_cols},
            }
        )
    return {
        "ok": True,
        "dataset_path": str(idx.path),
        "total_questions": total,
        "domain_count": len(rows),
        "collections": all_cols,
        "domains": rows,
        "timing": _timing_block(t0, cache_hit=cache_hit, load_duration_s=idx.load_duration_s),
    }


def count_benchmark_questions(
    *,
    domains: Sequence[str] | str | None = None,
    exclude_domains: Sequence[str] | str | None = None,
    collections: Sequence[str] | str | None = None,
    archetypes: Sequence[str] | str | None = None,
    exclude_archetypes: Sequence[str] | str | None = None,
    year_min: int | None = None,
    year_max: int | None = None,
    has_reference_answer: bool | None = None,
    has_doi: bool | None = None,
    query: str | None = None,
    regex: str | None = None,
    search_fields: Sequence[str] | str | None = None,
    exclude_ids: Sequence[str] | str | None = None,
    dataset_path: str | Path | None = None,
    store: DatasetStore = DEFAULT_STORE,
) -> dict[str, Any]:
    """Dry-run filter query returning exact matching counts and breakdowns with no text payload."""
    t0 = time.perf_counter()
    idx, cache_hit = store.get(dataset_path)
    matched = filter_questions(
        idx.questions,
        exclude_ids=_coerce_str_list(exclude_ids),
        domains=_coerce_str_list(domains),
        exclude_domains=_coerce_str_list(exclude_domains),
        collections=_coerce_str_list(collections),
        archetypes=_coerce_str_list(archetypes),
        exclude_archetypes=_coerce_str_list(exclude_archetypes),
        year_min=year_min,
        year_max=year_max,
        has_reference_answer=has_reference_answer,
        has_doi=has_doi,
        query=query,
        regex=regex,
        search_fields=_coerce_str_list(search_fields),
    )
    years = [
        q.source_paper.year
        for q in matched
        if q.source_paper and q.source_paper.year is not None
    ]
    return {
        "ok": True,
        "dataset_path": str(idx.path),
        "matching_questions": len(matched),
        "total_dataset_questions": len(idx.questions),
        "by_collection": dict(Counter(q.source_collection for q in matched)),
        "by_domain": dict(Counter(q.domain for q in matched).most_common()),
        "domain_by_collection": _collection_domain_matrix(matched),
        "by_archetype": dict(Counter(q.archetype.value for q in matched)),
        "year_range": [min(years), max(years)] if years else None,
        "timing": _timing_block(t0, cache_hit=cache_hit, load_duration_s=idx.load_duration_s),
    }


def sample_benchmark_questions(
    *,
    preset: str = "custom",
    n: int | None = None,
    seed: int = 42,
    strategy: str = "stratified",
    domains: Sequence[str] | str | None = None,
    exclude_domains: Sequence[str] | str | None = None,
    collections: Sequence[str] | str | None = None,
    archetypes: Sequence[str] | str | None = None,
    exclude_archetypes: Sequence[str] | str | None = None,
    ids: Sequence[str] | str | None = None,
    exclude_ids: Sequence[str] | str | None = None,
    year_min: int | None = None,
    year_max: int | None = None,
    has_reference_answer: bool | None = None,
    has_doi: bool | None = None,
    query: str | None = None,
    regex: str | None = None,
    search_fields: Sequence[str] | str | None = None,
    per_collection: Mapping[str, int] | str | None = None,
    per_domain: Mapping[str, int] | str | None = None,
    per_archetype: Mapping[str, int] | str | None = None,
    k_per_domain: int | None = None,
    k_per_collection: int | None = None,
    k_per_archetype: int | None = None,
    generation_prompt: str = "",
    include_questions: bool = True,
    include_answers: bool = True,
    max_inline_questions: int = 200,
    output_path: str | Path | None = None,
    dataset_path: str | Path | None = None,
    store: DatasetStore = DEFAULT_STORE,
) -> dict[str, Any]:
    """Deterministically sample a frozen ``SplitManifest`` using presets, strategies, or quotas."""
    t0 = time.perf_counter()
    idx, cache_hit = store.get(dataset_path)
    split = create_stratified_split(
        idx.questions,
        preset=preset,
        n=n,
        seed=seed,
        domains=_coerce_str_list(domains),
        exclude_domains=_coerce_str_list(exclude_domains),
        collections=_coerce_str_list(collections),
        archetypes=_coerce_str_list(archetypes),
        exclude_archetypes=_coerce_str_list(exclude_archetypes),
        ids=_coerce_str_list(ids),
        exclude_ids=_coerce_str_list(exclude_ids),
        year_min=year_min,
        year_max=year_max,
        has_reference_answer=has_reference_answer,
        has_doi=has_doi,
        query=query,
        regex=regex,
        search_fields=_coerce_str_list(search_fields),
        strategy=strategy,
        per_collection=_coerce_int_mapping(per_collection),
        per_domain=_coerce_int_mapping(per_domain),
        per_archetype=_coerce_int_mapping(per_archetype),
        k_per_domain=k_per_domain,
        k_per_collection=k_per_collection,
        k_per_archetype=k_per_archetype,
        generation_prompt=generation_prompt,
        source_path=str(idx.path),
    )

    elapsed_s = round(time.perf_counter() - t0, 4)
    split = split.model_copy(update={"sampling_duration_s": elapsed_s})

    written_path: str | None = None
    if output_path is not None and str(output_path).strip():
        target = Path(str(output_path).strip())
        _atomic_write_json(target, split.model_dump(mode="json"))
        written_path = str(target)

    q_ids = [q.id for q in split.questions]
    years = [
        q.source_paper.year
        for q in split.questions
        if q.source_paper and q.source_paper.year is not None
    ]
    manifest_dict = split.model_dump(mode="json")
    truncated = False

    if not include_questions:
        manifest_dict["questions"] = []
    else:
        limit = max(0, int(max_inline_questions))
        if len(split.questions) > limit:
            truncated = True
            inline_qs = split.questions[:limit]
        else:
            inline_qs = split.questions
        if not include_answers:
            manifest_dict["questions"] = [
                _serialize_question(q, include_answer=False) for q in inline_qs
            ]
        elif truncated:
            manifest_dict["questions"] = [q.model_dump(mode="json") for q in inline_qs]

    result: dict[str, Any] = {
        "ok": True,
        "dataset_path": str(idx.path),
        "split_id": split.split_id,
        "preset": split.preset,
        "strategy": strategy.strip().lower(),
        "seed": split.seed,
        "total_questions": split.total_questions,
        "question_ids": q_ids,
        "collection_counts": split.collection_counts,
        "domain_counts": split.domain_counts,
        "domain_by_collection": _collection_domain_matrix(split.questions),
        "archetype_counts": dict(Counter(q.archetype.value for q in split.questions)),
        "year_range": [min(years), max(years)] if years else None,
        "token_estimates": estimate_eve_tokens_breakdown(split.total_questions),
        "output_path": written_path,
        "truncated": truncated,
        "inline_questions_count": len(manifest_dict["questions"]),
        "split_manifest": manifest_dict,
        "timing": _timing_block(t0, cache_hit=cache_hit, load_duration_s=idx.load_duration_s),
    }
    if truncated:
        result["truncation_note"] = (
            f"Returned first {max_inline_questions} of {split.total_questions} questions inline "
            "to protect context size. Use question_ids with get_questions() in batches, "
            "raise max_inline_questions, or pass output_path when /workspace is mounted."
        )
    return result


def get_benchmark_question(
    question_id: str,
    *,
    include_answer: bool = True,
    include_numeric_claims: bool = False,
    dataset_path: str | Path | None = None,
    store: DatasetStore = DEFAULT_STORE,
) -> dict[str, Any]:
    """Retrieve a single benchmark question in O(1) time by exact ``question_id``."""
    t0 = time.perf_counter()
    idx, cache_hit = store.get(dataset_path)
    qid = question_id.strip()
    q = idx.by_id.get(qid)
    if q is None:
        return {
            "ok": False,
            "found": False,
            "question_id": qid,
            "error": f"Question ID '{qid}' not found in '{idx.path}'.",
            "timing": _timing_block(t0, cache_hit=cache_hit, load_duration_s=idx.load_duration_s),
        }
    return {
        "ok": True,
        "found": True,
        "dataset_path": str(idx.path),
        "question": _serialize_question(
            q,
            include_answer=include_answer,
            include_numeric_claims=include_numeric_claims,
        ),
        "timing": _timing_block(t0, cache_hit=cache_hit, load_duration_s=idx.load_duration_s),
    }


def get_benchmark_questions(
    ids: Sequence[str] | str,
    *,
    include_answers: bool = True,
    include_numeric_claims: bool = False,
    as_split_manifest: bool = False,
    seed: int = 42,
    generation_prompt: str = "",
    output_path: str | Path | None = None,
    dataset_path: str | Path | None = None,
    store: DatasetStore = DEFAULT_STORE,
) -> dict[str, Any]:
    """Batch-retrieve question IDs, reporting missing IDs and an optional SplitManifest."""
    t0 = time.perf_counter()
    idx, cache_hit = store.get(dataset_path)
    requested = _coerce_str_list(ids) or []
    found: list[BenchmarkQuestion] = []
    missing: list[str] = []
    seen: set[str] = set()
    for qid in requested:
        if qid in seen:
            continue
        seen.add(qid)
        q = idx.by_id.get(qid)
        if q is None:
            missing.append(qid)
        else:
            found.append(q)

    payload: dict[str, Any] = {
        "ok": True,
        "dataset_path": str(idx.path),
        "requested_count": len(seen),
        "found_count": len(found),
        "missing_ids": missing,
        "questions": [
            _serialize_question(
                q,
                include_answer=include_answers,
                include_numeric_claims=include_numeric_claims,
            )
            for q in found
        ],
    }
    if as_split_manifest:
        split = create_stratified_split(
            found,
            preset="full",
            seed=seed,
            generation_prompt=generation_prompt,
            source_path=str(idx.path),
        )
        split = split.model_copy(update={"sampling_duration_s": round(time.perf_counter() - t0, 4)})
        if output_path is not None and str(output_path).strip():
            target = Path(str(output_path).strip())
            _atomic_write_json(target, split.model_dump(mode="json"))
            payload["output_path"] = str(target)
        payload["split_id"] = split.split_id
        payload["split_manifest"] = split.model_dump(mode="json")

    payload["timing"] = _timing_block(t0, cache_hit=cache_hit, load_duration_s=idx.load_duration_s)
    return payload


def search_benchmark_dataset(
    *,
    query: str | None = None,
    regex: str | None = None,
    search_fields: Sequence[str] | str | None = None,
    domains: Sequence[str] | str | None = None,
    exclude_domains: Sequence[str] | str | None = None,
    collections: Sequence[str] | str | None = None,
    archetypes: Sequence[str] | str | None = None,
    exclude_archetypes: Sequence[str] | str | None = None,
    year_min: int | None = None,
    year_max: int | None = None,
    doi: str | None = None,
    author: str | None = None,
    title: str | None = None,
    has_doi: bool | None = None,
    has_reference_answer: bool | None = None,
    limit: int = 20,
    offset: int = 0,
    sort_by: str = "relevance",
    include_answers: bool = True,
    snippet_chars: int | None = None,
    dataset_path: str | Path | None = None,
    store: DatasetStore = DEFAULT_STORE,
) -> dict[str, Any]:
    """Search, sort, and paginate benchmark questions across text and structured filters."""
    t0 = time.perf_counter()
    idx, cache_hit = store.get(dataset_path)
    clamped_limit = max(1, min(200, int(limit)))
    clamped_offset = max(0, int(offset))
    page, total_matches = search_benchmark_questions(
        idx.questions,
        query=query,
        regex=regex,
        search_fields=_coerce_str_list(search_fields),
        domains=_coerce_str_list(domains),
        exclude_domains=_coerce_str_list(exclude_domains),
        collections=_coerce_str_list(collections),
        archetypes=_coerce_str_list(archetypes),
        exclude_archetypes=_coerce_str_list(exclude_archetypes),
        year_min=year_min,
        year_max=year_max,
        doi=doi,
        author=author,
        title=title,
        has_doi=has_doi,
        has_reference_answer=has_reference_answer,
        limit=clamped_limit,
        offset=clamped_offset,
        sort_by=sort_by,
    )
    return {
        "ok": True,
        "dataset_path": str(idx.path),
        "total_matches": total_matches,
        "returned": len(page),
        "offset": clamped_offset,
        "limit": clamped_limit,
        "has_more": (clamped_offset + len(page)) < total_matches,
        "sort_by": sort_by,
        "results": [
            _serialize_question(
                q,
                include_answer=include_answers,
                snippet_chars=snippet_chars,
            )
            for q in page
        ],
        "timing": _timing_block(t0, cache_hit=cache_hit, load_duration_s=idx.load_duration_s),
    }


def estimate_benchmark_token_budget(
    *,
    n_questions: int | None = None,
    arms: Sequence[str] | str | None = None,
    domains: Sequence[str] | str | None = None,
    exclude_domains: Sequence[str] | str | None = None,
    collections: Sequence[str] | str | None = None,
    archetypes: Sequence[str] | str | None = None,
    year_min: int | None = None,
    year_max: int | None = None,
    dataset_path: str | Path | None = None,
    store: DatasetStore = DEFAULT_STORE,
) -> dict[str, Any]:
    """Estimate ESA EVE token consumption for a fixed ``n_questions`` or filtered dataset subset."""
    t0 = time.perf_counter()
    cache_hit = False
    load_duration_s = 0.0
    resolved_path: str | None = None

    if n_questions is None:
        idx, cache_hit = store.get(dataset_path)
        resolved_path = str(idx.path)
        load_duration_s = idx.load_duration_s
        matched = filter_questions(
            idx.questions,
            domains=_coerce_str_list(domains),
            exclude_domains=_coerce_str_list(exclude_domains),
            collections=_coerce_str_list(collections),
            archetypes=_coerce_str_list(archetypes),
            year_min=year_min,
            year_max=year_max,
        )
        eff_n = len(matched)
    else:
        eff_n = max(0, int(n_questions))

    breakdown = estimate_eve_tokens_breakdown(eff_n, _coerce_str_list(arms))
    return {
        "ok": True,
        "dataset_path": resolved_path,
        **breakdown,
        "timing": _timing_block(t0, cache_hit=cache_hit, load_duration_s=load_duration_s),
    }
