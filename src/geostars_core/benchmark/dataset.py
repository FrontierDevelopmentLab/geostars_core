"""Dataset loading, custom-question import, and stratified sampling for EOQA benchmarks.

Loads flat ``question`` / ``answer`` records from ``eoqa_benchmark.json`` and custom
user inputs into one uniform ``BenchmarkQuestion`` schema.
"""

from __future__ import annotations

import csv
import hashlib
import json
import random
import re
import time
from collections import Counter, defaultdict
from collections.abc import Callable, Mapping, Sequence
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

SAMPLING_STRATEGIES: tuple[str, ...] = (
    "stratified",
    "uniform",
    "proportional",
    "balanced_by_domain",
    "balanced_by_collection",
    "balanced_by_archetype",
    "quota",
    "per_stratum",
)

VALID_SEARCH_FIELDS: tuple[str, ...] = ("question", "answer", "title", "authors", "doi")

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
    """Load ``eoqa_benchmark.json`` flat ``question`` / ``answer`` entries."""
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
        q_raw = entry.get("question")
        if not q_raw or not str(q_raw).strip():
            continue
        q_text = str(q_raw).strip()
        ref_raw = entry.get("reference_answer") or entry.get("answer")
        ref_answer = (
            str(ref_raw).strip() if ref_raw is not None and str(ref_raw).strip() else None
        )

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


def estimate_eve_tokens_breakdown(
    n_questions: int,
    arm_ids: Sequence[str] | None = None,
) -> dict[str, Any]:
    """Return total and per-arm EVE token estimates for ``n_questions``."""
    arms = list(arm_ids) if arm_ids else list(_TOKENS_PER_QUESTION)
    per_arm = {arm: n_questions * _TOKENS_PER_QUESTION.get(arm, 18_000) for arm in arms}
    return {
        "n_questions": n_questions,
        "per_arm": per_arm,
        "total_tokens": sum(per_arm.values()),
    }


def _resolve_search_fields(search_fields: Sequence[str] | None) -> tuple[str, ...]:
    if not search_fields:
        return ("question", "title")
    resolved: list[str] = []
    for raw in search_fields:
        f = raw.strip().lower()
        if f == "all":
            return VALID_SEARCH_FIELDS
        if f in VALID_SEARCH_FIELDS and f not in resolved:
            resolved.append(f)
    if not resolved:
        raise ValueError(
            f"No valid search_fields in {list(search_fields)!r}. "
            f"Valid fields: {', '.join(VALID_SEARCH_FIELDS)}, or 'all'."
        )
    return tuple(resolved)


def _question_field_text(q: BenchmarkQuestion, field: str) -> str:
    if field == "question":
        return q.question
    if field == "answer":
        return q.reference_answer or ""
    if field == "title":
        return q.source_paper.title if q.source_paper else ""
    if field == "authors":
        return q.source_paper.authors if q.source_paper else ""
    if field == "doi":
        if not q.source_paper:
            return ""
        return q.source_paper.doi or extract_doi(q.source_paper.url)
    return ""


def _question_has_doi(q: BenchmarkQuestion) -> bool:
    if q.source_paper is None:
        return False
    return bool((q.source_paper.doi or "").strip() or extract_doi(q.source_paper.url))


