"""Unit tests for geostars_core.pipelines.mermaid DAG parser and validator."""

from __future__ import annotations

import pytest

from geostars_core.core.errors import PipelineSpecError
from geostars_core.pipelines import parse_mermaid_dag, validate_mermaid_dag


def test_valid_abstract_mermaid_dag_extracts_order_and_datasets() -> None:
    graph = """
    <GRAPH>
    flowchart TD
      A["Load Amazon Basin boundary (WWF/HydroATLAS/v1/Basins/level03)"]
      B["Load 2023 monthly NDVI (MODIS/061/MOD13A3)"]
      A & B -->|clip and average| C["Compute annual mean NDVI over Amazon basin"]
      C --> D["Report average NDVI"]
    </GRAPH>
    """
    res = validate_mermaid_dag(graph, check_abstract=True)
    assert res.valid is True
    assert res.errors == []
    assert res.warnings == []
    assert res.dag is not None
    assert res.dag.direction == "TD"
    assert res.dag.topological_order == ["A", "B", "C", "D"]
    assert res.dag.referenced_datasets == [
        "WWF/HydroATLAS/v1/Basins/level03",
        "MODIS/061/MOD13A3",
    ]
    assert any(e.label == "clip and average" for e in res.dag.edges)


def test_mermaid_dag_detects_cycles_and_abstract_api_warnings() -> None:
    cyclic = """
    ```mermaid
    graph LR
      A[Start] --> B[Middle] --> C[End] --> A
    ```
    """
    res = validate_mermaid_dag(cyclic)
    assert res.valid is False
    assert any("Cycle detected" in e for e in res.errors)

    with pytest.raises(PipelineSpecError):
        parse_mermaid_dag(cyclic)

    non_abstract = """
    flowchart TD
      A["Call ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')"] --> B["Run reduceRegion"]
    """
    res_abs = validate_mermaid_dag(non_abstract, check_abstract=True)
    assert res_abs.valid is True
    assert len(res_abs.warnings) == 2
