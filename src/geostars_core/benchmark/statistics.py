"""Pure-Python paired statistical tests, Bradley-Terry Elo, and R7 verdict classifier."""

from __future__ import annotations

import math
import random
from collections.abc import Sequence

from geostars_core.benchmark.models import (
    PairedMetricDelta,
    PairwiseJudgement,
    StratumComparison,
    WorthwhileVerdict,
)


def paired_bootstrap_ci(
    vals_a: Sequence[float],
    vals_b: Sequence[float],
    *,
    n_resamples: int = 2000,
    seed: int = 42,
) -> tuple[float, float, float]:
    """Compute paired mean delta ``mean(a - b)`` and percentile 95% bootstrap CI."""
    if len(vals_a) != len(vals_b):
        raise ValueError("Paired sequences must have identical lengths.")
    n = len(vals_a)
    if n == 0:
        return (0.0, 0.0, 0.0)
    diffs = [float(a) - float(b) for a, b in zip(vals_a, vals_b, strict=True)]
    mean_delta = sum(diffs) / n
    if n == 1:
        return (mean_delta, mean_delta, mean_delta)

    rng = random.Random(seed)
    boot_means: list[float] = []
    for _ in range(n_resamples):
        sample_sum = 0.0
        for _ in range(n):
            sample_sum += diffs[rng.randrange(n)]
        boot_means.append(sample_sum / n)
    boot_means.sort()
    lo_idx = max(0, int(0.025 * n_resamples))
    hi_idx = min(n_resamples - 1, int(0.975 * n_resamples))
    return (mean_delta, boot_means[lo_idx], boot_means[hi_idx])


def mcnemar_test(pass_a: Sequence[bool], pass_b: Sequence[bool]) -> float | None:
    """Two-sided McNemar's test p-value for paired binary outcomes."""
    if len(pass_a) != len(pass_b):
        raise ValueError("Paired sequences must have identical lengths.")
    b = 0  # A passes, B fails
    c = 0  # A fails, B passes
    for a_ok, b_ok in zip(pass_a, pass_b, strict=True):
        if a_ok and not b_ok:
            b += 1
        elif b_ok and not a_ok:
            c += 1
    total = b + c
    if total == 0:
        return 1.0
    if total <= 25:
        # Exact two-sided binomial test
        k = min(b, c)
        tail = sum(math.comb(total, i) for i in range(k + 1)) / (2**total)
        return float(min(1.0, 2.0 * tail))
    # Continuity-corrected chi-square with 1 df -> erfc(sqrt(chi2 / 2))
    chi2 = ((abs(b - c) - 1.0) ** 2) / total
    return float(math.erfc(math.sqrt(chi2 / 2.0)))


def wilcoxon_signed_rank_test(
    vals_a: Sequence[float],
    vals_b: Sequence[float],
) -> float | None:
    """Two-sided Wilcoxon signed-rank p-value (normal approximation with tie correction)."""
    if len(vals_a) != len(vals_b):
        raise ValueError("Paired sequences must have identical lengths.")
    diffs = [float(a) - float(b) for a, b in zip(vals_a, vals_b, strict=True) if abs(a - b) > 1e-12]
    n = len(diffs)
    if n < 5:
        return None

    # Assign average ranks to |diffs|
    indexed = sorted(enumerate(diffs), key=lambda item: abs(item[1]))
    ranks = [0.0] * n
    tie_correction = 0.0
    i = 0
    while i < n:
        j = i
        while j + 1 < n and abs(abs(indexed[j + 1][1]) - abs(indexed[i][1])) <= 1e-12:
            j += 1
        avg_rank = (i + j + 2) / 2.0
        tie_len = j - i + 1
        if tie_len > 1:
            tie_correction += tie_len * (tie_len**2 - 1)
        for k in range(i, j + 1):
            ranks[indexed[k][0]] = avg_rank
        i = j + 1

    w_pos = sum(r for d, r in zip(diffs, ranks, strict=True) if d > 0)
    w_neg = sum(r for d, r in zip(diffs, ranks, strict=True) if d < 0)
    w = min(w_pos, w_neg)
    mean_w = n * (n + 1) / 4.0
    var_w = (n * (n + 1) * (2 * n + 1) - tie_correction / 2.0) / 24.0
    if var_w <= 0:
        return 1.0
    z = (abs(w - mean_w) - 0.5) / math.sqrt(var_w)
    if z <= 0:
        return 1.0
    return float(math.erfc(z / math.sqrt(2.0)))


