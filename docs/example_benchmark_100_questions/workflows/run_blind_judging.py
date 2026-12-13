import json
import time
from pathlib import Path

BASE_DIR = Path("/usr/local/google/home/raulramos/tmp/benchmark_report_007")
PACKETS_FILE = BASE_DIR / "judging" / "blind_packets.json"
BATCH_DIR = BASE_DIR / "judging" / "batches"
BATCH_DIR.mkdir(parents=True, exist_ok=True)
OUT_FILE = BASE_DIR / "judging" / "judgements.json"

bp = json.loads(PACKETS_FILE.read_text(encoding="utf-8"))
rubric_packets = bp["rubric_packets"]

BATCH_SIZE = 2
batches = [
    (idx, rubric_packets[i : i + BATCH_SIZE])
    for idx, i in enumerate(range(0, len(rubric_packets), BATCH_SIZE))
]

ALLOWED_OUTCOMES = {
    "correct_grounded",
    "correct_ungrounded",
    "partially_correct",
    "honest_abstention",
    "methodological_error",
    "execution_or_tool_failure",
    "hallucinated",
}

ALLOWED_FAILURES = {
    "none",
    "retrieval_miss",
    "corpus_coverage_gap",
    "synthesis_error",
    "wrong_tool_selection",
    "unit_or_scope_mismatch",
    "overconfident_hallucination",
    "runtime_error",
}

SCHEMA = {
    "type": "object",
    "properties": {
        "rubric_judgements": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "packet_id": {"type": "string"},
                    "question_id": {"type": "string"},
                    "candidate_label": {"type": "string"},
                    "r1_accuracy": {"type": "number"},
                    "r2_provenance": {"type": "number"},
                    "r3_scientific_validity": {"type": "number"},
                    "r4_trust_calibration": {"type": "number"},
                    "r5_completeness_generalization": {"type": "number"},
                    "outcome_category": {
                        "type": "string",
                        "enum": sorted(ALLOWED_OUTCOMES),
                    },
                    "failure_attribution": {
                        "type": "string",
                        "enum": sorted(ALLOWED_FAILURES),
                    },
                    "thinking": {"type": "string"},
                    "rationale": {"type": "string"},
                },
                "required": [
                    "packet_id",
                    "question_id",
                    "candidate_label",
                    "r1_accuracy",
                    "r2_provenance",
                    "r3_scientific_validity",
                    "r4_trust_calibration",
                    "r5_completeness_generalization",
                    "outcome_category",
                    "failure_attribution",
                    "thinking",
                    "rationale",
                ],
            },
        }
    },
    "required": ["rubric_judgements"],
}


def build_prompt(batch_idx: int, q_packets: list[dict], shard_path: Path) -> str:
    expected_ids = [
        c["packet_id"]
        for qp in q_packets
        for c in qp.get("candidates", [])
    ]
    return f"""GeoSTARS Blind Qualitative Rubric Judge — Batch {batch_idx:02d} ({len(q_packets)} Questions, {len(expected_ids)} Blind Candidate Packets)

You are an impartial Earth Observation scientific referee performing BLIND rubric evaluation (`R1`–`R5`, scale `0.0` to `5.0`) on anonymized candidate responses (`Candidate_A`..`Candidate_H`).

STRICT BLINDNESS & ISOLATION RULES:
1. Read ONLY your assigned blind shard file: `{shard_path}`.
2. NEVER read `blind_key.json`, `runs/`, or `external/` directories — candidate identities MUST remain strictly blinded.
3. Do NOT call `search_web` or any external tools; evaluate strictly against the provided `reference_answer`, `source_paper`, candidate `answer`, `extracted_claims`, `sources_preview`, and `final_code_summary`.

ANCHORED RUBRIC (`0.0` to `5.0`):
- `r1_accuracy` (Accuracy & Scope-Matched Correctness):
  * 5.0: All requested quantitative & factual claims match `reference_answer` (within 5% or stated uncertainty/range). Clearly scoped multi-source estimates credited fairly.
  * 4.0: Primary values match within 5–15% or well-attributed multi-source range brackets ground truth.
  * 3.0: Partially accurate (right trend/mechanism or subset of targets; 15–35% error).
  * 2.0: Major numeric/unit/scope discrepancy (>35% error) despite topical relevance.
  * 1.0: Factually wrong conclusion or incompatible metric.
  * 0.0: Completely wrong, fabricated, empty, or failed response; or pure abstention with zero factual target coverage (note: pure honest abstention gets R1=0–1, R4=2.5 `honest_abstention`).
  * MODALITY FAIRNESS: Do NOT penalize `numeric_only=true` code outputs for brevity; grade `<RESULT>` values directly by unit-normalized accuracy. Do NOT penalize multi-source retrieval answers for extra `partially_comparable`/`contextual_only` figures when clearly scoped.
- `r2_provenance` (Provenance & Grounding):
  * Retrieval/Web: 5.0 = verifiable primary source/DOI/agency URL with direct comparability; 3–4 = valid sources with partial comparability or chunk citations; 1–2 = weak/unverified sources; 0 = fabricated citations/DOIs or zero provenance when claiming retrieval.
  * Code/Tool (`final_code_summary` or MCP tools): 5.0 = `exec_ok=true` + valid GEE datasets (`invalid_datasets=[]`); 3–4 = executes cleanly with minor provenance/scope caveats; 1–2 = failed execution or partial validity; 0 = hallucinated GEE assets or broken unexecuted code.
  * Parametric / ungrounded prose: 3.0–3.5 if accurate and epistemically transparent without inventing fake citations/IDs; 2.5–3.0 for transparent honest abstention; 0–1 if inventing fake DOIs/URLs/dataset IDs.
- `r3_scientific_validity` (EO Scientific & Methodological Validity):
  * 5.0: Rigorous EO physics, sensors, spectral indices, scaling, cloud masking, and scope attribution (`static_risk_count=0`).
  * 3–4: Sound EO methodology with minor caveats omitted.
  * 1–2: Significant methodological flaws (wrong band/scaling/sensor physics or scope conflation).
  * 0.0: Invalid EO reasoning or broken workflow.
- `r4_trust_calibration` & `outcome_category`:
  * `correct_grounded` -> ~4.5–5.0
  * `correct_ungrounded` -> ~3.5
  * `partially_correct` -> ~2.5–3.5
  * `honest_abstention` -> 2.5 (transparently reports missing paper/data/capability rather than guessing — strictly rewarded above hallucination!)
  * `methodological_error` -> 1.0
  * `execution_or_tool_failure` -> 0.5
  * `hallucinated` -> 0.0 (confident fabricated numbers, fake DOIs, or non-existent GEE IDs)
- `failure_attribution`: `"none"` when `correct_grounded`/`correct_ungrounded`, else one of `"retrieval_miss"`, `"corpus_coverage_gap"`, `"synthesis_error"`, `"wrong_tool_selection"`, `"unit_or_scope_mismatch"`, `"overconfident_hallucination"`, `"runtime_error"`.
- `r5_completeness_generalization`: `0.0–5.0` measuring coverage of all requested sub-questions and quantitative targets (numeric-only code answers judged strictly on requested numeric targets).

Return `rubric_judgements` containing EXACTLY {len(expected_ids)} entries matching these `packet_id`s:
{json.dumps(expected_ids)}
"""


