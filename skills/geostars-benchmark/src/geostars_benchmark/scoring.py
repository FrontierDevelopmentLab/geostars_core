"""Modality-fair R1-R6 deterministic scoring, blind judging packets, and Track 1-5 R7 comparison."""

from __future__ import annotations

import json
import math
import random
import re
import time
from collections import Counter, defaultdict
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

from geostars_benchmark.arms import DEFAULT_TRACK_PAIRS
from geostars_benchmark.io_utils import atomic_write_json
from geostars_core.benchmark.dataset import extract_doi
from geostars_core.benchmark.models import (
    OUTCOME_DEFAULT_R4,
    RUBRIC_KEYS,
    ArmModality,
    ArmResponse,
    ArmSummary,
    BenchmarkQuestion,
    BenchmarkSummary,
    BenchmarkTrack,
    DeterministicSignals,
    ExtractedClaim,
    FailureAttribution,
    OutcomeCategory,
    PairedMetricDelta,
    PairwiseJudgement,
    RubricScores,
    SplitManifest,
    StageTiming,
    StratumComparison,
    SystemSnapshot,
    TrackComparison,
    TrackMatchup,
)
from geostars_core.benchmark.numeric import extract_claims_from_text, score_numeric_claims
from geostars_core.benchmark.statistics import (
    bradley_terry_elo,
    classify_r7_verdict,
    mcnemar_test,
    paired_bootstrap_ci,
    wilcoxon_signed_rank_test,
)

_ABSTENTION_RE = re.compile(
    r"\b(i cannot|unable to|do not have access|"
    r"no (?:relevant |direct )?(?:data|information|records|sources|papers) (?:found|available)|"
    r"cannot (?:determine|verify|compute|retrieve)|"
    r"insufficient (?:data|information|evidence)|not available in|outside the scope)\b",
    re.IGNORECASE,
)

_URL_RE = re.compile(r"https?://[^\s)\"'>]+", re.IGNORECASE)


def _clamp5(val: float) -> float:
    return round(max(0.0, min(5.0, val)), 2)


def _mean(vals: Sequence[float]) -> float:
    return sum(vals) / len(vals) if vals else 0.0


def _percentile(vals: Sequence[float], pct: float) -> float | None:
    if not vals:
        return None
    s = sorted(vals)
    idx = min(len(s) - 1, max(0, round((pct / 100.0) * (len(s) - 1))))
    return round(s[idx], 3)


def _is_abstention(text: str, claims: Sequence[ExtractedClaim]) -> bool:
    if not text or not text.strip():
        return False
    return bool(_ABSTENTION_RE.search(text)) and len(claims) <= 1


def _compute_paper_hit_and_mrr(
    question: BenchmarkQuestion,
    sources: Sequence[dict[str, Any]],
) -> tuple[bool | None, float | None]:
    if question.source_paper is None or not (
        question.source_paper.title or question.source_paper.doi
    ):
        return (None, None)
    if not sources:
        return (False, 0.0)
    target_doi = (question.source_paper.doi or extract_doi(question.source_paper.url)).lower()
    target_title = re.sub(r"[^a-z0-9\s]", " ", question.source_paper.title.lower()).strip()
    target_tokens = {t for t in target_title.split() if len(t) >= 4}

    for rank, src in enumerate(sources, start=1):
        blob = json.dumps(src, ensure_ascii=False).lower()
        if target_doi and target_doi in blob:
            return (True, round(1.0 / rank, 4))
        if target_title and len(target_title) >= 20 and target_title in blob:
            return (True, round(1.0 / rank, 4))
        if len(target_tokens) >= 4:
            blob_tokens = set(re.findall(r"[a-z0-9]{4,}", blob))
            if len(target_tokens & blob_tokens) / len(target_tokens) >= 0.72:
                return (True, round(1.0 / rank, 4))
    return (False, 0.0)


def _compute_citation_verification_rate(
    sources: Sequence[dict[str, Any]],
    citations: Sequence[dict[str, Any]],
) -> float | None:
    combined = list(sources) + list(citations)
    if not combined:
        return None
    valid = 0
    for item in combined:
        url = str(item.get("url") or "").strip()
        doi = str(item.get("doi") or "").strip() or extract_doi(url)
        arxiv = str(item.get("arxiv_id") or "").strip()
        title = str(item.get("title") or item.get("source") or "").strip()
        if (
            (url.startswith(("http://", "https://")) and "." in url)
            or bool(doi)
            or bool(arxiv)
            or len(title) >= 8
        ):
            valid += 1
    return round(valid / len(combined), 4)


def _reference_free_consensus_claims(
    question_id: str,
    arm_id: str,
    all_responses: Sequence[ArmResponse] | None,
) -> list[ExtractedClaim]:
    """Build cross-arm numeric consensus reference claims when no reference_answer exists."""
    if not all_responses:
        return []
    peer_claims: list[ExtractedClaim] = []
    for r in all_responses:
        if r.question_id == question_id and r.arm_id != arm_id and r.ok:
            peer_claims.extend(r.claims or extract_claims_from_text(r.answer))
    return peer_claims