def bradley_terry_elo(
    judgements: Sequence[PairwiseJudgement],
    arm_ids: Sequence[str],
    *,
    iterations: int = 80,
) -> dict[str, float]:
    """Compute Bradley-Terry strength ratings scaled to Elo (mean 1500)."""
    unique_arms = list(dict.fromkeys(arm_ids))
    if not unique_arms:
        return {}
    if not judgements:
        return {arm: 1500.0 for arm in unique_arms}

    wins: dict[str, float] = {arm: 0.0 for arm in unique_arms}
    matches: dict[tuple[str, str], float] = {}
    for j in judgements:
        if j.arm_a not in wins or j.arm_b not in wins or j.arm_a == j.arm_b:
            continue
        pair = (j.arm_a, j.arm_b) if j.arm_a < j.arm_b else (j.arm_b, j.arm_a)
        matches[pair] = matches.get(pair, 0.0) + 1.0
        if j.winner == "arm_a":
            wins[j.arm_a] += 1.0
        elif j.winner == "arm_b":
            wins[j.arm_b] += 1.0
        else:
            wins[j.arm_a] += 0.5
            wins[j.arm_b] += 0.5

    # Small Laplace prior (0.25) avoids divergence on undefeated arms
    strengths: dict[str, float] = {arm: 1.0 for arm in unique_arms}
    for _ in range(iterations):
        next_s: dict[str, float] = {}
        for arm in unique_arms:
            denom = 0.0
            for (u, v), n_ij in matches.items():
                if u == arm or v == arm:
                    denom += n_ij / (strengths[u] + strengths[v])
            next_s[arm] = (wins[arm] + 0.25) / (denom + 0.5) if denom > 0 else 1.0
        geo_mean = math.exp(sum(math.log(max(v, 1e-9)) for v in next_s.values()) / len(next_s))
        strengths = {k: v / geo_mean for k, v in next_s.items()}

    raw_elo = {k: 1500.0 + 400.0 * math.log10(max(v, 1e-9)) for k, v in strengths.items()}
    mean_elo = sum(raw_elo.values()) / len(raw_elo)
    return {k: round(v - mean_elo + 1500.0, 1) for k, v in raw_elo.items()}


