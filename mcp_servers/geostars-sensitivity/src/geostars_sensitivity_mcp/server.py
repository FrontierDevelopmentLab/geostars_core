"""Local MCP server exposing Step 7 (DAG perturbation & statistical sensitivity) tools."""

from __future__ import annotations

from typing import Any

from geostars_core.mcp import MCPServerConfig, create_mcp_server, format_tool_error, run_mcp_server
from geostars_sensitivity_mcp.logic import (
    evaluate_sensitivity_results,
    generate_graph_perturbations,
)

server = create_mcp_server(
    MCPServerConfig(
        name="geostars-sensitivity",
        instructions=(
            "GeoSTARS Validation Step 7: Deterministic Mermaid DAG perturbation generator "
            "(temporal, spatial, threshold, dataset substitution) and bounds/CV/convergence "
            "sensitivity evaluator."
        ),
    )
)


@server.tool()
def generate_perturbations(
    graph_raw: str,
    axes: list[str] | None = None,
    temporal_shift_years: int = 1,
    spatial_shift_degrees: float = 0.1,
    threshold_variation_pct: float = 10.0,
    alt_datasets: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Generate perturbed Mermaid graphs along temporal, spatial, threshold, and dataset axes."""
    try:
        return generate_graph_perturbations(
            graph_raw,
            axes=axes,
            temporal_shift_years=temporal_shift_years,
            spatial_shift_degrees=spatial_shift_degrees,
            threshold_variation_pct=threshold_variation_pct,
            alt_datasets=alt_datasets,
        )
    except Exception as exc:
        return format_tool_error(exc, code="generate_perturbations_failed")


@server.tool()
def evaluate_sensitivity(
    baseline_value: float | None = None,
    baseline_output: str | None = None,
    axis_results: dict[str, Any] | None = None,
    tolerance: float = 0.15,
    unavailable_reason: str | None = None,
) -> dict[str, Any]:
    """Compute bounds, variance (CV), and convergence checks across perturbation runs,
    or record a clean SKIP when runnable code is unavailable."""
    try:
        return evaluate_sensitivity_results(
            baseline_value=baseline_value,
            baseline_output=baseline_output,
            axis_results=axis_results,
            tolerance=tolerance,
            unavailable_reason=unavailable_reason,
        ).to_component_dict()
    except Exception as exc:
        return format_tool_error(exc, code="evaluate_sensitivity_failed")


def main() -> None:
    """Run the geostars-sensitivity MCP server."""
    run_mcp_server(server)


if __name__ == "__main__":
    main()