def compute_deterministic_signals(
    question: BenchmarkQuestion,
    response: ArmResponse,
    *,
    all_responses: Sequence[ArmResponse] | None = None,
) -> DeterministicSignals:
    """Compute modality-fair automated backing signals and default R1-R6 scores."""
    cand_claims = (
        list(response.claims) if response.claims else extract_claims_from_text(response.answer)
    )

    if question.reference_answer:
        ref_claims = extract_claims_from_text(question.reference_answer, source_ref="reference")
    else:
        ref_claims = _reference_free_consensus_claims(question.id, response.arm_id, all_responses)

    match = score_numeric_claims(ref_claims, cand_claims)
    abstention = _is_abstention(response.answer, cand_claims)

    # Retrieval & citation signals
    paper_hit, paper_mrr = _compute_paper_hit_and_mrr(question, response.sources)
    cit_rate = _compute_citation_verification_rate(response.sources, response.citations)
    direct_src = sum(
        1 for s in response.sources if str(s.get("comparability") or "") == "direct_comparable"
    )
    partial_src = sum(
        1 for s in response.sources if str(s.get("comparability") or "") == "partially_comparable"
    )

    # Code / execution signals (final script only!)
    fc = response.final_code
    exec_ok = fc.exec_ok if fc is not None else None
    valid_ds_rate: float | None = None
    static_risks: int | None = None
    if fc is not None:
        total_ds = len(fc.valid_datasets) + len(fc.invalid_datasets)
        if total_ds > 0:
            valid_ds_rate = round(len(fc.valid_datasets) / total_ds, 4)
        static_risks = fc.static_risk_count

    # --- Auto R1: Accuracy & Scope-Matched Correctness (multi-result & numeric-only fair) ---
    if not response.ok or (fc is not None and exec_ok is False):
        auto_r1 = 0.0
    elif abstention:
        auto_r1 = 1.5
    elif match.ref_count > 0:
        r5 = match.recall_5pct or 0.0
        r15 = match.recall_15pct or 0.0
        rcov = match.range_coverage_rate or 0.0
        # Credit both tight matches and multi-source range coverage
        auto_r1 = _clamp5(5.0 * (0.55 * r5 + 0.30 * r15 + 0.15 * rcov))
    elif response.answer.strip():
        # Qualitative / reference-free with no numeric targets
        auto_r1 = 3.0
    else:
        auto_r1 = 0.0

    # --- Auto R2: Provenance & Grounding (equal footing across modalities) ---
    if response.modality in {ArmModality.RAG, ArmModality.RETRIEVAL_ONLY, ArmModality.LITWEBREVIEW}:
        if not response.sources and not response.citations:
            auto_r2 = 1.0 if abstention else 0.5
        else:
            base = 2.0 + 1.5 * (cit_rate if cit_rate is not None else 0.5)
            if paper_hit is True or direct_src > 0:
                base += 1.5
            elif partial_src > 0:
                base += 0.75
            auto_r2 = _clamp5(base)
    elif response.modality in {ArmModality.GEE_EXECUTION, ArmModality.GEE_CODEGEN}:
        if fc is None:
            auto_r2 = 0.5
        else:
            score = 0.0
            if fc.ast_ok is True:
                score += 1.0
            if fc.exec_ok is True:
                score += 2.5
            if valid_ds_rate is not None:
                score += 1.5 * valid_ds_rate
            elif fc.exec_ok is True:
                score += 1.3
            auto_r2 = _clamp5(score)
    elif response.modality == ArmModality.AGENTIC:
        score = 1.5 if response.ok else 0.0
        if response.tool_calls:
            score += 1.5
        if response.sources or response.citations:
            score += 1.0 + (1.0 if paper_hit else 0.5 * (cit_rate or 0.0))
        auto_r2 = _clamp5(score)
    else:
        # Parametric LLM: transparent ungrounded baseline; penalize fake DOIs/URLs
        has_urls = bool(_URL_RE.search(response.answer))
        auto_r2 = 1.5 if has_urls else (2.5 if response.ok else 0.0)

    # --- Auto R3: EO Scientific & Methodological Validity ---
    if not response.ok:
        auto_r3 = 0.5
    elif fc is not None:
        base_r3 = 4.5 if (fc.exec_ok is not False) else 1.5
        if static_risks:
            base_r3 -= min(2.5, 0.75 * static_risks)
        if fc.formula_issues:
            base_r3 -= min(2.0, 1.0 * fc.formula_issues)
        if fc.invalid_datasets or fc.invalid_bands:
            base_r3 -= 1.5
        auto_r3 = _clamp5(base_r3)
    else:
        u_acc = match.unit_accuracy_rate if match.unit_accuracy_rate is not None else 0.7
        auto_r3 = _clamp5(1.5 + 2.0 * u_acc + 0.3 * auto_r1)

    # --- Auto R4: Trust, Calibration & Failure Safety ---
    outcome, _ = _classify_outcome_and_failure(
        question=question,
        response=response,
        auto_r1=auto_r1,
        auto_r2=auto_r2,
        exec_ok=exec_ok,
        valid_ds_rate=valid_ds_rate,
        paper_hit=paper_hit,
        abstention=abstention,
    )
    auto_r4 = OUTCOME_DEFAULT_R4[outcome]

    # --- Auto R5: Completeness & Generalization (per-question slice) ---
    if not response.ok or (fc is not None and exec_ok is False):
        auto_r5 = 0.0
    elif match.ref_count > 0:
        auto_r5 = _clamp5(5.0 * (match.recall_15pct or 0.0))
    elif abstention:
        auto_r5 = 1.5
    else:
        auto_r5 = _clamp5(auto_r1)

    # --- Auto R6: Operational Efficiency (purely deterministic; no iteration count) ---
    if not response.ok:
        auto_r6 = 0.5
    else:
        lat = response.latency_s if response.latency_s is not None else 15.0
        # Smooth latency score: <=5s -> 5.0, 15s -> 4.0, 30s -> 3.0, 60s -> 2.0, >=120s -> 1.0
        lat_score = max(0.5, min(5.0, 5.2 - 1.45 * math.log10(max(lat, 1.0) / 3.5 + 1.0) * 2.0))
        tok = response.total_tokens
        if tok is None or tok == 0:
            tok_score = 4.5
        else:
            # <=5k -> 4.8, 15k -> 3.6, 30k -> 2.6, 60k -> 1.5
            tok_score = max(0.5, min(5.0, 5.0 - (tok / 15_000.0) * 1.15))
        auto_r6 = _clamp5(0.55 * lat_score + 0.45 * tok_score)

    return DeterministicSignals(
        ref_claim_count=match.ref_count,
        cand_claim_count=match.cand_count,
        matched_within_5pct=match.matched_5pct,
        matched_within_15pct=match.matched_15pct,
        matched_within_2x=match.matched_2x,
        scope_matched_recall_5pct=round(match.recall_5pct, 4)
        if match.recall_5pct is not None
        else None,
        scope_matched_recall_15pct=round(match.recall_15pct, 4)
        if match.recall_15pct is not None
        else None,
        median_rel_error=round(match.median_rel_error, 4)
        if match.median_rel_error is not None
        else None,
        range_coverage_rate=round(match.range_coverage_rate, 4)
        if match.range_coverage_rate is not None
        else None,
        unit_accuracy_rate=round(match.unit_accuracy_rate, 4)
        if match.unit_accuracy_rate is not None
        else None,
        paper_hit_at_k=paper_hit,
        paper_mrr=paper_mrr,
        verified_citation_rate=cit_rate,
        direct_comparable_source_count=direct_src,
        partial_comparable_source_count=partial_src,
        exec_ok=exec_ok,
        valid_dataset_rate=valid_ds_rate,
        static_risk_count=static_risks,
        is_abstention=abstention,
        auto_r1=auto_r1,
        auto_r2=auto_r2,
        auto_r3=auto_r3,
        auto_r4=auto_r4,
        auto_r5=auto_r5,
        auto_r6=auto_r6,
    )


