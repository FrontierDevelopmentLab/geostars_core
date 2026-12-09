# `geostars-compatibility` MCP Server (Validation Step 3)

Scientific coherence and EO domain compatibility review scaffold (prepare + evaluate).

## Tools

- `prepare_compatibility(question, graph_raw, sanity_metadata=None)`: Returns deterministic structural-ordering hints, parsed graph summary, and the 4-criterion EO scientific compatibility rubric.
- `evaluate_compatibility(findings, summary="")`: Validates structured host-agent findings (`check`, `severity`, `message`) and emits a canonical `ComponentResult`.
