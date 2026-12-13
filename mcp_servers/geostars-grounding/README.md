# `geostars-grounding` MCP Server

Local containerized `stdio` MCP server (`network = "none"`) providing empirical grounding checks
for non-code Earth Observation answers:

- **Tool-Trace Auditing (`TLC-00..04`)**: `prepare_tool_trace(...)` and `evaluate_tool_trace(...)`
  — validates tool/API parameter bounds (coordinates, bounding boxes, dates), reconciles final
  prose numbers against tool payloads, and flags silent tool-failure masking.
- **Independent GEE Computational Oracle (`ORC-00..03`)**: `prepare_oracle(...)` and
  `evaluate_oracle(...)` — builds an independent `geostars-gee-analysis` empirical cross-check brief for
  EO-computable questions and grades unit-normalized candidate-vs-GEE concordance (or clean `SKIP`).