def filter_questions(
    questions: Sequence[BenchmarkQuestion],
    *,
    ids: Sequence[str] | None = None,
    exclude_ids: Sequence[str] | None = None,
    domains: Sequence[str] | None = None,
    exclude_domains: Sequence[str] | None = None,
    collections: Sequence[str] | None = None,
    archetypes: Sequence[str | QuestionArchetype] | None = None,
    exclude_archetypes: Sequence[str | QuestionArchetype] | None = None,
    year_min: int | None = None,
    year_max: int | None = None,
    has_reference_answer: bool | None = None,
    has_doi: bool | None = None,
    doi: str | None = None,
    author: str | None = None,
    title: str | None = None,
    query: str | None = None,
    regex: str | None = None,
    search_fields: Sequence[str] | None = None,
) -> list[BenchmarkQuestion]:
    """Filter ``BenchmarkQuestion`` records by composable structured and text criteria."""
    filtered = list(questions)

    if ids:
        wanted_ids = {i.strip() for i in ids if i.strip()}
        filtered = [q for q in filtered if q.id in wanted_ids]
    if exclude_ids:
        excluded_ids = {i.strip() for i in exclude_ids if i.strip()}
        filtered = [q for q in filtered if q.id not in excluded_ids]
    if domains:
        wanted_doms = {d.strip().lower() for d in domains if d.strip()}
        filtered = [q for q in filtered if q.domain.lower() in wanted_doms]
    if exclude_domains:
        excluded_doms = {d.strip().lower() for d in exclude_domains if d.strip()}
        filtered = [q for q in filtered if q.domain.lower() not in excluded_doms]
    if collections:
        wanted_cols = {c.strip() for c in collections if c.strip()}
        filtered = [q for q in filtered if q.source_collection in wanted_cols]
    if archetypes:
        wanted_arch = {
            (a.value if isinstance(a, QuestionArchetype) else str(a).strip().lower())
            for a in archetypes
            if str(a).strip()
        }
        filtered = [q for q in filtered if q.archetype.value.lower() in wanted_arch]
    if exclude_archetypes:
        excluded_arch = {
            (a.value if isinstance(a, QuestionArchetype) else str(a).strip().lower())
            for a in exclude_archetypes
            if str(a).strip()
        }
        filtered = [q for q in filtered if q.archetype.value.lower() not in excluded_arch]
    if year_min is not None:
        filtered = [
            q
            for q in filtered
            if q.source_paper is not None
            and q.source_paper.year is not None
            and q.source_paper.year >= year_min
        ]
    if year_max is not None:
        filtered = [
            q
            for q in filtered
            if q.source_paper is not None
            and q.source_paper.year is not None
            and q.source_paper.year <= year_max
        ]
    if has_reference_answer is not None:
        filtered = [q for q in filtered if bool(q.reference_answer) is has_reference_answer]
    if has_doi is not None:
        filtered = [q for q in filtered if _question_has_doi(q) is has_doi]
    if doi and doi.strip():
        needle_doi = (extract_doi(doi) or doi.strip()).lower()
        filtered = [q for q in filtered if needle_doi in _question_field_text(q, "doi").lower()]
    if author and author.strip():
        needle_author = author.strip().lower()
        filtered = [
            q for q in filtered if needle_author in _question_field_text(q, "authors").lower()
        ]
    if title and title.strip():
        needle_title = title.strip().lower()
        filtered = [q for q in filtered if needle_title in _question_field_text(q, "title").lower()]

    if (query and query.strip()) or (regex and regex.strip()):
        fields = _resolve_search_fields(search_fields)
        compiled: re.Pattern[str] | None = None
        if regex and regex.strip():
            try:
                compiled = re.compile(regex, re.IGNORECASE)
            except re.error as exc:
                raise ValueError(f"Invalid regex pattern {regex!r}: {exc}") from exc
        tokens = [t.lower() for t in re.findall(r"\S+", query.strip())] if query else []

        matched: list[BenchmarkQuestion] = []
        for q in filtered:
            blob = "\n".join(_question_field_text(q, f) for f in fields)
            blob_lower = blob.lower()
            if tokens and not all(tok in blob_lower for tok in tokens):
                continue
            if compiled is not None and compiled.search(blob) is None:
                continue
            matched.append(q)
        filtered = matched

    return filtered


