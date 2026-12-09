"""Local MCP server exposing Step 2 (EO scope, STAC metadata, GEE availability) tools."""

from __future__ import annotations

from typing import Any

from geostars_core.mcp import MCPServerConfig, create_mcp_server, format_tool_error, run_mcp_server
from geostars_sanity_mcp.logic import prepare_sanity_extraction, verify_sanity_references

server = create_mcp_server(
    MCPServerConfig(
        name="geostars-sanity",
        instructions=(
            "GeoSTARS Validation Step 2: EO domain scope check (SAN-01), deterministic dataset "
            "hint extraction, GEE STAC catalog & band verification, and live GEE imagery "
            "availability checks."
        ),
    )
)


@server.tool()
def prepare_sanity(question: str, graph_raw: str) -> dict[str, Any]:
    """Run EO scope check and pre-extract candidate GEE datasets, dates, and bands for
    host-agent confirmation before calling `verify_sanity`."""
    try:
        return prepare_sanity_extraction(question, graph_raw)
    except Exception as exc:
        return format_tool_error(exc, code="prepare_sanity_failed")


@server.tool()
def verify_sanity(
    question: str,
    graph_raw: str,
    extractions: list[dict[str, Any]] | None = None,
    check_stac: bool = True,
    check_availability: bool = True,
) -> dict[str, Any]:
    """Verify EO scope, dataset existence and bands via GEE STAC, and live GEE imagery
    availability. Returns a canonical ComponentResult."""
    try:
        return verify_sanity_references(
            question,
            graph_raw,
            extractions=extractions,
            check_stac=check_stac,
            check_availability=check_availability,
        ).to_component_dict()
    except Exception as exc:
        return format_tool_error(exc, code="verify_sanity_failed")


def main() -> None:
    """Run the geostars-sanity MCP server."""
    run_mcp_server(server)


if __name__ == "__main__":
    main()
