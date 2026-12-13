# Built-In Arms, Illustrative Comparisons, and External Artifact Ingestion

## Built-In ESA EVE Arms (`./scripts/eobench run-eve --arms ...`)

| Arm ID | Modality | EVE API Configuration |
| :--- | :--- | :--- |
| `eve_retrieve` | `retrieval_only` | `POST /retrieve` across public collections (`k=5`, 0 generation tokens) |
| `eve_llm_instruct` | `parametric_llm` | `llm_type="eve_jsc"`, `public_collections=[]`, `public_mcp_servers=[]` |
| `eve_llm_fallback` | `parametric_llm` | `llm_type="fallback"` (Mistral Small), empty collections & MCPs |
| `eve_llm_jsc_large` | `parametric_llm` | `llm_type="jsc_large"` (Mistral Large 4), empty collections & MCPs |
| `eve_rag_instruct` | `rag` | `llm_type="eve_jsc"`, `public_mcp_servers=["eve_retrieval"]`, 3 default public collections |
| `eve_rag_fallback` | `rag` | `llm_type="fallback"`, `public_mcp_servers=["eve_retrieval"]`, 3 default public collections |
| `eve_rag_jsc_large` | `rag` | `llm_type="jsc_large"`, `public_mcp_servers=["eve_retrieval"]`, 3 default public collections |
| `eve_agentic` | `agentic` | `llm_type="eve_jsc"`, `public_mcp_servers=["eve_retrieval","cdse","climate_risk","effis","gdacs","eodashboard","geocode","esa_moocs","eotdl","trallie"]` |
| `eve_gee_codegen_instruct` | `gee_codegen` | `llm_type="eve_jsc"` with standardized `gee_main()` + `<RESULT>` prompt (final script saved to `codegen/`) |
| `eve_gee_codegen_rag` | `gee_codegen` | `llm_type="eve_jsc"` + `eve_retrieval` with `gee_main()` prompt (final script saved to `codegen/`) |
| `eve_gee_codegen_jsc_large` | `gee_codegen` | `llm_type="jsc_large"` with `gee_main()` prompt (final script saved to `codegen/`) |

Custom arms for future EVE versions (e.g., `custom_model_id`, new `agent`, or custom MCP subsets) can be passed via `--arms-file custom_arms.json`.

## Built-In External Peer Arms (`./scripts/eobench ingest-arm --arm ...`)

| Arm ID | Modality | Provider | Ingestion Flag |
| :--- | :--- | :--- | :--- |
| `host_llm` | `parametric_llm` | `host_agent` | `--from-jsonl` |
| `geostars_litwebreview` | `litwebreview` | `geostars_litwebreview` | `--from-litwebreview-dir` (`--include-eve` OFF) |
| `geostars_gee_analysis` | `gee_execution` | `geostars_gee_analysis` | `--from-gee-dir` |
| `host_gee_codegen` | `gee_codegen` | `host_agent` | `--from-gee-dir` (or `--from-jsonl`) |

## Illustrative Benchmarking Experiments

Users choose which arms to evaluate via `--arms` (on `run-eve`, `judge-prepare`, and `score`, or `--arm-a` / `--arm-b` on `compare`), and `eobench score` automatically computes all directed `(arm_a, arm_b)` comparisons across those arms for the **Arm Decision Matrix (`R7`)**. The table below illustrates common arm contrasts you can run:

| # | Arm A (`arm_a`) | Arm B (`arm_b`) | What This Comparison Isolates |
| :-: | :--- | :--- | :--- |
| 1 | `eve_llm_instruct` | `eve_llm_fallback` | Pure EO fine-tuning lift over Mistral Small (same EVE platform, zero tools) |
| 2 | `eve_llm_instruct` | `eve_llm_jsc_large` | Domain fine-tuned `eve_jsc` vs. larger general-purpose Mistral Large 4 |
| 3 | `eve_llm_instruct` | `host_llm` | EVE-Instruct parametric knowledge vs. frontier host coding agent (zero tools) |
| 4 | `eve_rag_instruct` | `geostars_litwebreview` | EVE RAG vs. open scholarly + web search |
| 5 | `eve_rag_instruct` | `eve_llm_instruct` | Internal ablation: marginal value of EVE's vector RAG over parametric `eve_jsc` |
| 6 | `eve_rag_instruct` | `eve_rag_jsc_large` | Fine-tuning × RAG interaction: `eve_jsc` + RAG vs. Mistral Large 4 + RAG |
| 7 | `eve_rag_jsc_large` | `geostars_litwebreview` | Best large model on EVE RAG vs. open scholarly + web search |
| 8 | `eve_agentic` | `geostars_gee_analysis` | EVE hosted EO MCPs vs. live GEE computation |
| 9 | `eve_agentic` | `eve_rag_instruct` | Internal ablation: marginal value of 9 hosted EO MCP servers over `eve_retrieval` alone |
| 10 | `eve_gee_codegen_instruct` | `host_gee_codegen` | Parametric EVE-Instruct GEE codegen vs. host coding agent (final script) |
| 11 | `eve_gee_codegen_rag` | `host_gee_codegen` | RAG-augmented EVE-Instruct GEE codegen vs. host coding agent (final script) |
| 12 | `eve_gee_codegen_jsc_large` | `host_gee_codegen` | Mistral Large 4 GEE codegen vs. host coding agent (final script) |

Any combination of built-in, custom, or cross-snapshot arms can be compared identically (for example, passing `--arms geostars_gee_analysis,geostars_litwebreview,eve_rag_instruct`, or comparing two snapshots of `eve_rag_instruct` via `eobench compare`).

## GEE Codegen Contract (Final Script Only)

Both EVE (`eve_gee_codegen_*`) and the host coding agent (`host_gee_codegen`) receive the same prompt contract:
- Implement `def gee_main() -> dict:` using `import ee` (do **not** call `ee.Initialize()`; the runner initializes GEE).
- Print quantitative outputs using `<RESULT>variable_name: value units</RESULT>` XML lines.
- Return a concise summary dict.
- Execute the **final returned script** inside `geostars-gee-analysis`:
  ```bash
  ./scripts/gee exec --script ./bench_out/runs/eve_current/codegen/eve_gee_codegen_rag/q0005.py \
    --question-id q0005 \
    --output-record ./bench_out/runs/eve_current/codegen_exec/q0005.json
  ```
- Repair iteration counts are **not** penalized — only the final script's `exec_ok`, GEE dataset/band STAC validity (`SAN-03/04`), static risks (`geostars-factuality`), `<RESULT>` accuracy (`R1`), and runtime efficiency (`R6`) are evaluated.

## Native Skill Ingestion Formats (`./scripts/eobench ingest-arm`)

1. **`--from-gee-dir <dir>`**: Scans `<dir>` for per-question `QuestionRecord` JSON files (or `<qid>/question_record.json` + optional `<qid>/validation_result.json` + optional `<qid>/<qid>.py`), preserving `<RESULT>` XML items, `FinalCodeArtifact`, `SAN-03/04` / `FAC` / `FRM` checks, `numeric_only` detection, plus any `thinking`, `trace`, `attempts`/`retries`, `stderr`, and `error` fields into `responses.jsonl` and `traces.jsonl`.
2. **`--from-litwebreview-dir <dir>`**: Scans `<dir>` for `<qid>/litwebreview_evidence.json` (plus optional `<qid>/step8_litwebreview.json`), extracting multi-source `ExtractedClaim`s tagged with `source_ref` and `LIT-01` `comparability` (`direct_comparable`, `partially_comparable`, `contextual_only`, `not_comparable`) plus optional `thinking`, `tool_calls`, `attempts`/`retries`, and `trace` metadata into `responses.jsonl` and `traces.jsonl`.
3. **`--from-jsonl <file>`**: Accepts JSONL (or JSON list) of `ArmResponse`-compatible objects for `host_llm`, `host_gee_codegen`, or any external method, preserving `thinking`/`reasoning`, `provider_trace`/`trace`, `retry_count`, `attempts`/`retries`, `trace_events`, `tool_calls`, `tool_results`, and `error` into `responses.jsonl` and `traces.jsonl`.
