"""Structural Mermaid DAG integrity checks (Validation Step 1)."""

from __future__ import annotations

import re
from collections import defaultdict
from typing import Any

from geostars_core.validation import (
    ComponentResult,
    Severity,
    ValidationFinding,
    ValidationMermaidGraph,
    ValidationStatus,
    parse_validation_mermaid,
)

_TYPE_HINTS: dict[str, str] = {
    "dataset": "image_collection",
    "filter": "image_collection",
    "reduce": "scalar",
    "mean": "scalar",
    "sum": "scalar",
    "count": "scalar",
    "index": "image",
    "ndvi": "image",
    "clip": "image",
    "export": "result",
}

_CODE_API_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bee\.[A-Za-z_]\w*"),
    re.compile(r"\b(?:reduceRegion|filterBounds|filterDate|normalizedDifference|getInfo)\b"),
    re.compile(r"\bdef\s+gee_main\b"),
)

_FIX_PROMPT_TEMPLATE = """\
You are an expert at Mermaid DAG syntax for Earth Observation workflows.

The following Mermaid DAG has structural integrity issues (round {round_number}):
{issues_block}

**Original Graph**
```mermaid
{graph}
```

Repair the graph so that it is a valid, weakly connected, acyclic DAG where
dataset nodes are roots and output nodes are leaves. Return only the corrected
Mermaid graph inside a ```mermaid``` code fence.
"""


def check_graph_integrity(
    graph_raw: str,
    *,
    check_abstract: bool = False,
) -> ComponentResult:
    """Validate that a Mermaid graph is a well-formed, acyclic, connected EO DAG."""
    graph = parse_validation_mermaid(graph_raw)
    findings: list[ValidationFinding] = []

    _check_non_empty(graph, findings)
    if any(f.severity == Severity.CRITICAL for f in findings):
        return _finalize_result(graph, findings)

    _check_acyclicity(graph, findings)
    _check_connectivity(graph, findings)
    _check_orphans(graph, findings)
    _check_dataset_roots(graph, findings)
    _check_has_leaves(graph, findings)
    _check_type_consistency(graph, findings)
    if check_abstract:
        _check_abstract_labels(graph, findings)

    return _finalize_result(graph, findings)


def build_graph_fix_prompt(
    graph_raw: str,
    issues: list[str],
    *,
    round_number: int = 1,
) -> dict[str, Any]:
    """Return structured Mermaid DAG repair instructions for the host coding agent."""
    cleaned_issues = [item.strip() for item in issues if item and item.strip()]
    issues_block = "\n".join(f"- {item}" for item in cleaned_issues) or "- Fix structural errors."
    prompt = _FIX_PROMPT_TEMPLATE.format(
        round_number=round_number,
        issues_block=issues_block,
        graph=graph_raw.strip(),
    )
    return {
        "component": "integrity",
        "round": round_number,
        "issues": cleaned_issues,
        "instructions": prompt,
        "expected_output": "Corrected Mermaid graph inside a ```mermaid``` code fence.",
    }


def _finalize_result(
    graph: ValidationMermaidGraph,
    findings: list[ValidationFinding],
) -> ComponentResult:
    critical_issues = [f.message for f in findings if f.severity == Severity.CRITICAL]
    metadata: dict[str, Any] = {
        "direction": graph.direction,
        "node_count": len(graph.nodes),
        "edge_count": len(graph.edges),
        "dataset_nodes": [n.id for n in graph.dataset_nodes()],
        "root_nodes": [n.id for n in graph.root_nodes()],
        "leaf_nodes": [n.id for n in graph.leaf_nodes()],
        "referenced_datasets": graph.referenced_datasets(),
        "critical_issues": critical_issues,
    }
    return ComponentResult.from_findings("integrity", findings, metadata=metadata)


