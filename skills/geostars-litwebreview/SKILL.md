---
name: geostars-litwebreview
description: >
  Step 8 of the GeoSTARS Earth Observation validation workflow (also usable standalone):
  compares an EO candidate answer together with the outcomes and caveats from Steps 1-7
  against external literature and web evidence across peer-reviewed journals, arXiv
  preprints, government and space agency reports, scientific community assessments,
  reputable news, and any other relevant web sources. Produces canonical `LIT-00..LIT-07`
  `ComponentResult` JSON and a Markdown citation dossier via `./scripts/litreview`.
license: Apache-2.0
compatibility: >
  Requires Docker with outbound network access (`network = "bridge"`) for keyless OpenAlex,
  arXiv, and CrossRef scholarly queries, paired with the host coding agent's web search
  capabilities for agencies, scientific communities, news, and general web sources.
---

# GeoSTARS Literature & Web Review Skill (`geostars-litwebreview`)

Cross-check an Earth Observation answer **and the outcomes/caveats from Steps 1–7** against
external literature and live web evidence. You (the host coding agent) run broad live web
searches and perform scientific synthesis & triangulation, while `./scripts/litreview` runs
inside Docker for deterministic keyless scholarly queries (OpenAlex, arXiv, CrossRef), source
deduplication & authority classification, direct-answer comparability scoring (`LIT-01`),
quantitative concordance scoring, and canonical `LIT-00..LIT-07` `ComponentResult` generation.

## Source Diversity Requirement

Every review MUST search broadly across **multiple source dimensions** (not a single site or
source type):

1. **Peer-reviewed journal articles** (via `./scripts/litreview search --sources openalex,crossref` and web search).
2. **Preprints** (via `./scripts/litreview search --sources arxiv` and preprint servers).
3. **Government & space agencies** (Copernicus EMS / C3S, ESA, NASA Earth Observatory/Earthdata, USGS, NOAA, national meteorological/hydrological agencies, IPCC, UN/ReliefWeb).
4. **Scientific community reports & monitoring networks** (WGMS, NSIDC, Global Forest Watch, EFFIS, World Weather Attribution, academic/research consortia).
5. **Reputable news, investigative journalism, and any other relevant web information** that adds event context, ground observations, or methodological caveats.

### Optional Opt-In Source: ESA Earth Virtual Expert (`geostars-eve` MCP — Off by Default)

- **Default behavior: DO NOT use `geostars-eve`.** Leave it disabled unless the user **explicitly asks** to include ESA EVE in the literature/web review.
- **When explicitly requested by the user**: pass `--include-eve` to `./scripts/litreview prepare` and use the installed `geostars-eve` MCP server (`retrieve_eve_passages` preferred for citation retrieval without generation tokens, or `query_eve`) across `ESA EO Knowledge Base`, `EVE open access`, and `Wiley AI Gateway`. Record retrieved references in `litwebreview_evidence.json` with `discovered_via: "eve"` and explicit `comparability` classification (`LIT-01`).

## Execution Protocol (Step 8 of `geostars-validation` or Standalone)

Invoke the installed wrapper `<skill-dir>/scripts/litreview` (abbreviated `./scripts/litreview`
below) from the **top-level question output folder** (do **not** `cd` into the skill
directory) so `${PWD}` mounts cleanly at `/workspace`. The wrapper runs as your host
UID:GID and automatically rewrites absolute paths under `${PWD}` to `/workspace`.

### 1. Prepare the Review Context (`./scripts/litreview prepare`)

Extract the question, candidate `<RESULT>` metrics, DAG datasets/dates, and **all Steps 1–7
statuses, warnings, critical flags, and open caveats**:

```bash
./scripts/litreview prepare \
  --state ./validation_out/validation_state.json \
  --output ./validation_out/litwebreview_context.json
```

(For standalone use without `validation_state.json`, pass `--question`, `--answer-file`,
`--graph-file`, and/or `--validation-result`.)

### 2. Query Scholarly APIs Inside the Container (`./scripts/litreview search`)

Run 1–3 targeted scholarly searches across keyless OpenAlex, arXiv, and CrossRef:

```bash
./scripts/litreview search \
  --query "Valencia October 2024 flash flood Sentinel-1 SAR extent" \
  --sources openalex,arxiv,crossref \
  --max-results 8 \
  --from-year 2018 \
  --output ./validation_out/scholarly_hits.json
```

### 3. Conduct Broad Live Web Searches (Host Coding Agent)

Using your native web search tools, search beyond scholarly indices for:
- Official space/government agency bulletins and rapid mapping activations (e.g., Copernicus EMS EMSR activations, ESA/NASA reports, national agency estimates).
- Scientific community rapid assessments, field monitoring networks, and institutional reports.
- Reputable news reports and any other relevant web sources containing independent numbers, dates, geographic bounds, or domain explanations.

Consult [references/search_sources.md](references/search_sources.md) for domain-specific query
patterns across EO subdomains (floods, cryosphere, wildfires, deforestation, drought, urban).

### 4. Classify Comparability, Synthesize Evidence & Triangulate Against Steps 1–7

