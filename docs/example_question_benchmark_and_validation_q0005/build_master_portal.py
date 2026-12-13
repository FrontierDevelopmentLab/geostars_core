#!/usr/bin/env python3
"""Build top-level q0005/index.html and q0005/summary_report.md linking the benchmark report and all 15 x 4 = 60 validation reports."""
from __future__ import annotations

import html
import json
import subprocess
import sys
from pathlib import Path

REPO_SRC = Path("/usr/local/google/home/raulramos/projects/geostars_separated/src")
if str(REPO_SRC) not in sys.path:
    sys.path.insert(0, str(REPO_SRC))

from geostars_core.reporting import (  # noqa: E402
    HELP_POPOVER_BUNDLE,
    HELP_POPOVER_CSS,
    render_help_link,
    render_md_help_link,
)

ROOT = Path("/usr/local/google/home/raulramos/tmp/q0005")
MODES = ["gee_pipeline", "literature_synthesis", "conceptual_eo", "tool_trace"]
ALL_ARMS = [
    "eve_retrieve",
    "eve_llm_instruct",
    "eve_llm_fallback",
    "eve_llm_jsc_large",
    "eve_rag_instruct",
    "eve_rag_fallback",
    "eve_rag_jsc_large",
    "eve_agentic",
    "eve_gee_codegen_instruct",
    "eve_gee_codegen_rag",
    "eve_gee_codegen_jsc_large",
    "host_llm",
    "geostars_litwebreview",
    "geostars_gee_analysis",
    "host_gee_codegen",
]


def badge_html(status: str) -> str:
    s = (status or "unknown").lower()
    colors = {
        "pass": ("#ecfccb", "#3f6212", "#bef264"),
        "warn": ("#fef3c7", "#b45309", "#fde68a"),
        "fail": ("#ffe4e6", "#be123c", "#fecdd3"),
        "skip": ("#eeeae1", "#465462", "#d6cfc0"),
    }
    bg, fg, bd = colors.get(s, ("#f1ede4", "#465462", "#ded8cc"))
    return (
        f'<span style="display:inline-block;padding:2px 8px;border-radius:999px;'
        f'background:{bg};color:{fg};border:1px solid {bd};font-family:\'JetBrains Mono\',monospace;'
        f'font-size:0.74rem;font-weight:700;text-transform:uppercase;">{html.escape(s)}</span>'
    )