def search_benchmark_questions(
    questions: Sequence[BenchmarkQuestion],
    *,
    query: str | None = None,
    regex: str | None = None,
    search_fields: Sequence[str] | None = None,
    domains: Sequence[str] | None = None,
    exclude_domains: Sequence[str] | None = None,
    collections: Sequence[str] | None = None,
    archetypes: Sequence[str | QuestionArchetype] | None = None,
    exclude_archetypes: Sequence[str | QuestionArchetype] | None = None,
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
) -> tuple[list[BenchmarkQuestion], int]:
    """Search and paginate benchmark questions with relevance or metadata sorting."""
    matched = filter_questions(
        questions,
        domains=domains,
        exclude_domains=exclude_domains,
        collections=collections,
        archetypes=archetypes,
        exclude_archetypes=exclude_archetypes,
        year_min=year_min,
        year_max=year_max,
        has_reference_answer=has_reference_answer,
        has_doi=has_doi,
        doi=doi,
        author=author,
        title=title,
        query=query,
        regex=regex,
        search_fields=search_fields,
    )
    sort_clean = sort_by.strip().lower()
    if sort_clean not in {"relevance", "id", "year_desc", "year_asc"}:
        raise ValueError(
            f"Unsupported sort_by={sort_by!r}. Expected 'relevance', 'id', 'year_desc', 'year_asc'."
        )

    if sort_clean == "id":
        ordered = sorted(matched, key=lambda q: q.id)
    elif sort_clean == "year_desc":
        ordered = sorted(
            matched,
            key=lambda q: (
                -(q.source_paper.year if q.source_paper and q.source_paper.year else -1),
                q.id,
            ),
        )
    elif sort_clean == "year_asc":
        ordered = sorted(
            matched,
            key=lambda q: (
                q.source_paper.year if q.source_paper and q.source_paper.year else 9999,
                q.id,
            ),
        )
    else:
        phrase = (query or "").strip().lower()
        tokens = [t for t in re.findall(r"\S+", phrase) if t]
        if phrase or tokens:

            def _score(q: BenchmarkQuestion) -> tuple[float, str]:
                q_low = q.question.lower()
                t_low = (q.source_paper.title.lower() if q.source_paper else "")
                a_low = (q.reference_answer or "").lower()
                pts = 0.0
                if phrase and phrase in q_low:
                    pts += 10.0
                if phrase and phrase in t_low:
                    pts += 6.0
                if phrase and phrase in a_low:
                    pts += 3.0
                for tok in tokens:
                    if tok in q_low:
                        pts += 2.0
                    if tok in t_low:
                        pts += 1.5
                    if tok in a_low:
                        pts += 0.5
                return (-pts, q.id)

            ordered = sorted(matched, key=_score)
        else:
            ordered = sorted(matched, key=lambda q: q.id)

    start = max(0, offset)
    end = start + max(0, limit)
    return (ordered[start:end], len(ordered))


