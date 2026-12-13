import json
import time
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path("/usr/local/google/home/raulramos/tmp/benchmark_report_007")
TASKS_FILE = BASE_DIR / "host_tasks.json"
OUT_DIR = BASE_DIR / "external" / "host_llm"
OUT_DIR.mkdir(parents=True, exist_ok=True)

payload = json.loads(TASKS_FILE.read_text(encoding="utf-8"))
tasks = payload["tasks"]

BATCH_SIZE = 5
batches = [
    (idx, tasks[i : i + BATCH_SIZE])
    for idx, i in enumerate(range(0, len(tasks), BATCH_SIZE))
]

SCHEMA = {
    "type": "object",
    "properties": {
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "question_id": {"type": "string"},
                    "answer": {"type": "string"},
                    "thinking": {"type": "string"},
                },
                "required": ["question_id", "answer", "thinking"],
            },
        }
    },
    "required": ["items"],
}


def build_prompt(batch_idx: int, batch_tasks: list[dict]) -> str:
    clean_items = [
        {
            "question_id": t["question_id"],
            "domain": t["domain"],
            "question": t["question"],
        }
        for t in batch_tasks
    ]
    return f"""Host LLM Parametric Baseline Batch {batch_idx:02d} ({len(clean_items)} EO Questions)

You are executing the `host_llm` (`parametric_llm`) benchmark arm for `geostars-benchmark`.

STRICT MANDATORY RULES:
1. ZERO EXTERNAL TOOLS: Do NOT call `search_web`, `read_file`, `run_command`, `call_mcp_tool`, `grep_search`, or ANY other tool. Answer strictly from your own internal parametric scientific and Earth Observation knowledge, then immediately call `finish` with the required JSON object.
2. EPISTEMIC CALIBRATION & SCIENTIFIC RIGOR:
   - Provide clear, physically sound Earth Observation explanations, relevant satellite sensors/bands/indices, and accurate quantitative values or well-calibrated ranges whenever genuinely known from parametric memory (e.g., well-known geophysical events, standard sensor parameters, physical formulas, established climatological/regional figures).
   - When a question asks for hyper-specific single-study figures (e.g., an exact pixel count, exact study-specific RMSE/R2, or exact localized measurement from a specific paper) that you cannot verify with confidence from parametric memory alone: state the known physical mechanism, regional/event context, and plausible physical order-of-magnitude/range if known, and explicitly state that exact study-specific figures cannot be verified from parametric memory alone without external retrieval (honest abstention is strictly rewarded over guessing/hallucination).
   - NEVER fabricate fake DOIs, fake URLs, fake author citations, or non-existent GEE collection IDs.
3. Return one entry in `items` for EVERY `question_id` below, preserving exact `question_id` strings. Include a concise `thinking` trace explaining what you recalled vs. what required epistemic caution.

Questions JSON:
{json.dumps(clean_items, indent=2, ensure_ascii=False)}
"""


async def run_batch(item):
    batch_idx, batch_tasks = item
    batch_file = OUT_DIR / f"batch_{batch_idx:02d}.json"
    if batch_file.exists():
        try:
            cached = json.loads(batch_file.read_text(encoding="utf-8"))
            if len(cached.get("records", [])) == len(batch_tasks):
                log(f"Batch {batch_idx:02d} loaded from cache.")
                return cached
        except Exception:
            pass

    for attempt in range(1, 3):
        t0 = time.monotonic()
        started_at = datetime.now(timezone.utc).isoformat()
        try:
            res = await agent(
                prompt=build_prompt(batch_idx, batch_tasks),
                schema=SCHEMA,
                role=f"host_llm batch {batch_idx:02d}",
                type_name="self",
                workspace="inherit",
            )
            elapsed = time.monotonic() - t0
            per_q_lat = round(elapsed / max(1, len(batch_tasks)), 3)
            by_qid = {x["question_id"]: x for x in res.get("items", [])}
            records = []
            for t in batch_tasks:
                qid = t["question_id"]
                ans_obj = by_qid.get(qid)
                if not ans_obj or not ans_obj.get("answer", "").strip():
                    raise ValueError(f"Missing answer for {qid} in batch {batch_idx:02d}")
                records.append(
                    {
                        "question_id": qid,
                        "arm_id": "host_llm",
                        "modality": "parametric_llm",
                        "ok": True,
                        "answer": ans_obj["answer"].strip(),
                        "thinking": ans_obj.get("thinking", "").strip(),
                        "latency_s": per_q_lat,
                        "retry_count": attempt - 1,
                        "attempts": [
                            {
                                "attempt": attempt,
                                "ok": True,
                                "duration_s": per_q_lat,
                                "operation": "host_parametric_answer",
                            }
                        ],
                        "provider": "host_agent",
                        "model": "Gemini 4 Carbon (Medium)",
                        "request": t["question"],
                    }
                )
            out_obj = {
                "batch_idx": batch_idx,
                "elapsed_s": round(elapsed, 3),
                "started_at": started_at,
                "ended_at": datetime.now(timezone.utc).isoformat(),
                "records": records,
            }
            batch_file.write_text(json.dumps(out_obj, indent=2, ensure_ascii=False), encoding="utf-8")
            log(f"Batch {batch_idx:02d} finished in {elapsed:.1f}s ({len(records)} items).")
            return out_obj
        except Exception as exc:
            log(f"Batch {batch_idx:02d} attempt {attempt} failed: {exc}")
            if attempt == 2:
                return {"batch_idx": batch_idx, "error": str(exc), "records": []}


phase("Execute 20 parallel host_llm batches (100 questions)")
t_wall0 = time.monotonic()
batch_results = await parallel(batches, run_batch)
wall_elapsed = round(time.monotonic() - t_wall0, 3)

all_records = []
errors = []
for br in batch_results:
    if br.get("records"):
        all_records.extend(br["records"])
    if br.get("error"):
        errors.append(br)

# Sort in original split order
order_map = {t["question_id"]: idx for idx, t in enumerate(tasks)}
all_records.sort(key=lambda r: order_map.get(r["question_id"], 999999))

jsonl_path = OUT_DIR / "responses_raw.jsonl"
with jsonl_path.open("w", encoding="utf-8") as f:
    for r in all_records:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")

meta_path = OUT_DIR / "run_meta.json"
meta_path.write_text(
    json.dumps(
        {
            "arm_id": "host_llm",
            "total_completed": len(all_records),
            "wall_duration_s": wall_elapsed,
            "errors": errors,
        },
        indent=2,
    ),
    encoding="utf-8",
)
print(json.dumps({"completed": len(all_records), "wall_duration_s": wall_elapsed, "errors": len(errors)}))
