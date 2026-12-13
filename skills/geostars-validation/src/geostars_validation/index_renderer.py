"""Structured output-folder asset scanner and editorial ``index.html`` renderer."""

from __future__ import annotations

import ast
import contextlib
import html
import json
import os
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal
from urllib.parse import quote

from pydantic import BaseModel, Field

from geostars_core.reporting import (
    HELP_POPOVER_BUNDLE,
    HELP_POPOVER_CSS,
    render_help_link,
)
from geostars_core.validation import ValidationStatus
from geostars_validation.question_models import QuestionBrief
from geostars_validation.state import LiveValidationState, atomic_write_text

AssetCategory = Literal[
    "reports",
    "validation_data",
    "media",
    "diagrams_docs",
    "code",
    "geospatial_data",
    "other",
]

_FONTS_HREF = (
    "https://fonts.googleapis.com/css2?"
    "family=Instrument+Serif:ital@0;1&"
    "family=DM+Sans:wght@400;500;600;700&"
    "family=JetBrains+Mono:wght@400;500;600&display=swap"
)

_CATEGORY_ORDER: tuple[AssetCategory, ...] = (
    "reports",
    "validation_data",
    "media",
    "diagrams_docs",
    "code",
    "geospatial_data",
    "other",
)

_CATEGORY_META: dict[AssetCategory, tuple[str, str, str]] = {
    "reports": (
        "Reports & Interactive Maps",
        "Primary HTML narratives, validation dashboards, and interactive map viewers.",
        "ice",
    ),
    "validation_data": (
        "Validation & Run Records",
        "Structured JSON outputs from the EO pipeline, MCP validation steps, and briefs.",
        "sage",
    ),
    "media": (
        "Plots & Visual Media",
        "Generated figures, sensitivity charts, raster previews, and PDF exports.",
        "amber",
    ),
    "diagrams_docs": (
        "Diagrams & Documentation",
        "Mermaid workflow DAGs, Markdown reports, text answers, and prompts.",
        "ice",
    ),
    "code": (
        "Analysis Code & Scripts",
        "Google Earth Engine Python scripts, replication runners, and notebooks.",
        "retreat",
    ),
    "geospatial_data": (
        "Geospatial & Tabular Data",
        "GeoJSON, GeoTIFF, CSV/TSV tables, YAML specs, and structured XML exports.",
        "sage",
    ),
    "other": (
        "Other Output Assets",
        "Additional files generated inside the output directory.",
        "ice",
    ),
}

_IMAGE_EXTENSIONS: frozenset[str] = frozenset({".png", ".jpg", ".jpeg", ".svg", ".webp", ".gif"})
_MEDIA_EXTENSIONS: frozenset[str] = _IMAGE_EXTENSIONS | {".pdf"}
_REPORT_EXTENSIONS: frozenset[str] = frozenset({".html", ".htm"})
_DOC_EXTENSIONS: frozenset[str] = frozenset(
    {".mmd", ".mermaid", ".md", ".markdown", ".txt", ".log"}
)
_CODE_EXTENSIONS: frozenset[str] = frozenset({".py", ".sh", ".ipynb", ".js", ".ts"})
_GEO_DATA_EXTENSIONS: frozenset[str] = frozenset(
    {
        ".geojson",
        ".tif",
        ".tiff",
        ".gpkg",
        ".shp",
        ".kml",
        ".kmz",
        ".csv",
        ".tsv",
        ".parquet",
        ".yaml",
        ".yml",
        ".xml",
    }
)
_SKIP_DIR_NAMES: frozenset[str] = frozenset({"__pycache__", ".git", ".pytest_cache", ".mypy_cache"})
_SKIP_FILE_SUFFIXES: frozenset[str] = frozenset({".pyc", ".pyo"})
_MAX_SNIFF_BYTES = 256 * 1024
_HTML_TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)
_VALIDATION_SUBDIRS: tuple[str, ...] = (
    "validation_out",
    "validation",
    "val_out",
    "validation_results",
)


class AssetEntry(BaseModel):
    """Metadata describing one generated file inside the validation output directory."""

    rel_path: str
    name: str
    extension: str = ""
    category: AssetCategory = "other"
    role: str = "Output File"
    description: str = ""
    size_bytes: int = Field(default=0, ge=0)
    size_human: str = "0 B"
    modified_at: str = ""
    is_image: bool = False
    is_featured: bool = False
    featured_rank: int = 99
    href: str = ""


def _esc(value: Any) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def _tip(explanation: str, *, title: str = "", as_span: bool = False) -> str:
    return render_help_link(explanation, title=title, as_span=as_span)


def _th(label_html: str, explanation: str, *, cls: str = "", title: str = "") -> str:
    plain_title = title or html.unescape(label_html)
    cls_attr = f' class="{cls}"' if cls else ""
    return f"<th{cls_attr}>{label_html}{_tip(explanation, title=plain_title)}</th>"


def _format_size(num_bytes: int) -> str:
    if num_bytes < 1024:
        return f"{num_bytes} B"
    value = float(num_bytes)
    for unit in ("KB", "MB", "GB", "TB"):
        value /= 1024.0
        if value < 1024.0 or unit == "TB":
            return f"{value:.1f} {unit}"
    return f"{num_bytes} B"


def _format_mtime(ts: float) -> str:
    return datetime.fromtimestamp(ts, tz=UTC).replace(microsecond=0).strftime("%Y-%m-%d %H:%M UTC")


def _encode_rel_href(from_dir: Path, target_file: Path) -> str:
    rel = Path(os.path.relpath(target_file.resolve(), start=from_dir.resolve())).as_posix()
    return quote(rel, safe="/:@!$&'()*+,;=-._~")


def _match_brief_artifacts(
    output_dir: Path,
    brief: QuestionBrief | None,
    *,
    state_dir: Path | None = None,
) -> tuple[dict[str, tuple[str, str, bool]], list[tuple[str, str, str]]]:
    """Build lookup of brief artifacts inside ``output_dir`` and list external ones."""
    inside: dict[str, tuple[str, str, bool]] = {}
    external: list[tuple[str, str, str]] = []
    if brief is None:
        return inside, external

    root = output_dir.resolve()
    bases: list[Path] = []
    if state_dir is not None:
        bases.append(state_dir.resolve())
    if root not in bases:
        bases.append(root)

    for art in brief.artifacts:
        raw_href = art.href.strip()
        if not raw_href:
            continue
        if raw_href.startswith(("http://", "https://", "file://")):
            external.append((art.title, raw_href, art.description))
            continue

        matched_rel: str | None = None
        for base in bases:
            candidate = (base / raw_href).resolve()
            try:
                rel_key = candidate.relative_to(root).as_posix()
                if candidate.exists() or matched_rel is None:
                    matched_rel = rel_key
                    if candidate.exists():
                        break
            except ValueError:
                continue

        if matched_rel is not None:
            inside[matched_rel] = (art.title, art.description, art.is_map)
        else:
            external.append((art.title, raw_href, art.description))
    return inside, external


def _truncate_snippet(text: str, limit: int = 120) -> str:
    collapsed = " ".join(text.split()).strip()
    if len(collapsed) <= limit:
        return collapsed
    return collapsed[: limit - 3].rstrip() + "..."


