# `geostars-benchmark-dataset` MCP Server

Local containerized `stdio` MCP server providing fast, in-memory-cached inspection, search,
question retrieval, token budgeting, and multi-criteria deterministic sampling over the GeoSTARS
EOQA benchmark dataset (`data/eoqa_benchmark.json`, 4,793 questions across 27 EO domains and two
source collections: `eve_jan2026` and `websearch`).

- **Network**: `none` (zero external network calls, zero API keys, zero LLM dependencies).
- **Dataset Resolution Precedence**:
  1. Explicit `dataset_path` tool argument.
  2. `GEOSTARS_BENCHMARK_DATASET` environment variable.
  3. `GEOSTARS_BENCHMARK_DATASET_FILE` read-only mounted file.
  4. `/workspace/data/eoqa_benchmark.json` (when the workspace is mounted).
  5. Baked-in `/app/data/eoqa_benchmark.json` inside the container image.

## Exposed Tools

| Tool | Purpose |
| :--- | :--- |
| `inspect_dataset` | Full dataset overview (totals, `source_collections`, `domains`, `domain × source_collection`, `archetypes`, `year_range`, DOI/reference coverage, presets, strategies). |
| `list_domains` | List all EO domains (optionally filtered by `collections`/`archetypes`) with per-collection counts, totals, and dataset share. |
| `count_questions` | Fast dry-run count and stratified cross-tabs for any filter combination without returning question payloads. |
| `sample_questions` | Deterministic multi-criteria sampler returning a ready-to-use `SplitManifest` (presets, strategies, explicit quotas, `k_per_*`, `exclude_ids`, text/regex filters, `generation_prompt`, and `sampling_duration_s`). |
| `get_question` | O(1) lookup of a single question by exact ID (plus optional parsed reference numeric claims). |
| `get_questions` | Batch lookup by ID list with `missing_ids` reporting and optional `as_split_manifest=True`. |
| `search_questions` | Keyword, regex, DOI, author, or title search combined with structured filters, sorting, and pagination. |
| `estimate_benchmark_tokens` | Compute per-arm and total ESA EVE token consumption estimates for planning within quota caps. |