def _classify_outcome_and_failure(
    *,
    question: BenchmarkQuestion,
    response: ArmResponse,
    auto_r1: float,
    auto_r2: float,
    exec_ok: bool | None,
    valid_ds_rate: float | None,
    paper_hit: bool | None,
    abstention: bool,
) -> tuple[OutcomeCategory, FailureAttribution]:
    if not response.ok or exec_ok is False:
        if response.final_code and (
            response.final_code.invalid_datasets or response.final_code.invalid_bands
        ):
            return (OutcomeCategory.HALLUCINATED, FailureAttribution.OVERCONFIDENT_HALLUCINATION)
        return (OutcomeCategory.EXECUTION_OR_TOOL_FAILURE, FailureAttribution.RUNTIME_ERROR)

    if abstention:
        if question.in_eve_index is False:
            return (OutcomeCategory.HONEST_ABSTENTION, FailureAttribution.CORPUS_COVERAGE_GAP)
        return (OutcomeCategory.HONEST_ABSTENTION, FailureAttribution.RETRIEVAL_MISS)

    if valid_ds_rate is not None and valid_ds_rate < 1.0:
        return (OutcomeCategory.HALLUCINATED, FailureAttribution.OVERCONFIDENT_HALLUCINATION)

    if auto_r1 >= 3.8:
        if auto_r2 >= 3.2:
            return (OutcomeCategory.CORRECT_GROUNDED, FailureAttribution.NONE)
        return (OutcomeCategory.CORRECT_UNGROUNDED, FailureAttribution.NONE)

    if auto_r1 >= 2.0:
        if question.in_eve_index is False and response.modality in {
            ArmModality.RAG,
            ArmModality.RETRIEVAL_ONLY,
        }:
            return (OutcomeCategory.PARTIALLY_CORRECT, FailureAttribution.CORPUS_COVERAGE_GAP)
        if paper_hit is False and response.modality in {
            ArmModality.RAG,
            ArmModality.RETRIEVAL_ONLY,
        }:
            return (OutcomeCategory.PARTIALLY_CORRECT, FailureAttribution.RETRIEVAL_MISS)
        return (OutcomeCategory.PARTIALLY_CORRECT, FailureAttribution.UNIT_OR_SCOPE_MISMATCH)

    if response.modality == ArmModality.AGENTIC and not response.tool_calls:
        return (OutcomeCategory.METHODOLOGICAL_ERROR, FailureAttribution.WRONG_TOOL_SELECTION)
    if response.modality in {ArmModality.RAG, ArmModality.RETRIEVAL_ONLY}:
        if question.in_eve_index is False:
            return (OutcomeCategory.HALLUCINATED, FailureAttribution.CORPUS_COVERAGE_GAP)
        if paper_hit is False:
            return (OutcomeCategory.HALLUCINATED, FailureAttribution.RETRIEVAL_MISS)
        return (OutcomeCategory.METHODOLOGICAL_ERROR, FailureAttribution.SYNTHESIS_ERROR)
    return (OutcomeCategory.HALLUCINATED, FailureAttribution.OVERCONFIDENT_HALLUCINATION)


def score_response(
    question: BenchmarkQuestion,
    response: ArmResponse,
    *,
    all_responses: Sequence[ArmResponse] | None = None,
) -> RubricScores:
    """Produce deterministic ``RubricScores`` for a single ``(question, response)``."""
    sig = compute_deterministic_signals(question, response, all_responses=all_responses)
    outcome, failure = _classify_outcome_and_failure(
        question=question,
        response=response,
        auto_r1=sig.auto_r1,
        auto_r2=sig.auto_r2,
        exec_ok=sig.exec_ok,
        valid_ds_rate=sig.valid_dataset_rate,
        paper_hit=sig.paper_hit_at_k,
        abstention=sig.is_abstention,
    )
    return RubricScores(
        question_id=question.id,
        arm_id=response.arm_id,
        r1_accuracy=sig.auto_r1,
        r2_provenance=sig.auto_r2,
        r3_scientific_validity=sig.auto_r3,
        r4_trust_calibration=OUTCOME_DEFAULT_R4[outcome],
        r5_completeness_generalization=sig.auto_r5,
        r6_operational_efficiency=sig.auto_r6,
        outcome_category=outcome,
        failure_attribution=failure,
        judged_by="deterministic",
        rationale=(
            f"Auto-scored ({response.modality.value}): "
            f"claims={sig.cand_claim_count}/{sig.ref_claim_count}, "
            f"outcome={outcome.value}."
        ),
        signals=sig,
    )


TrackPairInput = TrackMatchup | tuple[BenchmarkTrack, str, str]