def _sniff_json_summary(path: Path) -> tuple[str | None, str | None]:
    """Safely inspect small JSON files to infer a meaningful role and description."""
    try:
        if path.stat().st_size > _MAX_SNIFF_BYTES:
            return None, None
        parsed = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None, None

    if isinstance(parsed, list):
        return ("JSON Data", f"JSON array ({len(parsed)} item(s)).")
    if not isinstance(parsed, dict):
        return None, None

    if "overall_status" in parsed and "components" in parsed:
        st = str(parsed.get("overall_status", "")).upper()
        n_comp = len(parsed.get("components") or [])
        return (
            "Canonical Validation Result",
            f"Final ValidationPipelineResult JSON (overall: {st}, {n_comp} steps).",
        )
    if "run_status" in parsed and "steps" in parsed and "question_id" in parsed:
        run_st = str(parsed.get("run_status", "running"))
        qid = str(parsed.get("question_id", ""))
        return (
            "Live Validation State",
            f"Persistent state for question '{qid}' (run_status={run_st}).",
        )
    if "component" in parsed and "findings" in parsed and "status" in parsed:
        comp = str(parsed.get("component", "step"))
        st = str(parsed.get("status", "")).upper()
        n_find = len(parsed.get("findings") or [])
        return (
            f"Step Result ({comp})",
            f"MCP ComponentResult for '{comp}' ({st}, {n_find} finding(s)).",
        )
    if "sensitivity" in parsed and "output_variables" in parsed:
        n_out = len(parsed.get("output_variables") or [])
        n_in = len(parsed.get("input_variables") or [])
        return (
            "Sensitivity Sweep Results",
            f"Deterministic parameter sweep ({n_in} input var(s), {n_out} output metric(s)).",
        )
    if "executive_summary" in parsed and ("kpis" in parsed or "caveats" in parsed):
        brief_title = str(parsed.get("title", "")).strip()
        suffix = f" for '{brief_title}'" if brief_title else ""
        return (
            "Question Brief JSON",
            f"Editorial narrative, KPIs, and caveats input{suffix}.",
        )
    if "question" in parsed and any(
        k in parsed for k in ("abstract_graph", "python_code", "python_code_result")
    ):
        qid = str(parsed.get("question_id", path.stem))
        return (
            "EO Question Record",
            f"geostars-gee-analysis QuestionRecordModel artifact for '{qid}'.",
        )
    if "open_caveats_to_triangulate" in parsed and "suggested_queries" in parsed:
        return (
            "Lit/Web Review Context",
            "Prepared Step 8 search brief with candidate claims and Steps 1-7 caveats.",
        )
    if "sources" in parsed and (
        "metric_comparisons" in parsed or "triangulation_notes" in parsed
    ):
        n_src = len(parsed.get("sources") or [])
        return (
            "Lit/Web Review Evidence",
            f"Merged Step 8 literature and web evidence ({n_src} source(s)).",
        )
    if "final_qa" in parsed or ("steps" in parsed and isinstance(parsed.get("steps"), list)):
        return (
            "Reference Ground Truth",
            "Ground-truth steps and expected answer values for replication checks.",
        )

    keys = [str(k) for k in list(parsed.keys())[:4]]
    suffix = ", ..." if len(parsed) > 4 else ""
    key_preview = f": {', '.join(keys)}{suffix}" if keys else ""
    return ("JSON Data", f"JSON object ({len(parsed)} key(s){key_preview}).")


def _sniff_markdown_heading(path: Path) -> str | None:
    """Return the first Markdown heading line from a small ``.md`` file if present."""
    with contextlib.suppress(Exception):
        if path.stat().st_size > _MAX_SNIFF_BYTES:
            return None
        for idx, line in enumerate(path.read_text(encoding="utf-8", errors="ignore").splitlines()):
            if idx >= 30:
                break
            stripped = line.strip()
            if stripped.startswith("#"):
                heading = stripped.lstrip("#").strip()
                if heading:
                    return _truncate_snippet(heading)
    return None


def _sniff_html_title(path: Path) -> str | None:
    """Extract ``<title>`` text from the header of an HTML file if present."""
    with contextlib.suppress(Exception):
        with path.open("r", encoding="utf-8", errors="ignore") as handle:
            head = handle.read(16384)
        match = _HTML_TITLE_RE.search(head)
        if match:
            title_text = html.unescape(match.group(1)).strip()
            if title_text:
                return _truncate_snippet(title_text)
    return None


def _sniff_python_docstring(path: Path) -> str | None:
    """Extract the first line of a Python script's module docstring via safe AST parse."""
    with contextlib.suppress(Exception):
        if path.stat().st_size > _MAX_SNIFF_BYTES:
            return None
        tree = ast.parse(path.read_text(encoding="utf-8", errors="ignore"))
        doc = ast.get_docstring(tree)
        if doc:
            for line in doc.splitlines():
                if line.strip():
                    return _truncate_snippet(line)
    return None


def _sniff_text_preview(path: Path) -> str | None:
    """Return a concise first-line preview for small plain-text/log files."""
    with contextlib.suppress(Exception):
        if path.stat().st_size > _MAX_SNIFF_BYTES:
            return None
        for idx, line in enumerate(path.read_text(encoding="utf-8", errors="ignore").splitlines()):
            if idx >= 20:
                break
            stripped = line.strip()
            if stripped:
                return _truncate_snippet(stripped)
    return None


def _classify_asset(
    path: Path,
    rel_posix: str,
    *,
    question_report_resolved: Path | None,
    brief_lookup: dict[str, tuple[str, str, bool]],
) -> tuple[AssetCategory, str, str, bool, int]:
    """Return ``(category, role, description, is_featured, featured_rank)`` for ``path``."""
    name = path.name
    lower_name = name.lower()
    ext = path.suffix.lower()
    brief_info = brief_lookup.get(rel_posix)

    is_question_report = lower_name == "question_report.html" or (
        question_report_resolved is not None and path.resolve() == question_report_resolved
    )

    if is_question_report:
        return (
            "reports",
            "Question Scientific Report",
            "Editorial answer report with KPIs, sensitivity charts, zoomable DAG, and caveats.",
            True,
            1,
        )
    if lower_name == "validation_report.html":
        return (
            "reports",
            "8-Step Validation Audit",
            "Live/final 8-step GeoSTARS audit dashboard with canonical XXX-NN findings.",
            True,
            2,
        )
    if ext in _REPORT_EXTENSIONS:
        is_map = (
            "map" in lower_name
            or "geemap" in lower_name
            or (brief_info is not None and brief_info[2])
        )
        html_title = _sniff_html_title(path)
        if is_map:
            desc = (
                brief_info[1]
                if brief_info and brief_info[1]
                else (html_title or "Interactive Earth Engine map visualization.")
            )
            return ("reports", "Interactive Map", desc, True, 3)
        desc = (
            brief_info[1]
            if brief_info and brief_info[1]
            else (html_title or "Generated HTML report or interactive view.")
        )
        return ("reports", "HTML Report", desc, False, 50)

    if ext == ".json":
        sniff_role, sniff_desc = _sniff_json_summary(path)
        if lower_name == "validation_result.json":
            return (
                "validation_data",
                sniff_role or "Canonical Validation Result",
                sniff_desc or "Canonical 8-step ValidationPipelineResult JSON.",
                True,
                4,
            )
        if lower_name == "validation_state.json":
            return (
                "validation_data",
                sniff_role or "Live Validation State",
                sniff_desc or "Serialized pipeline state and step timing log.",
                False,
                20,
            )
        if brief_info and brief_info[1]:
            return (
                "validation_data",
                sniff_role or brief_info[0] or "JSON Data",
                brief_info[1],
                False,
                35,
            )
        if sniff_role and sniff_desc:
            return ("validation_data", sniff_role, sniff_desc, False, 30)
        return ("validation_data", "JSON Artifact", "Structured JSON data file.", False, 50)

    if ext in _MEDIA_EXTENSIONS:
        if "sensitivity" in lower_name:
            role = "Sensitivity Plot"
            desc = (
                brief_info[1]
                if brief_info and brief_info[1]
                else "Parameter sensitivity visualization."
            )
            return ("media", role, desc, False, 25)
        role = "PDF Document" if ext == ".pdf" else "Figure / Image"
        desc = (
            brief_info[1]
            if brief_info and brief_info[1]
            else f"Generated visual asset ({ext.lstrip('.').upper()})."
        )
        return ("media", role, desc, False, 40)

    if ext in _DOC_EXTENSIONS:
        if ext in {".mmd", ".mermaid"}:
            role = (
                "Corrected Mermaid DAG"
                if "fix" in lower_name or "corr" in lower_name
                else "Mermaid Workflow DAG"
            )
            desc = (
                brief_info[1]
                if brief_info and brief_info[1]
                else "Earth Observation pipeline DAG in Mermaid syntax."
            )
            return ("diagrams_docs", role, desc, False, 30)
        if ext in {".md", ".markdown"}:
            if "litwebreview" in lower_name or "litreview" in lower_name:
                role = "Literature & Web Review (MD)"
            elif "sensitivity" in lower_name:
                role = "Sensitivity Report (MD)"
            else:
                role = "Markdown Document"
            md_head = _sniff_markdown_heading(path)
            desc = (
                brief_info[1]
                if brief_info and brief_info[1]
                else (md_head or "Structured Markdown summary or documentation.")
            )
            return ("diagrams_docs", role, desc, False, 35)
        if ext == ".log":
            role = "Execution Log"
        elif "answer" in lower_name or "response" in lower_name:
            role = "Answer Text"
        elif "question" in lower_name:
            role = "Question Text"
        else:
            role = "Text Artifact"
        txt_preview = _sniff_text_preview(path)
        desc = (
            brief_info[1]
            if brief_info and brief_info[1]
            else (txt_preview or "Plain-text output, prompt, or result payload.")
        )
        return ("diagrams_docs", role, desc, False, 45)

    if ext in _CODE_EXTENSIONS:
        if ext == ".py":
            if "replicat" in lower_name:
                role = "Replication Script"
            elif "perturb" in lower_name or "sensit" in lower_name:
                role = "Sensitivity Script"
            else:
                role = "GEE Python Script"
            py_doc = _sniff_python_docstring(path)
        elif ext == ".ipynb":
            role = "Jupyter Notebook"
            py_doc = None
        else:
            role = "Script"
            py_doc = None
        desc = (
            brief_info[1]
            if brief_info and brief_info[1]
            else (py_doc or "Executable Earth Engine analysis or validation code.")
        )
        return ("code", role, desc, False, 35)

    if ext in _GEO_DATA_EXTENSIONS:
        role_map = {
            ".geojson": "GeoJSON Features",
            ".tif": "GeoTIFF Raster",
            ".tiff": "GeoTIFF Raster",
            ".gpkg": "GeoPackage",
            ".csv": "CSV Table",
            ".tsv": "TSV Table",
            ".parquet": "Parquet Table",
            ".yaml": "YAML Spec",
            ".yml": "YAML Spec",
            ".xml": "XML Result",
        }
        role = role_map.get(ext, "Geospatial Data")
        desc = (
            brief_info[1]
            if brief_info and brief_info[1]
            else f"Exported geospatial or tabular dataset ({ext.lstrip('.').upper()})."
        )
        return ("geospatial_data", role, desc, False, 40)

    desc = brief_info[1] if brief_info and brief_info[1] else "Generated artifact in output folder."
    return ("other", "Output Asset", desc, False, 60)