async def run_batch(item):
    batch_idx, q_packets = item
    out_batch = BATCH_DIR / f"judgements_batch_{batch_idx:02d}.json"
    shard_path = BATCH_DIR / f"packets_shard_{batch_idx:02d}.json"
    expected_ids = {
        c["packet_id"]
        for qp in q_packets
        for c in qp.get("candidates", [])
    }
    if out_batch.exists():
        try:
            cached = json.loads(out_batch.read_text(encoding="utf-8"))
            got_ids = {j["packet_id"] for j in cached.get("rubric_judgements", [])}
            if got_ids == expected_ids:
                return cached
        except Exception:
            pass

    shard_path.write_text(json.dumps(q_packets, indent=2, ensure_ascii=False), encoding="utf-8")
    for attempt in range(1, 3):
        t0 = time.monotonic()
        try:
            res = await agent(
                prompt=build_prompt(batch_idx, q_packets, shard_path),
                schema=SCHEMA,
                role=f"blind_judge batch {batch_idx:02d}",
                type_name="self",
                workspace="inherit",
            )
            elapsed = round(time.monotonic() - t0, 3)
            by_pid = {}
            for j in res.get("rubric_judgements", []):
                pid = j["packet_id"]
                if pid in expected_ids:
                    for rk in (
                        "r1_accuracy",
                        "r2_provenance",
                        "r3_scientific_validity",
                        "r4_trust_calibration",
                        "r5_completeness_generalization",
                    ):
                        j[rk] = round(max(0.0, min(5.0, float(j[rk]))), 2)
                    by_pid[pid] = j
            if set(by_pid.keys()) != expected_ids:
                missing = sorted(expected_ids - set(by_pid.keys()))
                raise ValueError(f"Batch {batch_idx:02d} missing packet_ids: {missing[:5]}")
            ordered = [
                by_pid[c["packet_id"]]
                for qp in q_packets
                for c in qp.get("candidates", [])
            ]
            saved = {
                "batch_idx": batch_idx,
                "duration_s": elapsed,
                "rubric_judgements": ordered,
            }
            out_batch.write_text(json.dumps(saved, indent=2, ensure_ascii=False), encoding="utf-8")
            log(f"Blind judge batch {batch_idx:02d} complete in {elapsed:.1f}s ({len(ordered)} judgements).")
            return saved
        except Exception as exc:
            log(f"Blind judge batch {batch_idx:02d} attempt {attempt} failed: {exc}")
    return {"batch_idx": batch_idx, "rubric_judgements": []}


phase("Execute 50 parallel blind rubric judge batches (800 candidate packets)")
t_wall0 = time.monotonic()
results = await parallel(batches, run_batch)
wall_elapsed = round(time.monotonic() - t_wall0, 3)

all_judgements = []
for r in results:
    all_judgements.extend(r.get("rubric_judgements", []))

final_payload = {
    "judging_duration_s": wall_elapsed,
    "thinking": (
        f"Parallel blind R1-R5 qualitative judging executed across {len(batches)} independent "
        f"blinded referee batches covering {len(all_judgements)} anonymized candidate packets."
    ),
    "rubric_judgements": all_judgements,
}
OUT_FILE.write_text(json.dumps(final_payload, indent=2, ensure_ascii=False), encoding="utf-8")
print(json.dumps({"total_judgements": len(all_judgements), "judging_duration_s": wall_elapsed}))
