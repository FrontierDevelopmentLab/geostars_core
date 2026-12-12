# Question Brief JSON Schema (`question_brief.json`)

Pass `--narrative-file question_brief.json` to `./scripts/valreport finalize` or
`./scripts/valreport build-question-report` to enrich the automatically generated
`question_report.html` with domain-specific narrative, KPI cards, interactive Chart.js
visualizations, methodological notes, caveats, and linked artifacts.

Every field is optional: omitted sections are automatically derived from
`validation_state.json` (parsed `<RESULT>` XML outputs, Step 1–7 findings/metadata, and
optional `sensitivity_results.json`).

## Example Payload

```json
{
  "title": "Five-Year Retreat of the Mont Blanc Glaciers (2021-2026)",
  "kicker": "GEE Cryosphere Assessment",
  "executive_summary": "Between late summer 2021 and late summer 2026, clean glacier snow and perennial ice across the Mont Blanc massif contracted by -34.78 km2 (-26.69%), while Glacier des Bossons retreated 523.1 m horizontally.",
  "metadata_pills": [
    "2021 vs. 2026 Late-Summer Window (Jul 25 - Sep 30)",
    "COPERNICUS/S2_SR_HARMONIZED (20 m)",
    "GOOGLE/CLOUD_SCORE_PLUS (cs_cdf >= 0.65)"
  ],
  "kpis": [
    {
      "label": "Massif Clean Ice Loss",
      "value": "-34.78",
      "unit": "km2 (-26.69%)",
      "subtitle": "Contracted from 130.32 km2 (2021) to 95.53 km2 (2026).",
      "sensitivity_range": "Sensitivity range: 34.51 - 35.04 km2",
      "accent": "alert",
      "explanation": "Net 5-year contraction in clean glacier snow and ice area across the Mont Blanc massif derived from 20 m Sentinel-2 NDSI composites."
    },
    {
      "label": "Bossons Terminus Retreat",
      "value": "523.1",
      "unit": "m horizontal",
      "subtitle": "~104.6 m/yr recession up the Chamonix flank.",
      "sensitivity_range": "Sensitivity range: 507.1 - 523.1 m",
      "accent": "warn"
    }
  ],
  "charts": [
    {
      "title": "2020-2026 Annual Clean-Ice Trajectory",
      "subtitle": "Massif clean ice area (km2) vs. Glacier des Bossons (km2)",
      "badge": "7-Year Context",
      "badge_tone": "ice",
      "chart_type": "line",
      "labels": ["2020", "2021", "2022", "2023", "2024", "2025", "2026"],
      "datasets": [
        {
          "label": "Mont Blanc Massif (km2)",
          "data": [124.23, 130.56, 103.34, 110.72, 123.06, 111.13, 95.82],
          "color": "#0369a1",
          "fill": true,
          "y_axis_id": "y"
        },
        {
          "label": "Glacier des Bossons (km2)",
          "data": [11.39, 11.72, 10.83, 11.16, 10.99, 10.94, 10.35],
          "color": "#be123c",
          "dashed": true,
          "y_axis_id": "yRight"
        }
      ],
      "y_axis_label": "Massif (km2)",
      "y_right_label": "Bossons (km2)"
    }
  ],
  "methodology_notes": [
    {
      "title": "Why Cloud Score+ over SCL?",
      "body": "Sen2Cor SCL misclassifies bright high-altitude snow as cloud; cs_cdf >= 0.65 achieves 100% clear-sky coverage."
    }
  ],
  "caveats": [
    {
      "title": "Supraglacial Debris Cover on Lower Tongues",
      "badge": "Optical Boundary",
      "badge_tone": "moderate",
      "body": "Optical NDSI thresholding isolates clean ice/firn but excludes rock-covered ice on the lower ~2 km tongue of Mer de Glace.",
      "interpretation": "Bossons 523.1 m reflects true physical terminus recession; Mer de Glace 986.2 m reflects clean-ice / debris boundary migration.",
      "check_ids": ["CMP-04", "FAC-02"]
    }
  ],
  "artifacts": [
    {
      "title": "mont_blanc_retreat_map.html",
      "href": "../mont_blanc_retreat_map.html",
      "description": "Interactive geemap Leaflet map with 2026 RGB, persistent ice, and lost ice.",
      "is_map": true
    },
    {
      "title": "sensitivity_plot.png",
      "href": "../sensitivity_out/sensitivity_plot.png",
      "description": "Full container-generated multi-variable sensitivity sweep plot.",
      "is_sensitivity_plot": true
    }
  ]
}
```

## Field Reference

- `accent` (KPI cards): `"primary"` | `"alert"` | `"warn"` | `"robust"`
- `badge_tone` (charts & caveats): `"ice"` | `"robust"` | `"moderate"` | `"alert"`
- `chart_type`: `"line"` | `"bar"`
- `caveats[*].check_ids`: Any canonical GeoSTARS check codes (`INT-*`, `SAN-*`, `CMP-*`, `FRM-*`, `MTH-*`, `REP-*`, `FAC-*`, `SEN-*`) already addressed by the caveat; uncovered `WARNING` / `CRITICAL` findings from Steps 1–7 are automatically appended as caveat cards.
- `artifacts[*].is_map`: Adds an **Open Interactive Map ↗** CTA button in the sticky sidebar.
- `artifacts[*].is_sensitivity_plot`: Embeds the image inside a collapsible viewer in Section 04.
- `explanation` (optional on `kpis[*]`, `charts[*]`, `breakdown_tables[*]`, `methodology_notes[*]`, `caveats[*]`, `artifacts[*]`): Plain-language domain explanation displayed when hovering/focusing/tapping the `(?)` badge on that card, chart, or table (falls back to a deterministic explanation when omitted).
