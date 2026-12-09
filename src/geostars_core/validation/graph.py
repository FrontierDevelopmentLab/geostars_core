"""Lenient Mermaid DAG parser and structural helpers for EO validation."""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, Field

NodeType = Literal["dataset", "operation", "result"]

_MERMAID_FENCE_RE = re.compile(r"```mermaid\s*\n(.*?)```", flags=re.DOTALL | re.IGNORECASE)
_GRAPH_TAG_RE = re.compile(r"<GRAPH>(.*?)</GRAPH>", flags=re.DOTALL | re.IGNORECASE)
_HEADER_RE = re.compile(r"^\s*(?:graph|flowchart)\s+(TD|TB|LR|RL|BT)\b", flags=re.IGNORECASE)
_SKIP_PREFIXES = ("%%", "style ", "classdef ", "class ", "click ", "linkstyle ", "subgraph ", "end")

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
_DATASET_HINT_RE = re.compile(
    r"Dataset[:\s]|COPERNICUS|MODIS|LANDSAT|USGS|ESA/|FAO/|JRC/|NASA/|NOAA/|ECMWF/"
    r"|UCSB-CHG/|WorldCover",
    flags=re.IGNORECASE,
)
_DATASET_ID_RE = re.compile(r"\b(?:[A-Z][A-Z0-9_-]{1,}(?:/[A-Za-z0-9._-]+){1,5})\b")
_RESULT_HINT_RE = re.compile(r"\b(?:Result|Output|Print|Final|Export)\b", flags=re.IGNORECASE)


class ValidationMermaidNode(BaseModel):
    """Node parsed from a Mermaid flowchart for validation inspection."""

    id: str = Field(..., min_length=1)
    label: str = ""
    node_type: NodeType = "operation"


class ValidationMermaidEdge(BaseModel):
    """Directed edge between two Mermaid graph nodes."""

    source: str = Field(..., min_length=1)
    target: str = Field(..., min_length=1)
    label: str | None = None


class ValidationMermaidGraph(BaseModel):
    """Parsed Mermaid graph retaining cycles/disconnected components for diagnostics."""

    direction: str = "TD"
    nodes: list[ValidationMermaidNode] = Field(default_factory=list)
    edges: list[ValidationMermaidEdge] = Field(default_factory=list)
    raw: str = ""

    def dataset_nodes(self) -> list[ValidationMermaidNode]:
        """Return nodes classified as dataset sources."""
        return [n for n in self.nodes if n.node_type == "dataset"]

    def root_nodes(self) -> list[ValidationMermaidNode]:
        """Return nodes with in-degree 0."""
        incoming = {e.target for e in self.edges}
        return [n for n in self.nodes if n.id not in incoming]

    def leaf_nodes(self) -> list[ValidationMermaidNode]:
        """Return nodes with out-degree 0."""
        outgoing = {e.source for e in self.edges}
        return [n for n in self.nodes if n.id not in outgoing]

    def orphan_nodes(self) -> list[ValidationMermaidNode]:
        """Return nodes with neither incoming nor outgoing edges."""
        connected = {e.source for e in self.edges} | {e.target for e in self.edges}
        return [n for n in self.nodes if n.id not in connected]

    def referenced_datasets(self) -> list[str]:
        """Extract unique GEE-style slash-separated dataset IDs from node labels and raw graph."""
        found: list[str] = []
        seen: set[str] = set()
        for source_text in [*(n.label for n in self.nodes), self.raw]:
            for match in _DATASET_ID_RE.finditer(source_text):
                ds = match.group(0)
                if ds not in seen:
                    seen.add(ds)
                    found.append(ds)
        return found


def extract_mermaid_block(text: str) -> str | None:
    """Extract a Mermaid diagram from `````mermaid`` fences, ``<GRAPH>`` tags, or raw text."""
    stripped = text.strip()
    if not stripped:
        return None
    fence_match = _MERMAID_FENCE_RE.search(stripped)
    if fence_match is not None:
        return fence_match.group(1).strip()
    tag_match = _GRAPH_TAG_RE.search(stripped)
    if tag_match is not None:
        inner = tag_match.group(1).strip()
        inner_fence = _MERMAID_FENCE_RE.search(inner)
        return inner_fence.group(1).strip() if inner_fence is not None else inner
    if _HEADER_RE.match(stripped):
        return stripped
    return None


