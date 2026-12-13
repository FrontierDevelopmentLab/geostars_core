# Live Validation Report CLI Reference (`./scripts/valreport`)

All commands run inside the `geostars-skill-geostars-validation:latest` container (offline,
`mount_cwd = true`), emit JSON on `stdout`, and atomically regenerate `validation_report.html`
and `index.html` (in matching warm editorial styling, with `0o644` permissions) so an open
browser tab refreshes cleanly without partial writes.

## Commands

### `init`
Initializes `<output-dir>/validation_state.json`, `<output-dir>/validation_report.html`, and
`<index-root>/index.html` with all active steps for the selected validation mode in `pending` state
and `<meta http-equiv="refresh" content="3">` enabled.

Run from the **top-level question output folder** (so Docker mounts `${PWD}` at `/workspace`).
When `--index-root` is omitted and `--output-dir` is a validation subfolder (`validation_out`,
`validation`, `val_out`, or `validation_results`), `--index-root` automatically resolves to
its parent folder so `index.html` is placed at the top level of the question output folder.

```bash
./scripts/valreport init \
  --output-dir ./validation_out \
  [--index-root .] \
  [--question-id q001] \
  [--question "What is the mean NDVI..."] \
  [--question-file ./question.txt] \
  [--mode gee_pipeline|literature_synthesis|conceptual_eo|tool_trace|auto] \
  [--include-oracle] \
  [--graph-file ./graph.mmd] \
  [--code-file ./analysis.py] \
  [--answer-file ./answer.txt] \
  [--ground-truth-file ./ground_truth.json] \
  [--tool-trace-file ./tool_trace.json] \
  [--sources-file ./sources.json] \
  [--record-file ./question_record.json] \
  [--refresh-seconds 3]
```

- `--mode` selects the validation profile (defaults to `gee_pipeline` for backwards compatibility;
  pass `--mode auto` to infer from supplied inputs).
- `--include-oracle` appends the optional independent GEE computational oracle cross-check step
  (`oracle`, `ORC-00..03`) immediately before `calibration` on non-code modes.
- `--tool-trace-file` accepts a JSON list of tool call records (or `{"tool_calls": [...]}`).
- `--sources-file` accepts a JSON list of source metadata objects (or `{"sources": [...]}`).
- `--record-file` natively ingests `QuestionRecordModel` JSON created by `geostars-gee-analysis`
  (`./scripts/gee record ...`).

### `start-step`
Marks a step `running`, records its UTC start timestamp, and updates the HTML progress bar.
Valid `--step` names cover all active profile steps (`integrity`, `sanity`, `compatibility`,
`formulas`, `replication`, `factuality`, `sensitivity`, `litwebreview`, `claims`, `citations`,
`entailment`, `physics`, `calibration`, `tool_trace`, `oracle`).

```bash
./scripts/valreport start-step \
  --state ./validation_out/validation_state.json \
  --step integrity \
  [--note "Checking DAG structure"]
```

### `record-correction`
Appends a graph repair round to `correction_timeline` and updates the original vs. corrected
Mermaid diagram comparison in the HTML report.

```bash
./scripts/valreport record-correction \
  --state ./validation_out/validation_state.json \
  --step integrity \
  --round 1 \
  --issues "Cycle detected in graph." \
  --outcome pass \
  [--corrected-graph-file ./fixed_graph.mmd]
```

### `finish-step`
Records the canonical `ComponentResult` JSON returned by a `geostars-*` MCP server and
regenerates `validation_report.html`.

```bash
./scripts/valreport finish-step \
  --state ./validation_out/validation_state.json \
  --step integrity \
  --result-file ./integrity_result.json \
  [--corrected-graph-file ./fixed_graph.mmd] \
  [--note "Passed after 1 repair round"]
```

Alternatively pass inline JSON via `--result-json '{"component": ...}'` or pipe on `stdin`
with `--result-file -`.

### `skip-step`
Records a `skip` status for a step (for example Step 7 when no satisfactory runnable code is
available) and regenerates the HTML report.

```bash
./scripts/valreport skip-step \
  --state ./validation_out/validation_state.json \
  --step sensitivity \
  --reason "No satisfactory runnable GEE code available to perturb."
```

### `finalize`
Computes final `overall_status`, marks the run `completed`, writes
`<output-dir>/validation_result.json`, removes `<meta http-equiv="refresh">` from
`validation_report.html`, builds the cross-linked editorial question-specific report
(`question_report.html` by default unless `--no-question-report` is passed), and finishes by
recursively scanning `<index-root>` (the top-level question output folder) to write
`<index-root>/index.html` cataloging all generated assets (unless `--no-index` is passed).

```bash
./scripts/valreport finalize \
  --state ./validation_out/validation_state.json \
  [--summary "Optional executive summary note"] \
  [--narrative-file ./validation_out/question_brief.json] \
  [--sensitivity-sweep-file ./sensitivity_out/sensitivity_results.json] \
  [--question-report ./validation_out/question_report.html] \
  [--no-question-report] \
  [--index-root .] \
  [--index-output ./index.html] \
  [--no-index]
```

### `build-question-report`
Builds or regenerates the editorial question-specific HTML report (`question_report.html`)
from an existing `validation_state.json` (plus optional `question_brief.json` and
`sensitivity_results.json`), updating the cross-links in `validation_report.html` and
refreshing `<index-root>/index.html`.

```bash
./scripts/valreport build-question-report \
  --state ./validation_out/validation_state.json \
  [--narrative-file ./validation_out/question_brief.json] \
  [--sensitivity-sweep-file ./sensitivity_out/sensitivity_results.json] \
  [--output ./validation_out/question_report.html]
```

### `build-index`
Recursively scans a top-level question output directory (including `validation_out/`,
`sensitivity_out/`, and any other subdirectories) and builds or refreshes the structured
editorial asset catalog (`index.html`) covering every `.json`, `.md`, `.html`, `.py`, `.txt`,
plot, diagram, and arbitrary file. Automatically locates `validation_state.json` and
`question_brief.json` at the root or inside `validation_out/`, or runs standalone on any folder.

```bash
./scripts/valreport build-index \
  --output-dir . \
  [--state ./validation_out/validation_state.json] \
  [--narrative-file ./validation_out/question_brief.json] \
  [--output ./index.html] \
  [--title "Custom Output Bundle Title"]
```

### `render`
Re-renders `validation_report.html` and `index.html` from any existing `validation_state.json`.

```bash
./scripts/valreport render \
  --state ./validation_out/validation_state.json \
  [--output ./custom_report.html]
```
