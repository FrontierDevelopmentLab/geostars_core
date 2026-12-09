"""Unit tests for PipelineSpec parsing and DAG topological validation."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest
from pydantic import BaseModel

from geostars_core.core.errors import CycleDetectedError, PipelineSpecError
from geostars_core.pipelines import (
    ExecutionContext,
    FunctionNode,
    InputBinding,
    NodeOutput,
    NodeRegistry,
    NodeSpec,
    PipelineNode,
    PipelineSpec,
    SyncInProcessDAGRunner,
)


class _StrictParams(BaseModel):
    scale: int


class _StrictNode(PipelineNode):
    node_type = "strict_op"
    params_model = _StrictParams

    def execute(
        self, context: ExecutionContext, inputs: Mapping[str, Any], params: _StrictParams
    ) -> NodeOutput:
        return NodeOutput.from_value(params.scale)


def _noop_registry(*types: str) -> NodeRegistry:
    reg = NodeRegistry("node")
    for t in types:
        reg.register(t, FunctionNode(t, lambda _ctx, _inp, _p: NodeOutput()))
    return reg


def test_pipeline_spec_from_yaml_json_and_file(tmp_path: Path) -> None:
    yaml_text = """
    name: sentinel-ndvi
    version: "1.0.0"
    params:
      project: demo-gee
    nodes:
      - id: load
        node_type: load_collection
      - id: ndvi
        node_type: calc_ndvi
        inputs:
          collection: load.collection
          mask: load
    """
    spec = PipelineSpec.from_yaml(yaml_text)
    assert spec.name == "sentinel-ndvi"
    assert spec.nodes[1].inputs["collection"] == InputBinding(
        node_id="load", output_key="collection"
    )
    assert spec.nodes[1].inputs["mask"] == InputBinding(node_id="load", output_key="default")

    json_file = tmp_path / "pipe.json"
    json_file.write_text(spec.model_dump_json(), encoding="utf-8")
    loaded = PipelineSpec.from_file(json_file)
    assert loaded == spec


def test_diamond_dag_deterministic_topological_order() -> None:
    spec = PipelineSpec(
        name="diamond",
        nodes=[
            NodeSpec(id="merge", node_type="op", depends_on=["left", "right"]),
            NodeSpec(id="right", node_type="op", depends_on=["root"]),
            NodeSpec(id="left", node_type="op", depends_on=["root"]),
            NodeSpec(id="root", node_type="op"),
        ],
    )
    runner = SyncInProcessDAGRunner(_noop_registry("op"))
    result = runner.validate(spec)

    assert result.valid is True
    # Declaration order preserved among ready nodes: right before left
    assert result.execution_order == ["root", "right", "left", "merge"]


def test_cycle_detection_reports_exact_cycle() -> None:
    spec = PipelineSpec(
        name="cyclic",
        nodes=[
            NodeSpec(id="a", node_type="op", depends_on=["c"]),
            NodeSpec(id="b", node_type="op", depends_on=["a"]),
            NodeSpec(id="c", node_type="op", depends_on=["b"]),
        ],
    )
    runner = SyncInProcessDAGRunner(_noop_registry("op"))

    validation = runner.validate(spec)
    assert validation.valid is False
    assert any("Cycle detected" in err for err in validation.errors)

    with pytest.raises(CycleDetectedError) as exc_info:
        runner.run(spec)
    cycle = exc_info.value.cycle
    assert cycle[0] == cycle[-1]
    assert set(cycle[:-1]) == {"a", "b", "c"}


def test_validation_catches_duplicates_missing_deps_unknown_ops_and_bad_params() -> None:
    reg = NodeRegistry("node")
    reg.register("strict_op", _StrictNode())

    spec = PipelineSpec(
        name="broken",
        nodes=[
            NodeSpec(id="n1", node_type="strict_op", params={"scale": "not-an-int"}),
            NodeSpec(id="n2", node_type="missing_op", depends_on=["ghost"]),
            NodeSpec(id="n1", node_type="strict_op", params={"scale": 10}),
        ],
    )
    runner = SyncInProcessDAGRunner(reg)
    res = runner.validate(spec)

    assert res.valid is False
    assert any("Duplicate node id 'n1'" in e for e in res.errors)
    assert any("unknown dependency 'ghost'" in e for e in res.errors)
    assert any("Unknown node 'missing_op'" in e for e in res.errors)
    assert any("Invalid parameters" in e for e in res.errors)

    with pytest.raises(PipelineSpecError):
        runner.run(spec)
