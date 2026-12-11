---
name: geostars-benchmark
description: >
  End-to-end Earth Observation QA benchmarking skill for evaluating ESA Earth Virtual Expert
  (EVE) modalities (fine-tuned model, retrieval, RAG, hosted agentic MCPs, and GEE code
  generation) against paired peers (`gee-analysis`, `geostars-litwebreview`, host LLM, and
  future EVE evolutions) on `eoqa_benchmark.json` (`final_qa` only) or custom user EO
  questions (with or without ground truth). Computes the unified 7-rubric scorecard (`R1`–`R7`)
  and renders an editorial HTML benchmark dashboard via `./scripts/eobench`.
license: Apache-2.0
compatibility: >
  Requires Docker with outbound network access (`network = "bridge"`), ESA EVE credentials
  (`EVE_API_KEY` or `~/.config/eve/credentials.json`) for EVE arms, and optional companion
  skills `gee-analysis`, `geostars-litwebreview`, and `geostars-validation` for external
  comparison tracks.
---

# GeoSTARS EOQA Benchmark Skill (`geostars-benchmark`)

Benchmark ESA **Earth Virtual Expert (EVE)** modalities against their meaningful external peers
and future EVE evolutions using a **single unified 7-rubric decision scorecard (`R1`–`R7`)** —
working on both `data/eoqa_benchmark.json` (**strictly `final_qa`**, disregarding `steps`) and
user-supplied custom EO questions (with or without reference answers).

## Paired Modality Tracks (Apples-to-Apples)

| Track | EVE Modality (Arms) | Paired Peers | Core Question |
| :--- | :--- | :--- | :--- |
| **`track1_finetuned_llm`** | `eve_llm_instruct` (`eve_jsc`, no RAG/MCP) | `eve_llm_fallback` (Mistral Small), `eve_llm_jsc_large` (Mistral Large 4), `host_llm` | Does EO fine-tuning beat general models from parametric knowledge alone? |
| **`track2_rag_vs_web`** | `eve_retrieve`, `eve_rag_instruct`, `eve_rag_jsc_large` | **`geostars-litwebreview`** (OpenAlex/arXiv/CrossRef + web), `eve_llm_instruct` | Does EVE RAG beat open scholarly + web search both in-corpus and OOD? |
| **`track3_agentic_vs_gee`** | `eve_agentic` (`eve_retrieval` + hosted EO MCPs) | **`gee-analysis`** (+ optional `geostars-validation`), `eve_rag_instruct` | Can EVE's hosted MCP tools compete with live GEE satellite computation? |
| **`track4_gee_codegen`** | `eve_gee_codegen_instruct`, `eve_gee_codegen_rag`, `eve_gee_codegen_jsc_large` | **`host_gee_codegen`** (Host coding agent via `gee-analysis`) | Can EVE write better final executable GEE code than the host agent? *(Final script only; repair iterations disregarded.)* |
| **`track5_evolution`** | Any EVE arm on Snapshot A (e.g., `v1.9.1`) | Same arm & frozen split on Snapshot B (e.g., `v2.0` / `custom_model_id`) | Did the newer EVE version improve or regress? |

## Unified 7-Rubric Scorecard (`R1`–`R7`)

See [references/rubric_r1_r7.md](references/rubric_r1_r7.md) for full anchored descriptors:

- **`R1` Accuracy & Scope-Matched Correctness (`0–5`)**: Multi-result fair (scope-matched claims across times/sensors/methods) and numeric-only fair (direct `<RESULT>` unit-normalized grading with zero prose penalty).
- **`R2` Provenance & Grounding (`0–5`)**: Equal footing — verifiable citations + `LIT-01` comparability for retrieval/web vs. valid GEE datasets/bands (`SAN-03/04`), final `exec_ok`, and tool traces for code/agentic arms.
- **`R3` EO Scientific & Methodological Validity (`0–5`)**: Sound sensor physics, scope attribution for multi-source estimates, valid spectral formulas (`geostars-formulas`), and zero GEE static risks (`geostars-factuality`).
- **`R4` Trust, Calibration & Failure Safety (`0–5` + Outcome Category)**: `correct_grounded` (5), `correct_ungrounded` (3.5), `partially_correct` (3), `honest_abstention` (2.5 — rewarded above guessing), `methodological_error` (1), `execution_or_tool_failure` (0.5), `hallucinated` (0) + `failure_attribution`.
- **`R5` Completeness & Generalization (`0–5`)**: Multi-claim coverage + `eve_jan2026` vs. `websearch` (OOD) and `in_eve_index` vs. `not_in_eve_index` stratification across all 13 EO domains.
- **`R6` Operational Efficiency (`0–5`)**: Pure speed/cost score (latency `p50`/`p95`, tokens & EVE quota burn, API stability; disregards Track 4 repair iterations).
- **`R7` Worthwhile Verdict (Categorical + Paired Stats)**: `clear_advantage`, `niche_advantage` (with explicit conditions), `parity`, or `not_worthwhile`, backed by paired $\Delta(R1..R6)$, 95% bootstrap CIs, McNemar/Wilcoxon tests, and Bradley-Terry Elo.

---

## Standard Workflow (`./scripts/eobench`)

Run all commands from the workspace root or benchmark output parent so `${PWD}` mounts cleanly at `/workspace`.

### 1. Prepare a Frozen Split (Dataset or User's Own Questions)

**From `data/eoqa_benchmark.json` (`final_qa` only):**

```bash
./scripts/eobench dataset inspect --input data/eoqa_benchmark.json

./scripts/eobench dataset sample \
  --input data/eoqa_benchmark.json \
  --preset smoke \
  --seed 42 \
  --output ./bench_out/split_manifest.json
```

*(Presets: `smoke` = 20 balanced items [10 `eve_jan2026` + 10 `websearch`], `standard` = 160 items, `full` = all 2,393 items; or customize with `--n`, `--domains`, `--collections`, `--ids`.)*

**Optional — tag whether each paper exists in EVE's Qdrant index (zero generation tokens):**

```bash
./scripts/eobench dataset check-index \
  --split ./bench_out/split_manifest.json \
  --output ./bench_out/split_manifest.json
```

**From the user's own EO questions (JSON, YAML, CSV, or inline `--question`, with or without ground truth):**

```bash
./scripts/eobench dataset import-custom \
  --question "How much glacier area did Mont Blanc lose between 2000 and 2024?" \
  --question "What was the burnt area of the August 2024 Attica wildfire in Greece?" \
  --domain custom \
  --output ./bench_out/split_manifest.json
```

### 2. Run EVE Modality Arms (`./scripts/eobench run-eve`)

```bash
./scripts/eobench run-eve \
  --split ./bench_out/split_manifest.json \
  --arms eve_retrieve,eve_llm_instruct,eve_llm_fallback,eve_rag_instruct,eve_agentic \
  --output-dir ./bench_out/runs/eve_current \
  --max-tokens 350000 \
  --resume
```

- Automatically captures an immutable `SystemSnapshot` (`/health` API version, `llm_type`, resolved models, collections, MCP servers), cleans up every temporary conversation, respects `--max-tokens`, and checkpoints resumable JSONL.
- For **Track 4 (`eve_gee_codegen_*`)**, `run-eve` saves the **final returned Python script** per question under `./bench_out/runs/eve_current/codegen/<arm_id>/<qid>.py`. Execute those scripts with our `gee-analysis` skill (`./scripts/gee exec`) and ingest the executed records back via `ingest-arm` so EVE and host code run in the **exact same GEE container**.

### 3. Run & Ingest External Skill Peers (Tracks 1–4)

1. Export clean per-question task prompts:
   ```bash
   ./scripts/eobench export-tasks \
     --split ./bench_out/split_manifest.json \
     --output ./bench_out/host_tasks.json
   ```
