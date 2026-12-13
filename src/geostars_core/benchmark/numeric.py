"""Multi-result, unit-aware numeric extraction and scope-matched scoring for EOQA benchmarks.

Supports:
- Structured ``<RESULT>`` XML blocks (numeric-only code outputs from ``geostars-gee-analysis``).
- Multi-source retrieval outputs (``geostars-litwebreview`` and EVE RAG) returning multiple
  estimates across different time windows, spatial extents, or measurement methods.
- Reference ``answer`` paragraphs containing ``±`` uncertainties, ``~`` approximate
  values, numeric ranges (``2500-3000``, ``0.3 to 0.6``), Unicode minus (``\u2212``), and EO units.
"""

from __future__ import annotations

import math
import re
from collections.abc import Sequence
from dataclasses import dataclass

from geostars_core.benchmark.models import ExtractedClaim
from geostars_core.core.errors import PipelineError
from geostars_core.pipelines.structured_output import parse_result_xml

# Unit canonicalization: raw normalized token -> (family, canonical_unit, multiplier_to_canonical)
_UNIT_MAP: dict[str, tuple[str, str, float]] = {
    # Area -> km²
    "km²": ("area", "km²", 1.0),
    "km2": ("area", "km²", 1.0),
    "km^2": ("area", "km²", 1.0),
    "sq km": ("area", "km²", 1.0),
    "ha": ("area", "km²", 0.01),
    "hectare": ("area", "km²", 0.01),
    "hectares": ("area", "km²", 0.01),
    "m²": ("area", "km²", 1e-6),
    "m2": ("area", "km²", 1e-6),
    "m^2": ("area", "km²", 1e-6),
    # Length -> m
    "km": ("length", "m", 1000.0),
    "m": ("length", "m", 1.0),
    "meter": ("length", "m", 1.0),
    "meters": ("length", "m", 1.0),
    "metre": ("length", "m", 1.0),
    "metres": ("length", "m", 1.0),
    "m a.s.l.": ("length", "m", 1.0),
    "m asl": ("length", "m", 1.0),
    "cm": ("length", "m", 0.01),
    "mm": ("length", "m", 0.001),
    # Velocity / rate -> m/yr
    "km/yr": ("rate_len", "m/yr", 1000.0),
    "km/year": ("rate_len", "m/yr", 1000.0),
    "km yr⁻¹": ("rate_len", "m/yr", 1000.0),
    "km yr-1": ("rate_len", "m/yr", 1000.0),
    "m/yr": ("rate_len", "m/yr", 1.0),
    "m/year": ("rate_len", "m/yr", 1.0),
    "m yr⁻¹": ("rate_len", "m/yr", 1.0),
    "m yr-1": ("rate_len", "m/yr", 1.0),
    "cm/yr": ("rate_len", "m/yr", 0.01),
    "cm/year": ("rate_len", "m/yr", 0.01),
    "cm yr⁻¹": ("rate_len", "m/yr", 0.01),
    "mm/yr": ("rate_len", "m/yr", 0.001),
    "mm/year": ("rate_len", "m/yr", 0.001),
    "mm yr⁻¹": ("rate_len", "m/yr", 0.001),
    # Volume & volume rate -> km³ / km³/yr
    "km³": ("volume", "km³", 1.0),
    "km3": ("volume", "km³", 1.0),
    "m³": ("volume", "km³", 1e-9),
    "m3": ("volume", "km³", 1e-9),
    "km³/yr": ("volume_rate", "km³/yr", 1.0),
    "km3/yr": ("volume_rate", "km³/yr", 1.0),
    "km³/year": ("volume_rate", "km³/yr", 1.0),
    "gt/yr": ("mass_rate", "Gt/yr", 1.0),
    "gt/year": ("mass_rate", "Gt/yr", 1.0),
    "gt": ("mass", "Gt", 1.0),
    # Percentage
    "%": ("percent", "%", 1.0),
    "percent": ("percent", "%", 1.0),
    # Temperature (handled with offset for K -> °C)
    "°c": ("temp", "°C", 1.0),
    "c": ("temp", "°C", 1.0),
    "k": ("temp", "°C", 1.0),
    # Time -> days
    "days": ("time", "days", 1.0),
    "day": ("time", "days", 1.0),
    "months": ("time", "days", 30.4375),
    "month": ("time", "days", 30.4375),
    "years": ("time", "days", 365.25),
    "year": ("time", "days", 365.25),
    "hours": ("time", "days", 1.0 / 24.0),
    "hour": ("time", "days", 1.0 / 24.0),
    # Angle
    "°": ("angle", "degrees", 1.0),
    "deg": ("angle", "degrees", 1.0),
    "degree": ("angle", "degrees", 1.0),
    "degrees": ("angle", "degrees", 1.0),
}

