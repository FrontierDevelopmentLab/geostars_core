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
    assert "8-step" in skill_def.frontmatter.description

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

    # 1. Init from geostars-gee-analysis QuestionRecord JSON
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
    assert "Running Step 1/8" in html_running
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
                "check_id": "REP-02",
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
    assert '<code class="check-code">INT-02</code>' in final_html
    assert '<code class="check-code">REP-02</code>' in final_html
    assert '<code class="check-code">FAC-02</code>' in final_html
    assert '<code class="check-code">SEN-00</code>' in final_html
    assert "REP-02" in final_html
    assert "Hardcoded date string." in final_html
    assert "No satisfactory runnable GEE code available." in final_html

    result_json_path = out_dir / "validation_result.json"
    assert result_json_path.is_file()
    result_data = json.loads(result_json_path.read_text(encoding="utf-8"))
    assert result_data["overall_status"] == "warn"
    assert len(result_data["components"]) == 8
    by_comp = {c["component"]: c for c in result_data["components"]}
    assert by_comp["integrity"]["findings"][0]["check_id"] == "INT-02"
    assert by_comp["factuality"]["findings"][0]["check_id"] == "FAC-02"
    assert by_comp["sensitivity"]["findings"][0]["check_id"] == "SEN-00"

    # Automatic question_report.html (in val_out) and top-level index.html (promoted from val_out)
    question_report = out_dir / "question_report.html"
    index_html_path = tmp_path / "index.html"
    assert question_report.is_file()
    assert index_html_path.is_file()
    assert not (out_dir / "index.html").exists()
    assert 'href="question_report.html"' in final_html
    assert 'href="../index.html"' in final_html
    # Unified warm cartographic editorial styling across all three HTML pages
    assert "--bg: #f6f4ef" in final_html
    assert "Instrument Serif" in final_html

    q_html = question_report.read_text(encoding="utf-8")
    assert 'href="validation_report.html"' in q_html
    assert 'href="../index.html"' in q_html
    assert "--bg: #f6f4ef" in q_html
    assert "burned_area" in q_html
    assert "Hardcoded date string." in q_html
    assert "No satisfactory runnable GEE code available." in q_html
    assert "<script>alert(1)</script>" not in q_html

    idx_html = index_html_path.read_text(encoding="utf-8")
    assert 'http-equiv="refresh"' not in idx_html
    assert "--bg: #f6f4ef" in idx_html
    assert "Instrument Serif" in idx_html
    assert 'href="val_out/question_report.html"' in idx_html
    assert 'href="val_out/validation_report.html"' in idx_html
    assert 'href="val_out/validation_result.json"' in idx_html
    assert 'href="val_out/validation_state.json"' in idx_html
    assert 'href="record.json"' in idx_html
    assert 'href="fixed.mmd"' in idx_html
    assert "<script>alert(1)</script>" not in idx_html

    reloaded = LiveValidationState.load(state_file)
    assert reloaded.run_status == "completed"
    assert reloaded.question_report_href == "question_report.html"
    assert reloaded.index_root_rel == ".."
    assert reloaded.index_href == "../index.html"