Not every relevant paper, agency report, or news article directly answers the exact EO question.
Before comparing numbers or claiming corroboration/contradiction, explicitly classify **every**
curated source and metric comparison along comparability:

- `comparability`:
  - `direct_comparable`: directly answers the question over matching geospatial extent, time span, and physical variable.
  - `partially_comparable`: addresses the same event/site/phenomenon, but differs in spatial extent, temporal span, metric definition, or sensor/methodology.
  - `contextual_only`: related background, physical mechanism, or methodological caveat without a direct answer.
  - `not_comparable`: covers a larger/different region, unrelated period, or incompatible quantity.
- `mismatch_dimensions`: list any applicable differences from `spatial_extent`, `temporal_span`, `metric_definition`, `sensor_methodology`, `no_direct_answer`, paired with a concise `comparability_notes` explanation.
- **Guard against false contradictions & false confidence**: do **not** log scope/extent/time/definition differences from non-comparable sources as `critical` contradictions in `contradictions`, and do not claim `strongly_supported` when only contextual or partially comparable sources exist.

Merge the relevant hits from Step 2 and Step 3 into `./validation_out/litwebreview_evidence.json`
following [references/evidence_schema.md](references/evidence_schema.md), explicitly recording:
- `queries_executed`: all scholarly and web queries run.
- `sources`: verified citations with `title`, `url`/`doi`/`arxiv_id`, `source_type`, `venue_or_org`, `year`, `key_finding`, `reported_metrics`, **`comparability`**, **`mismatch_dimensions`**, and **`comparability_notes`**.
- `metric_comparisons`: numeric comparisons of candidate `<RESULT>` values against external figures or `[external_min, external_max]` ranges, tagged with `comparability` and `mismatch_dimensions` when scope differs.
- `triangulation_notes`: explicit reconciliation of external evidence (including contextual/partially comparable studies) with **Steps 1–7 validation outcomes** (e.g., how external agency/paper boundaries confirm a `FAC-02` optical limitation, explain a `REP-10` difference, or match a `SEN-06` sensitivity range).
- `contradictions`: any material contradiction against **comparable** authoritative evidence (`warning` or `critical`).
- `comparability_assessment`, `qualitative_assessment`, and `executive_synthesis`: concise comparability summary and scientific verdict.

### 5. Evaluate & Emit Canonical Step 8 Output (`./scripts/litreview evaluate`)

```bash
./scripts/litreview evaluate \
  --evidence-file ./validation_out/litwebreview_evidence.json \
  --state ./validation_out/validation_state.json \
  --tolerance 0.25 \
  --output ./validation_out/step8_litwebreview.json \
  --markdown-output ./validation_out/litwebreview_report.md
```

When running as **Step 8 of `geostars-validation`**, immediately feed the output into
`./scripts/valreport`:

```bash
./scripts/valreport finish-step \
  --state ./validation_out/validation_state.json \
  --step litwebreview \
  --result-file ./validation_out/step8_litwebreview.json
```

If web/network access is completely unavailable in the host environment, skip cleanly:

```bash
./scripts/litreview evaluate \
  --unavailable-reason "Web and scholarly network access unavailable in this environment." \
  --output ./validation_out/step8_litwebreview.json
```

> **Interpretability (`(?)` Hover Explanations)**: `./scripts/litreview evaluate --markdown-output ...` automatically attaches `[(?)](# "...")` hover explanations to every section, KPI bullet, and table column in `litwebreview_report.md` (and `geostars-validation` renders interactive `(?)` hover popovers across all Step 8 HTML panels). Include `(?)` hover explanations on every section, chart, and table if you author any custom standalone summary.

## Canonical Check IDs (`LIT-00..LIT-07`)

| Code | Check Name | Meaning |
| :--- | :--- | :--- |
| `LIT-00` | `skipped` | Step 8 skipped (e.g., offline environment). |
| `LIT-01` | `answer_comparability` | Whether retrieved sources provide a direct comparable answer vs. partially comparable or contextual/non-comparable evidence (spatial extent, temporal span, metric definition, sensor/methodology mismatches). |
| `LIT-02` | `source_coverage` | Breadth and authority diversity across source categories. |
| `LIT-03` | `quantitative_concordance` | Numeric agreement of candidate metrics vs. comparable published values/ranges (explicitly flagging non-comparable metrics without false contradictions). |
| `LIT-04` | `qualitative_consensus` | Alignment of trend, mechanism, and conclusion with external consensus (bounded by source comparability). |
| `LIT-05` | `validation_triangulation` | Reconciliation of external evidence against Steps 1–7 findings & caveats. |
| `LIT-06` | `contradiction_flag` | Material contradiction against comparable authoritative external evidence. |
| `LIT-07` | `source_verification` | URL/DOI/arXiv identifier validity, deduplication, and metadata integrity. |

## References

- Multi-source EO search strategy: [references/search_sources.md](references/search_sources.md)
- Complete `litwebreview_evidence.json` schema & example: [references/evidence_schema.md](references/evidence_schema.md)
