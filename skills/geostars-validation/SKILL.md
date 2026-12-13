---
name: geostars-validation
description: >
  Orchestrates multi-mode GeoSTARS Earth Observation validation workflows across ten local
  `geostars-*` MCP servers (GEE pipeline 8-step audit plus non-code modes: `literature_synthesis`,
  `conceptual_eo`, `tool_trace`, and optional independent GEE `oracle` cross-check) and the
  `geostars-litwebreview` skill, producing live-updating `validation_report.html`, reader-facing
  `question_report.html`, and top-level `index.html`. Use when auditing GEE pipelines or non-code
  EO web/paper, conceptual, or agentic tool-trace answers.
compatibility: >
  Requires Docker, local `geostars-*` validation MCP servers (`integrity`, `sanity`,
  `compatibility`, `formulas`, `replication`, `factuality`, `sensitivity`, `claims`, `citations`,
  `grounding`), plus sibling skills `geostars-gee-analysis` and `geostars-litwebreview`.
---

# GeoSTARS Multi-Mode Validation Workflow (`geostars-validation`)

Validate **both** runnable Google Earth Engine (GEE) EO pipelines **and** non-code Earth Observation
answers (literature/web syntheses, conceptual/parametric EO explanations, and agentic/API tool traces)
using mode-appropriate ordered validation profiles. Delegate deterministic checks, STAC/GEE lookups,
citation lookups, EO physics checks, perturbations, and statistics to the local `geostars-*` MCP
servers and `geostars-litwebreview` skill; own semantic reasoning, live web searches, and GEE
execution. Update the live HTML reports before and after **every single step** via `./scripts/valreport`.

## Validation Modes & Automatic Selection

Choose the validation mode matching the candidate answer (or pass `--mode auto` to `./scripts/valreport init`
and announce the selected mode and reason to the user at Step 0):

| Mode (`--mode`) | When to Use | Ordered Active Steps & Backing MCP / Skill |
| :--- | :--- | :--- |
| **`gee_pipeline`** *(default)* | Candidate includes a Mermaid DAG and/or runnable GEE Python script (or `QuestionRecord`). | 1. `integrity` (`geostars-integrity`) → 2. `sanity` (`geostars-sanity`) → 3. `compatibility` (`geostars-compatibility`) → 4. `formulas` (`geostars-formulas`) → 5. `replication` (`geostars-replication` + `geostars-gee-analysis`) → 6. `factuality` (`geostars-factuality`) → 7. `sensitivity` (`geostars-sensitivity` + `geostars-gee-analysis`) → 8. `litwebreview` (`geostars-litwebreview`). |
| **`literature_synthesis`** | Candidate is a web/paper-search or RAG answer with citations, DOIs, URLs, or `--sources-file` (no GEE code). | 1. `claims` (`geostars-claims`) → 2. `citations` (`geostars-citations`) → 3. `entailment` (`geostars-citations`) → 4. `formulas` (`geostars-formulas` prose mode) → 5. `litwebreview` (`geostars-litwebreview`) → *(optional `oracle`)* → 6. `calibration` (`geostars-claims`). |
| **`conceptual_eo`** | Candidate is a parametric/conceptual EO explanation, methodology design, or DAG-only proposal without code or citations. | *(optional `integrity` if Mermaid DAG provided)* → 1. `physics` (`geostars-claims`) → 2. `formulas` (`geostars-formulas` prose mode) → 3. `compatibility` (`geostars-compatibility` prose mode) → 4. `litwebreview` (`geostars-litwebreview`) → *(optional `oracle`)* → 5. `calibration` (`geostars-claims`). |
| **`tool_trace`** | Candidate was produced by non-GEE MCP/API tools (`eve_agentic`, GloFAS, CSV/API log via `--tool-trace-file`). | 1. `tool_trace` (`geostars-grounding`) → 2. `claims` (`geostars-claims`) → 3. `formulas` (`geostars-formulas` prose mode) → 4. `litwebreview` (`geostars-litwebreview`) → *(optional `oracle`)* → 5. `calibration` (`geostars-claims`). |

- **Optional Independent GEE Oracle Cross-Check (`--include-oracle`)**: On any non-code mode, pass
  `--include-oracle` when the user asks to empirically cross-check a paper/web/LLM/tool claim against
  live satellite data (inserts the `oracle` step via `geostars-grounding` + `geostars-gee-analysis` right
  before `calibration`).
- See [references/non_code_modes.md](references/non_code_modes.md) for exact MCP tool calls, payloads,
  and canonical `CLM`/`CIT`/`ENT`/`PHY`/`CAL`/`TLC`/`ORC` check IDs.

## Non-Branching Execution Rule

- Execute **all active steps in the chosen mode independently in strict order**. Do **not** skip later
  steps because an earlier step passed, warned, or failed.
- Skip a step **only** when a required input or capability is genuinely unavailable (e.g., no runnable
  code for `replication`/`sensitivity`, non-computable EO question for `oracle`, or offline environment
  for `litwebreview`), recording a clean reason via `./scripts/valreport skip-step`.

## Step 0: Initialize the Output Folder & Live HTML Reports Immediately

**Always run the installed wrapper `<skill-dir>/scripts/valreport`** (abbreviated
`./scripts/valreport` below) **from the top-level question output folder** (e.g.,
`cd /path/to/valencia_floods_2024`, **never** `cd` into the skill directory or inside
`validation_out/`), so `${PWD}` mounts at `/workspace` and top-level `./index.html`
catalogs all outputs across the folder. The wrapper runs as your host UID:GID and
automatically rewrites absolute paths under `${PWD}` to `/workspace`.

