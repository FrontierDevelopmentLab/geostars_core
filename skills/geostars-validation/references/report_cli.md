# Live Validation Report CLI Reference (`./scripts/valreport`)

All commands run inside the `geostars-skill-geostars-validation:latest` container (offline,
`mount_cwd = true`), emit JSON on `stdout`, and atomically regenerate `validation_report.html`
so an open browser tab refreshes cleanly without partial writes.

## Commands

### `init`
Initializes `<output-dir>/validation_state.json` and `<output-dir>/validation_report.html`
with all 7 steps in `pending` state and `<meta http-equiv="refresh" content="3">` enabled.

```bash
./scripts/valreport init \
  --output-dir ./validation_out \
  [--question-id q001] \
  [--question "What is the mean NDVI..."] \
  [--question-file ./question.txt] \
  [--graph-file ./graph.mmd] \
  [--code-file ./analysis.py] \
  [--answer-file ./answer.txt] \
  [--ground-truth-file ./ground_truth.json] \
  [--record-file ./question_record.json] \
  [--refresh-seconds 3]
```

- `--record-file` natively ingests `QuestionRecordModel` JSON created by `gee-analysis`
  (`./scripts/gee record ...`).

### `start-step`
Marks a step `running`, records its UTC start timestamp, and updates the HTML progress bar.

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
`<output-dir>/validation_result.json`, and removes `<meta http-equiv="refresh">` from
`validation_report.html`.

```bash
./scripts/valreport finalize \
  --state ./validation_out/validation_state.json \
  [--summary "Optional executive summary note"]
```

### `render`
Re-renders `validation_report.html` from any existing `validation_state.json`.

```bash
./scripts/valreport render \
  --state ./validation_out/validation_state.json \
  [--output ./custom_report.html]
```
