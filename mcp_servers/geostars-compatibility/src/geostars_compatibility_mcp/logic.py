"""Semantic scientific compatibility review helpers (Validation Step 3)."""

from __future__ import annotations

import json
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

COMPATIBILITY_CRITERIA: tuple[dict[str, str], ...] = (
    {
        "check_id": "CMP-01",
        "check": "dataset_appropriateness",
        "criterion": "Are the chosen Earth Observation datasets scientifically appropriate "
        "(sensor, spatial resolution, spectral bands, temporal coverage) for the question?",
    },
    {
        "check_id": "CMP-02",
        "check": "operation_ordering",
        "criterion": "Are the processing operations in the graph logically ordered "
        "(e.g., filtering/cloud-masking/scaling before compositing and zonal reduction)?",
    },
    {
        "check_id": "CMP-03",
        "check": "missing_steps",
        "criterion": "Are required EO preprocessing steps missing (e.g., cloud masking, "
        "radiometric scaling, AOI clipping, projection/CRS alignment, unit conversion)?",
    },
    {
        "check_id": "CMP-04",
        "check": "domain_concerns",
        "criterion": "Are there domain-specific concerns (wrong spectral bands, resolution "
        "mismatch between fused datasets, temporal mismatch, or inappropriate reducer)?",
    },
)

_REVIEW_PROMPT = """\
You are a senior Earth Observation scientist reviewing a GEE processing pipeline
for scientific coherence.

**Question**
{question}

**Execution graph (Mermaid)**
```mermaid
{graph}
```

{metadata_section}
{hints_section}
**Evaluate the pipeline against these four criteria:**
1. **`CMP-01` (`dataset_appropriateness`)**: Are the datasets scientifically appropriate?
2. **`CMP-02` (`operation_ordering`)**: Are the operations in the graph logically ordered?
3. **`CMP-03` (`missing_steps`)**: Are there missing steps required for a valid answer?
4. **`CMP-04` (`domain_concerns`)**: Are there domain-specific concerns (wrong bands,
   resolution mismatch, temporal mismatch, inappropriate reducer)?

Submit your findings to `evaluate_compatibility` as a JSON list of objects:
```json
[
  {{
    "check_id": "CMP-01" | "CMP-02" | "CMP-03" | "CMP-04" | "CMP-05",
    "check": "<short_name>",
    "severity": "info" | "warning" | "critical",
    "message": "<concise explanation>"
  }}
]
```
Only flag genuine scientific issues.
"""


_PROSE_REVIEW_PROMPT = """\
You are a senior Earth Observation scientist reviewing a non-code conceptual / methodological
EO answer for scientific coherence.

**Question**
{question}

**Candidate EO Answer / Methodology**
{response_text}

{metadata_section}
{hints_section}
**Evaluate the EO methodology against these four criteria:**
1. **`CMP-01` (`dataset_appropriateness`)**: Are the recommended/cited EO sensors and datasets
   scientifically appropriate for the phenomenon, scale, cloud/weather regime, and timeframe?
2. **`CMP-02` (`operation_ordering`)**: Is the described methodological workflow logically ordered?
3. **`CMP-03` (`missing_steps`)**: Are critical EO preprocessing steps omitted (e.g., cloud/shadow
   masking, radiometric/atmospheric correction, terrain/speckle filtering, equal-area projection)?
4. **`CMP-04` (`domain_concerns`)**: Are there sensor/physical concerns (optical vs. SAR under
   heavy clouds, spectral band/resolution mismatch, temporal mismatch, or inappropriate reducer)?

Submit your findings to `evaluate_compatibility` as a JSON list of objects:
```json
[
  {{
    "check_id": "CMP-01" | "CMP-02" | "CMP-03" | "CMP-04" | "CMP-05",
    "check": "<short_name>",
    "severity": "info" | "warning" | "critical",
    "message": "<concise explanation>"
  }}
]
```
Only flag genuine scientific issues.
"""


