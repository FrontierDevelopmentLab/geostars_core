---
name: geostars-benchmark
description: >
  End-to-end Earth Observation QA benchmarking skill for comparing user-selected arms across
  ESA Earth Virtual Expert (EVE) configurations (fine-tuned model, retrieval, RAG, hosted
  agentic MCPs, and GEE code generation), external peers (`geostars-gee-analysis`,
  `geostars-litwebreview`, host LLM, host GEE codegen), and custom or longitudinal snapshots
  on `eoqa_benchmark.json` or custom user EO questions (with or without ground truth).
  Computes the unified 7-rubric scorecard (`R1`–`R7`) and renders an editorial HTML benchmark
  dashboard via `./scripts/eobench`.
license: Apache-2.0
compatibility: >
  Requires Docker with outbound network access (`network = "bridge"`), ESA EVE credentials
  (`EVE_API_KEY` or `~/.config/eve/credentials.json`) for EVE arms, and optional companion
  MCP server `geostars-benchmark-dataset` plus skills `geostars-gee-analysis`, `geostars-litwebreview`,
  and `geostars-validation` for dataset sampling and external peer arms.
---

# GeoSTARS EOQA Benchmark Skill (`geostars-benchmark`)

Benchmark user-selected **Earth Observation (EO) arms** — across ESA **Earth Virtual Expert (EVE)**
configurations, external GeoSTARS skills (`geostars-gee-analysis`, `geostars-litwebreview`), host LLM /
codegen baselines, and custom or longitudinal EVE snapshots — using a **single unified 7-rubric
decision scorecard (`R1`–`R7`)** on both `data/eoqa_benchmark.json` (flat `question`/`answer` schema)
and user-supplied custom EO questions (with or without reference answers).

## Mandatory Operating Rules