def classify_r7_verdict(
    *,
    eve_means: dict[str, float],
    peer_means: dict[str, float],
    paired_deltas: dict[str, PairedMetricDelta],
    strata: Sequence[StratumComparison],
    wins: int,
    losses: int,
) -> tuple[WorthwhileVerdict, str, list[str]]:
    """Deterministically assign ``R7`` Worthwhile Verdict from R1-R6 paired deltas and strata."""
    d_r1 = paired_deltas.get("R1")
    d_r2 = paired_deltas.get("R2")
    d_r3 = paired_deltas.get("R3")
    d_r4 = paired_deltas.get("R4")
    d_r6 = paired_deltas.get("R6")

    core_deltas = [d.delta for d in (d_r1, d_r2, d_r3, d_r4) if d is not None]
    mean_core_delta = sum(core_deltas) / len(core_deltas) if core_deltas else 0.0
    r1_delta = d_r1.delta if d_r1 else 0.0
    r4_delta = d_r4.delta if d_r4 else 0.0
    r6_delta = d_r6.delta if d_r6 else 0.0
    r1_ci_pos = bool(d_r1 and d_r1.ci95_low > 0.0)
    r4_ci_pos = bool(d_r4 and d_r4.ci95_low > 0.0)
    r1_ci_neg = bool(d_r1 and d_r1.ci95_high < 0.0)
    r4_ci_neg = bool(d_r4 and d_r4.ci95_high < 0.0)

    niche_wins: list[str] = []
    niche_losses: list[str] = []
    for st in strata:
        if st.n_paired < 2:
            continue
        if st.delta_r1 >= 0.25 and st.delta_r4 >= 0.0:
            niche_wins.append(
                f"Advantage in {st.stratum_type}={st.stratum_value} "
                f"(n={st.n_paired}, ΔR1={st.delta_r1:+.2f}, ΔR4={st.delta_r4:+.2f})."
            )
        elif st.delta_r1 <= -0.25:
            niche_losses.append(
                f"Trails peer in {st.stratum_type}={st.stratum_value} "
                f"(n={st.n_paired}, ΔR1={st.delta_r1:+.2f}, ΔR4={st.delta_r4:+.2f})."
            )

    conditions: list[str] = []
    if (
        mean_core_delta >= 0.25
        and (r1_ci_pos or r4_ci_pos or (r1_delta >= 0.25 and r4_delta >= 0.15))
    ) and (r6_delta > -1.5):
        verdict = WorthwhileVerdict.CLEAR_ADVANTAGE
        summary = (
            f"EVE delivers a consistent net gain across core quality rubrics "
            f"(ΔR1={r1_delta:+.2f}, ΔR4={r4_delta:+.2f}, ΔR6={r6_delta:+.2f}; W/L={wins}/{losses})."
        )
        conditions.extend(niche_wins[:3])
        if niche_losses:
            conditions.append(f"Caveat: {niche_losses[0]}")
    elif niche_wins and (mean_core_delta >= -0.6 or r6_delta >= 0.4):
        verdict = WorthwhileVerdict.NICHE_ADVANTAGE
        summary = (
            f"EVE shows targeted value in specific strata despite mixed overall deltas "
            f"(ΔR1={r1_delta:+.2f}, ΔR4={r4_delta:+.2f}, ΔR6={r6_delta:+.2f})."
        )
        conditions.extend(niche_wins[:3])
        conditions.extend(niche_losses[:2])
    elif abs(mean_core_delta) < 0.20 and not r1_ci_neg and not r4_ci_neg and not r1_ci_pos:
        verdict = WorthwhileVerdict.PARITY
        summary = (
            f"EVE and peer perform within statistical parity "
            f"(ΔR1={r1_delta:+.2f}, ΔR4={r4_delta:+.2f}, ΔR6={r6_delta:+.2f})."
        )
        if r6_delta >= 0.35:
            conditions.append(
                f"Operational tie-breaker favors EVE on efficiency (ΔR6={r6_delta:+.2f})."
            )
        elif r6_delta <= -0.35:
            conditions.append(
                f"Operational tie-breaker favors peer on efficiency (ΔR6={r6_delta:+.2f})."
            )
    else:
        verdict = WorthwhileVerdict.NOT_WORTHWHILE
        summary = (
            f"EVE underperforms peer on core quality/trust rubrics without offsetting strata wins "
            f"(ΔR1={r1_delta:+.2f}, ΔR4={r4_delta:+.2f}, ΔR6={r6_delta:+.2f}; W/L={wins}/{losses})."
        )
        conditions.extend(niche_losses[:3])
        if r6_delta >= 0.5:
            conditions.append(
                f"Note: EVE was faster/cheaper (ΔR6={r6_delta:+.2f}), "
                "but quality deficit outweighs speed."
            )

    if not conditions:
        e_r1 = eve_means.get("R1", 0.0)
        e_r4 = eve_means.get("R4", 0.0)
        p_r1 = peer_means.get("R1", 0.0)
        p_r4 = peer_means.get("R4", 0.0)
        conditions.append(
            f"Mean rubric scores — EVE R1={e_r1:.2f}/R4={e_r4:.2f} "
            f"vs. Peer R1={p_r1:.2f}/R4={p_r4:.2f}."
        )
    return (verdict, summary, conditions)
