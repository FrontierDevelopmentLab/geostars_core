"""Persistent live validation state model and atomic JSON storage."""

from __future__ import annotations

import contextlib
import json
import os
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field

from geostars_core.validation import (
    VALIDATION_STEP_ORDER,
    ComponentResult,
    CorrectionEvent,
    ValidationMode,
    ValidationPipelineResult,
    ValidationStatus,
    aggregate_component_status,
    extract_mermaid_block,
    infer_validation_mode,
    resolve_mode_steps,
)

StepRunState = Literal["pending", "running", "completed"]
PipelineRunStatus = Literal["running", "completed"]

STEP_DESCRIPTIONS: dict[str, dict[str, str]] = {
    "integrity": {
        "title": "DAG Integrity",
        "server": "geostars-integrity",
        "summary": (
            "Structural Mermaid DAG checks (acyclicity, connectivity, roots, leaves, INT-07)."
        ),
    },
    "sanity": {
        "title": "EO Sanity & GEE Availability",
        "server": "geostars-sanity",
        "summary": (
            "EO domain scope (SAN-01), GEE STAC dataset/band checks, and imagery availability."
        ),
    },
    "compatibility": {
        "title": "Scientific Compatibility",
        "server": "geostars-compatibility",
        "summary": (
            "Dataset appropriateness, operation ordering, missing preprocessing, domain coherence."
        ),
    },
    "formulas": {
        "title": "Formulas, Units & Arithmetic",
        "server": "geostars-formulas",
        "summary": (
            "Spectral index definitions, code bands, unit conversions, and inline arithmetic."
        ),
    },
    "replication": {
        "title": "Independent GEE Replication",
        "server": "geostars-replication",
        "summary": (
            "Independent GEE re-execution, ground-truth tolerances, and REP-02..06 truth table."
        ),
    },
    "factuality": {
        "title": "Code & Pipeline Factuality",
        "server": "geostars-factuality",
        "summary": (
            "Static code risk scan plus FAC-01 logical error and FAC-02 weak-point inspection."
        ),
    },
    "sensitivity": {
        "title": "Perturbation Sensitivity",
        "server": "geostars-sensitivity",
        "summary": (
            "4-axis DAG perturbations (temporal, spatial, threshold, dataset), bounds & CV."
        ),
    },
    "litwebreview": {
        "title": "Literature & Web Review",
        "server": "geostars-litwebreview",
        "summary": (
            "External cross-check against journals, arXiv, agencies, scientific communities, "
            "news, and prior validation outcomes."
        ),
    },
    "claims": {
        "title": "Claims & Physical Bounds",
        "server": "geostars-claims",
        "summary": (
            "Atomic numeric/unit claim extraction, internal consistency, EO physical bounds, "
            "and spatiotemporal scope completeness (CLM-01..04)."
        ),
    },
    "citations": {
        "title": "Citation Verification",
        "server": "geostars-citations",
        "summary": (
            "DOI, arXiv ID, and URL extraction plus CrossRef/OpenAlex/arXiv/HTTP existence "
            "and metadata integrity verification (CIT-01..04)."
        ),
    },
    "entailment": {
        "title": "Claim-to-Source Entailment",
        "server": "geostars-citations",
        "summary": (
            "Audits whether cited sources actually support attributed claims without scope "
            "drift or misattribution (ENT-01..04)."
        ),
    },
    "physics": {
        "title": "EO Mission & Sensor Physics",
        "server": "geostars-claims",
        "summary": (
            "Verifies EO satellite operational timeframes, sensor modalities, spectral bands, "
            "and native spatial resolutions against EO_MISSION_CATALOG (PHY-01..04)."
        ),
    },
    "calibration": {
        "title": "Epistemic Calibration",
        "server": "geostars-claims",
        "summary": (
            "Evaluates uncertainty disclosure, caveat transparency, and abstention "
            "appropriateness against prior step outcomes (CAL-01..04)."
        ),
    },
    "tool_trace": {
        "title": "Tool-Trace Grounding",
        "server": "geostars-grounding",
        "summary": (
            "Audits tool selection, coordinate/date parameter sanity, payload-to-prose "
            "faithfulness, and silent tool-failure masking (TLC-01..04)."
        ),
    },
    "oracle": {
        "title": "Independent GEE Oracle Cross-Check",
        "server": "geostars-grounding",
        "summary": (
            "Optional independent satellite measurement via geostars-gee-analysis to empirically "
            "triangulate a non-code EO claim (ORC-01..03)."
        ),
    },
}


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.now(tz=UTC).replace(microsecond=0).isoformat()


