"""Local MCP server exposing fast in-memory EOQA benchmark dataset tools."""

from __future__ import annotations

from typing import Any

from geostars_benchmark_dataset_mcp.logic import (
    count_benchmark_questions,
    estimate_benchmark_token_budget,
    get_benchmark_question,
    get_benchmark_questions,
    inspect_benchmark_dataset,
    list_benchmark_domains,
    sample_benchmark_questions,
    search_benchmark_dataset,
)
from geostars_core.mcp import MCPServerConfig, create_mcp_server, format_tool_error, run_mcp_server

server = create_mcp_server(
    MCPServerConfig(
        name="geostars-benchmark-dataset",
        instructions=(
            "Fast in-memory-cached MCP server for inspecting, searching, retrieving, "
            "token-budgeting, and deterministically sampling the GeoSTARS EOQA benchmark dataset "
            "(eoqa_benchmark.json). Prefer these tools over ad-hoc Python sampling scripts."
        ),
    )
)


@server.tool()
def inspect_dataset(dataset_path: str | None = None) -> dict[str, Any]:
    """Inspect the EOQA benchmark dataset: totals, source_collections, 27 EO domains,
    domain x source_collection cross-tab, archetypes, publication year distribution,
    DOI coverage, sampling presets, and supported strategies."""
    try:
        return inspect_benchmark_dataset(dataset_path=dataset_path)
    except Exception as exc:
        return format_tool_error(exc, code="inspect_dataset_failed")


@server.tool()
def list_domains(
    collections: list[str] | str | None = None,
    archetypes: list[str] | str | None = None,
    dataset_path: str | None = None,
) -> dict[str, Any]:
    """List all EO domains (optionally filtered by source_collections or archetypes)
    with exact per-collection counts, totals, and dataset shares."""
    try:
        return list_benchmark_domains(
            collections=collections,
            archetypes=archetypes,
            dataset_path=dataset_path,
        )
    except Exception as exc:
        return format_tool_error(exc, code="list_domains_failed")


@server.tool()
def count_questions(
    domains: list[str] | str | None = None,
    exclude_domains: list[str] | str | None = None,
    collections: list[str] | str | None = None,
    archetypes: list[str] | str | None = None,
    exclude_archetypes: list[str] | str | None = None,
    year_min: int | None = None,
    year_max: int | None = None,
    has_reference_answer: bool | None = None,
    has_doi: bool | None = None,
    query: str | None = None,
    regex: str | None = None,
    search_fields: list[str] | str | None = None,
    exclude_ids: list[str] | str | None = None,
    dataset_path: str | None = None,
) -> dict[str, Any]:
    """Dry-run filter query returning exact matching question counts and stratified breakdowns
    (by collection, domain, domain x collection, archetype, and year range)."""
    try:
        return count_benchmark_questions(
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
            exclude_ids=exclude_ids,
            dataset_path=dataset_path,
        )
    except Exception as exc:
        return format_tool_error(exc, code="count_questions_failed")


@server.tool()
def sample_questions(
    preset: str = "custom",
    n: int | None = None,
    seed: int = 42,
    strategy: str = "stratified",
    domains: list[str] | str | None = None,
    exclude_domains: list[str] | str | None = None,
    collections: list[str] | str | None = None,
    archetypes: list[str] | str | None = None,
    exclude_archetypes: list[str] | str | None = None,
    ids: list[str] | str | None = None,
    exclude_ids: list[str] | str | None = None,
    year_min: int | None = None,
    year_max: int | None = None,
    has_reference_answer: bool | None = None,
    has_doi: bool | None = None,
    query: str | None = None,
    regex: str | None = None,
    search_fields: list[str] | str | None = None,
    per_collection: dict[str, int] | str | None = None,
    per_domain: dict[str, int] | str | None = None,
    per_archetype: dict[str, int] | str | None = None,
    k_per_domain: int | None = None,
    k_per_collection: int | None = None,
    k_per_archetype: int | None = None,
    generation_prompt: str = "",
    include_questions: bool = True,
    include_answers: bool = True,
    max_inline_questions: int = 200,
    output_path: str | None = None,
    dataset_path: str | None = None,
) -> dict[str, Any]:
    """Deterministically sample benchmark questions and emit a frozen SplitManifest JSON
    ready for `./scripts/eobench`. Supports presets (smoke, standard, full, custom),
    strategies (stratified, uniform, proportional, balanced_by_domain, balanced_by_collection,
    balanced_by_archetype, quota, per_stratum), explicit quotas (per_collection, per_domain,
    per_archetype), uniform k_per_* sampling, rich metadata/text filters, exclude_ids,
    generation_prompt embedding, and timing telemetry."""
    try:
        return sample_benchmark_questions(
            preset=preset,
            n=n,
            seed=seed,
            strategy=strategy,
            domains=domains,
            exclude_domains=exclude_domains,
            collections=collections,
            archetypes=archetypes,
            exclude_archetypes=exclude_archetypes,
            ids=ids,
            exclude_ids=exclude_ids,
            year_min=year_min,
            year_max=year_max,
            has_reference_answer=has_reference_answer,
            has_doi=has_doi,
            query=query,
            regex=regex,
            search_fields=search_fields,
            per_collection=per_collection,
            per_domain=per_domain,
            per_archetype=per_archetype,
            k_per_domain=k_per_domain,
            k_per_collection=k_per_collection,
            k_per_archetype=k_per_archetype,
            generation_prompt=generation_prompt,
            include_questions=include_questions,
            include_answers=include_answers,
            max_inline_questions=max_inline_questions,
            output_path=output_path,
            dataset_path=dataset_path,
        )
    except Exception as exc:
        return format_tool_error(exc, code="sample_questions_failed")