def create_stratified_split(
    questions: Sequence[BenchmarkQuestion],
    *,
    preset: str = "smoke",
    n: int | None = None,
    seed: int = 42,
    domains: Sequence[str] | None = None,
    exclude_domains: Sequence[str] | None = None,
    collections: Sequence[str] | None = None,
    archetypes: Sequence[str | QuestionArchetype] | None = None,
    exclude_archetypes: Sequence[str | QuestionArchetype] | None = None,
    ids: Sequence[str] | None = None,
    exclude_ids: Sequence[str] | None = None,
    year_min: int | None = None,
    year_max: int | None = None,
    has_reference_answer: bool | None = None,
    has_doi: bool | None = None,
    query: str | None = None,
    regex: str | None = None,
    search_fields: Sequence[str] | None = None,
    strategy: str = "stratified",
    per_collection: Mapping[str, int] | None = None,
    per_domain: Mapping[str, int] | None = None,
    per_archetype: Mapping[str, int] | None = None,
    k_per_domain: int | None = None,
    k_per_collection: int | None = None,
    k_per_archetype: int | None = None,
    generation_prompt: str = "",
    source_path: str = "",
) -> SplitManifest:
    """Create a deterministic, frozen stratified or quota-sampled benchmark split.

    Presets (when ``strategy="stratified"`` and no explicit quota/``n`` is given):
    - ``smoke``: 20 balanced items (10 ``eve_jan2026`` across its 3 domains + 10 ``websearch`` OOD)
    - ``standard``: 160 items (60 stratified ``eve_jan2026`` + 100 stratified ``websearch`` OOD)
    - ``full``: all filtered items
    - ``custom``: exact ``n`` sampled according to ``strategy``
    """
    t0 = time.perf_counter()
    strategy_clean = strategy.strip().lower()
    if strategy_clean not in SAMPLING_STRATEGIES:
        raise ValueError(
            f"Unsupported sampling strategy {strategy!r}. "
            f"Valid strategies: {', '.join(SAMPLING_STRATEGIES)}."
        )

    filtered = filter_questions(
        questions,
        ids=ids,
        exclude_ids=exclude_ids,
        domains=domains,
        exclude_domains=exclude_domains,
        collections=collections,
        archetypes=archetypes,
        exclude_archetypes=exclude_archetypes,
        year_min=year_min,
        year_max=year_max,
        has_reference_answer=has_reference_answer,
        has_doi=has_doi,
        query=query,
        regex=regex,
        search_fields=search_fields,
    )

    rng = random.Random(seed)
    preset_clean = preset.strip().lower()

    quota_axes = [
        name
        for name, mapping in (
            ("per_collection", per_collection),
            ("per_domain", per_domain),
            ("per_archetype", per_archetype),
        )
        if mapping
    ]
    if len(quota_axes) > 1:
        raise ValueError(
            f"Specify at most one explicit quota mapping at a time; got {', '.join(quota_axes)}."
        )

    per_stratum_axes = [
        name
        for name, val in (
            ("k_per_domain", k_per_domain),
            ("k_per_collection", k_per_collection),
            ("k_per_archetype", k_per_archetype),
        )
        if val is not None
    ]
    if len(per_stratum_axes) > 1:
        raise ValueError(
            "Specify at most one k_per_* parameter at a time; "
            f"got {', '.join(per_stratum_axes)}."
        )

    selected: list[BenchmarkQuestion]
    if quota_axes:
        if per_collection:
            selected = _quota_sample(
                filtered,
                quotas={k.strip(): v for k, v in per_collection.items()},
                key_fn=lambda q: q.source_collection,
                rng=rng,
            )
        elif per_domain:
            selected = _quota_sample(
                filtered,
                quotas={k.strip().lower(): v for k, v in per_domain.items()},
                key_fn=lambda q: q.domain.lower(),
                rng=rng,
            )
        else:
            assert per_archetype is not None
            selected = _quota_sample(
                filtered,
                quotas={k.strip().lower(): v for k, v in per_archetype.items()},
                key_fn=lambda q: q.archetype.value.lower(),
                rng=rng,
            )
    elif per_stratum_axes:
        if k_per_domain is not None:
            selected = _per_stratum_sample(
                filtered, k=k_per_domain, key_fn=lambda q: q.domain.lower(), rng=rng
            )
        elif k_per_collection is not None:
            selected = _per_stratum_sample(
                filtered, k=k_per_collection, key_fn=lambda q: q.source_collection, rng=rng
            )
        else:
            assert k_per_archetype is not None
            selected = _per_stratum_sample(
                filtered, k=k_per_archetype, key_fn=lambda q: q.archetype.value.lower(), rng=rng
            )
    elif strategy_clean == "quota":
        raise ValueError(
            "strategy='quota' requires one of per_collection, per_domain, or per_archetype."
        )
    elif strategy_clean == "per_stratum":
        raise ValueError(
            "strategy='per_stratum' requires one of k_per_domain, k_per_collection, "
            "or k_per_archetype."
        )
    elif (ids and n is None) or (
        preset_clean == "full" and n is None and strategy_clean == "stratified"
    ):
        selected = filtered
    elif preset_clean == "smoke" and n is None and strategy_clean == "stratified":
        selected = _balanced_two_collection_sample(filtered, n_eve=10, n_web=10, rng=rng)
    elif preset_clean == "standard" and n is None and strategy_clean == "stratified":
        selected = _balanced_two_collection_sample(filtered, n_eve=60, n_web=100, rng=rng)
    else:
        if n is not None:
            target_n = n
        elif preset_clean == "smoke":
            target_n = 20
        elif preset_clean == "standard":
            target_n = 160
        elif preset_clean == "full":
            target_n = len(filtered)
        else:
            target_n = min(20, len(filtered))

        if strategy_clean == "uniform":
            selected = _uniform_sample(filtered, target_n=target_n, rng=rng)
        elif strategy_clean == "proportional":
            selected = _proportional_sample(filtered, target_n=target_n, rng=rng)
        elif strategy_clean == "balanced_by_domain":
            selected = _round_robin_by_axis(
                filtered, target_n=target_n, key_fn=lambda q: q.domain.lower(), rng=rng
            )
        elif strategy_clean == "balanced_by_collection":
            selected = _round_robin_by_axis(
                filtered, target_n=target_n, key_fn=lambda q: q.source_collection, rng=rng
            )
        elif strategy_clean == "balanced_by_archetype":
            selected = _round_robin_by_axis(
                filtered, target_n=target_n, key_fn=lambda q: q.archetype.value.lower(), rng=rng
            )
        else:
            selected = _stratified_sample_by_key(filtered, target_n=target_n, rng=rng)

    # Stable deterministic ordering by question ID
    selected = sorted(selected, key=lambda q: q.id)
    id_digest = hashlib.sha256(",".join(q.id for q in selected).encode("utf-8")).hexdigest()[:10]
    split_id = f"{preset_clean}_n{len(selected)}_s{seed}_{id_digest}"
    domain_counts = dict(Counter(q.domain for q in selected))
    collection_counts = dict(Counter(q.source_collection for q in selected))
    elapsed_s = round(time.perf_counter() - t0, 4)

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
        generation_prompt=generation_prompt.strip(),
        sampling_duration_s=elapsed_s,
        questions=selected,
    )


