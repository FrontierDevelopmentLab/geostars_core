# `geostars-sensitivity` MCP Server (Validation Step 7)

Deterministic Mermaid DAG perturbation generator and statistical sensitivity evaluator (`bounds_check`, `variance_check`, `convergence_check`) across temporal, spatial, threshold, and dataset substitution axes.

## Tools

- `generate_perturbations(graph_raw, axes=None, temporal_shift_years=1, spatial_shift_degrees=0.1, threshold_variation_pct=10.0, alt_datasets=None)`
- `evaluate_sensitivity(baseline_value=None, baseline_output=None, axis_results=None, tolerance=0.15, unavailable_reason=None)`