def prepare_compatibility_review(
    question: str,
    graph_raw: str = "",
    *,
    sanity_metadata: dict[str, Any] | None = None,
    response_text: str | None = None,
) -> dict[str, Any]:
    """Build deterministic pre-check hints and the scientific review rubric (DAG or prose)."""
    has_graph = bool(graph_raw and graph_raw.strip())
    graph = parse_validation_mermaid(graph_raw) if has_graph else None
    precheck_hints = (
        _collect_precheck_hints(graph)
        if graph is not None
        else _collect_prose_precheck_hints(question, response_text or "")
    )

    meta_section = ""
    if sanity_metadata and sanity_metadata.get("extractions"):
        meta_section = (
            "**Extracted dataset metadata (from Step 2 sanity)**\n"
            + json.dumps(sanity_metadata["extractions"], indent=2)
            + "\n"
        )

    hints_section = ""
    if precheck_hints:
        hints_lines = "\n".join(f"- {hint}" for hint in precheck_hints)
        hints_section = f"**Deterministic structural hints to verify**\n{hints_lines}\n"

    if graph is not None:
        prompt = _REVIEW_PROMPT.format(
            question=question.strip(),
            graph=graph.raw,
            metadata_section=meta_section,
            hints_section=hints_section,
        )
        graph_summary: dict[str, Any] = {
            "nodes": [n.model_dump() for n in graph.nodes],
            "edges": [e.model_dump() for e in graph.edges],
            "dataset_nodes": [n.id for n in graph.dataset_nodes()],
            "referenced_datasets": graph.referenced_datasets(),
        }
    else:
        prompt = _PROSE_REVIEW_PROMPT.format(
            question=question.strip(),
            response_text=(response_text or "(no prose answer provided)").strip()[:4000],
            metadata_section=meta_section,
            hints_section=hints_section,
        )
        graph_summary = {
            "nodes": [],
            "edges": [],
            "dataset_nodes": [],
            "referenced_datasets": [],
            "prose_only_mode": True,
        }

    return {
        "component": "compatibility",
        "criteria": list(COMPATIBILITY_CRITERIA),
        "graph_summary": graph_summary,
        "precheck_hints": precheck_hints,
        "instructions": prompt,
    }


def evaluate_compatibility_findings(
    findings: Sequence[dict[str, Any]],
    *,
    summary: str = "",
) -> ComponentResult:
    """Validate and aggregate host-agent scientific coherence findings into a ComponentResult."""
    validated: list[ValidationFinding] = []
    for item in findings:
        raw_sev = str(item.get("severity", "info")).strip().lower()
        severity = _SEVERITY_MAP.get(raw_sev, Severity.INFO)
        status = _STATUS_MAP[severity]
        check_name = str(item.get("check") or item.get("check_name") or "llm_assessment").strip()
        explicit_id = str(item.get("check_id") or "").strip()
        message = str(item.get("message", "")).strip()
        raw_details = item.get("details")
        details = raw_details if isinstance(raw_details, dict) else None
        validated.append(
            ValidationFinding(
                component="compatibility",
                check_id=explicit_id,
                check_name=check_name or "llm_assessment",
                status=status,
                severity=severity,
                message=message or "No details provided.",
                details=details,
            )
        )

    if not validated:
        validated.append(
            ValidationFinding(
                component="compatibility",
                check_id="CMP-05",
                check_name="llm_assessment",
                status=ValidationStatus.PASS,
                severity=Severity.INFO,
                message="No scientific compatibility issues found.",
            )
        )

    metadata: dict[str, Any] = {}
    if summary.strip():
        metadata["summary"] = summary.strip()
    return ComponentResult.from_findings("compatibility", validated, metadata=metadata)


def _collect_precheck_hints(graph: Any) -> list[str]:
    hints: list[str] = []
    if not graph.dataset_nodes():
        hints.append("No dataset source node was detected in the Mermaid graph.")

    labels_lower = " ".join(n.label.lower() for n in graph.nodes)
    optical_sensors = ("sentinel-2", "s2_", "landsat", "modis", "copernicus/s2")
    if any(sensor in labels_lower for sensor in optical_sensors) and "cloud" not in labels_lower:
        hints.append(
            "Optical imagery dataset detected without an explicit cloud-masking node in the graph."
        )

    node_map = {n.id: n for n in graph.nodes}
    for edge in graph.edges:
        src = node_map.get(edge.source)
        tgt = node_map.get(edge.target)
        if src is None or tgt is None:
            continue
        src_l = src.label.lower()
        tgt_l = tgt.label.lower()
        if any(k in src_l for k in ("reduce", "zonal", "mean", "sum", "area")) and any(
            k in tgt_l for k in ("cloud", "mask", "filter")
        ):
            hints.append(
                f"Suspicious ordering: aggregation node '{src.id}' ({src.label}) precedes "
                f"filtering/masking node '{tgt.id}' ({tgt.label})."
            )
    return hints


def _collect_prose_precheck_hints(question: str, response_text: str) -> list[str]:
    hints: list[str] = []
    combined = f"{question}\n{response_text}".lower()
    resp_l = response_text.lower()
    optical_sensors = ("sentinel-2", "sentinel 2", "landsat", "modis")
    if any(s in resp_l for s in optical_sensors) and "cloud" not in resp_l:
        hints.append(
            "Optical sensor discussed without mentioning cloud or shadow masking."
        )
    if any(k in combined for k in ("flood", "storm", "cyclone", "monsoon", "tropical")) and (
        any(s in resp_l for s in optical_sensors)
        and not any(r in resp_l for r in ("sar", "sentinel-1", "sentinel 1", "radar"))
    ):
        hints.append(
            "Cloud-prone flood/storm/tropical context relies solely on optical imagery without "
            "discussing SAR/radar alternatives."
        )
    return hints
