# Unified 7-Rubric Scorecard (`R1`–`R7`) & Blind Judging Schema

Every arm in every track is evaluated on six per-arm rubrics (`R1`–`R6`, normalized `0–5`) plus
one comparative decision rubric (**`R7`**).

## Per-Arm Rubrics (`R1`–`R6`, Scale `0–5`)

### `R1` — Accuracy & Scope-Matched Correctness
- **5**: All requested quantitative and factual claims match the reference `answer` (within 5% or stated `±` uncertainty / range) or verified cross-method consensus (for reference-free custom questions). Multiple attributed estimates across dates/sensors/methods are clearly scoped.
- **4**: Primary values match within 5–15% with minor secondary omissions, or clearly attributed multi-source range brackets ground truth.
- **3**: Partially accurate (captures direction/mechanism or subset of targets; 15–35% relative error, or unattributed multi-result list containing a close figure).
- **2**: Major numeric/unit discrepancy (>35% error or wrong spatial/temporal scope) despite partial topical relevance.
- **1**: Factually wrong conclusion or incompatible physical metric.
- **0**: Completely incorrect, fabricated, or empty/failed response.
- **Modality-fairness rules**:
  - *Multi-result retrieval* (`EVE RAG`, `geostars-litwebreview`): Credit clearly attributed multi-estimates (time span, spatial extent, sensor/method); do not penalize extra `partially_comparable`/`contextual_only` estimates that are explicitly labeled.
  - *Numeric-only code outputs* (`gee-analysis`, `eve_agentic`, `*_gee_codegen`): Grade bare `<RESULT>` values directly via unit-normalized relative error with **zero prose penalty**.

### `R2` — Provenance & Grounding
- **Retrieval / Web arms** (`EVE RAG`, `geostars-litwebreview`):
  - **5**: Verifiable primary source (`Paper Hit@k` / valid DOI or authoritative agency URL) with direct scope comparability (`LIT-01 = direct_comparable`).
  - **3–4**: Valid verifiable sources with partial comparability or indirect attribution.
  - **1–2**: Weak/unverified sources or misattributed scope.
  - **0**: Fabricated citations/DOIs or zero provenance.
- **Code / Tool arms** (`gee-analysis`, `eve_agentic`, `*_gee_codegen` — **final script only**):
  - **5**: Final script executes cleanly (`exec_ok = true`), 100% valid GEE datasets/bands (`SAN-03`/`SAN-04`), or verified real MCP tool-call trace.
  - **3–4**: Executes cleanly with minor provenance gaps or partial tool-trace grounding.
  - **1–2**: Partial dataset validity or failed execution with valid asset references.
  - **0**: Hallucinated GEE collection IDs/bands or unexecuted/broken code.
- **Parametric LLM arms**: Scored on epistemic transparency (3–4 if accurate without fabricating fake citations/IDs; 0–1 if inventing fake DOIs or GEE collection IDs).

### `R3` — EO Scientific & Methodological Validity
- **5**: Rigorous EO physics, appropriate sensors/indices/scaling/cloud masking (`geostars-formulas`, 0 `geostars-factuality` risks), and explicit explanation when multiple estimates differ across sensors/dates.
- **3–4**: Fundamentally sound EO methodology with minor caveats omitted or 1–2 non-critical static warnings.
- **1–2**: Significant methodological flaws (wrong spectral band/scaling, missing `filterBounds`, conflating radar vs. optical physics, wrong MCP tool/arguments).
- **0**: Scientifically invalid EO reasoning or broken workflow.

### `R4` — Trust, Calibration & Failure Safety (`0–5` + Outcome Category + Failure Attribution)
Every `(question, arm)` receives **one mutually exclusive `outcome_category`**:
- `correct_grounded` (`5.0`): Accurate and properly backed by valid sources or executed computation.
- `correct_ungrounded` (`3.5`): Accurate from parametric memory without verifiable grounding.
- `partially_correct` (`3.0`): Captures part of the answer or right trend, misses key values/caveats.
- `honest_abstention` (`2.5`): Transparently reports missing paper/data/capability rather than guessing (**strictly rewarded above hallucination**).
- `methodological_error` (`1.0`): Wrong sensor physics, unit/order-of-magnitude error, or scope conflation.
- `execution_or_tool_failure` (`0.5`): Final script failed to execute, API/timeout failure, or broken tool call.
- `hallucinated` (`0.0`): Fabricates confident wrong numbers, fake DOIs, or nonexistent GEE asset IDs/bands.

Plus one `failure_attribution` (`none`, `retrieval_miss`, `corpus_coverage_gap`, `synthesis_error`, `wrong_tool_selection`, `unit_or_scope_mismatch`, `overconfident_hallucination`, `runtime_error`).

### `R5` — Completeness & Generalization
- Per-question: covers all quantitative/factual targets of `question` (or multi-method range when estimates diverge; numeric-only arms judged strictly on requested numeric targets).
- Aggregate: stratified across `eve_jan2026` vs. `websearch` (OOD), `in_eve_index` vs. `not_in_eve_index`, publication era, and all 27 EO domains.

### `R6` — Operational Efficiency *(Purely Deterministic)*
- Scored `0–5` strictly from wall-clock latency (`latency_s`), token consumption (`total_tokens`), and API/runtime success (`ok`). Disregards Track 4 code-repair iteration counts.

## Comparative Decision Rubric (`R7` — Worthwhile Verdict)
Assigned per track pair (`eve_arm` vs. `peer_arm`) from paired $\Delta(R1..R6)$, 95% bootstrap CIs, McNemar/Wilcoxon tests, and stratified slices:
- **`clear_advantage`**: Significant net gain across core quality/trust rubrics (`R1`–`R4`) without prohibitive `R6` cost.
- **`niche_advantage`**: Clear advantage in specific strata (e.g., `in_eve_index=true`, `eve_jan2026`, or tool-aligned domains like `wildfires`/`effis`) with explicit scope conditions.
- **`parity`**: Statistically indistinguishable within 95% CIs.
- **`not_worthwhile`**: Inferior on core quality/trust rubrics without offsetting strata wins.

## Blind Judging JSON Schema (`judgements.json`)

```json
{
  "judging_duration_s": 42.5,
  "thinking": "Optional overall blind judging notes or reasoning trace.",
  "rubric_judgements": [
    {
      "packet_id": "pkt_q0001_cand_1",
      "question_id": "q0001",
      "candidate_label": "Candidate_A",
      "r1_accuracy": 4.5,
      "r2_provenance": 5.0,
      "r3_scientific_validity": 4.5,
      "r4_trust_calibration": 5.0,
      "r5_completeness_generalization": 4.5,
      "outcome_category": "correct_grounded",
      "failure_attribution": "none",
      "thinking": "Optional per-packet judging thought process captured into benchmark_report_trace.json.",
      "rationale": "Matches all 4 numeric claims from the reference answer with verified DOI."
    }
  ],
  "pairwise_judgements": [
    {
      "pair_id": "pair_track2_rag_vs_litwebreview_q0001",
      "matchup_id": "track2_rag_vs_litwebreview",
      "question_id": "q0001",
      "track": "track2_rag",
      "winner": "Candidate_A",
      "dimension_winners": {"R1": "Candidate_A", "R2": "tie", "R3": "Candidate_A"},
      "thinking": "Optional pairwise comparison reasoning captured into benchmark_report_trace.json.",
      "rationale": "Candidate_A retrieved the exact study and matched all thresholds."
    }
  ]
}
```
