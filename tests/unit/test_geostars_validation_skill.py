"""Unit tests for the geostars-validation skill and live-updating HTML report CLI."""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
_VAL_SRC = REPO_ROOT / "skills" / "geostars-validation" / "src"
if str(_VAL_SRC) not in sys.path:
    sys.path.insert(0, str(_VAL_SRC))

from geostars_core.installer import ComponentKind, load_container_manifest  # noqa: E402
from geostars_core.skills import validate_skill_dir  # noqa: E402
from geostars_validation.cli import main as valreport_main  # noqa: E402
from geostars_validation.state import LiveValidationState  # noqa: E402


def test_geostars_validation_skill_spec_and_manifest() -> None:
    skill_dir = REPO_ROOT / "skills" / "geostars-validation"
    skill_def = validate_skill_dir(skill_dir)
    assert skill_def.frontmatter.name == "geostars-validation"
    assert "7-step" in skill_def.frontmatter.description

    manifest = load_container_manifest(skill_dir)
    assert manifest.kind == ComponentKind.SKILL
    assert manifest.name == "geostars-validation"
    assert manifest.network == "none"
    assert "valreport" in manifest.commands


def test_live_html_report_lifecycle_and_xss_safety(tmp_path: Path, capsys: object) -> None:
    out_dir = tmp_path / "val_out"
    record_file = tmp_path / "record.json"
    record_file.write_text(
        json.dumps(
            {
                "question_id": "q_demo_<script>alert(1)</script>",
                "question": "Compute Sentinel-2 NDVI and burned area in km2 <img src=x>",
                "abstract_graph": (
                    "graph TD\nA[Dataset: COPERNICUS/S2_SR_HARMONIZED] --> B[NDVI] --> A"
                ),
                "python_code": "def gee_main():\n    return 42\n",
                "python_code_result": (
                    "<RESULT><VARIABLE_NAME>burned_area</VARIABLE_NAME>"
                    "<VALUE>100.0</VALUE><UNITS>km2</UNITS></RESULT>"
                ),
            }
        ),
        encoding="utf-8",
    )

    # 1. Init from gee-analysis QuestionRecord JSON
    rc = valreport_main(
        [
            "init",
            "--output-dir",
            str(out_dir),
            "--record-file",
            str(record_file),
            "--refresh-seconds",
            "3",
        ]
    )
    assert rc == 0
    state_file = out_dir / "validation_state.json"
    report_html = out_dir / "validation_report.html"
    assert state_file.is_file()
    assert report_html.is_file()

    html_init = report_html.read_text(encoding="utf-8")
    assert '<meta http-equiv="refresh" content="3">' in html_init
    assert "IN PROGRESS" in html_init
    assert "burned_area" in html_init
    assert "<script>alert(1)</script>" not in html_init
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html_init

    # 2. Start Step 1 -> verify RUNNING indicator appears live
    assert valreport_main(["start-step", "--state", str(state_file), "--step", "integrity"]) == 0
    html_running = report_html.read_text(encoding="utf-8")
    assert "Running Step 1/7" in html_running
    assert "Executing <code>geostars-integrity</code>" in html_running

    # 3. Record DAG correction + finish Step 1
    fixed_graph = tmp_path / "fixed.mmd"
    fixed_graph.write_text(
        "graph TD\nA[Dataset: COPERNICUS/S2_SR_HARMONIZED] --> B[NDVI] --> C[Result]\n",
        encoding="utf-8",
    )
    assert (
        valreport_main(
            [
                "record-correction",
                "--state",
                str(state_file),
                "--step",
                "integrity",
                "--round",
                "1",
                "--issues",
                "Cycle removed",
                "--outcome",
                "pass",
                "--corrected-graph-file",
                str(fixed_graph),
            ]
        )
        == 0
    )

    int_result = {
        "component": "integrity",
        "status": "pass",
        "findings": [
            {
                "check_name": "acyclicity",
                "status": "pass",
                "severity": "info",
                "message": "Graph is acyclic.",
                "details": None,
            }
        ],
        "corrections": ["Cycle removed"],
        "metadata": {"node_count": 3, "edge_count": 2, "root_nodes": ["A"], "leaf_nodes": ["C"]},
    }
    assert (
        valreport_main(
            [
                "finish-step",
                "--state",
                str(state_file),
                "--step",
                "integrity",
                "--result-json",
                json.dumps(int_result),
            ]
        )
        == 0
    )

    # 4. Finish replication with truth table, factuality independently, and skip sensitivity
    rep_result = {
        "component": "replication",
        "status": "pass",
        "findings": [
            {
                "check_name": "truth_table",
                "status": "pass",
                "severity": "info",
                "message": "REP-02: replicated_correctly",
                "details": None,
            }
        ],
        "corrections": [],
        "metadata": {
            "truth_table": [
                {
                    "sub_question": "Burned area",
                    "code": "REP-02",
                    "expected": 100.0,
                    "gee_result": 101.0,
                    "actual": 100.0,
                    "classification": "replicated_correctly",
                }
            ]
        },
    }
    assert (
        valreport_main(
            [
                "finish-step",
                "--state",
                str(state_file),
                "--step",
                "replication",
                "--result-json",
                json.dumps(rep_result),
            ]
        )
        == 0
    )
    assert (
        valreport_main(
            [
                "finish-step",
                "--state",
                str(state_file),
                "--step",
                "factuality",
                "--result-json",
                json.dumps(
                    {
                        "component": "factuality",
                        "status": "warn",
                        "findings": [
                            {
                                "check_name": "weak_points",
                                "status": "warn",
                                "severity": "warning",
                                "message": "Hardcoded date string.",
                                "details": None,
                            }
                        ],
                        "corrections": [],
                        "metadata": {},
                    }
                ),
            ]
        )
        == 0
    )
    assert (
        valreport_main(
            [
                "skip-step",
                "--state",
                str(state_file),
                "--step",
                "sensitivity",
                "--reason",
                "No satisfactory runnable GEE code available.",
            ]
        )
        == 0
    )

    # 5. Finalize -> removes auto-refresh meta tag and emits validation_result.json
    assert (
        valreport_main(
            [
                "finalize",
                "--state",
                str(state_file),
                "--summary",
                "Validation completed independently across all steps.",
            ]
        )
        == 0
    )

    final_html = report_html.read_text(encoding="utf-8")
    assert 'http-equiv="refresh"' not in final_html
    assert "FINALIZED REPORT" in final_html
    assert "Original DAG" in final_html
    assert "Corrected DAG" in final_html
    assert "REP-02" in final_html
    assert "Hardcoded date string." in final_html
    assert "No satisfactory runnable GEE code available." in final_html

    result_json_path = out_dir / "validation_result.json"
    assert result_json_path.is_file()
    result_data = json.loads(result_json_path.read_text(encoding="utf-8"))
    assert result_data["overall_status"] == "warn"
    assert len(result_data["components"]) == 7

    reloaded = LiveValidationState.load(state_file)
    assert reloaded.run_status == "completed"
