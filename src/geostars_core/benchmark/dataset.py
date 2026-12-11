"""Dataset loading, custom-question import, and stratified sampling for EOQA benchmarks.

Strictly uses ``final_qa.question`` and ``final_qa.answer`` from ``eoqa_benchmark.json``
(disregarding ``steps`` and ``original_question``) so all tracks and custom user
questions share one uniform schema.
"""

from __future__ import annotations

import csv
import hashlib
import json
import random
import re
from collections import Counter, defaultdict
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml

from geostars_core.benchmark.models import (
    BenchmarkQuestion,
    QuestionArchetype,
    SourcePaper,
    SplitManifest,
)

_DOI_RE = re.compile(r"(10\.\d{4,9}/[^\s\"'<>]+)", re.IGNORECASE)

# Empirical EVE token estimates per question by arm category (verified on live EVE v1.9.1)
_TOKENS_PER_QUESTION: dict[str, int] = {
    "eve_retrieve": 0,
    "eve_llm_instruct": 11_000,
    "eve_llm_fallback": 12_000,
    "eve_llm_jsc_large": 12_000,
    "eve_rag_instruct": 18_000,
    "eve_rag_fallback": 20_000,
    "eve_rag_jsc_large": 20_000,
    "eve_agentic": 26_000,
    "eve_gee_codegen_instruct": 14_000,
    "eve_gee_codegen_rag": 20_000,
    "eve_gee_codegen_jsc_large": 16_000,
}

_NEAR_REALTIME_RE = re.compile(
    r"\b(active|current|ongoing|latest|recent|early warning|alert|2025|2026|real[- ]?time|"
    r"burnt area|effis|gdacs|emergency)\b",
    re.IGNORECASE,
)
_COMPUTABLE_RE = re.compile(
    r"\b(area|extent|volume|ndvi|ndwi|nbr|coherence|elevation|slope|aspect|rainfall|"
    r"precipitation|temperature|lst|displacement|velocity|retreat|biomass|deforestation|"
    r"flood|inundat|burned|burnt|glacier|ice sheet|soil moisture|chlorophyll|turbidity)\b",
    re.IGNORECASE,
)
_CROSS_SENSOR_RE = re.compile(
    r"\b(combin(?:ed|ing)|integrat(?:e|ed|ing)|multi-?sensor|sar.+optical|optical.+sar|"
    r"cryosat.+icesat|sentinel-1.+sentinel-2|altimetry.+dem|insar.+gnss|radar.+laser)\b",
    re.IGNORECASE,
)
_CONCEPTUAL_RE = re.compile(
    r"\b(limitations?|why does|mechanism|trade-?off|compare|advantages?|challenges?|"
    r"confirm the limitations|principles?)\b",
    re.IGNORECASE,
)


def extract_doi(url_or_text: str) -> str:
    """Extract and normalize a bare DOI (lowercase, stripped of trailing punctuation)."""
    if not url_or_text:
        return ""
    match = _DOI_RE.search(url_or_text.strip())
    if not match:
        return ""
    return match.group(1).rstrip(".,;)").lower()


def classify_question_archetype(question: str, domain: str = "") -> QuestionArchetype:
    """Heuristically tag an EO question into a categorical ``QuestionArchetype``."""
    q = question.strip()
    dom = domain.strip().lower()
    if _CROSS_SENSOR_RE.search(q):
        return QuestionArchetype.CROSS_SENSOR_SYNTHESIS
    if _NEAR_REALTIME_RE.search(q) and dom in {"wildfires", "water", "earthquakes", "volcanology"}:
        return QuestionArchetype.NEAR_REALTIME_MONITORING
    if _COMPUTABLE_RE.search(q):
        if _CONCEPTUAL_RE.search(q) and not re.search(r"\b(19|20)\d{2}\b", q):
            return QuestionArchetype.CONCEPTUAL_METHODOLOGY
        return QuestionArchetype.EO_COMPUTABLE
    if _CONCEPTUAL_RE.search(q):
        return QuestionArchetype.CONCEPTUAL_METHODOLOGY
    return QuestionArchetype.LITERATURE_LOOKUP


