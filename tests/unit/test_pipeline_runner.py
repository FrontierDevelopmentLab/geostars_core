"""Unit tests for SyncInProcessDAGRunner including GEE-style lazy in-memory flows."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

import pytest

from geostars_core.core.errors import NodeExecutionError
from geostars_core.core.types import ArtifactRef, ExecutionStatus
from geostars_core.pipelines import (
    BaseExecutionHook,
    ExecutionContext,
    FunctionNode,
    InputBinding,
    NodeExecutionRecord,
    NodeOutput,
    NodeRegistry,
    NodeSpec,
    PipelineRunResult,
    PipelineSpec,
    SyncInProcessDAGRunner,
)


@dataclass
class _LazyRemoteImage:
    """Mimics an unserializable lazy Google Earth Engine ee.Image handle."""

    asset_id: str
    expression: str
    session_token: object


class _FakeGEEBackend:
    """Mimics a GEE BackendProvider managing session setup and teardown."""

    def __init__(self, project: str) -> None:
        self.project = project
        self.events: list[str] = []
        self.token = object()

    def setup(self, context: ExecutionContext) -> None:
        self.events.append("setup")
        context.set_resource("gee_session", {"project": self.project, "token": self.token})

    def teardown(self, context: ExecutionContext) -> None:
        self.events.append("teardown")


class _RecordingHook(BaseExecutionHook):
    def __init__(self) -> None:
        self.events: list[str] = []

    def on_pipeline_start(self, spec: PipelineSpec, context: ExecutionContext) -> None:
        self.events.append(f"start:{spec.name}")

    def on_node_start(self, node_spec: NodeSpec, context: ExecutionContext) -> None:
        self.events.append(f"node_start:{node_spec.id}")

    def on_node_end(
        self,
        node_spec: NodeSpec,
        record: NodeExecutionRecord,
        context: ExecutionContext,
    ) -> None:
        self.events.append(f"node_end:{node_spec.id}:{record.status.value}")

    def on_node_error(
        self, node_spec: NodeSpec, error: Exception, context: ExecutionContext
    ) -> None:
        self.events.append(f"node_error:{node_spec.id}")

    def on_pipeline_end(self, result: PipelineRunResult, context: ExecutionContext) -> None:
        self.events.append(f"end:{result.status.value}")


def test_gee_style_lazy_in_memory_pipeline_and_json_serialization() -> None:
    backend = _FakeGEEBackend(project="geostars-dev")
    hook = _RecordingHook()

    def load_image(ctx: ExecutionContext, _inputs: Mapping[str, Any], params: Any) -> NodeOutput:
        session = ctx.get_resource("gee_session")
        img = _LazyRemoteImage(
            asset_id=params["asset"],
            expression="raw",
            session_token=session["token"],
        )
        return NodeOutput(values={"image": img}, metadata={"project": session["project"]})

    def compute_ndvi(_ctx: ExecutionContext, inputs: Mapping[str, Any], _params: Any) -> NodeOutput:
        src: _LazyRemoteImage = inputs["image"]
        ndvi_img = _LazyRemoteImage(
            asset_id=src.asset_id,
            expression=f"ndvi({src.expression})",
            session_token=src.session_token,
        )
        return NodeOutput(values={"ndvi": ndvi_img})

    def summarize(_ctx: ExecutionContext, inputs: Mapping[str, Any], _params: Any) -> NodeOutput:
        ndvi_img: _LazyRemoteImage = inputs["ndvi"]
        artifact = ArtifactRef(
            artifact_id="summary_json",
            uri="memory://summary.json",
            media_type="application/json",
        )
        return NodeOutput(
            values={"mean_ndvi": 0.64, "expr": ndvi_img.expression},
            artifacts={"summary": artifact},
        )

    registry = NodeRegistry("node")
    registry.register("load", FunctionNode("load", load_image))
    registry.register("ndvi", FunctionNode("ndvi", compute_ndvi))
    registry.register("summarize", FunctionNode("summarize", summarize))

    spec = PipelineSpec(
        name="gee-ndvi-flow",
        nodes=[
            NodeSpec(id="step_load", node_type="load", params={"asset": "COPERNICUS/S2_SR"}),
            NodeSpec(
                id="step_ndvi",
                node_type="ndvi",
                inputs={"image": InputBinding.from_ref("step_load.image")},
            ),
            NodeSpec(
                id="step_summary",
                node_type="summarize",
                inputs={"ndvi": InputBinding.from_ref("step_ndvi.ndvi")},
            ),
        ],
    )

    runner = SyncInProcessDAGRunner(registry, hooks=[hook], backends=[backend])
    result = runner.run(spec)

    assert result.succeeded is True
    assert result.status == ExecutionStatus.SUCCEEDED
    assert result.execution_order == ["step_load", "step_ndvi", "step_summary"]
    assert backend.events == ["setup", "teardown"]
    assert hook.events == [
        "start:gee-ndvi-flow",
        "node_start:step_load",
        "node_end:step_load:succeeded",
        "node_start:step_ndvi",
        "node_end:step_ndvi:succeeded",
        "node_start:step_summary",
        "node_end:step_summary:succeeded",
        "end:succeeded",
    ]

    # Live non-serializable lazy objects are accessible in memory
    lazy_obj = result.get_value("step_ndvi", "ndvi")
    assert isinstance(lazy_obj, _LazyRemoteImage)
    assert lazy_obj.session_token is backend.token
    assert result.get_value("step_summary", "mean_ndvi") == pytest.approx(0.64)
    assert "step_summary.summary" in result.artifacts

    # Result summary itself remains cleanly JSON-serializable
    dumped = json.loads(result.model_dump_json())
    assert dumped["status"] == "succeeded"
    assert "in_memory_outputs" not in dumped


def test_dry_run_skips_backend_and_node_execution() -> None:
    executed: list[str] = []
    backend = _FakeGEEBackend(project="dry-run-project")
    nodes = {"op": FunctionNode("op", lambda _c, _i, _p: executed.append("ran"))}

    spec = PipelineSpec(
        name="dry-test",
        nodes=[
            NodeSpec(id="first", node_type="op"),
            NodeSpec(id="second", node_type="op", depends_on=["first"]),
        ],
    )
    runner = SyncInProcessDAGRunner(backends=[backend])
    result = runner.run(spec, nodes=nodes, dry_run=True)

    assert result.dry_run is True
    assert result.status == ExecutionStatus.DRY_RUN
    assert executed == []
    assert backend.events == []
    assert [r.status for r in result.node_records.values()] == [
        ExecutionStatus.DRY_RUN,
        ExecutionStatus.DRY_RUN,
    ]


def test_node_failure_tears_down_backend_and_marks_downstream_skipped() -> None:
    backend = _FakeGEEBackend(project="err-project")
    hook = _RecordingHook()

    def boom(_ctx: ExecutionContext, _inputs: Mapping[str, Any], _params: Any) -> NodeOutput:
        raise RuntimeError("GEE quota exceeded")

    nodes = {
        "ok": FunctionNode("ok", lambda _c, _i, _p: NodeOutput.from_value(1)),
        "fail": FunctionNode("fail", boom),
    }
    spec = PipelineSpec(
        name="failing-flow",
        nodes=[
            NodeSpec(id="n1", node_type="ok"),
            NodeSpec(id="n2", node_type="fail", depends_on=["n1"]),
            NodeSpec(id="n3", node_type="ok", depends_on=["n2"]),
        ],
    )
    runner = SyncInProcessDAGRunner(hooks=[hook], backends=[backend])

    # Mode 1: return failed result
    result = runner.run(spec, nodes=nodes, raise_on_error=False)
    assert result.succeeded is False
    assert result.status == ExecutionStatus.FAILED
    assert result.node_records["n1"].status == ExecutionStatus.SUCCEEDED
    assert result.node_records["n2"].status == ExecutionStatus.FAILED
    assert result.node_records["n3"].status == ExecutionStatus.SKIPPED
    assert backend.events == ["setup", "teardown"]
    assert "node_error:n2" in hook.events

    # Mode 2: raise NodeExecutionError
    with pytest.raises(NodeExecutionError, match="GEE quota exceeded"):
        runner.run(spec, nodes=nodes, raise_on_error=True)
    assert backend.events == ["setup", "teardown", "setup", "teardown"]