def scan_output_directory(
    output_dir: Path,
    *,
    index_path: Path | None = None,
    state: LiveValidationState | None = None,
    brief: QuestionBrief | None = None,
    state_dir: Path | None = None,
) -> list[AssetEntry]:
    """Recursively discover and classify all non-hidden files under ``output_dir``."""
    root = output_dir.resolve()
    resolved_index = (index_path or (root / "index.html")).resolve()
    href_base = resolved_index.parent
    brief_lookup, _ = _match_brief_artifacts(root, brief, state_dir=state_dir)

    question_report_resolved: Path | None = None
    if state is not None and state.question_report_href:
        q_base = (state_dir or root).resolve()
        question_report_resolved = (q_base / state.question_report_href).resolve()

    entries: list[AssetEntry] = []
    if not root.is_dir():
        return entries

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(
            d for d in dirnames if not d.startswith(".") and d not in _SKIP_DIR_NAMES
        )
        current_dir = Path(dirpath)
        for fname in sorted(filenames):
            if fname.startswith("."):
                continue
            fpath = current_dir / fname
            if fpath.suffix.lower() in _SKIP_FILE_SUFFIXES:
                continue
            try:
                resolved_file = fpath.resolve()
            except OSError:
                continue
            if resolved_file == resolved_index:
                continue
            if not fpath.is_file():
                continue

            try:
                stat = fpath.stat()
            except OSError:
                continue

            rel_posix = fpath.relative_to(root).as_posix()
            ext = fpath.suffix.lower()
            category, role, desc, is_featured, feat_rank = _classify_asset(
                fpath,
                rel_posix,
                question_report_resolved=question_report_resolved,
                brief_lookup=brief_lookup,
            )
            entries.append(
                AssetEntry(
                    rel_path=rel_posix,
                    name=fname,
                    extension=ext.lstrip(".").upper() if ext else "FILE",
                    category=category,
                    role=role,
                    description=desc,
                    size_bytes=stat.st_size,
                    size_human=_format_size(stat.st_size),
                    modified_at=_format_mtime(stat.st_mtime),
                    is_image=(ext in _IMAGE_EXTENSIONS),
                    is_featured=is_featured,
                    featured_rank=feat_rank,
                    href=_encode_rel_href(href_base, fpath),
                )
            )

    cat_rank = {cat: i for i, cat in enumerate(_CATEGORY_ORDER)}
    entries.sort(key=lambda e: (cat_rank[e.category], e.featured_rank, e.rel_path.lower()))
    return entries


def _try_autoload_brief(
    output_dir: Path,
    *,
    state_dir: Path | None = None,
) -> QuestionBrief | None:
    """Opportunistically load ``question_brief.json`` from root or validation subfolder."""
    candidates: list[Path] = [output_dir / "question_brief.json"]
    if state_dir is not None:
        candidates.append(state_dir / "question_brief.json")
    for subdir in _VALIDATION_SUBDIRS:
        candidates.append(output_dir / subdir / "question_brief.json")

    for candidate in candidates:
        if not candidate.is_file():
            continue
        with contextlib.suppress(Exception):
            return QuestionBrief.model_validate_json(candidate.read_text(encoding="utf-8"))
    return None


def _status_badge_meta(state: LiveValidationState | None) -> tuple[str, str, str]:
    """Return ``(badge_label, badge_class, kpi_accent)`` for the header verdict."""
    if state is None:
        return ("ASSET DIRECTORY", "badge--ice", "ve-kpi--ice")
    if state.run_status == "running":
        return ("IN PROGRESS", "badge--ice", "ve-kpi--ice")
    status = state.overall_status or state.current_overall_status()
    if status == ValidationStatus.PASS:
        return ("PASS", "badge--robust", "ve-kpi--sage")
    if status == ValidationStatus.WARN:
        return ("WARN", "badge--moderate", "ve-kpi--amber")
    if status in (ValidationStatus.FAIL, ValidationStatus.ERROR):
        return (status.value.upper(), "badge--retreat", "ve-kpi--retreat")
    return ("SKIP", "badge--ice", "ve-kpi--ice")


def _render_directory_tree(output_dir: Path, assets: list[AssetEntry]) -> str:
    """Render an indented plain-text tree of all indexed relative paths."""
    root_label = output_dir.resolve().name or "output"
    if not assets:
        return f"{root_label}/\n  (no assets found yet)"

    tree: dict[str, Any] = {}
    for asset in assets:
        parts = asset.rel_path.split("/")
        cursor = tree
        for part in parts[:-1]:
            cursor = cursor.setdefault(part, {})
        cursor[parts[-1]] = asset

    lines: list[str] = [f"{root_label}/"]

    def _walk(node: dict[str, Any], prefix: str) -> None:
        dirs = sorted(k for k, v in node.items() if isinstance(v, dict))
        files = sorted(k for k, v in node.items() if isinstance(v, AssetEntry))
        items: list[tuple[str, Any]] = [(d, node[d]) for d in dirs] + [
            (f, node[f]) for f in files
        ]
        for idx, (name, val) in enumerate(items):
            is_last = idx == len(items) - 1
            branch = "`-- " if is_last else "|-- "
            next_prefix = prefix + ("    " if is_last else "|   ")
            if isinstance(val, dict):
                lines.append(f"{prefix}{branch}{name}/")
                _walk(val, next_prefix)
            else:
                lines.append(f"{prefix}{branch}{name}  ({val.size_human} - {val.role})")

    _walk(tree, "")
    return "\n".join(lines)