def load_eoqa_dataset(path: str | Path) -> list[BenchmarkQuestion]:
    """Load ``eoqa_benchmark.json`` strictly using ``final_qa`` (disregarding ``steps``)."""
    file_path = Path(path)
    raw = json.loads(file_path.read_text(encoding="utf-8"))
    if isinstance(raw, dict):
        items = raw.get("questions") or raw.get("data") or raw.get("items") or []
    elif isinstance(raw, list):
        items = raw
    else:
        raise ValueError(f"Unsupported dataset JSON structure in '{file_path}'.")

    questions: list[BenchmarkQuestion] = []
    for idx, entry in enumerate(items, start=1):
        if not isinstance(entry, dict):
            continue
        qid = str(entry.get("id") or f"q{idx:04d}").strip()
        final_qa = entry.get("final_qa")
        if isinstance(final_qa, dict) and final_qa.get("question"):
            q_text = str(final_qa["question"]).strip()
            ref_raw = final_qa.get("answer")
            ref_answer = (
                str(ref_raw).strip() if ref_raw is not None and str(ref_raw).strip() else None
            )
        elif entry.get("question"):
            q_text = str(entry["question"]).strip()
            ref_raw = entry.get("reference_answer") or entry.get("answer")
            ref_answer = (
                str(ref_raw).strip() if ref_raw is not None and str(ref_raw).strip() else None
            )
        else:
            continue

        domain = str(entry.get("domain") or "general").strip().lower()
        source_collection = str(entry.get("source_collection") or "custom").strip()
        raw_paper = entry.get("source_paper")
        paper: SourcePaper | None = None
        if isinstance(raw_paper, dict):
            url = str(raw_paper.get("url") or "").strip()
            doi = str(raw_paper.get("doi") or "").strip().lower() or extract_doi(url)
            yr_val = raw_paper.get("year")
            year = int(yr_val) if isinstance(yr_val, (int, float)) else None
            paper = SourcePaper(
                title=str(raw_paper.get("title") or "").strip(),
                authors=str(raw_paper.get("authors") or "").strip(),
                year=year,
                url=url,
                doi=doi,
            )

        raw_arch = entry.get("archetype")
        if isinstance(raw_arch, str) and raw_arch in {a.value for a in QuestionArchetype}:
            archetype = QuestionArchetype(raw_arch)
        else:
            archetype = classify_question_archetype(q_text, domain)

        in_eve_index = entry.get("in_eve_index")
        if not isinstance(in_eve_index, bool):
            in_eve_index = None

        questions.append(
            BenchmarkQuestion(
                id=qid,
                question=q_text,
                reference_answer=ref_answer,
                source_paper=paper,
                domain=domain,
                source_collection=source_collection,
                archetype=archetype,
                in_eve_index=in_eve_index,
                metadata={
                    k: v
                    for k, v in entry.items()
                    if k
                    not in {
                        "id",
                        "question",
                        "reference_answer",
                        "answer",
                        "final_qa",
                        "steps",
                        "original_question",
                        "source_paper",
                        "domain",
                        "source_collection",
                        "archetype",
                        "in_eve_index",
                    }
                },
            )
        )
    return questions


def load_custom_questions(
    *,
    input_path: str | Path | None = None,
    inline_questions: Sequence[str] | None = None,
    domain: str = "custom",
) -> list[BenchmarkQuestion]:
    """Load user-supplied EO questions from JSON, YAML, CSV, or inline strings.

    Supports both labeled questions (with ``reference_answer``) and open-ended
    reference-free questions (``reference_answer=None``).
    """
    loaded: list[BenchmarkQuestion] = []
    if input_path is not None:
        path = Path(input_path)
        suffix = path.suffix.lower()
        if suffix == ".json":
            loaded.extend(load_eoqa_dataset(path))
        elif suffix in {".yaml", ".yml"}:
            raw_yaml = yaml.safe_load(path.read_text(encoding="utf-8"))
            items = raw_yaml.get("questions", []) if isinstance(raw_yaml, dict) else raw_yaml
            if not isinstance(items, list):
                raise ValueError(f"YAML custom questions file '{path}' must be a list or mapping.")
            loaded.extend(_parse_generic_records(items, default_domain=domain))
        elif suffix == ".csv":
            with path.open("r", encoding="utf-8", newline="") as handle:
                reader = csv.DictReader(handle)
                loaded.extend(_parse_generic_records(list(reader), default_domain=domain))
        else:
            # Plain text: one question per non-empty line
            lines = [
                ln.strip() for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()
            ]
            loaded.extend(
                _parse_generic_records([{"question": ln} for ln in lines], default_domain=domain)
            )

    if inline_questions:
        start_idx = len(loaded) + 1
        for offset, q_text in enumerate(inline_questions):
            cleaned = q_text.strip()
            if not cleaned:
                continue
            qid = f"custom_{start_idx + offset:03d}"
            loaded.append(
                BenchmarkQuestion(
                    id=qid,
                    question=cleaned,
                    reference_answer=None,
                    domain=domain.strip().lower() or "custom",
                    source_collection="user_custom",
                    archetype=classify_question_archetype(cleaned, domain),
                )
            )
    return loaded


