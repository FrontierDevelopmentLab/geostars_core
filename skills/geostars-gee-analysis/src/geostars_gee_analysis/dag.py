"""Mermaid DAG validation with optional GEE STAC dataset verification."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from geostars_core.pipelines.mermaid import validate_mermaid_dag
from geostars_gee_analysis.catalogue import fetch_stac_json


def validate_dag(
    mermaid_text: str,
    *,
    check_abstract: bool = False,
    check_datasets: bool = False,
    stac_fetcher: Callable[[str], dict[str, Any] | None] = fetch_stac_json,
) -> dict[str, Any]:
    """Validate a Mermaid EO pipeline DAG and optionally verify referenced datasets."""
    result = validate_mermaid_dag(mermaid_text, check_abstract=check_abstract)
    payload: dict[str, Any] = result.model_dump()

    if check_datasets and result.dag is not None:
        dataset_checks: dict[str, dict[str, Any]] = {}
        for ds_id in result.dag.referenced_datasets:
            stac = stac_fetcher(ds_id)
            if stac is None:
                dataset_checks[ds_id] = {"found_in_stac": False, "title": None}
                payload["warnings"].append(
                    f"Referenced dataset '{ds_id}' was not found in GEE STAC metadata."
                )
            else:
                dataset_checks[ds_id] = {
                    "found_in_stac": True,
                    "dataset_id": stac.get("id"),
                    "title": stac.get("title"),
                }
        payload["dataset_checks"] = dataset_checks

    return payload