def _render_featured_section(featured: list[AssetEntry]) -> str:
    if not featured:
        return ""
    cards: list[str] = []
    for asset in sorted(featured, key=lambda a: (a.featured_rank, a.rel_path.lower())):
        accent = "ve-featured--ice"
        if asset.featured_rank == 1:
            accent = "ve-featured--primary"
        elif asset.featured_rank == 2:
            accent = "ve-featured--sage"
        elif asset.featured_rank == 4:
            accent = "ve-featured--amber"
        feat_tip = _tip(
            f"{asset.role}: {asset.description} "
            f"(Path: {asset.rel_path}, size: {asset.size_human}).",
            title=asset.name,
            as_span=True,
        )
        cards.append(
            f'<a class="featured-card {accent}" href="{_esc(asset.href)}">'
            '<div class="featured-top">'
            f'<span class="badge badge--ice"><span class="badge__dot"></span>'
            f"{_esc(asset.role)}</span>"
            f'<span class="ext-pill">{_esc(asset.extension)}</span>'
            "</div>"
            f'<div class="featured-name">{_esc(asset.name)}{feat_tip}</div>'
            f'<p class="featured-desc">{_esc(asset.description)}</p>'
            '<div class="featured-meta">'
            f"<code>{_esc(asset.rel_path)}</code>"
            f"<span>{_esc(asset.size_human)} &bull; Open &#x2197;</span>"
            "</div>"
            "</a>"
        )
    sec_tip = _tip(
        "Highlighted primary deliverables in this output bundle: the reader-facing Question "
        "Scientific Report, the diagnostic Validation Audit dashboard, interactive maps, and "
        "canonical JSON results.",
        title="Primary Reports & Deliverables",
    )
    return (
        '<section id="featured" class="ve-section">'
        '<span class="section-eyebrow">Quick Launch</span>'
        f'<h2 class="section-heading">Primary Reports &amp; Deliverables{sec_tip}</h2>'
        '<p class="section-lead">'
        "Direct entry points into the scientific brief, 8-step validation dashboard, "
        "interactive maps, and canonical validation output."
        "</p>"
        f'<div class="featured-grid">{"".join(cards)}</div>'
        "</section>"
    )


def _render_category_sections(assets: list[AssetEntry]) -> tuple[str, list[tuple[str, str, int]]]:
    grouped: dict[AssetCategory, list[AssetEntry]] = {cat: [] for cat in _CATEGORY_ORDER}
    for asset in assets:
        grouped[asset.category].append(asset)

    sections_html: list[str] = []
    nav_entries: list[tuple[str, str, int]] = []

    for cat in _CATEGORY_ORDER:
        items = grouped[cat]
        if not items:
            continue
        label, desc, tone = _CATEGORY_META[cat]
        sec_id = f"cat-{cat}"
        nav_entries.append((sec_id, label, len(items)))

        rows: list[str] = []
        for asset in items:
            search_blob = (
                f"{asset.rel_path} {asset.name} {asset.role} {asset.description} {asset.extension}"
            ).lower()
            preview_html = ""
            if asset.is_image:
                preview_html = (
                    '<details class="inline-preview">'
                    "<summary>Preview</summary>"
                    f'<img src="{_esc(asset.href)}" alt="{_esc(asset.name)}" loading="lazy" />'
                    "</details>"
                )
            sub_dir = str(Path(asset.rel_path).parent)
            dir_note = (
                f'<span class="metric-code">{_esc(sub_dir)}/</span>'
                if sub_dir not in ("", ".")
                else ""
            )
            rows.append(
                f'<tr class="asset-row" data-category="{_esc(cat)}" '
                f'data-search="{_esc(search_blob)}">'
                "<td>"
                f'<a class="asset-link" href="{_esc(asset.href)}">{_esc(asset.name)}</a>'
                f"{dir_note}"
                f"{preview_html}"
                "</td>"
                f'<td><span class="ext-pill">{_esc(asset.extension)}</span></td>'
                f'<td><span class="role-label">{_esc(asset.role)}</span></td>'
                f'<td class="desc-cell">{_esc(asset.description)}</td>'
                f'<td class="num">{_esc(asset.size_human)}</td>'
                f'<td class="num">{_esc(asset.modified_at)}</td>'
                "</tr>"
            )

        badge_cls = {
            "ice": "badge--ice",
            "sage": "badge--robust",
            "amber": "badge--moderate",
            "retreat": "badge--retreat",
        }.get(tone, "badge--ice")

        cat_head = (
            _th("File", "Relative file link, parent subdirectory, and inline image preview.")
            + _th("Type", "File extension or format badge.")
            + _th("Role", "Inferred semantic role within the GeoSTARS EO workflow.")
            + _th("Description", "Auto-sniffed or brief-provided summary of the file's contents.")
            + _th("Size", "On-disk file size.", cls="num")
            + _th("Modified", "Last-modified UTC timestamp.", cls="num")
        )
        cat_tip = _tip(
            f"{desc} ({len(items)} indexed file{'s' if len(items) != 1 else ''}).",
            title=label,
        )
        sections_html.append(
            f'<section id="{sec_id}" class="ve-section asset-section" '
            f'data-category="{_esc(cat)}">'
            '<div class="cat-header">'
            "<div>"
            f'<span class="section-eyebrow">Asset Group</span>'
            f'<h2 class="section-heading">{_esc(label)}{cat_tip}</h2>'
            f'<p class="section-lead">{_esc(desc)}</p>'
            "</div>"
            f'<span class="badge {badge_cls}"><span class="badge__dot"></span>'
            f"{len(items)} file{'s' if len(items) != 1 else ''}</span>"
            "</div>"
            '<div class="table-wrapper">'
            "<table>"
            f"<thead><tr>{cat_head}</tr></thead>"
            f"<tbody>{''.join(rows)}</tbody>"
            "</table>"
            "</div>"
            "</section>"
        )

    return "".join(sections_html), nav_entries


def _render_external_artifacts(external: list[tuple[str, str, str]]) -> str:
    if not external:
        return ""
    cards = "".join(
        f'<a class="artifact-link" href="{_esc(href)}">'
        f'<strong>{_esc(title)} &#x2197;{_tip(desc or href, title=title, as_span=True)}</strong>'
        f"<span>{_esc(desc or href)}</span>"
        "</a>"
        for title, href, desc in external
    )
    ext_tip = _tip(
        "Workspace or remote URLs declared in question_brief.json that live outside this "
        "specific output directory.",
        title="External References",
    )
    return (
        '<section id="external-refs" class="ve-section">'
        '<span class="section-eyebrow">External References</span>'
        '<h2 class="section-heading">'
        f"Linked Workspace Artifacts Outside Output Folder{ext_tip}</h2>"
        '<p class="section-lead">'
        "Additional artifacts referenced in <code>question_brief.json</code> located outside "
        "this output directory."
        "</p>"
        f'<div class="artifact-list">{cards}</div>'
        "</section>"
    )