def _find_non_root_owner(start: Path) -> tuple[int, int] | None:
    """Walk up from ``start`` to find the first non-root UID/GID (e.g. bind-mounted host dir)."""
    current = start.resolve()
    while True:
        with contextlib.suppress(OSError):
            st = current.stat()
            if st.st_uid != 0 or st.st_gid != 0:
                return st.st_uid, st.st_gid
        if current.parent == current:
            return None
        current = current.parent


def ensure_host_writable_dir(directory: Path) -> None:
    """Create ``directory`` and align ownership with host mount when running as root in Docker."""
    resolved = directory.resolve()
    missing: list[Path] = []
    probe = resolved
    while not probe.exists() and probe.parent != probe:
        missing.append(probe)
        probe = probe.parent
    resolved.mkdir(parents=True, exist_ok=True)
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        owner = _find_non_root_owner(probe)
        if owner is not None:
            for created in reversed(missing):
                with contextlib.suppress(OSError):
                    os.chown(created, owner[0], owner[1])


def atomic_write_text(path: Path, content: str) -> None:
    """Atomically write UTF-8 text via a temporary sibling file and ``os.replace``."""
    ensure_host_writable_dir(path.parent)
    fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=".valreport_", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
        # Ensure host browsers/users can read and manage files created inside root containers.
        os.chmod(tmp_name, 0o644)
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            owner = _find_non_root_owner(path.parent)
            if owner is not None:
                with contextlib.suppress(OSError):
                    os.chown(tmp_name, owner[0], owner[1])
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


class StepExecutionState(BaseModel):
    """Live progress and recorded outcome for one of the 7 validation steps."""

    step: str
    order: int
    title: str
    server: str
    description: str
    run_state: StepRunState = "pending"
    status: ValidationStatus | None = None
    started_at: str | None = None
    finished_at: str | None = None
    duration_seconds: float | None = None
    note: str = ""
    result: ComponentResult | None = None