_UNIT_ALT = (
    r"km³/yr|km3/yr|km³/year|km²|km2|km\^2|sq\s*km|m²|m2|m\^2|km³|km3|m³|m3|"
    r"km/yr|km/year|km\s*yr⁻¹|km\s*yr-1|m/yr|m/year|m\s*yr⁻¹|m\s*yr-1|"
    r"cm/yr|cm/year|cm\s*yr⁻¹|mm/yr|mm/year|mm\s*yr⁻¹|"
    r"m\s*a\.s\.l\.|m\s*asl|hectares?|ha|meters?|metres?|km|cm|mm|m|"
    r"Gt/yr|Gt/year|Gt|°C|percent|%|days?|months?|years?|hours?|degrees?|deg|°"
)

_NUM_PAT = r"[+\-\u2212]?\d[\d,]*(?:\.\d+)?"

_CLAIM_RE = re.compile(
    rf"(?:(?P<approx>[~≈±])\s*)?"
    rf"(?P<num>{_NUM_PAT})"
    rf"(?:\s*(?:±|\+/-)\s*(?P<unc>\d[\d,]*(?:\.\d+)?)"
    rf"|\s*(?:to|[-\u2013\u2014])\s*(?P<high>{_NUM_PAT}))?"
    rf"\s*(?P<unit>{_UNIT_ALT})?(?![A-Za-z0-9_])",
    re.IGNORECASE,
)

_YEAR_PREFIX_RE = re.compile(
    r"\b(in|from|between|during|since|until|through|by|of|year|period|january|february|"
    r"march|april|may|june|july|august|september|october|november|december)\s+$",
    re.IGNORECASE,
)

_STOPWORDS = frozenset(
    {
        "the",
        "and",
        "for",
        "with",
        "from",
        "that",
        "this",
        "were",
        "was",
        "are",
        "over",
        "into",
        "during",
        "between",
        "within",
        "about",
        "approximately",
        "roughly",
        "while",
        "when",
        "where",
        "which",
        "across",
        "using",
    }
)


def normalize_unit(unit: str) -> tuple[str, str, float]:
    """Return ``(unit_family, canonical_unit, scale_factor)`` for an EO unit string."""
    cleaned = re.sub(r"\s+", " ", unit.strip()).lower()
    if not cleaned:
        return ("", "", 1.0)
    if cleaned in _UNIT_MAP:
        return _UNIT_MAP[cleaned]
    return ("other", unit.strip(), 1.0)


def convert_to_canonical(value: float, unit: str) -> tuple[float, str, str]:
    """Convert ``value`` with ``unit`` into canonical SI/EO units."""
    family, canon, factor = normalize_unit(unit)
    cleaned = unit.strip().lower()
    if family == "temp" and cleaned == "k":
        return (value - 273.15, canon, family)
    return (value * factor, canon, family)


def _parse_float(raw: str) -> float | None:
    cleaned = raw.replace(",", "").replace("\u2212", "-").strip()
    if cleaned in {"", "-", "+", ".", "-.", "+."}:
        return None
    try:
        val = float(cleaned)
    except ValueError:
        return None
    return val if math.isfinite(val) else None


def _looks_like_calendar_year(
    val: float,
    high: float | None,
    unit: str,
    prefix: str,
) -> bool:
    if unit:
        return False
    is_year_int = val.is_integer() and 1950 <= val <= 2035
    if not is_year_int:
        return False
    if high is not None and high.is_integer() and 1950 <= high <= 2035 and high >= val:
        return True
    return bool(_YEAR_PREFIX_RE.search(prefix))


