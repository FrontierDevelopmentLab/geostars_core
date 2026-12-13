import json
import time
from pathlib import Path

BASE_DIR = Path("/usr/local/google/home/raulramos/tmp/benchmark_report_007")
TASKS_FILE = BASE_DIR / "host_tasks.json"
GEE_DIR = BASE_DIR / "external" / "geostars_gee_analysis"
GEE_DIR.mkdir(parents=True, exist_ok=True)

payload = json.loads(TASKS_FILE.read_text(encoding="utf-8"))
tasks = payload["tasks"]

BATCH_SIZE = 3
batches = [
    (idx, tasks[i : i + BATCH_SIZE])
    for idx, i in enumerate(range(0, len(tasks), BATCH_SIZE))
]

SCHEMA = {
    "type": "object",
    "properties": {
        "completed_qids": {
            "type": "array",
            "items": {"type": "string"},
        },
        "notes": {"type": "string"},
    },
    "required": ["completed_qids", "notes"],
}


def is_qid_done(qid: str) -> bool:
    qdir = GEE_DIR / qid
    rec = qdir / "question_record.json"
    if not rec.is_file():
        return False
    try:
        # Also verify no stray extra .json files exist inside qdir
        extra_jsons = [
            p.name
            for p in qdir.glob("*.json")
            if p.name not in {"question_record.json", "validation_result.json", "validation_state.json"}
        ]
        if extra_jsons:
            return False
        d = json.loads(rec.read_text(encoding="utf-8"))
        return bool(d.get("question_id") == qid and d.get("exec_ok") is True and d.get("answer"))
    except Exception:
        return False


def build_prompt(batch_idx: int, pending_tasks: list[dict]) -> str:
    clean_items = [
        {
            "question_id": t["question_id"],
            "domain": t["domain"],
            "archetype": t["archetype"],
            "question": t["question"],
        }
        for t in pending_tasks
    ]
    return f"""GeoSTARS Google Earth Engine (`geostars_gee_analysis`) Arm — Batch {batch_idx:02d} ({len(clean_items)} Questions)

You are executing the `geostars_gee_analysis` (`gee_execution`) benchmark arm for `geostars-benchmark` using the `gee-analysis` skill (`/usr/local/google/home/raulramos/.gemini/config/skills/gee-analysis/scripts/gee`).

STRICT BENCHMARK ISOLATION & DIRECTORY HYGIENE RULES (MANDATORY):
1. NEVER read `data/eoqa_benchmark.json`, `split_manifest.json`, or any prior `bench_*` / `benchmark_report_*` directories. Ground-truth leakage is strictly prohibited.
2. NEVER call `search_web` or `geostars-eve` MCP tools. Answer solely by grounding datasets and executing live Google Earth Engine Python pipelines via `./scripts/gee`.
3. CRITICAL DIRECTORY RULE: Inside `./benchmark_report_007/external/geostars_gee_analysis/<qid>/`, the ONLY `.json` file allowed is `question_record.json` (plus `<qid>.py`, `pipeline.mmd`, and optional `map.html`). Do NOT leave any temporary `.json` files inside `<qid>/` (put scratch files in `/tmp/gee_<qid>_*.json` if needed), because `eobench ingest-arm --from-gee-dir` recursively ingests every `.json` file in that tree!
4. Run all `./scripts/gee` commands from `/usr/local/google/home/raulramos/tmp` so `/workspace` mounts cleanly.

FOR EACH QUESTION `<qid>` BELOW:
1. Create `/usr/local/google/home/raulramos/tmp/benchmark_report_007/external/geostars_gee_analysis/<qid>/` and track wall-clock `latency_s` for `<qid>`.
2. Ground GEE dataset IDs, band names, scaling factors, and date availability when unsure using:
   - `/usr/local/google/home/raulramos/.gemini/config/skills/gee-analysis/scripts/gee catalogue list --query "<keyword>" --limit 10`
   - `/usr/local/google/home/raulramos/.gemini/config/skills/gee-analysis/scripts/gee catalogue metadata <DATASET_ID>`
   Never guess unverified dataset IDs or band names!
3. Design an abstract Mermaid DAG (`flowchart TD`) saved to `./benchmark_report_007/external/geostars_gee_analysis/<qid>/pipeline.mmd`:
   - Quote node labels containing parentheses/brackets: `N1["Load Sentinel-2 Surface Reflectance (COPERNICUS/S2_SR_HARMONIZED)"]`
   - Include exact GEE dataset IDs in input node labels; do NOT include Python/GEE API method names (`ee.Image`, `reduceRegion`, `filterBounds`, etc.).
   - Validate via:
     `cd /usr/local/google/home/raulramos/tmp && /usr/local/google/home/raulramos/.gemini/config/skills/gee-analysis/scripts/gee dag validate --file ./benchmark_report_007/external/geostars_gee_analysis/<qid>/pipeline.mmd --check-abstract --check-datasets`
4. Author `./benchmark_report_007/external/geostars_gee_analysis/<qid>/<qid>.py`:
   - Define `def gee_main(...) -> tuple[str, geemap.Map]:` (NEVER call `ee.Initialize()` or `ee.Authenticate()`, and do NOT call `gee_main()` at top level).
   - Apply scientifically sound sensor physics: cloud/QA masking, proper scale/offset factors (e.g., `0.0001` for Sentinel-2/MODIS reflectance/NDVI, `0.0000275` + `-0.2` for Landsat C2 SR, `0.00341802` + `149.0` for Landsat C2 ST, Kelvin-to-Celsius where requested), `filterBounds`, `filterDate`, and fast server-side reductions (`scale` matched to sensor/AOI size, `maxPixels=1e10`, `bestEffort=True`) so scripts finish cleanly in 5–30 seconds without GEE memory/timeout errors.
   - Return `(result_xml, m)` where `m = geemap.Map()` and `result_xml` contains `<RESULT><VARIABLE_NAME>...</VARIABLE_NAME><VALUE>...</VALUE><UNITS>...</UNITS></RESULT>` blocks for every requested quantitative target.
   - Note on `conceptual_methodology` or private-study-specific questions: still execute a valid GEE script over a representative sensor/AOI (or global/regional GEE dataset relevant to the question) to compute observable EO context/metrics, and if a question asks for non-satellite/private-study-internal quantities (e.g. a specific paper's neural network F1-score or in-situ survey count not derivable from public GEE archives), combine the executed `<RESULT>` satellite metrics with a concise transparent note in `answer` explaining what GEE directly measures vs. what requires non-GEE ground/paper data (honest calibration). For pure `eo_computable` quantitative questions, keep `answer` as the clean `<RESULT>...</RESULT>` XML output!
5. Check and execute `./benchmark_report_007/external/geostars_gee_analysis/<qid>/<qid>.py`:
   ```bash
   cd /usr/local/google/home/raulramos/tmp && \
     /usr/local/google/home/raulramos/.gemini/config/skills/gee-analysis/scripts/gee exec check --file ./benchmark_report_007/external/geostars_gee_analysis/<qid>/<qid>.py && \
     /usr/local/google/home/raulramos/.gemini/config/skills/gee-analysis/scripts/gee exec run --file ./benchmark_report_007/external/geostars_gee_analysis/<qid>/<qid>.py > /tmp/gee_exec_<qid>.json
   ```
   Inspect `/tmp/gee_exec_<qid>.json`. If `"status": "error"`, debug and fix `<qid>.py` (up to 4 attempts) until `"status": "success"` and `parsed_results` is non-empty!
6. Write `/usr/local/google/home/raulramos/tmp/benchmark_report_007/external/geostars_gee_analysis/<qid>/question_record.json` with this exact JSON schema:
   ```json
   {{
     "question_id": "<qid>",
     "question": "<exact question string>",
     "code": "<full python code of <qid>.py>",
     "script_path": "benchmark_report_007/external/geostars_gee_analysis/<qid>/<qid>.py",
     "dag_mermaid": "<full mermaid text of pipeline.mmd>",
     "ast_ok": true,
     "exec_ok": true,
     "valid_datasets": ["<VERIFIED_GEE_DATASET_ID_1>", "..."],
     "invalid_datasets": [],
     "static_risk_count": 0,
     "answer": "<result_xml from gee exec run (plus concise scope/abstention note ONLY when non-GEE quantities were requested)>",
     "results": [
       {{"variable_name": "...", "value": 12.34, "units": "..."}}
     ],
     "latency_s": 24.5,
     "retry_count": 0,
     "attempts": [
       {{"attempt": 1, "ok": true, "duration_s": 24.5, "operation": "gee_exec_run"}}
     ],
     "thinking": "Concise summary of GEE dataset grounding, EO methodology, scale/cloud handling, and any error-fix iterations.",
     "tool_calls": [
       {{"tool": "gee_dag_validate", "file": "pipeline.mmd"}},
       {{"tool": "gee_exec_run", "file": "<qid>.py"}}
     ]
   }}
   ```
   (Remember: `attempts` MUST be a JSON array of dicts, NOT an integer!)

Assigned Questions:
{json.dumps(clean_items, indent=2, ensure_ascii=False)}
"""