def _uniform_sample(
    questions: Sequence[BenchmarkQuestion],
    *,
    target_n: int,
    rng: random.Random,
) -> list[BenchmarkQuestion]:
    if target_n <= 0:
        return []
    pool = sorted(questions, key=lambda q: q.id)
    if target_n >= len(pool):
        return pool
    rng.shuffle(pool)
    return pool[:target_n]


def _proportional_sample(
    questions: Sequence[BenchmarkQuestion],
    *,
    target_n: int,
    rng: random.Random,
) -> list[BenchmarkQuestion]:
    if target_n <= 0 or not questions:
        return []
    if target_n >= len(questions):
        return list(questions)
    buckets: dict[tuple[str, str], list[BenchmarkQuestion]] = defaultdict(list)
    for q in questions:
        buckets[(q.source_collection, q.domain)].append(q)
    total = len(questions)
    exact = {k: (len(v) * target_n) / total for k, v in buckets.items()}
    alloc = {k: min(len(buckets[k]), int(exact[k])) for k in buckets}
    remainder = target_n - sum(alloc.values())
    ranked = sorted(buckets, key=lambda k: (-(exact[k] - alloc[k]), k))
    for k in ranked:
        if remainder <= 0:
            break
        if alloc[k] < len(buckets[k]):
            alloc[k] += 1
            remainder -= 1

    selected: list[BenchmarkQuestion] = []
    for k in sorted(buckets):
        pool = sorted(buckets[k], key=lambda q: q.id)
        rng.shuffle(pool)
        selected.extend(pool[: alloc[k]])
    return selected


def _round_robin_by_axis(
    questions: Sequence[BenchmarkQuestion],
    *,
    target_n: int,
    key_fn: Callable[[BenchmarkQuestion], str],
    rng: random.Random,
) -> list[BenchmarkQuestion]:
    if target_n <= 0 or not questions:
        return []
    if target_n >= len(questions):
        return list(questions)
    grouped: dict[str, list[BenchmarkQuestion]] = defaultdict(list)
    for q in questions:
        grouped[key_fn(q)].append(q)
    # Pre-order each bucket by (source_collection, domain) stratification for maximum diversity
    ordered_buckets: dict[str, list[BenchmarkQuestion]] = {}
    for k in sorted(grouped):
        ordered_buckets[k] = list(
            reversed(_stratified_sample_by_key(grouped[k], target_n=len(grouped[k]), rng=rng))
        )
    keys = sorted(ordered_buckets)
    selected: list[BenchmarkQuestion] = []
    while len(selected) < target_n:
        progressed = False
        for k in keys:
            if len(selected) >= target_n:
                break
            if ordered_buckets[k]:
                selected.append(ordered_buckets[k].pop())
                progressed = True
        if not progressed:
            break
    return selected


def _quota_sample(
    questions: Sequence[BenchmarkQuestion],
    *,
    quotas: Mapping[str, int],
    key_fn: Callable[[BenchmarkQuestion], str],
    rng: random.Random,
) -> list[BenchmarkQuestion]:
    grouped: dict[str, list[BenchmarkQuestion]] = defaultdict(list)
    for q in questions:
        grouped[key_fn(q)].append(q)
    selected: list[BenchmarkQuestion] = []
    for key in sorted(quotas):
        want = quotas[key]
        if want < 0:
            raise ValueError(f"Quota for {key!r} must be >= 0, got {want}.")
        if want == 0:
            continue
        pool = grouped.get(key, [])
        selected.extend(_stratified_sample_by_key(pool, target_n=want, rng=rng))
    return selected


def _per_stratum_sample(
    questions: Sequence[BenchmarkQuestion],
    *,
    k: int,
    key_fn: Callable[[BenchmarkQuestion], str],
    rng: random.Random,
) -> list[BenchmarkQuestion]:
    if k < 0:
        raise ValueError(f"k_per_* must be >= 0, got {k}.")
    if k == 0:
        return []
    grouped: dict[str, list[BenchmarkQuestion]] = defaultdict(list)
    for q in questions:
        grouped[key_fn(q)].append(q)
    selected: list[BenchmarkQuestion] = []
    for bucket_key in sorted(grouped):
        selected.extend(_stratified_sample_by_key(grouped[bucket_key], target_n=k, rng=rng))
    return selected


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