def render_index_html(
    output_dir: Path,
    *,
    state: LiveValidationState | None = None,
    brief: QuestionBrief | None = None,
    index_path: Path | None = None,
    state_dir: Path | None = None,
    title: str | None = None,
) -> str:
    """Render a self-contained editorial ``index.html`` cataloging every asset in ``output_dir``."""
    root = output_dir.resolve()
    effective_brief = brief if brief is not None else _try_autoload_brief(root, state_dir=state_dir)
    assets = scan_output_directory(
        root,
        index_path=index_path,
        state=state,
        brief=effective_brief,
        state_dir=state_dir,
    )
    _, external_refs = _match_brief_artifacts(root, effective_brief, state_dir=state_dir)

    is_running = state is not None and state.run_status == "running"
    refresh_meta = (
        f'<meta http-equiv="refresh" content="{state.refresh_seconds}">'
        if is_running and state is not None and state.refresh_seconds > 0
        else ""
    )

    page_title = (
        (title or "").strip()
        or (effective_brief.title.strip() if effective_brief and effective_brief.title else "")
        or (f"GeoSTARS Output Bundle - {state.question_id}" if state else f"{root.name} Assets")
    )
    kicker = (
        effective_brief.kicker.strip()
        if effective_brief and effective_brief.kicker.strip()
        else "GeoSTARS Output Asset Index"
    )
    verdict_label, verdict_cls, verdict_kpi = _status_badge_meta(state)

    total_bytes = sum(a.size_bytes for a in assets)
    subdirs = {
        str(Path(a.rel_path).parent)
        for a in assets
        if str(Path(a.rel_path).parent) not in ("", ".")
    }
    populated_cats = len({a.category for a in assets})

    completed_steps = 0
    total_steps = 0
    if state is not None:
        steps = state.ordered_steps()
        total_steps = len(steps)
        completed_steps = sum(1 for st in steps if st.run_state == "completed")

    featured = [a for a in assets if a.is_featured]
    featured_html = _render_featured_section(featured)
    categories_html, nav_entries = _render_category_sections(assets)
    external_html = _render_external_artifacts(external_refs)
    tree_text = _render_directory_tree(root, assets)

    # Sidebar quick-launch buttons
    q_asset = next((a for a in featured if a.featured_rank == 1), None)
    v_asset = next((a for a in featured if a.featured_rank == 2), None)
    map_asset = next((a for a in featured if a.featured_rank == 3), None)

    sidebar_btns: list[str] = []
    if q_asset is not None:
        sidebar_btns.append(
            f'<a class="ve-nav-map-btn" href="{_esc(q_asset.href)}">'
            "Open Question Report &#x2197;</a>"
        )
    if v_asset is not None:
        sidebar_btns.append(
            f'<a class="ve-nav-audit-btn" href="{_esc(v_asset.href)}">'
            "Validation Audit Report &#x2197;</a>"
        )
    if map_asset is not None:
        sidebar_btns.append(
            f'<a class="ve-nav-audit-btn" href="{_esc(map_asset.href)}" '
            'target="_blank" rel="noopener">Open Interactive Map &#x2197;</a>'
        )

    nav_items: list[str] = [
        '<li><a href="#overview" class="ve-nav-link active">'
        '<span class="ve-nav-num">01</span>Overview</a></li>'
    ]
    nav_num = 2
    if featured:
        nav_items.append(
            f'<li><a href="#featured" class="ve-nav-link">'
            f'<span class="ve-nav-num">{nav_num:02d}</span>Primary Reports</a></li>'
        )
        nav_num += 1
    for sec_id, label, count in nav_entries:
        nav_items.append(
            f'<li><a href="#{sec_id}" class="ve-nav-link">'
            f'<span class="ve-nav-num">{nav_num:02d}</span>{_esc(label)} '
            f'<span class="nav-count">{count}</span></a></li>'
        )
        nav_num += 1
    if external_refs:
        nav_items.append(
            f'<li><a href="#external-refs" class="ve-nav-link">'
            f'<span class="ve-nav-num">{nav_num:02d}</span>External Links</a></li>'
        )
        nav_num += 1
    nav_items.append(
        f'<li><a href="#directory-tree" class="ve-nav-link">'
        f'<span class="ve-nav-num">{nav_num:02d}</span>Directory Tree</a></li>'
    )

    filter_pills: list[str] = [
        f'<button type="button" class="filter-pill active" data-filter="all">'
        f"All ({len(assets)})</button>"
    ]
    for cat in _CATEGORY_ORDER:
        cat_count = sum(1 for a in assets if a.category == cat)
        if cat_count == 0:
            continue
        label, _, _ = _CATEGORY_META[cat]
        filter_pills.append(
            f'<button type="button" class="filter-pill" data-filter="{_esc(cat)}">'
            f"{_esc(label)} ({cat_count})</button>"
        )

    pills: list[str] = [f"Output Folder: {root.name}"]
    if state is not None:
        pills.append(f"Question ID: {state.question_id}")
        pills.append(f"Updated: {state.updated_at}")
    else:
        pills.append(f"Indexed: {datetime.now(tz=UTC).strftime('%Y-%m-%d %H:%M UTC')}")
    if is_running and state is not None:
        pills.append(f"Live Refresh: {state.refresh_seconds}s")

    pills_html = "".join(
        f'<span class="meta-pill{" meta-pill--accent" if idx == 0 else ""}">{_esc(p)}</span>'
        for idx, p in enumerate(pills)
    )
    question_html = (
        f'<p class="hero-question"><strong>Question:</strong> {_esc(state.question)}</p>'
        if state is not None and state.question
        else ""
    )
    subtitle_text = (
        effective_brief.executive_summary.strip()
        if effective_brief and effective_brief.executive_summary.strip()
        else (
            state.summary.strip()
            if state and state.summary.strip()
            else (
                "Complete structured catalog of every report, JSON record, figure, script, "
                "diagram, and data file generated in this output folder."
            )
        )
    )

    pipeline_kpi_val = (
        f"{completed_steps}/{total_steps}" if state is not None else f"{populated_cats}"
    )
    pipeline_kpi_label = "Validation Steps" if state is not None else "Asset Categories"
    pipeline_kpi_sub = (
        f"Verdict: {verdict_label}"
        if state is not None
        else f"{len(subdirs)} subdirectory(ies) scanned"
    )

    empty_notice = (
        '<div class="ve-card"><p class="muted">'
        "No generated files were discovered in this directory yet. Re-run "
        "<code>./scripts/valreport build-index</code> after outputs are written."
        "</p></div>"
        if not assets
        else ""
    )

    generated_at = datetime.now(tz=UTC).replace(microsecond=0).isoformat()
    kicker_tip = _tip(
        "Top-level recursive catalog indexing every HTML report, JSON record, figure, script, "
        "diagram, and geospatial dataset generated for this question.",
        title="Output Asset Index",
    )
    bundle_tip = _tip(
        "Current validation pipeline status (or ASSET DIRECTORY when standalone) and total "
        "indexed file volume.",
        title="Bundle Status",
    )
    verdict_tip = _tip(
        "Overall validation status for this output bundle (PASS, WARN, FAIL, IN PROGRESS, or "
        "ASSET DIRECTORY).",
        title="Bundle Verdict",
    )
    kpi_total_tip = _tip(
        "Total count of non-hidden files recursively discovered across this output folder and "
        "its subdirectories.",
        title="Total Assets Indexed",
    )
    kpi_size_tip = _tip(
        "Combined on-disk byte size of all indexed artifacts in this output directory "
        "(excluding index.html itself).",
        title="Bundle Size",
    )
    kpi_groups_tip = _tip(
        "Number of populated semantic asset categories (Reports, Validation Data, Media, "
        "Diagrams/Docs, Code, Geospatial Data, Other).",
        title="Asset Groups",
    )
    kpi_pipe_tip = _tip(
        "Completed validation steps out of total active steps when linked to a GeoSTARS "
        "validation run (or populated asset categories in standalone mode).",
        title=pipeline_kpi_label,
    )
    filter_tip = _tip(
        "Click any category pill or type in the search box to filter indexed files client-side "
        "by filename, directory, role, or description.",
        title="Category & Search Filter",
    )
    tree_h2_tip = _tip(
        "ASCII directory hierarchy showing exact relative file paths, sizes, and inferred roles "
        "for CLI scripting and archival.",
        title="Complete Directory Tree",
    )
    tree_sum_tip = _tip(
        "Expand or collapse the full folder hierarchy for this output directory.",
        title="Directory Tree View",
    )
    file_suffix = "s" if len(assets) != 1 else ""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  {refresh_meta}
  <title>{_esc(page_title)} &mdash; Asset Index</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="{_FONTS_HREF}" rel="stylesheet" />
  <style>
{_CSS}
{HELP_POPOVER_CSS}
  </style>
