"""Static code-risk scanning and FAC-01/FAC-02 factuality review helpers (Validation Step 6)."""

from __future__ import annotations

import ast
import json
import re
from collections.abc import Sequence
from typing import Any

from geostars_core.validation import (
    ComponentResult,
    Severity,
    ValidationFinding,
    ValidationStatus,
    parse_validation_mermaid,
)

_SEVERITY_MAP: dict[str, Severity] = {
    "info": Severity.INFO,
    "warning": Severity.WARNING,
    "warn": Severity.WARNING,
    "critical": Severity.CRITICAL,
    "error": Severity.CRITICAL,
}

_STATUS_MAP: dict[Severity, ValidationStatus] = {
    Severity.INFO: ValidationStatus.PASS,
    Severity.WARNING: ValidationStatus.WARN,
    Severity.CRITICAL: ValidationStatus.FAIL,
}

_FACTUALITY_PROMPT = """\
You are a senior Earth Observation engineer reviewing a GEE processing pipeline
and implementation for logical correctness and robustness.

**Question**
{question}

**Execution graph (Mermaid)**
```mermaid
{graph}
```

{code_section}
{replication_section}
{hints_section}
**Inspect the pipeline for the following two categories:**
1. **Code logical errors (`code_inspection` / FAC-01)** — wrong filter predicates,
   incorrect reduce operations or scale, off-by-one date bounds, wrong band selection,
   unit errors, mismatched spatial/temporal ranges, or mis-specified masks.
2. **Weak points (`weak_points` / FAC-02)** — hardcoded values that should be
   parameterised, missing empty-collection / null guards, fragile date parsing,
   assumptions about data availability, silent failures, or missing error handling.

Submit your findings to `evaluate_factuality` as a JSON list of objects:
```json
[
  {{
    "check_id": "FAC-01" | "FAC-02" | "FAC-03",
    "check": "code_inspection" | "weak_points" | "llm_inspection",
    "severity": "info" | "warning" | "critical",
    "message": "<concise explanation>"
  }}
]
```
Only flag genuine issues.
"""

_DATE_RE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")


def scan_code_static_hints(code: str) -> list[dict[str, str]]:
    """Run deterministic static checks on Python or JS GEE code to surface FAC-01/FAC-02 hints."""
    hints: list[dict[str, str]] = []
    if not code or not code.strip():
        return hints

    # Language-agnostic GEE risk patterns
    if "ImageCollection(" in code and "filterBounds(" not in code:
        hints.append(
            {
                "check": "code_inspection",
                "code": "FAC-01",
                "hint": (
                    "ee.ImageCollection is constructed without any visible filterBounds() call."
                ),
            }
        )
    if ".first()" in code and "size()" not in code and "if " not in code:
        hints.append(
            {
                "check": "weak_points",
                "code": "FAC-02",
                "hint": ".first() is called without an empty-collection or null check.",
            }
        )
    if ".getInfo()" in code and "try" not in code:
        hints.append(
            {
                "check": "weak_points",
                "code": "FAC-02",
                "hint": ".getInfo() is invoked without try/except error handling.",
            }
        )
    if "ee.Authenticate(" in code or "ee.Initialize(" in code:
        hints.append(
            {
                "check": "weak_points",
                "code": "FAC-02",
                "hint": "Script embeds ee.Authenticate()/ee.Initialize() directly instead of using "
                "managed credentials.",
            }
        )

    dates = sorted(set(_DATE_RE.findall(code)))
    if dates:
        hints.append(
            {
                "check": "weak_points",
                "code": "FAC-02",
                "hint": f"Hardcoded date literal(s) detected: {', '.join(dates[:6])}.",
            }
        )

    # Python AST checks when code is valid Python
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return hints

    for node in ast.walk(tree):
        if isinstance(node, ast.ExceptHandler) and node.type is None:
            hints.append(
                {
                    "check": "weak_points",
                    "code": "FAC-02",
                    "hint": (
                        f"Bare 'except:' handler at line {node.lineno} may swallow real errors."
                    ),
                }
            )
    return hints


def prepare_factuality_review(
    question: str,
    graph_raw: str,
    *,
    code: str | None = None,
    replication_metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Run static code risk scan and produce the FAC-01/FAC-02 factuality review rubric."""
    graph = parse_validation_mermaid(graph_raw)
    static_hints = scan_code_static_hints(code or "")

    code_section = ""
    if code and code.strip():
        lang = "python" if "def " in code or "import " in code else "javascript"
        code_section = f"**Pipeline code**\n```{lang}\n{code.strip()}\n```\n"

    replication_section = ""
    if replication_metadata:
        replication_section = (
            "**Replication metadata (from Step 5)**\n"
            + json.dumps(replication_metadata, indent=2)
            + "\n"
        )

    hints_section = ""
    if static_hints:
        lines = "\n".join(
            f"- [{h['code']} / {h['check']}] {h['hint']}" for h in static_hints
        )
        hints_section = f"**Deterministic static scan hints**\n{lines}\n"

    prompt = _FACTUALITY_PROMPT.format(
        question=question.strip(),
        graph=graph.raw,
        code_section=code_section,
        replication_section=replication_section,
        hints_section=hints_section,
    )
    return {
        "component": "factuality",
        "has_code": bool(code and code.strip()),
        "static_hints": static_hints,
        "instructions": prompt,
    }


def evaluate_factuality_findings(
    findings: Sequence[dict[str, Any]],
    *,
    summary: str = "",
) -> ComponentResult:
    """Validate structured FAC-01/FAC-02 findings and build a canonical ComponentResult."""
    validated: list[ValidationFinding] = []
    for item in findings:
        raw_sev = str(item.get("severity", "info")).strip().lower()
        severity = _SEVERITY_MAP.get(raw_sev, Severity.INFO)
        status = _STATUS_MAP[severity]
        check_name = str(item.get("check") or item.get("check_name") or "llm_inspection").strip()
        explicit_id = str(item.get("check_id") or "").strip()
        message = str(item.get("message", "")).strip()
        raw_details = item.get("details")
        details = raw_details if isinstance(raw_details, dict) else None
        validated.append(
            ValidationFinding(
                component="factuality",
                check_id=explicit_id,
                check_name=check_name or "llm_inspection",
                status=status,
                severity=severity,
                message=message or "No details provided.",
                details=details,
            )
        )

    if not validated:
        validated.append(
            ValidationFinding(
                component="factuality",
                check_id="FAC-03",
                check_name="llm_inspection",
                status=ValidationStatus.PASS,
                severity=Severity.INFO,
                message="No logical errors or weak points found.",
            )
        )

    metadata: dict[str, Any] = {}
    if summary.strip():
        metadata["summary"] = summary.strip()
    return ComponentResult.from_findings("factuality", validated, metadata=metadata)
