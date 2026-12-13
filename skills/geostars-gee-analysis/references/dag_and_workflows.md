# Abstract DAG Design, Datasets Planning & `QuestionRecord` Schemas

This reference preserves the structured reasoning workflows from `geemcp` so the coding agent produces uniform, machine-verifiable artifacts without any internal LLM calls.

---

## 1. Datasets, Locations & Time Periods Plan

When asked to identify what GEE datasets, AOIs, and time periods are needed to answer a question (before checking live availability), produce a JSON array with this schema:

```json
[
  {
    "dataset": "ESA/WorldCover/v200/2021",
    "date_periods": [
      {"from": "2023-10-01", "to": "2023-12-31"}
    ],
    "explanation": "Provides 10m global land cover classes needed to isolate forest pixels.",
    "aois": [
      {"north-west": [7.65, 47.05], "south-east": [8.00, 46.75]}
    ]
  }
]
```

- Every coordinate pair in `aois` is `[longitude, latitude]`.
- A dataset may appear multiple times if needed in different locations or periods.
- Ground dataset IDs with `./scripts/gee catalogue list --query ...` and `./scripts/gee catalogue metadata ...` whenever unsure.

---

## 2. Abstract Mermaid DAG Specification

Before (or alongside) generating GEE Python code, design a directed acyclic graph in Mermaid syntax (`flowchart TD` or `graph TD`) representing the Earth Observation pipeline:

1. **Verbose domain labels**: Nodes describe *what* Earth Observation step is performed in plain domain terms (e.g., `Load Sentinel-2 surface reflectance imagery (COPERNICUS/S2_SR_HARMONIZED) for 2023`) and **must not** mention Python syntax or Earth Engine API methods (`ee.Image`, `reduceRegion`, `filterBounds`, `getInfo`).
2. **Dataset provenance in labels**: Include exact GEE dataset IDs inside the relevant input node labels so automated dataset checks (`./scripts/gee dag validate --check-datasets`) can verify them against STAC.
3. **Concise quantitative target**: The terminal node(s) should produce the single number or small set of numbers required to answer the question.
4. **Strict acyclicity & Mermaid syntax**: Quote labels containing parentheses or special characters (`N1["Load MODIS NDVI (MODIS/061/MOD13A3)"]`).
5. **Pair with explanation**: Provide a concise high-level textual explanation of the pipeline alongside the Mermaid graph.

Validate with:

```bash
./scripts/gee dag validate --file pipeline.mmd --check-abstract --check-datasets
```

---

## 3. Generating Code from an Abstract DAG or Reasoning Steps

- **From an Abstract Mermaid DAG**: Follow the DAG's topology and datasets as the primary blueprint for `gee_main()`, consulting the original question to confirm exact units, output variable names, and constraints.
- **From Reasoning Steps**: Follow each reasoning step sequentially while double-checking that the steps are scientifically sound and produce the exact answer requested by the question.
- In both modes, strictly follow [gee_code_contract.md](./gee_code_contract.md) and verify execution with `./scripts/gee exec run`.

---

## 4. Dataset Metadata Synthesis Schema

When asked for a rich structured analysis of a GEE dataset (replacing `analyze_metadata`), first call:

```bash
./scripts/gee catalogue metadata <catalog_id>
./scripts/gee catalogue info <dataset_id>
```

Then synthesize the JSON summary:

```json
{
  "dataset_id": "COPERNICUS/S2_SR_HARMONIZED",
  "description": "...",
  "applications": ["..."],
  "availability_start": "2017-03-28T00:00:00Z",
  "availability_end": null,
  "pixel_size": ["10 meters", "20 meters", "60 meters"],
  "cadence": "5 days",
  "bands": [
    {"name": "B4", "description": "Red", "pixel_size": "10 meters", "wavelength": "664.5 nm"}
  ]
}
```

---

## 5. `QuestionRecord` Artifact Format

Use `./scripts/gee record init` and `./scripts/gee record update` to persist structured JSON records compatible with downstream analysis and validation pipelines:

```json
{
  "question": "...",
  "datasets_plan": [],
  "abstract_graph": "flowchart TD\n  ...",
  "abstract_graph_explanation": "...",
  "reasoning_steps": "...",
  "python_code": "...",
  "python_code_status": "success",
  "python_code_result": "<RESULT>...</RESULT>",
  "parsed_results": [
    {"variable_name": "average_ndvi", "value": 0.7712, "units": "dimensionless", "raw_value": "0.7712"}
  ],
  "python_code_error": null,
  "python_code_fix_history": [],
  "factuality_issues": [],
  "sensitivity_summary": null
}
```
