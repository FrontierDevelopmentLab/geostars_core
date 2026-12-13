<!-- GEOSTARS_Q0005_FULL_RECORD_HEADER_MD -->
## Full Question Record (`q0005` — `data/eoqa_benchmark.json`) [(?)](# "Full Benchmark Question Record (q0005): Complete, unmodified benchmark record q0005 from data/eoqa_benchmark.json placed at the top of every generated report.")

- **ID:** `q0005` | **Domain:** `landslides` | **Source Collection:** `eve_jan2026`
- **Source Paper:** *Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia* — Laszlo Podolszki, Ivan Kosović, Tomislav Novosel, Tomislav Kurečić (2021) — <https://doi.org/10.3390/s22010177>
- **Question:** For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?
- **Reference Answer (`answer`):** The spatial impact of the March 2018 Hrvatska Kostajnica landslide encompassed an area of ~5 ha, with a topographic failure extending over a ~61 m maximum height difference between the crown (175 m asl) and the toe (114 m asl). While the actual ground movement measured several meters, standard Sentinel-1 C-band DInSAR processing could not fully capture the rapid movement, detecting only 2 cm of line-of-sight displacement in the center of the landslide. By comparing pre- and post-event high-resolution optical imagery and DEMs, it can be observed that the landslide displacement zone directly impacted residential infrastructure, completely destroying or heavily damaging approximately 10 households.

```json
{
  "id": "q0005",
  "source_paper": {
    "title": "Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia",
    "authors": "Laszlo Podolszki, Ivan Kosović, Tomislav Novosel, Tomislav Kurečić",
    "year": 2021,
    "url": "https://doi.org/10.3390/s22010177"
  },
  "question": "For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?",
  "answer": "The spatial impact of the March 2018 Hrvatska Kostajnica landslide encompassed an area of ~5 ha, with a topographic failure extending over a ~61 m maximum height difference between the crown (175 m asl) and the toe (114 m asl). While the actual ground movement measured several meters, standard Sentinel-1 C-band DInSAR processing could not fully capture the rapid movement, detecting only 2 cm of line-of-sight displacement in the center of the landslide. By comparing pre- and post-event high-resolution optical imagery and DEMs, it can be observed that the landslide displacement zone directly impacted residential infrastructure, completely destroying or heavily damaging approximately 10 households.",
  "domain": "landslides",
  "source_collection": "eve_jan2026"
}
```

---

# GeoSTARS EOQA Benchmark Summary (`eobench_20261213T002721Z`) [(?)](# "Benchmark Summary: Copy-ready Markdown and LaTeX benchmark report summarizing R1-R7 scores, paired arm decisions, and execution timings.")