def _parse_generic_records(
    records: Sequence[Any],
    *,
    default_domain: str = "custom",
) -> list[BenchmarkQuestion]:
    out: list[BenchmarkQuestion] = []
    for idx, rec in enumerate(records, start=1):
        if isinstance(rec, str):
            rec = {"question": rec}
        if not isinstance(rec, dict):
            continue
        q_text = str(rec.get("question") or "").strip()
        if not q_text:
            continue
        qid = str(rec.get("id") or f"custom_{idx:03d}").strip()
        ref_raw = rec.get("reference_answer") or rec.get("expected_answer") or rec.get("answer")
        ref_ans = str(ref_raw).strip() if ref_raw is not None and str(ref_raw).strip() else None
        dom = str(rec.get("domain") or default_domain).strip().lower() or "custom"
        src_title = str(rec.get("source_title") or "").strip()
        src_url = str(rec.get("source_url") or "").strip()
        src_doi = str(rec.get("source_doi") or "").strip().lower() or extract_doi(src_url)
        src_yr_str = str(rec.get("source_year") or "").strip()
        src_yr = int(src_yr_str) if src_yr_str.isdigit() else None
        paper = (
            SourcePaper(title=src_title, url=src_url, doi=src_doi, year=src_yr)
            if any([src_title, src_url, src_doi, src_yr])
            else None
        )
        out.append(
            BenchmarkQuestion(
                id=qid,
                question=q_text,
                reference_answer=ref_ans,
                source_paper=paper,
                domain=dom,
                source_collection=str(rec.get("source_collection") or "user_custom").strip(),
                archetype=classify_question_archetype(q_text, dom),
            )
        )
    return out


def inspect_dataset(questions: Sequence[BenchmarkQuestion]) -> dict[str, Any]:
    """Return summary distributions across collections, domains, years, and archetypes."""
    collections = Counter(q.source_collection for q in questions)
    domains = Counter(q.domain for q in questions)
    archetypes = Counter(q.archetype.value for q in questions)
    years: Counter[int] = Counter()
    with_ref = 0
    in_index_counts = Counter(
        "unknown" if q.in_eve_index is None else ("in_index" if q.in_eve_index else "out_of_index")
        for q in questions
    )
    by_collection_domain: dict[str, dict[str, int]] = defaultdict(dict)
    for q in questions:
        if q.reference_answer:
            with_ref += 1
        if q.source_paper and q.source_paper.year is not None:
            years[q.source_paper.year] += 1
        by_collection_domain[q.source_collection][q.domain] = (
            by_collection_domain[q.source_collection].get(q.domain, 0) + 1
        )
    return {
        "total_questions": len(questions),
        "with_reference_answer": with_ref,
        "without_reference_answer": len(questions) - with_ref,
        "source_collections": dict(collections),
        "domains": dict(domains.most_common()),
        "by_collection_domain": dict(by_collection_domain),
        "archetypes": dict(archetypes),
        "index_presence": dict(in_index_counts),
        "year_range": [min(years), max(years)] if years else None,
        "years": dict(sorted(years.items())),
    }


def estimate_eve_tokens(n_questions: int, arm_ids: Sequence[str] | None = None) -> int:
    """Estimate total EVE token consumption across ``n_questions`` and selected arms."""
    if not arm_ids:
        return n_questions * _TOKENS_PER_QUESTION["eve_rag_instruct"]
    total = 0
    for arm in arm_ids:
        total += n_questions * _TOKENS_PER_QUESTION.get(arm, 18_000)
    return total