def _clean_label(raw: str) -> str:
    stripped = raw.strip()
    if len(stripped) >= 2 and stripped[0] == stripped[-1] and stripped[0] in {'"', "'"}:
        stripped = stripped[1:-1].strip()
    stripped = re.sub(r"<br\s*/?>", " ", stripped, flags=re.IGNORECASE)
    return " ".join(stripped.split())


def _classify_node(label: str) -> NodeType:
    if _DATASET_HINT_RE.search(label) or _DATASET_ID_RE.search(label):
        return "dataset"
    if _RESULT_HINT_RE.search(label):
        return "result"
    return "operation"


def _strip_wrappers_for_parse(raw: str) -> str:
    extracted = extract_mermaid_block(raw)
    if extracted is not None:
        return extracted
    return raw.strip()


def parse_validation_mermaid(raw: str) -> ValidationMermaidGraph:
    """Parse a Mermaid DAG leniently for validation (preserving cycles and orphans)."""
    cleaned = _strip_wrappers_for_parse(raw)
    if not cleaned:
        return ValidationMermaidGraph(raw=raw.strip())

    direction = "TD"
    nodes_by_id: dict[str, ValidationMermaidNode] = {}
    node_order: list[str] = []
    edges: list[ValidationMermaidEdge] = []

    def _register_segment(segment: str) -> list[str]:
        parts = [p.strip() for p in segment.split("&") if p.strip()]
        ids: list[str] = []
        for part in parts:
            match = _NODE_TOKEN_RE.match(part)
            if match is None:
                continue
            nid = match.group("id")
            raw_label = next(
                (
                    match.group(group)
                    for group in ("cyl", "circ", "stadium", "rect", "round", "diamond")
                    if match.group(group) is not None
                ),
                None,
            )
            label = _clean_label(raw_label) if raw_label is not None else ""
            if nid not in nodes_by_id:
                final_label = label or nid
                nodes_by_id[nid] = ValidationMermaidNode(
                    id=nid,
                    label=final_label,
                    node_type=_classify_node(final_label),
                )
                node_order.append(nid)
            elif label and nodes_by_id[nid].label == nid:
                nodes_by_id[nid] = ValidationMermaidNode(
                    id=nid,
                    label=label,
                    node_type=_classify_node(label),
                )
            ids.append(nid)
        return ids

    for raw_line in cleaned.splitlines():
        line = raw_line.split("%%", maxsplit=1)[0].strip().rstrip(";").strip()
        if not line:
            continue
        header = _HEADER_RE.match(line)
        if header is not None:
            direction = header.group(1).upper()
            continue
        lower = line.lower()
        if lower == "end" or any(lower.startswith(prefix) for prefix in _SKIP_PREFIXES):
            continue

        edge_matches = list(_EDGE_SPLIT_RE.finditer(line))
        if not edge_matches:
            _register_segment(line)
            continue

        segments: list[str] = []
        edge_labels: list[str | None] = []
        cursor = 0
        for em in edge_matches:
            segments.append(line[cursor : em.start()].strip())
            lbl = (
                em.group("pipe_label")
                or em.group("mid_label")
                or em.group("dot_label")
                or em.group("thick_label")
            )
            edge_labels.append(_clean_label(lbl) if lbl and lbl.strip() else None)
            cursor = em.end()
        segments.append(line[cursor:].strip())

        seg_ids = [_register_segment(seg) for seg in segments]
        for idx, edge_label in enumerate(edge_labels):
            for src in seg_ids[idx]:
                for dst in seg_ids[idx + 1]:
                    edges.append(ValidationMermaidEdge(source=src, target=dst, label=edge_label))

    # Reclassify leaf nodes with result-like labels
    outgoing = {e.source for e in edges}
    incoming = {e.target for e in edges}
    ordered_nodes: list[ValidationMermaidNode] = []
    for nid in node_order:
        node = nodes_by_id[nid]
        if (
            node.node_type == "operation"
            and node.id not in outgoing
            and node.id in incoming
            and _RESULT_HINT_RE.search(node.label)
        ):
            node = node.model_copy(update={"node_type": "result"})
        ordered_nodes.append(node)

    return ValidationMermaidGraph(
        direction=direction,
        nodes=ordered_nodes,
        edges=edges,
        raw=cleaned,
    )
