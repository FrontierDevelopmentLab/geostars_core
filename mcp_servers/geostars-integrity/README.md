# `geostars-integrity` MCP Server (Validation Step 1)

Deterministic structural DAG integrity validator for Earth Observation Mermaid execution graphs.

## Tools

- `check_integrity(graph_raw, check_abstract=False)`: Parses the Mermaid DAG leniently and checks `non_empty`, `acyclicity`, `connectivity`, `orphan_nodes`, `dataset_roots`, `has_leaves`, `type_mismatch` (INT-07), and optional `abstract_leakage`. Returns a canonical `ComponentResult` dictionary.
- `prepare_graph_fix(graph_raw, issues, round_number=1)`: Formats repair guidance so the host coding agent can correct structural defects and re-validate.