def extract_claims_from_text(
    text: str,
    *,
    source_ref: str = "",
    comparability: str = "",
) -> list[ExtractedClaim]:
    """Extract quantitative EO claims from ``<RESULT>`` XML or free prose."""
    if not text or not text.strip():
        return []

    claims: list[ExtractedClaim] = []
    if "<RESULT>" in text:
        try:
            items = parse_result_xml(text)
            for item in items:
                if isinstance(item.value, (int, float)) and math.isfinite(float(item.value)):
                    val = float(item.value)
                    c_val, c_unit, fam = convert_to_canonical(val, item.units)
                    claims.append(
                        ExtractedClaim(
                            value=val,
                            unit=item.units,
                            canonical_unit=c_unit,
                            canonical_value=c_val,
                            unit_family=fam,
                            variable_name=item.variable_name,
                            scope_text=f"{item.variable_name} {item.units}".strip(),
                            source_ref=source_ref or "xml_result",
                            comparability=comparability,
                            raw_text=f"{item.variable_name}={item.value} {item.units}".strip(),
                        )
                    )
        except PipelineError:
            pass
        if claims:
            return claims

    for match in _CLAIM_RE.finditer(text):
        # Skip digits embedded inside alphanumeric tokens like Sentinel-2, B8A, 10.3390/s24113327
        start = match.start()
        if start > 0 and (text[start - 1].isalnum() or text[start - 1] in {"/", "_"}):
            continue
        if start >= 2 and text[start - 1] == "-" and text[start - 2].isalpha():
            continue

        parsed_val = _parse_float(match.group("num"))
        if parsed_val is None:
            continue
        unc = _parse_float(match.group("unc")) if match.group("unc") else None
        high = _parse_float(match.group("high")) if match.group("high") else None
        unit = (match.group("unit") or "").strip()
        approx = bool(match.group("approx"))

        prefix = text[max(0, start - 32) : start]
        if _looks_like_calendar_year(parsed_val, high, unit, prefix):
            continue

        # Skip bare single-digit integers without units unless quantitative context is nearby
        if (
            not unit
            and high is None
            and unc is None
            and abs(parsed_val) < 10
            and parsed_val.is_integer()
            and not re.search(
                r"\b(exceeded|times|events?|households?|bands?|days?|years?|months?|count|drop)\b",
                text[max(0, start - 35) : min(len(text), match.end() + 25)],
                re.IGNORECASE,
            )
        ):
            continue

        context_window = text[max(0, start - 55) : min(len(text), match.end() + 45)].strip()
        if high is not None:
            low_v, high_v = (parsed_val, high) if parsed_val <= high else (high, parsed_val)
            c_low, c_unit, fam = convert_to_canonical(low_v, unit)
            c_high, _, _ = convert_to_canonical(high_v, unit)
            mid = (low_v + high_v) / 2.0
            c_mid = (c_low + c_high) / 2.0
            claims.append(
                ExtractedClaim(
                    value=mid,
                    range_low=low_v,
                    range_high=high_v,
                    uncertainty=unc,
                    approximate=approx,
                    unit=unit,
                    canonical_unit=c_unit,
                    canonical_value=c_mid,
                    canonical_low=c_low,
                    canonical_high=c_high,
                    unit_family=fam,
                    scope_text=context_window,
                    source_ref=source_ref,
                    comparability=comparability,
                    raw_text=match.group(0).strip(),
                )
            )
        else:
            c_val, c_unit, fam = convert_to_canonical(parsed_val, unit)
            c_unc: float | None = None
            if unc is not None:
                _, _, factor = normalize_unit(unit)
                c_unc = abs(unc * factor)
            claims.append(
                ExtractedClaim(
                    value=parsed_val,
                    uncertainty=c_unc if c_unc is not None else unc,
                    approximate=approx,
                    unit=unit,
                    canonical_unit=c_unit,
                    canonical_value=c_val,
                    unit_family=fam,
                    scope_text=context_window,
                    source_ref=source_ref,
                    comparability=comparability,
                    raw_text=match.group(0).strip(),
                )
            )
    return claims


def _scope_tokens(text: str) -> set[str]:
    return {
        tok
        for tok in re.findall(r"[a-z0-9]{3,}", text.lower())
        if tok not in _STOPWORDS and not tok.isdigit()
    }


def _scope_similarity(a: str, b: str) -> float:
    ta = _scope_tokens(a)
    tb = _scope_tokens(b)
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def _claim_relative_error(ref: ExtractedClaim, cand: ExtractedClaim) -> tuple[float, bool]:
    """Return ``(relative_error, unit_compatible)`` between reference and candidate claim."""
    ref_v = ref.canonical_value if ref.canonical_value is not None else ref.value
    cand_v = cand.canonical_value if cand.canonical_value is not None else cand.value
    if ref_v is None or cand_v is None:
        return (math.inf, False)

    unit_compatible = (
        ref.unit_family == cand.unit_family or not ref.unit_family or not cand.unit_family
    )
    if not unit_compatible:
        return (math.inf, False)

    # Range overlap / containment check
    if ref.canonical_low is not None and ref.canonical_high is not None:
        if cand.canonical_low is not None and cand.canonical_high is not None:
            if not (
                cand.canonical_high < ref.canonical_low or cand.canonical_low > ref.canonical_high
            ):
                return (0.0, True)
            gap = min(
                abs(cand.canonical_low - ref.canonical_high),
                abs(ref.canonical_low - cand.canonical_high),
            )
            denom = max(abs(ref_v), 1e-9)
            return (gap / denom, True)
        if ref.canonical_low <= cand_v <= ref.canonical_high:
            return (0.0, True)
        gap = min(abs(cand_v - ref.canonical_low), abs(cand_v - ref.canonical_high))
        denom = max(abs(ref_v), 1e-9)
        return (gap / denom, True)

    if cand.canonical_low is not None and cand.canonical_high is not None:
        if cand.canonical_low <= ref_v <= cand.canonical_high:
            return (0.0, True)
        gap = min(abs(ref_v - cand.canonical_low), abs(ref_v - cand.canonical_high))
        denom = max(abs(ref_v), 1e-9)
        return (gap / denom, True)

    # Uncertainty tolerance check (e.g., 196 ± 37)
    abs_diff = abs(cand_v - ref_v)
    if ref.uncertainty is not None and ref.uncertainty > 0 and abs_diff <= ref.uncertainty:
        return (0.0, True)
    if abs(ref_v) < 1e-9:
        return (0.0 if abs_diff <= 1e-6 else abs_diff, True)
    return (abs_diff / abs(ref_v), True)


