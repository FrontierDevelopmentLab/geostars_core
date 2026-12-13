"""Deterministic parameter sensitivity sampling, AST/kwarg sweeps, and plotting."""

from __future__ import annotations

import ast
import itertools
import json
import math
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator

from geostars_core.reporting import render_md_help_link
from geostars_gee_analysis.executor import check_gee_script, execute_gee_python


class SensibleVariableSpec(BaseModel):
    """Specification of a single continuous numeric input variable to perturb."""

    name: str = Field(..., min_length=1)
    value: float
    type: Literal["int", "float"] = "float"
    value_range: tuple[float, float]
    explanation: str = ""
    estimated_impact: Literal["LOW", "MEDIUM", "HIGH"] = "MEDIUM"
    estimated_impact_justification: str = ""

    @model_validator(mode="after")
    def _check_range(self) -> SensibleVariableSpec:
        vmin, vmax = self.value_range
        if vmin > vmax:
            raise ValueError(
                f"Variable '{self.name}' value_range minimum ({vmin}) exceeds maximum ({vmax})."
            )
        if not (vmin <= self.value <= vmax):
            raise ValueError(
                f"Variable '{self.name}' baseline value ({self.value}) "
                f"must lie within [{vmin}, {vmax}]."
            )
        return self


class SensitivitySpec(BaseModel):
    """Agent-prepared specification for a deterministic sensitivity sweep."""

    variables: list[SensibleVariableSpec] = Field(..., min_length=1)
    output_meanings: dict[str, str] = Field(default_factory=dict)


def distribute_points(a: float, b: float, x: float, n: int) -> list[float]:
    """Distribute ``n`` sample points in ``[a, b]`` around baseline ``x`` maximizing min gap."""
    if n <= 0:
        return []
    if a > b or not (a <= x <= b):
        raise ValueError(f"Baseline x={x} must lie within [{a}, {b}].")
    total_length = b - a
    if total_length == 0:
        return []

    left_ratio = (x - a) / total_length
    n_left = round(left_ratio * n)
    n_right = n - n_left

    left_points = (
        [a + (i + 1) * (x - a) / (n_left + 1) for i in range(n_left)] if n_left > 0 else []
    )
    right_points = (
        [x + (i + 1) * (b - x) / (n_right + 1) for i in range(n_right)] if n_right > 0 else []
    )
    return sorted(left_points + right_points)


def compute_variable_samples(
    spec: SensitivitySpec, *, n_samples: int = 3
) -> list[dict[str, Any]]:
    """Compute sample points for every variable declared in ``spec``."""
    output: list[dict[str, Any]] = []
    for var in spec.variables:
        vmin, vmax = var.value_range
        raw_vals = distribute_points(vmin, vmax, var.value, n_samples)
        typed_vals: list[int | float]
        if var.type == "int":
            baseline_int = round(var.value)
            typed_vals = sorted({round(v) for v in raw_vals if round(v) != baseline_int})
        else:
            typed_vals = [round(v, 6) for v in raw_vals if not math.isclose(v, var.value)]
        output.append(
            {
                **var.model_dump(),
                "sample_values": typed_vals,
            }
        )
    return output


class _NumericAssignmentRewriter(ast.NodeTransformer):
    """Safely rewrite numeric literal assignments to ``target_name`` in Python AST."""

    def __init__(self, target_name: str, new_value: int | float) -> None:
        self._target_name = target_name
        self._new_value = new_value
        self.replacements = 0

    def _new_value_node(self) -> ast.expr:
        if self._new_value < 0:
            return ast.UnaryOp(op=ast.USub(), operand=ast.Constant(value=abs(self._new_value)))
        return ast.Constant(value=self._new_value)

    @staticmethod
    def _is_numeric_literal(node: ast.expr | None) -> bool:
        if node is None:
            return False
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return not isinstance(node.value, bool)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            return isinstance(node.operand, ast.Constant) and isinstance(
                node.operand.value, (int, float)
            )
        return False

    def visit_Assign(self, node: ast.Assign) -> ast.AST:
        if (
            len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id == self._target_name
            and self._is_numeric_literal(node.value)
        ):
            node.value = self._new_value_node()
            self.replacements += 1
        return self.generic_visit(node)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> ast.AST:
        if (
            isinstance(node.target, ast.Name)
            and node.target.id == self._target_name
            and self._is_numeric_literal(node.value)
        ):
            node.value = self._new_value_node()
            self.replacements += 1
        return self.generic_visit(node)