class LiveValidationState(BaseModel):
    """Mutable progress state serialized to ``validation_state.json`` between steps."""

    question_id: str = Field(..., min_length=1)
    question: str
    mode: ValidationMode = ValidationMode.GEE_PIPELINE
    mode_reason: str = ""
    include_oracle: bool = False
    step_order: list[str] = Field(default_factory=lambda: list(VALIDATION_STEP_ORDER))
    run_status: PipelineRunStatus = "running"
    refresh_seconds: int = Field(default=3, ge=0, le=300)
    created_at: str = Field(default_factory=utc_now_iso)
    updated_at: str = Field(default_factory=utc_now_iso)
    completed_at: str | None = None
    original_graph: str | None = None
    final_graph: str | None = None
    code: str | None = None
    answer_text: str | None = None
    ground_truth: dict[str, Any] | None = None
    tool_trace: list[dict[str, Any]] | None = None
    sources_input: list[dict[str, Any]] | None = None
    steps: dict[str, StepExecutionState] = Field(default_factory=dict)
    corrections_applied: list[str] = Field(default_factory=list)
    correction_timeline: list[CorrectionEvent] = Field(default_factory=list)
    summary: str = ""
    overall_status: ValidationStatus | None = None
    question_report_href: str | None = None
    index_href: str | None = None
    index_root_rel: str = "."
    metadata: dict[str, Any] = Field(default_factory=dict)

    @classmethod
    def create_initial(
        cls,
        *,
        question_id: str,
        question: str,
        mode: ValidationMode | str = ValidationMode.GEE_PIPELINE,
        include_oracle: bool = False,
        graph_raw: str | None = None,
        code: str | None = None,
        answer_text: str | None = None,
        ground_truth: dict[str, Any] | None = None,
        tool_trace: list[dict[str, Any]] | None = None,
        sources_input: list[dict[str, Any]] | None = None,
        refresh_seconds: int = 3,
        metadata: dict[str, Any] | None = None,
    ) -> LiveValidationState:
        """Create a fresh live validation state with mode-appropriate steps initialized pending."""
        cleaned_graph = graph_raw.strip() if graph_raw and graph_raw.strip() else None
        if cleaned_graph is None and answer_text:
            cleaned_graph = extract_mermaid_block(answer_text)
        cleaned_code = code.strip() if code and code.strip() else None
        cleaned_answer = answer_text.strip() if answer_text and answer_text.strip() else None

        mode_str = str(mode.value if isinstance(mode, ValidationMode) else mode).strip().lower()
        if mode_str == "auto":
            resolved_mode, mode_reason = infer_validation_mode(
                has_code=bool(cleaned_code),
                has_graph=bool(cleaned_graph),
                has_tool_trace=bool(tool_trace),
                has_sources=bool(sources_input),
                answer_text=cleaned_answer,
            )
        else:
            resolved_mode = ValidationMode(mode_str)
            mode_reason = f"Explicitly selected validation mode '{resolved_mode.value}'."

        active_steps = list(
            resolve_mode_steps(
                resolved_mode,
                has_graph=bool(cleaned_graph),
                include_oracle=include_oracle,
            )
        )
        steps: dict[str, StepExecutionState] = {}
        for idx, step_name in enumerate(active_steps, start=1):
            info = STEP_DESCRIPTIONS[step_name]
            steps[step_name] = StepExecutionState(
                step=step_name,
                order=idx,
                title=info["title"],
                server=info["server"],
                description=info["summary"],
            )

        return cls(
            question_id=question_id,
            question=question.strip(),
            mode=resolved_mode,
            mode_reason=mode_reason,
            include_oracle=bool(include_oracle),
            step_order=active_steps,
            refresh_seconds=refresh_seconds,
            original_graph=cleaned_graph,
            final_graph=cleaned_graph,
            code=cleaned_code,
            answer_text=cleaned_answer,
            ground_truth=ground_truth,
            tool_trace=tool_trace,
            sources_input=sources_input,
            steps=steps,
            metadata=dict(metadata) if metadata else {},
        )

    def ordered_steps(self) -> list[StepExecutionState]:
        """Return active step states in strict profile execution order."""
        if self.step_order:
            return [self.steps[name] for name in self.step_order if name in self.steps]
        return [self.steps[name] for name in VALIDATION_STEP_ORDER if name in self.steps]

    def current_overall_status(self) -> ValidationStatus:
        """Compute current worst status across completed steps."""
        completed = [s.result for s in self.ordered_steps() if s.result is not None]
        if not completed:
            return ValidationStatus.SKIP
        return aggregate_component_status(completed)

    def start_step(self, step: str, *, note: str = "") -> StepExecutionState:
        """Mark a step as running and update timestamps."""
        st = self._require_step(step)
        now = utc_now_iso()
        st.run_state = "running"
        st.started_at = now
        st.finished_at = None
        st.duration_seconds = None
        if note:
            st.note = note
        self.updated_at = now
        return st

    def finish_step(
        self,
        step: str,
        result: ComponentResult,
        *,
        corrected_graph: str | None = None,
        note: str = "",
    ) -> StepExecutionState:
        """Record a completed ComponentResult for ``step`` and update timestamps."""
        st = self._require_step(step)
        now = utc_now_iso()
        if st.started_at is None:
            st.started_at = now
        st.run_state = "completed"
        st.status = result.status
        st.finished_at = now
        st.duration_seconds = _elapsed_seconds(st.started_at, now)
        st.result = result
        if note:
            st.note = note
        if corrected_graph and corrected_graph.strip():
            self.final_graph = corrected_graph.strip()
        if result.corrections:
            for item in result.corrections:
                if item not in self.corrections_applied:
                    self.corrections_applied.append(item)
        self.overall_status = self.current_overall_status()
        self.updated_at = now
        return st

    def skip_step(self, step: str, *, reason: str = "") -> StepExecutionState:
        """Record a skipped outcome for ``step``."""
        result = ComponentResult.skip(step, reason)
        return self.finish_step(step, result, note=reason)

    def record_correction(
        self,
        *,
        step: str,
        round_number: int,
        issues: str,
        outcome: str,
        corrected_graph: str | None = None,
    ) -> CorrectionEvent:
        """Append a correction round event and optionally update ``final_graph``."""
        self._require_step(step)
        now = utc_now_iso()
        event = CorrectionEvent(
            round=round_number,
            checker=step,
            issues=issues.strip(),
            outcome=outcome.strip(),
            timestamp=now,
        )
        self.correction_timeline.append(event)
        if issues.strip():
            label = f"Round {round_number} ({step}): {issues.strip()}"
            if label not in self.corrections_applied:
                self.corrections_applied.append(label)
        if corrected_graph and corrected_graph.strip():
            self.final_graph = corrected_graph.strip()
        self.updated_at = now
        return event

    def finalize(self, *, summary: str = "") -> ValidationPipelineResult:
        """Mark the validation run completed and assemble ``ValidationPipelineResult``."""
        now = utc_now_iso()
        for st in self.ordered_steps():
            if st.result is None:
                st.result = ComponentResult.skip(st.step, "Not executed before finalization.")
                st.status = ValidationStatus.SKIP
                st.run_state = "completed"
                st.finished_at = now

        self.run_status = "completed"
        self.completed_at = now
        self.updated_at = now
        self.overall_status = self.current_overall_status()
        if summary.strip():
            self.summary = summary.strip()
        return self.to_pipeline_result()

    def to_pipeline_result(self) -> ValidationPipelineResult:
        """Convert current state to the canonical ``ValidationPipelineResult`` model."""
        components = [
            st.result if st.result is not None else ComponentResult.skip(st.step, "Pending")
            for st in self.ordered_steps()
        ]
        overall = aggregate_component_status(components)
        return ValidationPipelineResult(
            question_id=self.question_id,
            question=self.question,
            mode=self.mode.value,
            overall_status=overall,
            components=components,
            corrections_applied=list(self.corrections_applied),
            original_graph=self.original_graph,
            final_graph=self.final_graph,
            correction_timeline=list(self.correction_timeline),
            summary=self.summary,
            metadata={
                **self.metadata,
                "mode": self.mode.value,
                "mode_reason": self.mode_reason,
                "include_oracle": self.include_oracle,
                "step_order": list(self.step_order),
                "created_at": self.created_at,
                "updated_at": self.updated_at,
                "completed_at": self.completed_at,
            },
        )

    def resolve_index_root(self, state_path: Path) -> Path:
        """Resolve the top-level directory indexed by ``index.html`` relative to ``state_path``."""
        return (state_path.resolve().parent / (self.index_root_rel or ".")).resolve()

    def save(self, path: Path) -> None:
        """Persist state JSON atomically to ``path``."""
        atomic_write_text(path, self.model_dump_json(indent=2) + "\n")

    @classmethod
    def load(cls, path: Path) -> LiveValidationState:
        """Load state JSON from ``path``."""
        return cls.model_validate_json(path.read_text(encoding="utf-8"))

    def _require_step(self, step: str) -> StepExecutionState:
        if step not in self.steps:
            valid = ", ".join(self.step_order or list(VALIDATION_STEP_ORDER))
            raise ValueError(
                f"Step {step!r} is not active in mode '{self.mode.value}'. "
                f"Expected one of: {valid}."
            )
        return self.steps[step]