2. Execute the paired skills for the tracks you are benchmarking:
   - **Track 2 (`geostars-litwebreview`)**: run `./scripts/litreview` (with `--include-eve` **OFF**) to produce `<qid>/litwebreview_evidence.json` + `<qid>/step8_litwebreview.json`, then ingest:
     ```bash
     ./scripts/eobench ingest-arm \
       --arm geostars_litwebreview \
       --from-litwebreview-dir ./bench_out/external/litwebreview \
       --output-dir ./bench_out/runs/litwebreview
     ```
   - **Track 3 (`gee-analysis`) & Track 4 (`host_gee_codegen` / `eve_gee_codegen_*` executed outputs)**: run `./scripts/gee exec` (and optionally `geostars-validation`) per question, then ingest:
     ```bash
     ./scripts/eobench ingest-arm \
       --arm gee_analysis \
       --from-gee-dir ./bench_out/external/gee_analysis \
       --output-dir ./bench_out/runs/gee_analysis
     ```
   - **Track 1 (`host_llm`) or custom baseline**: write JSONL/JSON records and ingest via `--from-jsonl`.

### 4. Blind Qualitative Judging (Host Coding Agent) & Deterministic Scoring

1. Generate **blinded, randomized** evaluation packets (arm identities hidden behind `Candidate_A`, `Candidate_B`, ...):
   ```bash
   ./scripts/eobench judge-prepare \
     --split ./bench_out/split_manifest.json \
     --runs ./bench_out/runs/eve_current,./bench_out/runs/litwebreview,./bench_out/runs/gee_analysis \
     --output-dir ./bench_out/judging
   ```
2. Review `./bench_out/judging/blind_packets.json` using [references/rubric_r1_r7.md](references/rubric_r1_r7.md) and write `./bench_out/judging/judgements.json` (blind `R1`–`R5`, `outcome_category`, `failure_attribution`, and pairwise winners; `R6` remains purely deterministic).
3. Score and compute paired track comparisons (`R7` verdicts, 95% bootstrap CIs, McNemar/Wilcoxon, Bradley-Terry Elo):
   ```bash
   ./scripts/eobench score \
     --split ./bench_out/split_manifest.json \
     --runs ./bench_out/runs/eve_current,./bench_out/runs/litwebreview,./bench_out/runs/gee_analysis \
     --judgements ./bench_out/judging/judgements.json \
     --blind-key ./bench_out/judging/blind_key.json \
     --output ./bench_out/benchmark_summary.json
   ```
   *(You can also omit `--judgements` to run purely deterministic `R1`–`R7` scoring first!)*

### 5. Longitudinal EVE Version Comparison (Track 5) & Editorial Dashboard

Compare two EVE snapshots (e.g., `v1.9.1` vs. `v2.0`) on the same frozen split:

```bash
./scripts/eobench compare \
  --split ./bench_out/split_manifest.json \
  --eve-run ./bench_out/runs/eve_v2.0 \
  --peer-run ./bench_out/runs/eve_v1.9.1 \
  --eve-arm eve_rag_instruct \
  --peer-arm eve_rag_instruct \
  --track track5_evolution \
  --output ./bench_out/evolution_summary.json
```

Render the editorial HTML dashboard (`benchmark_report.html`), `index.html`, `summary_scores.csv`, and `summary_tables.md` (Markdown + LaTeX):

```bash
./scripts/eobench report \
  --summary ./bench_out/benchmark_summary.json \
  --split ./bench_out/split_manifest.json \
  --runs ./bench_out/runs/eve_current,./bench_out/runs/litwebreview,./bench_out/runs/gee_analysis \
  --output-dir ./bench_out
```

## References

- Anchored `R1`–`R7` rubric & judging schema: [references/rubric_r1_r7.md](references/rubric_r1_r7.md)
- Paired tracks, arm catalog, Track 4 GEE codegen prompt & ingestor formats: [references/tracks_and_arms.md](references/tracks_and_arms.md)
