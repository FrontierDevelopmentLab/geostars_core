"""Mermaid DAG parsing and validation utilities for abstract EO pipeline graphs."""

from __future__ import annotations

import heapq
import re

from pydantic import BaseModel, ConfigDict, Field

from geostars_core.core.errors import CycleDetectedError, PipelineSpecError

_HEADER_RE = re.compile(r"^(?:graph|flowchart)\s+(TD|TB|LR|RL|BT)\b", flags=re.IGNORECASE)
_EDGE_SPLIT_RE = re.compile(
    r"\s*(?:"
    r"(?:--+>|-\.->|==>)\s*\|(?P<pipe_label>[^|]*)\||"
    r"--+\s+(?P<mid_label>[^-\n]+?)\s+-->|"
    r"-\.\s+(?P<dot_label>[^.\n]+?)\s+\.->|"
    r"==+\s+(?P<thick_label>[^=\n]+?)\s+==>+|"
    r"-\.->|==>|--+>"
    r")\s*"
)
_NODE_TOKEN_RE = re.compile(
    r"^(?P<id>[A-Za-z_][A-Za-z0-9_-]*)"
    r"(?:"
    r"\[\((?P<cyl>.*)\)\]|"
    r"\(\((?P<circ>.*)\)\)|"
    r"\(\[(?P<stadium>.*)\]\)|"
    r"\[(?P<rect>.*)\]|"
    r"\((?P<round>.*)\)|"
    r"\{(?P<diamond>.*)\}"
    r")?$"
)
_DATASET_ID_RE = re.compile(
    r"\b(?:[A-Z][A-Z0-9_-]{1,}(?:/[A-Za-z0-9._-]+){1,5})\b"
)
_CODE_API_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bee\.[A-Za-z_]\w*"),
    re.compile(r"\b(?:reduceRegion|filterBounds|filterDate|normalizedDifference|getInfo)\b"),
    re.compile(r"\bdef\s+gee_main\b"),
)
_IGNORED_PREFIXES = ("subgraph ", "end", "classdef ", "class ", "style ", "linkstyle ", "click ")


class MermaidNode(BaseModel):
    """Single node parsed from a Mermaid flowchart/graph DAG."""

    model_config = ConfigDict(frozen=True)

    id: str = Field(..., min_length=1)
    label: str = ""


class MermaidEdge(BaseModel):
    """Directed edge between two nodes in a Mermaid DAG."""

    model_config = ConfigDict(frozen=True)

    source: str = Field(..., min_length=1)
    target: str = Field(..., min_length=1)
    label: str | None = None


class MermaidDAG(BaseModel):
    """Validated directed acyclic graph parsed from Mermaid flowchart notation."""

    direction: str
    nodes: dict[str, MermaidNode] = Field(default_factory=dict)
    edges: list[MermaidEdge] = Field(default_factory=list)
    topological_order: list[str] = Field(default_factory=list)
    referenced_datasets: list[str] = Field(default_factory=list)


class MermaidValidationResult(BaseModel):
    """Result of validating a Mermaid DAG string."""

    valid: bool
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    dag: MermaidDAG | None = None


def strip_mermaid_wrappers(text: str) -> str:
    """Strip optional ``<GRAPH>`` tags or Markdown ```` ```mermaid ```` fences."""
    cleaned = text.strip()
    if "<GRAPH>" in cleaned and "</GRAPH>" in cleaned:
        start = cleaned.find("<GRAPH>") + len("<GRAPH>")
        end = cleaned.find("</GRAPH>", start)
        cleaned = cleaned[start:end].strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if lines and lines[0].strip().startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()
    return cleaned


def parse_mermaid_dag(text: str) -> MermaidDAG:
    """Parse and topologically validate a Mermaid ``graph``/``flowchart`` DAG.

    Raises ``PipelineSpecError`` or ``CycleDetectedError`` if invalid.
    """
    result = validate_mermaid_dag(text, check_abstract=False)
    if not result.valid or result.dag is None:
        raise PipelineSpecError("Invalid Mermaid DAG:\n- " + "\n- ".join(result.errors))
    return result.dag


