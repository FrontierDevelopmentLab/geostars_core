# `geostars-replication` MCP Server (Validation Step 5)

Prepares independent GEE re-execution briefs and evaluates replicated `<RESULT>` XML or numerical outputs against reference `GroundTruth` and/or candidate responses, emitting the GeoSTARS 3-way truth table (`REP-02` through `REP-06`).

## Tools

- `prepare_replication(question, graph_raw)`
- `evaluate_replication(replicated_output="", ground_truth=None, response_text=None, tolerance=0.1, execution_error=None)`
