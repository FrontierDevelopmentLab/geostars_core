# `litwebreview_evidence.json` Schema Reference

Input JSON schema consumed by `./scripts/litreview evaluate --evidence-file <path>`.

## Top-Level Fields

| Field | Type | Description |
| :--- | :--- | :--- |
| `question_id` | `str` | Question identifier matching `validation_state.json`. |
| `question` | `str` | Original EO question text. |
| `queries_executed` | `list[str]` | All scholarly and live web search queries executed. |
| `sources` | `list[ExternalSource]` | Deduplicated external sources across journals, arXiv, agencies, communities, news, and web, each tagged with `comparability`, `mismatch_dimensions`, and `comparability_notes`. |
| `metric_comparisons` | `list[MetricComparison]` | Quantitative comparisons between candidate numeric values and external figures or ranges (with optional `comparability` and `mismatch_dimensions`). |
| `triangulation_notes` | `list[TriangulationNote]` | Explicit links reconciling external findings with Steps 1–7 validation outcomes and check IDs. |
| `contradictions` | `list[ContradictionItem]` | Material contradictions against comparable authoritative evidence (`severity`: `"warning"` or `"critical"`). |
| `consensus_verdict` | `str \| null` | Optional override: `strongly_supported`, `broadly_consistent`, `partially_consistent`, `inconclusive`, `divergent`, `contradicted`. Auto-derived when omitted (bounded by `LIT-01` comparability). |
| `comparability_assessment` | `str` | Optional 1–2 sentence summary of how directly external sources match the question's AOI, time span, and measured variable (surfaced in `LIT-01`). |
| `qualitative_assessment` | `str` | Concise qualitative comparison of trend, mechanism, and headline conclusions. |
| `executive_synthesis` | `str` | 2–4 sentence synthesis surfaced in `validation_report.html` and `question_report.html`. |
| `additional_findings` | `list[dict]` | Optional extra custom findings (`{check_name, severity, message, details}`). |
| `unavailable_reason` | `str` | Non-empty only when skipping Step 8 cleanly (emits `LIT-00` `SKIP`). |

## Allowed `source_type` Values
- `journal_article` — Peer-reviewed journal article
- `arxiv_preprint` — arXiv or scientific preprint
- `government_agency` — Government, space agency, or intergovernmental official report (Copernicus EMS, ESA, NASA, USGS, NOAA, AEMET, IPCC, UN)
- `scientific_community` — Scientific consortium, monitoring network, or research institute report (WGMS, NSIDC, WWA, GFW, EFFIS)
- `news_media` — Reputable journalism and science news
- `other_web` — Any other relevant web report, dataset, or portal

## Allowed `comparability` & `mismatch_dimensions` Values (`LIT-01`)
- `comparability`:
  - `direct_comparable` — Directly answers the question over matching spatial extent, time span, and variable definition
  - `partially_comparable` — Addresses the same event/site/phenomenon but differs along one or more scope/method dimensions
  - `contextual_only` — Related background, mechanism, or methodological context without a direct answer
  - `not_comparable` — Different geospatial extent, temporal span, or incompatible physical variable
- `mismatch_dimensions` (list of any applicable tags):
  - `spatial_extent` — Larger, smaller, or shifted AOI / administrative boundary
  - `temporal_span` — Different time period, duration, or cumulative peak vs. single satellite overpass
  - `metric_definition` — Different measured variable, unit, or threshold definition (e.g., rainfall mm or damaged buildings vs. flooded km²)
  - `sensor_methodology` — Different sensor modality (optical vs. SAR), resolution, or model reanalysis vs. remote sensing
  - `no_direct_answer` — Discusses topic or event without directly answering the target question

## Example `litwebreview_evidence.json`

