# `geostars-claims` MCP Server

Local containerized `stdio` MCP server (`network = "none"`) providing offline scientific,
numerical, and epistemic validation checks for non-code Earth Observation answers:

- **Claims (`CLM-00..04`)**: `check_claims(question, answer_text)` — atomic numeric/unit claim
  extraction, internal consistency checks, EO physical bounds validation, and scope completeness.
- **EO Mission & Sensor Physics (`PHY-00..04`)**: `check_eo_physics(question, answer_text, findings=None)`
  and `list_eo_missions(mission=None)` — offline mission operational date, sensor modality, band,
  and spatial resolution verification against `EO_MISSION_CATALOG`.
- **Epistemic Calibration (`CAL-00..04`)**: `prepare_calibration(...)` and `evaluate_calibration(...)`
  — uncertainty disclosure, caveat transparency, and abstention appropriateness audit.