@server.tool()
def get_question(
    question_id: str,
    include_answer: bool = True,
    include_numeric_claims: bool = False,
    dataset_path: str | None = None,
) -> dict[str, Any]:
    """Retrieve a single benchmark question in O(1) time by exact question_id (e.g. 'q0005'),
    optionally including parsed quantitative reference claims."""
    try:
        return get_benchmark_question(
            question_id,
            include_answer=include_answer,
            include_numeric_claims=include_numeric_claims,
            dataset_path=dataset_path,
        )
    except Exception as exc:
        return format_tool_error(exc, code="get_question_failed")


@server.tool()
def get_questions(
    ids: list[str] | str,
    include_answers: bool = True,
    include_numeric_claims: bool = False,
    as_split_manifest: bool = False,
    seed: int = 42,
    generation_prompt: str = "",
    output_path: str | None = None,
    dataset_path: str | None = None,
) -> dict[str, Any]:
    """Batch-retrieve specific questions by ID list (reporting any missing_ids) and
    optionally package them directly into a frozen SplitManifest (as_split_manifest=True)."""
    try:
        return get_benchmark_questions(
            ids,
            include_answers=include_answers,
            include_numeric_claims=include_numeric_claims,
            as_split_manifest=as_split_manifest,
            seed=seed,
            generation_prompt=generation_prompt,
            output_path=output_path,
            dataset_path=dataset_path,
        )
    except Exception as exc:
        return format_tool_error(exc, code="get_questions_failed")


@server.tool()
def search_questions(
    query: str | None = None,
    regex: str | None = None,
    search_fields: list[str] | str | None = None,
    domains: list[str] | str | None = None,
    exclude_domains: list[str] | str | None = None,
    collections: list[str] | str | None = None,
    archetypes: list[str] | str | None = None,
    exclude_archetypes: list[str] | str | None = None,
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
    dataset_path: str | None = None,
) -> dict[str, Any]:
    """Search benchmark questions by keywords, regex, DOI, author, or paper title combined
    with structured domain/collection/archetype/year filters, with sorting and pagination."""
    try:
        return search_benchmark_dataset(
            query=query,
            regex=regex,
            search_fields=search_fields,
            domains=domains,
            exclude_domains=exclude_domains,
            collections=collections,
            archetypes=archetypes,
            exclude_archetypes=exclude_archetypes,
            year_min=year_min,
            year_max=year_max,
            doi=doi,
            author=author,
            title=title,
            has_doi=has_doi,
            has_reference_answer=has_reference_answer,
            limit=limit,
            offset=offset,
            sort_by=sort_by,
            include_answers=include_answers,
            snippet_chars=snippet_chars,
            dataset_path=dataset_path,
        )
    except Exception as exc:
        return format_tool_error(exc, code="search_questions_failed")


@server.tool()
def estimate_benchmark_tokens(
    n_questions: int | None = None,
    arms: list[str] | str | None = None,
    domains: list[str] | str | None = None,
    exclude_domains: list[str] | str | None = None,
    collections: list[str] | str | None = None,
    archetypes: list[str] | str | None = None,
    year_min: int | None = None,
    year_max: int | None = None,
    dataset_path: str | None = None,
) -> dict[str, Any]:
    """Estimate total and per-arm ESA EVE token consumption for n_questions or a filtered
    dataset subset before launching `eobench run-eve`."""
    try:
        return estimate_benchmark_token_budget(
            n_questions=n_questions,
            arms=arms,
            domains=domains,
            exclude_domains=exclude_domains,
            collections=collections,
            archetypes=archetypes,
            year_min=year_min,
            year_max=year_max,
            dataset_path=dataset_path,
        )
    except Exception as exc:
        return format_tool_error(exc, code="estimate_benchmark_tokens_failed")


def main() -> None:
    """Run the geostars-benchmark-dataset MCP server."""
    run_mcp_server(server)


if __name__ == "__main__":
    main()
