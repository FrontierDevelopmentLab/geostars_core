# `geostars-formulas` MCP Server (Validation Step 4 + Step 8 Arithmetic)

Deterministic verification of spectral indices (`NDVI`, `NDWI`, `EVI`, `NBR`, `NDBI`, `SAVI`), expected band usage in Python/JS GEE code, unit conversions (`kelvin_to_celsius`, `m2_to_km2`, `reflectance_scaling`), safe AST arithmetic expression replication (`calculation_replication`), and `mean`-vs-outlier heuristics (`operation_appropriateness`).

## Tools

- `check_formulas(question, graph_raw, code=None, response_text=None, check_arithmetic=True)`
- `check_arithmetic(response_text)`
- `list_reference_formulas()`
