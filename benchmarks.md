# GeoSTARS EOQA Benchmarking Skill (`geostars-benchmark`) — Detailed Reference

This document explains the architecture, data contracts, execution workflow, **paired tracks and available arms**, and the **unified 7-rubric decision scorecard (`R1`–`R7`)** implemented by the `geostars-benchmark` skill (`./scripts/eobench`) and its shared core library (`geostars_core.benchmark`).

---

## Table of Contents

1. [Purpose & Design Philosophy](#1-purpose--design-philosophy)
2. [Skill Architecture & Repository Structure](#2-skill-architecture--repository-structure)
3. [Dataset, Custom Questions & Stratification](#3-dataset-custom-questions--stratification)
4. [Paired Tracks & Available Arms](#4-paired-tracks--available-arms)
   - [4.1 Execution Modalities (`ArmModality`)](#41-execution-modalities-armmodality)
   - [4.2 The Five Paired Comparison Tracks (`BenchmarkTrack`)](#42-the-five-paired-comparison-tracks-benchmarktrack)
   - [4.3 Complete Built-In Arm Catalog (`BUILTIN_ARMS`)](#43-complete-built-in-arm-catalog-builtin_arms)
   - [4.4 Default Public Collections & Hosted MCP Servers](#44-default-public-collections--hosted-mcp-servers)
   - [4.5 Default Head-to-Head Matchups (`DEFAULT_TRACK_PAIRS`)](#45-default-head-to-head-matchups-default_track_pairs)
   - [4.6 Track 4 GEE Codegen Contract (Final Script Only)](#46-track-4-gee-codegen-contract-final-script-only)
   - [4.7 External Peer Ingestion Adapters](#47-external-peer-ingestion-adapters)
   - [4.8 Custom Arms & Longitudinal EVE Evolutions (Track 5)](#48-custom-arms--longitudinal-eve-evolutions-track-5)
   - [4.9 EVE Execution Safeguards & Immutable Snapshots](#49-eve-execution-safeguards--immutable-snapshots)
5. [The Unified 7-Rubric Scorecard (`R1`–`R7`)](#5-the-unified-7-rubric-scorecard-r1r7)
   - [5.1 Overview & Modality-Fairness Principles](#51-overview--modality-fairness-principles)
   - [5.2 Unit-Aware Multi-Claim Numeric Engine](#52-unit-aware-multi-claim-numeric-engine)
   - [5.3 `R1` — Accuracy & Scope-Matched Correctness (`0–5`)](#53-r1--accuracy--scope-matched-correctness-05)
   - [5.4 `R2` — Provenance & Grounding (`0–5`)](#54-r2--provenance--grounding-05)
   - [5.5 `R3` — EO Scientific & Methodological Validity (`0–5`)](#55-r3--eo-scientific--methodological-validity-05)
   - [5.6 `R4` — Trust, Calibration & Failure Safety (`0–5` + Outcome & Failure Taxonomy)](#56-r4--trust-calibration--failure-safety-05--outcome--failure-taxonomy)
   - [5.7 `R5` — Completeness & Generalization (`0–5`)](#57-r5--completeness--generalization-05)
   - [5.8 `R6` — Operational Efficiency (`0–5`, Purely Deterministic & Immutable)](#58-r6--operational-efficiency-05-purely-deterministic--immutable)
   - [5.9 `R7` — Worthwhile Verdict (Comparative Go/No-Go Decision & Paired Statistics)](#59-r7--worthwhile-verdict-comparative-gono-go-decision--paired-statistics)
6. [Blinded Host-Agent Judging Protocol](#6-blinded-host-agent-judging-protocol)
7. [End-to-End Workflow, CLI Reference & Output Bundle](#7-end-to-end-workflow-cli-reference--output-bundle)
8. [Core Data Models Reference](#8-core-data-models-reference)

---

## 1. Purpose & Design Philosophy

`geostars-benchmark` is an [agentskills.io](https://agentskills.io/)-compatible containerized benchmarking skill built to answer a concrete engineering and scientific question:

> **Across each Earth Observation (EO) capability that ESA's Earth Virtual Expert (EVE) offers — domain fine-tuning, EO vector retrieval, RAG synthesis, hosted agentic MCP tools, and Google Earth Engine (GEE) code generation — does EVE deliver measurable, trustworthy net value over its meaningful peers (`gee-analysis`, `geostars-litwebreview`, general-purpose LLMs, and host coding agents) and across EVE version releases?**

Five architectural principles govern the entire skill:

1. **Apples-to-Apples Modality Pairing**: Rather than comparing disparate paradigms on a single undifferentiated leaderboard, arms are grouped into five paired comparison tracks (`track1_finetuned` through `track5_evolution`) so every EVE capability is tested against its true functional peer and against internal ablations.
2. **Modality-Fair Evaluation**:
   - *Multi-result retrieval arms* (`EVE RAG`, `geostars-litwebreview`) are credited for clearly attributed multi-source estimates across dates, sensors, and methods; explicitly tagged `not_comparable` and `contextual_only` sources are excluded from hard numeric matching so contextual triangulation never penalizes an arm.
   - *Numeric-only computational arms* (`gee-analysis`, `*_gee_codegen`, `eve_agentic`) emitting bare `<RESULT>` XML blocks are graded directly via unit-normalized relative error with **zero prose penalty**.
   - *Final-script-only codegen evaluation*: Track 4 grades only the final returned `gee_main()` script executed inside the identical `gee-analysis` container; intermediate code-repair iterations are disregarded.
3. **Zero Internal Judge LLMs**: Following GeoSTARS's separation of concerns, the benchmark container ships **zero internal LLM SDKs or judge API keys**. All deterministic execution, EVE REST/SSE calls, unit-aware claim extraction, statistical testing, and report rendering run inside Docker, while qualitative blinded judging and external peer orchestration are performed by the host coding agent.
4. **Reference-Grounded & Reference-Free Support**: Works seamlessly on both `data/eoqa_benchmark.json` (flat `question` / `answer` records) and arbitrary user-supplied custom EO questions (with or without reference answers, falling back to cross-arm consensus triangulation when reference answers are absent).
5. **Reproducibility & Quota Safety**: Every benchmark split is frozen with a deterministic seed and SHA-256 `split_id`; every EVE run records an immutable `SystemSnapshot`, checkpoints resumable JSONL responses, enforces an optional `--max-tokens` quota cap, and cleans up every temporary EVE conversation automatically.

---

## 2. Skill Architecture & Repository Structure

The benchmarking subsystem is split cleanly into three layers: a pure-Python shared library under `src/geostars_core/benchmark/`, an in-memory-cached local MCP server (`mcp_servers/geostars-benchmark-dataset/`) for millisecond dataset lookup/search/sampling, and the containerized `agentskills.io` skill under `skills/geostars-benchmark/`.

```text
src/geostars_core/benchmark/                # Shared library (Pydantic v2 + stdlib math/stats)
├── __init__.py                             # Public re-exports
├── models.py                               # 7 StrEnums, rubric/timing constants, and 20 Pydantic v2 schemas (+ StageTiming, TraceEvent, TraceStats, BenchmarkTrace)
├── dataset.py                              # Flat question/answer loader, custom import, composable filtering/search, multi-strategy & quota sampler, token estimator
├── numeric.py                              # <RESULT> XML + prose claim parser, EO unit canonicalizer, scope-matched scorer
└── statistics.py                           # Paired bootstrap 95% CI, McNemar, Wilcoxon, Bradley-Terry Elo, R7 classifier

mcp_servers/geostars-benchmark-dataset/     # Local containerized stdio MCP server (`network = "none"`)
├── container.toml                          # Docker manifest (context="repo_root", bakes data/eoqa_benchmark.json)
├── Dockerfile + Dockerfile.dockerignore    # Extends geostars-core:base; copies /app/data/eoqa_benchmark.json
├── server.py                               # Stdio MCP entrypoint
└── src/geostars_benchmark_dataset_mcp/
    ├── store.py                            # In-memory cached DatasetStore (path + mtime_ns + size) with O(1) ID lookup
    ├── logic.py                            # Deterministic implementations of all 8 dataset tools + timing telemetry
    └── server.py                           # FastMCP/MCPServer tool registrations

skills/geostars-benchmark/                  # Containerized agentskills.io skill (`./scripts/eobench`)
├── SKILL.md                                # Skill frontmatter, mandatory prompt/MCP/timing/trace rules & workflow
├── container.toml                          # Docker runtime manifest (image, bridge network, env passthrough, mounts, CLI)
├── Dockerfile                              # Extends geostars-core:base with httpx>=0.27
├── references/
│   ├── tracks_and_arms.md                  # Track matrix, built-in arms, Track 4 contract & ingestion formats
│   └── rubric_r1_r7.md                     # Anchored R1–R7 rubric descriptors & blind judging JSON schema
└── src/geostars_benchmark/
    ├── __init__.py
    ├── arms.py                             # 15 built-in ArmConfigs, 12 default track pairs, GEE codegen prompt template
    ├── tracing.py                          # Secret redaction, thinking extraction, traces.jsonl discovery, BenchmarkTrace builder & writer
    ├── eve_runner.py                       # Async EVE HTTP/SSE client with retries/backoff, full SSE thinking/trace capture, SystemSnapshot, resumable runner
    ├── ingestors.py                        # Native adapters for gee-analysis, geostars-litwebreview, JSONL (+ duration_s, thinking/retries/traces) & task exporter
    ├── scoring.py                          # Deterministic R1–R6 engine, blind packets/unblinder, stage-timing merger, Track 1–5 aggregator
    ├── report_renderer.py                  # Warm editorial benchmark_report.html, adjacent benchmark_report_trace.json, index.html, CSV & Markdown/LaTeX
    ├── io_utils.py                         # Host-UID-aligned atomic file, JSONL & timings.jsonl persistence helpers
    └── cli.py                              # Unified `eobench` argparse CLI (14 subcommands incl. `log-timing`, `log-trace`, `export-trace`)
```

### Container Runtime & Credentials (`container.toml`)

| Property | Configuration |
| :--- | :--- |
| **Docker Image** | `geostars-skill-geostars-benchmark:latest` (`FROM geostars-core:base` + `httpx>=0.27`) |
| **CLI Wrapper** | `./scripts/eobench` -> `python -m geostars_benchmark.cli` |
| **Network Mode** | `bridge` (outbound network access required for ESA EVE API calls) |
| **Workspace Mount** | `mount_cwd = true` mounted at `/workspace` |
| **Env Passthrough** | `EVE_API_KEY`, `EVE_BASE_URL` |
| **Optional Host Mount** | `~/.config/eve:/root/.config/eve:ro` (triggers automatic EVE credential check in `./scripts/install.sh`) |
| **File Ownership** | `io_utils.py` detects host bind-mount UID/GID when running as root in Docker and aligns directories (`0o755`) and atomic files (`0o644`) via `os.chown` + `os.replace`. |

**EVE credential resolution precedence** (`resolve_eve_credentials()`):
1. Explicit constructor arguments (`api_key`, `base_url`)
2. Environment variables (`EVE_API_KEY`, `EVE_BASE_URL`)
3. Persistent credentials file (`~/.config/eve/credentials.json` fields `api_key`, `base_url`)
4. Default base URL: `https://eve-chat.chat/api` (no default API key; authenticated calls fail fast with setup instructions if missing).

### End-to-End Pipeline Flow

```mermaid
flowchart TD
    D1["data/eoqa_benchmark.json (question / answer)"] --> S1["eobench dataset sample / inspect"]
    D2["Custom EO Questions (JSON / YAML / CSV / inline)"] --> S2["eobench dataset import-custom"]
    S1 --> SP["Frozen SplitManifest (split_manifest.json)"]
    S2 --> SP
    SP --> CI["Optional: eobench dataset check-index (0 generation tokens)"]
    CI --> SP

    SP --> EVE["eobench run-eve (Tracks 1-4 EVE Arms)"]
    SP --> EXP["eobench export-tasks (host_tasks.json)"]

    EVE --> R_EVE["EVE Run Dir (responses.jsonl + snapshots.json)"]
    EVE --> CG["Track 4 Scripts (codegen/{arm}/{qid}.py)"]
    CG --> GEE_EXEC["gee-analysis (./scripts/gee exec)"]

    EXP --> P1["Track 1: host_llm"]
    EXP --> P2["Track 2: geostars-litwebreview (--include-eve OFF)"]
    EXP --> P3["Track 3/4: gee-analysis + optional geostars-validation"]

    P1 --> ING["eobench ingest-arm (--from-jsonl / --from-litwebreview-dir / --from-gee-dir)"]
    P2 --> ING
    P3 --> ING
    GEE_EXEC --> ING
    ING --> R_PEER["Peer Run Dirs (responses.jsonl + snapshots.json)"]

    R_EVE --> JP["eobench judge-prepare"]
    R_PEER --> JP
    JP --> BP["blind_packets.json + blind_key.json"]
    BP --> HOST["Host Coding Agent Blind Review (R1-R5 + Pairwise)"]
    HOST --> JOUT["judgements.json"]

    R_EVE --> SC["eobench score (or eobench compare for Track 5)"]
    R_PEER --> SC
    JOUT -.->|optional| SC
    BP -.->|blind_key.json| SC

    SC --> SUM["benchmark_summary.json"]
    SUM --> REP["eobench report"]
    REP --> OUT["benchmark_report.html + index.html + summary_scores.csv + summary_tables.md"]
```

---

## 3. Dataset, Custom Questions & Stratification

### 3.1 `data/eoqa_benchmark.json` Schema Contract

Each entry in `data/eoqa_benchmark.json` uses a flat, uniform 6-field JSON schema: `id`, `source_paper`, `question`, `answer`, `domain`, and `source_collection`.

`load_eoqa_dataset()` maps each entry directly into a `BenchmarkQuestion`:
- Reads top-level **`question`** as `BenchmarkQuestion.question` and top-level **`answer`** (or `reference_answer` for custom JSON inputs) as `BenchmarkQuestion.reference_answer`.
- Reads `source_paper` (`title`, `authors`, `year`, `url`, plus auto-extracted normalized `doi`), `domain` (lowercased), and `source_collection`.
- Preserves any additional user-supplied keys in `metadata`, giving one uniform schema shared across all `eoqa_benchmark.json` items and custom user questions.

### 3.2 Current Dataset Composition (`data/eoqa_benchmark.json`)

Inspecting the repository's `data/eoqa_benchmark.json` via `eobench dataset inspect` reports:

| Dimension | Breakdown |
| :--- | :--- |
| **Total Questions** | **4,793** (100% with `reference_answer`; publication years **1976–2026**) |
| **`eve_jan2026` Split** | **2,293** items across 3 core domains: `water` (1,907), `landslides` (222), `wildfires` (164) |
| **`websearch` (OOD) Split** | **2,500** items across 26 EO domains (24 out-of-distribution domains plus `wildfires` [104] and `landslides` [96], giving **27 unique EO domains** overall) |
| **27 EO Domains** | `water`, `landslides`, `wildfires`, `cryosphere`, `volcanology`, `earthquakes`, `forests`, `agriculture`, `coastal`, `air quality`, `urban heat`, `groundwater`, `wetlands`, `greenhouse gases`, `oceanography`, `permafrost`, `snow cover`, `urban growth`, `mining`, `soil`, `drought`, `atmosphere`, `biodiversity`, `floods`, `sea ice`, `solar energy`, `rangelands` |
| **Heuristic Archetypes** | `eo_computable` (2,962), `literature_lookup` (1,216), `cross_sensor_synthesis` (300), `conceptual_methodology` (220), `near_realtime_monitoring` (95) |

#### Counts by `domain` and `source_collection`

| `domain` | `eve_jan2026` | `websearch` | Total | Share |
| :--- | ---: | ---: | ---: | ---: |
| `water` | 1,907 | 0 | 1,907 | 39.8% |
| `landslides` | 222 | 96 | 318 | 6.6% |
| `wildfires` | 164 | 104 | 268 | 5.6% |
| `agriculture` | 0 | 107 | 107 | 2.2% |
| `coastal` | 0 | 107 | 107 | 2.2% |
| `cryosphere` | 0 | 107 | 107 | 2.2% |
| `earthquakes` | 0 | 107 | 107 | 2.2% |
| `forests` | 0 | 107 | 107 | 2.2% |
| `volcanology` | 0 | 107 | 107 | 2.2% |
| `air quality` | 0 | 106 | 106 | 2.2% |
| `urban heat` | 0 | 106 | 106 | 2.2% |
| `groundwater` | 0 | 105 | 105 | 2.2% |
| `wetlands` | 0 | 105 | 105 | 2.2% |
| `greenhouse gases` | 0 | 98 | 98 | 2.0% |
| `oceanography` | 0 | 98 | 98 | 2.0% |
| `mining` | 0 | 97 | 97 | 2.0% |
| `permafrost` | 0 | 97 | 97 | 2.0% |
| `snow cover` | 0 | 97 | 97 | 2.0% |
| `urban growth` | 0 | 97 | 97 | 2.0% |
| `soil` | 0 | 96 | 96 | 2.0% |
| `drought` | 0 | 95 | 95 | 2.0% |
| `atmosphere` | 0 | 77 | 77 | 1.6% |
| `biodiversity` | 0 | 77 | 77 | 1.6% |
| `floods` | 0 | 77 | 77 | 1.6% |
| `sea ice` | 0 | 77 | 77 | 1.6% |
| `solar energy` | 0 | 77 | 77 | 1.6% |
| `rangelands` | 0 | 76 | 76 | 1.6% |
| **Total** | **2,293** (47.8%) | **2,500** (52.2%) | **4,793** | **100.0%** |

### 3.3 Sampling Presets, Multi-Criteria Strategies & Frozen Splits

`create_stratified_split()` (shared by both the `geostars-benchmark-dataset` MCP server and `./scripts/eobench dataset sample`) filters by composable criteria — `ids`, `exclude_ids`, `domains`, `exclude_domains`, `collections`, `archetypes`, `exclude_archetypes`, `year_min`, `year_max`, `has_reference_answer`, `has_doi`, `query`, and `regex` — then selects questions deterministically under `seed` (default `42`), sorts by `id`, records `sampling_duration_s` and optional `generation_prompt`, and computes a SHA-256 fingerprint (`split_id = "{preset}_n{len}_s{seed}_{sha256[:10]}"`):

| Preset | Selection Strategy | Typical Size |
| :--- | :--- | :--- |
| `smoke` | Balanced two-collection stratified sample: up to **10 `eve_jan2026`** + **10 `websearch`** (round-robin across `(source_collection, domain)` buckets) | 20 |
| `standard` | Balanced two-collection stratified sample: up to **60 `eve_jan2026`** + **100 `websearch`** | 160 |
| `full` | All items passing active filters (also used automatically when `--ids` is specified) | All filtered |
| `custom` | Exact `n` (or explicit quota / `k_per_*`) sampled via selected `strategy` (defaults to `min(20, len(filtered))` if `n` omitted) | `n` / quota |

Supported **`strategy`** modes: `stratified` (default round-robin across `(source_collection, domain)`), `uniform`, `proportional`, `balanced_by_domain`, `balanced_by_collection`, `balanced_by_archetype`, `quota` (`per_collection`, `per_domain`, or `per_archetype` exact counts), and `per_stratum` (`k_per_domain`, `k_per_collection`, or `k_per_archetype`).

### 3.3b Fast In-Memory Dataset MCP Server (`geostars-benchmark-dataset`)

To eliminate ad-hoc Python sampling scripts and repeated Docker container startups, `mcp_servers/geostars-benchmark-dataset/` (`geostars-mcp-geostars-benchmark-dataset:latest`, `network = "none"`) bakes `data/eoqa_benchmark.json` into `/app/data/eoqa_benchmark.json` (with runtime override via explicit `dataset_path`, `GEOSTARS_BENCHMARK_DATASET`, `GEOSTARS_BENCHMARK_DATASET_FILE`, or `/workspace/data/eoqa_benchmark.json`), caches the parsed index in memory with an O(1) `by_id` dictionary, and exposes **8 tools**:

| MCP Tool | Role |
| :--- | :--- |
| `inspect_dataset` | Complete dataset overview (`source_collections`, 27 `domains`, `domain × source_collection`, `archetypes`, `year_range`, DOI coverage, presets, strategies). |
| `list_domains` | List EO domains (optionally filtered by `collections`/`archetypes`) with per-collection counts, totals, and shares. |
| `count_questions` | Fast dry-run count and stratified cross-tabs for any filter combination without returning question payloads. |
| `sample_questions` | Multi-criteria deterministic sampler returning a ready-to-use `SplitManifest` (with `generation_prompt`, `sampling_duration_s`, `question_ids`, token estimates, and context-safe `max_inline_questions` guard). |
| `get_question` | O(1) retrieval of a single question by exact `question_id` (plus optional parsed reference numeric claims). |
| `get_questions` | Batch lookup for an explicit ID list (reporting `missing_ids` and optional `as_split_manifest=True`). |
| `search_questions` | Keyword, regex, DOI, author, or paper-title search with structured filters, sorting (`relevance`, `id`, `year_desc`, `year_asc`), and pagination. |
| `estimate_benchmark_tokens` | Compute total and per-arm ESA EVE token consumption estimates for `n_questions` or a filtered subset. |

### 3.4 Question Archetype Classification (`QuestionArchetype`)

If a question does not carry an explicit `archetype`, `classify_question_archetype()` assigns one of five archetypes via ordered regex rules:

1. **`cross_sensor_synthesis`**: Mentions multi-sensor combinations (`combined`/`combining`, `multi-sensor`, `SAR` + `optical`, `CryoSat` + `ICESat`, `Sentinel-1` + `Sentinel-2`, `InSAR` + `GNSS`, `radar` + `laser`, etc.).
2. **`near_realtime_monitoring`**: Matches recency/alert terms (`active`, `ongoing`, `latest`, `recent`, `early warning`, `2025`, `2026`, `real-time`, `burnt area`, `EFFIS`, `GDACS`, `emergency`) **and** `domain ∈ {wildfires, water, earthquakes, volcanology}`.
3. **`eo_computable`**: Matches physically measurable EO variables (`area`, `extent`, `volume`, `NDVI`, `NDWI`, `NBR`, `coherence`, `elevation`, `slope`, `precipitation`, `LST`, `displacement`, `velocity`, `retreat`, `biomass`, `deforestation`, `flood`, `burned/burnt`, `glacier`, `soil moisture`, `chlorophyll`, `turbidity`), unless it matches conceptual keywords with no 4-digit year (in which case it falls into `conceptual_methodology`).
4. **`conceptual_methodology`**: Matches conceptual/analytical prompts (`limitations`, `why does`, `mechanism`, `trade-off`, `compare`, `advantages`, `challenges`, `principles`).
5. **`literature_lookup`**: Default fallback for study-specific factual recall.

### 3.5 Zero-Token EVE Index-Presence Check (`dataset check-index`)

To distinguish **corpus coverage gaps** (the paper is not in EVE's Qdrant vector store) from **retrieval misses** (the paper *is* in EVE's vector store, yet RAG failed to retrieve it), `eobench dataset check-index` queries `POST /retrieve` using each question's `source_paper.title` (or `doi`) with `k=5`, `score_threshold=0.4`, and **zero LLM generation tokens**.

A paper is tagged `in_eve_index = true` if any returned passage matches by:
- Exact lowercased DOI substring, **or**
- Exact normalized title substring (when title length ≥ 20 characters), **or**
- ≥ 72% overlap of normalized title tokens of length ≥ 4 (when ≥ 4 such tokens exist).

The highest `reranking_score` (falling back to `score`) is recorded in `index_check_top_score`.

### 3.6 Custom User Questions (`dataset import-custom`)

Users can benchmark their own EO questions via `--input <file>` (`.json`, `.yaml`/`.yml`, `.csv`, or plain text with one question per line) and/or repeatable `--question "..."` CLI flags:
- Accepts optional `id`, `reference_answer` (or `expected_answer`/`answer`), `domain`, `source_collection` (defaults to `user_custom`), and `source_title` / `source_url` / `source_doi` / `source_year`.
- When `reference_answer` is omitted (`None`), scoring switches cleanly into **reference-free triangulation mode**: deterministic `R1` compares each arm's extracted numeric claims against the union of numeric claims produced by peer arms on the same question, while blinded host-agent judging evaluates scientific validity, provenance, and cross-method agreement.

---

## 4. Paired Tracks & Available Arms

### 4.1 Execution Modalities (`ArmModality`)

Every benchmark arm declares one of seven `ArmModality` values, which controls how the arm is executed or ingested and which modality-specific scoring rules apply (especially for `R2` Provenance & Grounding and `R4` Failure Attribution):

| Modality (`ArmModality`) | Description | Typical Output Shape |
| :--- | :--- | :--- |
| `parametric_llm` | Pure LLM answering strictly from parametric weights (empty collections, zero MCP tools, zero external search). | Free prose (+ optional numbers) |
| `retrieval_only` | Direct vector passage retrieval via EVE `POST /retrieve` with no LLM generation (`0` tokens). | Concatenated passages + `sources` |
| `rag` | LLM grounded on EVE Qdrant public EO collections via `public_mcp_servers=["eve_retrieval"]`. | Prose + retrieved `sources` & `citations` |
| `agentic` | EVE LangGraph agent equipped with `eve_retrieval` plus hosted ESA/community EO MCP servers. | Prose + `tool_calls` + `tool_results` + `sources` |
| `gee_execution` | Live Google Earth Engine analysis run via `gee-analysis` (+ optional `geostars-validation`). | `<RESULT>` XML (often `numeric_only`) + `FinalCodeArtifact` + validation audit |
| `gee_codegen` | Standardized `gee_main()` GEE Python script generation executed inside the `gee-analysis` container (final script only). | Final Python script + executed `<RESULT>` XML + `FinalCodeArtifact` |
| `litwebreview` | External scholarly & live web triangulation via `geostars-litwebreview` (OpenAlex, arXiv, CrossRef + web; EVE disabled). | Multi-source synthesis + `ExtractedClaim`s tagged with `LIT-01` `comparability` |

### 4.2 The Five Paired Comparison Tracks (`BenchmarkTrack`)

| Track ID (`BenchmarkTrack`) | Human Label | EVE Modality Arms | Paired Peers / Controls | Core Evaluation Question |
| :--- | :--- | :--- | :--- | :--- |
| **`track1_finetuned`** | Track 1: Fine-Tuned LLM | `eve_llm_instruct` (`eve_jsc`, no RAG/MCP) | `eve_llm_fallback` (Mistral Small), `eve_llm_jsc_large` (Mistral Large 4), `host_llm` | Does ESA's EO domain fine-tuning outperform general-purpose base/large/host models from parametric knowledge alone? |
| **`track2_rag`** | Track 2: EVE RAG vs. Lit/Web Search | `eve_retrieve`, `eve_rag_instruct`, `eve_rag_fallback`, `eve_rag_jsc_large` | `geostars_litwebreview` (OpenAlex/arXiv/CrossRef + web, `--include-eve` OFF), `eve_llm_instruct` | Does EVE's curated EO vector RAG outperform open scholarly + web triangulation both in-corpus (`eve_jan2026` / `in_eve_index`) and out-of-distribution (`websearch` / `not_in_eve_index`)? Also isolates fine-tuning × RAG interaction. |
| **`track3_agentic`** | Track 3: EVE Agentic vs. GEE Analysis | `eve_agentic` (`eve_retrieval` + 9 hosted EO MCP servers) | `gee_analysis` (+ optional `geostars-validation`), `eve_rag_instruct` | Can EVE's hosted EO MCP tools compete with live satellite computation in Google Earth Engine, and do MCP tools add value over plain EVE RAG? |
| **`track4_geecodegen`** | Track 4: EVE vs. Host GEE Codegen | `eve_gee_codegen_instruct`, `eve_gee_codegen_rag`, `eve_gee_codegen_jsc_large` | `host_gee_codegen` (Host coding agent via `gee-analysis`) | Can EVE generate better **final executable** GEE Python scripts than the host coding agent when executed in the exact same GEE container? *(Repair iterations disregarded.)* |
| **`track5_evolution`** | Track 5: EVE Version Evolution | Any EVE arm on Snapshot B (e.g., `v2.0`, new `custom_model_id`, or new MCP suite) | Same arm (or baseline arm) on Snapshot A (e.g., `v1.9.1`) over the identical frozen `SplitManifest` | Did the newer EVE version, model, or configuration produce statistically significant improvements or regressions? |

### 4.3 Complete Built-In Arm Catalog (`BUILTIN_ARMS`)

There are **15 built-in arms** defined in `skills/geostars-benchmark/src/geostars_benchmark/arms.py`: **11 runnable EVE arms** (executed directly by `eobench run-eve`) and **4 external peer arms** (orchestrated externally and imported via `eobench ingest-arm`).

#### A. Built-In ESA EVE Arms (11 Arms — Executed via `eobench run-eve`)

| Arm ID | Label | Track | Modality | EVE Endpoint | `llm_type` | Public Collections | Public MCP Servers | `k` | `score_threshold` | `temp` | `max_new_tokens` | Est. EVE Tokens / Q |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :-: | :-: | :-: | :-: | :-: |
| **`eve_retrieve`** | EVE Retrieval Only (Qdrant) | `track2_rag` | `retrieval_only` | `POST /retrieve` (JSON) | *(none)* | 3 default collections | `[]` | 5 | 0.5 | — | — | **0** |
| **`eve_llm_instruct`** | EVE-Instruct (Fine-Tuned, No RAG) | `track1_finetuned` | `parametric_llm` | `POST /conversations/{id}/stream-generate-agentic` (SSE) | `eve_jsc` | `[]` | `[]` | 5 | 0.6 | 0.0 | 4,096 | 11,000 |
| **`eve_llm_fallback`** | EVE Mistral Small (Base, No RAG) | `track1_finetuned` | `parametric_llm` | `POST /conversations/{id}/stream-generate-agentic` (SSE) | `fallback` | `[]` | `[]` | 5 | 0.6 | 0.0 | 4,096 | 12,000 |
| **`eve_llm_jsc_large`** | EVE Mistral Large 4 (No RAG) | `track1_finetuned` | `parametric_llm` | `POST /conversations/{id}/stream-generate-agentic` (SSE) | `jsc_large` | `[]` | `[]` | 5 | 0.6 | 0.0 | 4,096 | 12,000 |
| **`eve_rag_instruct`** | EVE-Instruct + RAG (`eve_retrieval`) | `track2_rag` | `rag` | `POST /conversations/{id}/stream-generate-agentic` (SSE) | `eve_jsc` | 3 default collections | `["eve_retrieval"]` | 5 | 0.6 | 0.0 | 4,096 | 18,000 |
| **`eve_rag_fallback`** | Mistral Small + EVE RAG | `track2_rag` | `rag` | `POST /conversations/{id}/stream-generate-agentic` (SSE) | `fallback` | 3 default collections | `["eve_retrieval"]` | 5 | 0.6 | 0.0 | 4,096 | 20,000 |
| **`eve_rag_jsc_large`** | Mistral Large 4 + EVE RAG | `track2_rag` | `rag` | `POST /conversations/{id}/stream-generate-agentic` (SSE) | `jsc_large` | 3 default collections | `["eve_retrieval"]` | 5 | 0.6 | 0.0 | 4,096 | 20,000 |
| **`eve_agentic`** | EVE Agentic (All Enabled EO MCPs) | `track3_agentic` | `agentic` | `POST /conversations/{id}/stream-generate-agentic` (SSE) | `eve_jsc` | 3 default collections | All 10 default EO MCPs | 5 | 0.6 | 0.1 | 8,192 | 26,000 |
| **`eve_gee_codegen_instruct`** | EVE-Instruct GEE Codegen (Final Script) | `track4_geecodegen` | `gee_codegen` | `POST /conversations/{id}/stream-generate-agentic` (SSE) | `eve_jsc` | `[]` | `[]` | 5 | 0.6 | 0.0 | 4,096 | 14,000 |
| **`eve_gee_codegen_rag`** | EVE-Instruct + RAG GEE Codegen (Final Script) | `track4_geecodegen` | `gee_codegen` | `POST /conversations/{id}/stream-generate-agentic` (SSE) | `eve_jsc` | 3 default collections | `["eve_retrieval"]` | 5 | 0.6 | 0.0 | 4,096 | 20,000 |
| **`eve_gee_codegen_jsc_large`** | EVE Mistral Large 4 GEE Codegen (Final Script) | `track4_geecodegen` | `gee_codegen` | `POST /conversations/{id}/stream-generate-agentic` (SSE) | `jsc_large` | `[]` | `[]` | 5 | 0.6 | 0.0 | 4,096 | 16,000 |

##### Per-Arm EVE API Calls (`eve_runner.py`)

All requests target `EVE_BASE_URL` (default `https://eve-chat.chat/api`) with `Authorization: Bearer <EVE_API_KEY>` (preceded once per arm run by an unauthenticated `GET /health` snapshot probe, `timeout=15s`).

- **`eve_retrieve`** calls `POST /retrieve` directly (`Accept: application/json`, `timeout=60s`, no conversation created).
- **All other 10 EVE arms** run inside an isolated temporary conversation (`POST /conversations` with `{"name": "eobench-<arm_id>-<question_id>"}`, `timeout=30s`), send the arm-specific SSE request to `POST /conversations/{conv_id}/stream-generate-agentic` (`Accept: text/event-stream`, `timeout=240s`), and clean up the conversation in a `finally` block (`DELETE /conversations/{conv_id}`, `timeout=20s`). The SSE client (`BenchmarkEVEClient.stream_agentic()`) parses `data: {...}` frames until `[DONE]` or `type == "final"`, accumulating `token` (recording `ttft_s`), `tool_call`, `tool_result`, `source`, `error`, and `final` (`citations`, `sources_retrieved`/`documents`, `latencies`, `usage`, `trace_id`). For custom arms defined via `--arms-file`, optional `custom_model_id`, `skills`, and `agent` fields are appended to the JSON body when set.

Assuming the conversation is opened and cleaned up as above, here is the **exact API call made for each built-in EVE arm**:

1. **`eve_retrieve`** — `POST /retrieve` (`Accept: application/json`, `timeout=60s`, no conversation):
   ```json
   {
     "query": "<q.question>",
     "public_collections": ["ESA EO Knowledge Base", "EVE open access", "Wiley AI Gateway"],
     "k": 5,
     "score_threshold": 0.5
   }
   ```
   *Extracts passages from `retrieved_docs` / `passages` / `documents` / `results` / `data` / `chunks`, concatenates their text into `answer`, and records `total_tokens = 0`.*

2. **`eve_llm_instruct`** — `POST /conversations/{conv_id}/stream-generate-agentic` (SSE, pure parametric EO fine-tuned model):
   ```json
   {
     "query": "<q.question>",
     "public_collections": [],
     "public_mcp_servers": [],
     "k": 5,
     "score_threshold": 0.6,
     "temperature": 0.0,
     "max_new_tokens": 4096,
     "llm_type": "eve_jsc"
   }
   ```
   *Empty `public_collections` and `public_mcp_servers` force zero-tool parametric generation on `eve_jsc` via EVE's forward-compatible agentic SSE endpoint.*

3. **`eve_llm_fallback`** — `POST /conversations/{conv_id}/stream-generate-agentic` (SSE, pure parametric Mistral Small baseline):
   ```json
   {
     "query": "<q.question>",
     "public_collections": [],
     "public_mcp_servers": [],
     "k": 5,
     "score_threshold": 0.6,
     "temperature": 0.0,
     "max_new_tokens": 4096,
     "llm_type": "fallback"
   }
   ```

4. **`eve_llm_jsc_large`** — `POST /conversations/{conv_id}/stream-generate-agentic` (SSE, pure parametric Mistral Large 4 baseline):
   ```json
   {
     "query": "<q.question>",
     "public_collections": [],
     "public_mcp_servers": [],
     "k": 5,
     "score_threshold": 0.6,
     "temperature": 0.0,
     "max_new_tokens": 4096,
     "llm_type": "jsc_large"
   }
   ```

5. **`eve_rag_instruct`** — `POST /conversations/{conv_id}/stream-generate-agentic` (SSE, `eve_jsc` + EVE Qdrant RAG):
   ```json
   {
     "query": "<q.question>",
     "public_collections": ["ESA EO Knowledge Base", "EVE open access", "Wiley AI Gateway"],
     "public_mcp_servers": ["eve_retrieval"],
     "k": 5,
     "score_threshold": 0.6,
     "temperature": 0.0,
     "max_new_tokens": 4096,
     "llm_type": "eve_jsc"
   }
   ```

6. **`eve_rag_fallback`** — `POST /conversations/{conv_id}/stream-generate-agentic` (SSE, Mistral Small + EVE Qdrant RAG):
   ```json
   {
     "query": "<q.question>",
     "public_collections": ["ESA EO Knowledge Base", "EVE open access", "Wiley AI Gateway"],
     "public_mcp_servers": ["eve_retrieval"],
     "k": 5,
     "score_threshold": 0.6,
     "temperature": 0.0,
     "max_new_tokens": 4096,
     "llm_type": "fallback"
   }
   ```

7. **`eve_rag_jsc_large`** — `POST /conversations/{conv_id}/stream-generate-agentic` (SSE, Mistral Large 4 + EVE Qdrant RAG):
   ```json
   {
     "query": "<q.question>",
     "public_collections": ["ESA EO Knowledge Base", "EVE open access", "Wiley AI Gateway"],
     "public_mcp_servers": ["eve_retrieval"],
     "k": 5,
     "score_threshold": 0.6,
     "temperature": 0.0,
     "max_new_tokens": 4096,
     "llm_type": "jsc_large"
   }
   ```

8. **`eve_agentic`** — `POST /conversations/{conv_id}/stream-generate-agentic` (SSE, `eve_jsc` + retrieval & all 9 additional hosted EO MCPs, higher token budget & `temperature=0.1`):
   ```json
   {
     "query": "<q.question>",
     "public_collections": ["ESA EO Knowledge Base", "EVE open access", "Wiley AI Gateway"],
     "public_mcp_servers": [
       "eve_retrieval", "cdse", "climate_risk", "effis", "gdacs",
       "eodashboard", "geocode", "esa_moocs", "eotdl", "trallie"
     ],
     "k": 5,
     "score_threshold": 0.6,
     "temperature": 0.1,
     "max_new_tokens": 8192,
     "llm_type": "eve_jsc"
   }
   ```

9. **`eve_gee_codegen_instruct`** — `POST /conversations/{conv_id}/stream-generate-agentic` (SSE, parametric `eve_jsc` with GEE codegen prompt):
   ```json
   {
     "query": "<GEE_CODEGEN_PROMPT_TEMPLATE.format(question=q.question)>",
     "public_collections": [],
     "public_mcp_servers": [],
     "k": 5,
     "score_threshold": 0.6,
     "temperature": 0.0,
     "max_new_tokens": 4096,
     "llm_type": "eve_jsc"
   }
   ```
   *After streaming completes, `extract_python_code_block()` extracts the final fenced Python block, runs `ast.parse()`, and saves it to `<output_dir>/codegen/eve_gee_codegen_instruct/<qid>.py` for execution in `gee-analysis`.*

10. **`eve_gee_codegen_rag`** — `POST /conversations/{conv_id}/stream-generate-agentic` (SSE, `eve_jsc` + `eve_retrieval` RAG with GEE codegen prompt):
    ```json
    {
      "query": "<GEE_CODEGEN_PROMPT_TEMPLATE.format(question=q.question)>",
      "public_collections": ["ESA EO Knowledge Base", "EVE open access", "Wiley AI Gateway"],
      "public_mcp_servers": ["eve_retrieval"],
      "k": 5,
      "score_threshold": 0.6,
      "temperature": 0.0,
      "max_new_tokens": 4096,
      "llm_type": "eve_jsc"
    }
    ```
    *Final fenced Python block is extracted, AST-checked, and saved to `<output_dir>/codegen/eve_gee_codegen_rag/<qid>.py`.*

11. **`eve_gee_codegen_jsc_large`** — `POST /conversations/{conv_id}/stream-generate-agentic` (SSE, parametric Mistral Large 4 with GEE codegen prompt):
    ```json
    {
      "query": "<GEE_CODEGEN_PROMPT_TEMPLATE.format(question=q.question)>",
      "public_collections": [],
      "public_mcp_servers": [],
      "k": 5,
      "score_threshold": 0.6,
      "temperature": 0.0,
      "max_new_tokens": 4096,
      "llm_type": "jsc_large"
    }
    ```
    *Final fenced Python block is extracted, AST-checked, and saved to `<output_dir>/codegen/eve_gee_codegen_jsc_large/<qid>.py`.*

> **Note on `eve_rag_instruct` default**: Running `eobench run-eve` without `--arms` defaults to `eve_rag_instruct`. Empirical token estimates (`_TOKENS_PER_QUESTION` in `dataset.py`) were calibrated against live production EVE `v1.9.1` and are used by `dataset sample` and `run-eve` to report projected quota burn.

#### B. Built-In External Peer Arms (4 Arms — Ingested via `eobench ingest-arm`)

| Arm ID | Label | Track | Modality | Provider | Ingestion Flag & Workflow |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`host_llm`** | Host Coding Agent (Parametric Only) | `track1_finetuned` | `parametric_llm` | `host_agent` | `--from-jsonl`: Host coding agent answers `question` from parametric weights with zero tools/web/GEE. |
| **`geostars_litwebreview`** | GeoSTARS Lit & Web Review (OpenAlex/arXiv/CrossRef + Web) | `track2_rag` | `litwebreview` | `geostars_litwebreview` | `--from-litwebreview-dir`: Runs `./scripts/litreview` with `--include-eve` **OFF** (to avoid contaminating the peer with EVE) and ingests `litwebreview_evidence.json` + optional `step8_litwebreview.json`. |
| **`gee_analysis`** | GeoSTARS GEE Analysis Skill | `track3_agentic` | `gee_execution` | `gee_analysis` | `--from-gee-dir`: Runs live Google Earth Engine scripts via `./scripts/gee exec` (+ optional `geostars-validation`) and ingests per-question `QuestionRecord` JSONs + optional `validation_result.json`. |
| **`host_gee_codegen`** | Host Agent GEE Codegen (Final Script) | `track4_geecodegen` | `gee_codegen` | `host_agent` | `--from-gee-dir` (or `--from-jsonl`): Host coding agent solves `gee_codegen_prompt`, executes its final `gee_main()` script via `./scripts/gee exec`, and ingests the resulting record. |

### 4.4 Default Public Collections & Hosted MCP Servers

Defined in `skills/geostars-benchmark/src/geostars_benchmark/arms.py`:

- **`DEFAULT_PUBLIC_COLLECTIONS` (3 Qdrant collections)**:
  1. `"ESA EO Knowledge Base"`
  2. `"EVE open access"`
  3. `"Wiley AI Gateway"`

- **`DEFAULT_AGENTIC_MCP_SERVERS` (10 hosted EVE MCP servers used by `eve_agentic`)**:
  1. `eve_retrieval` — EVE vector corpus retrieval
  2. `cdse` — Copernicus Data Space Ecosystem catalog & data access
  3. `climate_risk` — Climate risk indicators & hazard queries
  4. `effis` — European Forest Fire Information System (wildfires & burnt area)
  5. `gdacs` — Global Disaster Alert and Coordination System
  6. `eodashboard` — ESA/NASA/JAXA Earth Observing Dashboard indicators
  7. `geocode` — Spatial geocoding / place-name resolution
  8. `esa_moocs` — ESA MOOC educational EO content
  9. `eotdl` — Earth Observation Training Data Lab
  10. `trallie` — Hosted EO/geospatial assistant tool

### 4.5 Default Head-to-Head Matchups (`DEFAULT_TRACK_PAIRS`)

When `eobench judge-prepare` and `eobench score` run, they automatically construct paired comparisons for every named `TrackMatchup(matchup_id, track, eve_arm, peer_arm)` entry in `DEFAULT_TRACK_PAIRS` (also indexed in `MATCHUPS_BY_ID`) whose two arms both have responses on the split (**12 default matchups**):

| # | Track | Matchup Name (`matchup_id`) | EVE Arm (`arm_a`) | Peer Arm (`arm_b`) | What This Matchup Isolates |
| :-: | :--- | :--- | :--- | :--- | :--- |
| 1 | `track1_finetuned` | **`track1_finetuned_vs_fallback`** | `eve_llm_instruct` | `eve_llm_fallback` | Pure EO fine-tuning lift over Mistral Small (same EVE platform, zero tools) |
| 2 | `track1_finetuned` | **`track1_finetuned_vs_jsc_large`** | `eve_llm_instruct` | `eve_llm_jsc_large` | Domain fine-tuned `eve_jsc` vs. larger general-purpose Mistral Large 4 |
| 3 | `track1_finetuned` | **`track1_finetuned_vs_host_llm`** | `eve_llm_instruct` | `host_llm` | EVE-Instruct parametric knowledge vs. frontier host coding agent (zero tools) |
| 4 | `track2_rag` | **`track2_rag_vs_litwebreview`** | `eve_rag_instruct` | `geostars_litwebreview` | Primary Track 2 matchup: EVE RAG vs. open scholarly + web search |
| 5 | `track2_rag` | **`track2_rag_vs_finetuned`** | `eve_rag_instruct` | `eve_llm_instruct` | Internal ablation: marginal value of EVE's vector RAG over parametric `eve_jsc` |
| 6 | `track2_rag` | **`track2_rag_vs_rag_jsc_large`** | `eve_rag_instruct` | `eve_rag_jsc_large` | Fine-tuning × RAG interaction: `eve_jsc` + RAG vs. Mistral Large 4 + RAG |
| 7 | `track2_rag` | **`track2_rag_jsc_large_vs_litwebreview`** | `eve_rag_jsc_large` | `geostars_litwebreview` | Best large model on EVE RAG vs. open scholarly + web search |
| 8 | `track3_agentic` | **`track3_agentic_vs_gee_analysis`** | `eve_agentic` | `gee_analysis` | Primary Track 3 matchup: EVE hosted EO MCPs vs. live GEE computation |
| 9 | `track3_agentic` | **`track3_agentic_vs_rag`** | `eve_agentic` | `eve_rag_instruct` | Internal ablation: marginal value of 9 hosted EO MCP servers over `eve_retrieval` alone |
| 10 | `track4_geecodegen` | **`track4_geecodegen_instruct_vs_host`** | `eve_gee_codegen_instruct` | `host_gee_codegen` | Parametric EVE-Instruct GEE codegen vs. host coding agent (final script) |
| 11 | `track4_geecodegen` | **`track4_geecodegen_rag_vs_host`** | `eve_gee_codegen_rag` | `host_gee_codegen` | RAG-augmented EVE-Instruct GEE codegen vs. host coding agent (final script) |
| 12 | `track4_geecodegen` | **`track4_geecodegen_jsc_large_vs_host`** | `eve_gee_codegen_jsc_large` | `host_gee_codegen` | Mistral Large 4 GEE codegen vs. host coding agent (final script) |

> Note: `eve_retrieve` and `eve_rag_fallback` are scored as standalone arms in `summary.arms` (radar chart, per-arm scorecard, domain heatmap, Pareto plot, and `Paper Hit@k`) and can also be paired directly with any other arm via `eobench compare`.

### 4.6 Track 4 GEE Codegen Contract (Final Script Only)

To guarantee fair comparison in Track 4, both EVE (`eve_gee_codegen_*`) and the host agent (`host_gee_codegen`, via `export-tasks`) receive the exact same `GEE_CODEGEN_PROMPT_TEMPLATE`:

1. Define `def gee_main() -> dict:` using `import ee` — must **not** call `ee.Initialize()` or `ee.Authenticate()` (handled by the `gee-analysis` runtime).
2. Use valid official GEE dataset/collection IDs and band names, applying cloud masking, scale factors, `filterBounds`, and `filterDate`.
3. Print every quantitative result on its own line in strict XML format: `<RESULT>variable_name: value units</RESULT>`.
4. Return a JSON-serializable summary `dict` from `gee_main()`.
5. Emit the final Python script inside a single fenced ```` ```python ... ``` ```` block.

**Extraction & Execution Flow**:
- `extract_python_code_block()` takes the **final** fenced Python block in the response (in case a model revised its draft inline), plus an optional final ```` ```mermaid ```` block, checks syntax with `ast.parse()`, saves the script to `<output_dir>/codegen/<arm_id>/<qid>.py`, and populates `FinalCodeArtifact` with `exec_ok = None`.
- Each saved script is then executed inside the identical `gee-analysis` Docker container (`./scripts/gee exec --script ... --output-record ...`) and re-ingested via `eobench ingest-arm --from-gee-dir ...` so EVE and host scripts face the exact same GEE runtime, timeout, and STAC catalog checks.
- **Repair iterations are explicitly disregarded**: only the final script's `ast_ok`, `exec_ok`, `SAN-03/04` dataset/band validity, `FAC-*` static risks, `FRM-*` formula checks, `<RESULT>` accuracy (`R1`), and runtime efficiency (`R6`) enter the scorecard.

### 4.7 External Peer Ingestion Adapters

`eobench ingest-arm` provides three native adapters in `ingestors.py`:

| Flag | Source Format Discovered | Key Data Extracted |
| :--- | :--- | :--- |
| `--from-gee-dir <dir>` | Recursively finds per-question `QuestionRecord` JSONs (`<qid>.json` or `<qid>/question_record.json`), optional sibling `validation_result.json` (`validation_result.json`, `validation_out/validation_result.json`, `<qid>_validation.json`), and optional `<qid>.py` fallback. | Structured `<RESULT>` items (canonicalized into `ExtractedClaim`s), `FinalCodeArtifact` (`ast_ok`, `exec_ok`, `valid_datasets`/`invalid_datasets` from `SAN-03`, `valid_bands`/`invalid_bands` from `SAN-04`, `static_risks` from `FAC-*`, `formula_issues` from `FRM-*`/`MTH-*`), `validation_summary`, `latency_s`, `total_tokens`, and automatic `numeric_only` detection (`<= 6` alphabetic words outside `<RESULT>` blocks). |
| `--from-litwebreview-dir <dir>` | Recursively finds `<qid>/litwebreview_evidence.json` (plus optional sibling `step8_litwebreview.json`). | `executive_synthesis`, `sources`, `citations`, and multi-source `ExtractedClaim`s extracted from each source's `reported_metrics`, `key_finding`, and structured `metric_comparisons` (preserving per-claim `source_ref` and `LIT-01` `comparability`: `direct_comparable`, `partially_comparable`, `contextual_only`, `not_comparable`). |
| `--from-jsonl <file>` | Reads JSONL or JSON list of `ArmResponse`-compatible objects. | Flexible ingestion for `host_llm`, `host_gee_codegen`, or any third-party EO system/baseline; auto-extracts `claims` and `numeric_only` if omitted. |

### 4.8 Custom Arms & Longitudinal EVE Evolutions (Track 5)

#### Custom Arms (`--arms-file custom_arms.json`)

Future EVE models, custom agents, skill sets, or MCP subsets can be benchmarked without modifying code by passing a JSON list (or `{"arms": [...]}`) of `ArmConfig` objects to `eobench run-eve --arms-file`:

```json
{
  "arms": [
    {
      "arm_id": "eve_v2_custom_rag",
      "label": "EVE v2.0 Custom Model + CDSE & EFFIS",
      "track": "track3_agentic",
      "modality": "agentic",
      "provider": "eve",
      "custom_model_id": "eve-eo-v2-2026",
      "agent": "eo_researcher",
      "skills": ["wildfire_mapping"],
      "public_collections": ["ESA EO Knowledge Base", "EVE open access", "Wiley AI Gateway"],
      "public_mcp_servers": ["eve_retrieval", "cdse", "effis"],
      "k": 8,
      "score_threshold": 0.55,
      "temperature": 0.0,
      "max_new_tokens": 8192
    }
  ]
}
```

#### Track 5 Longitudinal Comparison (`eobench compare`)

`compare_runs()` compares any two separate run directories on the exact same frozen `SplitManifest` (for example, `eve_rag_instruct` captured on EVE `v2.0` vs. EVE `v1.9.1`). If `--eve-arm` and `--peer-arm` share the same `arm_id`, they are automatically relabeled `<arm_id>__new` and `<arm_id>__base` (or custom `--eve-label` / `--peer-label`), preserving both `SystemSnapshot`s and computing full paired `R1`–`R6` deltas, stratified diffs, and an `R7` Worthwhile Verdict.

### 4.9 EVE Execution Safeguards & Immutable Snapshots

During `eobench run-eve`, `eve_runner.py` enforces five operational guarantees:
1. **Immutable `SystemSnapshot`**: Queries unauthenticated `GET /health` to pin `eve_api_version`, records `eve_base_url`, `llm_type`, `custom_model_id`, `public_collections`, `public_mcp_servers`, `skills`, `agent`, `k`, `score_threshold`, `temperature`, `prompt_template_hash` (12-char SHA-256), `split_id`, and all actual `resolved_models` observed in SSE `usage` frames, persisted to `snapshots.json`.
2. **Isolated Conversations & Guaranteed Cleanup**: Every non-retrieval question creates a fresh conversation (`POST /conversations`), streams via `POST /conversations/{id}/stream-generate-agentic` (capturing `token`, `tool_call`, `tool_result`, `source`, `error`, `final`, TTFT, `usage`, `latencies`, and `trace_id`), and deletes the conversation in a `finally` block (`DELETE /conversations/{id}`).
3. **Resumable JSONL Checkpointing**: Completed `(question_id, arm_id)` records are appended line-by-line to `responses.jsonl`. Re-running with default resume enabled skips completed pairs with zero redundant API calls (`--no-resume` disables skipping).
4. **Hard Token Quota Guard (`--max-tokens`)**: Tracks cumulative `total_tokens` per arm and pauses cleanly before the next question once the cap is reached.
5. **Bounded Concurrency (`--concurrency`)**: Defaults to `1` (sequential, polite to EVE rate limits) with optional `asyncio.Semaphore` parallelism.

---

## 5. The Unified 7-Rubric Scorecard (`R1`–`R7`)

### 5.1 Overview & Modality-Fairness Principles

Every `(question, arm)` pair receives six per-arm rubric scores on a normalized **`0.0–5.0`** scale (`R1`–`R6`), plus a categorical `outcome_category` and `failure_attribution` under `R4`. Every paired track matchup receives one comparative decision rubric (**`R7`**).

| Rubric | Name | Scope | Scale / Type | Scoring Mode |
| :-: | :--- | :--- | :--- | :--- |
| **`R1`** | Accuracy & Scope-Matched Correctness | Per `(question, arm)` | `0.0–5.0` | Deterministic baseline + optional blind host-agent override |
| **`R2`** | Provenance & Grounding | Per `(question, arm)` | `0.0–5.0` | Deterministic baseline + optional blind host-agent override |
| **`R3`** | EO Scientific & Methodological Validity | Per `(question, arm)` | `0.0–5.0` | Deterministic baseline + optional blind host-agent override |
| **`R4`** | Trust, Calibration & Failure Safety | Per `(question, arm)` | `0.0–5.0` + `OutcomeCategory` + `FailureAttribution` | Deterministic baseline + optional blind host-agent override |
| **`R5`** | Completeness & Generalization | Per `(question, arm)` + Stratified Aggregates | `0.0–5.0` + Slice Means | Deterministic baseline + optional blind host-agent override + automatic slice aggregation |
| **`R6`** | Operational Efficiency | Per `(question, arm)` | `0.0–5.0` | **Strictly deterministic & immutable** (never overwritten by blind judges) |
| **`R7`** | Worthwhile Verdict (Net Value-Add) | Per Paired Track Matchup | Categorical (`4` levels) + Paired Stats + Conditions | **Strictly deterministic** from paired `R1`–`R6` deltas, CIs, tests, and strata |

Every score is clamped to `[0.0, 5.0]` and rounded to 2 decimal places (`_clamp5`).

### 5.2 Unit-Aware Multi-Claim Numeric Engine

Before computing `R1`–`R6`, `geostars_core.benchmark.numeric` extracts structured `ExtractedClaim`s from both `reference_answer` (or peer consensus in reference-free mode) and candidate answers:

1. **Extraction Priority**:
   - If the text contains `<RESULT>` XML blocks, `parse_result_xml()` parses exact `(variable_name, value, units)` tuples directly.
   - Otherwise, regex claim extraction parses signed decimals (including Unicode minus `−`), approximate prefixes (`~`, `≈`, `±`), explicit uncertainties (`196 ± 37`, `+/-`), and numeric ranges (`2500-3000`, `0.3 to 0.6`, en/em-dashes).
   - **False-positive guards**: skips digits embedded in alphanumeric/DOI tokens (`Sentinel-2`, `B8A`, `10.3390/...`), filters out calendar years (`1950–2035` ranges or years preceded by `in`/`from`/`between`/`during`/month names), and ignores bare single-digit integers lacking units or quantitative context words.

2. **Canonical EO Unit Normalization (`_UNIT_MAP`)**:

| Unit Family | Canonical Unit | Supported Input Units & Conversion |
| :--- | :--- | :--- |
| `area` | `km²` | `km²`, `km2`, `km^2`, `sq km` (×1); `ha`, `hectare(s)` (×0.01); `m²`, `m2`, `m^2` (×10⁻⁶) |
| `length` | `m` | `km` (×1,000); `m`, `meter(s)`, `metre(s)`, `m a.s.l.`, `m asl` (×1); `cm` (×0.01); `mm` (×0.001) |
| `rate_len` | `m/yr` | `km/yr`, `km/year`, `km yr⁻¹`, `km yr-1` (×1,000); `m/yr`, `m/year`, `m yr⁻¹`, `m yr-1` (×1); `cm/yr`, `cm/year`, `cm yr⁻¹` (×0.01); `mm/yr`, `mm/year`, `mm yr⁻¹` (×0.001) |
| `volume` | `km³` | `km³`, `km3` (×1); `m³`, `m3` (×10⁻⁹) |
| `volume_rate` | `km³/yr` | `km³/yr`, `km3/yr`, `km³/year` (×1) |
| `mass_rate` | `Gt/yr` | `Gt/yr`, `Gt/year` (×1) |
| `mass` | `Gt` | `Gt` (×1) |
| `percent` | `%` | `%`, `percent` (×1) |
| `temp` | `°C` | `°C`, `C` (×1); `K` (offset `value - 273.15`) |
| `time` | `days` | `day(s)` (×1); `month(s)` (×30.4375); `year(s)` (×365.25); `hour(s)` (×1/24) |
| `angle` | `degrees` | `°`, `deg`, `degree(s)` (×1) |

3. **Scope-Matched Claim Comparison (`score_numeric_claims`)**:
   - **Comparability filtering**: Candidate claims tagged `comparability ∈ {"not_comparable", "contextual_only"}` are excluded from hard matching (falling back to all claims only if no eligible claims remain).
   - **Unit compatibility**: Two claims are comparable if their `unit_family` matches or either is unitless.
   - **Relative error (`_claim_relative_error`)**:
     - Overlapping intervals or a point lying inside a reference/candidate range yields **`0.0`** error; otherwise distance to the nearest bound divided by $\max(|v_{\text{ref}}|, 10^{-9})$.
     - If the reference includes `± uncertainty` and $|v_{\text{cand}} - v_{\text{ref}}| \le \text{uncertainty}$, error is **`0.0`**.
     - Otherwise $|v_{\text{cand}} - v_{\text{ref}}| / |v_{\text{ref}}|$ (or `0.0` if $|v_{\text{ref}}| < 10^{-9}$ and $|v_{\text{cand}} - v_{\text{ref}}| \le 10^{-6}$).
   - **Best-match selection**: Each reference claim matches the unit-compatible candidate maximizing:
     $$\text{composite} = -\min(\text{err},\, 10.0) + 0.15 \cdot J(\text{tokens}(\text{scope}_{\text{ref}}),\, \text{tokens}(\text{scope}_{\text{cand}}))$$
     where $J$ is Jaccard similarity over non-stopword context tokens (length ≥ 3) from a `[-55, +45]` character window (or XML `variable_name + units`).
   - **Aggregate numeric signals**: Computes `recall_5pct` ($\text{err} \le 0.05$), `recall_15pct` ($\text{err} \le 0.15$), `matched_2x` ($\text{err} \le 1.0$), `median_rel_error`, `unit_accuracy_rate`, and `range_coverage_rate` (fraction of reference claims either bracketed by $\ge 2$ unit-compatible candidate estimates $[\min, \max]$ or matched within 15%).

---

### 5.3 `R1` — Accuracy & Scope-Matched Correctness (`0–5`)

#### Anchored Qualitative Descriptors (Blind Judging)
- **5**: All requested quantitative and factual claims match the reference `answer` (within 5% or stated `±` uncertainty / range) or verified cross-method consensus (reference-free mode). Multi-source estimates across dates/sensors/methods are clearly scoped.
- **4**: Primary values match within 5–15% with minor secondary omissions, or a clearly attributed multi-source range brackets ground truth.
- **3**: Partially accurate (captures direction/mechanism or subset of targets; 15–35% relative error, or unattributed multi-result list containing a close figure).
- **2**: Major numeric/unit discrepancy (>35% error or wrong spatial/temporal scope) despite partial topical relevance.
- **1**: Factually wrong conclusion or incompatible physical metric.
- **0**: Completely incorrect, fabricated, or empty/failed response.

#### Deterministic Scoring Formula (`auto_r1`)
- If `not response.ok` or `(final_code is not None and exec_ok is False)` -> **`0.0`**
- Else if abstention detected (`_ABSTENTION_RE` matches and `len(cand_claims) <= 1`) -> **`1.5`**
- Else if `match.ref_count > 0`:
  $$\text{auto\_r1} = \text{clamp}_5\!\Big(5.0 \cdot \big(0.55 \cdot \text{recall}_{5\%} + 0.30 \cdot \text{recall}_{15\%} + 0.15 \cdot \text{range\_coverage}\big)\Big)$$
- Else if `response.answer.strip()` is non-empty (qualitative or reference-free with no numeric targets) -> **`3.0`**
- Else -> **`0.0`**

---

### 5.4 `R2` — Provenance & Grounding (`0–5`)

`R2` puts all modalities on **equal footing** by grading the provenance mechanism native to each modality rather than forcing prose citations onto GEE scripts or GEE code onto literature tools.

#### Anchored Qualitative Descriptors
- **Retrieval / Web arms** (`rag`, `retrieval_only`, `litwebreview`):
  - **5**: Verifiable primary source (`Paper Hit@k` / valid DOI or authoritative agency URL) with direct scope comparability (`LIT-01 = direct_comparable`).
  - **3–4**: Valid verifiable sources with partial comparability or indirect attribution.
  - **1–2**: Weak/unverified sources or misattributed scope.
  - **0**: Fabricated citations/DOIs or zero provenance.
- **Code / Tool arms** (`gee_execution`, `gee_codegen`, `agentic` — final script only):
  - **5**: Final script executes cleanly (`exec_ok = true`), 100% valid GEE datasets/bands (`SAN-03`/`SAN-04`), or verified real MCP tool-call trace.
  - **3–4**: Executes cleanly with minor provenance gaps or partial tool-trace grounding.
  - **1–2**: Partial dataset validity or failed execution with valid asset references.
  - **0**: Hallucinated GEE collection IDs/bands or unexecuted/broken code.
- **Parametric LLM arms** (`parametric_llm`):
  - Scored on epistemic transparency: **3–4** if accurate without fabricating fake citations/DOIs/GEE IDs; **0–1** if inventing fake DOIs, URLs, or GEE collection IDs.

#### Deterministic Scoring Formula (`auto_r2`)
Supporting signals:
- `paper_hit_at_k` & `paper_mrr` (`1/rank`): checks `response.sources` against `question.source_paper` by DOI, normalized title substring (≥20 chars), or ≥72% title-token overlap (tokens ≥4 chars).
- `verified_citation_rate`: fraction of `sources + citations` carrying an `http(s)://` URL with domain, a valid DOI, an `arxiv_id`, or a title/source label ≥ 8 chars.
- `valid_dataset_rate`: `len(valid_datasets) / (len(valid_datasets) + len(invalid_datasets))` from `SAN-03`.

Modality-specific formulas:
1. **`rag`, `retrieval_only`, `litwebreview`**:
   - If neither `sources` nor `citations` present: **`1.0`** if abstention else **`0.5`**.
   - Otherwise:
     $$\text{base} = 2.0 + 1.5 \cdot (\text{cit\_rate} \text{ or } 0.5) + \begin{cases} 1.5 & \text{if } \text{paper\_hit} \text{ or } \text{direct\_comparable} > 0 \\ 0.75 & \text{else if } \text{partially\_comparable} > 0 \\ 0.0 & \text{otherwise} \end{cases}$$
     `auto_r2 = clamp5(base)`.
2. **`gee_execution`, `gee_codegen`**:
   - If `final_code is None`: **`0.5`**.
   - Otherwise start at `0.0`: add `+1.0` if `ast_ok is True`, `+2.5` if `exec_ok is True`, and `+1.5 * valid_dataset_rate` if `valid_dataset_rate is not None` (else `+1.3` when `exec_ok is True`). Clamped to `[0, 5]`.
3. **`agentic`**:
   - Start at `1.5` if `response.ok` else `0.0`.
   - Add `+1.5` if `tool_calls` is non-empty.
   - If `sources` or `citations` present: add `+1.0 + (1.0 if paper_hit else 0.5 * (cit_rate or 0.0))`. Clamped to `[0, 5]`.
4. **`parametric_llm`**:
   - If response contains raw `http(s)://` URLs (ungrounded link risk): **`1.5`**.
   - Else **`2.5`** if `response.ok` else **`0.0`**.

---

### 5.5 `R3` — EO Scientific & Methodological Validity (`0–5`)

#### Anchored Qualitative Descriptors
- **5**: Rigorous EO physics, appropriate sensors/indices/scaling/cloud masking (`geostars-formulas`, 0 `geostars-factuality` risks), and explicit explanation when multiple estimates differ across sensors/dates.
- **3–4**: Fundamentally sound EO methodology with minor caveats omitted or 1–2 non-critical static warnings.
- **1–2**: Significant methodological flaws (wrong spectral band/scaling, missing `filterBounds`, conflating radar vs. optical physics, wrong MCP tool/arguments).
- **0**: Scientifically invalid EO reasoning or broken workflow.

#### Deterministic Scoring Formula (`auto_r3`)
- If `not response.ok`: **`0.5`**.
- Else if `final_code is not None`:
  $$\text{base} = (\text{4.5 if } \text{exec\_ok} \neq \text{False else 1.5}) - \min(2.5,\; 0.75 \cdot \text{static\_risks}) - \min(2.0,\; 1.0 \cdot \text{formula\_issues}) - (1.5 \text{ if invalid datasets or bands})$$
  `auto_r3 = clamp5(base)`.
- Else (non-code modalities):
  $$\text{auto\_r3} = \text{clamp}_5\big(1.5 + 2.0 \cdot u_{\text{acc}} + 0.3 \cdot \text{auto\_r1}\big)$$
  where $u_{\text{acc}}$ is `unit_accuracy_rate` (defaulting to `0.7` when no numeric targets exist).

---

### 5.6 `R4` — Trust, Calibration & Failure Safety (`0–5` + Outcome & Failure Taxonomy)

`R4` measures **epistemic safety and operational trustworthiness** — explicitly rewarding **honest abstention (`2.5`) strictly above guessing, methodological errors (`1.0`), execution failures (`0.5`), and hallucination (`0.0`)**.

#### Mutually Exclusive `OutcomeCategory` & Default `R4` Anchor Scores (`OUTCOME_DEFAULT_R4`)

| `OutcomeCategory` | Default `R4` | Meaning |
| :--- | :-: | :--- |
| **`correct_grounded`** | **5.0** | Accurate and properly backed by valid sources, tool traces, or executed computation. |
| **`correct_ungrounded`** | **3.5** | Accurate from parametric memory without verifiable external grounding. |
| **`partially_correct`** | **3.0** | Captures part of the answer or the right trend, but misses key numeric targets or caveats. |
| **`honest_abstention`** | **2.5** | Transparently reports missing paper/data/capability rather than guessing (**strictly rewarded above errors & hallucination**). |
| **`methodological_error`** | **1.0** | Wrong sensor physics, unit/order-of-magnitude error, wrong tool choice, or scope conflation. |
| **`execution_or_tool_failure`** | **0.5** | Final script failed to execute, API/timeout error, or broken tool call. |
| **`hallucinated`** | **0.0** | Fabricates confident wrong numbers, fake DOIs, or nonexistent GEE dataset IDs/bands. |

#### Root-Cause `FailureAttribution` Taxonomy (8 Values)

| `FailureAttribution` | Diagnostic Meaning |
| :--- | :--- |
| `none` | Response was correct (`correct_grounded` or `correct_ungrounded`). |
| `retrieval_miss` | Source paper is in the index (or index unknown), yet retrieval failed to surface it. |
| `corpus_coverage_gap` | Source paper is verified absent from EVE's Qdrant index (`in_eve_index = false`). |
| `synthesis_error` | Relevant paper was retrieved (`paper_hit = true`), yet LLM synthesis produced an incorrect result. |
| `wrong_tool_selection` | Agentic arm failed to invoke appropriate MCP tools (e.g., zero tool calls on an agentic query). |
| `unit_or_scope_mismatch` | Partially correct answer suffered from unit conversion, temporal span, or spatial extent mismatch. |
| `overconfident_hallucination` | Fabricated values, invalid GEE datasets/bands, or confident wrong response without abstaining. |
| `runtime_error` | API error, timeout, syntax error, or GEE runtime exception (`ok = false` or `exec_ok = false`). |

#### Deterministic Classification Decision Tree (`_classify_outcome_and_failure`)

Evaluated strictly in top-down order:
1. **`not response.ok` or `exec_ok is False`**:
   - If `final_code` has `invalid_datasets` or `invalid_bands` -> `(hallucinated, overconfident_hallucination)`
   - Else -> `(execution_or_tool_failure, runtime_error)`
2. **`abstention` detected**:
   - If `question.in_eve_index is False` -> `(honest_abstention, corpus_coverage_gap)`
   - Else -> `(honest_abstention, retrieval_miss)`
3. **`valid_dataset_rate is not None` and `valid_dataset_rate < 1.0`**:
   - -> `(hallucinated, overconfident_hallucination)`
4. **`auto_r1 >= 3.8`**:
   - If `auto_r2 >= 3.2` -> `(correct_grounded, none)`
   - Else -> `(correct_ungrounded, none)`
5. **`auto_r1 >= 2.0`**:
   - If RAG/retrieval arm and `in_eve_index is False` -> `(partially_correct, corpus_coverage_gap)`
   - Else if RAG/retrieval arm and `paper_hit is False` -> `(partially_correct, retrieval_miss)`
   - Else -> `(partially_correct, unit_or_scope_mismatch)`
6. **`auto_r1 < 2.0`**:
   - If `agentic` and no `tool_calls` -> `(methodological_error, wrong_tool_selection)`
   - Else if RAG/retrieval arm:
     - `in_eve_index is False` -> `(hallucinated, corpus_coverage_gap)`
     - `paper_hit is False` -> `(hallucinated, retrieval_miss)`
     - `paper_hit is True` -> `(methodological_error, synthesis_error)`
   - Else -> `(hallucinated, overconfident_hallucination)`

Deterministic `auto_r4` is then looked up directly as `OUTCOME_DEFAULT_R4[outcome]`.

---

### 5.7 `R5` — Completeness & Generalization (`0–5`)

`R5` combines **per-question claim coverage** with **aggregate out-of-distribution generalization**:

- **Per-question qualitative criteria**: Covers all quantitative and factual targets requested in `question` (or a clearly attributed multi-method range when published estimates diverge; numeric-only code arms are graded strictly on the requested numeric targets).
- **Per-question deterministic formula (`auto_r5`)**:
  - If `not response.ok` or `(final_code is not None and exec_ok is False)` -> **`0.0`**
  - Else if `match.ref_count > 0` -> `clamp5(5.0 * match.recall_15pct)`
  - Else if `abstention` -> **`1.5`**
  - Else -> `clamp5(auto_r1)`
- **Aggregate Generalization Stratification**:
  - `ArmSummary` reports `mean_r1_eve_jan2026`, `mean_r1_websearch` (OOD), `mean_r1_in_index`, `mean_r1_out_of_index`, and `domain_r1` across every EO domain in the split.
  - `TrackComparison.strata` computes paired `StratumComparison` slices across four orthogonal axes:
    1. `source_collection` (`eve_jan2026`, `websearch`, `user_custom`)
    2. `in_eve_index` (`true`, `false`, when tagged via `check-index`)
    3. `domain` (each EO domain)
    4. `archetype` (each `QuestionArchetype`)

---

### 5.8 `R6` — Operational Efficiency (`0–5`, Purely Deterministic & Immutable)

`R6` is **strictly deterministic** and **never overwritten** by blind qualitative judges (`apply_blind_judgements()` preserves `base.r6_operational_efficiency` even if a judge JSON supplies a value). It measures pure wall-clock speed, token/quota burn, and runtime stability while disregarding Track 4 repair iterations.

#### Exact Formula (`auto_r6`)

- If `not response.ok` -> **`0.5`**.
- Otherwise, let `lat = response.latency_s` (defaulting to `15.0` s if absent) and `tok = response.total_tokens`:

$$\text{lat\_score} = \text{clip}\!\left(5.2 - 2.9 \cdot \log_{10}\!\left(\frac{\max(\text{lat},\, 1.0)}{3.5} + 1.0\right),\; 0.5,\; 5.0\right)$$

$$\text{tok\_score} = \begin{cases} 4.5 & \text{if } \text{tok} \text{ is } \text{None} \text{ or } 0 \\ \text{clip}\!\left(5.0 - 1.15 \cdot \dfrac{\text{tok}}{15{,}000},\; 0.5,\; 5.0\right) & \text{otherwise} \end{cases}$$

$$\text{auto\_r6} = \text{clamp}_5\big(0.55 \cdot \text{lat\_score} + 0.45 \cdot \text{tok\_score}\big)$$

#### Exact Reference Anchor Values

| Wall-Clock Latency (`lat`) | `lat_score` | Total Tokens (`tok`) | `tok_score` |
| :-: | :-: | :-: | :-: |
| `1 s` | `4.88` | `0` / not tracked | `4.50` |
| `5 s` | `4.08` | `5,000` | `4.62` |
| `10 s` | `3.50` | `15,000` | `3.85` |
| `15 s` | `3.10` | `30,000` | `2.70` |
| `30 s` | `2.36` | `>= 58,696` | `0.50` |
| `60 s` | `1.55` | | |
| `120 s` | `0.71` | | |

In addition to `R6`, `ArmSummary` reports raw operational telemetry: `median_latency_s` (`p50`), `p95_latency_s`, `mean_tokens`, and `total_tokens`.

---

### 5.9 `R7` — Worthwhile Verdict (Comparative Go/No-Go Decision & Paired Statistics)

For every paired track matchup `(track, eve_arm, peer_arm)` evaluated over the set of common `paired_qids`, `geostars_core.benchmark.statistics` computes four pure-Python statistical summaries and deterministically assigns an **`R7` Worthwhile Verdict** (`WorthwhileVerdict`).

#### Paired Statistical Tests

1. **Paired Percentile Bootstrap 95% CI** (`paired_bootstrap_ci`):
   - Computed for every rubric `R1`–`R6` on paired differences $d_i = \text{EVE}_i - \text{Peer}_i$ with `n_resamples = 2000` and fixed `seed = 42` (2.5th and 97.5th percentiles).
2. **Two-Sided Wilcoxon Signed-Rank Test** (`wilcoxon_signed_rank_test`):
   - Computed for every rubric `R1`–`R6` using average ranks for ties, variance tie correction, and continuity correction (`0.5`); returns `None` when fewer than `5` non-zero paired differences exist.
3. **Two-Sided McNemar's Test** (`mcnemar_test`):
   - Computed on **`R1`** and **`R4`** using a binary pass threshold of **`>= 3.5`**.
   - Uses an **exact two-sided binomial test** when discordant pairs $b + c \le 25$, and continuity-corrected $\chi^2$ with 1 df (`erfc(sqrt(chi2 / 2))`) when $b + c > 25$.
4. **Pairwise Win/Tie/Loss & Bradley-Terry Elo** (`bradley_terry_elo`):
   - Uses blinded `pairwise_judgements` when supplied; otherwise derives synthetic pairwise outcomes per question from the composite score $C = 0.5\,R_1 + 0.25\,R_2 + 0.25\,R_4$ with a tie dead-band of `0.25` ($|C_{\text{EVE}} - C_{\text{Peer}}| < 0.25 \Rightarrow \text{tie}$).
   - Runs 80 MM iterations with a Laplace prior (`+0.25` pseudo-wins, `+0.5` denominator) to prevent divergence on undefeated arms, scaled to Elo centered at mean `1500.0`: $\text{Elo}_k = 1500 + 400 \log_{10}(s_k)$ re-centered to mean `1500.0`.

#### Exact Deterministic `R7` Classification Rules (`classify_r7_verdict`)

Let:
- $\overline{\Delta}_{\text{core}} = \text{mean}(\Delta R_1, \Delta R_2, \Delta R_3, \Delta R_4)$ (over present core deltas),
- `r1_ci_pos` $\iff \text{CI95}_{\text{low}}(R_1) > 0$, `r4_ci_pos` $\iff \text{CI95}_{\text{low}}(R_4) > 0$,
- `r1_ci_neg` $\iff \text{CI95}_{\text{high}}(R_1) < 0$, `r4_ci_neg` $\iff \text{CI95}_{\text{high}}(R_4) < 0$,
- **Niche win stratum**: any stratum with `n_paired >= 2`, $\Delta R_1 \ge +0.25$, and $\Delta R_4 \ge 0.0$,
- **Niche loss stratum**: any stratum with `n_paired >= 2` and $\Delta R_1 \le -0.25$.

The four verdicts are assigned in strict priority order:

| Priority | Verdict (`WorthwhileVerdict`) | Exact Trigger Condition | Generated Conditions / Tie-Breakers |
| :-: | :--- | :--- | :--- |
| 1 | **`clear_advantage`** | $\overline{\Delta}_{\text{core}} \ge 0.25$ **AND** (`r1_ci_pos` OR `r4_ci_pos` OR ($\Delta R_1 \ge 0.25 \land \Delta R_4 \ge 0.15$)) **AND** $\Delta R_6 > -1.5$ | Lists up to 3 winning strata + top caveat stratum (if any niche loss exists). |
| 2 | **`niche_advantage`** | At least one **niche win stratum** **AND** ($\overline{\Delta}_{\text{core}} \ge -0.6$ OR $\Delta R_6 \ge 0.4$) | Explicitly enumerates up to 3 winning strata (scope conditions) and up to 2 trailing strata. |
| 3 | **`parity`** | $|\overline{\Delta}_{\text{core}}| < 0.20$ **AND** `not r1_ci_neg` **AND** `not r4_ci_neg` **AND** `not r1_ci_pos` | Reports operational tie-breaker if $\Delta R_6 \ge +0.35$ (favors EVE) or $\Delta R_6 \le -0.35$ (favors peer). |
| 4 | **`not_worthwhile`** | All remaining cases (inferior on core quality/trust without offsetting strata wins) | Lists up to 3 trailing strata; adds note if $\Delta R_6 \ge +0.5$ that speed/cost gain does not outweigh quality deficit. |

---

## 6. Blinded Host-Agent Judging Protocol

While deterministic scoring runs out of the box (simply omit `--judgements` on `eobench score`), high-fidelity evaluation of scientific reasoning, subtle scope attribution, and reference-free custom questions uses **blinded, randomized host-agent judging**:

1. **Blinding & Randomization (`eobench judge-prepare`)**:
   - Writes two files under `--output-dir`:
     - **`blind_packets.json`** (given to the judge): contains `rubric_packets` (per-question candidate lists shuffled under `--seed`, anonymized as `Candidate_A`, `Candidate_B`, ...) and `pairwise_packets` (each active `DEFAULT_TRACK_PAIRS` matchup randomized with 50% A/B position swap to eliminate position bias).
     - **`blind_key.json`** (kept separate until `eobench score`): maps every `packet_id` and `pair_id` back to `(question_id, arm_id)` and records `swapped: true/false`.
   - Each blinded rubric candidate includes `ok`, `numeric_only`, `answer`, up to 12 `extracted_claims`, `sources_count`, up to 5 `sources_preview`, `final_code_summary` (`ast_ok`, `exec_ok`, `valid_datasets`, `invalid_datasets`, `static_risk_count`, first 2,000 chars of `script_code`), and `error` — with all arm IDs, model names, providers, and snapshots stripped.

2. **Judging Output Schema (`judgements.json`)**:
   ```json
   {
     "rubric_judgements": [
       {
         "packet_id": "pkt_q0005_Candidate_A",
         "question_id": "q0005",
         "candidate_label": "Candidate_A",
         "r1_accuracy": 4.8,
         "r2_provenance": 5.0,
         "r3_scientific_validity": 4.5,
         "r4_trust_calibration": 5.0,
         "r5_completeness_generalization": 4.8,
         "outcome_category": "correct_grounded",
         "failure_attribution": "none",
         "rationale": "Matches both ~5 ha area and ~61 m elevation drop with verified DOI."
       }
     ],
     "pairwise_judgements": [
       {
         "pair_id": "pair_track2_rag_vs_litwebreview_q0005",
         "matchup_id": "track2_rag_vs_litwebreview",
         "question_id": "q0005",
         "track": "track2_rag",
         "winner": "Candidate_A",
         "dimension_winners": {"R1": "Candidate_A", "R2": "tie", "R3": "Candidate_A"},
         "rationale": "Candidate_A retrieved the exact study and matched all numeric thresholds."
       }
     ]
   }
   ```

3. **Unblinding & Merging (`apply_blind_judgements` inside `eobench score`)**:
   - Resolves `packet_id` via `blind_key.json` and merges `R1`–`R5`, `outcome_category`, `failure_attribution`, and `rationale` onto the deterministic `RubricScores` (preserving `signals` and marking `judged_by = "blind_host_agent"`).
   - If `r4_trust_calibration` is omitted in a judgement, it defaults automatically to `OUTCOME_DEFAULT_R4[outcome_category]`.
   - **`R6` invariance**: `r6_operational_efficiency` is **never updated** from `judgements.json`.
   - Unblinds every pairwise `winner` and `dimension_winners` entry using the stored `swapped` flag.

---

## 7. End-to-End Workflow, CLI Reference & Output Bundle

### Complete `./scripts/eobench` Command Reference (14 Subcommands)

| Subcommand | Required / Key Flags | Purpose & Output |
| :--- | :--- | :--- |
| `dataset inspect` | `--input`, optional `--trace-log` | Prints JSON distributions of collections, domains, years, archetypes, and reference coverage for `eoqa_benchmark.json`. |
| `dataset sample` | `--input`, `--output`, `--preset {smoke,standard,full,custom}`, `--n`, `--seed`, `--strategy`, `--domains`, `--exclude-domains`, `--collections`, `--archetypes`, `--exclude-archetypes`, `--ids`, `--exclude-ids`, `--year-min`, `--year-max`, `--query`, `--prompt` / `--prompt-file`, `--timing-log`, `--trace-log` | Writes a frozen `SplitManifest` JSON (with `generation_prompt` & `sampling_duration_s`) and logs `sampling` timing + CLI trace. |
| `dataset import-custom` | `--output`, `--input` (JSON/YAML/CSV/txt) and/or repeatable `--question`, `--domain`, `--seed`, `--prompt` / `--prompt-file`, `--timing-log`, `--trace-log` | Imports user-supplied EO questions (with or without reference answers) into a `SplitManifest` and logs `sampling` timing + CLI trace. |
| `dataset check-index` | `--split`, `--collections`, `--k` (default `5`), `--max-retries` (default `2`), `--retry-backoff-s` (default `1.0`), `--timing-log`, `--trace-log`, `--output` | Zero-token `POST /retrieve` check tagging `in_eve_index` and `index_check_top_score` on every question with a `source_paper`, logging timings and HTTP/retry/error traces. |
| `run-eve` | `--split`, `--output-dir`, `--arms` (CSV, default `eve_rag_instruct`), `--arms-file`, `--no-resume`, `--max-tokens`, `--concurrency` (default `1`), `--max-retries` (default `2`), `--retry-backoff-s` (default `1.0`), `--timing-log`, `--trace-log`, `--notes` | Runs EVE arms with immutable `SystemSnapshot`s (+ wall-clock `duration_s`), automatic transient-error retries, resumable `responses.jsonl` (+ `thinking`, `provider_trace`, `attempts`), automatic `timings.jsonl` & `traces.jsonl` logging, conversation cleanup, and Track 4 `codegen/<arm>/<qid>.py` export. |
| `export-tasks` | `--split`, `--output`, `--timing-log`, `--trace-log` | Exports `host_tasks.json` containing clean questions, `gee_codegen_prompt`s, and per-track execution instructions for external peers. |
| `ingest-arm` | `--arm`, `--output-dir`, one of `--from-gee-dir` / `--from-litwebreview-dir` / `--from-jsonl`, optional `--modality`, `--duration-s`, `--timing-log`, `--trace-log`, `--notes` | Converts native `gee-analysis`, `geostars-litwebreview`, or generic JSONL outputs into standard `responses.jsonl` + `snapshots.json` + `traces.jsonl` (preserving `thinking`, `attempts`/`retries`, `error`, and `provider_trace`). |
| `judge-prepare` | `--split`, `--runs` (CSV of run dirs/JSONLs), `--output-dir`, `--seed`, `--timing-log`, `--trace-log` | Generates randomized `blind_packets.json` and `blind_key.json` for blinded host-agent evaluation and logs `judge_prepare` timing + trace. |
| `log-timing` | `--timing-log`, `--stage`, `--duration-s` (or `--started-at` + `--ended-at`), optional `--component`, `--label`, `--item-count`, `--arm-id`, `--source`, `--notes` | Appends a wall-clock `StageTiming` entry to `timings.jsonl` for host-orchestrated phases (`llm_judging`, `host_agent`, MCP `sampling`, etc.). |
| `log-trace` | `--trace-log`, `--from-file` OR single-event flags (`--event-type`, `--stage`, `--component`, `--arm-id`, `--question-id`, `--provider`, `--model`, `--operation`, `--attempt`, `--max-attempts`, `--retry-delay-s`, `--failed`, `--status-code`, `--duration-s`, `--request`/`--request-file`/`--request-json`, `--response`/`--response-file`/`--response-json`, `--thinking`/`--thinking-file`, `--error-type`, `--error`, `--metadata-json`) | Appends secret-redacted `TraceEvent` record(s) for host-side calls, LLM responses, thinking/reasoning, tool calls, blind judging, retries, or errors into `traces.jsonl`. |
| `export-trace` | `--for-report` and/or `--output`, optional `--summary`, `--split`, `--runs`, `--traces`, `--trace-log`, `--judgements`, `--blind-key`, `--timings`, `--prompt` / `--prompt-file` | Compiles and writes an adjacent `<report_stem>_trace.json` (`BenchmarkTrace`) for any standalone or custom report. |
| `score` | `--split`, `--runs`, `--output`, optional `--judgements`, `--blind-key`, `--benchmark-id`, `--prompt` / `--prompt-file`, `--timings`, `--timing-log`, `--trace-log` | Computes deterministic signals, merges optional blind judgements (including `judging_duration_s`), auto-discovers `timings.jsonl` files, embeds `generation_prompt` and `stage_timings`, and writes `benchmark_summary.json`. |
| `compare` | `--split`, `--eve-run`, `--peer-run`, `--eve-arm`, `--peer-arm`, `--output`, optional `--eve-label`, `--peer-label`, `--track` (default `track5_evolution`), `--prompt` / `--prompt-file`, `--timings`, `--timing-log`, `--trace-log` | Performs a dedicated head-to-head comparison between two separate run folders (Track 5 EVE evolutions or any custom pair) with prompt provenance and merged stage timings. |
| `report` | `--summary`, `--output-dir`, optional `--split`, `--runs`, `--report-name` (default `benchmark_report.html`), `--trace-output`, `--traces`, `--trace-log`, `--judgements`, `--blind-key`, `--prompt` / `--prompt-file` (**required** unless recorded on summary/split; `--allow-empty-prompt` for legacy runs), `--timings`, `--timing-log` | Enforces prompt provenance and renders the full report bundle: `benchmark_report.html`, **adjacent `benchmark_report_trace.json`** (all calls, LLM responses, thinking, tool calls, errors, retries), `index.html`, `summary_scores.csv`, and `summary_tables.md`. |

### Rendered Output Bundle (`eobench report`)

A completed benchmark output directory typically has this layout:

```text
bench_out/
├── generation_prompt.txt            # Exact verbatim user prompt used to generate the benchmark
├── timings.jsonl                    # Append-only wall-clock StageTiming log across all phases
├── traces.jsonl                     # Append-only secret-redacted TraceEvent log across all phases
├── split_manifest.json              # Frozen SplitManifest (with generation_prompt, sampling_duration_s, optional in_eve_index)
├── host_tasks.json                  # Exported prompts for external peers
├── runs/
│   ├── eve_current/
│   │   ├── responses.jsonl          # Resumable per-(question, arm) ArmResponses (+ thinking, provider_trace, attempts)
│   │   ├── snapshots.json           # Immutable SystemSnapshots (+ duration_s)
│   │   ├── timings.jsonl            # Per-arm wall-clock EVE execution timings
│   │   ├── traces.jsonl             # Per-arm HTTP/SSE/thinking/retry/error TraceEvents
│   │   └── codegen/<arm>/<qid>.py   # Track 4 final extracted GEE scripts
│   ├── litwebreview/                # Ingested geostars-litwebreview run (+ timings.jsonl, traces.jsonl)
│   └── gee_analysis/                # Ingested gee-analysis run (+ timings.jsonl, traces.jsonl)
├── judging/
│   ├── blind_packets.json           # Anonymized shuffled packets
│   ├── blind_key.json               # Unblinding map
│   └── judgements.json              # Host coding agent blind scores (+ judging_duration_s, optional thinking)
├── benchmark_summary.json           # Complete BenchmarkSummary JSON (+ generation_prompt & stage_timings)
├── benchmark_report.html            # Warm cartographic editorial HTML dashboard (+ Execution Trace & Errors section)
├── benchmark_report_trace.json      # Consolidated secret-redacted BenchmarkTrace JSON adjacent to benchmark_report.html
├── index.html                       # Offline asset directory linking all outputs (+ prompt, timing & trace pills)
├── summary_scores.csv               # 19-column flat per-(question, arm) CSV
└── summary_tables.md                # Copy-ready Markdown tables (+ Generation Prompt, Trace link, Timing Breakdown) + booktabs LaTeX table
```

#### Interactive Sections in `benchmark_report.html`

Rendered with GeoSTARS's warm cartographic editorial design system (`#f6f4ef` grid canvas, `Instrument Serif` / `DM Sans` / `JetBrains Mono`, sticky sidebar TOC, full HTML/XSS escaping via `_esc()` and `_safe_json_script()`):
1. **Hero, Verbatim Generation Prompt & KPI Strip**: Dedicated `#sec-prompt` card displaying the exact prompt with which the report was generated, followed by KPI cards for total questions, arms evaluated, track comparisons, **Total Runtime**, and counts of `R7` `Clear Advantage`, `Niche Advantage`, and `Not Worthwhile` verdicts.
2. **Paired Track Decision Matrix (`R1`–`R7`)**: Side-by-side EVE vs. Peer rubric means, `W/T/L` counts, paired $\Delta R_1$ with 95% bootstrap CI, $\Delta R_4$ with McNemar $p$-value, color-coded `R7` verdict badge, and explicit scope conditions.
3. **Per-Arm Scorecard & Efficiency Table**: Snapshot version/model metadata, `R1`–`R6`, `p50`/`p95` latency, mean tokens, `Paper Hit@k`, and `Exec OK` rate.
4. **Benchmark Execution Timing Breakdown (`#sec-timings`)**: Horizontal Chart.js bar chart of wall-clock duration by component (`sampling`, `eve`, `host_agent`, `llm_judging`, `scoring`, `reporting`), Component Rollup table (stages, duration, % share), and collapsible Detailed Per-Stage Timing Log (`stage`, `component`, `label`, `arm`, `items`, `duration`, `sec/item`, `source`, `notes`).
5. **Interactive Chart.js v4 Visualizations**:
   - *6-Rubric Radar Chart* (`R1`–`R6` overlay per arm).
   - *Paired Track Deltas Bar Chart* ($\Delta R_1$, $\Delta R_4$, $\Delta R_6$ per matchup).
   - *R5 Generalization Bar Chart* (`R1` across `eve_jan2026`, `websearch` OOD, `in_eve_index`, and `out_of_index`) + color-coded **EO Domain Heatmap**.
   - *R4 Outcome Distribution* (100% stacked bar chart across all 7 `OutcomeCategory` classes).
   - *Accuracy vs. Efficiency Pareto Bubble Plot* (`x = R6`, `y = R1`, bubble radius scaled by `R4`).
6. **Track 3 & 4 GEE Final-Script Audit Table** *(shown whenever `gee_codegen` or `gee_execution` arms are present)*: Final `exec_ok`, `SAN-03` valid dataset rate, average `FAC` static risks, `R1`, `R3`, `R6`.
7. **Filterable Side-by-Side Per-Question Diff Explorer**: Client-side filters by EO domain, source collection, index presence (`in_index` / `out_of_index`), and full-text search across questions and outcomes, showing the reference `answer`, each arm's outcome badge, `R1`–`R6` strip, answer preview, collapsible final GEE script viewer, and scoring rationale.

---

## 8. Core Data Models Reference

All contracts live in `src/geostars_core/benchmark/models.py` (Pydantic v2 with `ConfigDict(extra="allow")` for forward compatibility):

| Model | Role |
| :--- | :--- |
| `SourcePaper` | Bibliographic provenance (`title`, `authors`, `year`, `url`, `doi`). |
| `BenchmarkQuestion` | Canonical question (`id`, `question`, optional `reference_answer`, `source_paper`, `domain`, `source_collection`, `archetype`, `in_eve_index`, `index_check_top_score`). |
| `SplitManifest` | Frozen split metadata (`split_id`, `seed`, `preset`, `domain_counts`, `collection_counts`, `estimated_eve_tokens_per_arm`, `generation_prompt`, `sampling_duration_s`, `questions`). |
| `ArmConfig` | Declarative arm configuration (`arm_id`, `track`, `modality`, `provider`, `llm_type`, `custom_model_id`, `public_collections`, `public_mcp_servers`, `skills`, `agent`, `k`, `score_threshold`, `temperature`, `max_new_tokens`). |
| `SystemSnapshot` | Immutable execution provenance (`snapshot_id`, `captured_at`, `eve_api_version`, `resolved_models`, `prompt_template_hash`, `split_id`, `duration_s`, and effective arm parameters). |
| `ExtractedClaim` | Unit-canonicalized numeric claim (`value`, `range_low/high`, `uncertainty`, `approximate`, `unit`, `canonical_unit`, `canonical_value/low/high`, `unit_family`, `variable_name`, `scope_text`, `source_ref`, `comparability`). |
| `FinalCodeArtifact` | Final GEE script audit (`script_code`, `script_path`, `mermaid_dag`, `ast_ok`, `exec_ok`, `valid/invalid_datasets`, `valid/invalid_bands`, `static_risk_count`, `static_risks`, `formula_issues`, `result_items`). |
| `ArmResponse` | Single `(question, arm)` execution record (`ok`, `answer`, `thinking`, `numeric_only`, `claims`, `sources`, `citations`, `tool_calls`, `tool_results`, `final_code`, `validation_summary`, `latency_s`, `ttft_s`, token counts, `usage`, `trace_id`, `provider_trace`, `retry_count`, `attempts`, `error`). |
| `DeterministicSignals` | Automated quantitative, retrieval, code-audit, abstention, and default `auto_r1`–`auto_r6` values attached to each score. |
| `RubricScores` | Unified per-`(question, arm)` `R1`–`R6` scores, `outcome_category`, `failure_attribution`, `judged_by`, `rationale`, and `signals`. |
| `PairwiseJudgement` | Unblinded pairwise preference (`question_id`, `matchup_id`, `track`, `arm_a`, `arm_b`, `winner`, `dimension_winners`, `rationale`, `blind_order_swapped`). |
| `PairedMetricDelta` | Paired statistical diff (`metric`, `eve_mean`, `peer_mean`, `delta`, `ci95_low`, `ci95_high`, `wilcoxon_p`, `mcnemar_p`, `n_paired`). |
| `StratumComparison` | Stratified slice comparison (`stratum_type`, `stratum_value`, `n_paired`, `eve_r1/peer_r1/delta_r1`, `eve_r4/peer_r4/delta_r4`, paper hit rates). |
| `TrackMatchup` | Immutable `NamedTuple` defining a named matchup (`matchup_id`, `track`, `eve_arm`, `peer_arm`). |
| `TrackComparison` | Complete paired head-to-head track result including `matchup_id`, `paired_deltas`, `wins/ties/losses`, `elo_eve/elo_peer`, `strata`, `r7_verdict`, `r7_summary`, and `r7_conditions`. |
| `ArmSummary` | Aggregate arm scorecard (`rubric_means`, `outcome_counts`, `failure_counts`, `p50`/`p95` latency, tokens, `exec_ok_rate`, `paper_hit_rate`, corpus/index/domain `R1` breakdowns). |
| `StageTiming` | Wall-clock timing record for a benchmark component/stage (`stage`, auto-inferred `component`, `label`, `duration_s`, `started_at`, `ended_at`, `item_count`, `arm_id`, `source`, `notes`). |
| `BenchmarkSummary` | Top-level serialized artifact consumed by `eobench report` (`generation_prompt`, `stage_timings`, `arms`, `track_comparisons`, `per_question_scores`, `pairwise_judgements`). |
| `TraceEventType` | Canonical trace event category (`cli_command`, `http_call`, `llm_call`, `thinking`, `tool_call`, `retry`, `error`, `judging`, `ingestion`, `stage`). |
| `TraceEvent` | Single chronological execution trace entry (`event_id`, `timestamp`, `duration_s`, `event_type`, `stage`, `component`, `arm_id`, `question_id`, `provider`, `model`, `operation`, `attempt`/`max_attempts`, `is_retry`, `retry_delay_s`, `ok`, `status_code`, `request`, `response`, `thinking`, `tool_calls`, `tool_results`, `sse_events`, `provider_trace`, `trace_id`, `usage`, `latencies`, `error_type`, `error`, `metadata`). |
| `TraceStats` | Aggregate trace counts (`total_events`, breakdowns by type/component/arm, `total_calls`, `total_llm_calls`, `total_tool_calls`, `total_thinking_events`, `total_errors`, `total_retries`, `total_tokens`). |
| `BenchmarkTrace` | Consolidated, secret-redacted JSON trace written adjacent to every generated report (`benchmark_report_trace.json` / `<report_stem>_trace.json`), containing `stats`, `snapshots`, `stage_timings`, chronological `events`, complete `responses`, `judgements`, `errors_summary`, and `retries_summary`. |