```bash
# GEE pipeline validation (default mode):
./scripts/valreport init \
  --output-dir ./validation_out --index-root . \
  --mode gee_pipeline \
  --question-id q001 --question "What was the mean NDVI..." \
  --graph-file ./graph.mmd --code-file ./analysis.py --answer-file ./answer.txt

# Non-code web/paper synthesis validation (or use --mode auto):
./scripts/valreport init \
  --output-dir ./validation_out --index-root . \
  --mode literature_synthesis [--include-oracle] \
  --question-id q002 --question "How much glacier area did Mont Blanc lose?" \
  --answer-file ./answer.txt [--sources-file ./sources.json]

# Non-code agentic/API tool-trace validation:
./scripts/valreport init \
  --output-dir ./validation_out --index-root . \
  --mode tool_trace \
  --question-id q003 --question "..." \
  --answer-file ./answer.txt --tool-trace-file ./tool_trace.json
```

**Immediately share the returned `mode`, `report_html`, and top-level `index_html` paths with the user**
so they can watch live progress in their browser.

## Ordered Step Execution Protocol

For every step `<step>` in the `steps` array returned by `valreport init`:

1. Call `./scripts/valreport start-step --state <state.json> --step <step>` **before** running it.
2. Execute the backing MCP server tool(s) (or `geostars-litwebreview` skill for `litwebreview`), along
   with host-agent reasoning, web searches, or `geostars-gee-analysis` execution where applicable.
3. Persist the returned canonical `ComponentResult` JSON and immediately run
   `./scripts/valreport finish-step --state <state.json> --step <step> --result-file <res.json>`
   (or `./scripts/valreport skip-step --state <state.json> --step <step> --reason "..."`).

### Quick Reference: Backing MCP Servers & Skills

| Step | MCP Server / Skill | Key Tool(s) / Commands |
| :--- | :--- | :--- |
| `integrity` | `geostars-integrity` (MCP) | `check_integrity(graph_raw)`, `prepare_graph_fix(...)` |
| `sanity` | `geostars-sanity` (MCP) | `prepare_sanity(...)`, `verify_sanity(...)` |
| `compatibility` | `geostars-compatibility` (MCP) | `prepare_compatibility(question, graph_raw="", response_text=...)`, `evaluate_compatibility(...)` |
| `formulas` | `geostars-formulas` (MCP) | `check_formulas(question, graph_raw="", code=..., response_text=...)`, `check_arithmetic(...)` |
| `replication` | `geostars-replication` (MCP) | `prepare_replication(...)`, `geostars-gee-analysis`, `evaluate_replication(...)` |
| `factuality` | `geostars-factuality` (MCP) | `prepare_factuality(...)`, `evaluate_factuality(...)` |
| `sensitivity` | `geostars-sensitivity` (MCP) | `generate_perturbations(...)`, `geostars-gee-analysis`, `evaluate_sensitivity(...)` |
| `claims` | `geostars-claims` (MCP) | `check_claims(question, answer_text)` (`CLM-01..04`) |
| `physics` | `geostars-claims` (MCP) | `check_eo_physics(question, answer_text, findings=...)`, `list_eo_missions(...)` (`PHY-01..04`) |
| `calibration` | `geostars-claims` (MCP) | `prepare_calibration(...)`, `evaluate_calibration(...)` (`CAL-01..04`) |
| `citations` | `geostars-citations` (MCP) | `verify_citations(answer_text, sources=..., verify_online=True)` (`CIT-01..04`) |
| `entailment` | `geostars-citations` (MCP) | `prepare_entailment(...)`, `evaluate_entailment(...)` (`ENT-01..04`) |
| `tool_trace` | `geostars-grounding` (MCP) | `prepare_tool_trace(...)`, `evaluate_tool_trace(...)` (`TLC-01..04`) |
| `oracle` | `geostars-grounding` (MCP) | `prepare_oracle(...)`, `geostars-gee-analysis`, `evaluate_oracle(...)` (`ORC-00..03`) |
| `litwebreview` | `geostars-litwebreview` (Skill) | `./scripts/litreview prepare`, `search`, live web search, `evaluate` (`LIT-00..07`) |

## Finalization: Author Question Brief & Build All Three Cross-Linked HTML Reports

After all active steps complete, author `validation_out/question_brief.json` (see
[references/question_brief_schema.md](references/question_brief_schema.md)) and finalize from the
top-level question folder:

```bash
./scripts/valreport finalize \
  --state ./validation_out/validation_state.json \
  --index-root . \
  --narrative-file ./validation_out/question_brief.json
```

Share the top-level **`index.html`**, **`question_report.html`**, and **`validation_report.html`**
with the user.

- **Built-in & Custom `(?)` Hover Explanations**: `./scripts/valreport` automatically attaches `(?)` hover/focus/tap explanation popovers to every section, KPI card, Chart.js graph, Mermaid DAG viewer, table column, and canonical `XXX-NN` check badge across all three HTML pages. Populate the optional `explanation` field on `kpis[*]`, `charts[*]`, `breakdown_tables[*]`, `methodology_notes[*]`, `caveats[*]`, and `artifacts[*]` in `question_brief.json` whenever domain-specific interpretation guidance helps readers, and include `(?)` hover explanations on every section, chart, table, and KPI if you ever author a custom/standalone HTML or Markdown report.

## References

- Non-code validation modes (`literature_synthesis`, `conceptual_eo`, `tool_trace`, `oracle`) & MCP contracts: [references/non_code_modes.md](references/non_code_modes.md)
- Detailed `gee_pipeline` MCP tool inputs & handoffs: [references/workflow_steps.md](references/workflow_steps.md)
- Complete `./scripts/valreport` CLI options & state format: [references/report_cli.md](references/report_cli.md)
- `question_brief.json` schema for `question_report.html`: [references/question_brief_schema.md](references/question_brief_schema.md)
