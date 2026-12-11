---
name: geostars-validation
description: >
  Orchestrates the ordered 8-step GeoSTARS Earth Observation validation workflow
  across the seven local `geostars-*` MCP servers (integrity, sanity, compatibility,
  formulas + inline arithmetic, replication, factuality, sensitivity) plus Step 8
  literature & web review (`geostars-litwebreview` skill), producing a cohesively styled
  output bundle: a live-updating validation audit report (`validation_report.html`), a
  question-specific scientific HTML report (`question_report.html`) with answers, KPI
  cards, interactive sensitivity graphs, zoomable DAG, external literature/web context,
  and surfaced caveats, plus a top-level asset directory (`index.html`). Use when
  auditing or validating an EO question answer, Mermaid DAG, and GEE analysis script.
compatibility: >
  Requires Docker, the seven local `geostars-*` MCP servers (`geostars-integrity`,
  `geostars-sanity`, `geostars-compatibility`, `geostars-formulas`,
  `geostars-replication`, `geostars-factuality`, `geostars-sensitivity`), and sibling
  skills `gee-analysis` (Steps 5 and 7) and `geostars-litwebreview` (Step 8).
---

# GeoSTARS Validation Workflow (`geostars-validation`)

Run all **8 validation steps in strict order** independently: delegate deterministic checks,
STAC/GEE lookups, numerical comparisons, perturbations, and statistics to the seven
`geostars-*` MCP servers (Steps 1–7), delegate Step 8 (`litwebreview`) to the
**`geostars-litwebreview` skill** (`./scripts/litreview` + live web search across journals,
arXiv, government/space agencies, scientific communities, news, and web), and own semantic
reasoning and independent GEE code execution. Update the live HTML reports before and after
**every single step** so the user can keep `index.html` or `validation_report.html` open in
their browser and watch live progress.

## Non-Branching Execution Rule

- Execute **all 8 steps independently in order (`1 -> 8`)**. Do **not** skip Step 6
  (`factuality`) when Step 5 (`replication`) passes, do **not** skip Step 7 (`sensitivity`)
  solely because Step 5 failed, and do **not** skip Step 8 (`litwebreview`) solely because
  earlier steps passed or warned.
- Skip a step **only** when a required input or capability is unavailable:
  - If no Mermaid graph is provided (and none can be extracted), skip Steps 1–7 with a clear
    reason (Step 8 `litwebreview` may still evaluate the candidate answer against external
    literature and web evidence).
  - Skip Step 7 (`sensitivity`) if no satisfactory runnable GEE code (or baseline execution)
    is available to execute the perturbed graphs.
  - Skip Step 5 (`replication`) only if live GEE execution is unavailable or no runnable code
    can be executed.
  - Skip Step 8 (`litwebreview`) only if external scholarly/web search access is unavailable.

## Step 0: Initialize the Output Folder & Live HTML Reports Immediately

**Always run `./scripts/valreport` from the top-level question output folder** (for example,
`cd /path/to/valencia_floods_2024`), **not** from inside `validation_out/`. Because the
container mounts `${PWD}` at `/workspace`, running from the top-level question folder ensures
`./scripts/valreport` writes **`index.html` at the top level of the question folder** (e.g.,
`./index.html`, never buried under `validation_out/index.html`) and recursively indexes
**every** asset generated across the entire folder (`.json`, `.md`, `.html`, `.py`, `.txt`,
`.mmd`, `.png`, `validation_out/`, `sensitivity_out/`, and any other file type).

Before calling Step 1, initialize the state file, live validation dashboard
(`validation_out/validation_report.html`), and top-level live asset index (`./index.html`)
using `./scripts/valreport`:

```bash
# Run from the top-level question output folder (e.g. valencia_floods_2024/)
./scripts/valreport init \
  --output-dir ./validation_out \
  --index-root . \
  --question-id q001 \
  --question "What was the mean NDVI..." \
  --graph-file ./graph.mmd \
  --code-file ./analysis.py \
  --answer-file ./answer.txt
```

- When `--output-dir` is a validation subfolder (`validation_out`, `validation`, `val_out`,
  or `validation_results`), `--index-root` also defaults automatically to its parent folder
  (`.`), placing `index.html` at the top level of the question output folder.
- If you are validating a `QuestionRecord` JSON produced by `gee-analysis`, pass
  `--record-file ./question_record.json` (which auto-populates question, graph, code, and
  answer). Optional `--ground-truth-file ./ground_truth.json` attaches reference steps/answers.

**Immediately share the returned `report_html` and top-level `index_html` paths with the
user** so they can open `index.html` or `validation_report.html` in their browser (both
auto-refresh every 3 seconds until finalized and share the same warm editorial styling).

## Ordered 8-Step Execution Protocol

For every step `<step>` in `integrity`, `sanity`, `compatibility`, `formulas`, `replication`,
`factuality`, `sensitivity`, `litwebreview`:

1. Call `./scripts/valreport start-step --state <state.json> --step <step>` **before**
   running the step.
2. Execute that step's `geostars-<step>` MCP tools (Steps 1–7) or the `geostars-litwebreview`
   skill (Step 8), along with host-agent reasoning, GEE execution, or live web searches where
   applicable.
3. Persist the returned canonical `ComponentResult` JSON and immediately run
   `./scripts/valreport finish-step --state <state.json> --step <step> --result-file <res.json>`
   (or `./scripts/valreport skip-step --state <state.json> --step <step> --reason "..."`).

### Step-by-Step Summary