def test_question_report_with_brief_sensitivity_sweep_and_step7_charts(tmp_path: Path) -> None:
    out_dir = tmp_path / "glacier_out"
    graph_file = tmp_path / "glacier.mmd"
    graph_file.write_text(
        "graph TD\n"
        "A[Dataset: COPERNICUS/S2_SR_HARMONIZED 2021-07-25 to 2026-09-30] --> B[Compute NDSI]\n"
        "B --> C[Final Retreat Metrics]\n",
        encoding="utf-8",
    )
    ans_file = tmp_path / "ans.txt"
    ans_file.write_text(
        "<RESULT><VARIABLE_NAME>massif_area_loss</VARIABLE_NAME>"
        "<VALUE>-34.78</VALUE><UNITS>km2</UNITS></RESULT>\n"
        "<RESULT><VARIABLE_NAME>bossons_retreat</VARIABLE_NAME>"
        "<VALUE>523.1</VALUE><UNITS>m</UNITS></RESULT>",
        encoding="utf-8",
    )
    code_file = tmp_path / "analysis.py"
    code_file.write_text("def gee_main(ndsi_threshold=0.4):\n    return -34.78\n", encoding="utf-8")

    assert (
        valreport_main(
            [
                "init",
                "--output-dir",
                str(out_dir),
                "--question-id",
                "mont-blanc-2026",
                "--question",
                "How much did the Mont Blanc glaciers retreat between 2021 and 2026?",
                "--graph-file",
                str(graph_file),
                "--answer-file",
                str(ans_file),
                "--code-file",
                str(code_file),
            ]
        )
        == 0
    )
    state_file = out_dir / "validation_state.json"

    # Record Step 6 warning (FAC-02) and Step 7 perturbations (SEN-06)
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
                                "check_id": "FAC-02",
                                "check_name": "weak_points",
                                "status": "warn",
                                "severity": "warning",
                                "message": "Optical NDSI excludes debris-covered ice.",
                            },
                            {
                                "check_id": "FAC-01",
                                "check_name": "code_inspection",
                                "status": "warn",
                                "severity": "warning",
                                "message": "Uncovered secondary warning </script><img onerror=1>.",
                            },
                        ],
                    }
                ),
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
                "sensitivity",
                "--result-json",
                json.dumps(
                    {
                        "component": "sensitivity",
                        "status": "pass",
                        "findings": [
                            {
                                "check_id": "SEN-06",
                                "check_name": "bounds_check",
                                "status": "pass",
                                "severity": "info",
                                "message": "Within 15% tolerance.",
                            }
                        ],
                        "metadata": {
                            "tolerance": 0.15,
                            "baseline_value": 34.78,
                            "perturbation_results": {
                                "temporal_shift": {
                                    "baseline": 34.78,
                                    "worst_value": 35.40,
                                    "relative_delta": 0.0178,
                                    "within_tolerance": True,
                                    "cv": 0.0125,
                                },
                                "threshold_variation": {
                                    "baseline": 34.78,
                                    "worst_value": 34.51,
                                    "relative_delta": 0.0078,
                                    "within_tolerance": True,
                                    "cv": 0.0055,
                                },
                            },
                        },
                    }
                ),
            ]
        )
        == 0
    )

    brief_file = tmp_path / "brief.json"
    brief_file.write_text(
        json.dumps(
            {
                "title": "Five-Year Retreat of the Mont Blanc Glaciers (2021-2026)",
                "kicker": "GEE Cryosphere Audit",
                "executive_summary": "Clean ice contracted by -34.78 km2 (-26.69%).",
                "kpis": [
                    {
                        "label": "Massif Clean Ice Loss",
                        "value": "-34.78",
                        "unit": "km2",
                        "subtitle": "2021 to 2026 contraction",
                        "sensitivity_range": "34.51 - 35.04 km2",
                        "accent": "alert",
                    }
                ],
                "charts": [
                    {
                        "title": "2020-2026 Annual Clean-Ice Trajectory",
                        "chart_type": "line",
                        "labels": ["2020", "2021", "2026"],
                        "datasets": [
                            {"label": "Massif (km2)", "data": [124.23, 130.32, 95.53]}
                        ],
                        "y_axis_label": "Area (km2)",
                    }
                ],
                "caveats": [
                    {
                        "title": "Supraglacial Debris Cover",
                        "badge": "Optical Boundary",
                        "badge_tone": "moderate",
                        "body": "Optical NDSI excludes granitic debris on lower tongues.",
                        "interpretation": "Bossons measures true snout retreat.",
                        "check_ids": ["FAC-02"],
                    }
                ],
                "artifacts": [
                    {
                        "title": "mont_blanc_map.html",
                        "href": "../mont_blanc_map.html",
                        "description": "Interactive Leaflet glacier retreat map.",
                        "is_map": True,
                    },
                    {
                        "title": "sensitivity_plot.png",
                        "href": "../sensitivity_plot.png",
                        "description": "Multi-variable sweep plot.",
                        "is_sensitivity_plot": True,
                    },
                ],
            }
        ),
        encoding="utf-8",
    )

    sweep_file = tmp_path / "sensitivity_results.json"
    sweep_file.write_text(
        json.dumps(
            {
                "output_variables": [
                    {"name": "massif_area_loss", "units": "km2", "baseline_value": 34.78}
                ],
                "input_variables": [
                    {"name": "ndsi_threshold", "value": 0.4},
                    {"name": "cs_threshold", "value": 0.65},
                ],
                "sensitivity": {
                    "massif_area_loss": {
                        "ndsi_threshold": {
                            "baseline": {"input": 0.4, "output": 34.78},
                            "samples": [
                                {"input": 0.36, "output": 35.04, "is_baseline": False},
                                {"input": 0.4, "output": 34.78, "is_baseline": True},
                                {"input": 0.44, "output": 34.51, "is_baseline": False},
                            ],
                        },
                        "cs_threshold": {
                            "baseline": {"input": 0.65, "output": 34.78},
                            "samples": [
                                {"input": 0.6, "output": 34.64, "is_baseline": False},
                                {"input": 0.65, "output": 34.78, "is_baseline": True},
                                {"input": 0.7, "output": 34.99, "is_baseline": False},
                            ],
                        },
                    }
                },
                "artifacts": {"plot_png": "/workspace/sensitivity_plot.png"},
            }
        ),
        encoding="utf-8",
    )

    custom_html = out_dir / "mont-blanc-glacier-retreat.html"
    assert (
        valreport_main(
            [
                "finalize",
                "--state",
                str(state_file),
                "--narrative-file",
                str(brief_file),
                "--sensitivity-sweep-file",
                str(sweep_file),
                "--question-report",
                str(custom_html),
            ]
        )
        == 0
    )

    assert custom_html.is_file()
    q_html = custom_html.read_text(encoding="utf-8")
    assert "Five-Year Retreat of the Mont Blanc Glaciers (2021-2026)" in q_html
    assert "Open Interactive Map" in q_html
    assert 'href="../mont_blanc_map.html"' in q_html
    assert 'id="geostars-chart-data"' in q_html
    assert "chart-bd-0" in q_html
    assert "chart-sweep-1" in q_html
    assert "chart-pert-2" in q_html
    assert "Supraglacial Debris Cover" in q_html
    # Uncovered FAC-01 warning was automatically merged as a caveat and safely escaped
    assert "FAC-01" in q_html
    assert "</script><img onerror=1>" not in q_html
    # Standalone build-question-report also succeeds
    regen = out_dir / "regen.html"
    assert (
        valreport_main(
            [
                "build-question-report",
                "--state",
                str(state_file),
                "--narrative-file",
                str(brief_file),
                "--output",
                str(regen),
            ]
        )
        == 0
    )
    assert regen.is_file()
    assert 'href="regen.html"' in (out_dir / "validation_report.html").read_text(encoding="utf-8")
    assert 'href="regen.html"' in (out_dir / "index.html").read_text(encoding="utf-8")


