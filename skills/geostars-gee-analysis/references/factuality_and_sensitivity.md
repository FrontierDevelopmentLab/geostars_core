# Factuality Auditing & Sensitivity Analysis Workflows

## 1. Extracting Factuality Issues

When auditing a GEE Python script against an Earth Observation question, inspect both explicit constants and implicit scientific/data assumptions (dataset choice, spatial resolution/scale, cloud masking, band scaling factors, class codes, temporal aggregation, coordinate/boundary definitions, projection/area assumptions).

Emit a JSON array of structured issues:

```json
[
  {
    "title": "Short title describing the assumption",
    "description": "Detailed explanation of the assumption and why it requires factual verification",
    "facts": "Specific constants, band codes, thresholds, dates, or scientific claims to verify",
    "question_for_expert": "Concrete question posed to an Earth Observation domain expert"
  }
]
```

## 2. Assessing a Factuality Issue

When assessing a specific issue:

1. Cross-check dataset metadata and live availability using `./scripts/gee catalogue metadata`, `./scripts/gee catalogue info`, or `./scripts/gee catalogue availability` whenever the assumption involves band names, scale factors, class values, or temporal coverage.
2. Provide a clear Markdown domain assessment answering `question_for_expert`.
3. If code changes are warranted, include structured code recommendations:

```json
{
  "recommendation_title": {
    "explanation": "Why this update improves scientific reliability",
    "code_snippet": "Updated Python snippet for gee_main()"
  }
}
```

---

## 3. Identifying Sensitive Variables & Running Sensitivity Sweeps

### Step A — Agent Identifies Continuous Numeric Variables

Inspect the GEE Python script assuming spatial/temporal extents and overall pipeline datasets are fixed. Identify **continuous numeric** variables or constants (`int` or `float` — excluding categorical class codes and string values) that may impact the final `<RESULT>` values.

Write a `variables.json` file with this schema:

```json
{
  "variables": [
    {
      "name": "cloud_threshold",
      "value": 20.0,
      "type": "float",
      "value_range": [5.0, 50.0],
      "explanation": "Maximum allowed cloudy pixel percentage for Sentinel-2 filtering.",
      "estimated_impact": "HIGH",
      "estimated_impact_justification": "Higher cloud thresholds admit cloudy pixels that depress NDVI."
    }
  ],
  "output_meanings": {
    "average_ndvi": "Mean annual NDVI over the target region."
  }
}
```

### Step B — Preview Sample Points (No GEE Calls)

```bash
./scripts/gee sensitivity sample --spec-file variables.json --n-samples 3
```

This uses `distribute_points(vmin, vmax, baseline, n)` to maximize minimum spacing around the baseline value.

### Step C — Execute Sensitivity Sweep & Generate Plot + Report

```bash
./scripts/gee sensitivity run \
  --script solution.py \
  --spec-file variables.json \
  --output-dir sensitivity_out \
  --n-samples 3 \
  --question "Calculate the average NDVI..."
```

How parameter overrides are applied deterministically (with zero LLM calls):
1. If `gee_main` declares a matching keyword parameter (`def gee_main(cloud_threshold: float = 20.0)`), the runner invokes `gee_main(cloud_threshold=sample_value)` directly.
2. Otherwise, the runner performs safe Python AST rewriting to update matching numeric literal assignments (`cloud_threshold = <old>` $\rightarrow$ `cloud_threshold = <new>`) before invoking `gee_main()`.

Outputs written to `sensitivity_out/`:
- `sensitivity_results.json` — structured baseline + sample measurements for every `(output_variable, input_variable)` pair.
- `sensitivity_plot.png` — grid chart showing output sensitivity vs. each perturbed input variable.
- `sensitivity_report.md` — Markdown report summarizing output meanings, input variables, and embedded/linked sensitivity chart.