</head>
<body>
  <nav class="ve-nav" id="ve-nav" aria-label="Asset Index Navigation">
    <div>
      <div class="ve-nav-brand">
        <span class="ve-nav-kicker">{_esc(kicker)}{kicker_tip}</span>
        <div class="ve-nav-title">{_esc(page_title)}</div>
      </div>
      <ul class="ve-nav-list">
        {"".join(nav_items)}
      </ul>
    </div>
    <div class="ve-nav-meta">
      <strong>Bundle Status: {_esc(verdict_label)}{bundle_tip}</strong>
      {len(assets)} file{file_suffix} ({_esc(_format_size(total_bytes))})
      across {populated_cats} category group{"s" if populated_cats != 1 else ""}.
      <div class="ve-nav-actions">
        {"".join(sidebar_btns)}
      </div>
    </div>
  </nav>

  <main class="ve-main" id="ve-main">
    <section id="overview" class="ve-section">
      <div class="hero-banner">
        <div class="hero-meta-row">
          {pills_html}
          <span class="badge {verdict_cls}">
            <span class="badge__dot"></span>{_esc(verdict_label)}{verdict_tip}
          </span>
        </div>
        <h1 class="hero-title">{_esc(page_title)}</h1>
        {question_html}
        <p class="hero-subtitle">{_esc(subtitle_text)}</p>
      </div>

      <div class="kpi-grid">
        <div class="ve-kpi ve-kpi--ice">
          <div class="kpi-label">Total Assets Indexed{kpi_total_tip}</div>
          <div class="kpi-value-row">
            <span class="kpi-value kpi-value--ice">{len(assets)}</span>
            <span class="kpi-unit">files</span>
          </div>
          <div class="kpi-sub">{len(subdirs)} nested subdirectory(ies) scanned recursively</div>
        </div>
        <div class="ve-kpi ve-kpi--sage">
          <div class="kpi-label">Bundle Size{kpi_size_tip}</div>
          <div class="kpi-value-row">
            <span class="kpi-value kpi-value--sage">{_esc(_format_size(total_bytes))}</span>
          </div>
          <div class="kpi-sub">Excluding this <code>index.html</code> catalog</div>
        </div>
        <div class="ve-kpi ve-kpi--amber">
          <div class="kpi-label">Asset Groups{kpi_groups_tip}</div>
          <div class="kpi-value-row">
            <span class="kpi-value kpi-value--warm">{populated_cats}</span>
            <span class="kpi-unit">categories</span>
          </div>
          <div class="kpi-sub">{len(featured)} primary report/deliverable highlight(s)</div>
        </div>
        <div class="ve-kpi {verdict_kpi}">
          <div class="kpi-label">{_esc(pipeline_kpi_label)}{kpi_pipe_tip}</div>
          <div class="kpi-value-row">
            <span class="kpi-value">{_esc(pipeline_kpi_val)}</span>
          </div>
          <div class="kpi-sub">{_esc(pipeline_kpi_sub)}</div>
        </div>
      </div>
    </section>

    {featured_html}

    <section class="ve-section" aria-label="Asset Filters">
      <div class="filter-toolbar">
        <div class="filter-pills" role="group" aria-label="Filter assets by category">
          {"".join(filter_pills)}
          {filter_tip}
        </div>
        <div class="search-wrap">
          <input type="search" id="asset-search" class="search-input"
                 placeholder="Filter by filename, path, role, or description..."
                 aria-label="Search assets" />
          <span class="search-count" id="search-count">{len(assets)} shown</span>
        </div>
      </div>
      {empty_notice}
    </section>

    {categories_html}
    {external_html}

    <section id="directory-tree" class="ve-section">
      <span class="section-eyebrow">Folder Structure</span>
      <h2 class="section-heading">Complete Directory Tree{tree_h2_tip}</h2>
      <p class="section-lead">
        Exact relative paths inside <code>{_esc(root.name)}/</code> for scripting and archival.
      </p>
      <details class="ve-details" open>
        <summary>
          <span>Directory Tree ({len(assets)} file{file_suffix}){tree_sum_tip}</span>
        </summary>
        <div class="details-body">
          <pre class="ve-code">{_esc(tree_text)}</pre>
        </div>
      </details>
    </section>

    <footer class="ve-footer">
      Generated by <code>geostars-validation</code> &bull; Output Index &bull; {_esc(generated_at)}
    </footer>
  </main>
  {HELP_POPOVER_BUNDLE}

  <script>
{_CLIENT_JS}
  </script>
