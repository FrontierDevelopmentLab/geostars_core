"""Pydantic v2 contracts for the GeoSTARS EOQA benchmarking framework."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any, Literal, NamedTuple
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator


class BenchmarkTrack(StrEnum):
    """Paired modality comparison tracks."""

    TRACK1_FINETUNED = "track1_finetuned"
    TRACK2_RAG = "track2_rag"
    TRACK3_AGENTIC = "track3_agentic"
    TRACK4_GEECODEGEN = "track4_geecodegen"
    TRACK5_EVOLUTION = "track5_evolution"


class TrackMatchup(NamedTuple):
    """Named head-to-head arm matchup within a benchmark track."""

    matchup_id: str
    track: BenchmarkTrack
    eve_arm: str
    peer_arm: str


class ArmModality(StrEnum):
    """Execution modality of a benchmark arm."""

    PARAMETRIC_LLM = "parametric_llm"
    RETRIEVAL_ONLY = "retrieval_only"
    RAG = "rag"
    AGENTIC = "agentic"
    GEE_EXECUTION = "gee_execution"
    GEE_CODEGEN = "gee_codegen"
    LITWEBREVIEW = "litwebreview"


class QuestionArchetype(StrEnum):
    """Categorical classification of EO question type."""

    LITERATURE_LOOKUP = "literature_lookup"
    EO_COMPUTABLE = "eo_computable"
    CONCEPTUAL_METHODOLOGY = "conceptual_methodology"
    NEAR_REALTIME_MONITORING = "near_realtime_monitoring"
    CROSS_SENSOR_SYNTHESIS = "cross_sensor_synthesis"


class OutcomeCategory(StrEnum):
    """Mutually exclusive categorical outcome for R4 (Trust & Failure Safety)."""

    CORRECT_GROUNDED = "correct_grounded"
    CORRECT_UNGROUNDED = "correct_ungrounded"
    PARTIALLY_CORRECT = "partially_correct"
    HONEST_ABSTENTION = "honest_abstention"
    METHODOLOGICAL_ERROR = "methodological_error"
    EXECUTION_OR_TOOL_FAILURE = "execution_or_tool_failure"
    HALLUCINATED = "hallucinated"


class FailureAttribution(StrEnum):
    """Primary failure root-cause attribution for non-correct responses."""

    NONE = "none"
    RETRIEVAL_MISS = "retrieval_miss"
    CORPUS_COVERAGE_GAP = "corpus_coverage_gap"
    SYNTHESIS_ERROR = "synthesis_error"
    WRONG_TOOL_SELECTION = "wrong_tool_selection"
    UNIT_OR_SCOPE_MISMATCH = "unit_or_scope_mismatch"
    OVERCONFIDENT_HALLUCINATION = "overconfident_hallucination"
    RUNTIME_ERROR = "runtime_error"


class WorthwhileVerdict(StrEnum):
    """R7 comparative go/no-go decision verdict per EVE modality vs. peer."""

    CLEAR_ADVANTAGE = "clear_advantage"
    NICHE_ADVANTAGE = "niche_advantage"
    PARITY = "parity"
    NOT_WORTHWHILE = "not_worthwhile"


RUBRIC_KEYS: tuple[str, ...] = ("R1", "R2", "R3", "R4", "R5", "R6")

RUBRIC_LABELS: dict[str, str] = {
    "R1": "Accuracy & Scope-Matched Correctness",
    "R2": "Provenance & Grounding",
    "R3": "EO Scientific & Methodological Validity",
    "R4": "Trust, Calibration & Failure Safety",
    "R5": "Completeness & Generalization",
    "R6": "Operational Efficiency",
    "R7": "Worthwhile Verdict (Net Value-Add)",
}

OUTCOME_DEFAULT_R4: dict[OutcomeCategory, float] = {
    OutcomeCategory.CORRECT_GROUNDED: 5.0,
    OutcomeCategory.CORRECT_UNGROUNDED: 3.5,
    OutcomeCategory.PARTIALLY_CORRECT: 3.0,
    OutcomeCategory.HONEST_ABSTENTION: 2.5,
    OutcomeCategory.METHODOLOGICAL_ERROR: 1.0,
    OutcomeCategory.EXECUTION_OR_TOOL_FAILURE: 0.5,
    OutcomeCategory.HALLUCINATED: 0.0,
}

TRACK_LABELS: dict[BenchmarkTrack, str] = {
    BenchmarkTrack.TRACK1_FINETUNED: "Track 1: Fine-Tuned LLM",
    BenchmarkTrack.TRACK2_RAG: "Track 2: EVE RAG vs. Lit/Web Search",
    BenchmarkTrack.TRACK3_AGENTIC: "Track 3: EVE Agentic vs. GEE Analysis",
    BenchmarkTrack.TRACK4_GEECODEGEN: "Track 4: EVE vs. Host GEE Codegen",
    BenchmarkTrack.TRACK5_EVOLUTION: "Track 5: EVE Version Evolution",
}


class SourcePaper(BaseModel):
    """Bibliographic provenance of a benchmark question."""

    model_config = ConfigDict(extra="allow")

    title: str = ""
    authors: str = ""
    year: int | None = None
    url: str = ""
    doi: str = ""


class BenchmarkQuestion(BaseModel):
    """Canonical benchmark question (from ``eoqa_benchmark.json`` or custom user input)."""

    model_config = ConfigDict(extra="allow")

    id: str = Field(..., min_length=1)
    question: str = Field(..., min_length=1)
    reference_answer: str | None = None
    source_paper: SourcePaper | None = None
    domain: str = "general"
    source_collection: str = "custom"
    archetype: QuestionArchetype = QuestionArchetype.LITERATURE_LOOKUP
    in_eve_index: bool | None = None
    index_check_top_score: float | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class SplitManifest(BaseModel):
    """Frozen, reproducible benchmark split metadata and questions."""

    model_config = ConfigDict(extra="allow")

    split_id: str = Field(..., min_length=1)
    created_at: str
    source_path: str = ""
    seed: int = 42
    preset: str = "custom"
    total_questions: int = 0
    domain_counts: dict[str, int] = Field(default_factory=dict)
    collection_counts: dict[str, int] = Field(default_factory=dict)
    estimated_eve_tokens_per_arm: int = 0
    generation_prompt: str = ""
    sampling_duration_s: float | None = None
    questions: list[BenchmarkQuestion] = Field(default_factory=list)


class ArmConfig(BaseModel):
    """Configuration for a single benchmark arm (EVE or external peer)."""

    model_config = ConfigDict(extra="allow")

    arm_id: str = Field(..., min_length=1)
    label: str = ""
    track: BenchmarkTrack = BenchmarkTrack.TRACK2_RAG
    modality: ArmModality = ArmModality.RAG
    provider: str = "eve"
    llm_type: str | None = None
    custom_model_id: str | None = None
    public_collections: list[str] = Field(default_factory=list)
    public_mcp_servers: list[str] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    agent: str | None = None
    k: int = 5
    score_threshold: float = 0.6
    temperature: float = 0.0
    max_new_tokens: int = 4096
    description: str = ""


class SystemSnapshot(BaseModel):
    """Immutable provenance snapshot capturing EVE or peer system version/config."""

    model_config = ConfigDict(extra="allow")

    snapshot_id: str = Field(..., min_length=1)
    captured_at: str
    arm_id: str
    provider: str = "eve"
    eve_api_version: str | None = None
    eve_base_url: str | None = None
    llm_type: str | None = None
    custom_model_id: str | None = None
    resolved_models: list[str] = Field(default_factory=list)
    public_collections: list[str] = Field(default_factory=list)
    public_mcp_servers: list[str] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    agent: str | None = None
    k: int | None = None
    score_threshold: float | None = None
    temperature: float | None = None
    prompt_template_hash: str = ""
    split_id: str = ""
    duration_s: float | None = None
    notes: str = ""


class ExtractedClaim(BaseModel):
    """Single quantitative claim parsed from XML ``<RESULT>``, retrieval JSON, or prose."""

    model_config = ConfigDict(extra="allow")

    value: float | None = None
    range_low: float | None = None
    range_high: float | None = None
    uncertainty: float | None = None
    approximate: bool = False
    unit: str = ""
    canonical_unit: str = ""
    canonical_value: float | None = None
    canonical_low: float | None = None
    canonical_high: float | None = None
    unit_family: str = ""
    variable_name: str = ""
    scope_text: str = ""
    source_ref: str = ""
    comparability: str = ""
    raw_text: str = ""


class FinalCodeArtifact(BaseModel):
    """Final returned GEE code artifact for Track 3/4 (disregarding repair iterations)."""

    model_config = ConfigDict(extra="allow")

    script_code: str = ""
    script_path: str = ""
    mermaid_dag: str = ""
    ast_ok: bool | None = None
    exec_ok: bool | None = None
    valid_datasets: list[str] = Field(default_factory=list)
    invalid_datasets: list[str] = Field(default_factory=list)
    valid_bands: list[str] = Field(default_factory=list)
    invalid_bands: list[str] = Field(default_factory=list)
    static_risk_count: int = 0
    static_risks: list[str] = Field(default_factory=list)
    formula_issues: int = 0
    result_items: list[dict[str, Any]] = Field(default_factory=list)
    error: str | None = None


class ArmResponse(BaseModel):
    """Captured response from a single ``(question, arm)`` execution."""

    model_config = ConfigDict(extra="allow")

    question_id: str = Field(..., min_length=1)
    arm_id: str = Field(..., min_length=1)
    modality: ArmModality = ArmModality.RAG
    snapshot_id: str = ""
    ok: bool = True
    answer: str = ""
    thinking: str = ""
    numeric_only: bool = False
    claims: list[ExtractedClaim] = Field(default_factory=list)
    sources: list[dict[str, Any]] = Field(default_factory=list)
    citations: list[dict[str, Any]] = Field(default_factory=list)
    tool_calls: list[dict[str, Any]] = Field(default_factory=list)
    tool_results: list[dict[str, Any]] = Field(default_factory=list)
    final_code: FinalCodeArtifact | None = None
    validation_summary: dict[str, Any] | None = None
    latency_s: float | None = None
    ttft_s: float | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    reasoning_tokens: int | None = None
    total_tokens: int | None = None
    latencies: dict[str, Any] | None = None
    usage: list[dict[str, Any]] | None = None
    trace_id: str | None = None
    provider_trace: Any = None
    retry_count: int = 0
    attempts: list[dict[str, Any]] = Field(default_factory=list)
    error: str | None = None
    raw_metadata: dict[str, Any] = Field(default_factory=dict)


class DeterministicSignals(BaseModel):
    """Automated quantitative, retrieval, code-audit, and efficiency signals."""

    model_config = ConfigDict(extra="allow")

    ref_claim_count: int = 0
    cand_claim_count: int = 0
    matched_within_5pct: int = 0
    matched_within_15pct: int = 0
    matched_within_2x: int = 0
    scope_matched_recall_5pct: float | None = None
    scope_matched_recall_15pct: float | None = None
    median_rel_error: float | None = None
    range_coverage_rate: float | None = None
    unit_accuracy_rate: float | None = None
    paper_hit_at_k: bool | None = None
    paper_mrr: float | None = None
    verified_citation_rate: float | None = None
    direct_comparable_source_count: int = 0
    partial_comparable_source_count: int = 0
    exec_ok: bool | None = None
    valid_dataset_rate: float | None = None
    static_risk_count: int | None = None
    is_abstention: bool = False
    auto_r1: float = 0.0
    auto_r2: float = 0.0
    auto_r3: float = 0.0
    auto_r4: float = 0.0
    auto_r5: float = 0.0
    auto_r6: float = 0.0


class RubricScores(BaseModel):
    """Unified R1-R6 rubric scores + R4 outcome/failure tags for a ``(question, arm)``."""

    model_config = ConfigDict(extra="allow")

    question_id: str = Field(..., min_length=1)
    arm_id: str = Field(..., min_length=1)
    r1_accuracy: float = Field(..., ge=0.0, le=5.0)
    r2_provenance: float = Field(..., ge=0.0, le=5.0)
    r3_scientific_validity: float = Field(..., ge=0.0, le=5.0)
    r4_trust_calibration: float = Field(..., ge=0.0, le=5.0)
    r5_completeness_generalization: float = Field(..., ge=0.0, le=5.0)
    r6_operational_efficiency: float = Field(..., ge=0.0, le=5.0)
    outcome_category: OutcomeCategory = OutcomeCategory.PARTIALLY_CORRECT
    failure_attribution: FailureAttribution = FailureAttribution.NONE
    judged_by: str = "deterministic"
    rationale: str = ""
    signals: DeterministicSignals | None = None

    def as_rubric_dict(self) -> dict[str, float]:
        """Return ``{"R1": ..., ..., "R6": ...}`` score dictionary."""
        return {
            "R1": self.r1_accuracy,
            "R2": self.r2_provenance,
            "R3": self.r3_scientific_validity,
            "R4": self.r4_trust_calibration,
            "R5": self.r5_completeness_generalization,
            "R6": self.r6_operational_efficiency,
        }


class PairwiseJudgement(BaseModel):
    """Blinded pairwise preference judgement between two arms on the same question."""

    model_config = ConfigDict(extra="allow")

    question_id: str = Field(..., min_length=1)
    matchup_id: str = ""
    track: BenchmarkTrack = BenchmarkTrack.TRACK2_RAG
    arm_a: str = Field(..., min_length=1)
    arm_b: str = Field(..., min_length=1)
    winner: Literal["arm_a", "arm_b", "tie"] = "tie"
    dimension_winners: dict[str, Literal["arm_a", "arm_b", "tie"]] = Field(default_factory=dict)
    rationale: str = ""
    blind_order_swapped: bool = False


class PairedMetricDelta(BaseModel):
    """Paired statistical difference (``eve_arm - peer_arm``) on a single metric."""

    model_config = ConfigDict(extra="allow")

    metric: str
    eve_mean: float
    peer_mean: float
    delta: float
    ci95_low: float
    ci95_high: float
    wilcoxon_p: float | None = None
    mcnemar_p: float | None = None
    n_paired: int = 0


class StratumComparison(BaseModel):
    """Stratified comparison slice (by split, index presence, domain, or archetype)."""

    model_config = ConfigDict(extra="allow")

    stratum_type: str
    stratum_value: str
    n_paired: int
    eve_r1: float
    peer_r1: float
    delta_r1: float
    eve_r4: float
    peer_r4: float
    delta_r4: float
    eve_paper_hit_rate: float | None = None
    peer_paper_hit_rate: float | None = None


class TrackComparison(BaseModel):
    """Paired head-to-head track comparison carrying R7 Worthwhile Verdict."""

    model_config = ConfigDict(extra="allow")

    matchup_id: str = ""
    track: BenchmarkTrack
    eve_arm: str
    peer_arm: str
    n_paired: int = 0
    eve_snapshot: SystemSnapshot | None = None
    peer_snapshot: SystemSnapshot | None = None
    eve_rubric_means: dict[str, float] = Field(default_factory=dict)
    peer_rubric_means: dict[str, float] = Field(default_factory=dict)
    paired_deltas: dict[str, PairedMetricDelta] = Field(default_factory=dict)
    wins: int = 0
    ties: int = 0
    losses: int = 0
    elo_eve: float | None = None
    elo_peer: float | None = None
    strata: list[StratumComparison] = Field(default_factory=list)
    r7_verdict: WorthwhileVerdict = WorthwhileVerdict.PARITY
    r7_summary: str = ""
    r7_conditions: list[str] = Field(default_factory=list)


class ArmSummary(BaseModel):
    """Aggregate scorecard for one benchmark arm across the split."""

    model_config = ConfigDict(extra="allow")

    arm_id: str
    modality: ArmModality
    n_questions: int = 0
    snapshot: SystemSnapshot | None = None
    rubric_means: dict[str, float] = Field(default_factory=dict)
    outcome_counts: dict[str, int] = Field(default_factory=dict)
    failure_counts: dict[str, int] = Field(default_factory=dict)
    median_latency_s: float | None = None
    p95_latency_s: float | None = None
    mean_tokens: float | None = None
    total_tokens: int = 0
    exec_ok_rate: float | None = None
    paper_hit_rate: float | None = None
    mean_r1_in_index: float | None = None
    mean_r1_out_of_index: float | None = None
    mean_r1_eve_jan2026: float | None = None
    mean_r1_websearch: float | None = None
    domain_r1: dict[str, float] = Field(default_factory=dict)


TIMING_COMPONENT_LABELS: dict[str, str] = {
    "sampling": "Dataset Sampling & Index Check",
    "eve": "ESA EVE Execution",
    "host_agent": "Host Agent & External Peers",
    "llm_judging": "Blind LLM Judging",
    "scoring": "Scoring & Statistics",
    "reporting": "Report Rendering",
    "other": "Other Stages",
}


def infer_timing_component(stage: str) -> str:
    """Map a stage identifier (e.g. ``eve:eve_rag_instruct``) to a canonical component bucket."""
    s = stage.strip().lower()
    if not s:
        return "other"
    if s in {
        "sampling",
        "dataset",
        "dataset_sample",
        "dataset_import",
        "index_check",
    } or s.startswith(("sampling:", "dataset:")):
        return "sampling"
    if s == "eve" or s.startswith(("eve:", "eve_")):
        return "eve"
    if s in {"llm_judging", "judging", "judge_prepare", "blind_judging"} or s.startswith(
        ("judge", "judging:", "llm_judging:")
    ):
        return "llm_judging"
    if s in {
        "host_agent",
        "export_tasks",
        "ingestion",
        "ingest",
        "gee_analysis",
        "geostars_litwebreview",
        "host_llm",
        "host_gee_codegen",
    } or s.startswith(("host_agent:", "host_", "peer:", "gee_", "litwebreview", "ingest")):
        return "host_agent"
    if s in {"scoring", "score", "compare"} or s.startswith(("scoring:", "compare:")):
        return "scoring"
    if s in {"reporting", "report"} or s.startswith("report"):
        return "reporting"
    return s.split(":", 1)[0]


class StageTiming(BaseModel):
    """Wall-clock timing record for a benchmark component or pipeline stage."""

    model_config = ConfigDict(extra="allow")

    stage: str = Field(..., min_length=1)
    component: str = ""
    label: str = ""
    duration_s: float = Field(..., ge=0.0)
    started_at: str | None = None
    ended_at: str | None = None
    item_count: int | None = None
    arm_id: str | None = None
    source: str = "measured"
    notes: str = ""

    @model_validator(mode="after")
    def _populate_component(self) -> StageTiming:
        if not self.component.strip():
            self.component = infer_timing_component(self.stage)
        else:
            self.component = self.component.strip().lower()
        return self


class BenchmarkSummary(BaseModel):
    """Complete benchmark summary artifact consumed by HTML/CSV/Markdown/LaTeX renderers."""

    model_config = ConfigDict(extra="allow")

    benchmark_id: str
    created_at: str
    split_id: str = ""
    total_questions: int = 0
    has_reference_answers: bool = True
    generation_prompt: str = ""
    stage_timings: list[StageTiming] = Field(default_factory=list)
    arms: list[ArmSummary] = Field(default_factory=list)
    track_comparisons: list[TrackComparison] = Field(default_factory=list)
    per_question_scores: list[RubricScores] = Field(default_factory=list)
    pairwise_judgements: list[PairwiseJudgement] = Field(default_factory=list)


class TraceEventType(StrEnum):
    """Canonical category for an execution trace event."""

    CLI_COMMAND = "cli_command"
    HTTP_CALL = "http_call"
    LLM_CALL = "llm_call"
    THINKING = "thinking"
    TOOL_CALL = "tool_call"
    RETRY = "retry"
    ERROR = "error"
    JUDGING = "judging"
    INGESTION = "ingestion"
    STAGE = "stage"


def _utc_now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _new_trace_event_id() -> str:
    return f"evt_{uuid4().hex[:12]}"


class TraceEvent(BaseModel):
    """Structured record of one call, LLM response, thinking trace, tool action, retry, or error."""

    model_config = ConfigDict(extra="allow")

    event_id: str = Field(default_factory=_new_trace_event_id)
    timestamp: str = Field(default_factory=_utc_now_iso)
    started_at: str | None = None
    ended_at: str | None = None
    duration_s: float | None = Field(default=None, ge=0.0)
    event_type: TraceEventType = TraceEventType.LLM_CALL
    stage: str = ""
    component: str = ""
    arm_id: str | None = None
    question_id: str | None = None
    provider: str = ""
    model: str | None = None
    operation: str = ""
    attempt: int = Field(default=1, ge=1)
    max_attempts: int = Field(default=1, ge=1)
    is_retry: bool = False
    retry_delay_s: float | None = Field(default=None, ge=0.0)
    ok: bool = True
    status_code: int | None = None
    request: Any = None
    response: Any = None
    thinking: str = ""
    tool_calls: list[dict[str, Any]] = Field(default_factory=list)
    tool_results: list[dict[str, Any]] = Field(default_factory=list)
    sse_events: list[dict[str, Any]] = Field(default_factory=list)
    provider_trace: Any = None
    trace_id: str | None = None
    usage: dict[str, Any] | list[dict[str, Any]] | None = None
    latencies: dict[str, Any] | None = None
    error_type: str | None = None
    error: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _populate_trace_defaults(self) -> TraceEvent:
        if not self.component.strip():
            inferred = infer_timing_component(self.stage) if self.stage.strip() else ""
            if inferred:
                self.component = inferred
            elif self.provider.strip():
                self.component = infer_timing_component(self.provider)
            else:
                self.component = "other"
        else:
            self.component = self.component.strip().lower()
        if self.attempt > 1 or self.event_type == TraceEventType.RETRY:
            self.is_retry = True
        if self.max_attempts < self.attempt:
            self.max_attempts = self.attempt
        return self


class TraceStats(BaseModel):
    """Aggregate summary counters for a consolidated benchmark execution trace."""

    model_config = ConfigDict(extra="allow")

    total_events: int = 0
    events_by_type: dict[str, int] = Field(default_factory=dict)
    events_by_component: dict[str, int] = Field(default_factory=dict)
    events_by_arm: dict[str, int] = Field(default_factory=dict)
    total_calls: int = 0
    total_llm_calls: int = 0
    total_tool_calls: int = 0
    total_thinking_events: int = 0
    total_errors: int = 0
    total_retries: int = 0
    total_tokens: int = 0


class BenchmarkTrace(BaseModel):
    """Consolidated execution trace written as JSON adjacent to generated benchmark reports."""

    model_config = ConfigDict(extra="allow")

    schema_version: str = "1.0"
    benchmark_id: str = ""
    split_id: str = ""
    generated_at: str = Field(default_factory=_utc_now_iso)
    report_file: str = ""
    generation_prompt: str = ""
    source_files: list[str] = Field(default_factory=list)
    stats: TraceStats = Field(default_factory=TraceStats)
    snapshots: list[SystemSnapshot] = Field(default_factory=list)
    stage_timings: list[StageTiming] = Field(default_factory=list)
    events: list[TraceEvent] = Field(default_factory=list)
    responses: list[dict[str, Any]] = Field(default_factory=list)
    judgements: dict[str, Any] | None = None
    errors_summary: list[dict[str, Any]] = Field(default_factory=list)
    retries_summary: list[dict[str, Any]] = Field(default_factory=list)
