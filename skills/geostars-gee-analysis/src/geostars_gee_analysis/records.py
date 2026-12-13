"""Persistent QuestionRecord JSON artifacts for downstream pipelines & validation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class QuestionRecordModel(BaseModel):
    """Structured JSON artifact capturing a full EO question workflow."""

    model_config = ConfigDict(extra="allow")

    question: str = Field(..., min_length=1)
    datasets_plan: list[dict[str, Any]] = Field(default_factory=list)
    abstract_graph: str | None = None
    abstract_graph_explanation: str | None = None
    reasoning_steps: str | None = None
    python_code: str | None = None
    python_code_status: str = "not_run"
    python_code_result: str | None = None
    parsed_results: list[dict[str, Any]] = Field(default_factory=list)
    python_code_error: str | None = None
    python_code_fix_history: list[dict[str, Any]] = Field(default_factory=list)
    factuality_issues: list[dict[str, Any]] = Field(default_factory=list)
    sensitivity_summary: dict[str, Any] | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


def init_record(
    record_path: Path,
    question: str,
    *,
    datasets_plan: list[dict[str, Any]] | None = None,
    overwrite: bool = False,
) -> QuestionRecordModel:
    """Create and persist a new ``QuestionRecordModel`` at ``record_path``."""
    if record_path.exists() and not overwrite:
        raise FileExistsError(f"Record file already exists: {record_path}")
    record = QuestionRecordModel(
        question=question.strip(),
        datasets_plan=datasets_plan or [],
    )
    save_record(record_path, record)
    return record


def load_record(record_path: Path) -> QuestionRecordModel:
    """Load a persisted ``QuestionRecordModel`` from JSON."""
    if not record_path.is_file():
        raise FileNotFoundError(f"Record file not found: {record_path}")
    raw = json.loads(record_path.read_text(encoding="utf-8"))
    return QuestionRecordModel.model_validate(raw)


def save_record(record_path: Path, record: QuestionRecordModel) -> None:
    """Save a ``QuestionRecordModel`` as formatted JSON."""
    record_path.parent.mkdir(parents=True, exist_ok=True)
    record_path.write_text(
        json.dumps(record.model_dump(mode="json"), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def update_record(record_path: Path, updates: dict[str, Any]) -> QuestionRecordModel:
    """Merge non-None updates into an existing ``QuestionRecordModel`` and save."""
    record = load_record(record_path)
    merged = record.model_dump(mode="python")
    for key, value in updates.items():
        if value is not None:
            merged[key] = value
    updated = QuestionRecordModel.model_validate(merged)
    save_record(record_path, updated)
    return updated