```json
{
  "question_id": "valencia-2024",
  "question": "How large was the flooded area in Valencia following the October 2024 DANA event?",
  "queries_executed": [
    "Valencia October 2024 DANA flood extent Sentinel-1 SAR",
    "Copernicus EMS EMSR773 Valencia flood area",
    "World Weather Attribution Spain Valencia October 2024"
  ],
  "sources": [
    {
      "title": "EMSR773: Flood in Valencia region, Spain",
      "url": "https://mapping.emergency.copernicus.eu/activations/EMSR773/",
      "source_type": "government_agency",
      "venue_or_org": "Copernicus Emergency Management Service",
      "year": 2024,
      "comparability": "direct_comparable",
      "comparability_notes": "Covers the same Oct 2024 Valencia flood event and mapped floodwater extent in km2.",
      "key_finding": "Rapid mapping estimated ~156 km2 of maximum observed floodwater extent across L'Horta Sud and Albufera.",
      "reported_metrics": ["156 km2 peak mapped extent"],
      "discovered_via": "web_search"
    },
    {
      "title": "Rapid attribution of the October 2024 Valencia extreme rainfall event",
      "url": "https://www.worldweatherattribution.org/valencia-floods-2024/",
      "source_type": "scientific_community",
      "venue_or_org": "World Weather Attribution",
      "year": 2024,
      "comparability": "contextual_only",
      "mismatch_dimensions": ["metric_definition", "no_direct_answer"],
      "comparability_notes": "Analyzes 24-hour extreme precipitation intensity (mm) rather than inundated surface area (km2).",
      "key_finding": "Extreme convective rainfall exceeded 400 mm in 24h; urban runoff caused severe flash flooding.",
      "discovered_via": "web_search"
    },
    {
      "title": "SAR Flood Mapping Challenges in Dense Urban Cores",
      "url": "https://arxiv.org/abs/2411.01234",
      "arxiv_id": "2411.01234",
      "source_type": "arxiv_preprint",
      "venue_or_org": "arXiv",
      "year": 2024,
      "comparability": "contextual_only",
      "mismatch_dimensions": ["spatial_extent", "no_direct_answer"],
      "comparability_notes": "Methodological study across multiple European cities; informs SAR urban bias caveat rather than Valencia-specific area.",
      "key_finding": "C-band SAR underestimates standing water inside narrow urban streets due to double-bounce scattering.",
      "discovered_via": "arxiv"
    }
  ],
  "metric_comparisons": [
    {
      "metric": "flood_area_km2",
      "candidate_value": 123.4,
      "external_min": 110.0,
      "external_max": 160.0,
      "unit": "km2",
      "comparability": "direct_comparable",
      "source_title": "EMSR773: Flood in Valencia region, Spain",
      "source_url": "https://mapping.emergency.copernicus.eu/activations/EMSR773/",
      "notes": "Candidate Sentinel-1 snapshot falls within the published range; lower than cumulative peak due to revisit timing and urban SAR masking."
    }
  ],
  "triangulation_notes": [
    {
      "prior_step": "factuality",
      "check_ids": ["FAC-02"],
      "internal_finding": "SAR backscatter thresholding under-detects water in dense urban footprints.",
      "external_context": "Both Copernicus EMSR773 notes and arXiv:2411.01234 document urban double-bounce underestimation in Sentinel-1 flood maps.",
      "alignment": "explains_caveat",
      "supporting_sources": ["EMSR773: Flood in Valencia region, Spain", "SAR Flood Mapping Challenges in Dense Urban Cores"]
    }
  ],
  "contradictions": [],
  "comparability_assessment": "Copernicus EMSR773 provides a directly comparable Valencia flood extent estimate; WWA and arXiv:2411.01234 provide meteorological and SAR-methodology context only.",
  "qualitative_assessment": "Candidate flood footprint and physical mechanism are consistent with Copernicus EMS, scientific attribution reports, and SAR literature; urban underestimation flagged in Step 6 is directly corroborated.",
  "executive_synthesis": "External evidence from Copernicus EMS, World Weather Attribution, and SAR literature supports the candidate 123.4 km2 extent while corroborating Step 6 caveats regarding urban double-bounce and satellite revisit timing."
}
```