def validate_mermaid_dag(
    text: str,
    *,
    check_abstract: bool = False,
) -> MermaidValidationResult:
    """Validate Mermaid flowchart syntax, acyclicity, and optional abstractness rules."""
    cleaned = strip_mermaid_wrappers(text)
    if not cleaned:
        return MermaidValidationResult(valid=False, errors=["Mermaid graph is empty."])

    raw_lines = [line.strip() for line in cleaned.splitlines()]
    lines = [line for line in raw_lines if line and not line.startswith("%%")]
    if not lines:
        return MermaidValidationResult(valid=False, errors=["Mermaid graph has no statements."])

    header_match = _HEADER_RE.match(lines[0])
    if header_match is None:
        return MermaidValidationResult(
            valid=False,
            errors=[
                f"Expected Mermaid header 'graph <DIR>' or 'flowchart <DIR>', got: {lines[0]!r}"
            ],
        )

    direction = header_match.group(1).upper()
    nodes: dict[str, MermaidNode] = {}
    node_order: list[str] = []
    edges: list[MermaidEdge] = []
    errors: list[str] = []
    warnings: list[str] = []

    def _register_node(token: str) -> list[str]:
        parts = [p.strip() for p in token.split("&") if p.strip()]
        ids: list[str] = []
        for part in parts:
            m = _NODE_TOKEN_RE.match(part)
            if m is None:
                errors.append(f"Could not parse Mermaid node token: {part!r}")
                continue
            nid = m.group("id")
            raw_label = next(
                (
                    m.group(g)
                    for g in ("cyl", "circ", "stadium", "rect", "round", "diamond")
                    if m.group(g) is not None
                ),
                None,
            )
            label = _unquote_label(raw_label) if raw_label is not None else ""
            if nid not in nodes:
                nodes[nid] = MermaidNode(id=nid, label=label or nid)
                node_order.append(nid)
            elif label and nodes[nid].label == nid:
                nodes[nid] = MermaidNode(id=nid, label=label)
            ids.append(nid)
        return ids

    for stmt_line in lines[1:]:
        # Strip inline %% comments and trailing semicolons
        line = stmt_line.split("%%", maxsplit=1)[0].strip().rstrip(";").strip()
        if not line:
            continue
        if line.lower().startswith(_IGNORED_PREFIXES):
            continue

        matches = list(_EDGE_SPLIT_RE.finditer(line))
        if not matches:
            _register_node(line)
            continue

        segments: list[str] = []
        edge_labels: list[str | None] = []
        cursor = 0
        for m in matches:
            segments.append(line[cursor : m.start()].strip())
            lbl = (
                m.group("pipe_label")
                or m.group("mid_label")
                or m.group("dot_label")
                or m.group("thick_label")
            )
            edge_labels.append(lbl.strip() if lbl and lbl.strip() else None)
            cursor = m.end()
        segments.append(line[cursor:].strip())

        segment_ids = [_register_node(seg) for seg in segments]
        for idx, edge_label in enumerate(edge_labels):
            sources = segment_ids[idx]
            targets = segment_ids[idx + 1]
            for src in sources:
                for dst in targets:
                    if src == dst:
                        errors.append(f"Self-loop detected on node '{src}'.")
                    else:
                        edges.append(MermaidEdge(source=src, target=dst, label=edge_label))

    if not nodes:
        errors.append("Mermaid graph declares no nodes.")
    if not edges and len(nodes) > 1:
        warnings.append("Mermaid graph has multiple nodes but no directed edges.")

    topo_order: list[str] = []
    if not errors:
        try:
            topo_order = _topo_sort_mermaid(node_order, edges)
        except CycleDetectedError as exc:
            errors.append(str(exc))

    datasets: list[str] = []
    seen_ds: set[str] = set()
    for nid in node_order:
        label = nodes[nid].label
        for match in _DATASET_ID_RE.finditer(label):
            candidate = match.group(0)
            if candidate not in seen_ds:
                seen_ds.add(candidate)
                datasets.append(candidate)
        if check_abstract:
            for pat in _CODE_API_PATTERNS:
                if pat.search(label):
                    warnings.append(
                        f"Abstract graph node '{nid}' references Python/GEE API syntax "
                        f"in label: {label!r}."
                    )
                    break

    if errors:
        return MermaidValidationResult(valid=False, errors=errors, warnings=warnings)

    dag = MermaidDAG(
        direction=direction,
        nodes=nodes,
        edges=edges,
        topological_order=topo_order,
        referenced_datasets=datasets,
    )
    return MermaidValidationResult(valid=True, errors=[], warnings=warnings, dag=dag)


def _unquote_label(raw: str) -> str:
    stripped = raw.strip()
    if len(stripped) >= 2 and stripped[0] == stripped[-1] and stripped[0] in {'"', "'"}:
        return stripped[1:-1].strip()
    return stripped


def _topo_sort_mermaid(node_order: list[str], edges: list[MermaidEdge]) -> list[str]:
    index_by_id = {nid: idx for idx, nid in enumerate(node_order)}
    adj: dict[str, list[str]] = {nid: [] for nid in node_order}
    in_degree: dict[str, int] = {nid: 0 for nid in node_order}

    for edge in edges:
        adj[edge.source].append(edge.target)
        in_degree[edge.target] += 1

    heap: list[tuple[int, str]] = [
        (index_by_id[nid], nid) for nid, deg in in_degree.items() if deg == 0
    ]
    heapq.heapify(heap)

    order: list[str] = []
    while heap:
        _, current = heapq.heappop(heap)
        order.append(current)
        for nxt in adj[current]:
            in_degree[nxt] -= 1
            if in_degree[nxt] == 0:
                heapq.heappush(heap, (index_by_id[nxt], nxt))

    if len(order) != len(node_order):
        remaining = {nid for nid, deg in in_degree.items() if deg > 0}
        raise CycleDetectedError(_extract_mermaid_cycle(node_order, edges, remaining))
    return order


def _extract_mermaid_cycle(
    node_order: list[str],
    edges: list[MermaidEdge],
    remaining: set[str],
) -> tuple[str, ...]:
    adj: dict[str, list[str]] = {nid: [] for nid in remaining}
    for edge in edges:
        if edge.source in remaining and edge.target in remaining:
            adj[edge.source].append(edge.target)

    state: dict[str, int] = {}
    stack: list[str] = []

    def _dfs(nid: str) -> tuple[str, ...] | None:
        state[nid] = 1
        stack.append(nid)
        for nxt in adj.get(nid, ()):
            nxt_state = state.get(nxt, 0)
            if nxt_state == 1:
                idx = stack.index(nxt)
                return tuple([*stack[idx:], nxt])
            if nxt_state == 0:
                found = _dfs(nxt)
                if found is not None:
                    return found
        stack.pop()
        state[nid] = 2
        return None

    for nid in node_order:
        if nid in remaining and state.get(nid, 0) == 0:
            found = _dfs(nid)
            if found is not None:
                return found
    return tuple(sorted(remaining))