def _check_non_empty(
    graph: ValidationMermaidGraph,
    findings: list[ValidationFinding],
) -> None:
    if not graph.nodes:
        findings.append(
            ValidationFinding(
                component="integrity",
                check_id="INT-01",
                check_name="non_empty",
                status=ValidationStatus.FAIL,
                severity=Severity.CRITICAL,
                message="Graph has no nodes.",
            )
        )
        return
    if not graph.edges:
        findings.append(
            ValidationFinding(
                component="integrity",
                check_id="INT-01",
                check_name="non_empty",
                status=ValidationStatus.FAIL,
                severity=Severity.CRITICAL,
                message="Graph has no edges.",
            )
        )
        return
    findings.append(
        ValidationFinding(
            component="integrity",
            check_id="INT-01",
            check_name="non_empty",
            status=ValidationStatus.PASS,
            severity=Severity.INFO,
            message=f"Graph has {len(graph.nodes)} nodes and {len(graph.edges)} edges.",
        )
    )


def _check_acyclicity(
    graph: ValidationMermaidGraph,
    findings: list[ValidationFinding],
) -> None:
    adj: dict[str, list[str]] = defaultdict(list)
    for edge in graph.edges:
        adj[edge.source].append(edge.target)

    white, grey, black = 0, 1, 2
    colour: dict[str, int] = {n.id: white for n in graph.nodes}
    cycle_nodes: list[str] = []

    def dfs(nid: str) -> bool:
        colour[nid] = grey
        for nb in adj.get(nid, []):
            state = colour.get(nb, white)
            if state == grey:
                cycle_nodes.append(nb)
                return True
            if state == white and dfs(nb):
                return True
        colour[nid] = black
        return False

    has_cycle = any(dfs(n.id) for n in graph.nodes if colour[n.id] == white)
    if has_cycle:
        findings.append(
            ValidationFinding(
                component="integrity",
                check_id="INT-02",
                check_name="acyclicity",
                status=ValidationStatus.FAIL,
                severity=Severity.CRITICAL,
                message="Cycle detected in graph.",
                details={"cycle_nodes": cycle_nodes},
            )
        )
    else:
        findings.append(
            ValidationFinding(
                component="integrity",
                check_id="INT-02",
                check_name="acyclicity",
                status=ValidationStatus.PASS,
                severity=Severity.INFO,
                message="Graph is acyclic.",
            )
        )


def _check_connectivity(
    graph: ValidationMermaidGraph,
    findings: list[ValidationFinding],
) -> None:
    if not graph.nodes:
        return

    adj: dict[str, set[str]] = defaultdict(set)
    for edge in graph.edges:
        adj[edge.source].add(edge.target)
        adj[edge.target].add(edge.source)

    visited: set[str] = set()
    queue = [graph.nodes[0].id]
    while queue:
        nid = queue.pop()
        if nid in visited:
            continue
        visited.add(nid)
        queue.extend(adj.get(nid, set()) - visited)

    all_ids = {n.id for n in graph.nodes}
    unreachable = sorted(all_ids - visited)
    if unreachable:
        findings.append(
            ValidationFinding(
                component="integrity",
                check_id="INT-03",
                check_name="connectivity",
                status=ValidationStatus.FAIL,
                severity=Severity.CRITICAL,
                message=f"{len(unreachable)} node(s) not connected to the main component.",
                details={"unreachable": unreachable},
            )
        )
    else:
        findings.append(
            ValidationFinding(
                component="integrity",
                check_id="INT-03",
                check_name="connectivity",
                status=ValidationStatus.PASS,
                severity=Severity.INFO,
                message="Graph is weakly connected.",
            )
        )


def _check_orphans(
    graph: ValidationMermaidGraph,
    findings: list[ValidationFinding],
) -> None:
    orphans = graph.orphan_nodes()
    if orphans:
        for orphan in orphans:
            findings.append(
                ValidationFinding(
                    component="integrity",
                    check_id="INT-04",
                    check_name="orphan_nodes",
                    status=ValidationStatus.WARN,
                    severity=Severity.WARNING,
                    message=f"Orphan node: {orphan.id} ({orphan.label})",
                    details={"node_id": orphan.id, "label": orphan.label},
                )
            )
    else:
        findings.append(
            ValidationFinding(
                component="integrity",
                check_id="INT-04",
                check_name="orphan_nodes",
                status=ValidationStatus.PASS,
                severity=Severity.INFO,
                message="No orphan nodes found.",
            )
        )