def load_question_record(record_path: Path) -> dict[str, Any]:
    """Extract question, Mermaid DAG, GEE code, and answer from a geostars-gee-analysis record."""
    raw = json.loads(record_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"Question record '{record_path}' must be a JSON object.")

    question_id = str(raw.get("question_id") or record_path.stem)
    question = str(raw.get("question") or "")
    graph = raw.get("abstract_graph") or raw.get("graph") or raw.get("mermaid_graph")
    code = raw.get("python_code") or raw.get("code") or raw.get("javascript")
    answer = raw.get("python_code_result") or raw.get("answer") or raw.get("response_text")
    ground_truth = raw.get("ground_truth")
    if ground_truth is None and isinstance(raw.get("reference_refined_question"), dict):
        ref = raw["reference_refined_question"]
        if "final_qa" in ref or "steps" in ref:
            ground_truth = {
                "steps": ref.get("steps", []),
                "final_qa": ref.get("final_qa", {}),
            }

    return {
        "question_id": question_id,
        "question": question,
        "graph_raw": str(graph) if isinstance(graph, str) and graph.strip() else None,
        "code": str(code) if isinstance(code, str) and code.strip() else None,
        "answer_text": str(answer) if isinstance(answer, str) and answer.strip() else None,
        "ground_truth": ground_truth if isinstance(ground_truth, dict) else None,
    }


def _elapsed_seconds(start_iso: str, end_iso: str) -> float | None:
    try:
        start_dt = datetime.fromisoformat(start_iso)
        end_dt = datetime.fromisoformat(end_iso)
        return max(0.0, round((end_dt - start_dt).total_seconds(), 2))
    except Exception:
        return None
