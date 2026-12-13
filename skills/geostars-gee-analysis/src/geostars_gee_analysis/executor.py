"""Static contract checker and deterministic executor for GEE Python scripts."""

from __future__ import annotations

import ast
import inspect
import traceback
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field

from geostars_core.core.errors import PipelineError
from geostars_core.pipelines import StructuredResultItem, parse_result_xml
from geostars_core.reporting import inject_html_help_overlay
from geostars_gee_analysis.auth import initialize_gee


class ScriptCheckResult(BaseModel):
    """Static AST validation outcome for a custom GEE Python script."""

    valid: bool
    has_gee_main: bool = False
    gee_main_params: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class ExecutionResult(BaseModel):
    """Structured JSON outcome of executing a GEE Python script's ``gee_main``."""

    status: Literal["ok", "error"]
    result_xml: str | None = None
    parsed_results: list[StructuredResultItem] = Field(default_factory=list)
    map_html_path: str | None = None
    warnings: list[str] = Field(default_factory=list)
    error: str | None = None
    traceback: str | None = None


def check_gee_script(code: str) -> ScriptCheckResult:
    """Statically verify a GEE script adheres to the ``gee_main()`` contract."""
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return ScriptCheckResult(
            valid=False,
            errors=[f"SyntaxError at line {exc.lineno}: {exc.msg}"],
        )

    errors: list[str] = []
    warnings: list[str] = []
    has_gee_main = False
    gee_main_params: list[str] = []

    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == "gee_main":
            has_gee_main = True
            gee_main_params = [arg.arg for arg in node.args.args + node.args.kwonlyargs]
        elif (
            isinstance(node, ast.Expr)
            and isinstance(node.value, ast.Call)
            and isinstance(node.value.func, ast.Name)
            and node.value.func.id == "gee_main"
        ):
            warnings.append(
                "Top-level call to gee_main() detected; do not call gee_main() at module level."
            )

    if not has_gee_main:
        errors.append("Script must define a top-level function named 'gee_main'.")

    for ast_node in ast.walk(tree):
        if (
            isinstance(ast_node, ast.Call)
            and isinstance(ast_node.func, ast.Attribute)
            and isinstance(ast_node.func.value, ast.Name)
            and ast_node.func.value.id == "ee"
            and ast_node.func.attr in {"Authenticate", "Initialize"}
        ):
            errors.append(
                f"Forbidden call 'ee.{ast_node.func.attr}()' at line {ast_node.lineno}: "
                "the runtime initializes Earth Engine automatically."
            )
        if isinstance(ast_node, ast.ExceptHandler):
            if ast_node.type is None:
                warnings.append(
                    f"Bare 'except:' at line {ast_node.lineno}; avoid swallowing exceptions."
                )
            elif isinstance(ast_node.type, ast.Name) and ast_node.type.id == "Exception":
                warnings.append(
                    f"Broad 'except Exception' at line {ast_node.lineno}; avoid hiding GEE errors."
                )

    return ScriptCheckResult(
        valid=not errors,
        has_gee_main=has_gee_main,
        gee_main_params=gee_main_params,
        errors=errors,
        warnings=warnings,
    )


def execute_gee_python(
    code: str,
    *,
    params: Mapping[str, Any] | None = None,
    save_map_path: Path | None = None,
    strict_results: bool = False,
    init_gee: bool = True,
) -> ExecutionResult:
    """Validate and execute ``gee_main()`` inside a GEE script and parse ``<RESULT>`` XML."""
    check = check_gee_script(code)
    if not check.valid:
        return ExecutionResult(
            status="error",
            warnings=check.warnings,
            error="Script failed contract check: " + "; ".join(check.errors),
        )

    warnings = list(check.warnings)
    try:
        if init_gee:
            initialize_gee()

        namespace: dict[str, Any] = {"__name__": "__gee_script__"}
        exec(compile(code, "<gee_script>", "exec"), namespace)
        gee_main = namespace.get("gee_main")
        if not callable(gee_main):
            raise ValueError("Script did not define a callable 'gee_main' function.")

        if params:
            sig = inspect.signature(gee_main)
            accepts_kwargs = any(
                p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values()
            )
            if not accepts_kwargs:
                unknown = sorted(set(params) - set(sig.parameters))
                if unknown:
                    raise TypeError(
                        f"gee_main() does not accept parameter(s): {', '.join(unknown)}."
                    )
            raw_return = gee_main(**dict(params))
        else:
            raw_return = gee_main()

        map_obj: Any = None
        if isinstance(raw_return, tuple) and len(raw_return) == 2:
            result_str, map_obj = raw_return
        elif isinstance(raw_return, str):
            result_str = raw_return
            warnings.append("gee_main() returned a string without a geemap.Map object.")
        else:
            raise ValueError(
                "gee_main() must return a (result_xml_str, geemap.Map) tuple, "
                f"got {type(raw_return).__name__}."
            )

        if not isinstance(result_str, str):
            result_str = str(result_str)

        parsed_results: list[StructuredResultItem] = []
        try:
            parsed_results = parse_result_xml(result_str)
        except PipelineError as exc:
            if strict_results:
                raise
            warnings.append(f"Could not parse <RESULT> XML cleanly: {exc}")

        if strict_results and not parsed_results:
            raise ValueError("gee_main() output contained no valid <RESULT> XML blocks.")

        saved_map_path: str | None = None
        if save_map_path is not None:
            if map_obj is None:
                warnings.append("--save-map requested but gee_main() returned no map object.")
            elif hasattr(map_obj, "to_html"):
                save_map_path.parent.mkdir(parents=True, exist_ok=True)
                map_obj.to_html(str(save_map_path))
                if save_map_path.is_file():
                    res_bits = ", ".join(
                        f"{it.variable_name}={it.value} {it.units}".strip()
                        for it in parsed_results[:4]
                    )
                    map_expl = (
                        "Interactive Earth Observation map exported from Google Earth Engine "
                        "via geemap. Pan and zoom to inspect spatial extent, and use the layer "
                        "control in the top-right corner to toggle satellite imagery and masks."
                        + (f" Reported <RESULT> outputs: {res_bits}." if res_bits else "")
                    )
                    raw_map = save_map_path.read_text(encoding="utf-8", errors="ignore")
                    save_map_path.write_text(
                        inject_html_help_overlay(raw_map, explanation=map_expl),
                        encoding="utf-8",
                    )
                saved_map_path = str(save_map_path)
            else:
                warnings.append(
                    f"Returned map object ({type(map_obj).__name__}) does not support .to_html()."
                )

        return ExecutionResult(
            status="ok",
            result_xml=result_str,
            parsed_results=parsed_results,
            map_html_path=saved_map_path,
            warnings=warnings,
        )
    except Exception as exc:
        return ExecutionResult(
            status="error",
            warnings=warnings,
            error=str(exc),
            traceback=traceback.format_exc(),
        )