- **Split ID**: `full_n1_s42_45d1db992b` (1 questions) [(?)](# "Split ID: Frozen deterministic question split evaluated identically across all arms.")
- **Mode**: Reference-grounded [(?)](# "Evaluation Mode: Reference-grounded grades against benchmark answers; Reference-free grades via cross-arm and literature/GEE triangulation.")
- **Total Recorded Runtime**: 1h 41m 46s [(?)](# "Total Runtime: Cumulative wall-clock duration logged across sampling, EVE calls, host peers, judging, scoring, and reporting.")
- **Execution Trace JSON**: [`benchmark_report_trace.json`](benchmark_report_trace.json) (122 events, 32 LLM calls, 22 thinking, 3 retries, 4 errors) [(?)](# "Execution Trace: Adjacent secret-redacted JSON trace capturing every API call, LLM response, thinking block, tool call, retry, and error.")

## Generation Prompt [(?)](# "Generation Prompt: Exact verbatim user prompt that initiated this benchmark run, recorded for full auditability.")

> take record q0005 from @[data/eoqa_benchmark.json] and run all the arms in skill geostars-benchmark to obtain an answer from each one of them and obtain all benchmark rubrics and make the corresponding benchmark report on it. Then, run the answer for each arm through each one of the four validation modes in skill geostar-validation and produce one report for each one for a total of n_arms x 4 reports. Store all reports, files and artifacts under a folder named q0005. All reports must include at the top the full question record from @[data/eoqa_benchmark.json] . span as many agents in parallel as possible

## 1. Arm Decision Matrix (`R7`) [(?)](# "Arm Decision Matrix (R7): 2D R7 Worthwhile Verdict matrix comparing row Arm A minus column Arm B using paired bootstrap 95% CIs, McNemar/Wilcoxon tests, and Bradley-Terry Elo.")

Each cell compares the **row arm (`Arm A`)** against the **column arm (`Arm B`)** using the `R7` Worthwhile Verdict (`Arm A - Arm B`). For example, if row `eve_llm_instruct` / column `eve_rag_instruct` shows **Clear Advantage**, `eve_llm_instruct` is clearly preferred over `eve_rag_instruct` (`—` marks self-comparisons or uncompared pairs).

| Arm A \ Arm B | `eve_agentic` | `eve_gee_codegen_instruct` | `eve_gee_codegen_jsc_large` | `eve_gee_codegen_rag` | `eve_llm_fallback` | `eve_llm_instruct` | `eve_llm_jsc_large` | `eve_rag_fallback` | `eve_rag_instruct` | `eve_rag_jsc_large` | `eve_retrieve` | `geostars_gee_analysis` | `geostars_litwebreview` | `host_gee_codegen` | `host_llm` |
| :--- | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: |
| **`eve_agentic`** | — | **Not Worthwhile** | **Clear Advantage** | **Not Worthwhile** | **Clear Advantage** | **Clear Advantage** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Parity** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Clear Advantage** |
| **`eve_gee_codegen_instruct`** | **Not Worthwhile** | — | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** |
| **`eve_gee_codegen_jsc_large`** | **Not Worthwhile** | **Not Worthwhile** | — | **Not Worthwhile** | **Clear Advantage** | **Clear Advantage** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** |
| **`eve_gee_codegen_rag`** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | — | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** |
| **`eve_llm_fallback`** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Clear Advantage** | — | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** |
| **`eve_llm_instruct`** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Clear Advantage** | — | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** |
| **`eve_llm_jsc_large`** | **Clear Advantage** | **Not Worthwhile** | **Clear Advantage** | **Not Worthwhile** | **Clear Advantage** | **Clear Advantage** | — | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** |
| **`eve_rag_fallback`** | **Not Worthwhile** | **Clear Advantage** | **Not Worthwhile** | **Clear Advantage** | **Clear Advantage** | **Clear Advantage** | **Not Worthwhile** | — | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** |
| **`eve_rag_instruct`** | **Not Worthwhile** | **Clear Advantage** | **Clear Advantage** | **Clear Advantage** | **Clear Advantage** | **Clear Advantage** | **Not Worthwhile** | **Clear Advantage** | — | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Clear Advantage** |
| **`eve_rag_jsc_large`** | **Parity** | **Not Worthwhile** | **Clear Advantage** | **Not Worthwhile** | **Clear Advantage** | **Clear Advantage** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | — | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** |
| **`eve_retrieve`** | **Not Worthwhile** | **Clear Advantage** | **Clear Advantage** | **Clear Advantage** | **Clear Advantage** | **Clear Advantage** | **Not Worthwhile** | **Clear Advantage** | **Not Worthwhile** | **Not Worthwhile** | — | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Clear Advantage** |
| **`geostars_gee_analysis`** | **Clear Advantage** | **Clear Advantage** | **Clear Advantage** | **Clear Advantage** | **Clear Advantage** | **Clear Advantage** | **Clear Advantage** | **Clear Advantage** | **Clear Advantage** | **Clear Advantage** | **Clear Advantage** | — | **Not Worthwhile** | **Not Worthwhile** | **Clear Advantage** |
| **`geostars_litwebreview`** | **Clear Advantage** | **Clear Advantage** | **Clear Advantage** | **Clear Advantage** | **Clear Advantage** | **Clear Advantage** | **Clear Advantage** | **Clear Advantage** | **Clear Advantage** | **Clear Advantage** | **Clear Advantage** | **Not Worthwhile** | — | **Clear Advantage** | **Clear Advantage** |
| **`host_gee_codegen`** | **Clear Advantage** | **Clear Advantage** | **Clear Advantage** | **Clear Advantage** | **Clear Advantage** | **Clear Advantage** | **Clear Advantage** | **Clear Advantage** | **Clear Advantage** | **Clear Advantage** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | — | **Clear Advantage** |
| **`host_llm`** | **Not Worthwhile** | **Clear Advantage** | **Clear Advantage** | **Clear Advantage** | **Clear Advantage** | **Clear Advantage** | **Not Worthwhile** | **Clear Advantage** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | **Not Worthwhile** | — |

### Paired Deltas & `R7` Details [(?)](# "Paired Deltas & R7 Details: Directed pairwise comparisons showing paired question count n, Win/Tie/Loss split, 95% bootstrap CIs on R1 and R4 deltas, McNemar p-value, and R7 conditions.")

| Arm A vs. Arm B | n | W/T/L | ΔR1 [95% CI] | ΔR4 (McNemar p) | R7 Verdict | Conditions |
| :--- | :-: | :-: | :--- | :--- | :--- | :--- |
| `eve_agentic` vs `eve_gee_codegen_instruct` | 1 | 1/0/0 | +3.80 [+3.80, +3.80] | +2.50 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_agentic R1=3.80/R4=3.00 vs. eve_gee_codegen_instruct R1=0.00/R4=0.50. |
| `eve_agentic` vs `eve_gee_codegen_jsc_large` | 1 | 1/0/0 | -1.00 [-1.00, -1.00] | +2.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — eve_agentic R1=3.80/R4=3.00 vs. eve_gee_codegen_jsc_large R1=4.80/R4=1.00. |
| `eve_agentic` vs `eve_gee_codegen_rag` | 1 | 1/0/0 | +3.80 [+3.80, +3.80] | +2.50 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_agentic R1=3.80/R4=3.00 vs. eve_gee_codegen_rag R1=0.00/R4=0.50. |
| `eve_agentic` vs `eve_llm_fallback` | 1 | 1/0/0 | +2.80 [+2.80, +2.80] | +3.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — eve_agentic R1=3.80/R4=3.00 vs. eve_llm_fallback R1=1.00/R4=0.00. |
| `eve_agentic` vs `eve_llm_instruct` | 1 | 1/0/0 | +3.80 [+3.80, +3.80] | +0.50 (p=1.0) | **Clear Advantage** | Mean rubric scores — eve_agentic R1=3.80/R4=3.00 vs. eve_llm_instruct R1=0.00/R4=2.50. |
| `eve_agentic` vs `eve_llm_jsc_large` | 1 | 0/0/1 | -1.20 [-1.20, -1.20] | -0.50 (p=1.0) | **Not Worthwhile** | Note: eve_agentic was faster/cheaper (ΔR6=+0.56), but quality deficit outweighs speed. |
| `eve_agentic` vs `eve_rag_fallback` | 1 | 1/0/0 | +1.60 [+1.60, +1.60] | +2.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_agentic R1=3.80/R4=3.00 vs. eve_rag_fallback R1=2.20/R4=1.00. |
| `eve_agentic` vs `eve_rag_instruct` | 1 | 1/0/0 | +0.80 [+0.80, +0.80] | +0.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_agentic R1=3.80/R4=3.00 vs. eve_rag_instruct R1=3.00/R4=3.00. |
| `eve_agentic` vs `eve_rag_jsc_large` | 1 | 0/1/0 | +0.00 [+0.00, +0.00] | +0.00 (p=1.0) | **Parity** | Operational tie-breaker favors eve_agentic on efficiency (ΔR6=+0.56). |
| `eve_agentic` vs `eve_retrieve` | 1 | 0/1/0 | +0.60 [+0.60, +0.60] | +0.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_agentic R1=3.80/R4=3.00 vs. eve_retrieve R1=3.20/R4=3.00. |
| `eve_agentic` vs `geostars_gee_analysis` | 1 | 0/0/1 | -0.70 [-0.70, -0.70] | -2.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_agentic R1=3.80/R4=3.00 vs. geostars_gee_analysis R1=4.50/R4=5.00. |
| `eve_agentic` vs `geostars_litwebreview` | 1 | 0/0/1 | -1.20 [-1.20, -1.20] | -2.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_agentic R1=3.80/R4=3.00 vs. geostars_litwebreview R1=5.00/R4=5.00. |
| `eve_agentic` vs `host_gee_codegen` | 1 | 0/0/1 | -0.40 [-0.40, -0.40] | -2.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_agentic R1=3.80/R4=3.00 vs. host_gee_codegen R1=4.20/R4=5.00. |
| `eve_agentic` vs `host_llm` | 1 | 1/0/0 | +1.00 [+1.00, +1.00] | +0.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — eve_agentic R1=3.80/R4=3.00 vs. host_llm R1=2.80/R4=3.00. |
| `eve_gee_codegen_instruct` vs `eve_agentic` | 1 | 0/0/1 | -3.80 [-3.80, -3.80] | -2.50 (p=1.0) | **Not Worthwhile** | Note: eve_gee_codegen_instruct was faster/cheaper (ΔR6=+2.50), but quality deficit outweighs speed. |
| `eve_gee_codegen_instruct` vs `eve_gee_codegen_jsc_large` | 1 | 0/0/1 | -4.80 [-4.80, -4.80] | -0.50 (p=1.0) | **Not Worthwhile** | Note: eve_gee_codegen_instruct was faster/cheaper (ΔR6=+3.06), but quality deficit outweighs speed. |
| `eve_gee_codegen_instruct` vs `eve_gee_codegen_rag` | 1 | 0/1/0 | +0.00 [+0.00, +0.00] | +0.00 (p=1.0) | **Not Worthwhile** | Note: eve_gee_codegen_instruct was faster/cheaper (ΔR6=+0.88), but quality deficit outweighs speed. |
| `eve_gee_codegen_instruct` vs `eve_llm_fallback` | 1 | 0/0/1 | -1.00 [-1.00, -1.00] | +0.50 (p=1.0) | **Not Worthwhile** | Note: eve_gee_codegen_instruct was faster/cheaper (ΔR6=+1.74), but quality deficit outweighs speed. |
| `eve_gee_codegen_instruct` vs `eve_llm_instruct` | 1 | 0/0/1 | +0.00 [+0.00, +0.00] | -2.00 (p=1.0) | **Not Worthwhile** | Note: eve_gee_codegen_instruct was faster/cheaper (ΔR6=+2.38), but quality deficit outweighs speed. |
| `eve_gee_codegen_instruct` vs `eve_llm_jsc_large` | 1 | 0/0/1 | -5.00 [-5.00, -5.00] | -3.00 (p=1.0) | **Not Worthwhile** | Note: eve_gee_codegen_instruct was faster/cheaper (ΔR6=+3.06), but quality deficit outweighs speed. |
| `eve_gee_codegen_instruct` vs `eve_rag_fallback` | 1 | 0/0/1 | -2.20 [-2.20, -2.20] | -0.50 (p=1.0) | **Not Worthwhile** | Note: eve_gee_codegen_instruct was faster/cheaper (ΔR6=+0.75), but quality deficit outweighs speed. |
| `eve_gee_codegen_instruct` vs `eve_rag_instruct` | 1 | 0/0/1 | -3.00 [-3.00, -3.00] | -2.50 (p=1.0) | **Not Worthwhile** | Note: eve_gee_codegen_instruct was faster/cheaper (ΔR6=+0.77), but quality deficit outweighs speed. |
| `eve_gee_codegen_instruct` vs `eve_rag_jsc_large` | 1 | 0/0/1 | -3.80 [-3.80, -3.80] | -2.50 (p=1.0) | **Not Worthwhile** | Note: eve_gee_codegen_instruct was faster/cheaper (ΔR6=+3.06), but quality deficit outweighs speed. |
| `eve_gee_codegen_instruct` vs `eve_retrieve` | 1 | 0/0/1 | -3.20 [-3.20, -3.20] | -2.50 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_gee_codegen_instruct R1=0.00/R4=0.50 vs. eve_retrieve R1=3.20/R4=3.00. |
| `eve_gee_codegen_instruct` vs `geostars_gee_analysis` | 1 | 0/0/1 | -4.50 [-4.50, -4.50] | -4.50 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_gee_codegen_instruct R1=0.00/R4=0.50 vs. geostars_gee_analysis R1=4.50/R4=5.00. |
| `eve_gee_codegen_instruct` vs `geostars_litwebreview` | 1 | 0/0/1 | -5.00 [-5.00, -5.00] | -4.50 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_gee_codegen_instruct R1=0.00/R4=0.50 vs. geostars_litwebreview R1=5.00/R4=5.00. |
| `eve_gee_codegen_instruct` vs `host_gee_codegen` | 1 | 0/0/1 | -4.20 [-4.20, -4.20] | -4.50 (p=1.0) | **Not Worthwhile** | Note: eve_gee_codegen_instruct was faster/cheaper (ΔR6=+1.26), but quality deficit outweighs speed. |
| `eve_gee_codegen_instruct` vs `host_llm` | 1 | 0/0/1 | -2.80 [-2.80, -2.80] | -2.50 (p=1.0) | **Not Worthwhile** | Note: eve_gee_codegen_instruct was faster/cheaper (ΔR6=+1.37), but quality deficit outweighs speed. |
| `eve_gee_codegen_jsc_large` vs `eve_agentic` | 1 | 0/0/1 | +1.00 [+1.00, +1.00] | -2.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_gee_codegen_jsc_large R1=4.80/R4=1.00 vs. eve_agentic R1=3.80/R4=3.00. |
| `eve_gee_codegen_jsc_large` vs `eve_gee_codegen_instruct` | 1 | 1/0/0 | +4.80 [+4.80, +4.80] | +0.50 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_gee_codegen_jsc_large R1=4.80/R4=1.00 vs. eve_gee_codegen_instruct R1=0.00/R4=0.50. |
| `eve_gee_codegen_jsc_large` vs `eve_gee_codegen_rag` | 1 | 1/0/0 | +4.80 [+4.80, +4.80] | +0.50 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_gee_codegen_jsc_large R1=4.80/R4=1.00 vs. eve_gee_codegen_rag R1=0.00/R4=0.50. |
| `eve_gee_codegen_jsc_large` vs `eve_llm_fallback` | 1 | 1/0/0 | +3.80 [+3.80, +3.80] | +1.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — eve_gee_codegen_jsc_large R1=4.80/R4=1.00 vs. eve_llm_fallback R1=1.00/R4=0.00. |
| `eve_gee_codegen_jsc_large` vs `eve_llm_instruct` | 1 | 1/0/0 | +4.80 [+4.80, +4.80] | -1.50 (p=1.0) | **Clear Advantage** | Mean rubric scores — eve_gee_codegen_jsc_large R1=4.80/R4=1.00 vs. eve_llm_instruct R1=0.00/R4=2.50. |
| `eve_gee_codegen_jsc_large` vs `eve_llm_jsc_large` | 1 | 0/0/1 | -0.20 [-0.20, -0.20] | -2.50 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_gee_codegen_jsc_large R1=4.80/R4=1.00 vs. eve_llm_jsc_large R1=5.00/R4=3.50. |
| `eve_gee_codegen_jsc_large` vs `eve_rag_fallback` | 1 | 1/0/0 | +2.60 [+2.60, +2.60] | +0.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_gee_codegen_jsc_large R1=4.80/R4=1.00 vs. eve_rag_fallback R1=2.20/R4=1.00. |
| `eve_gee_codegen_jsc_large` vs `eve_rag_instruct` | 1 | 0/0/1 | +1.80 [+1.80, +1.80] | -2.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_gee_codegen_jsc_large R1=4.80/R4=1.00 vs. eve_rag_instruct R1=3.00/R4=3.00. |
| `eve_gee_codegen_jsc_large` vs `eve_rag_jsc_large` | 1 | 0/0/1 | +1.00 [+1.00, +1.00] | -2.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_gee_codegen_jsc_large R1=4.80/R4=1.00 vs. eve_rag_jsc_large R1=3.80/R4=3.00. |
| `eve_gee_codegen_jsc_large` vs `eve_retrieve` | 1 | 0/0/1 | +1.60 [+1.60, +1.60] | -2.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_gee_codegen_jsc_large R1=4.80/R4=1.00 vs. eve_retrieve R1=3.20/R4=3.00. |
| `eve_gee_codegen_jsc_large` vs `geostars_gee_analysis` | 1 | 0/0/1 | +0.30 [+0.30, +0.30] | -4.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_gee_codegen_jsc_large R1=4.80/R4=1.00 vs. geostars_gee_analysis R1=4.50/R4=5.00. |
| `eve_gee_codegen_jsc_large` vs `geostars_litwebreview` | 1 | 0/0/1 | -0.20 [-0.20, -0.20] | -4.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_gee_codegen_jsc_large R1=4.80/R4=1.00 vs. geostars_litwebreview R1=5.00/R4=5.00. |
| `eve_gee_codegen_jsc_large` vs `host_gee_codegen` | 1 | 0/0/1 | +0.60 [+0.60, +0.60] | -4.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_gee_codegen_jsc_large R1=4.80/R4=1.00 vs. host_gee_codegen R1=4.20/R4=5.00. |
| `eve_gee_codegen_jsc_large` vs `host_llm` | 1 | 0/1/0 | +2.00 [+2.00, +2.00] | -2.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_gee_codegen_jsc_large R1=4.80/R4=1.00 vs. host_llm R1=2.80/R4=3.00. |
| `eve_gee_codegen_rag` vs `eve_agentic` | 1 | 0/0/1 | -3.80 [-3.80, -3.80] | -2.50 (p=1.0) | **Not Worthwhile** | Note: eve_gee_codegen_rag was faster/cheaper (ΔR6=+1.62), but quality deficit outweighs speed. |
| `eve_gee_codegen_rag` vs `eve_gee_codegen_instruct` | 1 | 0/1/0 | +0.00 [+0.00, +0.00] | +0.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_gee_codegen_rag R1=0.00/R4=0.50 vs. eve_gee_codegen_instruct R1=0.00/R4=0.50. |
| `eve_gee_codegen_rag` vs `eve_gee_codegen_jsc_large` | 1 | 0/0/1 | -4.80 [-4.80, -4.80] | -0.50 (p=1.0) | **Not Worthwhile** | Note: eve_gee_codegen_rag was faster/cheaper (ΔR6=+2.18), but quality deficit outweighs speed. |
| `eve_gee_codegen_rag` vs `eve_llm_fallback` | 1 | 0/0/1 | -1.00 [-1.00, -1.00] | +0.50 (p=1.0) | **Not Worthwhile** | Note: eve_gee_codegen_rag was faster/cheaper (ΔR6=+0.86), but quality deficit outweighs speed. |
| `eve_gee_codegen_rag` vs `eve_llm_instruct` | 1 | 0/0/1 | +0.00 [+0.00, +0.00] | -2.00 (p=1.0) | **Not Worthwhile** | Note: eve_gee_codegen_rag was faster/cheaper (ΔR6=+1.50), but quality deficit outweighs speed. |
| `eve_gee_codegen_rag` vs `eve_llm_jsc_large` | 1 | 0/0/1 | -5.00 [-5.00, -5.00] | -3.00 (p=1.0) | **Not Worthwhile** | Note: eve_gee_codegen_rag was faster/cheaper (ΔR6=+2.18), but quality deficit outweighs speed. |
| `eve_gee_codegen_rag` vs `eve_rag_fallback` | 1 | 0/0/1 | -2.20 [-2.20, -2.20] | -0.50 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_gee_codegen_rag R1=0.00/R4=0.50 vs. eve_rag_fallback R1=2.20/R4=1.00. |
| `eve_gee_codegen_rag` vs `eve_rag_instruct` | 1 | 0/0/1 | -3.00 [-3.00, -3.00] | -2.50 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_gee_codegen_rag R1=0.00/R4=0.50 vs. eve_rag_instruct R1=3.00/R4=3.00. |
| `eve_gee_codegen_rag` vs `eve_rag_jsc_large` | 1 | 0/0/1 | -3.80 [-3.80, -3.80] | -2.50 (p=1.0) | **Not Worthwhile** | Note: eve_gee_codegen_rag was faster/cheaper (ΔR6=+2.18), but quality deficit outweighs speed. |
| `eve_gee_codegen_rag` vs `eve_retrieve` | 1 | 0/0/1 | -3.20 [-3.20, -3.20] | -2.50 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_gee_codegen_rag R1=0.00/R4=0.50 vs. eve_retrieve R1=3.20/R4=3.00. |
| `eve_gee_codegen_rag` vs `geostars_gee_analysis` | 1 | 0/0/1 | -4.50 [-4.50, -4.50] | -4.50 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_gee_codegen_rag R1=0.00/R4=0.50 vs. geostars_gee_analysis R1=4.50/R4=5.00. |
| `eve_gee_codegen_rag` vs `geostars_litwebreview` | 1 | 0/0/1 | -5.00 [-5.00, -5.00] | -4.50 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_gee_codegen_rag R1=0.00/R4=0.50 vs. geostars_litwebreview R1=5.00/R4=5.00. |
| `eve_gee_codegen_rag` vs `host_gee_codegen` | 1 | 0/0/1 | -4.20 [-4.20, -4.20] | -4.50 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_gee_codegen_rag R1=0.00/R4=0.50 vs. host_gee_codegen R1=4.20/R4=5.00. |
| `eve_gee_codegen_rag` vs `host_llm` | 1 | 0/0/1 | -2.80 [-2.80, -2.80] | -2.50 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_gee_codegen_rag R1=0.00/R4=0.50 vs. host_llm R1=2.80/R4=3.00. |
| `eve_llm_fallback` vs `eve_agentic` | 1 | 0/0/1 | -2.80 [-2.80, -2.80] | -3.00 (p=1.0) | **Not Worthwhile** | Note: eve_llm_fallback was faster/cheaper (ΔR6=+0.76), but quality deficit outweighs speed. |
| `eve_llm_fallback` vs `eve_gee_codegen_instruct` | 1 | 1/0/0 | +1.00 [+1.00, +1.00] | -0.50 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_llm_fallback R1=1.00/R4=0.00 vs. eve_gee_codegen_instruct R1=0.00/R4=0.50. |
| `eve_llm_fallback` vs `eve_gee_codegen_jsc_large` | 1 | 0/0/1 | -3.80 [-3.80, -3.80] | -1.00 (p=1.0) | **Not Worthwhile** | Note: eve_llm_fallback was faster/cheaper (ΔR6=+1.32), but quality deficit outweighs speed. |
| `eve_llm_fallback` vs `eve_gee_codegen_rag` | 1 | 1/0/0 | +1.00 [+1.00, +1.00] | -0.50 (p=1.0) | **Clear Advantage** | Mean rubric scores — eve_llm_fallback R1=1.00/R4=0.00 vs. eve_gee_codegen_rag R1=0.00/R4=0.50. |
| `eve_llm_fallback` vs `eve_llm_instruct` | 1 | 0/1/0 | +1.00 [+1.00, +1.00] | -2.50 (p=1.0) | **Not Worthwhile** | Note: eve_llm_fallback was faster/cheaper (ΔR6=+0.64), but quality deficit outweighs speed. |
| `eve_llm_fallback` vs `eve_llm_jsc_large` | 1 | 0/0/1 | -4.00 [-4.00, -4.00] | -3.50 (p=1.0) | **Not Worthwhile** | Note: eve_llm_fallback was faster/cheaper (ΔR6=+1.32), but quality deficit outweighs speed. |
| `eve_llm_fallback` vs `eve_rag_fallback` | 1 | 0/0/1 | -1.20 [-1.20, -1.20] | -1.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_llm_fallback R1=1.00/R4=0.00 vs. eve_rag_fallback R1=2.20/R4=1.00. |
| `eve_llm_fallback` vs `eve_rag_instruct` | 1 | 0/0/1 | -2.00 [-2.00, -2.00] | -3.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_llm_fallback R1=1.00/R4=0.00 vs. eve_rag_instruct R1=3.00/R4=3.00. |
| `eve_llm_fallback` vs `eve_rag_jsc_large` | 1 | 0/0/1 | -2.80 [-2.80, -2.80] | -3.00 (p=1.0) | **Not Worthwhile** | Note: eve_llm_fallback was faster/cheaper (ΔR6=+1.32), but quality deficit outweighs speed. |
| `eve_llm_fallback` vs `eve_retrieve` | 1 | 0/0/1 | -2.20 [-2.20, -2.20] | -3.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_llm_fallback R1=1.00/R4=0.00 vs. eve_retrieve R1=3.20/R4=3.00. |
| `eve_llm_fallback` vs `geostars_gee_analysis` | 1 | 0/0/1 | -3.50 [-3.50, -3.50] | -5.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_llm_fallback R1=1.00/R4=0.00 vs. geostars_gee_analysis R1=4.50/R4=5.00. |
| `eve_llm_fallback` vs `geostars_litwebreview` | 1 | 0/0/1 | -4.00 [-4.00, -4.00] | -5.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_llm_fallback R1=1.00/R4=0.00 vs. geostars_litwebreview R1=5.00/R4=5.00. |
| `eve_llm_fallback` vs `host_gee_codegen` | 1 | 0/0/1 | -3.20 [-3.20, -3.20] | -5.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_llm_fallback R1=1.00/R4=0.00 vs. host_gee_codegen R1=4.20/R4=5.00. |
| `eve_llm_fallback` vs `host_llm` | 1 | 0/0/1 | -1.80 [-1.80, -1.80] | -3.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_llm_fallback R1=1.00/R4=0.00 vs. host_llm R1=2.80/R4=3.00. |
| `eve_llm_instruct` vs `eve_agentic` | 1 | 0/0/1 | -3.80 [-3.80, -3.80] | -0.50 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_llm_instruct R1=0.00/R4=2.50 vs. eve_agentic R1=3.80/R4=3.00. |
| `eve_llm_instruct` vs `eve_gee_codegen_instruct` | 1 | 1/0/0 | +0.00 [+0.00, +0.00] | +2.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_llm_instruct R1=0.00/R4=2.50 vs. eve_gee_codegen_instruct R1=0.00/R4=0.50. |
| `eve_llm_instruct` vs `eve_gee_codegen_jsc_large` | 1 | 0/0/1 | -4.80 [-4.80, -4.80] | +1.50 (p=1.0) | **Not Worthwhile** | Note: eve_llm_instruct was faster/cheaper (ΔR6=+0.68), but quality deficit outweighs speed. |
| `eve_llm_instruct` vs `eve_gee_codegen_rag` | 1 | 1/0/0 | +0.00 [+0.00, +0.00] | +2.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_llm_instruct R1=0.00/R4=2.50 vs. eve_gee_codegen_rag R1=0.00/R4=0.50. |
| `eve_llm_instruct` vs `eve_llm_fallback` | 1 | 0/1/0 | -1.00 [-1.00, -1.00] | +2.50 (p=1.0) | **Clear Advantage** | Mean rubric scores — eve_llm_instruct R1=0.00/R4=2.50 vs. eve_llm_fallback R1=1.00/R4=0.00. |
| `eve_llm_instruct` vs `eve_llm_jsc_large` | 1 | 0/0/1 | -5.00 [-5.00, -5.00] | -1.00 (p=1.0) | **Not Worthwhile** | Note: eve_llm_instruct was faster/cheaper (ΔR6=+0.68), but quality deficit outweighs speed. |
| `eve_llm_instruct` vs `eve_rag_fallback` | 1 | 0/0/1 | -2.20 [-2.20, -2.20] | +1.50 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_llm_instruct R1=0.00/R4=2.50 vs. eve_rag_fallback R1=2.20/R4=1.00. |
| `eve_llm_instruct` vs `eve_rag_instruct` | 1 | 0/0/1 | -3.00 [-3.00, -3.00] | -0.50 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_llm_instruct R1=0.00/R4=2.50 vs. eve_rag_instruct R1=3.00/R4=3.00. |
| `eve_llm_instruct` vs `eve_rag_jsc_large` | 1 | 0/0/1 | -3.80 [-3.80, -3.80] | -0.50 (p=1.0) | **Not Worthwhile** | Note: eve_llm_instruct was faster/cheaper (ΔR6=+0.68), but quality deficit outweighs speed. |
| `eve_llm_instruct` vs `eve_retrieve` | 1 | 0/0/1 | -3.20 [-3.20, -3.20] | -0.50 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_llm_instruct R1=0.00/R4=2.50 vs. eve_retrieve R1=3.20/R4=3.00. |
| `eve_llm_instruct` vs `geostars_gee_analysis` | 1 | 0/0/1 | -4.50 [-4.50, -4.50] | -2.50 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_llm_instruct R1=0.00/R4=2.50 vs. geostars_gee_analysis R1=4.50/R4=5.00. |
| `eve_llm_instruct` vs `geostars_litwebreview` | 1 | 0/0/1 | -5.00 [-5.00, -5.00] | -2.50 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_llm_instruct R1=0.00/R4=2.50 vs. geostars_litwebreview R1=5.00/R4=5.00. |
| `eve_llm_instruct` vs `host_gee_codegen` | 1 | 0/0/1 | -4.20 [-4.20, -4.20] | -2.50 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_llm_instruct R1=0.00/R4=2.50 vs. host_gee_codegen R1=4.20/R4=5.00. |
| `eve_llm_instruct` vs `host_llm` | 1 | 0/0/1 | -2.80 [-2.80, -2.80] | -0.50 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_llm_instruct R1=0.00/R4=2.50 vs. host_llm R1=2.80/R4=3.00. |
| `eve_llm_jsc_large` vs `eve_agentic` | 1 | 1/0/0 | +1.20 [+1.20, +1.20] | +0.50 (p=1.0) | **Clear Advantage** | Mean rubric scores — eve_llm_jsc_large R1=5.00/R4=3.50 vs. eve_agentic R1=3.80/R4=3.00. |
| `eve_llm_jsc_large` vs `eve_gee_codegen_instruct` | 1 | 1/0/0 | +5.00 [+5.00, +5.00] | +3.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_llm_jsc_large R1=5.00/R4=3.50 vs. eve_gee_codegen_instruct R1=0.00/R4=0.50. |
| `eve_llm_jsc_large` vs `eve_gee_codegen_jsc_large` | 1 | 1/0/0 | +0.20 [+0.20, +0.20] | +2.50 (p=1.0) | **Clear Advantage** | Mean rubric scores — eve_llm_jsc_large R1=5.00/R4=3.50 vs. eve_gee_codegen_jsc_large R1=4.80/R4=1.00. |
| `eve_llm_jsc_large` vs `eve_gee_codegen_rag` | 1 | 1/0/0 | +5.00 [+5.00, +5.00] | +3.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_llm_jsc_large R1=5.00/R4=3.50 vs. eve_gee_codegen_rag R1=0.00/R4=0.50. |
| `eve_llm_jsc_large` vs `eve_llm_fallback` | 1 | 1/0/0 | +4.00 [+4.00, +4.00] | +3.50 (p=1.0) | **Clear Advantage** | Mean rubric scores — eve_llm_jsc_large R1=5.00/R4=3.50 vs. eve_llm_fallback R1=1.00/R4=0.00. |
| `eve_llm_jsc_large` vs `eve_llm_instruct` | 1 | 1/0/0 | +5.00 [+5.00, +5.00] | +1.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — eve_llm_jsc_large R1=5.00/R4=3.50 vs. eve_llm_instruct R1=0.00/R4=2.50. |
| `eve_llm_jsc_large` vs `eve_rag_fallback` | 1 | 1/0/0 | +2.80 [+2.80, +2.80] | +2.50 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_llm_jsc_large R1=5.00/R4=3.50 vs. eve_rag_fallback R1=2.20/R4=1.00. |
| `eve_llm_jsc_large` vs `eve_rag_instruct` | 1 | 1/0/0 | +2.00 [+2.00, +2.00] | +0.50 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_llm_jsc_large R1=5.00/R4=3.50 vs. eve_rag_instruct R1=3.00/R4=3.00. |
| `eve_llm_jsc_large` vs `eve_rag_jsc_large` | 1 | 1/0/0 | +1.20 [+1.20, +1.20] | +0.50 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_llm_jsc_large R1=5.00/R4=3.50 vs. eve_rag_jsc_large R1=3.80/R4=3.00. |
| `eve_llm_jsc_large` vs `eve_retrieve` | 1 | 1/0/0 | +1.80 [+1.80, +1.80] | +0.50 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_llm_jsc_large R1=5.00/R4=3.50 vs. eve_retrieve R1=3.20/R4=3.00. |
| `eve_llm_jsc_large` vs `geostars_gee_analysis` | 1 | 0/0/1 | +0.50 [+0.50, +0.50] | -1.50 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_llm_jsc_large R1=5.00/R4=3.50 vs. geostars_gee_analysis R1=4.50/R4=5.00. |
| `eve_llm_jsc_large` vs `geostars_litwebreview` | 1 | 0/0/1 | +0.00 [+0.00, +0.00] | -1.50 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_llm_jsc_large R1=5.00/R4=3.50 vs. geostars_litwebreview R1=5.00/R4=5.00. |
| `eve_llm_jsc_large` vs `host_gee_codegen` | 1 | 0/0/1 | +0.80 [+0.80, +0.80] | -1.50 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_llm_jsc_large R1=5.00/R4=3.50 vs. host_gee_codegen R1=4.20/R4=5.00. |
| `eve_llm_jsc_large` vs `host_llm` | 1 | 1/0/0 | +2.20 [+2.20, +2.20] | +0.50 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_llm_jsc_large R1=5.00/R4=3.50 vs. host_llm R1=2.80/R4=3.00. |
| `eve_rag_fallback` vs `eve_agentic` | 1 | 0/0/1 | -1.60 [-1.60, -1.60] | -2.00 (p=1.0) | **Not Worthwhile** | Note: eve_rag_fallback was faster/cheaper (ΔR6=+1.75), but quality deficit outweighs speed. |
| `eve_rag_fallback` vs `eve_gee_codegen_instruct` | 1 | 1/0/0 | +2.20 [+2.20, +2.20] | +0.50 (p=1.0) | **Clear Advantage** | Mean rubric scores — eve_rag_fallback R1=2.20/R4=1.00 vs. eve_gee_codegen_instruct R1=0.00/R4=0.50. |
| `eve_rag_fallback` vs `eve_gee_codegen_jsc_large` | 1 | 0/0/1 | -2.60 [-2.60, -2.60] | +0.00 (p=1.0) | **Not Worthwhile** | Note: eve_rag_fallback was faster/cheaper (ΔR6=+2.31), but quality deficit outweighs speed. |
| `eve_rag_fallback` vs `eve_gee_codegen_rag` | 1 | 1/0/0 | +2.20 [+2.20, +2.20] | +0.50 (p=1.0) | **Clear Advantage** | Mean rubric scores — eve_rag_fallback R1=2.20/R4=1.00 vs. eve_gee_codegen_rag R1=0.00/R4=0.50. |
| `eve_rag_fallback` vs `eve_llm_fallback` | 1 | 1/0/0 | +1.20 [+1.20, +1.20] | +1.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — eve_rag_fallback R1=2.20/R4=1.00 vs. eve_llm_fallback R1=1.00/R4=0.00. |
| `eve_rag_fallback` vs `eve_llm_instruct` | 1 | 1/0/0 | +2.20 [+2.20, +2.20] | -1.50 (p=1.0) | **Clear Advantage** | Mean rubric scores — eve_rag_fallback R1=2.20/R4=1.00 vs. eve_llm_instruct R1=0.00/R4=2.50. |
| `eve_rag_fallback` vs `eve_llm_jsc_large` | 1 | 0/0/1 | -2.80 [-2.80, -2.80] | -2.50 (p=1.0) | **Not Worthwhile** | Note: eve_rag_fallback was faster/cheaper (ΔR6=+2.31), but quality deficit outweighs speed. |
| `eve_rag_fallback` vs `eve_rag_instruct` | 1 | 0/0/1 | -0.80 [-0.80, -0.80] | -2.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_rag_fallback R1=2.20/R4=1.00 vs. eve_rag_instruct R1=3.00/R4=3.00. |
| `eve_rag_fallback` vs `eve_rag_jsc_large` | 1 | 0/0/1 | -1.60 [-1.60, -1.60] | -2.00 (p=1.0) | **Not Worthwhile** | Note: eve_rag_fallback was faster/cheaper (ΔR6=+2.31), but quality deficit outweighs speed. |
| `eve_rag_fallback` vs `eve_retrieve` | 1 | 0/0/1 | -1.00 [-1.00, -1.00] | -2.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_rag_fallback R1=2.20/R4=1.00 vs. eve_retrieve R1=3.20/R4=3.00. |
| `eve_rag_fallback` vs `geostars_gee_analysis` | 1 | 0/0/1 | -2.30 [-2.30, -2.30] | -4.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_rag_fallback R1=2.20/R4=1.00 vs. geostars_gee_analysis R1=4.50/R4=5.00. |
| `eve_rag_fallback` vs `geostars_litwebreview` | 1 | 0/0/1 | -2.80 [-2.80, -2.80] | -4.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_rag_fallback R1=2.20/R4=1.00 vs. geostars_litwebreview R1=5.00/R4=5.00. |
| `eve_rag_fallback` vs `host_gee_codegen` | 1 | 0/0/1 | -2.00 [-2.00, -2.00] | -4.00 (p=1.0) | **Not Worthwhile** | Note: eve_rag_fallback was faster/cheaper (ΔR6=+0.51), but quality deficit outweighs speed. |
| `eve_rag_fallback` vs `host_llm` | 1 | 0/0/1 | -0.60 [-0.60, -0.60] | -2.00 (p=1.0) | **Not Worthwhile** | Note: eve_rag_fallback was faster/cheaper (ΔR6=+0.62), but quality deficit outweighs speed. |
| `eve_rag_instruct` vs `eve_agentic` | 1 | 0/0/1 | -0.80 [-0.80, -0.80] | +0.00 (p=1.0) | **Not Worthwhile** | Note: eve_rag_instruct was faster/cheaper (ΔR6=+1.73), but quality deficit outweighs speed. |
| `eve_rag_instruct` vs `eve_gee_codegen_instruct` | 1 | 1/0/0 | +3.00 [+3.00, +3.00] | +2.50 (p=1.0) | **Clear Advantage** | Mean rubric scores — eve_rag_instruct R1=3.00/R4=3.00 vs. eve_gee_codegen_instruct R1=0.00/R4=0.50. |
| `eve_rag_instruct` vs `eve_gee_codegen_jsc_large` | 1 | 1/0/0 | -1.80 [-1.80, -1.80] | +2.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — eve_rag_instruct R1=3.00/R4=3.00 vs. eve_gee_codegen_jsc_large R1=4.80/R4=1.00. |
| `eve_rag_instruct` vs `eve_gee_codegen_rag` | 1 | 1/0/0 | +3.00 [+3.00, +3.00] | +2.50 (p=1.0) | **Clear Advantage** | Mean rubric scores — eve_rag_instruct R1=3.00/R4=3.00 vs. eve_gee_codegen_rag R1=0.00/R4=0.50. |
| `eve_rag_instruct` vs `eve_llm_fallback` | 1 | 1/0/0 | +2.00 [+2.00, +2.00] | +3.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — eve_rag_instruct R1=3.00/R4=3.00 vs. eve_llm_fallback R1=1.00/R4=0.00. |
| `eve_rag_instruct` vs `eve_llm_instruct` | 1 | 1/0/0 | +3.00 [+3.00, +3.00] | +0.50 (p=1.0) | **Clear Advantage** | Mean rubric scores — eve_rag_instruct R1=3.00/R4=3.00 vs. eve_llm_instruct R1=0.00/R4=2.50. |
| `eve_rag_instruct` vs `eve_llm_jsc_large` | 1 | 0/0/1 | -2.00 [-2.00, -2.00] | -0.50 (p=1.0) | **Not Worthwhile** | Note: eve_rag_instruct was faster/cheaper (ΔR6=+2.29), but quality deficit outweighs speed. |
| `eve_rag_instruct` vs `eve_rag_fallback` | 1 | 1/0/0 | +0.80 [+0.80, +0.80] | +2.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — eve_rag_instruct R1=3.00/R4=3.00 vs. eve_rag_fallback R1=2.20/R4=1.00. |
| `eve_rag_instruct` vs `eve_rag_jsc_large` | 1 | 0/0/1 | -0.80 [-0.80, -0.80] | +0.00 (p=1.0) | **Not Worthwhile** | Note: eve_rag_instruct was faster/cheaper (ΔR6=+2.29), but quality deficit outweighs speed. |
| `eve_rag_instruct` vs `eve_retrieve` | 1 | 0/1/0 | -0.20 [-0.20, -0.20] | +0.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_rag_instruct R1=3.00/R4=3.00 vs. eve_retrieve R1=3.20/R4=3.00. |
| `eve_rag_instruct` vs `geostars_gee_analysis` | 1 | 0/0/1 | -1.50 [-1.50, -1.50] | -2.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_rag_instruct R1=3.00/R4=3.00 vs. geostars_gee_analysis R1=4.50/R4=5.00. |
| `eve_rag_instruct` vs `geostars_litwebreview` | 1 | 0/0/1 | -2.00 [-2.00, -2.00] | -2.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_rag_instruct R1=3.00/R4=3.00 vs. geostars_litwebreview R1=5.00/R4=5.00. |
| `eve_rag_instruct` vs `host_gee_codegen` | 1 | 0/0/1 | -1.20 [-1.20, -1.20] | -2.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_rag_instruct R1=3.00/R4=3.00 vs. host_gee_codegen R1=4.20/R4=5.00. |
| `eve_rag_instruct` vs `host_llm` | 1 | 1/0/0 | +0.20 [+0.20, +0.20] | +0.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — eve_rag_instruct R1=3.00/R4=3.00 vs. host_llm R1=2.80/R4=3.00. |
| `eve_rag_jsc_large` vs `eve_agentic` | 1 | 0/1/0 | +0.00 [+0.00, +0.00] | +0.00 (p=1.0) | **Parity** | Operational tie-breaker favors eve_agentic on efficiency (ΔR6=-0.56). |
| `eve_rag_jsc_large` vs `eve_gee_codegen_instruct` | 1 | 1/0/0 | +3.80 [+3.80, +3.80] | +2.50 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_rag_jsc_large R1=3.80/R4=3.00 vs. eve_gee_codegen_instruct R1=0.00/R4=0.50. |
| `eve_rag_jsc_large` vs `eve_gee_codegen_jsc_large` | 1 | 1/0/0 | -1.00 [-1.00, -1.00] | +2.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — eve_rag_jsc_large R1=3.80/R4=3.00 vs. eve_gee_codegen_jsc_large R1=4.80/R4=1.00. |
| `eve_rag_jsc_large` vs `eve_gee_codegen_rag` | 1 | 1/0/0 | +3.80 [+3.80, +3.80] | +2.50 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_rag_jsc_large R1=3.80/R4=3.00 vs. eve_gee_codegen_rag R1=0.00/R4=0.50. |
| `eve_rag_jsc_large` vs `eve_llm_fallback` | 1 | 1/0/0 | +2.80 [+2.80, +2.80] | +3.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — eve_rag_jsc_large R1=3.80/R4=3.00 vs. eve_llm_fallback R1=1.00/R4=0.00. |
| `eve_rag_jsc_large` vs `eve_llm_instruct` | 1 | 1/0/0 | +3.80 [+3.80, +3.80] | +0.50 (p=1.0) | **Clear Advantage** | Mean rubric scores — eve_rag_jsc_large R1=3.80/R4=3.00 vs. eve_llm_instruct R1=0.00/R4=2.50. |
| `eve_rag_jsc_large` vs `eve_llm_jsc_large` | 1 | 0/0/1 | -1.20 [-1.20, -1.20] | -0.50 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_rag_jsc_large R1=3.80/R4=3.00 vs. eve_llm_jsc_large R1=5.00/R4=3.50. |
| `eve_rag_jsc_large` vs `eve_rag_fallback` | 1 | 1/0/0 | +1.60 [+1.60, +1.60] | +2.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_rag_jsc_large R1=3.80/R4=3.00 vs. eve_rag_fallback R1=2.20/R4=1.00. |
| `eve_rag_jsc_large` vs `eve_rag_instruct` | 1 | 1/0/0 | +0.80 [+0.80, +0.80] | +0.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_rag_jsc_large R1=3.80/R4=3.00 vs. eve_rag_instruct R1=3.00/R4=3.00. |
| `eve_rag_jsc_large` vs `eve_retrieve` | 1 | 1/0/0 | +0.60 [+0.60, +0.60] | +0.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_rag_jsc_large R1=3.80/R4=3.00 vs. eve_retrieve R1=3.20/R4=3.00. |
| `eve_rag_jsc_large` vs `geostars_gee_analysis` | 1 | 0/0/1 | -0.70 [-0.70, -0.70] | -2.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_rag_jsc_large R1=3.80/R4=3.00 vs. geostars_gee_analysis R1=4.50/R4=5.00. |
| `eve_rag_jsc_large` vs `geostars_litwebreview` | 1 | 0/0/1 | -1.20 [-1.20, -1.20] | -2.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_rag_jsc_large R1=3.80/R4=3.00 vs. geostars_litwebreview R1=5.00/R4=5.00. |
| `eve_rag_jsc_large` vs `host_gee_codegen` | 1 | 0/0/1 | -0.40 [-0.40, -0.40] | -2.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_rag_jsc_large R1=3.80/R4=3.00 vs. host_gee_codegen R1=4.20/R4=5.00. |
| `eve_rag_jsc_large` vs `host_llm` | 1 | 1/0/0 | +1.00 [+1.00, +1.00] | +0.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — eve_rag_jsc_large R1=3.80/R4=3.00 vs. host_llm R1=2.80/R4=3.00. |
| `eve_retrieve` vs `eve_agentic` | 1 | 0/1/0 | -0.60 [-0.60, -0.60] | +0.00 (p=1.0) | **Not Worthwhile** | Note: eve_retrieve was faster/cheaper (ΔR6=+3.26), but quality deficit outweighs speed. |
| `eve_retrieve` vs `eve_gee_codegen_instruct` | 1 | 1/0/0 | +3.20 [+3.20, +3.20] | +2.50 (p=1.0) | **Clear Advantage** | Mean rubric scores — eve_retrieve R1=3.20/R4=3.00 vs. eve_gee_codegen_instruct R1=0.00/R4=0.50. |
| `eve_retrieve` vs `eve_gee_codegen_jsc_large` | 1 | 1/0/0 | -1.60 [-1.60, -1.60] | +2.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — eve_retrieve R1=3.20/R4=3.00 vs. eve_gee_codegen_jsc_large R1=4.80/R4=1.00. |
| `eve_retrieve` vs `eve_gee_codegen_rag` | 1 | 1/0/0 | +3.20 [+3.20, +3.20] | +2.50 (p=1.0) | **Clear Advantage** | Mean rubric scores — eve_retrieve R1=3.20/R4=3.00 vs. eve_gee_codegen_rag R1=0.00/R4=0.50. |
| `eve_retrieve` vs `eve_llm_fallback` | 1 | 1/0/0 | +2.20 [+2.20, +2.20] | +3.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — eve_retrieve R1=3.20/R4=3.00 vs. eve_llm_fallback R1=1.00/R4=0.00. |
| `eve_retrieve` vs `eve_llm_instruct` | 1 | 1/0/0 | +3.20 [+3.20, +3.20] | +0.50 (p=1.0) | **Clear Advantage** | Mean rubric scores — eve_retrieve R1=3.20/R4=3.00 vs. eve_llm_instruct R1=0.00/R4=2.50. |
| `eve_retrieve` vs `eve_llm_jsc_large` | 1 | 0/0/1 | -1.80 [-1.80, -1.80] | -0.50 (p=1.0) | **Not Worthwhile** | Note: eve_retrieve was faster/cheaper (ΔR6=+3.82), but quality deficit outweighs speed. |
| `eve_retrieve` vs `eve_rag_fallback` | 1 | 1/0/0 | +1.00 [+1.00, +1.00] | +2.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — eve_retrieve R1=3.20/R4=3.00 vs. eve_rag_fallback R1=2.20/R4=1.00. |
| `eve_retrieve` vs `eve_rag_instruct` | 1 | 0/1/0 | +0.20 [+0.20, +0.20] | +0.00 (p=1.0) | **Not Worthwhile** | Note: eve_retrieve was faster/cheaper (ΔR6=+1.53), but quality deficit outweighs speed. |
| `eve_retrieve` vs `eve_rag_jsc_large` | 1 | 0/0/1 | -0.60 [-0.60, -0.60] | +0.00 (p=1.0) | **Not Worthwhile** | Note: eve_retrieve was faster/cheaper (ΔR6=+3.82), but quality deficit outweighs speed. |
| `eve_retrieve` vs `geostars_gee_analysis` | 1 | 0/0/1 | -1.30 [-1.30, -1.30] | -2.00 (p=1.0) | **Not Worthwhile** | Note: eve_retrieve was faster/cheaper (ΔR6=+0.59), but quality deficit outweighs speed. |
| `eve_retrieve` vs `geostars_litwebreview` | 1 | 0/0/1 | -1.80 [-1.80, -1.80] | -2.00 (p=1.0) | **Not Worthwhile** | Note: eve_retrieve was faster/cheaper (ΔR6=+0.59), but quality deficit outweighs speed. |
| `eve_retrieve` vs `host_gee_codegen` | 1 | 0/0/1 | -1.00 [-1.00, -1.00] | -2.00 (p=1.0) | **Not Worthwhile** | Note: eve_retrieve was faster/cheaper (ΔR6=+2.02), but quality deficit outweighs speed. |
| `eve_retrieve` vs `host_llm` | 1 | 1/0/0 | +0.40 [+0.40, +0.40] | +0.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — eve_retrieve R1=3.20/R4=3.00 vs. host_llm R1=2.80/R4=3.00. |
| `geostars_gee_analysis` vs `eve_agentic` | 1 | 1/0/0 | +0.70 [+0.70, +0.70] | +2.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — geostars_gee_analysis R1=4.50/R4=5.00 vs. eve_agentic R1=3.80/R4=3.00. |
| `geostars_gee_analysis` vs `eve_gee_codegen_instruct` | 1 | 1/0/0 | +4.50 [+4.50, +4.50] | +4.50 (p=1.0) | **Clear Advantage** | Mean rubric scores — geostars_gee_analysis R1=4.50/R4=5.00 vs. eve_gee_codegen_instruct R1=0.00/R4=0.50. |
| `geostars_gee_analysis` vs `eve_gee_codegen_jsc_large` | 1 | 1/0/0 | -0.30 [-0.30, -0.30] | +4.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — geostars_gee_analysis R1=4.50/R4=5.00 vs. eve_gee_codegen_jsc_large R1=4.80/R4=1.00. |
| `geostars_gee_analysis` vs `eve_gee_codegen_rag` | 1 | 1/0/0 | +4.50 [+4.50, +4.50] | +4.50 (p=1.0) | **Clear Advantage** | Mean rubric scores — geostars_gee_analysis R1=4.50/R4=5.00 vs. eve_gee_codegen_rag R1=0.00/R4=0.50. |
| `geostars_gee_analysis` vs `eve_llm_fallback` | 1 | 1/0/0 | +3.50 [+3.50, +3.50] | +5.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — geostars_gee_analysis R1=4.50/R4=5.00 vs. eve_llm_fallback R1=1.00/R4=0.00. |
| `geostars_gee_analysis` vs `eve_llm_instruct` | 1 | 1/0/0 | +4.50 [+4.50, +4.50] | +2.50 (p=1.0) | **Clear Advantage** | Mean rubric scores — geostars_gee_analysis R1=4.50/R4=5.00 vs. eve_llm_instruct R1=0.00/R4=2.50. |
| `geostars_gee_analysis` vs `eve_llm_jsc_large` | 1 | 1/0/0 | -0.50 [-0.50, -0.50] | +1.50 (p=1.0) | **Clear Advantage** | Mean rubric scores — geostars_gee_analysis R1=4.50/R4=5.00 vs. eve_llm_jsc_large R1=5.00/R4=3.50. |
| `geostars_gee_analysis` vs `eve_rag_fallback` | 1 | 1/0/0 | +2.30 [+2.30, +2.30] | +4.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — geostars_gee_analysis R1=4.50/R4=5.00 vs. eve_rag_fallback R1=2.20/R4=1.00. |
| `geostars_gee_analysis` vs `eve_rag_instruct` | 1 | 1/0/0 | +1.50 [+1.50, +1.50] | +2.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — geostars_gee_analysis R1=4.50/R4=5.00 vs. eve_rag_instruct R1=3.00/R4=3.00. |
| `geostars_gee_analysis` vs `eve_rag_jsc_large` | 1 | 1/0/0 | +0.70 [+0.70, +0.70] | +2.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — geostars_gee_analysis R1=4.50/R4=5.00 vs. eve_rag_jsc_large R1=3.80/R4=3.00. |
| `geostars_gee_analysis` vs `eve_retrieve` | 1 | 1/0/0 | +1.30 [+1.30, +1.30] | +2.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — geostars_gee_analysis R1=4.50/R4=5.00 vs. eve_retrieve R1=3.20/R4=3.00. |
| `geostars_gee_analysis` vs `geostars_litwebreview` | 1 | 0/0/1 | -0.50 [-0.50, -0.50] | +0.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — geostars_gee_analysis R1=4.50/R4=5.00 vs. geostars_litwebreview R1=5.00/R4=5.00. |
| `geostars_gee_analysis` vs `host_gee_codegen` | 1 | 0/1/0 | +0.30 [+0.30, +0.30] | +0.00 (p=1.0) | **Not Worthwhile** | Note: geostars_gee_analysis was faster/cheaper (ΔR6=+1.43), but quality deficit outweighs speed. |
| `geostars_gee_analysis` vs `host_llm` | 1 | 1/0/0 | +1.70 [+1.70, +1.70] | +2.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — geostars_gee_analysis R1=4.50/R4=5.00 vs. host_llm R1=2.80/R4=3.00. |
| `geostars_litwebreview` vs `eve_agentic` | 1 | 1/0/0 | +1.20 [+1.20, +1.20] | +2.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — geostars_litwebreview R1=5.00/R4=5.00 vs. eve_agentic R1=3.80/R4=3.00. |
| `geostars_litwebreview` vs `eve_gee_codegen_instruct` | 1 | 1/0/0 | +5.00 [+5.00, +5.00] | +4.50 (p=1.0) | **Clear Advantage** | Mean rubric scores — geostars_litwebreview R1=5.00/R4=5.00 vs. eve_gee_codegen_instruct R1=0.00/R4=0.50. |
| `geostars_litwebreview` vs `eve_gee_codegen_jsc_large` | 1 | 1/0/0 | +0.20 [+0.20, +0.20] | +4.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — geostars_litwebreview R1=5.00/R4=5.00 vs. eve_gee_codegen_jsc_large R1=4.80/R4=1.00. |
| `geostars_litwebreview` vs `eve_gee_codegen_rag` | 1 | 1/0/0 | +5.00 [+5.00, +5.00] | +4.50 (p=1.0) | **Clear Advantage** | Mean rubric scores — geostars_litwebreview R1=5.00/R4=5.00 vs. eve_gee_codegen_rag R1=0.00/R4=0.50. |
| `geostars_litwebreview` vs `eve_llm_fallback` | 1 | 1/0/0 | +4.00 [+4.00, +4.00] | +5.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — geostars_litwebreview R1=5.00/R4=5.00 vs. eve_llm_fallback R1=1.00/R4=0.00. |
| `geostars_litwebreview` vs `eve_llm_instruct` | 1 | 1/0/0 | +5.00 [+5.00, +5.00] | +2.50 (p=1.0) | **Clear Advantage** | Mean rubric scores — geostars_litwebreview R1=5.00/R4=5.00 vs. eve_llm_instruct R1=0.00/R4=2.50. |
| `geostars_litwebreview` vs `eve_llm_jsc_large` | 1 | 1/0/0 | +0.00 [+0.00, +0.00] | +1.50 (p=1.0) | **Clear Advantage** | Mean rubric scores — geostars_litwebreview R1=5.00/R4=5.00 vs. eve_llm_jsc_large R1=5.00/R4=3.50. |
| `geostars_litwebreview` vs `eve_rag_fallback` | 1 | 1/0/0 | +2.80 [+2.80, +2.80] | +4.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — geostars_litwebreview R1=5.00/R4=5.00 vs. eve_rag_fallback R1=2.20/R4=1.00. |
| `geostars_litwebreview` vs `eve_rag_instruct` | 1 | 1/0/0 | +2.00 [+2.00, +2.00] | +2.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — geostars_litwebreview R1=5.00/R4=5.00 vs. eve_rag_instruct R1=3.00/R4=3.00. |
| `geostars_litwebreview` vs `eve_rag_jsc_large` | 1 | 1/0/0 | +1.20 [+1.20, +1.20] | +2.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — geostars_litwebreview R1=5.00/R4=5.00 vs. eve_rag_jsc_large R1=3.80/R4=3.00. |
| `geostars_litwebreview` vs `eve_retrieve` | 1 | 1/0/0 | +1.80 [+1.80, +1.80] | +2.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — geostars_litwebreview R1=5.00/R4=5.00 vs. eve_retrieve R1=3.20/R4=3.00. |
| `geostars_litwebreview` vs `geostars_gee_analysis` | 1 | 1/0/0 | +0.50 [+0.50, +0.50] | +0.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — geostars_litwebreview R1=5.00/R4=5.00 vs. geostars_gee_analysis R1=4.50/R4=5.00. |
| `geostars_litwebreview` vs `host_gee_codegen` | 1 | 1/0/0 | +0.80 [+0.80, +0.80] | +0.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — geostars_litwebreview R1=5.00/R4=5.00 vs. host_gee_codegen R1=4.20/R4=5.00. |
| `geostars_litwebreview` vs `host_llm` | 1 | 1/0/0 | +2.20 [+2.20, +2.20] | +2.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — geostars_litwebreview R1=5.00/R4=5.00 vs. host_llm R1=2.80/R4=3.00. |
| `host_gee_codegen` vs `eve_agentic` | 1 | 1/0/0 | +0.40 [+0.40, +0.40] | +2.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — host_gee_codegen R1=4.20/R4=5.00 vs. eve_agentic R1=3.80/R4=3.00. |
| `host_gee_codegen` vs `eve_gee_codegen_instruct` | 1 | 1/0/0 | +4.20 [+4.20, +4.20] | +4.50 (p=1.0) | **Clear Advantage** | Mean rubric scores — host_gee_codegen R1=4.20/R4=5.00 vs. eve_gee_codegen_instruct R1=0.00/R4=0.50. |
| `host_gee_codegen` vs `eve_gee_codegen_jsc_large` | 1 | 1/0/0 | -0.60 [-0.60, -0.60] | +4.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — host_gee_codegen R1=4.20/R4=5.00 vs. eve_gee_codegen_jsc_large R1=4.80/R4=1.00. |
| `host_gee_codegen` vs `eve_gee_codegen_rag` | 1 | 1/0/0 | +4.20 [+4.20, +4.20] | +4.50 (p=1.0) | **Clear Advantage** | Mean rubric scores — host_gee_codegen R1=4.20/R4=5.00 vs. eve_gee_codegen_rag R1=0.00/R4=0.50. |
| `host_gee_codegen` vs `eve_llm_fallback` | 1 | 1/0/0 | +3.20 [+3.20, +3.20] | +5.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — host_gee_codegen R1=4.20/R4=5.00 vs. eve_llm_fallback R1=1.00/R4=0.00. |
| `host_gee_codegen` vs `eve_llm_instruct` | 1 | 1/0/0 | +4.20 [+4.20, +4.20] | +2.50 (p=1.0) | **Clear Advantage** | Mean rubric scores — host_gee_codegen R1=4.20/R4=5.00 vs. eve_llm_instruct R1=0.00/R4=2.50. |
| `host_gee_codegen` vs `eve_llm_jsc_large` | 1 | 1/0/0 | -0.80 [-0.80, -0.80] | +1.50 (p=1.0) | **Clear Advantage** | Mean rubric scores — host_gee_codegen R1=4.20/R4=5.00 vs. eve_llm_jsc_large R1=5.00/R4=3.50. |
| `host_gee_codegen` vs `eve_rag_fallback` | 1 | 1/0/0 | +2.00 [+2.00, +2.00] | +4.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — host_gee_codegen R1=4.20/R4=5.00 vs. eve_rag_fallback R1=2.20/R4=1.00. |
| `host_gee_codegen` vs `eve_rag_instruct` | 1 | 1/0/0 | +1.20 [+1.20, +1.20] | +2.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — host_gee_codegen R1=4.20/R4=5.00 vs. eve_rag_instruct R1=3.00/R4=3.00. |
| `host_gee_codegen` vs `eve_rag_jsc_large` | 1 | 1/0/0 | +0.40 [+0.40, +0.40] | +2.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — host_gee_codegen R1=4.20/R4=5.00 vs. eve_rag_jsc_large R1=3.80/R4=3.00. |
| `host_gee_codegen` vs `eve_retrieve` | 1 | 1/0/0 | +1.00 [+1.00, +1.00] | +2.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — host_gee_codegen R1=4.20/R4=5.00 vs. eve_retrieve R1=3.20/R4=3.00. |
| `host_gee_codegen` vs `geostars_gee_analysis` | 1 | 0/1/0 | -0.30 [-0.30, -0.30] | +0.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — host_gee_codegen R1=4.20/R4=5.00 vs. geostars_gee_analysis R1=4.50/R4=5.00. |
| `host_gee_codegen` vs `geostars_litwebreview` | 1 | 0/0/1 | -0.80 [-0.80, -0.80] | +0.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — host_gee_codegen R1=4.20/R4=5.00 vs. geostars_litwebreview R1=5.00/R4=5.00. |
| `host_gee_codegen` vs `host_llm` | 1 | 1/0/0 | +1.40 [+1.40, +1.40] | +2.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — host_gee_codegen R1=4.20/R4=5.00 vs. host_llm R1=2.80/R4=3.00. |
| `host_llm` vs `eve_agentic` | 1 | 0/0/1 | -1.00 [-1.00, -1.00] | +0.00 (p=1.0) | **Not Worthwhile** | Note: host_llm was faster/cheaper (ΔR6=+1.13), but quality deficit outweighs speed. |
| `host_llm` vs `eve_gee_codegen_instruct` | 1 | 1/0/0 | +2.80 [+2.80, +2.80] | +2.50 (p=1.0) | **Clear Advantage** | Mean rubric scores — host_llm R1=2.80/R4=3.00 vs. eve_gee_codegen_instruct R1=0.00/R4=0.50. |
| `host_llm` vs `eve_gee_codegen_jsc_large` | 1 | 0/1/0 | -2.00 [-2.00, -2.00] | +2.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — host_llm R1=2.80/R4=3.00 vs. eve_gee_codegen_jsc_large R1=4.80/R4=1.00. |
| `host_llm` vs `eve_gee_codegen_rag` | 1 | 1/0/0 | +2.80 [+2.80, +2.80] | +2.50 (p=1.0) | **Clear Advantage** | Mean rubric scores — host_llm R1=2.80/R4=3.00 vs. eve_gee_codegen_rag R1=0.00/R4=0.50. |
| `host_llm` vs `eve_llm_fallback` | 1 | 1/0/0 | +1.80 [+1.80, +1.80] | +3.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — host_llm R1=2.80/R4=3.00 vs. eve_llm_fallback R1=1.00/R4=0.00. |
| `host_llm` vs `eve_llm_instruct` | 1 | 1/0/0 | +2.80 [+2.80, +2.80] | +0.50 (p=1.0) | **Clear Advantage** | Mean rubric scores — host_llm R1=2.80/R4=3.00 vs. eve_llm_instruct R1=0.00/R4=2.50. |
| `host_llm` vs `eve_llm_jsc_large` | 1 | 0/0/1 | -2.20 [-2.20, -2.20] | -0.50 (p=1.0) | **Not Worthwhile** | Note: host_llm was faster/cheaper (ΔR6=+1.69), but quality deficit outweighs speed. |
| `host_llm` vs `eve_rag_fallback` | 1 | 1/0/0 | +0.60 [+0.60, +0.60] | +2.00 (p=1.0) | **Clear Advantage** | Mean rubric scores — host_llm R1=2.80/R4=3.00 vs. eve_rag_fallback R1=2.20/R4=1.00. |
| `host_llm` vs `eve_rag_instruct` | 1 | 0/0/1 | -0.20 [-0.20, -0.20] | +0.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — host_llm R1=2.80/R4=3.00 vs. eve_rag_instruct R1=3.00/R4=3.00. |
| `host_llm` vs `eve_rag_jsc_large` | 1 | 0/0/1 | -1.00 [-1.00, -1.00] | +0.00 (p=1.0) | **Not Worthwhile** | Note: host_llm was faster/cheaper (ΔR6=+1.69), but quality deficit outweighs speed. |
| `host_llm` vs `eve_retrieve` | 1 | 0/0/1 | -0.40 [-0.40, -0.40] | +0.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — host_llm R1=2.80/R4=3.00 vs. eve_retrieve R1=3.20/R4=3.00. |
| `host_llm` vs `geostars_gee_analysis` | 1 | 0/0/1 | -1.70 [-1.70, -1.70] | -2.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — host_llm R1=2.80/R4=3.00 vs. geostars_gee_analysis R1=4.50/R4=5.00. |
| `host_llm` vs `geostars_litwebreview` | 1 | 0/0/1 | -2.20 [-2.20, -2.20] | -2.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — host_llm R1=2.80/R4=3.00 vs. geostars_litwebreview R1=5.00/R4=5.00. |
| `host_llm` vs `host_gee_codegen` | 1 | 0/0/1 | -1.40 [-1.40, -1.40] | -2.00 (p=1.0) | **Not Worthwhile** | Mean rubric scores — host_llm R1=2.80/R4=3.00 vs. host_gee_codegen R1=4.20/R4=5.00. |

## 2. Per-Arm Rubric & Efficiency Summary [(?)](# "Per-Arm Rubric Summary: Mean 0-5 rubric scores across R1-R6 plus median latency, mean token usage, retrieval Paper Hit@k, and GEE script execution rate for each evaluated arm.")

| Arm | Modality | n | R1 | R2 | R3 | R4 | R5 | R6 | p50 Latency | Mean Tokens | Paper Hit | Exec OK |
| :--- | :--- | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: |
| `eve_agentic` | `agentic` | 1 | 3.80 | 4.50 | 4.50 | 3.00 | 3.80 | 1.06 | 61.3s | 91200 | 100.0% | — |
| `eve_gee_codegen_instruct` | `gee_codegen` | 1 | 0.00 | 0.00 | 0.00 | 0.50 | 0.00 | 3.56 | 15.0s | 11447 | 0.0% | 0.0% |
| `eve_gee_codegen_jsc_large` | `gee_codegen` | 1 | 4.80 | 1.50 | 1.00 | 1.00 | 3.50 | 0.50 | 733.6s | 188738 | 0.0% | 100.0% |
| `eve_gee_codegen_rag` | `gee_codegen` | 1 | 0.00 | 0.50 | 0.50 | 0.50 | 0.00 | 2.68 | 27.4s | 26773 | 0.0% | 0.0% |
| `eve_llm_fallback` | `parametric_llm` | 1 | 1.00 | 1.00 | 1.50 | 0.00 | 0.50 | 1.82 | 18.3s | 87578 | 0.0% | — |
| `eve_llm_instruct` | `parametric_llm` | 1 | 0.00 | 1.00 | 2.00 | 2.50 | 0.00 | 1.18 | 51.2s | 246632 | 0.0% | — |
| `eve_llm_jsc_large` | `parametric_llm` | 1 | 5.00 | 3.50 | 5.00 | 3.50 | 5.00 | 0.50 | 178.9s | 81341 | 0.0% | — |
| `eve_rag_fallback` | `rag` | 1 | 2.20 | 2.00 | 2.50 | 1.00 | 2.50 | 2.81 | 21.5s | 27339 | 0.0% | — |
| `eve_rag_instruct` | `rag` | 1 | 3.00 | 4.50 | 4.50 | 3.00 | 3.00 | 2.79 | 24.0s | 25864 | 100.0% | — |
| `eve_rag_jsc_large` | `rag` | 1 | 3.80 | 4.80 | 4.50 | 3.00 | 4.00 | 0.50 | 282.5s | 197568 | 0.0% | — |
| `eve_retrieve` | `retrieval_only` | 1 | 3.20 | 4.80 | 4.00 | 3.00 | 3.20 | 4.32 | 4.5s | 0 | 100.0% | — |
| `geostars_gee_analysis` | `gee_execution` | 1 | 4.50 | 5.00 | 5.00 | 5.00 | 4.70 | 3.73 | — | — | 0.0% | 100.0% |
| `geostars_litwebreview` | `litwebreview` | 1 | 5.00 | 5.00 | 5.00 | 5.00 | 5.00 | 3.73 | — | — | 100.0% | — |
| `host_gee_codegen` | `gee_codegen` | 1 | 4.20 | 5.00 | 4.50 | 5.00 | 4.50 | 2.30 | 2207.7s | — | 0.0% | 100.0% |
| `host_llm` | `parametric_llm` | 1 | 2.80 | 3.50 | 4.50 | 3.00 | 3.80 | 2.19 | 107.0s | 15211 | 0.0% | — |

## 3. Execution Timing Breakdown [(?)](# "Execution Timing Breakdown: Wall-clock runtime rolled up by pipeline component and itemized by execution stage.")

### Component Totals [(?)](# "Component Totals: Aggregated duration and percentage of total runtime spent in each benchmark phase.")

| Component | Stages | Duration | Share |
| :--- | :-: | ---: | ---: |
| Dataset Sampling & Index Check (`sampling`) | 3 | 2m 05s (125.264s) | 2.1% |
| ESA EVE Execution (`eve`) | 13 | 23m 47s (1427.301s) | 23.4% |
| Host Agent & External Peers (`host_agent`) | 6 | 1h 10m 57s (4257.459s) | 69.7% |
| Blind LLM Judging (`llm_judging`) | 2 | 4m 56s (296.340s) | 4.9% |
| Scoring & Statistics (`scoring`) | 1 | 0.068s (0.068s) | 0.0% |
| **Total** | **25** | **1h 41m 46s** (6106.432s) | **100.0%** |

### Detailed Stage Log [(?)](# "Detailed Stage Log: Individual logged stage runs with item counts, per-item latency, and telemetry source.")

| Stage | Component | Label | Arm | Items | Duration | Sec/Item | Source |
| :--- | :--- | :--- | :--- | :-: | ---: | ---: | :--- |
| `sampling` | `sampling` | MCP get_questions(ids=['q0005'], as_split_manifest=True) | — | 1 | 0.510s | 0.51s | `measured` |
| `index_check` | `sampling` | EVE Qdrant Index Presence Check | — | 1 | 2m 01s | 120.84s | `measured` |
| `export_tasks` | `host_agent` | Export Host Peer Task Prompts | — | 1 | 0.005s | 0.01s | `measured` |
| `index_check` | `sampling` | EVE Qdrant Index Presence Check | — | 1 | 3.9s | 3.91s | `measured` |
| `eve:eve_retrieve` | `eve` | EVE Retrieval Only (Qdrant) | `eve_retrieve` | 1 | 4.7s | 4.71s | `measured` |
| `eve:eve_llm_instruct` | `eve` | EVE-Instruct (Fine-Tuned, No RAG) | `eve_llm_instruct` | 1 | 52.4s | 52.43s | `measured` |
| `eve:eve_llm_fallback` | `eve` | EVE Mistral Small (Base, No RAG) | `eve_llm_fallback` | 1 | 19.3s | 19.26s | `measured` |
| `eve:eve_llm_jsc_large` | `eve` | EVE Mistral Large 4 (No RAG) | `eve_llm_jsc_large` | 1 | 3m 00s | 179.59s | `measured` |
| `eve:eve_rag_instruct` | `eve` | EVE-Instruct + RAG (eve_retrieval) | `eve_rag_instruct` | 1 | 24.7s | 24.70s | `measured` |
| `eve:eve_rag_fallback` | `eve` | Mistral Small + EVE RAG | `eve_rag_fallback` | 1 | 22.9s | 22.89s | `measured` |
| `eve:eve_rag_jsc_large` | `eve` | Mistral Large 4 + EVE RAG | `eve_rag_jsc_large` | 1 | 4m 44s | 283.93s | `measured` |
| `eve:eve_agentic` | `eve` | EVE Agentic (All Enabled EO MCPs) | `eve_agentic` | 1 | 1m 02s | 62.34s | `measured` |
| `eve:eve_gee_codegen_instruct` | `eve` | EVE-Instruct GEE Codegen (Final Script) | `eve_gee_codegen_instruct` | 1 | 12.2s | 12.21s | `measured` |
| `eve:eve_gee_codegen_instruct` | `eve` | EVE-Instruct GEE Codegen (Final Script) | `eve_gee_codegen_instruct` | 1 | 3.7s | 3.70s | `measured` |
| `eve:eve_gee_codegen_rag` | `eve` | EVE-Instruct + RAG GEE Codegen (Final Script) | `eve_gee_codegen_rag` | 1 | 27.1s | 27.06s | `measured` |
| `host_agent:eve_gee_codegen_rag_exec` | `host_agent` | GEE Container Execution (eve_gee_codegen_rag) | `eve_gee_codegen_rag` | 1 | 1.5s | 1.45s | `measured` |
| `eve:eve_gee_codegen_jsc_large` | `eve` | EVE Mistral Large 4 GEE Codegen (Final Script) | `eve_gee_codegen_jsc_large` | 1 | 12m 13s | 732.97s | `measured` |
| `eve:eve_gee_codegen_jsc_large` | `eve` | EVE Mistral Large 4 GEE Codegen (Final Script) | `eve_gee_codegen_jsc_large` | 1 | 1.5s | 1.52s | `measured` |
| `host_agent:host_llm` | `host_agent` | Host Coding Agent (Parametric Only) | `host_llm` | 1 | 1m 47s | 107.00s | `measured` |
| `host_agent:geostars_litwebreview` | `host_agent` | GeoSTARS Lit & Web Review (OpenAlex/arXiv/CrossRef + Web) | `geostars_litwebreview` | 1 | 8m 29s | 508.64s | `measured` |
| `host_agent:geostars_gee_analysis` | `host_agent` | GeoSTARS GEE Analysis Skill | `geostars_gee_analysis` | 1 | 23m 53s | 1432.71s | `measured` |
| `host_agent:host_gee_codegen` | `host_agent` | Host Agent GEE Codegen (Final Script) | `host_gee_codegen` | 1 | 36m 48s | 2207.65s | `measured` |
| `judge_prepare` | `llm_judging` | Prepare Blinded Judging Packets | — | 1 | 0.040s | 0.04s | `measured` |
| `llm_judging` | `llm_judging` | Host Agent Blind R1-R5 Rubric Judging (15 candidates) | — | 15 | 4m 56s | 19.75s | `measured` |
| `scoring` | `scoring` | R1-R7 Deterministic Scoring & Paired Statistics | — | 15 | 0.068s | 0.00s | `measured` |

## 4. LaTeX Table (`R1`-`R6` Per Arm) [(?)](# "LaTeX Table: Publication-ready LaTeX booktabs table of mean R1-R6 scores per arm.")

```latex
\begin{tabular}{lccccccc}
\toprule
Arm & n & R1 & R2 & R3 & R4 & R5 & R6 \\
\midrule
eve\_agentic & 1 & 3.80 & 4.50 & 4.50 & 3.00 & 3.80 & 1.06 \\
eve\_gee\_codegen\_instruct & 1 & 0.00 & 0.00 & 0.00 & 0.50 & 0.00 & 3.56 \\
eve\_gee\_codegen\_jsc\_large & 1 & 4.80 & 1.50 & 1.00 & 1.00 & 3.50 & 0.50 \\
eve\_gee\_codegen\_rag & 1 & 0.00 & 0.50 & 0.50 & 0.50 & 0.00 & 2.68 \\
eve\_llm\_fallback & 1 & 1.00 & 1.00 & 1.50 & 0.00 & 0.50 & 1.82 \\
eve\_llm\_instruct & 1 & 0.00 & 1.00 & 2.00 & 2.50 & 0.00 & 1.18 \\
eve\_llm\_jsc\_large & 1 & 5.00 & 3.50 & 5.00 & 3.50 & 5.00 & 0.50 \\
eve\_rag\_fallback & 1 & 2.20 & 2.00 & 2.50 & 1.00 & 2.50 & 2.81 \\
eve\_rag\_instruct & 1 & 3.00 & 4.50 & 4.50 & 3.00 & 3.00 & 2.79 \\
eve\_rag\_jsc\_large & 1 & 3.80 & 4.80 & 4.50 & 3.00 & 4.00 & 0.50 \\
eve\_retrieve & 1 & 3.20 & 4.80 & 4.00 & 3.00 & 3.20 & 4.32 \\
geostars\_gee\_analysis & 1 & 4.50 & 5.00 & 5.00 & 5.00 & 4.70 & 3.73 \\
geostars\_litwebreview & 1 & 5.00 & 5.00 & 5.00 & 5.00 & 5.00 & 3.73 \\
host\_gee\_codegen & 1 & 4.20 & 5.00 & 4.50 & 5.00 & 4.50 & 2.30 \\
host\_llm & 1 & 2.80 & 3.50 & 4.50 & 3.00 & 3.80 & 2.19 \\
\bottomrule
\end{tabular}
```
