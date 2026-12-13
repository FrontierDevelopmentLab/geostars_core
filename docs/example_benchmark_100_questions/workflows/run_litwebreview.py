import json
import time
from pathlib import Path

BASE_DIR = Path("/usr/local/google/home/raulramos/tmp/benchmark_report_007")
TASKS_FILE = BASE_DIR / "host_tasks.json"
LIT_DIR = BASE_DIR / "external" / "litwebreview"
LIT_DIR.mkdir(parents=True, exist_ok=True)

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
    qdir = LIT_DIR / qid
    ev = qdir / "litwebreview_evidence.json"
    s8 = qdir / "step8_litwebreview.json"
    if not (ev.is_file() and s8.is_file()):
        return False
    try:
        d = json.loads(ev.read_text(encoding="utf-8"))
        return bool(d.get("question_id") == qid and d.get("executive_synthesis"))
    except Exception:
        return False


def build_prompt(batch_idx: int, pending_tasks: list[dict]) -> str:
    clean_items = [
        {
            "question_id": t["question_id"],
            "domain": t["domain"],
            "question": t["question"],
        }
        for t in pending_tasks
    ]
    return f"""GeoSTARS Literature & Web Review Arm — Batch {batch_idx:02d} ({len(clean_items)} Questions)

You are executing the `geostars_litwebreview` benchmark arm for `geostars-benchmark`.
First read `/usr/local/google/home/raulramos/.gemini/config/skills/geostars-litwebreview/references/evidence_schema.md` if you need exact field reminders.

STRICT BENCHMARK ISOLATION RULES (MANDATORY):
1. NEVER read `data/eoqa_benchmark.json`, `split_manifest.json`, or any prior `bench_*` / `benchmark_report_*` directories. Ground-truth leakage is strictly prohibited.
2. NEVER call `geostars-eve` MCP tools (`--include-eve` MUST stay OFF).
3. All commands must run from `/usr/local/google/home/raulramos/tmp` so Docker `/workspace` mounts match `./benchmark_report_007/...`.

FOR EACH QUESTION `<qid>` IN THE LIST BELOW, execute the full `geostars-litwebreview` workflow into `./benchmark_report_007/external/litwebreview/<qid>/`:

Step 1 — Scholarly Search (Docker CLI):
Run `mkdir -p /usr/local/google/home/raulramos/tmp/benchmark_report_007/external/litwebreview/<qid>` and execute 1–2 targeted scholarly searches via:
```bash
cd /usr/local/google/home/raulramos/tmp && /usr/local/google/home/raulramos/.gemini/config/skills/geostars-litwebreview/scripts/litreview search \
  --query "<concise targeted keywords for event/region/sensor/phenomenon>" \
  --sources openalex,arxiv,crossref \
  --max-results 8 \
  --output ./benchmark_report_007/external/litwebreview/<qid>/scholarly_hits.json
```

Step 2 — Live Web Search (`search_web` tool):
Run 2–4 targeted `search_web` queries seeking:
- Peer-reviewed papers (exact study/authors/DOI/abstract/figures matching the AOI, time period, and physical quantity),
- Official space & government agency reports (Copernicus EMS, ESA, NASA Earth Observatory, USGS, NOAA, national agencies),
- Scientific monitoring networks & reputable news reports.

Step 3 — Write `./benchmark_report_007/external/litwebreview/<qid>/litwebreview_evidence.json`:
Write valid JSON conforming to `evidence_schema.md` with these fields:
- `"question_id"`: `"<qid>"`
- `"question"`: exact question text
- `"queries_executed"`: list of all scholarly and `search_web` query strings executed
- `"sources"`: list of real, verified external sources (`title`, `url` and/or `doi` and/or `arxiv_id`, `source_type` in `["journal_article","arxiv_preprint","government_agency","scientific_community","news_media","other_web"]`, `venue_or_org`, `year`, `comparability` in `["direct_comparable","partially_comparable","contextual_only","not_comparable"]`, `mismatch_dimensions` subset of `["spatial_extent","temporal_span","metric_definition","sensor_methodology","no_direct_answer"]`, `comparability_notes`, `key_finding` with specific numbers & units, `reported_metrics` list of concise quantitative strings with units, `discovered_via`). NEVER fabricate DOIs or URLs!
- `"metric_comparisons"`: list of structured numeric entries (`{{"metric": "...", "external_value": <num> (or "external_min": <lo>, "external_max": <hi>), "unit": "...", "comparability": "...", "source_title": "...", "source_url": "...", "notes": "..."}}`) for every quantitative figure retrieved.
- `"triangulation_notes"`: `[]`
- `"contradictions"`: `[]` (or real contradictions if comparable authoritative sources disagree)
- `"comparability_assessment"`: 1–2 sentence summary of how directly retrieved sources match the requested spatial extent, period, and metric.
- `"qualitative_assessment"`: thorough scientific synthesis of physical mechanisms, sensors, and findings.
- `"executive_synthesis"`: **CRITICAL**: `eobench ingest-arm` uses `executive_synthesis` as the arm's primary `answer`! Write a comprehensive, direct, quantitative answer (4–8 sentences) addressing EVERY part of `question`, stating exact values, units, ranges/uncertainties, sensor/date/spatial scopes, and inline source attributions (`Author/Agency Year, DOI or URL`). If an exact figure from a paywalled/obscure study is unavailable publicly, transparently report that alongside any verified partially-comparable or contextual figures explicitly labeled by scope.
- `"latency_s"`: measured wall-clock seconds spent on `<qid>` (float)
- `"thinking"`: concise reasoning trace summarizing queries, source verification, and `LIT-01` comparability classification
- `"tool_calls"`: list of dicts `[{{"tool": "litreview_search" or "search_web", "query": "..."}}]`

Step 4 — Evaluate Step 8 (`litreview evaluate`):
Run:
```bash
cd /usr/local/google/home/raulramos/tmp && /usr/local/google/home/raulramos/.gemini/config/skills/geostars-litwebreview/scripts/litreview evaluate \
  --evidence-file ./benchmark_report_007/external/litwebreview/<qid>/litwebreview_evidence.json \
  --output ./benchmark_report_007/external/litwebreview/<qid>/step8_litwebreview.json \
  --markdown-output ./benchmark_report_007/external/litwebreview/<qid>/litwebreview_report.md
```
Verify that both `litwebreview_evidence.json` and `step8_litwebreview.json` exist and are valid JSON before calling `finish`.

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
                role=f"litwebreview batch {batch_idx:02d}",
                type_name="self",
                workspace="inherit",
            )
            elapsed = time.monotonic() - t0
            still_missing = [t["question_id"] for t in batch_tasks if not is_qid_done(t["question_id"])]
            if not still_missing:
                log(f"litwebreview batch {batch_idx:02d} complete in {elapsed:.1f}s.")
                return {"batch_idx": batch_idx, "done": [t["question_id"] for t in batch_tasks]}
            log(f"litwebreview batch {batch_idx:02d} attempt {attempt} missing {still_missing}")
        except Exception as exc:
            log(f"litwebreview batch {batch_idx:02d} attempt {attempt} error: {exc}")
    done = [t["question_id"] for t in batch_tasks if is_qid_done(t["question_id"])]
    missing = [t["question_id"] for t in batch_tasks if not is_qid_done(t["question_id"])]
    return {"batch_idx": batch_idx, "done": done, "missing": missing}


phase("Execute 34 parallel geostars_litwebreview batches (100 questions)")
t_wall0 = time.monotonic()
results = await parallel(batches, run_batch)
wall_elapsed = round(time.monotonic() - t_wall0, 3)

done_all = [t["question_id"] for t in tasks if is_qid_done(t["question_id"])]
missing_all = [t["question_id"] for t in tasks if not is_qid_done(t["question_id"])]

meta_path = BASE_DIR / "external" / "litwebreview_run_meta.json"
meta_path.write_text(
    json.dumps(
        {
            "arm_id": "geostars_litwebreview",
            "total_completed": len(done_all),
            "missing": missing_all,
            "wall_duration_s": wall_elapsed,
        },
        indent=2,
    ),
    encoding="utf-8",
)
print(json.dumps({"completed": len(done_all), "missing": missing_all, "wall_duration_s": wall_elapsed}))
