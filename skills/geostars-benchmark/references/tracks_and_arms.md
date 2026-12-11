# Paired Tracks, Built-In Arms, and External Artifact Ingestion

## Built-In EVE Arms (`./scripts/eobench run-eve --arms ...`)

| Arm ID | Track | Modality | EVE API Configuration |
| :--- | :--- | :--- | :--- |
| `eve_retrieve` | `track2_rag` | `retrieval_only` | `POST /retrieve` across public collections (`k=5`, 0 generation tokens) |
| `eve_llm_instruct` | `track1_finetuned` | `parametric_llm` | `llm_type="eve_jsc"`, `public_collections=[]`, `public_mcp_servers=[]` |
| `eve_llm_fallback` | `track1_finetuned` | `parametric_llm` | `llm_type="fallback"` (Mistral Small), empty collections & MCPs |
| `eve_llm_jsc_large` | `track1_finetuned` | `parametric_llm` | `llm_type="jsc_large"` (Mistral Large 4), empty collections & MCPs |
| `eve_rag_instruct` | `track2_rag` | `rag` | `llm_type="eve_jsc"`, `public_mcp_servers=["eve_retrieval"]`, 3 default public collections |
| `eve_rag_fallback` | `track2_rag` | `rag` | `llm_type="fallback"`, `public_mcp_servers=["eve_retrieval"]`, 3 default public collections |
| `eve_rag_jsc_large` | `track2_rag` | `rag` | `llm_type="jsc_large"`, `public_mcp_servers=["eve_retrieval"]`, 3 default public collections |
| `eve_agentic` | `track3_agentic` | `agentic` | `llm_type="eve_jsc"`, `public_mcp_servers=["eve_retrieval","cdse","climate_risk","effis","gdacs","eodashboard","geocode","esa_moocs","eotdl","trallie"]` |
| `eve_gee_codegen_instruct` | `track4_geecodegen` | `gee_codegen` | `llm_type="eve_jsc"` with standardized `gee_main()` + `<RESULT>` prompt (final script saved to `codegen/`) |
| `eve_gee_codegen_rag` | `track4_geecodegen` | `gee_codegen` | `llm_type="eve_jsc"` + `eve_retrieval` with `gee_main()` prompt (final script saved to `codegen/`) |
| `eve_gee_codegen_jsc_large` | `track4_geecodegen` | `gee_codegen` | `llm_type="jsc_large"` with `gee_main()` prompt (final script saved to `codegen/`) |

Custom arms for future EVE versions (e.g., `custom_model_id`, new `agent`, or custom MCP subsets) can be passed via `--arms-file custom_arms.json`.

## Default Named Matchups (`DEFAULT_TRACK_PAIRS`)

| Matchup ID | Track | EVE Arm | Peer Arm |
| :--- | :--- | :--- | :--- |
| `track1_finetuned_vs_fallback` | `track1_finetuned` | `eve_llm_instruct` | `eve_llm_fallback` |
| `track1_finetuned_vs_jsc_large` | `track1_finetuned` | `eve_llm_instruct` | `eve_llm_jsc_large` |
| `track1_finetuned_vs_host_llm` | `track1_finetuned` | `eve_llm_instruct` | `host_llm` |
| `track2_rag_vs_litwebreview` | `track2_rag` | `eve_rag_instruct` | `geostars_litwebreview` |
| `track2_rag_vs_finetuned` | `track2_rag` | `eve_rag_instruct` | `eve_llm_instruct` |
| `track2_rag_vs_rag_jsc_large` | `track2_rag` | `eve_rag_instruct` | `eve_rag_jsc_large` |
| `track2_rag_jsc_large_vs_litwebreview` | `track2_rag` | `eve_rag_jsc_large` | `geostars_litwebreview` |
| `track3_agentic_vs_gee_analysis` | `track3_agentic` | `eve_agentic` | `gee_analysis` |
| `track3_agentic_vs_rag` | `track3_agentic` | `eve_agentic` | `eve_rag_instruct` |
| `track4_geecodegen_instruct_vs_host` | `track4_geecodegen` | `eve_gee_codegen_instruct` | `host_gee_codegen` |
| `track4_geecodegen_rag_vs_host` | `track4_geecodegen` | `eve_gee_codegen_rag` | `host_gee_codegen` |
| `track4_geecodegen_jsc_large_vs_host` | `track4_geecodegen` | `eve_gee_codegen_jsc_large` | `host_gee_codegen` |

## Track 4 GEE Codegen Contract (Final Script Only)

Both EVE (`eve_gee_codegen_*`) and the host coding agent (`host_gee_codegen`) receive the same prompt contract:
- Implement `def gee_main() -> dict:` using `import ee` (do **not** call `ee.Initialize()`; the runner initializes GEE).
- Print quantitative outputs using `<RESULT>variable_name: value units</RESULT>` XML lines.
- Return a concise summary dict.
- Execute the **final returned script** inside `gee-analysis`:
  ```bash
  ./scripts/gee exec --script ./bench_out/runs/eve_current/codegen/eve_gee_codegen_rag/q0005.py \
    --question-id q0005 \
    --output-record ./bench_out/runs/eve_current/codegen_exec/q0005.json
  ```
- Repair iteration counts are **not** tracked or penalized — only the final script's `exec_ok`, GEE dataset/band STAC validity (`SAN-03/04`), static risks (`geostars-factuality`), `<RESULT>` accuracy (`R1`), and runtime efficiency (`R6`) are evaluated.

## Native Skill Ingestion Formats (`./scripts/eobench ingest-arm`)

1. **`--from-gee-dir <dir>`**: Scans `<dir>` for per-question `QuestionRecord` JSON files (or `<qid>/question_record.json` + optional `<qid>/validation_result.json` + optional `<qid>/<qid>.py`), preserving `<RESULT>` XML items, `FinalCodeArtifact`, `SAN-03/04` / `FAC` / `FRM` checks, `numeric_only` detection, plus any `thinking`, `trace`, `attempts`/`retries`, `stderr`, and `error` fields into `responses.jsonl` and `traces.jsonl`.
2. **`--from-litwebreview-dir <dir>`**: Scans `<dir>` for `<qid>/litwebreview_evidence.json` (plus optional `<qid>/step8_litwebreview.json`), extracting multi-source `ExtractedClaim`s tagged with `source_ref` and `LIT-01` `comparability` (`direct_comparable`, `partially_comparable`, `contextual_only`, `not_comparable`) plus optional `thinking`, `tool_calls`, `attempts`/`retries`, and `trace` metadata into `responses.jsonl` and `traces.jsonl`.
3. **`--from-jsonl <file>`**: Accepts JSONL (or JSON list) of `ArmResponse`-compatible objects for `host_llm`, `host_gee_codegen`, or any external method, preserving `thinking`/`reasoning`, `provider_trace`/`trace`, `retry_count`, `attempts`/`retries`, `trace_events`, `tool_calls`, `tool_results`, and `error` into `responses.jsonl` and `traces.jsonl`.
