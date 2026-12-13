"""Unified container CLI entrypoint for the geostars-gee-analysis agentskills.io skill."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from geostars_core.core.logging import configure_stderr_logging
from geostars_core.pipelines import parse_result_xml
from geostars_gee_analysis import analysis_ops, catalogue, dag, executor, records, sensitivity
from geostars_gee_analysis.models import (
    ComputeIndexParams,
    DownloadParams,
    MaskByRasterParams,
    MultiPeriodParams,
    TemporalCompositeParams,
    ThresholdAreaParams,
    ZonalStatsParams,
)


def _read_text_source(file_arg: str) -> str:
    if file_arg == "-":
        return sys.stdin.read()
    return Path(file_arg).read_text(encoding="utf-8")


def _load_json_params(params_json: str | None, params_file: str | None) -> dict[str, Any]:
    if params_json is not None and params_file is not None:
        raise ValueError("Provide either --params-json or --params-file, not both.")
    if params_json is not None:
        loaded = json.loads(params_json)
    elif params_file is not None:
        loaded = json.loads(_read_text_source(params_file))
    else:
        raise ValueError("One of --params-json or --params-file is required.")
    if not isinstance(loaded, dict):
        raise ValueError("Parameters JSON must be an object.")
    return loaded


def _emit_json(payload: Any) -> None:
    print(json.dumps(payload, indent=2, default=str))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gee",
        description="Containerized Google Earth Engine analysis toolkit (geostars_core).",
    )
    parser.add_argument(
        "--log-level",
        default="WARNING",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging verbosity emitted to stderr.",
    )
    groups = parser.add_subparsers(dest="group", required=True)

    # --- catalogue ---------------------------------------------------------
    p_cat = groups.add_parser(
        "catalogue", help="GEE catalog discovery, STAC metadata, and availability."
    )
    cat_sub = p_cat.add_subparsers(dest="action", required=True)

    p_list = cat_sub.add_parser("list", help="List available GEE catalog datasets.")
    p_list.add_argument("--query", default=None, help="Case-insensitive substring filter.")
    p_list.add_argument("--limit", type=int, default=50, help="Max results (default: 50).")
    p_list.add_argument("--refresh", action="store_true", help="Bypass 1-hour catalog cache.")
    p_list.add_argument(
        "--resolve-stac-ids",
        action="store_true",
        help="Resolve STAC dataset_id for every entry when refreshing cache (slower).",
    )

    p_info = cat_sub.add_parser("info", help="Fetch GEE dataset documentation as Markdown.")
    p_info.add_argument("dataset_id", help="GEE dataset or catalog ID.")

    p_meta = cat_sub.add_parser("metadata", help="Fetch structured STAC metadata.")
    p_meta.add_argument("catalog_id", help="GEE catalog or dataset ID.")

    p_ext = cat_sub.add_parser(
        "extract-metadata", help="Parse pixel size, dates, and cadence from docs."
    )
    p_ext.add_argument("dataset_id", help="GEE dataset or catalog ID.")

    p_avail = cat_sub.add_parser("availability", help="Check live GEE imagery availability.")
    p_avail.add_argument("--dataset-id", required=True)
    p_avail.add_argument("--start-date", required=True)
    p_avail.add_argument("--end-date", required=True)
    p_avail.add_argument("--north", type=float, default=None)
    p_avail.add_argument("--south", type=float, default=None)
    p_avail.add_argument("--east", type=float, default=None)
    p_avail.add_argument("--west", type=float, default=None)
    p_avail.add_argument("--max-cloud-cover", type=float, default=None)

    # --- analyze -----------------------------------------------------------
    p_an = groups.add_parser("analyze", help="Parametric GEE raster analyses via DAG runner.")
    an_sub = p_an.add_subparsers(dest="action", required=True)
    for action_name, help_text in (
        ("download", "Download satellite GeoTIFFs with auto-tiling."),
        ("index", "Compute spectral index or custom band math stats."),
        ("zonal-stats", "Compute zonal statistics for bands or index."),
        ("composite", "Build and download a cloud-free temporal composite."),
        ("mask", "Apply an ancillary raster value-range mask and compute stats."),
        ("threshold-area", "Compute area of pixels meeting a threshold."),
        ("multi-period", "Compare metrics across two or more date ranges."),
    ):
        sub = an_sub.add_parser(action_name, help=help_text)
        sub.add_argument("--params-json", default=None, help="Inline JSON parameter object.")
        sub.add_argument(
            "--params-file", default=None, help="Path to JSON parameter file ('-' for stdin)."
        )
        if action_name in {"download", "composite"}:
            sub.add_argument(
                "--output-dir",
                type=Path,
                default=Path("downloads"),
                help="Output directory for GeoTIFF files (default: downloads).",
            )

    # --- exec --------------------------------------------------------------
    p_ex = groups.add_parser("exec", help="Check and execute custom gee_main() Python scripts.")
    ex_sub = p_ex.add_subparsers(dest="action", required=True)

    p_chk = ex_sub.add_parser("check", help="Static AST check of gee_main() contract.")
    p_chk.add_argument("--file", required=True, help="Script path or '-' for stdin.")

    p_run = ex_sub.add_parser("run", help="Execute gee_main() in GEE and parse <RESULT> XML.")
    p_run.add_argument("--file", required=True, help="Script path or '-' for stdin.")
    p_run.add_argument("--params-json", default=None, help="Optional JSON kwargs for gee_main().")
    p_run.add_argument("--save-map", type=Path, default=None, help="Optional HTML map output path.")
    p_run.add_argument(
        "--strict-results",
        action="store_true",
        help="Fail if output contains no valid <RESULT> XML blocks.",
    )

    p_parse = ex_sub.add_parser("parse-results", help="Parse <RESULT> XML blocks into JSON.")
    p_parse.add_argument("--file", required=True, help="XML output file path or '-' for stdin.")

    # --- dag ---------------------------------------------------------------
    p_dag = groups.add_parser("dag", help="Mermaid EO pipeline DAG validation.")
    dag_sub = p_dag.add_subparsers(dest="action", required=True)
    p_dag_val = dag_sub.add_parser("validate", help="Validate Mermaid DAG syntax and acyclicity.")
    p_dag_val.add_argument("--file", required=True, help="Mermaid file path or '-' for stdin.")
    p_dag_val.add_argument(
        "--check-abstract",
        action="store_true",
        help="Warn if node labels reference Python/GEE API syntax.",
    )
    p_dag_val.add_argument(
        "--check-datasets",
        action="store_true",
        help="Verify extracted dataset IDs against GEE STAC metadata.",
    )

    # --- sensitivity -------------------------------------------------------
    p_sens = groups.add_parser("sensitivity", help="Deterministic parameter sensitivity sweeps.")
    sens_sub = p_sens.add_subparsers(dest="action", required=True)

    p_samp = sens_sub.add_parser("sample", help="Compute max-min spaced sample points.")
    p_samp.add_argument(
        "--spec-file", required=True, help="Path to variables.json ('-' for stdin)."
    )
    p_samp.add_argument("--n-samples", type=int, default=3)

    p_srun = sens_sub.add_parser("run", help="Run GEE sensitivity sweep and generate chart/report.")
    p_srun.add_argument("--script", required=True, help="Path to gee_main() script.")
    p_srun.add_argument("--spec-file", required=True, help="Path to variables.json.")
    p_srun.add_argument("--output-dir", type=Path, default=Path("sensitivity_out"))
    p_srun.add_argument("--n-samples", type=int, default=3)
    p_srun.add_argument("--question", default="")

    # --- record ------------------------------------------------------------
    p_rec = groups.add_parser("record", help="Manage persistent QuestionRecord JSON artifacts.")
    rec_sub = p_rec.add_subparsers(dest="action", required=True)

    p_rinit = rec_sub.add_parser("init", help="Initialize a QuestionRecord JSON file.")
    p_rinit.add_argument("--file", type=Path, required=True)
    p_rinit.add_argument("--question", required=True)
    p_rinit.add_argument("--datasets-json", default=None)
    p_rinit.add_argument("--overwrite", action="store_true")

    p_rupd = rec_sub.add_parser("update", help="Update fields on an existing QuestionRecord.")
    p_rupd.add_argument("--file", type=Path, required=True)
    p_rupd.add_argument("--datasets-file", type=Path, default=None)
    p_rupd.add_argument("--abstract-graph-file", type=Path, default=None)
    p_rupd.add_argument("--abstract-graph-explanation", default=None)
    p_rupd.add_argument("--reasoning-steps-file", type=Path, default=None)
    p_rupd.add_argument("--python-file", type=Path, default=None)
    p_rupd.add_argument("--exec-result-file", type=Path, default=None)
    p_rupd.add_argument("--fix-history-file", type=Path, default=None)
    p_rupd.add_argument("--factuality-file", type=Path, default=None)
    p_rupd.add_argument("--sensitivity-file", type=Path, default=None)

    p_rshow = rec_sub.add_parser("show", help="Print a stored QuestionRecord JSON file.")
    p_rshow.add_argument("--file", type=Path, required=True)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    configure_stderr_logging(args.log_level)

    try:
        if args.group == "catalogue":
            if args.action == "list":
                _emit_json(
                    catalogue.list_datasets(
                        query=args.query,
                        limit=args.limit,
                        refresh=args.refresh,
                        resolve_stac_ids=args.resolve_stac_ids,
                    )
                )
            elif args.action == "info":
                _emit_json(catalogue.get_dataset_info(args.dataset_id))
            elif args.action == "metadata":
                _emit_json(catalogue.get_dataset_metadata(args.catalog_id))
            elif args.action == "extract-metadata":
                _emit_json(catalogue.extract_metadata(args.dataset_id))
            elif args.action == "availability":
                _emit_json(
                    catalogue.check_imagery_availability(
                        args.dataset_id,
                        args.start_date,
                        args.end_date,
                        north=args.north,
                        south=args.south,
                        east=args.east,
                        west=args.west,
                        max_cloud_cover=args.max_cloud_cover,
                    )
                )
            return 0

        if args.group == "analyze":
            raw_params = _load_json_params(args.params_json, args.params_file)
            if args.action == "download":
                _emit_json(
                    analysis_ops.download_satellite_image(
                        DownloadParams.model_validate(raw_params),
                        output_dir=args.output_dir,
                    )
                )
            elif args.action == "index":
                _emit_json(
                    analysis_ops.compute_index(ComputeIndexParams.model_validate(raw_params))
                )
            elif args.action == "zonal-stats":
                _emit_json(
                    analysis_ops.zonal_statistics(ZonalStatsParams.model_validate(raw_params))
                )
            elif args.action == "composite":
                _emit_json(
                    analysis_ops.temporal_composite(
                        TemporalCompositeParams.model_validate(raw_params),
                        output_dir=args.output_dir,
                    )
                )
            elif args.action == "mask":
                _emit_json(
                    analysis_ops.mask_by_raster(MaskByRasterParams.model_validate(raw_params))
                )
            elif args.action == "threshold-area":
                _emit_json(
                    analysis_ops.threshold_area(ThresholdAreaParams.model_validate(raw_params))
                )
            elif args.action == "multi-period":
                _emit_json(
                    analysis_ops.multi_period_analysis(
                        MultiPeriodParams.model_validate(raw_params)
                    )
                )
            return 0

        if args.group == "exec":
            if args.action == "check":
                res = executor.check_gee_script(_read_text_source(args.file))
                _emit_json(res.model_dump())
                return 0 if res.valid else 1
            if args.action == "run":
                kw = json.loads(args.params_json) if args.params_json else None
                exec_res = executor.execute_gee_python(
                    _read_text_source(args.file),
                    params=kw,
                    save_map_path=args.save_map,
                    strict_results=args.strict_results,
                )
                _emit_json(exec_res.model_dump())
                return 0 if exec_res.status == "ok" else 1
            if args.action == "parse-results":
                items = parse_result_xml(_read_text_source(args.file))
                _emit_json([item.model_dump() for item in items])
                return 0

        if args.group == "dag" and args.action == "validate":
            dag_res = dag.validate_dag(
                _read_text_source(args.file),
                check_abstract=args.check_abstract,
                check_datasets=args.check_datasets,
            )
            _emit_json(dag_res)
            return 0 if dag_res["valid"] else 1

        if args.group == "sensitivity":
            spec = sensitivity.SensitivitySpec.model_validate(
                json.loads(_read_text_source(args.spec_file))
            )
            if args.action == "sample":
                _emit_json(sensitivity.compute_variable_samples(spec, n_samples=args.n_samples))
                return 0
            if args.action == "run":
                code = Path(args.script).read_text(encoding="utf-8")
                summary = sensitivity.run_sensitivity_sweep(
                    code,
                    spec,
                    output_dir=args.output_dir,
                    n_samples=args.n_samples,
                    question=args.question,
                )
                _emit_json(summary)
                return 0

        if args.group == "record":
            if args.action == "init":
                ds = json.loads(args.datasets_json) if args.datasets_json else None
                rec = records.init_record(
                    args.file,
                    args.question,
                    datasets_plan=ds,
                    overwrite=args.overwrite,
                )
                _emit_json(rec.model_dump(mode="json"))
                return 0
            if args.action == "update":
                updates: dict[str, Any] = {}
                if args.datasets_file:
                    updates["datasets_plan"] = json.loads(
                        args.datasets_file.read_text(encoding="utf-8")
                    )
                if args.abstract_graph_file:
                    updates["abstract_graph"] = args.abstract_graph_file.read_text(encoding="utf-8")
                if args.abstract_graph_explanation is not None:
                    updates["abstract_graph_explanation"] = args.abstract_graph_explanation
                if args.reasoning_steps_file:
                    updates["reasoning_steps"] = args.reasoning_steps_file.read_text(
                        encoding="utf-8"
                    )
                if args.python_file:
                    updates["python_code"] = args.python_file.read_text(encoding="utf-8")
                if args.exec_result_file:
                    ex = json.loads(args.exec_result_file.read_text(encoding="utf-8"))
                    updates["python_code_status"] = (
                        "success" if ex.get("status") == "ok" else "error"
                    )
                    updates["python_code_result"] = ex.get("result_xml")
                    updates["parsed_results"] = ex.get("parsed_results", [])
                    updates["python_code_error"] = ex.get("error")
                if args.fix_history_file:
                    updates["python_code_fix_history"] = json.loads(
                        args.fix_history_file.read_text(encoding="utf-8")
                    )
                if args.factuality_file:
                    updates["factuality_issues"] = json.loads(
                        args.factuality_file.read_text(encoding="utf-8")
                    )
                if args.sensitivity_file:
                    updates["sensitivity_summary"] = json.loads(
                        args.sensitivity_file.read_text(encoding="utf-8")
                    )
                rec = records.update_record(args.file, updates)
                _emit_json(rec.model_dump(mode="json"))
                return 0
            if args.action == "show":
                rec = records.load_record(args.file)
                _emit_json(rec.model_dump(mode="json"))
                return 0

        parser.error("Unknown command.")
        return 2
    except Exception as exc:
        _emit_json({"status": "error", "error": str(exc)})
        return 1


if __name__ == "__main__":
    sys.exit(main())