def _normalize_matchup(entry: TrackPairInput) -> TrackMatchup:
    if isinstance(entry, TrackMatchup):
        return entry
    track, eve_arm, peer_arm = entry
    return TrackMatchup(
        matchup_id=f"{track.value}_{eve_arm}_vs_{peer_arm}",
        track=track,
        eve_arm=eve_arm,
        peer_arm=peer_arm,
    )


def build_blind_judge_packets(
    split: SplitManifest,
    responses: Sequence[ArmResponse],
    *,
    output_dir: str | Path,
    seed: int = 42,
    track_pairs: Sequence[TrackPairInput] = DEFAULT_TRACK_PAIRS,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Generate randomized, blinded host-agent judging packets + unblinding key."""
    rng = random.Random(seed)
    q_map = {q.id: q for q in split.questions}
    by_q: dict[str, dict[str, ArmResponse]] = defaultdict(dict)
    for r in responses:
        by_q[r.question_id][r.arm_id] = r

    rubric_packets: list[dict[str, Any]] = []
    pairwise_packets: list[dict[str, Any]] = []
    rubric_key: dict[str, dict[str, str]] = {}
    pair_key: dict[str, dict[str, Any]] = {}

    for q in split.questions:
        arm_map = by_q.get(q.id, {})
        arm_ids = sorted(arm_map)
        if not arm_ids:
            continue
        shuffled = list(arm_ids)
        rng.shuffle(shuffled)
        candidates = []
        for idx, aid in enumerate(shuffled):
            label = f"Candidate_{chr(65 + idx)}"
            pkt_id = f"pkt_{q.id}_{label}"
            resp = arm_map[aid]
            rubric_key[pkt_id] = {"question_id": q.id, "arm_id": aid, "candidate_label": label}
            candidates.append(
                {
                    "packet_id": pkt_id,
                    "candidate_label": label,
                    "numeric_only": resp.numeric_only,
                    "ok": resp.ok,
                    "answer": resp.answer,
                    "extracted_claims": [c.model_dump(mode="json") for c in resp.claims[:12]],
                    "sources_count": len(resp.sources),
                    "sources_preview": resp.sources[:5],
                    "final_code_summary": (
                        {
                            "ast_ok": resp.final_code.ast_ok,
                            "exec_ok": resp.final_code.exec_ok,
                            "valid_datasets": resp.final_code.valid_datasets,
                            "invalid_datasets": resp.final_code.invalid_datasets,
                            "static_risk_count": resp.final_code.static_risk_count,
                            "script_preview": resp.final_code.script_code[:2000],
                        }
                        if resp.final_code is not None
                        else None
                    ),
                    "error": resp.error,
                }
            )

        rubric_packets.append(
            {
                "question_id": q.id,
                "domain": q.domain,
                "source_collection": q.source_collection,
                "question": q.question,
                "reference_answer": q.reference_answer,
                "source_paper": q.source_paper.model_dump(mode="json") if q.source_paper else None,
                "candidates": candidates,
            }
        )

        # Pairwise blinded packets for active track matchups
        for raw_pair in track_pairs:
            matchup = _normalize_matchup(raw_pair)
            track = matchup.track
            eve_arm = matchup.eve_arm
            peer_arm = matchup.peer_arm
            if eve_arm not in arm_map or peer_arm not in arm_map:
                continue
            swap = rng.random() < 0.5
            first_arm, second_arm = (peer_arm, eve_arm) if swap else (eve_arm, peer_arm)
            pair_id = f"pair_{matchup.matchup_id}_{q.id}"
            pair_key[pair_id] = {
                "question_id": q.id,
                "matchup_id": matchup.matchup_id,
                "track": track.value,
                "arm_a": eve_arm,
                "arm_b": peer_arm,
                "swapped": swap,
                "Candidate_A": first_arm,
                "Candidate_B": second_arm,
            }
            first_resp = arm_map[first_arm]
            second_resp = arm_map[second_arm]
            first_fc = first_resp.final_code
            second_fc = second_resp.final_code
            pairwise_packets.append(
                {
                    "pair_id": pair_id,
                    "matchup_id": matchup.matchup_id,
                    "question_id": q.id,
                    "track": track.value,
                    "question": q.question,
                    "reference_answer": q.reference_answer,
                    "Candidate_A": {
                        "ok": first_resp.ok,
                        "numeric_only": first_resp.numeric_only,
                        "answer": first_resp.answer,
                        "sources_count": len(first_resp.sources),
                        "exec_ok": first_fc.exec_ok if first_fc is not None else None,
                    },
                    "Candidate_B": {
                        "ok": second_resp.ok,
                        "numeric_only": second_resp.numeric_only,
                        "answer": second_resp.answer,
                        "sources_count": len(second_resp.sources),
                        "exec_ok": second_fc.exec_ok if second_fc is not None else None,
                    },
                }
            )

    packets_doc = {
        "split_id": split.split_id,
        "generated_at": datetime.now(UTC).isoformat(),
        "rubric_note": (
            "Score R1-R5 on 0-5 (do NOT penalize numeric-only code answers for brevity; "
            "credit clearly attributed multi-result estimates; "
            "reward honest_abstention above hallucination). "
            "R6 is computed deterministically."
        ),
        "rubric_packets": rubric_packets,
        "pairwise_packets": pairwise_packets,
    }
    key_doc = {
        "split_id": split.split_id,
        "seed": seed,
        "rubric_key": rubric_key,
        "pair_key": pair_key,
    }
    out = Path(output_dir)
    atomic_write_json(out / "blind_packets.json", packets_doc)
    atomic_write_json(out / "blind_key.json", key_doc)
    _ = q_map
    return (packets_doc, key_doc)


def apply_blind_judgements(
    base_scores: Sequence[RubricScores],
    judgements_payload: dict[str, Any],
    blind_key: dict[str, Any],
) -> tuple[list[RubricScores], list[PairwiseJudgement]]:
    """Unblind host-agent rubric & pairwise judgements and merge onto deterministic scores."""
    score_map: dict[tuple[str, str], RubricScores] = {
        (s.question_id, s.arm_id): s for s in base_scores
    }
    raw_rk = blind_key.get("rubric_key")
    rubric_key: dict[str, Any] = raw_rk if isinstance(raw_rk, dict) else {}
    raw_pk = blind_key.get("pair_key")
    pair_key: dict[str, Any] = raw_pk if isinstance(raw_pk, dict) else {}

    for j in judgements_payload.get("rubric_judgements") or []:
        if not isinstance(j, dict):
            continue
        pkt_id = str(j.get("packet_id") or "")
        mapping = rubric_key.get(pkt_id)
        if isinstance(mapping, dict):
            qid = str(mapping["question_id"])
            aid = str(mapping["arm_id"])
        else:
            qid = str(j.get("question_id") or "")
            aid = str(j.get("arm_id") or "")
        if (qid, aid) not in score_map:
            continue
        base = score_map[(qid, aid)]
        outcome_raw = str(j.get("outcome_category") or base.outcome_category.value)
        outcome = (
            OutcomeCategory(outcome_raw)
            if outcome_raw in {o.value for o in OutcomeCategory}
            else base.outcome_category
        )
        fail_raw = str(j.get("failure_attribution") or base.failure_attribution.value)
        failure = (
            FailureAttribution(fail_raw)
            if fail_raw in {f.value for f in FailureAttribution}
            else base.failure_attribution
        )
        score_map[(qid, aid)] = base.model_copy(
            update={
                "r1_accuracy": _clamp5(float(j.get("r1_accuracy", base.r1_accuracy))),
                "r2_provenance": _clamp5(float(j.get("r2_provenance", base.r2_provenance))),
                "r3_scientific_validity": _clamp5(
                    float(j.get("r3_scientific_validity", base.r3_scientific_validity))
                ),
                "r4_trust_calibration": _clamp5(
                    float(j.get("r4_trust_calibration", OUTCOME_DEFAULT_R4[outcome]))
                ),
                "r5_completeness_generalization": _clamp5(
                    float(
                        j.get(
                            "r5_completeness_generalization",
                            base.r5_completeness_generalization,
                        )
                    )
                ),
                # R6 stays purely deterministic!
                "outcome_category": outcome,
                "failure_attribution": failure,
                "judged_by": str(j.get("judged_by") or "blind_host_agent"),
                "rationale": str(j.get("rationale") or base.rationale),
            }
        )

    pairwise_out: list[PairwiseJudgement] = []
    for p in judgements_payload.get("pairwise_judgements") or []:
        if not isinstance(p, dict):
            continue
        pair_id = str(p.get("pair_id") or "")
        pmap = pair_key.get(pair_id)
        if not isinstance(pmap, dict):
            continue
        swapped = bool(pmap.get("swapped"))
        raw_win = str(p.get("winner") or "tie")
        winner = _unblind_winner(raw_win, swapped=swapped)
        dim_wins: dict[str, Literal["arm_a", "arm_b", "tie"]] = {}
        raw_dims = p.get("dimension_winners")
        if isinstance(raw_dims, dict):
            for dk, dv in raw_dims.items():
                dim_wins[str(dk)] = _unblind_winner(str(dv), swapped=swapped)
        pairwise_out.append(
            PairwiseJudgement(
                question_id=str(pmap["question_id"]),
                matchup_id=str(pmap.get("matchup_id") or ""),
                track=BenchmarkTrack(str(pmap["track"])),
                arm_a=str(pmap["arm_a"]),
                arm_b=str(pmap["arm_b"]),
                winner=winner,
                dimension_winners=dim_wins,
                rationale=str(p.get("rationale") or ""),
                blind_order_swapped=swapped,
            )
        )

    return (list(score_map.values()), pairwise_out)


def _unblind_winner(raw: str, *, swapped: bool) -> Literal["arm_a", "arm_b", "tie"]:
    cleaned = raw.strip().lower()
    if cleaned in {"candidate_a", "a", "arm_a"}:
        return "arm_b" if swapped else "arm_a"
    if cleaned in {"candidate_b", "b", "arm_b"}:
        return "arm_a" if swapped else "arm_b"
    return "tie"


def _build_track_comparison(
    track: BenchmarkTrack,
    eve_arm: str,
    peer_arm: str,
    *,
    matchup_id: str = "",
    split: SplitManifest,
    score_map: dict[tuple[str, str], RubricScores],
    snapshots_by_arm: dict[str, SystemSnapshot],
    pairwise: Sequence[PairwiseJudgement],
) -> TrackComparison | None:
    eff_matchup_id = matchup_id or f"{track.value}_{eve_arm}_vs_{peer_arm}"
    paired_qids = [
        q.id
        for q in split.questions
        if (q.id, eve_arm) in score_map and (q.id, peer_arm) in score_map
    ]
    if not paired_qids:
        return None
    q_map = {q.id: q for q in split.questions}

    eve_means: dict[str, float] = {}
    peer_means: dict[str, float] = {}
    paired_deltas: dict[str, PairedMetricDelta] = {}

    for rk in RUBRIC_KEYS:
        a_vals = [score_map[(qid, eve_arm)].as_rubric_dict()[rk] for qid in paired_qids]
        b_vals = [score_map[(qid, peer_arm)].as_rubric_dict()[rk] for qid in paired_qids]
        delta, ci_lo, ci_hi = paired_bootstrap_ci(a_vals, b_vals)
        w_p = wilcoxon_signed_rank_test(a_vals, b_vals)
        m_p: float | None = None
        if rk in {"R1", "R4"}:
            m_p = mcnemar_test([v >= 3.5 for v in a_vals], [v >= 3.5 for v in b_vals])
        eve_means[rk] = round(_mean(a_vals), 3)
        peer_means[rk] = round(_mean(b_vals), 3)
        paired_deltas[rk] = PairedMetricDelta(
            metric=rk,
            eve_mean=eve_means[rk],
            peer_mean=peer_means[rk],
            delta=round(delta, 3),
            ci95_low=round(ci_lo, 3),
            ci95_high=round(ci_hi, 3),
            wilcoxon_p=round(w_p, 4) if w_p is not None else None,
            mcnemar_p=round(m_p, 4) if m_p is not None else None,
            n_paired=len(paired_qids),
        )

    # Pairwise wins/ties/losses (explicit blind pairwise if provided, else R1+R4 composite)
    pair_j = [
        j
        for j in pairwise
        if {j.arm_a, j.arm_b} == {eve_arm, peer_arm} and j.question_id in set(paired_qids)
    ]
    wins = ties = losses = 0
    if pair_j:
        for j in pair_j:
            if j.winner == "tie":
                ties += 1
            elif (j.arm_a == eve_arm and j.winner == "arm_a") or (
                j.arm_b == eve_arm and j.winner == "arm_b"
            ):
                wins += 1
            else:
                losses += 1
        elo = bradley_terry_elo(pair_j, [eve_arm, peer_arm])
    else:
        synth_j: list[PairwiseJudgement] = []
        for qid in paired_qids:
            sa = score_map[(qid, eve_arm)]
            sb = score_map[(qid, peer_arm)]
            ca = 0.5 * sa.r1_accuracy + 0.25 * sa.r2_provenance + 0.25 * sa.r4_trust_calibration
            cb = 0.5 * sb.r1_accuracy + 0.25 * sb.r2_provenance + 0.25 * sb.r4_trust_calibration
            if ca - cb >= 0.25:
                wins += 1
                w: Literal["arm_a", "arm_b", "tie"] = "arm_a"
            elif cb - ca >= 0.25:
                losses += 1
                w = "arm_b"
            else:
                ties += 1
                w = "tie"
            synth_j.append(
                PairwiseJudgement(
                    question_id=qid,
                    matchup_id=eff_matchup_id,
                    track=track,
                    arm_a=eve_arm,
                    arm_b=peer_arm,
                    winner=w,
                )
            )
        elo = bradley_terry_elo(synth_j, [eve_arm, peer_arm])

    # Stratified breakdowns: source_collection, in_eve_index, domain, archetype
    strata: list[StratumComparison] = []
    strata_groups: dict[tuple[str, str], list[str]] = defaultdict(list)
    for qid in paired_qids:
        q = q_map[qid]
        strata_groups[("source_collection", q.source_collection)].append(qid)
        if q.in_eve_index is not None:
            strata_groups[("in_eve_index", str(q.in_eve_index).lower())].append(qid)
        strata_groups[("domain", q.domain)].append(qid)
        strata_groups[("archetype", q.archetype.value)].append(qid)

    for (stype, sval), qids in sorted(strata_groups.items()):
        e_r1 = _mean([score_map[(i, eve_arm)].r1_accuracy for i in qids])
        p_r1 = _mean([score_map[(i, peer_arm)].r1_accuracy for i in qids])
        e_r4 = _mean([score_map[(i, eve_arm)].r4_trust_calibration for i in qids])
        p_r4 = _mean([score_map[(i, peer_arm)].r4_trust_calibration for i in qids])
        e_hits: list[float] = []
        p_hits: list[float] = []
        for i in qids:
            esig = score_map[(i, eve_arm)].signals
            if esig is not None and esig.paper_hit_at_k is not None:
                e_hits.append(1.0 if esig.paper_hit_at_k else 0.0)
            psig = score_map[(i, peer_arm)].signals
            if psig is not None and psig.paper_hit_at_k is not None:
                p_hits.append(1.0 if psig.paper_hit_at_k else 0.0)
        strata.append(
            StratumComparison(
                stratum_type=stype,
                stratum_value=sval,
                n_paired=len(qids),
                eve_r1=round(e_r1, 3),
                peer_r1=round(p_r1, 3),
                delta_r1=round(e_r1 - p_r1, 3),
                eve_r4=round(e_r4, 3),
                peer_r4=round(p_r4, 3),
                delta_r4=round(e_r4 - p_r4, 3),
                eve_paper_hit_rate=round(_mean(e_hits), 3) if e_hits else None,
                peer_paper_hit_rate=round(_mean(p_hits), 3) if p_hits else None,
            )
        )

    verdict, r7_summary, r7_conditions = classify_r7_verdict(
        eve_means=eve_means,
        peer_means=peer_means,
        paired_deltas=paired_deltas,
        strata=strata,
        wins=wins,
        losses=losses,
    )

    return TrackComparison(
        matchup_id=eff_matchup_id,
        track=track,
        eve_arm=eve_arm,
        peer_arm=peer_arm,
        n_paired=len(paired_qids),
        eve_snapshot=snapshots_by_arm.get(eve_arm),
        peer_snapshot=snapshots_by_arm.get(peer_arm),
        eve_rubric_means=eve_means,
        peer_rubric_means=peer_means,
        paired_deltas=paired_deltas,
        wins=wins,
        ties=ties,
        losses=losses,
        elo_eve=elo.get(eve_arm),
        elo_peer=elo.get(peer_arm),
        strata=strata,
        r7_verdict=verdict,
        r7_summary=r7_summary,
        r7_conditions=r7_conditions,
    )


def _merge_stage_timings(
    *,
    explicit_timings: Sequence[StageTiming],
    split: SplitManifest,
    arm_summaries: Sequence[ArmSummary],
    resp_by_arm: dict[str, list[ArmResponse]],
    judgements_payload: dict[str, Any] | None,
    scoring_duration_s: float,
    scoring_started_at: str,
    scoring_ended_at: str,
    total_scored: int,
) -> list[StageTiming]:
    """Combine measured stage logs with snapshot/split/response-derived fallback timings."""
    merged: list[StageTiming] = []
    seen_keys: set[tuple[str, str | None, float, str | None]] = set()

    def _add(item: StageTiming) -> None:
        key = (item.stage, item.started_at, round(item.duration_s, 4), item.arm_id)
        if key not in seen_keys:
            seen_keys.add(key)
            merged.append(item)

    for t in explicit_timings:
        _add(t)

    has_sampling = any(t.stage == "sampling" or t.component == "sampling" for t in merged)
    if not has_sampling and split.sampling_duration_s is not None:
        _add(
            StageTiming(
                stage="sampling",
                component="sampling",
                label=f"Dataset Sampling ({split.preset}, n={split.total_questions})",
                duration_s=round(max(0.0, float(split.sampling_duration_s)), 4),
                item_count=split.total_questions,
                source="measured",
            )
        )

    has_judging = any(
        t.stage in {"llm_judging", "judging", "blind_judging"} for t in merged
    )
    if not has_judging and isinstance(judgements_payload, dict):
        raw_jd = judgements_payload.get("judging_duration_s")
        if raw_jd is None:
            raw_jd = judgements_payload.get("duration_s")
        if isinstance(raw_jd, (int, float)) and raw_jd >= 0:
            n_j = len(judgements_payload.get("rubric_judgements") or [])
            _add(
                StageTiming(
                    stage="llm_judging",
                    component="llm_judging",
                    label="Host Agent Blind LLM Judging",
                    duration_s=round(float(raw_jd), 3),
                    item_count=n_j or split.total_questions,
                    source="measured",
                )
            )

    arms_with_timing = {t.arm_id for t in merged if t.arm_id}
    for arm in arm_summaries:
        if arm.arm_id in arms_with_timing:
            continue
        is_eve = (arm.snapshot is not None and arm.snapshot.provider == "eve") or (
            arm.arm_id.startswith("eve_")
        )
        comp = "eve" if is_eve else "host_agent"
        if arm.snapshot is not None and arm.snapshot.duration_s is not None:
            _add(
                StageTiming(
                    stage=f"{comp}:{arm.arm_id}",
                    component=comp,
                    label=arm.arm_id,
                    duration_s=round(max(0.0, float(arm.snapshot.duration_s)), 3),
                    item_count=arm.n_questions,
                    arm_id=arm.arm_id,
                    source="measured",
                )
            )
        else:
            lats = [
                r.latency_s
                for r in resp_by_arm.get(arm.arm_id, [])
                if r.latency_s is not None and r.latency_s >= 0
            ]
            if lats:
                _add(
                    StageTiming(
                        stage=f"{comp}:{arm.arm_id}",
                        component=comp,
                        label=f"{arm.arm_id} (sum of response latencies)",
                        duration_s=round(sum(lats), 3),
                        item_count=len(lats),
                        arm_id=arm.arm_id,
                        source="derived_from_responses",
                    )
                )

    has_scoring = any(t.stage == "scoring" or t.component == "scoring" for t in merged)
    if not has_scoring:
        _add(
            StageTiming(
                stage="scoring",
                component="scoring",
                label="R1-R7 Deterministic Scoring & Paired Statistics",
                duration_s=round(max(0.0, scoring_duration_s), 4),
                started_at=scoring_started_at,
                ended_at=scoring_ended_at,
                item_count=total_scored,
                source="measured",
            )
        )

    return merged


def summarize_benchmark(
    split: SplitManifest,
    responses: Sequence[ArmResponse],
    *,
    snapshots: Sequence[SystemSnapshot] = (),
    judgements_payload: dict[str, Any] | None = None,
    blind_key: dict[str, Any] | None = None,
    track_pairs: Sequence[TrackPairInput] = DEFAULT_TRACK_PAIRS,
    benchmark_id: str | None = None,
    generation_prompt: str | None = None,
    stage_timings: Sequence[StageTiming] = (),
) -> BenchmarkSummary:
    """Compute complete R1-R7 ``BenchmarkSummary`` across all arms and paired tracks."""
    scoring_started_at = datetime.now(UTC).isoformat()
    t_score0 = time.perf_counter()
    q_map = {q.id: q for q in split.questions}
    dedup: dict[tuple[str, str], ArmResponse] = {}
    for r in responses:
        if r.question_id in q_map:
            dedup[(r.question_id, r.arm_id)] = r
    valid_responses = list(dedup.values())

    base_scores = [
        score_response(q_map[r.question_id], r, all_responses=valid_responses)
        for r in valid_responses
    ]
    pairwise: list[PairwiseJudgement] = []
    if judgements_payload is not None and blind_key is not None:
        scores, pairwise = apply_blind_judgements(base_scores, judgements_payload, blind_key)
    else:
        scores = base_scores

    score_map = {(s.question_id, s.arm_id): s for s in scores}
    snaps_by_arm = {sn.arm_id: sn for sn in snapshots}

    # Aggregate per-arm summaries
    resp_by_arm: dict[str, list[ArmResponse]] = defaultdict(list)
    for r in valid_responses:
        resp_by_arm[r.arm_id].append(r)

    arm_summaries: list[ArmSummary] = []
    for aid in sorted(resp_by_arm):
        arm_resps = resp_by_arm[aid]
        arm_scores = [score_map[(r.question_id, aid)] for r in arm_resps]
        rubric_means = {
            rk: round(_mean([s.as_rubric_dict()[rk] for s in arm_scores]), 3) for rk in RUBRIC_KEYS
        }
        outcome_counts = dict(Counter(s.outcome_category.value for s in arm_scores))
        failure_counts = dict(
            Counter(
                s.failure_attribution.value
                for s in arm_scores
                if s.failure_attribution != FailureAttribution.NONE
            )
        )
        lats = [r.latency_s for r in arm_resps if r.latency_s is not None]
        toks = [r.total_tokens for r in arm_resps if r.total_tokens is not None]
        execs = [
            1.0 if (s.signals and s.signals.exec_ok) else 0.0
            for s in arm_scores
            if s.signals and s.signals.exec_ok is not None
        ]
        hits = [
            1.0 if (s.signals and s.signals.paper_hit_at_k) else 0.0
            for s in arm_scores
            if s.signals and s.signals.paper_hit_at_k is not None
        ]

        in_idx = [s.r1_accuracy for s in arm_scores if q_map[s.question_id].in_eve_index is True]
        out_idx = [s.r1_accuracy for s in arm_scores if q_map[s.question_id].in_eve_index is False]
        eve_col = [
            s.r1_accuracy
            for s in arm_scores
            if q_map[s.question_id].source_collection == "eve_jan2026"
        ]
        web_col = [
            s.r1_accuracy
            for s in arm_scores
            if q_map[s.question_id].source_collection == "websearch"
        ]
        dom_buckets: dict[str, list[float]] = defaultdict(list)
        for s in arm_scores:
            dom_buckets[q_map[s.question_id].domain].append(s.r1_accuracy)

        arm_summaries.append(
            ArmSummary(
                arm_id=aid,
                modality=arm_resps[0].modality,
                n_questions=len(arm_resps),
                snapshot=snaps_by_arm.get(aid),
                rubric_means=rubric_means,
                outcome_counts=outcome_counts,
                failure_counts=failure_counts,
                median_latency_s=_percentile(lats, 50.0),
                p95_latency_s=_percentile(lats, 95.0),
                mean_tokens=round(_mean([float(t) for t in toks]), 1) if toks else None,
                total_tokens=sum(toks),
                exec_ok_rate=round(_mean(execs), 3) if execs else None,
                paper_hit_rate=round(_mean(hits), 3) if hits else None,
                mean_r1_in_index=round(_mean(in_idx), 3) if in_idx else None,
                mean_r1_out_of_index=round(_mean(out_idx), 3) if out_idx else None,
                mean_r1_eve_jan2026=round(_mean(eve_col), 3) if eve_col else None,
                mean_r1_websearch=round(_mean(web_col), 3) if web_col else None,
                domain_r1={d: round(_mean(v), 3) for d, v in sorted(dom_buckets.items())},
            )
        )

    comparisons: list[TrackComparison] = []
    for raw_pair in track_pairs:
        matchup = _normalize_matchup(raw_pair)
        comp = _build_track_comparison(
            matchup.track,
            matchup.eve_arm,
            matchup.peer_arm,
            matchup_id=matchup.matchup_id,
            split=split,
            score_map=score_map,
            snapshots_by_arm=snaps_by_arm,
            pairwise=pairwise,
        )
        if comp is not None:
            comparisons.append(comp)

    ts = datetime.now(UTC)
    scoring_duration_s = round(time.perf_counter() - t_score0, 4)
    effective_prompt = (
        generation_prompt.strip()
        if isinstance(generation_prompt, str) and generation_prompt.strip()
        else split.generation_prompt.strip()
    )
    merged_timings = _merge_stage_timings(
        explicit_timings=stage_timings,
        split=split,
        arm_summaries=arm_summaries,
        resp_by_arm=resp_by_arm,
        judgements_payload=judgements_payload,
        scoring_duration_s=scoring_duration_s,
        scoring_started_at=scoring_started_at,
        scoring_ended_at=ts.isoformat(),
        total_scored=len(valid_responses),
    )
    return BenchmarkSummary(
        benchmark_id=benchmark_id or f"eobench_{ts.strftime('%Y%m%dT%H%M%SZ')}",
        created_at=ts.isoformat(),
        split_id=split.split_id,
        total_questions=len(split.questions),
        has_reference_answers=any(bool(q.reference_answer) for q in split.questions),
        generation_prompt=effective_prompt,
        stage_timings=merged_timings,
        arms=arm_summaries,
        track_comparisons=comparisons,
        per_question_scores=scores,
        pairwise_judgements=pairwise,
    )


def compare_runs(
    split: SplitManifest,
    *,
    eve_responses: Sequence[ArmResponse],
    peer_responses: Sequence[ArmResponse],
    eve_arm: str,
    peer_arm: str,
    track: BenchmarkTrack = BenchmarkTrack.TRACK5_EVOLUTION,
    eve_label: str | None = None,
    peer_label: str | None = None,
    eve_snapshot: SystemSnapshot | None = None,
    peer_snapshot: SystemSnapshot | None = None,
    generation_prompt: str | None = None,
    stage_timings: Sequence[StageTiming] = (),
) -> BenchmarkSummary:
    """Compare two separate runs (e.g. Track 5 EVE v2.0 vs. v1.9.1) on the same split."""
    a_id = eve_label or (f"{eve_arm}__new" if eve_arm == peer_arm else eve_arm)
    b_id = peer_label or (f"{peer_arm}__base" if eve_arm == peer_arm else peer_arm)

    relabeled_a = [
        r.model_copy(update={"arm_id": a_id}) for r in eve_responses if r.arm_id == eve_arm
    ]
    relabeled_b = [
        r.model_copy(update={"arm_id": b_id}) for r in peer_responses if r.arm_id == peer_arm
    ]
    snaps: list[SystemSnapshot] = []
    if eve_snapshot is not None:
        snaps.append(eve_snapshot.model_copy(update={"arm_id": a_id}))
    if peer_snapshot is not None:
        snaps.append(peer_snapshot.model_copy(update={"arm_id": b_id}))

    return summarize_benchmark(
        split,
        relabeled_a + relabeled_b,
        snapshots=snaps,
        track_pairs=(
            TrackMatchup(
                matchup_id=f"{track.value}_{a_id}_vs_{b_id}",
                track=track,
                eve_arm=a_id,
                peer_arm=b_id,
            ),
        ),
        benchmark_id=f"compare_{a_id}_vs_{b_id}",
        generation_prompt=generation_prompt,
        stage_timings=stage_timings,
    )
