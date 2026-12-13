"""Pydantic data contracts for question-specific GeoSTARS scientific HTML reports."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

KPIAccent = Literal["primary", "alert", "warn", "robust"]
BadgeTone = Literal["robust", "moderate", "alert", "ice"]


class KPIItem(BaseModel):
    """Single hero KPI answer card displayed in Section 01."""

    model_config = ConfigDict(extra="allow")

    label: str = Field(..., min_length=1)
    value: str = Field(..., min_length=1)
    unit: str = ""
    subtitle: str = ""
    sensitivity_range: str = ""
    accent: KPIAccent = "primary"
    explanation: str = ""


class ChartDataset(BaseModel):
    """Single series within a Chart.js line or bar visualization."""

    model_config = ConfigDict(extra="allow")

    label: str = Field(..., min_length=1)
    data: list[float | None] = Field(default_factory=list)
    color: str = ""
    dashed: bool = False
    fill: bool = False
    y_axis_id: str | None = None


class ChartSpec(BaseModel):
    """Declarative Chart.js visualization specification."""

    model_config = ConfigDict(extra="allow")

    title: str = Field(..., min_length=1)
    subtitle: str = ""
    badge: str = ""
    badge_tone: BadgeTone = "ice"
    chart_type: Literal["line", "bar"] = "bar"
    labels: list[str] = Field(default_factory=list)
    datasets: list[ChartDataset] = Field(default_factory=list)
    y_axis_label: str = ""
    y_min: float | None = None
    y_max: float | None = None
    y_right_label: str = ""
    y_right_min: float | None = None
    y_right_max: float | None = None
    explanation: str = ""


class BreakdownTable(BaseModel):
    """Optional question-specific structured breakdown table in Section 02."""

    model_config = ConfigDict(extra="allow")

    title: str = ""
    columns: list[str] = Field(default_factory=list)
    numeric_columns: list[int] = Field(default_factory=list)
    rows: list[list[str]] = Field(default_factory=list)
    footer_left: str = ""
    footer_right: str = ""
    explanation: str = ""


class MethodologyNote(BaseModel):
    """Concise methodological rationale card rendered under the validated DAG."""

    model_config = ConfigDict(extra="allow")

    title: str = Field(..., min_length=1)
    body: str = Field(..., min_length=1)
    explanation: str = ""


class CaveatItem(BaseModel):
    """Domain caveat, assumption, or validation finding surfaced in Section 05."""

    model_config = ConfigDict(extra="allow")

    title: str = Field(..., min_length=1)
    badge: str = "Caveat"
    badge_tone: BadgeTone = "moderate"
    body: str = Field(..., min_length=1)
    interpretation: str = ""
    check_ids: list[str] = Field(default_factory=list)
    explanation: str = ""


class ArtifactItem(BaseModel):
    """Linked workspace file card in Section 06 (and sidebar map shortcut if ``is_map``)."""

    model_config = ConfigDict(extra="allow")

    title: str = Field(..., min_length=1)
    href: str = Field(..., min_length=1)
    description: str = ""
    is_map: bool = False
    is_sensitivity_plot: bool = False
    explanation: str = ""


class QuestionBrief(BaseModel):
    """Host-agent-authored narrative and visual brief for ``question_report.html``."""

    model_config = ConfigDict(extra="allow")

    title: str = ""
    kicker: str = "GeoSTARS EO Analysis Report"
    executive_summary: str = ""
    metadata_pills: list[str] = Field(default_factory=list)
    sidebar_summary_title: str = ""
    sidebar_summary_body: str = ""
    kpis: list[KPIItem] = Field(default_factory=list)
    breakdown_lead: str = ""
    charts: list[ChartSpec] = Field(default_factory=list)
    breakdown_tables: list[BreakdownTable] = Field(default_factory=list)
    dag_lead: str = ""
    methodology_notes: list[MethodologyNote] = Field(default_factory=list)
    sensitivity_lead: str = ""
    caveats_lead: str = ""
    caveats: list[CaveatItem] = Field(default_factory=list)
    artifacts_lead: str = ""
    artifacts: list[ArtifactItem] = Field(default_factory=list)


def load_question_brief(path: Path) -> QuestionBrief:
    """Load and validate a ``QuestionBrief`` JSON file."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"Question brief '{path}' must contain a JSON object.")
    return QuestionBrief.model_validate(raw)


def load_sensitivity_sweep(path: Path) -> dict[str, Any]:
    """Load a ``geostars-gee-analysis`` ``sensitivity_results.json`` payload."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"Sensitivity sweep file '{path}' must contain a JSON object.")
    return raw