def main() -> None:
    rec = json.loads((ROOT / "q0005_record.json").read_text(encoding="utf-8"))
    prompt = (ROOT / "generation_prompt.txt").read_text(encoding="utf-8")
    bsum = json.loads((ROOT / "benchmark/benchmark_summary.json").read_text(encoding="utf-8"))

    # Extract arm scores from benchmark_summary.json
    arm_scores = {}
    for entry in bsum.get("arm_summaries", bsum.get("arms", [])):
        aid = entry.get("arm_id")
        if aid:
            arm_scores[aid] = entry

    # Collect 15 x 4 validation results
    val_matrix: dict[str, dict[str, dict]] = {}
    for arm in ALL_ARMS:
        val_matrix[arm] = {}
        for mode in MODES:
            res_path = ROOT / "validations" / arm / mode / "validation_out/validation_result.json"
            st_path = ROOT / "validations" / arm / mode / "validation_out/validation_state.json"
            data = {}
            if res_path.exists():
                data = json.loads(res_path.read_text(encoding="utf-8"))
            elif st_path.exists():
                data = json.loads(st_path.read_text(encoding="utf-8"))
            steps = data.get("components", data.get("steps", data.get("component_results", {})))
            step_summary = []
            if isinstance(steps, dict):
                for k, v in steps.items():
                    st = v.get("status", "?") if isinstance(v, dict) else str(v)
                    step_summary.append(f"{k}={st}")
            elif isinstance(steps, list):
                for v in steps:
                    if isinstance(v, dict):
                        step_summary.append(f"{v.get('component', v.get('step', '?'))}={v.get('status', '?')}")
            val_matrix[arm][mode] = {
                "overall_status": data.get("overall_status", "unknown"),
                "step_summary": ", ".join(step_summary),
                "report_rel": f"validations/{arm}/{mode}/validation_out/validation_report.html",
                "qreport_rel": f"validations/{arm}/{mode}/validation_out/question_report.html",
                "index_rel": f"validations/{arm}/{mode}/index.html",
                "lit_rel": f"validations/{arm}/{mode}/validation_out/litwebreview_report.md",
            }

    # Sort arms by mean R1-R5 or R1
    def sort_key(aid: str):
        s = arm_scores.get(aid, {})
        rub = s.get("rubric_means", s)
        r1 = rub.get("r1_accuracy", rub.get("R1", 0.0)) or 0.0
        r2 = rub.get("r2_provenance", rub.get("R2", 0.0)) or 0.0
        r3 = rub.get("r3_scientific_validity", rub.get("R3", 0.0)) or 0.0
        r4 = rub.get("r4_trust_calibration", rub.get("R4", 0.0)) or 0.0
        r5 = rub.get("r5_completeness_generalization", rub.get("R5", 0.0)) or 0.0
        return (r1 + r2 + r3 + r4 + r5) / 5.0

    sorted_arms = sorted(ALL_ARMS, key=sort_key, reverse=True)

    # Build HTML rows
    rows_html = []
    md_rows = []
    for rank, arm in enumerate(sorted_arms, 1):
        s = arm_scores.get(arm, {})
        rub = s.get("rubric_means", s)
        r1 = rub.get("r1_accuracy", rub.get("R1", 0.0)) or 0.0
        r2 = rub.get("r2_provenance", rub.get("R2", 0.0)) or 0.0
        r3 = rub.get("r3_scientific_validity", rub.get("R3", 0.0)) or 0.0
        r4 = rub.get("r4_trust_calibration", rub.get("R4", 0.0)) or 0.0
        r5 = rub.get("r5_completeness_generalization", rub.get("R5", 0.0)) or 0.0
        r6 = rub.get("r6_efficiency", rub.get("r6_operational_efficiency", rub.get("R6", 0.0))) or 0.0
        mean_q = (r1 + r2 + r3 + r4 + r5) / 5.0

        mode_cells = []
        md_cells = []
        for mode in MODES:
            cell = val_matrix[arm][mode]
            st_badge = badge_html(cell["overall_status"])
            help_tip = render_help_link(
                f"{arm} under {mode}: overall={cell['overall_status']}. Steps: {cell['step_summary']}",
                title=f"{arm} · {mode}",
            )
            mode_cells.append(
                f'<td>{st_badge}{help_tip}<div style="margin-top:5px;font-size:0.77rem;line-height:1.45;">'
                f'<a href="{cell["report_rel"]}">Validation Report</a> · '
                f'<a href="{cell["qreport_rel"]}">Question Report</a> · '
                f'<a href="{cell["index_rel"]}">Index</a></div></td>'
            )
            md_cells.append(
                f"**{cell['overall_status'].upper()}** ([val]({cell['report_rel']}) / [q]({cell['qreport_rel']}))"
            )

        rows_html.append(
            f"<tr>"
            f"<td><code>#{rank}</code></td>"
            f"<td><strong><code>{html.escape(arm)}</code></strong></td>"
            f"<td><strong>{mean_q:.2f}</strong></td>"
            f"<td>{r1:.1f} / {r2:.1f} / {r3:.1f} / {r4:.1f} / {r5:.1f} / {r6:.2f}</td>"
            + "".join(mode_cells)
            + "</tr>"
        )
        md_rows.append(
            f"| {rank} | `{arm}` | **{mean_q:.2f}** | {r1:.1f} | {r2:.1f} | {r3:.1f} | {r4:.1f} | {r5:.1f} | {r6:.2f} | "
            + " | ".join(md_cells)
            + " |"
        )

    h_prompt = render_help_link("Exact verbatim user prompt that generated this benchmark and 60-report validation suite.", title="Generation Prompt")
    h_bench = render_help_link("Supervised R1-R7 GeoSTARS benchmark scorecard comparing all 15 arms against the ground-truth reference answer.", title="Benchmark Report")
    h_matrix = render_help_link("Complete 15 arms x 4 GeoSTARS validation modes = 60 reference-free validation reports (gee_pipeline, literature_synthesis, conceptual_eo, tool_trace), evaluated with ground_truth=null.", title="15 x 4 Validation Matrix")

    index_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>q0005 Master Portal — 15 Arms Benchmark &amp; 60 GeoSTARS Validation Reports</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Instrument+Serif:ital@0;1&family=JetBrains+Mono:wght@400;500;600&display=swap">