def test_output_index_scans_all_asset_categories_subdirs_and_standalone_mode(
    tmp_path: Path,
) -> None:
    out_dir = tmp_path / "full_bundle"
    assert (
        valreport_main(
            [
                "init",
                "--output-dir",
                str(out_dir),
                "--question-id",
                "q_assets_01",
                "--question",
                "Compute wildfire burned area using Sentinel-2 NBR.",
                "--refresh-seconds",
                "4",
            ]
        )
        == 0
    )
    index_path = out_dir / "index.html"
    assert index_path.is_file()
    # While running, index.html also carries live auto-refresh
    assert '<meta http-equiv="refresh" content="4">' in index_path.read_text(encoding="utf-8")

    # Populate diverse assets across top-level and nested subdirectories
    (out_dir / "wildfire_map.html").write_text("<html><body>Map</body></html>", encoding="utf-8")
    (out_dir / "analysis.py").write_text("def gee_main():\n    return 1\n", encoding="utf-8")
    (out_dir / "workflow.mmd").write_text("graph TD\nA --> B\n", encoding="utf-8")
    (out_dir / "sensitivity_report.md").write_text("# Sensitivity\n", encoding="utf-8")
    (out_dir / "step1_integrity.json").write_text(
        json.dumps({"component": "integrity", "status": "pass", "findings": []}),
        encoding="utf-8",
    )
    sub_sens = out_dir / "sensitivity"
    sub_sens.mkdir()
    (sub_sens / "sensitivity_results.json").write_text(
        json.dumps(
            {"output_variables": [{"name": "area"}], "input_variables": [], "sensitivity": {}}
        ),
        encoding="utf-8",
    )
    (sub_sens / "sensitivity_plot.png").write_bytes(b"\x89PNG\r\n\x1a\nfake")
    sub_data = out_dir / "exports"
    sub_data.mkdir()
    (sub_data / "burned_area.geojson").write_text('{"type": "FeatureCollection"}', encoding="utf-8")
    (sub_data / "summary.csv").write_text("year,area\n2025,42.1\n", encoding="utf-8")
    (sub_data / "custom.bin").write_bytes(b"rawbytes")

    # Hidden dotfiles and __pycache__ must be ignored
    (out_dir / ".hidden_secret").write_text("ignore", encoding="utf-8")
    pycache = out_dir / "__pycache__"
    pycache.mkdir()
    (pycache / "analysis.cpython-312.pyc").write_bytes(b"pyc")

    state_file = out_dir / "validation_state.json"
    assert valreport_main(["finalize", "--state", str(state_file)]) == 0

    idx_html = index_path.read_text(encoding="utf-8")
    assert 'http-equiv="refresh"' not in idx_html

    expected_hrefs = (
        "question_report.html",
        "validation_report.html",
        "wildfire_map.html",
        "validation_result.json",
        "validation_state.json",
        "step1_integrity.json",
        "sensitivity/sensitivity_results.json",
        "sensitivity/sensitivity_plot.png",
        "workflow.mmd",
        "sensitivity_report.md",
        "analysis.py",
        "exports/burned_area.geojson",
        "exports/summary.csv",
        "exports/custom.bin",
    )
    for rel in expected_hrefs:
        assert f'href="{rel}"' in idx_html, f"Missing indexed asset link: {rel}"

    # Self, hidden dotfiles, and bytecode must not appear in the catalog
    assert 'href="index.html"' not in idx_html
    assert ".hidden_secret" not in idx_html
    assert "analysis.cpython-312.pyc" not in idx_html

    # JSON sniffing descriptions & inline image preview rendered cleanly
    assert "Step Result (integrity)" in idx_html
    assert "Sensitivity Sweep Results" in idx_html
    assert 'class="inline-preview"' in idx_html

    # Standalone build-index works on a folder without validation_state.json
    plain_dir = tmp_path / "plain_assets"
    plain_dir.mkdir()
    (plain_dir / "notes.md").write_text("# Notes\n", encoding="utf-8")
    (plain_dir / "data.csv").write_text("a,b\n1,2\n", encoding="utf-8")
    assert (
        valreport_main(
            [
                "build-index",
                "--output-dir",
                str(plain_dir),
                "--title",
                "Standalone <script>Bundle</script>",
            ]
        )
        == 0
    )
    plain_idx = (plain_dir / "index.html").read_text(encoding="utf-8")
    assert 'href="notes.md"' in plain_idx
    assert 'href="data.csv"' in plain_idx
    assert "<script>Bundle</script>" not in plain_idx
    assert "&lt;script&gt;Bundle&lt;/script&gt;" in plain_idx

    # --no-index suppresses index.html generation on finalize
    no_idx_dir = tmp_path / "no_idx_run"
    assert (
        valreport_main(
            [
                "init",
                "--output-dir",
                str(no_idx_dir),
                "--question",
                "Quick NDVI check",
            ]
        )
        == 0
    )
    (no_idx_dir / "index.html").unlink()
    assert (
        valreport_main(
            [
                "finalize",
                "--state",
                str(no_idx_dir / "validation_state.json"),
                "--no-index",
            ]
        )
        == 0
    )
    assert not (no_idx_dir / "index.html").exists()