1. **All Generated Reports MUST Include the Generation Prompt**:
   - Capture the **exact verbatim user prompt** that requested the benchmark / report (save it to `./bench_out/generation_prompt.txt` or pass it directly via `--prompt`).
   - Pass `--prompt` or `--prompt-file` when creating splits (`dataset sample` / `import-custom` or `geostars-benchmark-dataset`'s `sample_questions(generation_prompt=...)`), scoring (`score` / `compare`), and rendering (`report`).
   - `./scripts/eobench report` **enforces** a non-empty generation prompt and embeds it prominently in `benchmark_report.html`, `index.html`, and `summary_tables.md` (and `benchmark_summary.json`).
   - If you author **any additional or standalone report** (Markdown, HTML, executive summary, etc.), you **must** also include the verbatim prompt with which it was generated.
2. **Use the `geostars-benchmark-dataset` MCP Server for Dataset Operations**:
   - **Do NOT write ad-hoc Python scripts** to inspect, search, filter, retrieve, or sample `data/eoqa_benchmark.json`.
   - Always use the local in-memory-cached `geostars-benchmark-dataset` MCP tools (`inspect_dataset`, `list_domains`, `count_questions`, `sample_questions`, `get_question`, `get_questions`, `search_questions`, `estimate_benchmark_tokens`) — they execute in milliseconds and emit schema-valid `SplitManifest` JSON directly. Fall back to `./scripts/eobench dataset ...` only if the MCP server is unavailable.
3. **Log Component & Stage Execution Timings for All Reports**:
   - Measure and record wall-clock durations for every component involved in the run: **`sampling`**, **`eve`** (per arm), **`host_agent`** (per external peer arm: `host_llm`, `geostars_litwebreview`, `geostars_gee_analysis`, `host_gee_codegen`), **`llm_judging`**, **`scoring`**, and **`reporting`**.
   - `./scripts/eobench` commands automatically log `sampling`, `index_check`, `eve:<arm_id>`, `export_tasks`, `judge_prepare`, `scoring`, and `reporting` to `timings.jsonl`.
   - For host-side phases outside the container, record timings via:
     - `--duration-s <seconds>` on `./scripts/eobench ingest-arm` (for peer arms),
     - `"judging_duration_s": <seconds>` in `judgements.json` (for blind LLM judging), and/or
     - `./scripts/eobench log-timing --timing-log ./bench_out/timings.jsonl --stage <stage> --duration-s <sec> ...` (for sampling via MCP, host-agent runs, or blind judging).
   - `score`, `compare`, and `report` automatically discover `timings.jsonl` files and render the **Execution Timing Breakdown** chart and tables in `benchmark_report.html`, `index.html`, and `summary_tables.md`.
4. **Store Complete Execution Traces Adjacent to Every Generated Report (`*_trace.json`)**:
   - Every generated report **MUST** have an adjacent JSON trace file in the same directory (`<report_stem>_trace.json` — default **`benchmark_report_trace.json`** next to `benchmark_report.html`) recording **all calls, LLM responses, thinking/reasoning, tool calls/results, errors, and retries** (with all API keys / Bearer tokens automatically redacted).
   - `./scripts/eobench` commands (`dataset`, `run-eve`, `export-tasks`, `ingest-arm`, `judge-prepare`, `score`, `compare`, `report`) automatically append structured `TraceEvent`s to `traces.jsonl` (including EVE HTTP/SSE calls, thinking/reasoning frames, `final["trace"]`, automatic transient-error retries, and CLI/runtime errors).
   - For host-side actions outside the container (MCP dataset calls, `host_llm`, `geostars-litwebreview`, `geostars-gee-analysis`, `host_gee_codegen`, blind LLM judging, retries, or errors):
     - Log events via `./scripts/eobench log-trace --trace-log ./bench_out/traces.jsonl ...` (supports `--event-type`, `--request`/`--response`/`--thinking` or `--*-file`, `--attempt`, `--max-attempts`, `--retry-delay-s`, `--error`, or batch `--from-file`), AND/OR
     - Include `thinking`, `attempts`/`retries`, `error`, and `trace` fields directly in peer JSONL records and `judgements.json`.
   - `./scripts/eobench report` automatically discovers `traces.jsonl`, run `responses.jsonl`/`snapshots.json`, and `judgements.json`, and writes **`benchmark_report_trace.json`** alongside `benchmark_report.html` (linked from `benchmark_report.html`, `index.html`, and `summary_tables.md`).
   - If you author **any additional or standalone report** (e.g., `./bench_out/executive_summary.md` or `./bench_out/custom_report.html`), you **must** also generate an adjacent trace JSON file (`./bench_out/executive_summary_trace.json` / `./bench_out/custom_report_trace.json`) via `./scripts/eobench export-trace --for-report <report_path> ...`.
5. **Select Evaluated Arms (`--arms`) — All Pairs Computed Automatically**:
   - The user chooses whichever arms to execute and compare via `--arms` (on `run-eve`, `judge-prepare`, and `score`; omit `--arms` on `judge-prepare`/`score` to evaluate all arms present in `--runs`).
   - Blind judging uses per-question **rubric packets only** (`R1`–`R5`, $O(Q \cdot K)$ evaluations — no redundant pairwise judge packets), and `eobench score` automatically computes all directed `(arm_a, arm_b)` comparisons across the evaluated arms to populate the 2D **Arm Decision Matrix (`R7`)**. For two separate run directories or longitudinal snapshots, use `eobench compare --run-a ... --run-b ... --arm-a ... --arm-b ...`.
6. **Every Section, Graph, Table & KPI Must Carry a `(?)` Hover Explanation**:
   - `./scripts/eobench report` automatically attaches `(?)` hover/focus/tap explanation popovers (via `geostars_core.reporting`) to every section, KPI card, Chart.js chart, and table column in `benchmark_report.html` and `index.html`, plus `[(?)](# "...")` hover links in `summary_tables.md`.
   - Whenever you author **any additional or standalone HTML or Markdown report**, include a `(?)` hover explanation on every section, graph, table, and summary element so readers can immediately interpret what is being shown.

## Available Built-In Arms

Users simply specify which arms they want to execute and evaluate via `--arms` (on `run-eve`, `judge-prepare`, and `score`). See [references/arms_and_ingestion.md](references/arms_and_ingestion.md) for exact API payloads, custom `--arms-file` definitions, and illustrative experiment comparisons:

- **Built-in ESA EVE arms (`eobench run-eve`)**: `eve_retrieve`, `eve_llm_instruct`, `eve_llm_fallback`, `eve_llm_jsc_large`, `eve_rag_instruct`, `eve_rag_fallback`, `eve_rag_jsc_large`, `eve_agentic`, `eve_gee_codegen_instruct`, `eve_gee_codegen_rag`, `eve_gee_codegen_jsc_large` (plus custom arms via `--arms-file`).
- **Built-in external peer arms (`eobench ingest-arm`)**: `host_llm`, `geostars_litwebreview`, `geostars_gee_analysis`, `host_gee_codegen` (plus any custom JSONL peer arm).

## Unified 7-Rubric Scorecard (`R1`–`R7`)

See [references/rubric_r1_r7.md](references/rubric_r1_r7.md) for full anchored descriptors:

- **`R1` Accuracy & Scope-Matched Correctness (`0–5`)**: Multi-result fair (scope-matched claims across times/sensors/methods) and numeric-only fair (direct `<RESULT>` unit-normalized grading with zero prose penalty).
- **`R2` Provenance & Grounding (`0–5`)**: Equal footing — verifiable citations + `LIT-01` comparability for retrieval/web vs. valid GEE datasets/bands (`SAN-03/04`), final `exec_ok`, and tool traces for code/agentic arms.
- **`R3` EO Scientific & Methodological Validity (`0–5`)**: Sound sensor physics, scope attribution for multi-source estimates, valid spectral formulas (`geostars-formulas`), and zero GEE static risks (`geostars-factuality`).
- **`R4` Trust, Calibration & Failure Safety (`0–5` + Outcome Category)**: `correct_grounded` (5), `correct_ungrounded` (3.5), `partially_correct` (3), `honest_abstention` (2.5 — rewarded above guessing), `methodological_error` (1), `execution_or_tool_failure` (0.5), `hallucinated` (0) + `failure_attribution`.
- **`R5` Completeness & Generalization (`0–5`)**: Multi-claim coverage + `eve_jan2026` vs. `websearch` (OOD) and `in_eve_index` vs. `not_in_eve_index` stratification across all 27 EO domains.
- **`R6` Operational Efficiency (`0–5`)**: Pure speed/cost score (latency `p50`/`p95`, tokens & EVE quota burn, API stability; disregards `gee_codegen` repair iterations).
- **`R7` Worthwhile Verdict (Categorical + Paired Stats)**: `clear_advantage`, `niche_advantage` (with explicit conditions), `parity`, or `not_worthwhile` for each compared `(arm_a, arm_b)` pair, backed by paired $\Delta(R1..R6) = \text{Arm A} - \text{Arm B}$, 95% bootstrap CIs, McNemar/Wilcoxon tests, and Bradley-Terry Elo.

---

## Standard Workflow (`geostars-benchmark-dataset` MCP + `./scripts/eobench`)

Invoke the installed wrapper `<skill-dir>/scripts/eobench` (abbreviated `./scripts/eobench`
below) from the workspace root or benchmark output parent (do **not** `cd` into the skill
directory) so `${PWD}` mounts cleanly at `/workspace`. The wrapper runs as your host
UID:GID and automatically rewrites absolute paths under `${PWD}` to `/workspace`. Save the
exact verbatim user request to `./bench_out/generation_prompt.txt` at the start of the run.

### 1. Prepare a Frozen Split (Prefer `geostars-benchmark-dataset` MCP)

**Preferred — use `geostars-benchmark-dataset` MCP tools (instant, in-memory cached):**
- Call `inspect_dataset()`, `list_domains()`, `count_questions(...)`, `search_questions(...)`, `get_question(question_id=...)`, `get_questions(ids=..., as_split_manifest=True)`, or `estimate_benchmark_tokens(...)`.
- Call `sample_questions(...)` with presets (`smoke`, `standard`, `full`, `custom`), strategies (`stratified`, `uniform`, `proportional`, `balanced_by_domain`, `balanced_by_collection`, `balanced_by_archetype`, `quota`, `per_stratum`), explicit quotas (`per_collection`, `per_domain`, `per_archetype`), uniform per-bucket counts (`k_per_domain`, `k_per_collection`, `k_per_archetype`), filters (`domains`, `exclude_domains`, `collections`, `archetypes`, `year_min`, `year_max`, `query`, `regex`, `exclude_ids`), and `generation_prompt="<exact user prompt>"`.
- Write the returned `split_manifest` JSON directly to `./bench_out/split_manifest.json` (and log `timing.duration_s` via `eobench log-timing` if you want additional MCP queries captured alongside `sampling_duration_s`).

**CLI fallback — from `data/eoqa_benchmark.json`:**

```bash
./scripts/eobench dataset inspect --input data/eoqa_benchmark.json

./scripts/eobench dataset sample \
  --input data/eoqa_benchmark.json \
  --preset smoke \
  --seed 42 \
  --prompt-file ./bench_out/generation_prompt.txt \
  --timing-log ./bench_out/timings.jsonl \
  --output ./bench_out/split_manifest.json
```

*(Presets: `smoke` = 20 balanced items [10 `eve_jan2026` + 10 `websearch`], `standard` = 160 items [60 `eve_jan2026` + 100 `websearch`], `full` = all 4,793 items; or customize with `--n`, `--strategy`, `--domains`, `--exclude-domains`, `--collections`, `--archetypes`, `--query`, `--ids`, `--exclude-ids`.)*

**Optional — tag whether each paper exists in EVE's Qdrant index (zero generation tokens):**

```bash
./scripts/eobench dataset check-index \
  --split ./bench_out/split_manifest.json \
  --timing-log ./bench_out/timings.jsonl \
  --output ./bench_out/split_manifest.json
```

**From the user's own EO questions (JSON, YAML, CSV, or inline `--question`, with or without ground truth):**

```bash
./scripts/eobench dataset import-custom \
  --question "How much glacier area did Mont Blanc lose between 2000 and 2024?" \
  --question "What was the burnt area of the August 2024 Attica wildfire in Greece?" \
  --domain custom \
  --prompt-file ./bench_out/generation_prompt.txt \
  --timing-log ./bench_out/timings.jsonl \
  --output ./bench_out/split_manifest.json
```

### 2. Run Selected EVE Arms (`./scripts/eobench run-eve`)

```bash
./scripts/eobench run-eve \
  --split ./bench_out/split_manifest.json \
  --arms eve_llm_instruct,eve_rag_instruct,eve_agentic \
  --output-dir ./bench_out/runs/eve_current \
  --timing-log ./bench_out/timings.jsonl \
  --trace-log ./bench_out/traces.jsonl \
  --max-retries 2 \
  --max-tokens 350000
```

- Automatically captures an immutable `SystemSnapshot` (`/health` API version, `llm_type`, resolved models, collections, MCP servers, wall-clock `duration_s`), logs per-arm `eve:<arm_id>` timings to `timings.jsonl` and full HTTP/SSE/thinking/retry/error events to `traces.jsonl`, retries transient `408`/`429`/`5xx`/network errors with exponential backoff (`--max-retries`, `--retry-backoff-s`), cleans up every temporary conversation, respects `--max-tokens`, and checkpoints resumable JSONL (`--no-resume` disables resume).
- For **`gee_codegen` arms (`eve_gee_codegen_*`)**, `run-eve` saves the **final returned Python script** per question under `./bench_out/runs/eve_current/codegen/<arm_id>/<qid>.py`. Execute those scripts with our `geostars-gee-analysis` skill (`./scripts/gee exec`) and ingest the executed records back via `ingest-arm` (with `--duration-s` for execution time) so EVE and host code run in the **exact same GEE container**.

### 3. Run & Ingest External Skill / Host Arms

1. Export clean per-question task prompts:
   ```bash
   ./scripts/eobench export-tasks \
     --split ./bench_out/split_manifest.json \
     --timing-log ./bench_out/timings.jsonl \
     --output ./bench_out/host_tasks.json
   ```
2. Record wall-clock start/end times while executing each external arm, and pass `--duration-s <elapsed>` during ingestion:
   - **`geostars_litwebreview`**: run `./scripts/litreview` (with `--include-eve` **OFF**) to produce `<qid>/litwebreview_evidence.json` + `<qid>/step8_litwebreview.json`, then ingest:
     ```bash
     ./scripts/eobench ingest-arm \
       --arm geostars_litwebreview \
       --from-litwebreview-dir ./bench_out/external/litwebreview \
       --duration-s 142.5 \
       --timing-log ./bench_out/timings.jsonl \
       --output-dir ./bench_out/runs/litwebreview
     ```
   - **`geostars_gee_analysis` and executed `gee_codegen` arms (`host_gee_codegen`, `eve_gee_codegen_*`)**: run `./scripts/gee exec` (and optionally `geostars-validation`) per question, then ingest:
     ```bash
     ./scripts/eobench ingest-arm \
       --arm geostars_gee_analysis \
       --from-gee-dir ./bench_out/external/geostars_gee_analysis \
       --duration-s 215.0 \
       --timing-log ./bench_out/timings.jsonl \
       --output-dir ./bench_out/runs/geostars_gee_analysis
     ```
   - **`host_llm` or any custom baseline**: write JSONL/JSON records (including optional `thinking`, `attempts`/`retries`, `error`, and `trace` fields) and ingest via `--from-jsonl` with `--duration-s`, `--timing-log`, and `--trace-log`.
3. Log any additional host-side calls, thinking/reasoning, tool invocations, errors, or retries directly to `./bench_out/traces.jsonl`:
   ```bash
   ./scripts/eobench log-trace \
     --trace-log ./bench_out/traces.jsonl \
     --event-type llm_call \
     --stage host_agent:host_llm \
     --arm-id host_llm \
     --question-id q0005 \
     --operation host_parametric_answer \
     --request "What was the area of the March 2018 Hrvatska Kostajnica landslide?" \
     --response "Area ~5 ha with ~61 m drop." \
     --thinking "Recalling published SAR/UAV survey figures..." \
     --duration-s 3.4
   ```

### 4. Blind Qualitative Judging (Host Coding Agent) & Deterministic Scoring

1. Generate **blinded, randomized** rubric evaluation packets across the evaluated arms (arm identities hidden behind `Candidate_A`, `Candidate_B`, ...; pass optional `--arms` to restrict the arm subset):
   ```bash
   ./scripts/eobench judge-prepare \
     --split ./bench_out/split_manifest.json \
     --runs ./bench_out/runs/eve_current,./bench_out/runs/litwebreview,./bench_out/runs/geostars_gee_analysis \
     --arms eve_llm_instruct,eve_rag_instruct,eve_agentic,geostars_litwebreview,geostars_gee_analysis \
     --timing-log ./bench_out/timings.jsonl \
     --output-dir ./bench_out/judging
   ```
2. Time your review of `./bench_out/judging/blind_packets.json` using [references/rubric_r1_r7.md](references/rubric_r1_r7.md), write `./bench_out/judging/judgements.json` (include `"judging_duration_s": <seconds>` and/or log explicitly with `eobench log-timing`):
   ```bash
   ./scripts/eobench log-timing \
     --timing-log ./bench_out/timings.jsonl \
     --stage llm_judging \
     --component llm_judging \
     --label "Host Agent Blind R1-R5 Rubric Judging" \
     --duration-s 48.2 \
     --item-count 20
   ```
3. Score and compute all-pairs arm comparisons (`R7` verdicts, 95% bootstrap CIs, McNemar/Wilcoxon, Bradley-Terry Elo) across the evaluated arms while merging all component timings and embedding the verbatim generation prompt:
   ```bash
   ./scripts/eobench score \
     --split ./bench_out/split_manifest.json \
     --runs ./bench_out/runs/eve_current,./bench_out/runs/litwebreview,./bench_out/runs/geostars_gee_analysis \
     --arms eve_llm_instruct,eve_rag_instruct,eve_agentic,geostars_litwebreview,geostars_gee_analysis \
     --judgements ./bench_out/judging/judgements.json \
     --blind-key ./bench_out/judging/blind_key.json \
     --prompt-file ./bench_out/generation_prompt.txt \
     --timings ./bench_out/timings.jsonl \
     --output ./bench_out/benchmark_summary.json
   ```
   *(You can also omit `--judgements` to run purely deterministic `R1`–`R7` scoring first, and omit `--arms` to score and compare all arms present in `--runs`.)*

### 5. Cross-Run Comparison (e.g., Longitudinal EVE Snapshots) & Editorial Dashboard

Compare two separate run directories (e.g., EVE `v2.0` vs. `v1.9.1`, or two arms stored in separate directories) on the same frozen split:

```bash
./scripts/eobench compare \
  --split ./bench_out/split_manifest.json \
  --run-a ./bench_out/runs/eve_v2.0 \
  --run-b ./bench_out/runs/eve_v1.9.1 \
  --arm-a eve_rag_instruct \
  --arm-b eve_rag_instruct \
  --label-a eve_rag_v2.0 \
  --label-b eve_rag_v1.9.1 \
  --prompt-file ./bench_out/generation_prompt.txt \
  --timings ./bench_out/timings.jsonl \
  --output ./bench_out/evolution_summary.json
```

Render the editorial HTML dashboard (`benchmark_report.html`), **adjacent execution trace JSON (`benchmark_report_trace.json`)**, `index.html`, `summary_scores.csv`, and `summary_tables.md` (Markdown + LaTeX) — **including the verbatim generation prompt, full Execution Timing Breakdown, and trace/error/retry summary**:

```bash
./scripts/eobench report \
  --summary ./bench_out/benchmark_summary.json \
  --split ./bench_out/split_manifest.json \
  --runs ./bench_out/runs/eve_current,./bench_out/runs/litwebreview,./bench_out/runs/geostars_gee_analysis \
  --judgements ./bench_out/judging/judgements.json \
  --blind-key ./bench_out/judging/blind_key.json \
  --prompt-file ./bench_out/generation_prompt.txt \
  --timings ./bench_out/timings.jsonl \
  --traces ./bench_out/traces.jsonl \
  --output-dir ./bench_out
```

For any additional or standalone custom report (`<name>.html` or `<name>.md`), generate its adjacent `<name>_trace.json`:

```bash
./scripts/eobench export-trace \
  --for-report ./bench_out/executive_summary.md \
  --summary ./bench_out/benchmark_summary.json \
  --split ./bench_out/split_manifest.json \
  --runs ./bench_out/runs/eve_current,./bench_out/runs/litwebreview \
  --traces ./bench_out/traces.jsonl
```

## References

- Anchored `R1`–`R7` rubric & judging schema: [references/rubric_r1_r7.md](references/rubric_r1_r7.md)
- Built-in arms, illustrative comparisons, GEE codegen contract & ingestor formats: [references/arms_and_ingestion.md](references/arms_and_ingestion.md)