</body>
</html>
"""


def write_index_html(
    output_dir: Path,
    output_path: Path | None = None,
    *,
    state: LiveValidationState | None = None,
    brief: QuestionBrief | None = None,
    state_dir: Path | None = None,
    title: str | None = None,
) -> Path:
    """Render and atomically write ``index.html`` with ``0o644`` permissions."""
    target = (output_path or (output_dir / "index.html")).resolve()
    rendered = render_index_html(
        output_dir,
        state=state,
        brief=brief,
        index_path=target,
        state_dir=state_dir,
        title=title,
    )
    atomic_write_text(target, rendered)
    return target


_CLIENT_JS = """
(function () {
  const pills = document.querySelectorAll('.filter-pill');
  const searchInput = document.getElementById('asset-search');
  const countEl = document.getElementById('search-count');
  const sections = document.querySelectorAll('.asset-section');
  const rows = document.querySelectorAll('.asset-row');
  let activeCategory = 'all';

  function applyFilters() {
    const q = (searchInput ? searchInput.value : '').trim().toLowerCase();
    let visibleCount = 0;

    rows.forEach(function (row) {
      const cat = row.getAttribute('data-category') || '';
      const hay = row.getAttribute('data-search') || '';
      const catOk = activeCategory === 'all' || cat === activeCategory;
      const qOk = !q || hay.indexOf(q) !== -1;
      const show = catOk && qOk;
      row.style.display = show ? '' : 'none';
      if (show) visibleCount += 1;
    });

    sections.forEach(function (sec) {
      const visibleInSec = sec.querySelectorAll('.asset-row:not([style*="display: none"])').length;
      sec.style.display = visibleInSec > 0 ? '' : 'none';
    });

    if (countEl) {
      countEl.textContent = visibleCount + ' shown';
    }
  }

  pills.forEach(function (btn) {
    btn.addEventListener('click', function () {
      activeCategory = btn.getAttribute('data-filter') || 'all';
      pills.forEach(function (b) { b.classList.toggle('active', b === btn); });
      applyFilters();
    });
  });

  if (searchInput) {
    searchInput.addEventListener('input', applyFilters);
  }

  const observed = document.querySelectorAll('.ve-section[id]');
  const navLinks = document.querySelectorAll('.ve-nav-link');
  if ('IntersectionObserver' in window && observed.length && navLinks.length) {
    const observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          const id = entry.target.getAttribute('id');
          navLinks.forEach(function (link) {
            link.classList.toggle('active', link.getAttribute('href') === '#' + id);
          });
        }
      });
    }, { rootMargin: '-18% 0px -68% 0px', threshold: 0 });
    observed.forEach(function (s) { observer.observe(s); });
  }
})();
"""


_CSS = """
:root {
  color-scheme: light;
  --bg: #f6f4ef;
  --bg-recessed: #eeeae1;
  --surface: #ffffff;
  --surface-alt: #fbfaf7;
  --thead-bg: #f1ede4;
  --row-hover: #f5f0e6;
  --border: #ded8cc;
  --border-strong: #c7bfb0;
  --text: #18222c;
  --text-secondary: #465462;
  --text-dim: #6e7b88;
  --ice: #0369a1;
  --ice-soft: #e0f2fe;
  --retreat: #be123c;
  --retreat-warm: #c2410c;
  --retreat-soft: #ffe4e6;
  --sage: #3f6212;
  --sage-soft: #ecfccb;
  --amber: #b45309;
  --amber-soft: #fef3c7;
  --slate-deep: #1e3a5f;
  --code-bg: #16202a;
  --code-fg: #e5ecf2;
  --radius-sm: 6px;
  --radius: 10px;
  --radius-lg: 14px;
  --shadow-sm: 0 1px 3px rgba(24, 34, 44, 0.05);
  --shadow-md: 0 8px 26px rgba(24, 34, 44, 0.07);
  --font-serif: 'Instrument Serif', Georgia, serif;
  --font-body: 'DM Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  --font-mono: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace;
}
*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
html { scroll-behavior: smooth; }
body {
  font-family: var(--font-body);
  color: var(--text);
  background-color: var(--bg);
  background-image:
    radial-gradient(circle at 85% 6%, rgba(8, 145, 178, 0.06), transparent 42%),
    radial-gradient(circle at 12% 30%, rgba(190, 18, 60, 0.04), transparent 38%),
    linear-gradient(to right, rgba(24, 34, 44, 0.025) 1px, transparent 1px),
    linear-gradient(to bottom, rgba(24, 34, 44, 0.025) 1px, transparent 1px);
  background-size: 100% 100%, 100% 100%, 36px 36px, 36px 36px;
  display: flex;
  min-height: 100dvh;
  line-height: 1.6;
}
.ve-nav {
  position: sticky;
  top: 0;
  height: 100dvh;
  width: 264px;
  flex-shrink: 0;
  overflow-y: auto;
  padding: 2rem 1.15rem;
  border-right: 1px solid var(--border);
  background: rgba(251, 250, 247, 0.94);
  backdrop-filter: blur(10px);
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 1.5rem;
}
.ve-nav-brand { padding: 0 0.5rem 1rem; border-bottom: 1px solid var(--border); }
.ve-nav-kicker {
  font-family: var(--font-mono);
  font-size: 0.68rem;
  text-transform: uppercase;
  letter-spacing: 0.09em;
  color: var(--ice);
  font-weight: 600;
  display: block;
  margin-bottom: 0.25rem;
}
.ve-nav-title {
  font-family: var(--font-serif);
  font-size: 1.32rem;
  line-height: 1.18;
  color: var(--text);
}
.ve-nav-list {
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
  margin-top: 1rem;
}
.ve-nav-link {
  display: flex;
  align-items: center;
  gap: 0.55rem;
  padding: 0.48rem 0.7rem;
  border-radius: var(--radius-sm);
  color: var(--text-secondary);
  text-decoration: none;
  font-size: 0.85rem;
  font-weight: 500;
  transition: background 0.15s ease, color 0.15s ease;
}
.ve-nav-link:hover { background: var(--bg-recessed); color: var(--text); }
.ve-nav-link.active { background: var(--ice-soft); color: var(--ice); font-weight: 600; }
.ve-nav-num { font-family: var(--font-mono); font-size: 0.72rem; opacity: 0.75; }
.nav-count {
  margin-left: auto;
  font-family: var(--font-mono);
  font-size: 0.7rem;
  padding: 0.08rem 0.42rem;
  border-radius: 999px;
  background: var(--bg-recessed);
  color: var(--text-dim);
}
.ve-nav-meta {
  padding: 0.85rem;
  border-radius: var(--radius-sm);
  background: var(--bg-recessed);
  border: 1px solid var(--border);
  font-size: 0.76rem;
  color: var(--text-secondary);
}
.ve-nav-meta strong {
  display: block;
  font-family: var(--font-mono);
  font-size: 0.73rem;
  color: var(--text);
  margin-bottom: 0.25rem;
}
.ve-nav-actions { display: flex; flex-direction: column; gap: 0.45rem; margin-top: 0.65rem; }
.ve-nav-map-btn, .ve-nav-audit-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 0.42rem 0.65rem;
  border-radius: var(--radius-sm);
  text-decoration: none;
  font-size: 0.76rem;
  font-weight: 600;
}
.ve-nav-map-btn { background: var(--ice); color: #ffffff; }
.ve-nav-map-btn:hover { background: var(--slate-deep); }
.ve-nav-audit-btn {
  background: var(--surface);
  color: var(--ice);
  border: 1px solid var(--border-strong);
}
.ve-nav-audit-btn:hover { border-color: var(--ice); }
.ve-main {
  flex: 1;
  min-width: 0;
  max-width: 1180px;
  margin: 0 auto;
  padding: 2.5rem 3rem 4rem;
}
.ve-section { scroll-margin-top: 1.5rem; margin-bottom: 2.6rem; }
.section-eyebrow {
  font-family: var(--font-mono);
  font-size: 0.74rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--ice);
  margin-bottom: 0.3rem;
  display: block;
}
.section-heading {
  font-family: var(--font-serif);
  font-size: clamp(1.65rem, 2.4vw, 2.1rem);
  font-weight: 400;
  line-height: 1.18;
  margin-bottom: 0.4rem;
}
.section-lead {
  color: var(--text-secondary);
  font-size: 0.93rem;
  max-width: 78ch;
  margin-bottom: 1.1rem;
}
.hero-banner {
  background: var(--surface);
  border: 1px solid var(--border);
  border-top: 4px solid var(--ice);
  border-radius: var(--radius-lg);
  padding: 2rem 2.25rem;
  box-shadow: var(--shadow-md);
  margin-bottom: 1.35rem;
}
.hero-meta-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem;
  margin-bottom: 0.95rem;
}
.meta-pill {
  font-family: var(--font-mono);
  font-size: 0.72rem;
  padding: 0.22rem 0.6rem;
  border-radius: 999px;
  background: var(--bg);
  border: 1px solid var(--border);
  color: var(--text-secondary);
}
.meta-pill--accent {
  background: var(--ice-soft);
  border-color: rgba(3, 105, 161, 0.25);
  color: var(--ice);
  font-weight: 600;
}
.hero-title {
  font-family: var(--font-serif);
  font-size: clamp(1.95rem, 3.2vw, 2.75rem);
  font-weight: 400;
  line-height: 1.1;
  margin-bottom: 0.7rem;
}
.hero-question { font-size: 0.9rem; color: var(--text-dim); margin-bottom: 0.7rem; }
.hero-subtitle { font-size: 1rem; color: var(--text-secondary); max-width: 78ch; }
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
  gap: 1.05rem;
}
.ve-kpi {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 1.2rem 1.3rem;
  box-shadow: var(--shadow-sm);
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}
.ve-kpi--ice { border-left: 3px solid var(--ice); }
.ve-kpi--retreat { border-left: 3px solid var(--retreat); }
.ve-kpi--amber { border-left: 3px solid var(--amber); }
.ve-kpi--sage { border-left: 3px solid var(--sage); }
.kpi-label {
  font-size: 0.75rem;
  font-weight: 600;
  color: var(--text-secondary);
  text-transform: uppercase;
  letter-spacing: 0.04em;
}
.kpi-value-row { display: flex; align-items: baseline; gap: 0.45rem; margin: 0.45rem 0 0.28rem; }
.kpi-value {
  font-family: var(--font-mono);
  font-size: 1.65rem;
  font-weight: 600;
  letter-spacing: -0.02em;
  font-variant-numeric: tabular-nums;
}
.kpi-value--warm { color: var(--retreat-warm); }
.kpi-value--ice { color: var(--ice); }
.kpi-value--sage { color: var(--sage); }
.kpi-unit { font-family: var(--font-mono); font-size: 0.78rem; color: var(--text-dim); }
.kpi-sub { font-size: 0.8rem; color: var(--text-secondary); line-height: 1.4; }
.featured-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 1.05rem;
}
.featured-card {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 0.55rem;
  padding: 1.25rem 1.35rem;
  background: var(--surface);
  border: 1px solid var(--border);
  border-top: 3px solid var(--ice);
  border-radius: var(--radius);
  text-decoration: none;
  color: var(--text);
  box-shadow: var(--shadow-sm);
  transition: transform 0.14s ease, border-color 0.14s ease, box-shadow 0.14s ease;
}
.featured-card:hover {
  transform: translateY(-2px);
  border-color: var(--ice);
  box-shadow: var(--shadow-md);
}
.ve-featured--primary { border-top-color: var(--ice); }
.ve-featured--sage { border-top-color: var(--sage); }
.ve-featured--amber { border-top-color: var(--amber); }
.featured-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
}
.featured-name {
  font-family: var(--font-serif);
  font-size: 1.32rem;
  line-height: 1.2;
  color: var(--text);
  word-break: break-word;
}
.featured-desc { font-size: 0.84rem; color: var(--text-secondary); line-height: 1.45; }
.featured-meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  padding-top: 0.55rem;
  border-top: 1px dashed var(--border);
  font-size: 0.76rem;
  color: var(--ice);
  font-weight: 600;
}
.filter-toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.85rem;
  padding: 0.95rem 1.15rem;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  box-shadow: var(--shadow-sm);
}
.filter-pills { display: flex; flex-wrap: wrap; gap: 0.42rem; }
.filter-pill {
  border: 1px solid var(--border);
  background: var(--surface-alt);
  color: var(--text-secondary);
  padding: 0.32rem 0.72rem;
  border-radius: 999px;
  font-family: var(--font-body);
  font-size: 0.79rem;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.12s ease, color 0.12s ease, border-color 0.12s ease;
}
.filter-pill:hover { border-color: var(--ice); color: var(--ice); }
.filter-pill.active { background: var(--ice); color: #ffffff; border-color: var(--ice); }
.search-wrap { display: flex; align-items: center; gap: 0.6rem; flex: 1; min-width: 240px; }
.search-input {
  flex: 1;
  padding: 0.42rem 0.75rem;
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-sm);
  background: var(--surface-alt);
  color: var(--text);
  font-family: var(--font-body);
  font-size: 0.84rem;
}
.search-input:focus { outline: 2px solid var(--ice-soft); border-color: var(--ice); }
.search-count {
  font-family: var(--font-mono);
  font-size: 0.75rem;
  color: var(--text-dim);
  white-space: nowrap;
}
.cat-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 1rem;
  flex-wrap: wrap;
}
.table-wrapper {
  width: 100%;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  overflow-x: auto;
  box-shadow: var(--shadow-sm);
}
table { width: 100%; min-width: 680px; border-collapse: collapse; font-size: 0.84rem; }
thead th {
  background: var(--thead-bg);
  border-bottom: 2px solid var(--border-strong);
  padding: 0.68rem 0.9rem;
  text-align: left;
  font-weight: 600;
  font-size: 0.72rem;
  text-transform: uppercase;
  letter-spacing: 0.045em;
  color: var(--text-secondary);
  white-space: nowrap;
}
thead th.num { text-align: right; }
tbody tr { background: var(--surface); border-bottom: 1px solid var(--border); }
tbody tr:nth-child(even) { background: var(--surface-alt); }
tbody tr:hover { background: var(--row-hover); }
tbody td { padding: 0.62rem 0.9rem; vertical-align: top; }
tbody td.num {
  text-align: right;
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
  font-size: 0.78rem;
  white-space: nowrap;
  color: var(--text-secondary);
}
.asset-link {
  font-family: var(--font-mono);
  font-size: 0.82rem;
  font-weight: 600;
  color: var(--ice);
  text-decoration: none;
  display: block;
  word-break: break-all;
}
.asset-link:hover { text-decoration: underline; }
.metric-code { font-family: var(--font-mono); font-size: 0.72rem; color: var(--text-dim); }
.ext-pill {
  font-family: var(--font-mono);
  font-size: 0.7rem;
  font-weight: 600;
  padding: 0.14rem 0.45rem;
  border-radius: 4px;
  background: var(--bg-recessed);
  border: 1px solid var(--border);
  color: var(--text-secondary);
  white-space: nowrap;
}
.role-label { font-weight: 600; color: var(--text); white-space: nowrap; }
.desc-cell { color: var(--text-secondary); max-width: 42ch; }
details.inline-preview { margin-top: 0.35rem; }
details.inline-preview summary {
  font-family: var(--font-mono);
  font-size: 0.72rem;
  color: var(--ice);
  cursor: pointer;
}
details.inline-preview img {
  margin-top: 0.45rem;
  max-width: 280px;
  max-height: 180px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border);
  display: block;
}
code {
  font-family: var(--font-mono);
  font-size: 0.77rem;
  background: var(--bg-recessed);
  border: 1px solid var(--border);
  padding: 0.08rem 0.35rem;
  border-radius: 4px;
}
.badge {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  font-size: 0.73rem;
  font-weight: 600;
  padding: 0.18rem 0.55rem;
  border-radius: 999px;
  white-space: nowrap;
}
.badge__dot { width: 7px; height: 7px; border-radius: 50%; display: inline-block; }
.badge--robust { color: var(--sage); background: var(--sage-soft); }
.badge--robust .badge__dot { background: var(--sage); }
.badge--moderate { color: var(--amber); background: var(--amber-soft); }
.badge--moderate .badge__dot { background: var(--amber); }
.badge--retreat { color: var(--retreat); background: var(--retreat-soft); }
.badge--retreat .badge__dot { background: var(--retreat); }
.badge--ice { color: var(--ice); background: var(--ice-soft); }
.badge--ice .badge__dot { background: var(--ice); }
.ve-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 1.25rem 1.35rem;
  box-shadow: var(--shadow-sm);
  margin-top: 1rem;
}
details.ve-details {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  overflow: hidden;
  box-shadow: var(--shadow-sm);
}
details.ve-details summary {
  padding: 0.85rem 1.15rem;
  font-weight: 600;
  font-size: 0.87rem;
  cursor: pointer;
  background: var(--surface-alt);
  display: flex;
  align-items: center;
  justify-content: space-between;
  list-style: none;
}
details.ve-details summary::-webkit-details-marker { display: none; }
details.ve-details summary::after {
  content: '+ Expand';
  font-family: var(--font-mono);
  font-size: 0.74rem;
  color: var(--ice);
}
details.ve-details[open] summary { border-bottom: 1px solid var(--border); }
details.ve-details[open] summary::after { content: '- Collapse'; }
.details-body { padding: 1.15rem; }
pre.ve-code {
  background: var(--code-bg);
  color: var(--code-fg);
  padding: 1.1rem 1.3rem;
  border-radius: var(--radius-sm);
  font-family: var(--font-mono);
  font-size: 0.79rem;
  line-height: 1.55;
  overflow-x: auto;
}
.artifact-list {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
  gap: 0.85rem;
}
.artifact-link {
  display: block;
  padding: 0.9rem 1rem;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  text-decoration: none;
  color: var(--text);
  transition: border-color 0.15s ease, transform 0.15s ease;
}
.artifact-link:hover { border-color: var(--ice); transform: translateY(-1px); }
.artifact-link strong {
  font-family: var(--font-mono);
  font-size: 0.8rem;
  color: var(--ice);
  display: block;
  margin-bottom: 0.2rem;
}
.artifact-link span { font-size: 0.79rem; color: var(--text-secondary); }
.muted { color: var(--text-dim); font-size: 0.86rem; }
.ve-footer {
  margin-top: 2rem;
  padding-top: 1.25rem;
  border-top: 1px solid var(--border);
  font-size: 0.8rem;
  color: var(--text-dim);
  text-align: center;
}
@media (max-width: 1080px) {
  .ve-main { padding: 2rem 1.5rem 3rem; }
}
@media (max-width: 860px) {
  body { flex-direction: column; }
  .ve-nav {
    height: auto;
    width: 100%;
    padding: 0.55rem 0.75rem;
    border-right: none;
    border-bottom: 1px solid var(--border);
    z-index: 100;
  }
  .ve-nav-brand, .ve-nav-meta { display: none; }
  .ve-nav-list { flex-direction: row; overflow-x: auto; margin-top: 0; gap: 0.35rem; }
  .ve-nav-link { white-space: nowrap; border-radius: 999px; font-size: 0.78rem; }
  .ve-main { padding: 1.4rem 1rem 2.5rem; }
  .hero-banner { padding: 1.4rem; }
}
"""