def rewrite_numeric_assignment(
    code: str, var_name: str, new_value: int | float
) -> tuple[str, int]:
    """Deterministically substitute numeric literal assignments to ``var_name`` via AST."""
    tree = ast.parse(code)
    rewriter = _NumericAssignmentRewriter(var_name, new_value)
    updated = rewriter.visit(tree)
    ast.fix_missing_locations(updated)
    return ast.unparse(updated), rewriter.replacements


def run_sensitivity_sweep(
    code: str,
    spec: SensitivitySpec,
    *,
    output_dir: Path,
    n_samples: int = 3,
    question: str = "",
    init_gee: bool = True,
) -> dict[str, Any]:
    """Execute baseline + perturbed runs deterministically and emit JSON, PNG plot, and Markdown."""
    output_dir.mkdir(parents=True, exist_ok=True)
    check = check_gee_script(code)
    if not check.valid:
        raise ValueError("Invalid GEE script: " + "; ".join(check.errors))

    baseline_exec = execute_gee_python(code, strict_results=True, init_gee=init_gee)
    if baseline_exec.status != "ok":
        raise RuntimeError(f"Baseline execution failed: {baseline_exec.error}")

    baseline_by_name = {item.variable_name: item for item in baseline_exec.parsed_results}
    output_units = {item.variable_name: item.units for item in baseline_exec.parsed_results}
    output_vars = list(baseline_by_name.keys())
    sampled_specs = compute_variable_samples(spec, n_samples=n_samples)

    raw_sweeps: dict[str, list[dict[str, Any]]] = {}
    errors: list[dict[str, Any]] = []

    for var_info in sampled_specs:
        var_name = str(var_info["name"])
        baseline_val: int | float = (
            round(var_info["value"]) if var_info["type"] == "int" else float(var_info["value"])
        )
        raw_sweeps[var_name] = [
            {
                "value": baseline_val,
                "is_baseline": True,
                "outputs": {k: v.value for k, v in baseline_by_name.items()},
            }
        ]
        use_kwargs = var_name in check.gee_main_params

        for sample_val in var_info["sample_values"]:
            if use_kwargs:
                run_res = execute_gee_python(
                    code,
                    params={var_name: sample_val},
                    strict_results=True,
                    init_gee=init_gee,
                )
            else:
                modified_code, count = rewrite_numeric_assignment(code, var_name, sample_val)
                if count == 0:
                    errors.append(
                        {
                            "variable": var_name,
                            "value": sample_val,
                            "error": (
                                f"Variable '{var_name}' is neither a gee_main() parameter "
                                "nor a numeric literal assignment in the script."
                            ),
                        }
                    )
                    continue
                run_res = execute_gee_python(modified_code, strict_results=True, init_gee=init_gee)

            if run_res.status != "ok":
                errors.append(
                    {
                        "variable": var_name,
                        "value": sample_val,
                        "error": run_res.error,
                    }
                )
                continue

            raw_sweeps[var_name].append(
                {
                    "value": sample_val,
                    "is_baseline": False,
                    "outputs": {item.variable_name: item.value for item in run_res.parsed_results},
                }
            )

    matrix: dict[str, dict[str, dict[str, Any]]] = {}
    for out_var in output_vars:
        matrix[out_var] = {}
        for var_info in sampled_specs:
            in_var = str(var_info["name"])
            baseline_in = (
                round(var_info["value"]) if var_info["type"] == "int" else float(var_info["value"])
            )
            samples_list = [
                {
                    "input": entry["value"],
                    "output": entry["outputs"].get(out_var),
                    "is_baseline": entry["is_baseline"],
                }
                for entry in raw_sweeps[in_var]
                if out_var in entry["outputs"]
            ]
            samples_list.sort(key=lambda s: float(s["input"]))
            matrix[out_var][in_var] = {
                "baseline": {
                    "input": baseline_in,
                    "output": baseline_by_name[out_var].value,
                },
                "samples": samples_list,
            }

    plot_path = output_dir / "sensitivity_plot.png"
    _render_sensitivity_plot(matrix, output_units, plot_path)

    report_md = _render_markdown_summary(
        question=question,
        sampled_specs=sampled_specs,
        output_vars=output_vars,
        output_units=output_units,
        output_meanings=spec.output_meanings,
        plot_filename=plot_path.name,
        errors=errors,
    )
    report_path = output_dir / "sensitivity_report.md"
    report_path.write_text(report_md, encoding="utf-8")

    summary: dict[str, Any] = {
        "question": question,
        "output_variables": [
            {
                "name": ov,
                "units": output_units.get(ov, ""),
                "meaning": spec.output_meanings.get(ov, ""),
                "baseline_value": baseline_by_name[ov].value,
            }
            for ov in output_vars
        ],
        "input_variables": sampled_specs,
        "sensitivity": matrix,
        "errors": errors,
        "artifacts": {
            "results_json": str((output_dir / "sensitivity_results.json").resolve()),
            "plot_png": str(plot_path.resolve()),
            "report_md": str(report_path.resolve()),
        },
    }
    (output_dir / "sensitivity_results.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    return summary


def _render_sensitivity_plot(
    matrix: dict[str, dict[str, dict[str, Any]]],
    output_units: dict[str, str],
    plot_path: Path,
) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    output_vars = list(matrix.keys())
    if not output_vars:
        return
    input_vars = list(matrix[output_vars[0]].keys())
    if not input_vars:
        return

    rows, cols = len(output_vars), len(input_vars)
    fig, axes = plt.subplots(rows, cols, figsize=(cols * 4.2, rows * 3.2), squeeze=False)

    for (r_idx, out_var), (c_idx, in_var) in itertools.product(
        enumerate(output_vars), enumerate(input_vars)
    ):
        ax = axes[r_idx][c_idx]
        entry = matrix[out_var][in_var]
        numeric_samples = [
            s for s in entry["samples"] if isinstance(s["output"], (int, float))
        ]
        xs = [float(s["input"]) for s in numeric_samples]
        ys = [float(s["output"]) for s in numeric_samples]

        if xs:
            ax.plot(xs, ys, marker="o", linewidth=1.8)
            base_in = entry["baseline"]["input"]
            base_out = entry["baseline"]["output"]
            if isinstance(base_out, (int, float)):
                ax.scatter([float(base_in)], [float(base_out)], color="red", zorder=5, label="base")

        if c_idx == 0:
            unit = output_units.get(out_var, "")
            unit_suffix = f" ({unit})" if unit else ""
            ax.set_ylabel(f"{out_var}{unit_suffix}")
        ax.set_xlabel(in_var)
        ax.grid(True, linestyle="--", alpha=0.5)

        all_y = [
            float(s["output"])
            for v_dict in matrix[out_var].values()
            for s in v_dict["samples"]
            if isinstance(s["output"], (int, float))
        ]
        if all_y:
            ymin, ymax = min(all_y), max(all_y)
            span = ymax - ymin
            pad = span * 0.08 if span > 0 else (abs(ymin) * 0.1 or 1.0)
            ax.set_ylim(ymin - pad, ymax + pad)

    fig.tight_layout()
    fig.savefig(plot_path, format="png", dpi=150)
    plt.close(fig)


def _render_markdown_summary(
    *,
    question: str,
    sampled_specs: list[dict[str, Any]],
    output_vars: list[str],
    output_units: dict[str, str],
    output_meanings: dict[str, str],
    plot_filename: str,
    errors: list[dict[str, Any]],
) -> str:
    h_report = render_md_help_link(
        "Deterministic one-at-a-time parameter sweep quantifying how sensitive the GEE "
        "script's <RESULT> outputs are to tunable thresholds, dates, or spatial parameters.",
        title="Sensitivity Analysis Report",
    )
    lines: list[str] = [f"# Sensitivity Analysis Report {h_report}", ""]
    if question:
        h_q = render_md_help_link(
            "Earth Observation question evaluated by the baseline and perturbed GEE runs.",
            title="Question",
        )
        lines.extend([f"## Question {h_q}", "", question, ""])

    h_out = render_md_help_link(
        "Target <RESULT> XML metrics tracked across every perturbed parameter execution.",
        title="Output Variables",
    )
    lines.extend([f"## Output Variables {h_out}", ""])
    for ov in output_vars:
        unit = output_units.get(ov, "")
        meaning = output_meanings.get(ov, "")
        unit_str = f" ({unit})" if unit else ""
        meaning_str = f": {meaning}" if meaning else ""
        ov_tip = render_md_help_link(
            meaning or f"Tracked <RESULT> output variable '{ov}'{unit_str}.",
            title=ov,
        )
        lines.append(f"- **{ov}**{unit_str}{meaning_str} {ov_tip}")

    h_in = render_md_help_link(
        "Continuous or integer input parameters varied across their plausible domain ranges "
        "around the baseline setting.",
        title="Perturbed Input Variables",
    )
    lines.extend(["", f"## Perturbed Input Variables {h_in}", ""])
    for var in sampled_specs:
        vname = str(var["name"])
        h_var = render_md_help_link(
            str(var.get("explanation") or f"Tunable GEE script input parameter '{vname}'."),
            title=vname,
        )
        h_base = render_md_help_link(
            "Default parameter value used in the primary baseline GEE execution.",
            title="Baseline",
        )
        h_range = render_md_help_link(
            "Minimum and maximum plausible bounds [min, max] explored during the sweep.",
            title="Range",
        )
        h_samp = render_md_help_link(
            "Deterministically spaced test values around the baseline executed in GEE.",
            title="Sampled values",
        )
        h_imp = render_md_help_link(
            "Prior expected sensitivity tier (LOW, MEDIUM, or HIGH) for this parameter.",
            title="Estimated impact",
        )
        lines.extend(
            [
                f"### `{vname}` {h_var}",
                f"- **Baseline** {h_base}: `{var['value']}` ({var['type']})",
                f"- **Range** {h_range}: `{var['value_range']}`",
                f"- **Sampled values** {h_samp}: `{var['sample_values']}`",
                f"- **Estimated impact** {h_imp}: `{var['estimated_impact']}`",
            ]
        )
        if var.get("explanation"):
            lines.append(f"- **Meaning**: {var['explanation']}")
        if var.get("estimated_impact_justification"):
            lines.append(f"- **Justification**: {var['estimated_impact_justification']}")
        lines.append("")

    h_chart = render_md_help_link(
        "Multi-panel grid plotting each output metric (rows) vs. each perturbed input "
        "variable (columns), with red dots marking unperturbed baseline outputs.",
        title="Sensitivity Chart",
    )
    lines.extend(
        [
            f"## Sensitivity Chart {h_chart}",
            "",
            f"![Sensitivity Plot]({plot_filename})",
            "",
        ]
    )
    if errors:
        h_err = render_md_help_link(
            "Parameter sample values that raised runtime errors or failed GEE execution.",
            title="Sample Execution Errors",
        )
        lines.extend([f"## Sample Execution Errors {h_err}", ""])
        for err in errors:
            lines.append(
                f"- `{err['variable']}={err['value']}`: {err['error']}"
            )
        lines.append("")

    return "\n".join(lines)