def create_stratified_split(
    questions: Sequence[BenchmarkQuestion],
    *,
    preset: str = "smoke",
    n: int | None = None,
    seed: int = 42,
    domains: Sequence[str] | None = None,
    collections: Sequence[str] | None = None,
    ids: Sequence[str] | None = None,
    year_min: int | None = None,
    year_max: int | None = None,
    source_path: str = "",
) -> SplitManifest:
    """Create a deterministic, frozen stratified benchmark split.

    Presets:
    - ``smoke``: 20 balanced items (10 ``eve_jan2026`` across its 3 domains + 10 ``websearch`` OOD)
    - ``standard``: 160 items (60 stratified ``eve_jan2026`` + all 100 ``websearch`` OOD)
    - ``full``: all filtered items
    - ``custom``: exact ``n`` stratified across ``(source_collection, domain)``
    """
    filtered = list(questions)
    if ids:
        wanted = {i.strip() for i in ids if i.strip()}
        filtered = [q for q in filtered if q.id in wanted]
    if domains:
        wanted_doms = {d.strip().lower() for d in domains if d.strip()}
        filtered = [q for q in filtered if q.domain.lower() in wanted_doms]
    if collections:
        wanted_cols = {c.strip() for c in collections if c.strip()}
        filtered = [q for q in filtered if q.source_collection in wanted_cols]
    if year_min is not None:
        filtered = [
            q
            for q in filtered
            if q.source_paper is not None and (q.source_paper.year or 0) >= year_min
        ]
    if year_max is not None:
        filtered = [
            q
            for q in filtered
            if q.source_paper is not None and (q.source_paper.year or 9999) <= year_max
        ]

    rng = random.Random(seed)
    preset_clean = preset.strip().lower()
    selected: list[BenchmarkQuestion]

    if ids or preset_clean == "full":
        selected = filtered
    elif preset_clean == "smoke" and n is None:
        selected = _balanced_two_collection_sample(filtered, n_eve=10, n_web=10, rng=rng)
    elif preset_clean == "standard" and n is None:
        selected = _balanced_two_collection_sample(filtered, n_eve=60, n_web=100, rng=rng)
    else:
        target_n = n if n is not None else min(20, len(filtered))
        selected = _stratified_sample_by_key(
            filtered,
            target_n=target_n,
            rng=rng,
        )

    # Stable deterministic ordering by question ID
    selected = sorted(selected, key=lambda q: q.id)
    id_digest = hashlib.sha256(",".join(q.id for q in selected).encode("utf-8")).hexdigest()[:10]
    split_id = f"{preset_clean}_n{len(selected)}_s{seed}_{id_digest}"
    domain_counts = dict(Counter(q.domain for q in selected))
    collection_counts = dict(Counter(q.source_collection for q in selected))

    return SplitManifest(
        split_id=split_id,
        created_at=datetime.now(UTC).isoformat(),
        source_path=source_path,
        seed=seed,
        preset=preset_clean,
        total_questions=len(selected),
        domain_counts=domain_counts,
        collection_counts=collection_counts,
        estimated_eve_tokens_per_arm=estimate_eve_tokens(len(selected), ["eve_rag_instruct"]),
        questions=selected,
    )


def _balanced_two_collection_sample(
    questions: Sequence[BenchmarkQuestion],
    *,
    n_eve: int,
    n_web: int,
    rng: random.Random,
) -> list[BenchmarkQuestion]:
    eve_items = [q for q in questions if q.source_collection == "eve_jan2026"]
    web_items = [q for q in questions if q.source_collection == "websearch"]
    other_items = [q for q in questions if q.source_collection not in {"eve_jan2026", "websearch"}]
    if not eve_items and not web_items:
        return _stratified_sample_by_key(questions, target_n=n_eve + n_web, rng=rng)
    picked: list[BenchmarkQuestion] = []
    if eve_items:
        picked.extend(
            _stratified_sample_by_key(eve_items, target_n=min(n_eve, len(eve_items)), rng=rng)
        )
    if web_items:
        picked.extend(
            _stratified_sample_by_key(web_items, target_n=min(n_web, len(web_items)), rng=rng)
        )
    if other_items and len(picked) < n_eve + n_web:
        rem = (n_eve + n_web) - len(picked)
        picked.extend(
            _stratified_sample_by_key(other_items, target_n=min(rem, len(other_items)), rng=rng)
        )
    return picked


def _stratified_sample_by_key(
    questions: Sequence[BenchmarkQuestion],
    *,
    target_n: int,
    rng: random.Random,
) -> list[BenchmarkQuestion]:
    if target_n <= 0:
        return []
    if target_n >= len(questions):
        return list(questions)

    buckets: dict[tuple[str, str], list[BenchmarkQuestion]] = defaultdict(list)
    for q in questions:
        buckets[(q.source_collection, q.domain)].append(q)
    for key in sorted(buckets):
        buckets[key].sort(key=lambda q: q.id)
        rng.shuffle(buckets[key])

    # Round-robin across sorted strata so every domain gets balanced representation
    keys = sorted(buckets)
    selected: list[BenchmarkQuestion] = []
    while len(selected) < target_n:
        progressed = False
        for key in keys:
            if len(selected) >= target_n:
                break
            if buckets[key]:
                selected.append(buckets[key].pop())
                progressed = True
        if not progressed:
            break
    return selected