def _check_dataset_roots(
    graph: ValidationMermaidGraph,
    findings: list[ValidationFinding],
) -> None:
    incoming = {e.target for e in graph.edges}
    bad = [n for n in graph.dataset_nodes() if n.id in incoming]
    if bad:
        for node in bad:
            findings.append(
                ValidationFinding(
                    component="integrity",
                    check_id="INT-05",
                    check_name="dataset_roots",
                    status=ValidationStatus.WARN,
                    severity=Severity.WARNING,
                    message=f"Dataset node '{node.id}' has incoming edges (should be root).",
                    details={"node_id": node.id, "label": node.label},
                )
            )
    else:
        findings.append(
            ValidationFinding(
                component="integrity",
                check_id="INT-05",
                check_name="dataset_roots",
                status=ValidationStatus.PASS,
                severity=Severity.INFO,
                message="All dataset nodes are roots.",
            )
        )


def _check_has_leaves(
    graph: ValidationMermaidGraph,
    findings: list[ValidationFinding],
) -> None:
    leaves = graph.leaf_nodes()
    if not leaves:
        findings.append(
            ValidationFinding(
                component="integrity",
                check_id="INT-06",
                check_name="has_leaves",
                status=ValidationStatus.WARN,
                severity=Severity.WARNING,
                message="Graph has no leaf (output) nodes.",
            )
        )
    else:
        findings.append(
            ValidationFinding(
                component="integrity",
                check_id="INT-06",
                check_name="has_leaves",
                status=ValidationStatus.PASS,
                severity=Severity.INFO,
                message=f"Graph has {len(leaves)} leaf node(s).",
            )
        )


def _infer_label_type(label: str) -> str | None:
    lower = label.lower()
    for keyword, inferred in _TYPE_HINTS.items():
        if keyword in lower:
            return inferred
    return None


def _check_type_consistency(
    graph: ValidationMermaidGraph,
    findings: list[ValidationFinding],
) -> None:
    node_map = {n.id: n for n in graph.nodes}
    mismatches: list[str] = []

    for edge in graph.edges:
        src = node_map.get(edge.source)
        tgt = node_map.get(edge.target)
        if src is None or tgt is None:
            continue
        src_type = _infer_label_type(src.label)
        tgt_type = _infer_label_type(tgt.label)
        if src_type == "scalar" and tgt_type == "image_collection":
            mismatches.append(f"{src.id}({src.label}) -> {tgt.id}({tgt.label})")

    if mismatches:
        for mismatch in mismatches:
            findings.append(
                ValidationFinding(
                    component="integrity",
                    check_id="INT-07",
                    check_name="type_mismatch",
                    status=ValidationStatus.WARN,
                    severity=Severity.WARNING,
                    message=(
                        f"Type mismatch: scalar output feeds image_collection input: {mismatch}"
                    ),
                    details={"edge": mismatch},
                )
            )
    else:
        findings.append(
            ValidationFinding(
                component="integrity",
                check_id="INT-07",
                check_name="type_mismatch",
                status=ValidationStatus.PASS,
                severity=Severity.INFO,
                message="No type mismatches detected.",
            )
        )


def _check_abstract_labels(
    graph: ValidationMermaidGraph,
    findings: list[ValidationFinding],
) -> None:
    leaks: list[str] = []
    for node in graph.nodes:
        if any(pat.search(node.label) for pat in _CODE_API_PATTERNS):
            leaks.append(f"{node.id}: {node.label}")
    if leaks:
        findings.append(
            ValidationFinding(
                component="integrity",
                check_id="INT-08",
                check_name="abstract_leakage",
                status=ValidationStatus.WARN,
                severity=Severity.WARNING,
                message=(
                    f"{len(leaks)} node label(s) reference concrete GEE/Python API syntax "
                    "instead of abstract EO operations."
                ),
                details={"nodes": leaks},
            )
        )
    else:
        findings.append(
            ValidationFinding(
                component="integrity",
                check_id="INT-08",
                check_name="abstract_leakage",
                status=ValidationStatus.PASS,
                severity=Severity.INFO,
                message="Graph labels stay abstract (no concrete GEE API calls detected).",
            )
        )