| # | Step | Component | Actions |
| :-: | :--- | :--- | :--- |
| 1 | `integrity` | `geostars-integrity` (MCP) | Call `check_integrity(graph_raw)`. If `FAIL`, call `prepare_graph_fix`, repair the Mermaid DAG (up to 2 rounds), call `valreport record-correction`, and re-check with `check_integrity`. Use the repaired graph for Steps 2–7. |
| 2 | `sanity` | `geostars-sanity` (MCP) | Call `prepare_sanity(question, graph_raw)`, review/refine extracted `{dataset, date_periods, aois, bands}`, then call `verify_sanity(question, graph_raw, extractions=...)` for SAN-01 scope, STAC metadata/bands, and live GEE availability. |
| 3 | `compatibility` | `geostars-compatibility` (MCP) | Call `prepare_compatibility(question, graph_raw, sanity_metadata=...)`, review the 4 EO coherence criteria yourself, then submit findings to `evaluate_compatibility(findings=...)`. |
| 4 | `formulas` | `geostars-formulas` (MCP) | Call `check_formulas(question, graph_raw, code=..., response_text=..., check_arithmetic=True)` to verify spectral indices, bands, unit conversions, and inline safe-AST arithmetic + mean-vs-outlier appropriateness (`MTH-01..02`). |
| 5 | `replication` | `geostars-replication` (MCP) | Call `prepare_replication(question, graph_raw)`. Independently re-execute the DAG on GEE (e.g., via `gee-analysis` `./scripts/gee exec run`) to produce fresh `<RESULT>` XML output, then call `evaluate_replication(replicated_output=..., ground_truth=..., response_text=...)`. |
| 6 | `factuality` | `geostars-factuality` (MCP) | Runs independently regardless of Step 5 outcome. Call `prepare_factuality(question, graph_raw, code=..., replication_metadata=...)`, inspect for `FAC-01` (`code_inspection`) and `FAC-02` (`weak_points`), then call `evaluate_factuality(findings=...)`. |
| 7 | `sensitivity` | `geostars-sensitivity` (MCP) | Runs independently whenever satisfactory runnable GEE code is available. Call `generate_perturbations(graph_raw)`. Execute each applicable perturbed graph via `gee-analysis`, then call `evaluate_sensitivity(baseline_value=..., axis_results=...)`. If no satisfactory runnable code is available, call `evaluate_sensitivity(unavailable_reason="...")` or `valreport skip-step`. |
| 8 | `litwebreview` | `geostars-litwebreview` (Skill) | Runs after Steps 1–7 to compare the candidate answer **together with Steps 1–7 outcomes and caveats** against external literature and live web evidence (peer-reviewed journals, arXiv preprints, government & space agencies, scientific community reports, reputable news, and other relevant web sources). Follow `geostars-litwebreview`: run `./scripts/litreview prepare --state ...`, run `./scripts/litreview search` + live web searches, write `litwebreview_evidence.json`, run `./scripts/litreview evaluate` (producing `step8_litwebreview.json` + `litwebreview_report.md`), and pass the result to `./scripts/valreport finish-step --step litwebreview`. |

## Step 9: Author the Question Brief & Finalize All Reports + Top-Level Asset Index

After Step 8 completes, synthesize a concise `question_brief.json` inside `validation_out/`
(following [references/question_brief_schema.md](references/question_brief_schema.md)) capturing:
- A clear editorial title and plain-language `executive_summary` directly answering the EO
  question with actual numbers and units.
- Curated hero `kpis` (with sensitivity ranges when Step 7 or `gee-analysis` sweep data
  exist).
- Optional domain-specific `charts` (Chart.js line/bar) and `breakdown_tables` if the
  answer spans multiple years, regions, or sub-questions.
- Up to 3 concise `methodology_notes` explaining key EO/GEE design choices.
- Structured `caveats` documenting every scientific nuance, assumption, external literature
  discrepancy, and warning/critical issue surfaced across Steps 1–8 (with `check_ids` and an
  `interpretation` takeaway; any uncovered `WARNING`/`CRITICAL` validation findings are also
  appended automatically).
- Linked workspace `artifacts` (interactive `*_map.html`, GEE script, `sensitivity_results.json`,
  `litwebreview_report.md`, `QuestionRecord` JSON).

Then finalize the validation run (from the top-level question output folder), which
atomically generates **all three** cross-linked editorial HTML pages —
`validation_out/validation_report.html` (auto-refresh removed),
`validation_out/question_report.html` (or custom `--question-report <topic-slug>.html`), and
top-level **`./index.html`** (generated **last** at the question folder root so it
recursively indexes every `.json`, `.md`, `.html`, `.py`, `.txt`, plot, DAG, and other file
across the entire question folder and all subdirectories):

```bash
./scripts/valreport finalize \
  --state ./validation_out/validation_state.json \
  --index-root . \
  --narrative-file ./validation_out/question_brief.json \
  [--sensitivity-sweep-file ./sensitivity_out/sensitivity_results.json] \
  [--question-report ./validation_out/question_report.html]
```

If any additional files are added anywhere under the question folder after finalization,
refresh the top-level `index.html` at any time with:

```bash
./scripts/valreport build-index --output-dir .
```

Share the top-level **`index.html`** (complete output bundle index), **`question_report.html`**
(the scientific answer report with KPIs, sensitivity graphs, zoomable DAG, external literature
context, and caveats), and **`validation_report.html`** (the 8-step audit trail) with the user.

## References

- Detailed MCP tool inputs, schemas, and `gee-analysis` handoff: [references/workflow_steps.md](references/workflow_steps.md)
- Complete `./scripts/valreport` CLI options and JSON state format: [references/report_cli.md](references/report_cli.md)
- `question_brief.json` schema and example for `question_report.html`: [references/question_brief_schema.md](references/question_brief_schema.md)
