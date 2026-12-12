"""Local MCP server exposing offline claims, EO physics, and calibration validation tools."""

from __future__ import annotations

from typing import Any

from geostars_claims_mcp.logic import (
    check_claims_and_bounds,
    check_eo_physics_text,
    evaluate_calibration_findings,
    list_eo_mission_catalog,
    prepare_calibration_review,
)
from geostars_core.mcp import MCPServerConfig, create_mcp_server, format_tool_error, run_mcp_server

server = create_mcp_server(
    MCPServerConfig(
        name="geostars-claims",
        instructions=(
            "GeoSTARS Non-Code Validation MCP server: deterministic quantitative claim/bounds "
            "auditing (CLM-00..04), offline EO mission & sensor physics checks (PHY-00..04), "
            "and epistemic calibration review (CAL-00..04)."
        ),
    )
)


@server.tool()
def check_claims(question: str, answer_text: str) -> dict[str, Any]:
    """Extract quantitative claims and audit internal consistency, EO physical bounds,
    and spatiotemporal scope completeness (CLM-01..04)."""
    try:
        return check_claims_and_bounds(question, answer_text).to_component_dict()
    except Exception as exc:
        return format_tool_error(exc, code="check_claims_failed")


@server.tool()
def check_eo_physics(
    question: str,
    answer_text: str,
    findings: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Audit EO mission operational dates, sensor modalities, spectral bands, and native
    spatial resolutions against the offline EO_MISSION_CATALOG (PHY-01..04)."""
    try:
        return check_eo_physics_text(
            question, answer_text, findings=findings
        ).to_component_dict()
    except Exception as exc:
        return format_tool_error(exc, code="check_eo_physics_failed")


@server.tool()
def list_eo_missions(mission: str | None = None) -> dict[str, Any]:
    """List curated offline Earth Observation mission & sensor specifications."""
    try:
        return list_eo_mission_catalog(mission=mission)
    except Exception as exc:
        return format_tool_error(exc, code="list_eo_missions_failed")


@server.tool()
def prepare_calibration(
    question: str,
    answer_text: str,
    prior_results: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Compute deterministic calibration heuristics and return the CAL-01..03 review rubric."""
    try:
        return prepare_calibration_review(
            question, answer_text, prior_results=prior_results
        )
    except Exception as exc:
        return format_tool_error(exc, code="prepare_calibration_failed")


@server.tool()
def evaluate_calibration(
    answer_text: str = "",
    findings: list[dict[str, Any]] | None = None,
    prior_results: list[dict[str, Any]] | None = None,
    summary: str = "",
) -> dict[str, Any]:
    """Evaluate epistemic calibration (CAL-01..04) from deterministic signals and/or
    structured host-agent findings."""
    try:
        return evaluate_calibration_findings(
            answer_text=answer_text,
            findings=findings,
            prior_results=prior_results,
            summary=summary,
        ).to_component_dict()
    except Exception as exc:
        return format_tool_error(exc, code="evaluate_calibration_failed")


def main() -> None:
    """Run the geostars-claims MCP server."""
    run_mcp_server(server)


if __name__ == "__main__":
    main()