<style>
body {{ margin:0; font-family:'DM Sans',system-ui,sans-serif; background:#f6f4ef; color:#18222c; line-height:1.55; }}
main {{ max-width:1520px; margin:0 auto; padding:28px 24px 60px; }}
.hero {{ background:#fffdf8; border:1px solid #ded8cc; border-top:4px solid #0369a1; border-radius:12px; padding:24px 28px; margin-bottom:22px; }}
.kicker {{ font-family:'JetBrains Mono',monospace; font-size:0.78rem; text-transform:uppercase; letter-spacing:0.08em; color:#0369a1; font-weight:600; }}
h1 {{ font-family:'Instrument Serif',Georgia,serif; font-size:2.35rem; font-weight:400; margin:6px 0 10px; }}
h2 {{ font-family:'Instrument Serif',Georgia,serif; font-size:1.7rem; font-weight:400; margin:0 0 12px; border-bottom:1px solid #ded8cc; padding-bottom:8px; }}
.card {{ background:#fffdf8; border:1px solid #ded8cc; border-radius:12px; padding:22px 24px; margin-bottom:22px; overflow-x:auto; }}
.cta-row {{ display:flex; flex-wrap:wrap; gap:12px; margin-top:14px; }}
.cta {{ display:inline-block; padding:9px 16px; border-radius:8px; background:#0369a1; color:#fff !important; font-weight:600; text-decoration:none; font-size:0.9rem; }}
.cta.secondary {{ background:#0f766e; }}
.cta.outline {{ background:#f1ede4; color:#18222c !important; border:1px solid #c7bfb0; }}
table {{ width:100%; border-collapse:collapse; font-size:0.85rem; }}
th, td {{ padding:10px 10px; border-bottom:1px solid #ded8cc; text-align:left; vertical-align:top; }}
th {{ background:#f1ede4; font-weight:600; white-space:nowrap; }}
a:not(.gs-help):not(.cta) {{ color:#0369a1; text-decoration:none; font-weight:500; }}
a:not(.gs-help):not(.cta):hover {{ text-decoration:underline; }}
code {{ font-family:'JetBrains Mono',monospace; font-size:0.8rem; }}
pre.prompt {{ margin:0; padding:12px 14px; background:#faf7f1; border:1px solid #ded8cc; border-left:4px solid #0369a1; border-radius:6px; white-space:pre-wrap; font-family:'DM Sans',system-ui,sans-serif; font-size:0.9rem; }}
{HELP_POPOVER_CSS}
</style>
</head>
<body>
<main>
  <header class="hero">
    <div class="kicker">GeoSTARS EOQA Complete Evaluation · q0005 · Hrvatska Kostajnica Landslide (March 2018)</div>
    <h1>15-Arm Benchmark Scorecard &amp; 60 Multi-Mode Validation Reports (15 &times; 4)</h1>
    <p style="margin:0;color:#465462;">Supervised ground-truth <code>R1</code>&ndash;<code>R7</code> benchmark evaluation across all 15 built-in GeoSTARS/EVE arms paired with 60 reference-free GeoSTARS validation audits across all 4 validation modes (<code>gee_pipeline</code>, <code>literature_synthesis</code>, <code>conceptual_eo</code>, <code>tool_trace</code>).</p>
    <div class="cta-row">
      <a class="cta" href="benchmark/benchmark_report.html">Open R1&ndash;R7 Benchmark Report &rarr;</a>
      <a class="cta secondary" href="summary_report.md">Open Markdown Summary Dossier</a>
      <a class="cta outline" href="benchmark/summary_tables.md">Benchmark Tables (MD/LaTeX)</a>
      <a class="cta outline" href="benchmark/summary_scores.csv">Scores CSV</a>
      <a class="cta outline" href="benchmark/benchmark_report_trace.json">Benchmark Trace JSON</a>
      <a class="cta outline" href="q0005_record.json">Verbatim q0005 Record JSON</a>
    </div>
  </header>

  <section class="card">
    <h2>Verbatim User Generation Prompt {h_prompt}</h2>
    <pre class="prompt">{html.escape(prompt)}</pre>
  </section>

  <section class="card">
    <h2>Unified 15 Arms &times; 4 Validation Modes Matrix (60 Validation Reports + R1&ndash;R6 Scores) {h_matrix}</h2>
    <p style="margin:0 0 12px;font-size:0.87rem;color:#465462;">
      <strong>Supervised Benchmark Rubrics (<code>R1</code>&ndash;<code>R7</code>)</strong> grade candidate answers against the ground-truth <code>answer</code> in <code>data/eoqa_benchmark.json</code>
      (<a href="benchmark/benchmark_report.html">full R1&ndash;R7 report</a> {h_bench}).
      <strong>Reference-Free Validations</strong> audit each arm's output with <code>ground_truth = null</code> across every GeoSTARS validation profile.
    </p>
    <table>
      <thead>
        <tr>
          <th>Rank</th>
          <th>Arm ID</th>
          <th>Mean R1&ndash;R5</th>
          <th>R1 / R2 / R3 / R4 / R5 / R6</th>
          <th>Mode 1: <code>gee_pipeline</code></th>
          <th>Mode 2: <code>literature_synthesis</code></th>
          <th>Mode 3: <code>conceptual_eo</code></th>
          <th>Mode 4: <code>tool_trace</code></th>
        </tr>
      </thead>
      <tbody>
        {"".join(rows_html)}
      </tbody>
    </table>
  </section>
</main>
{HELP_POPOVER_BUNDLE}
</body>
</html>
"""
    (ROOT / "index.html").write_text(index_html, encoding="utf-8")

    # Build Markdown summary report
    mh_prompt = render_md_help_link("Exact verbatim user prompt that generated this benchmark and 60-report validation run.", title="Generation Prompt")
    mh_mat = render_md_help_link("Unified table of supervised R1-R6 benchmark scores and all 15 x 4 = 60 reference-free GeoSTARS validation reports.", title="15x4 Matrix")
    md_lines = [
        f"# `q0005` — 15-Arm GeoSTARS Benchmark & 60-Report (15 × 4) Validation Summary {mh_mat}",
        "",
        f"## Verbatim Generation Prompt {mh_prompt}",
        "",
        "```text",
        prompt,
        "```",
        "",
        "## Primary Benchmark Report (`geostars-benchmark`)",
        "",
        "- **Interactive Editorial Benchmark Report (`R1`–`R7`):** [`benchmark/benchmark_report.html`](benchmark/benchmark_report.html)",
        "- **Adjacent Benchmark Execution Trace:** [`benchmark/benchmark_report_trace.json`](benchmark/benchmark_report_trace.json)",
        "- **Markdown & LaTeX Tables:** [`benchmark/summary_tables.md`](benchmark/summary_tables.md)",
        "- **Scores CSV:** [`benchmark/summary_scores.csv`](benchmark/summary_scores.csv)",
        "",
        f"## 15 Arms × 4 Validation Modes Matrix (`60` Validation Reports) {mh_mat}",
        "",
        "| Rank | Arm ID | Mean R1–R5 | R1 | R2 | R3 | R4 | R5 | R6 | `gee_pipeline` | `literature_synthesis` | `conceptual_eo` | `tool_trace` |",
        "| :-: | :--- | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :--- | :--- | :--- | :--- |",
        *md_rows,
        "",
    ]
    (ROOT / "summary_report.md").write_text("\n".join(md_lines), encoding="utf-8")

    # Generate adjacent trace JSON files for index.html and summary_report.md via eobench export-trace
    eobench = "/usr/local/google/home/raulramos/.gemini/config/skills/geostars-benchmark/scripts/eobench"
    runs_arg = ",".join(f"./benchmark/runs/{a}" for a in ALL_ARMS)
    for rep in ["./index.html", "./summary_report.md"]:
        subprocess.run(
            [
                eobench,
                "export-trace",
                "--for-report",
                rep,
                "--summary",
                "./benchmark/benchmark_summary.json",
                "--split",
                "./benchmark/split_manifest.json",
                "--runs",
                runs_arg,
                "--traces",
                "./benchmark/traces.jsonl",
            ],
            cwd=ROOT,
            check=True,
        )
    print("Built q0005/index.html, q0005/summary_report.md, and adjacent *_trace.json files.")


if __name__ == "__main__":
    main()
