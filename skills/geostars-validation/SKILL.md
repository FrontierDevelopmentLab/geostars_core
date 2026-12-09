---
name: geostars-validation
description: >
  Orchestrates the ordered 7-step GeoSTARS Earth Observation validation workflow
  across the seven local `geostars-*` MCP servers (integrity, sanity, compatibility,
  formulas + arithmetic, replication, factuality, and sensitivity), producing a
  comprehensive live-updating HTML progress report (`validation_report.html`) that
  updates atomically as each step starts and finishes. Use when auditing or validating
  an EO question answer, Mermaid DAG, and GEE analysis script (such as outputs from
  `gee-analysis`).
compatibility: >
  Requires Docker and the seven local `geostars-*` MCP servers installed via
  `scripts/install.sh` (`geostars-integrity`, `geostars-sanity`,
  `geostars-compatibility`, `geostars-formulas`, `geostars-replication`,
  `geostars-factuality`, `geostars-sensitivity`). Independent GEE execution in
  Steps 5 and 7 pairs with the `gee-analysis` skill.
---

# GeoSTARS Validation Workflow (`geostars-validation`)

Run all **7 validation steps in strict order** independently, delegating deterministic checks,
STAC/GEE lookups, numerical comparisons, perturbations, and statistics to the seven
`geostars-*` MCP servers while you (the host coding agent) handle semantic reasoning and
independent GEE code execution. Update the live HTML report before and after **every single
step** so the user can keep `validation_report.html` open in their browser and watch live
progress.

## Non-Branching Execution Rule

- Execute **all 7 steps independently in order (`1 -> 7`)**. Do **not** skip Step 6
  (`factuality`) when Step 5 (`replication`) passes, and do **not** skip Step 7
  (`sensitivity`) solely because Step 5 failed.
- Skip a step **only** when a required input or runnable artifact is unavailable:
  - If no Mermaid graph is provided (and none can be extracted), skip Steps 1–7 with a clear
    reason.
  - Skip Step 7 (`sensitivity`) if no satisfactory runnable GEE code (or baseline execution)
    is available to execute the perturbed graphs.
  - Skip Step 5 (`replication`) only if live GEE execution is unavailable or no runnable code
    can be executed.

## Step 0: Initialize the Live HTML Report Immediately

Before calling Step 1, initialize the state file and HTML report using `./scripts/valreport`:

```bash
./scripts/valreport init \
  --output-dir ./validation_out \
  --question-id q001 \
  --question "What was the mean NDVI..." \
  --graph-file ./graph.mmd \
  --code-file ./analysis.py \
  --answer-file ./answer.txt
```

If you are validating a `QuestionRecord` JSON produced by `gee-analysis`, pass
`--record-file ./question_record.json` (which auto-populates question, graph, code, and
answer). Optional `--ground-truth-file ./ground_truth.json` attaches reference steps/answers.

**Immediately share the returned `report_html` / `report_url` path with the user** so they
can open `validation_report.html` in their browser (it auto-refreshes every 3 seconds until
finalized).

## Ordered 7-Step Execution Protocol

For every step `<step>` in `integrity`, `sanity`, `compatibility`, `formulas`, `replication`,
`factuality`, `sensitivity`:

1. Call `./scripts/valreport start-step --state <state.json> --step <step>` **before**
   calling the MCP server.
2. Execute that step's `geostars-<step>` MCP tools (and host-agent reasoning or `gee-analysis`
   execution where applicable).
3. Persist the returned canonical `ComponentResult` JSON and immediately run
   `./scripts/valreport finish-step --state <state.json> --step <step> --result-file <res.json>`
   (or `./scripts/valreport skip-step --state <state.json> --step <step> --reason "..."`).

### Step-by-Step Summary

| # | Step | MCP Server | Actions |
| :-: | :--- | :--- | :--- |
| 1 | `integrity` | `geostars-integrity` | Call `check_integrity(graph_raw)`. If `FAIL`, call `prepare_graph_fix`, repair the Mermaid DAG (up to 2 rounds), call `valreport record-correction`, and re-check with `check_integrity`. Use the repaired graph for Steps 2–7. |
| 2 | `sanity` | `geostars-sanity` | Call `prepare_sanity(question, graph_raw)`, review/refine extracted `{dataset, date_periods, aois, bands}`, then call `verify_sanity(question, graph_raw, extractions=...)` for SAN-01 scope, STAC metadata/bands, and live GEE availability. |
| 3 | `compatibility` | `geostars-compatibility` | Call `prepare_compatibility(question, graph_raw, sanity_metadata=...)`, review the 4 EO coherence criteria yourself, then submit findings to `evaluate_compatibility(findings=...)`. |
| 4 | `formulas` | `geostars-formulas` | Call `check_formulas(question, graph_raw, code=..., response_text=..., check_arithmetic=True)` to verify spectral indices, bands, unit conversions, and Step 8 safe-AST inline arithmetic + mean-vs-outlier appropriateness. |
| 5 | `replication` | `geostars-replication` | Call `prepare_replication(question, graph_raw)`. Independently re-execute the DAG on GEE (e.g., via `gee-analysis` `./scripts/gee exec run`) to produce fresh `<RESULT>` XML output, then call `evaluate_replication(replicated_output=..., ground_truth=..., response_text=...)`. |
| 6 | `factuality` | `geostars-factuality` | Runs independently regardless of Step 5 outcome. Call `prepare_factuality(question, graph_raw, code=..., replication_metadata=...)`, inspect for `FAC-01` (`code_inspection`) and `FAC-02` (`weak_points`), then call `evaluate_factuality(findings=...)`. |
| 7 | `sensitivity` | `geostars-sensitivity` | Runs independently whenever satisfactory runnable GEE code is available. Call `generate_perturbations(graph_raw)`. Execute each applicable perturbed graph via `gee-analysis`, then call `evaluate_sensitivity(baseline_value=..., axis_results=...)`. If no satisfactory runnable code is available, call `evaluate_sensitivity(unavailable_reason="...")` or `valreport skip-step`. |

## Step 8: Finalize the Report

After Step 7 completes, finalize the run:

```bash
./scripts/valreport finalize --state ./validation_out/validation_state.json
```

This writes `validation_result.json`, removes `<meta http-equiv="refresh">` from
`validation_report.html`, and renders the final executive verdict banner.

## References

- Detailed MCP tool inputs, schemas, and `gee-analysis` handoff: [references/workflow_steps.md](references/workflow_steps.md)
- Complete `./scripts/valreport` CLI options and JSON state format: [references/report_cli.md](references/report_cli.md)
