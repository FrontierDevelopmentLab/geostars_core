#!/usr/bin/env python3
"""Prepare the 4 geostars-validation mode directories for a completed benchmark arm."""
import json
import shutil
import sys
from pathlib import Path

ROOT = Path("/usr/local/google/home/raulramos/tmp/q0005")
MODES = ["gee_pipeline", "literature_synthesis", "conceptual_eo", "tool_trace"]

def prepare_arm(arm_id: str) -> None:
    resp_path = ROOT / "benchmark" / "runs" / arm_id / "responses.jsonl"
    if not resp_path.exists():
        raise FileNotFoundError(f"Missing {resp_path}")
    rec = json.loads(resp_path.read_text(encoding="utf-8").splitlines()[0])

    # Determine rich answer text
    ans_text = rec.get("answer") or ""
    if arm_id == "geostars_litwebreview":
        ext_ans = ROOT / "benchmark/external/geostars_litwebreview/q0005/answer.txt"
        if ext_ans.exists():
            ans_text = ext_ans.read_text(encoding="utf-8")

    # Determine sources and tool_trace
    sources = rec.get("sources") or rec.get("citations") or []
    tool_calls = rec.get("tool_calls") or []
    tool_results = rec.get("tool_results") or []
    tool_trace = []
    if tool_calls or tool_results:
        tool_trace = tool_calls + tool_results
    elif arm_id == "eve_retrieve":
        tool_trace = [{
            "tool": "eve_retrieve",
            "endpoint": "POST /retrieve",
            "args": {"query": rec.get("raw_metadata", {}).get("query", "q0005"), "k": 5},
            "result_count": len(sources),
            "sources": sources,
        }]

    # Determine code / graph / question_record if present
    code_text = None
    fc = rec.get("final_code")
    if isinstance(fc, dict) and fc.get("script_code"):
        code_text = fc["script_code"]
        # Append execution stdout/error to answer_text if not already included so non-code modes see execution outcome too
        stdout = fc.get("stdout") or ""
        err = fc.get("error") or rec.get("raw_metadata", {}).get("gee_exec_error") or ""
        if stdout and stdout not in ans_text:
            ans_text = ans_text.rstrip() + "\n\n### GEE Container Execution Output\n" + stdout
        if err and err not in ans_text:
            ans_text = ans_text.rstrip() + f"\n\n### GEE Container Execution Error (`exec_ok=false`)\n{err}\n"

    ext_gee_dir = ROOT / "benchmark" / "external" / arm_id / "q0005"
    mmd_path = None
    qrec_path = None
    if ext_gee_dir.exists():
        for cand in ["pipeline.mmd", "graph.mmd"]:
            if (ext_gee_dir / cand).exists():
                mmd_path = ext_gee_dir / cand
                break
        if (ext_gee_dir / "question_record.json").exists():
            qrec_path = ext_gee_dir / "question_record.json"
        if code_text is None:
            for cand in ["solution.py", "q0005.py", "analysis.py"]:
                if (ext_gee_dir / cand).exists():
                    code_text = (ext_gee_dir / cand).read_text(encoding="utf-8")
                    break

    base = ROOT / "validations" / arm_id
    for mode in MODES:
        d = base / mode
        d.mkdir(parents=True, exist_ok=True)
        (d / "answer.txt").write_text(ans_text, encoding="utf-8")
        (d / "sources.json").write_text(json.dumps(sources, indent=2, ensure_ascii=False), encoding="utf-8")
        (d / "tool_trace.json").write_text(json.dumps(tool_trace, indent=2, ensure_ascii=False), encoding="utf-8")
        if code_text:
            (d / "analysis.py").write_text(code_text, encoding="utf-8")
        if mmd_path:
            shutil.copy2(mmd_path, d / "graph.mmd")
        if qrec_path:
            shutil.copy2(qrec_path, d / "question_record.json")
    print(f"Prepared 4 validation dirs for {arm_id}: ans={len(ans_text)} chars, sources={len(sources)}, tool_trace={len(tool_trace)}, has_code={bool(code_text)}, has_mmd={bool(mmd_path)}")

if __name__ == "__main__":
    for a in sys.argv[1:]:
        prepare_arm(a)