@dataclass(frozen=True)
class NumericMatchSummary:
    """Scope-matched multi-claim comparison summary for R1."""

    ref_count: int
    cand_count: int
    matched_5pct: int
    matched_15pct: int
    matched_2x: int
    recall_5pct: float | None
    recall_15pct: float | None
    median_rel_error: float | None
    range_coverage_rate: float | None
    unit_accuracy_rate: float | None


def score_numeric_claims(
    ref_claims: Sequence[ExtractedClaim],
    cand_claims: Sequence[ExtractedClaim],
) -> NumericMatchSummary:
    """Compare reference claims against a candidate claim set (multi-result & numeric-only fair).

    Each reference claim is matched to the best scope- and unit-compatible candidate claim.
    Candidates tagged ``not_comparable`` are excluded from hard matching so clearly labeled
    out-of-scope context never penalizes a retrieval arm.
    """
    eligible_cands = [
        c for c in cand_claims if c.comparability not in {"not_comparable", "contextual_only"}
    ]
    if not eligible_cands:
        eligible_cands = list(cand_claims)

    if not ref_claims:
        return NumericMatchSummary(
            ref_count=0,
            cand_count=len(cand_claims),
            matched_5pct=0,
            matched_15pct=0,
            matched_2x=0,
            recall_5pct=None,
            recall_15pct=None,
            median_rel_error=None,
            range_coverage_rate=None,
            unit_accuracy_rate=None,
        )

    if not eligible_cands:
        return NumericMatchSummary(
            ref_count=len(ref_claims),
            cand_count=0,
            matched_5pct=0,
            matched_15pct=0,
            matched_2x=0,
            recall_5pct=0.0,
            recall_15pct=0.0,
            median_rel_error=None,
            range_coverage_rate=0.0,
            unit_accuracy_rate=0.0,
        )

    matched_5 = 0
    matched_15 = 0
    matched_2x = 0
    unit_ok = 0
    range_covered = 0
    best_errors: list[float] = []

    for ref in ref_claims:
        best_err = math.inf
        best_score = -math.inf
        best_unit_ok = False
        # Multi-source credible range check across all unit-compatible candidate claims
        compat_vals: list[float] = []

        for cand in eligible_cands:
            err, u_ok = _claim_relative_error(ref, cand)
            if not u_ok:
                continue
            if cand.canonical_value is not None:
                compat_vals.append(cand.canonical_value)
            sim = _scope_similarity(ref.scope_text, cand.scope_text)
            # Composite matching score favors both numeric accuracy and matching scope context
            comp = -min(err, 10.0) + 0.15 * sim
            if comp > best_score:
                best_score = comp
                best_err = err
                best_unit_ok = bool(
                    (ref.unit_family and ref.unit_family == cand.unit_family) or not ref.unit_family
                )

        if math.isfinite(best_err):
            best_errors.append(best_err)
            if best_err <= 0.05:
                matched_5 += 1
            if best_err <= 0.15:
                matched_15 += 1
            if best_err <= 1.0:
                matched_2x += 1
            if best_unit_ok:
                unit_ok += 1

        ref_v = ref.canonical_value if ref.canonical_value is not None else ref.value
        if ref_v is not None and len(compat_vals) >= 2:
            if min(compat_vals) <= ref_v <= max(compat_vals):
                range_covered += 1
        elif math.isfinite(best_err) and best_err <= 0.15:
            range_covered += 1

    n_ref = len(ref_claims)
    med_err: float | None = None
    if best_errors:
        sorted_errs = sorted(best_errors)
        mid = len(sorted_errs) // 2
        med_err = (
            sorted_errs[mid]
            if len(sorted_errs) % 2 == 1
            else (sorted_errs[mid - 1] + sorted_errs[mid]) / 2.0
        )

    return NumericMatchSummary(
        ref_count=n_ref,
        cand_count=len(cand_claims),
        matched_5pct=matched_5,
        matched_15pct=matched_15,
        matched_2x=matched_2x,
        recall_5pct=matched_5 / n_ref,
        recall_15pct=matched_15 / n_ref,
        median_rel_error=med_err,
        range_coverage_rate=range_covered / n_ref,
        unit_accuracy_rate=unit_ok / n_ref,
    )