def test_top_level_question_folder_index_with_validation_out_subfolder(tmp_path: Path) -> None:
    """Validation under <question>/validation_out places index.html at <question>/index.html."""
    q_dir = tmp_path / "valencia_floods_2024"
    val_dir = q_dir / "validation_out"
    sens_dir = q_dir / "sensitivity_out"
    q_dir.mkdir(parents=True)
    sens_dir.mkdir(parents=True)

    # Create diverse top-level and nested assets (json, md, html, py, txt, log, png, other)
    (q_dir / "analysis.py").write_text(
        '"""Compute Sentinel-1 SAR flood extent for Valencia 2024."""\n\n'
        "def gee_main():\n    return 123.4\n",
        encoding="utf-8",
    )
    (q_dir / "question_record.json").write_text(
        json.dumps(
            {
                "question_id": "valencia-2024",
                "question": "How large was the flooded area in Valencia in Oct 2024?",
                "abstract_graph": "graph TD\nA[COPERNICUS/S1_GRD] --> B[Flood Area]",
                "python_code_result": (
                    "<RESULT><VARIABLE_NAME>flood_km2</VARIABLE_NAME>"
                    "<VALUE>123.4</VALUE><UNITS>km2</UNITS></RESULT>"
                ),
            }
        ),
        encoding="utf-8",
    )
    (q_dir / "custom_metrics.json").write_text(
        json.dumps({"peak_km2": 123.4, "sensor": "S1", "orbit": "DESC"}),
        encoding="utf-8",
    )
    (q_dir / "summary_notes.md").write_text(
        "# Valencia Floods 2024 Summary\n\nSAR backscatter change detection.\n",
        encoding="utf-8",
    )
    (q_dir / "valencia_map.html").write_text(
        "<html><head><title>Valencia Flood Extent Map</title></head><body>Map</body></html>",
        encoding="utf-8",
    )
    (q_dir / "answer.txt").write_text("Estimated flooded area is 123.4 km2.\n", encoding="utf-8")
    (q_dir / "execution.log").write_text("INFO completed SAR composite\n", encoding="utf-8")
    (q_dir / "RAW_MANIFEST").write_text("extensionless artifact\n", encoding="utf-8")
    (q_dir / "extra.xyz").write_bytes(b"custom binary payload")
    (sens_dir / "sensitivity_results.json").write_text(
        json.dumps(
            {
                "output_variables": [{"name": "flood_km2"}],
                "input_variables": [],
                "sensitivity": {},
            }
        ),
        encoding="utf-8",
    )
    (sens_dir / "sensitivity_plot.png").write_bytes(b"\x89PNG\r\n\x1a\nfake")
    (sens_dir / "sensitivity_report.md").write_text("# SAR Threshold Sweep\n", encoding="utf-8")

    # Init pointing --output-dir to validation_out WITHOUT specifying --index-root
    assert (
        valreport_main(
            [
                "init",
                "--output-dir",
                str(val_dir),
                "--record-file",
                str(q_dir / "question_record.json"),
            ]
        )
        == 0
    )

    top_index = q_dir / "index.html"
    assert top_index.is_file()
    assert not (val_dir / "index.html").exists()

    brief_file = val_dir / "question_brief.json"
    brief_file.write_text(
        json.dumps(
            {
                "title": "Valencia Flash Flood Extent (Oct 2024)",
                "executive_summary": "Sentinel-1 SAR mapped 123.4 km2 of inundated land.",
                "artifacts": [
                    {
                        "title": "valencia_map.html",
                        "href": "../valencia_map.html",
                        "description": "Interactive SAR flood layer.",
                        "is_map": True,
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    custom_qrep = val_dir / "valencia-floods-2024.html"
    assert (
        valreport_main(
            [
                "finalize",
                "--state",
                str(val_dir / "validation_state.json"),
                "--narrative-file",
                str(brief_file),
                "--question-report",
                str(custom_qrep),
            ]
        )
        == 0
    )

    assert top_index.is_file()
    assert not (val_dir / "index.html").exists()

    idx_html = top_index.read_text(encoding="utf-8")
    for expected in (
        "analysis.py",
        "question_record.json",
        "custom_metrics.json",
        "summary_notes.md",
        "valencia_map.html",
        "answer.txt",
        "execution.log",
        "RAW_MANIFEST",
        "extra.xyz",
        "sensitivity_out/sensitivity_results.json",
        "sensitivity_out/sensitivity_plot.png",
        "sensitivity_out/sensitivity_report.md",
        "validation_out/valencia-floods-2024.html",
        "validation_out/validation_report.html",
        "validation_out/validation_result.json",
        "validation_out/validation_state.json",
        "validation_out/question_brief.json",
    ):
        assert f'href="{expected}"' in idx_html, f"Top-level index missing {expected}"

    # Verify enriched sniffing + custom brief matching + featured custom question report
    assert "Compute Sentinel-1 SAR flood extent for Valencia 2024." in idx_html
    assert "Valencia Floods 2024 Summary" in idx_html
    assert "Interactive SAR flood layer." in idx_html
    assert "peak_km2" in idx_html
    assert "Question Scientific Report" in idx_html
    # ../valencia_map.html resolved inside q_dir, NOT treated as external
    assert "Linked Workspace Artifacts Outside Output Folder" not in idx_html

    # Verify reports inside validation_out link back up to ../index.html
    val_rep_html = (val_dir / "validation_report.html").read_text(encoding="utf-8")
    assert 'href="../index.html"' in val_rep_html
    assert 'href="../index.html"' in custom_qrep.read_text(encoding="utf-8")

    # Standalone build-index on top-level q_dir auto-discovers validation_out/validation_state.json
    (q_dir / "post_hoc_notes.txt").write_text("Added after finalize\n", encoding="utf-8")
    assert valreport_main(["build-index", "--output-dir", str(q_dir)]) == 0
    refreshed = top_index.read_text(encoding="utf-8")
    assert 'href="post_hoc_notes.txt"' in refreshed
    assert "Valencia Flash Flood Extent (Oct 2024)" in refreshed
    assert "Question Scientific Report" in refreshed