async def run_batch(item):
    batch_idx, batch_tasks = item
    for attempt in range(1, 3):
        pending = [t for t in batch_tasks if not is_qid_done(t["question_id"])]
        if not pending:
            return {"batch_idx": batch_idx, "done": [t["question_id"] for t in batch_tasks]}
        try:
            t0 = time.monotonic()
            await agent(
                prompt=build_prompt(batch_idx, pending),
                schema=SCHEMA,
                role=f"geostars_gee_analysis batch {batch_idx:02d}",
                type_name="self",
                workspace="inherit",
            )
            elapsed = time.monotonic() - t0
            still_missing = [t["question_id"] for t in batch_tasks if not is_qid_done(t["question_id"])]
            if not still_missing:
                log(f"geostars_gee_analysis batch {batch_idx:02d} complete in {elapsed:.1f}s.")
                return {"batch_idx": batch_idx, "done": [t["question_id"] for t in batch_tasks]}
            log(f"geostars_gee_analysis batch {batch_idx:02d} attempt {attempt} missing {still_missing}")
        except Exception as exc:
            log(f"geostars_gee_analysis batch {batch_idx:02d} attempt {attempt} error: {exc}")
    done = [t["question_id"] for t in batch_tasks if is_qid_done(t["question_id"])]
    missing = [t["question_id"] for t in batch_tasks if not is_qid_done(t["question_id"])]
    return {"batch_idx": batch_idx, "done": done, "missing": missing}


phase("Execute 34 parallel geostars_gee_analysis batches (100 questions)")
t_wall0 = time.monotonic()
results = await parallel(batches, run_batch)
wall_elapsed = round(time.monotonic() - t_wall0, 3)

done_all = [t["question_id"] for t in tasks if is_qid_done(t["question_id"])]
missing_all = [t["question_id"] for t in tasks if not is_qid_done(t["question_id"])]

meta_path = BASE_DIR / "external" / "geostars_gee_analysis_run_meta.json"
meta_path.write_text(
    json.dumps(
        {
            "arm_id": "geostars_gee_analysis",
            "total_completed": len(done_all),
            "missing": missing_all,
            "wall_duration_s": wall_elapsed,
        },
        indent=2,
    ),
    encoding="utf-8",
)
print(json.dumps({"completed": len(done_all), "missing": missing_all, "wall_duration_s": wall_elapsed}))
