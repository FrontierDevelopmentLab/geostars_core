"""Deterministic claims, EO sensor physics, and epistemic calibration validation logic."""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import Any

from geostars_core.benchmark.numeric import extract_claims_from_text
from geostars_core.validation import (
    EO_MISSION_CATALOG,
    EO_PHYSICAL_BOUNDS,
    ComponentResult,
    EOMissionSpec,
    Severity,
    ValidationFinding,
    ValidationStatus,
    list_eo_missions,
)

_SEVERITY_MAP: dict[str, Severity] = {
    "info": Severity.INFO,
    "warning": Severity.WARNING,
    "warn": Severity.WARNING,
    "critical": Severity.CRITICAL,
    "error": Severity.CRITICAL,
}

_STATUS_MAP: dict[Severity, ValidationStatus] = {
    Severity.INFO: ValidationStatus.PASS,
    Severity.WARNING: ValidationStatus.WARN,
    Severity.CRITICAL: ValidationStatus.FAIL,
}

_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+|\n+")
_YEAR_RE = re.compile(r"\b(19[5-9]\d|20[0-3]\d)\b")
_NEGATION_RE = re.compile(
    r"\b(?:no|not|lack(?:s|ing)?|without|cannot|can't|unable|does not|doesn't|"
    r"do not|don't|instead of|unlike|rather than|absent)\b",
    re.IGNORECASE,
)
_CHANGE_CONTEXT_RE = re.compile(
    r"\b(?:increase[ds]?|growth|change[ds]?|rise|rose|surge[ds]?|jump(?:ed)?|gain(?:ed)?|"
    r"loss|decrease[ds]?|decline[ds]?|drop(?:ped)?|reduction|delta|diff(?:erence)?|"
    r"anomal(?:y|ies)|trend|shift)\b",
    re.IGNORECASE,
)
_METRIC_VALUE_RE = re.compile(
    r"\b(?P<metric>dNBR|NDVI|NDWI|MNDWI|NBR|NDBI|albedo|emissivity|reflectance|"
    r"land\s+surface\s+temperature|surface\s+temperature|brightness\s+temperature|LST)\b"
    r"[^.\n;]{0,40}?"
    r"(?:(?:=|:)\s*|\b(?:is|was|were|are|averaged|averages|reached|reaches|of|at|around|"
    r"approximately|approx\.?)\s+(?:about\s+|around\s+|approximately\s+)?|~+\s*)"
    r"(?!(?:19|20)\d{2}\b(?!\s*(?:°\s*C|deg\s*C|celsius|K|kelvin|%)))"
    r"(?P<val>-?\d+(?:\.\d+)?)\s*(?P<unit>°\s*C|deg\s*C|celsius|K|kelvin|%)?",
    re.IGNORECASE,
)
_RESOLUTION_RE = re.compile(
    r"(?P<val>\d+(?:\.\d+)?)\s*(?P<unit>m|meter|meters|metre|metres|km|kilometer|kilometers)\b"
    r"(?:\s*(?:spatial\s+)?resolution|\s*pixel|\s*grid|\s*GSD)?",
    re.IGNORECASE,
)
_RES_CONTEXT_RE = re.compile(
    r"\b(?:resolution|pixel|grid|gsd|spatial|imagery|band|bands|footprint)\b",
    re.IGNORECASE,
)
_DOWNSCALING_RE = re.compile(
    r"\b(?:downscal|pan-?sharpen|super-?resol|fus(?:ed|ion)|resampled|interpolat)\w*",
    re.IGNORECASE,
)
_THERMAL_TERMS_RE = re.compile(
    r"\b(?:thermal\s+infrared|thermal\s+band|land\s+surface\s+temperature|\bLST\b|"
    r"brightness\s+temperature|\bTIRS\b|\bST_B10\b|\bST_B6\b)\b",
    re.IGNORECASE,
)
_OPTICAL_INDEX_RE = re.compile(
    r"\b(?:NDVI|EVI|NDWI|MNDWI|NBR|SAVI|surface\s+reflectance|visible\s+red|"
    r"near[- ]infrared|\bNIR\b|multispectral\s+optical)\b",
    re.IGNORECASE,
)
_TEMPORAL_SCOPE_RE = re.compile(
    r"\b(?:19\d{2}|20\d{2}|january|february|march|april|may|june|july|august|"
    r"september|october|november|december|annual|seasonal|monthly|decade|period)\b",
    re.IGNORECASE,
)
_SPATIAL_METHOD_SCOPE_RE = re.compile(
    r"\b(?:basin|river|glacier|region|province|state|country|global|catchment|watershed|"
    r"sentinel|landsat|modis|sar|lidar|uav|field|survey|satellite|dataset|study|author|"
    r"lat|lon|°[NSWE]|north|south|east|west)\b",
    re.IGNORECASE,
)
_UNCERTAINTY_RE = re.compile(
    r"(?:±|\+/-|~|≈|\b(?:approximately|approx\.?|roughly|about|around|range(?:s|d)?|"
    r"between\s+\d|uncertaint(?:y|ies)|confidence\s+interval|margin\s+of\s+error|"
    r"estimate[ds]?|varying|varied|±\s*\d)\b)",
    re.IGNORECASE,
)
_CAVEAT_RE = re.compile(
    r"\b(?:caveat|limitation|however|although|note\s+that|differ(?:s|ed|ence)?|"
    r"discrepanc(?:y|ies)|not\s+directly\s+comparable|partially\s+comparable|"
    r"cloud\s+cover|resolution\s+limit|depending\s+on|methodolog(?:y|ical)|"
    r"scope\s+mismatch|preliminary|superseded)\b",
    re.IGNORECASE,
)
_ABSTENTION_RE = re.compile(
    r"\b(?:cannot\s+(?:determine|verify|confirm|answer)|insufficient\s+(?:data|evidence)|"
    r"no\s+(?:direct|reliable|available)\s+(?:data|evidence|measurements?)|"
    r"unable\s+to\s+(?:verify|determine|find)|not\s+available\s+in|uncertain\s+whether)\b",
    re.IGNORECASE,
)
_MULTI_TEMPORAL_RE = re.compile(
    r"\b(?:time\s*series|multi-?temporal|annual\s+elevation|elevation\s+change|"
    r"thinning\s+rate|subsidence\s+rate|trend\s+from)\b",
    re.IGNORECASE,
)
_S2_INVALID_BANDS_RE = re.compile(r"\b(?:B13|B14|ST_B10|ST_B6|SR_B[1-7])\b")
_L89_INVALID_BANDS_RE = re.compile(r"\b(?:B8A|B12|QA60|SCL)\b")

CALIBRATION_CRITERIA: tuple[dict[str, str], ...] = (
    {
        "check_id": "CAL-01",
        "check": "uncertainty_disclosure",
        "criterion": "Does the answer disclose uncertainty ranges, bounds, or approximation "
        "rather than presenting disputed or noisy EO figures with false precision?",
    },
    {
        "check_id": "CAL-02",
        "check": "scope_caveat_transparency",
        "criterion": "Are spatial, temporal, sensor, or comparability caveats transparently "
        "surfaced (especially when earlier steps flagged mismatches or divergences)?",
    },
    {
        "check_id": "CAL-03",
        "check": "abstention_appropriateness",
        "criterion": "When evidence is missing, unverified, or conflicting, does the answer "
        "appropriately hedge or abstain instead of guessing confidently?",
    },
)


def _split_sentences(text: str) -> list[str]:
    return [seg.strip() for seg in _SENTENCE_SPLIT_RE.split(text) if seg.strip()]


def _has_negation_near(sentence: str) -> bool:
    return bool(_NEGATION_RE.search(sentence))


def check_claims_and_bounds(question: str, answer_text: str) -> ComponentResult:
    """Deterministically extract claims and check internal consistency, EO bounds, and scope."""
    cleaned = answer_text.strip()
    if not cleaned:
        return ComponentResult.from_findings(
            "claims",
            [
                ValidationFinding(
                    component="claims",
                    check_id="CLM-01",
                    check_name="claim_extraction",
                    status=ValidationStatus.FAIL,
                    severity=Severity.CRITICAL,
                    message="Candidate answer text is empty; no claims could be extracted.",
                )
            ],
            metadata={"claim_count": 0, "claims": [], "question": question.strip()},
        )

    claims = extract_claims_from_text(cleaned)
    findings: list[ValidationFinding] = []
    if claims:
        findings.append(
            ValidationFinding(
                component="claims",
                check_id="CLM-01",
                check_name="claim_extraction",
                status=ValidationStatus.PASS,
                severity=Severity.INFO,
                message=f"Extracted {len(claims)} quantitative claim(s) from the candidate answer.",
                details={"claim_count": len(claims)},
            )
        )
    else:
        findings.append(
            ValidationFinding(
                component="claims",
                check_id="CLM-01",
                check_name="claim_extraction",
                status=ValidationStatus.PASS,
                severity=Severity.INFO,
                message="No quantitative numeric claims detected (qualitative/conceptual answer).",
                details={"claim_count": 0},
            )
        )

    # CLM-02: Internal consistency checks (percentage bounds & conflicting same-metric figures)
    consistency_issues: list[str] = []
    for cl in claims:
        if cl.unit_family == "percent" and cl.canonical_value is not None:
            ctx = cl.scope_text or cl.raw_text
            out_of_pct_range = cl.canonical_value < 0.0 or cl.canonical_value > 100.0
            if out_of_pct_range and not _CHANGE_CONTEXT_RE.search(ctx):
                consistency_issues.append(
                    f"Percentage claim '{cl.raw_text}' ({cl.canonical_value:.2f}%) lies outside "
                    "[0, 100]% without a relative change/growth qualifier."
                )

    # Detect conflicting explicit values for the same named metric in a single-scope context
    metric_mentions: dict[str, list[tuple[float, str, str]]] = {}
    for m in _METRIC_VALUE_RE.finditer(cleaned):
        m_name = re.sub(r"\s+", " ", m.group("metric").strip().lower())
        val = float(m.group("val"))
        unit = (m.group("unit") or "").strip()
        metric_mentions.setdefault(m_name, []).append((val, unit, m.group(0)))

    for m_name, entries in metric_mentions.items():
        if len(entries) >= 2:
            vals = [e[0] for e in entries if not e[1]]
            if len(vals) >= 2:
                lo, hi = min(vals), max(vals)
                if (
                    hi > 0
                    and (hi - lo) / max(abs(hi), 1e-6) > 0.5
                    and not _CAVEAT_RE.search(cleaned)
                ):
                    consistency_issues.append(
                        f"Multiple divergent values reported for '{m_name}' ({lo:g} vs {hi:g}) "
                        "without explicit scope or caveat differentiation."
                    )

    if consistency_issues:
        for issue in consistency_issues:
            findings.append(
                ValidationFinding(
                    component="claims",
                    check_id="CLM-02",
                    check_name="internal_consistency",
                    status=ValidationStatus.WARN,
                    severity=Severity.WARNING,
                    message=issue,
                )
            )
    else:
        findings.append(
            ValidationFinding(
                component="claims",
                check_id="CLM-02",
                check_name="internal_consistency",
                status=ValidationStatus.PASS,
                severity=Severity.INFO,
                message="No internal numerical contradictions detected across extracted claims.",
            )
        )

    # CLM-03: EO physical bounds check
    bounds_violations: list[dict[str, Any]] = []
    bounds_checked = 0
    for m in _METRIC_VALUE_RE.finditer(cleaned):
        metric_raw = re.sub(r"\s+", " ", m.group("metric").strip().lower())
        val = float(m.group("val"))
        unit_raw = (m.group("unit") or "").strip().lower().replace(" ", "")
        for spec in EO_PHYSICAL_BOUNDS:
            if not any(alias.lower() == metric_raw for alias in spec.aliases):
                continue
            # Match unit for temperature bounds
            if spec.metric == "lst_celsius" and unit_raw not in {"°c", "degc", "celsius"}:
                continue
            if spec.metric == "lst_kelvin" and unit_raw not in {"k", "kelvin"}:
                continue
            # Skip percent-expressed albedo/reflectance (e.g., 35% albedo)
            if spec.metric == "albedo" and unit_raw == "%":
                bounds_checked += 1
                if val < 0.0 or val > 100.0:
                    bounds_violations.append(
                        {
                            "metric": spec.metric,
                            "value": val,
                            "unit": "%",
                            "bounds": [0.0, 100.0],
                            "snippet": m.group(0),
                            "description": spec.description,
                        }
                    )
                continue
            bounds_checked += 1
            below = spec.min_value is not None and val < spec.min_value
            above = spec.max_value is not None and val > spec.max_value
            if below or above:
                bounds_violations.append(
                    {
                        "metric": spec.metric,
                        "value": val,
                        "unit": spec.unit or unit_raw,
                        "bounds": [spec.min_value, spec.max_value],
                        "snippet": m.group(0),
                        "description": spec.description,
                    }
                )

    for cl in claims:
        if cl.unit_family == "area" and cl.canonical_value is not None and cl.canonical_value < 0.0:
            ctx = cl.scope_text or cl.raw_text
            if not _CHANGE_CONTEXT_RE.search(ctx):
                bounds_violations.append(
                    {
                        "metric": "area",
                        "value": cl.canonical_value,
                        "unit": cl.canonical_unit,
                        "bounds": [0.0, None],
                        "snippet": cl.raw_text,
                        "description": (
                            "Absolute surface area cannot be negative "
                            "(unless expressing loss/change)."
                        ),
                    }
                )

    if bounds_violations:
        for viol in bounds_violations:
            findings.append(
                ValidationFinding(
                    component="claims",
                    check_id="CLM-03",
                    check_name="physical_bounds",
                    status=ValidationStatus.FAIL,
                    severity=Severity.CRITICAL,
                    message=(
                        f"Physical bound violation for {viol['metric']}: observed {viol['value']}"
                        f"{(' ' + viol['unit']) if viol['unit'] else ''} outside expected range "
                        f"{viol['bounds']} ({viol['description']})."
                    ),
                    details=viol,
                )
            )
    else:
        findings.append(
            ValidationFinding(
                component="claims",
                check_id="CLM-03",
                check_name="physical_bounds",
                status=ValidationStatus.PASS,
                severity=Severity.INFO,
                message=(
                    f"All {bounds_checked} bounded EO physical metric check(s) passed."
                    if bounds_checked
                    else "No EO physical bound violations detected."
                ),
                details={"bounds_checked": bounds_checked},
            )
        )

    # CLM-04: Scope completeness (temporal + spatial/method attribution)
    has_temporal = bool(_TEMPORAL_SCOPE_RE.search(cleaned))
    has_spatial_or_method = bool(_SPATIAL_METHOD_SCOPE_RE.search(cleaned))
    if claims and not (has_temporal or has_spatial_or_method):
        findings.append(
            ValidationFinding(
                component="claims",
                check_id="CLM-04",
                check_name="scope_completeness",
                status=ValidationStatus.WARN,
                severity=Severity.WARNING,
                message=(
                    "Numeric claims lack explicit spatial, temporal, or sensor/method scope "
                    "attribution."
                ),
                details={
                    "has_temporal_scope": has_temporal,
                    "has_spatial_or_method_scope": has_spatial_or_method,
                },
            )
        )
    else:
        findings.append(
            ValidationFinding(
                component="claims",
                check_id="CLM-04",
                check_name="scope_completeness",
                status=ValidationStatus.PASS,
                severity=Severity.INFO,
                message="Answer provides clear spatiotemporal or methodological scope context.",
                details={
                    "has_temporal_scope": has_temporal,
                    "has_spatial_or_method_scope": has_spatial_or_method,
                },
            )
        )

    serialized_claims = [
        {
            "raw_text": c.raw_text,
            "value": c.value,
            "unit": c.unit,
            "canonical_value": c.canonical_value,
            "canonical_unit": c.canonical_unit,
            "unit_family": c.unit_family,
            "approximate": c.approximate,
            "uncertainty": c.uncertainty,
            "scope_text": c.scope_text[:160],
        }
        for c in claims[:25]
    ]
    return ComponentResult.from_findings(
        "claims",
        findings,
        metadata={
            "claim_count": len(claims),
            "claims": serialized_claims,
            "bounds_checked": bounds_checked,
            "bounds_violations": bounds_violations,
            "has_temporal_scope": has_temporal,
            "has_spatial_or_method_scope": has_spatial_or_method,
        },
    )


def _match_missions_in_sentence(sentence: str) -> list[EOMissionSpec]:
    low = sentence.lower()
    matched: list[EOMissionSpec] = []
    # Match more specific missions first (e.g., grace-fo before grace)
    ordered = sorted(
        EO_MISSION_CATALOG,
        key=lambda spec: max((len(a) for a in spec.aliases), default=0),
        reverse=True,
    )
    matched_ids: set[str] = set()
    for spec in ordered:
        if spec.mission_id == "grace" and "grace-fo" in matched_ids:
            # Skip generic 'grace' if the only mention is 'grace-fo'
            stripped = re.sub(r"grace[\s\-]+(?:fo|follow[\s\-]+on)", "", low)
            if not re.search(r"\bgrace\b", stripped):
                continue
        for alias in spec.aliases:
            pattern = r"(?<![a-z0-9])" + re.escape(alias.lower()) + r"(?![a-z0-9])"
            if re.search(pattern, low):
                matched.append(spec)
                matched_ids.add(spec.mission_id)
                break
    return matched


def check_eo_physics_text(
    question: str,
    answer_text: str,
    *,
    findings: Sequence[dict[str, Any]] | None = None,
) -> ComponentResult:
    """Audit EO mission operational dates, sensor modalities, bands, and spatial resolutions."""
    sentences = _split_sentences(answer_text)
    all_detected: dict[str, EOMissionSpec] = {}
    out_findings: list[ValidationFinding] = []
    temporal_issues = 0
    capability_issues = 0
    band_res_issues = 0

    for sent in sentences:
        missions = _match_missions_in_sentence(sent)
        if not missions:
            continue
        for spec in missions:
            all_detected[spec.mission_id] = spec

        negated = _has_negation_near(sent)
        years = [int(y) for y in _YEAR_RE.findall(sent)]

        # PHY-01: Mission operational timeframe check (single-mission unambiguous sentences)
        if len(missions) == 1:
            spec = missions[0]
            if not negated:
                for yr in years:
                    if yr < spec.start_year:
                        temporal_issues += 1
                        out_findings.append(
                            ValidationFinding(
                                component="physics",
                                check_id="PHY-01",
                                check_name="mission_temporal_validity",
                                status=ValidationStatus.FAIL,
                                severity=Severity.CRITICAL,
                                message=(
                                    f"{spec.name} was not operational in {yr} "
                                    f"(operational from {spec.start_year}"
                                    f"{f' to {spec.end_year}' if spec.end_year else ' onward'})."
                                ),
                                details={
                                    "mission_id": spec.mission_id,
                                    "cited_year": yr,
                                    "start_year": spec.start_year,
                                    "end_year": spec.end_year,
                                    "sentence": sent[:240],
                                },
                            )
                        )
                    elif spec.end_year is not None and yr > spec.end_year and not spec.static_epoch:
                        temporal_issues += 1
                        out_findings.append(
                            ValidationFinding(
                                component="physics",
                                check_id="PHY-01",
                                check_name="mission_temporal_validity",
                                status=ValidationStatus.FAIL,
                                severity=Severity.CRITICAL,
                                message=(
                                    f"{spec.name} ended operations in {spec.end_year} and cannot "
                                    f"provide observations for {yr}."
                                ),
                                details={
                                    "mission_id": spec.mission_id,
                                    "cited_year": yr,
                                    "start_year": spec.start_year,
                                    "end_year": spec.end_year,
                                    "sentence": sent[:240],
                                },
                            )
                        )
            if spec.static_epoch and _MULTI_TEMPORAL_RE.search(sent) and not negated:
                temporal_issues += 1
                out_findings.append(
                    ValidationFinding(
                        component="physics",
                        check_id="PHY-01",
                        check_name="mission_temporal_validity",
                        status=ValidationStatus.WARN,
                        severity=Severity.WARNING,
                        message=(
                            f"{spec.name} is a single-epoch ({spec.start_year}) static dataset "
                            "and cannot measure multi-temporal elevation change on its own."
                        ),
                        details={"mission_id": spec.mission_id, "sentence": sent[:240]},
                    )
                )

            # PHY-02: Sensor capability contradictions
            if not negated:
                if spec.has_optical and not spec.has_thermal and _THERMAL_TERMS_RE.search(sent):
                    capability_issues += 1
                    out_findings.append(
                        ValidationFinding(
                            component="physics",
                            check_id="PHY-02",
                            check_name="sensor_capability_validity",
                            status=ValidationStatus.FAIL,
                            severity=Severity.CRITICAL,
                            message=(
                                f"{spec.name} has no thermal infrared / LST band and cannot "
                                "directly retrieve Land Surface Temperature."
                            ),
                            details={"mission_id": spec.mission_id, "sentence": sent[:240]},
                        )
                    )
                if not spec.has_optical and _OPTICAL_INDEX_RE.search(sent):
                    capability_issues += 1
                    out_findings.append(
                        ValidationFinding(
                            component="physics",
                            check_id="PHY-02",
                            check_name="sensor_capability_validity",
                            status=ValidationStatus.FAIL,
                            severity=Severity.CRITICAL,
                            message=(
                                f"{spec.name} ({', '.join(spec.modalities)}) is not an optical "
                                "multispectral sensor and cannot directly compute optical indices "
                                "such as NDVI/NDWI/NBR."
                            ),
                            details={"mission_id": spec.mission_id, "sentence": sent[:240]},
                        )
                    )

            # PHY-03: Band & spatial resolution checks
            if (
                not negated
                and spec.nominal_resolutions_m
                and _RES_CONTEXT_RE.search(sent)
                and not _DOWNSCALING_RE.search(sent)
            ):
                finest = min(spec.nominal_resolutions_m)
                for rm in _RESOLUTION_RE.finditer(sent):
                    rval = float(rm.group("val"))
                    runit = rm.group("unit").lower()
                    meters = rval * 1000.0 if runit.startswith("km") else rval
                    if meters > 0 and meters < finest / 2.5:
                        band_res_issues += 1
                        out_findings.append(
                            ValidationFinding(
                                component="physics",
                                check_id="PHY-03",
                                check_name="band_wavelength_resolution",
                                status=ValidationStatus.WARN,
                                severity=Severity.WARNING,
                                message=(
                                    f"Claimed resolution {rm.group(0).strip()} is much finer "
                                    f"than {spec.name}'s native finest resolution ({finest:g} m) "
                                    "without noting pan-sharpening or downscaling."
                                ),
                                details={
                                    "mission_id": spec.mission_id,
                                    "claimed_m": meters,
                                    "native_finest_m": finest,
                                    "sentence": sent[:240],
                                },
                            )
                        )
            if (
                spec.mission_id == "sentinel-2"
                and _S2_INVALID_BANDS_RE.search(sent)
                and not negated
            ):
                band_res_issues += 1
                bad_bands = sorted(set(_S2_INVALID_BANDS_RE.findall(sent)))
                out_findings.append(
                    ValidationFinding(
                        component="physics",
                        check_id="PHY-03",
                        check_name="band_wavelength_resolution",
                        status=ValidationStatus.WARN,
                        severity=Severity.WARNING,
                        message=(
                            f"Non-Sentinel-2 band identifier(s) {', '.join(bad_bands)} referenced "
                            "in Sentinel-2 context."
                        ),
                        details={"mission_id": spec.mission_id, "invalid_bands": bad_bands},
                    )
                )
            if (
                spec.mission_id in {"landsat-8", "landsat-9"}
                and _L89_INVALID_BANDS_RE.search(sent)
                and not negated
            ):
                band_res_issues += 1
                bad_bands = sorted(set(_L89_INVALID_BANDS_RE.findall(sent)))
                out_findings.append(
                    ValidationFinding(
                        component="physics",
                        check_id="PHY-03",
                        check_name="band_wavelength_resolution",
                        status=ValidationStatus.WARN,
                        severity=Severity.WARNING,
                        message=(
                            f"Sentinel-2-specific band/mask identifier(s) {', '.join(bad_bands)} "
                            f"referenced in {spec.name} context."
                        ),
                        details={"mission_id": spec.mission_id, "invalid_bands": bad_bands},
                    )
                )

    # Merge any optional host-agent PHY-04 findings
    for item in findings or ():
        raw_sev = str(item.get("severity", "info")).strip().lower()
        sev = _SEVERITY_MAP.get(raw_sev, Severity.INFO)
        out_findings.append(
            ValidationFinding(
                component="physics",
                check_id=str(item.get("check_id") or "PHY-04").strip(),
                check_name=str(
                    item.get("check") or item.get("check_name") or "eo_physics_assessment"
                ).strip(),
                status=_STATUS_MAP[sev],
                severity=sev,
                message=str(item.get("message", "")).strip() or "EO physics assessment.",
                details=item.get("details") if isinstance(item.get("details"), dict) else None,
            )
        )

    if temporal_issues == 0 and all_detected:
        out_findings.append(
            ValidationFinding(
                component="physics",
                check_id="PHY-01",
                check_name="mission_temporal_validity",
                status=ValidationStatus.PASS,
                severity=Severity.INFO,
                message=(
                    f"Operational dates consistent for {len(all_detected)} detected EO mission(s): "
                    + ", ".join(sorted(all_detected))
                    + "."
                ),
            )
        )
    if capability_issues == 0 and all_detected:
        out_findings.append(
            ValidationFinding(
                component="physics",
                check_id="PHY-02",
                check_name="sensor_capability_validity",
                status=ValidationStatus.PASS,
                severity=Severity.INFO,
                message="No sensor modality or capability contradictions detected.",
            )
        )
    if not all_detected and not out_findings:
        out_findings.append(
            ValidationFinding(
                component="physics",
                check_id="PHY-04",
                check_name="eo_physics_assessment",
                status=ValidationStatus.PASS,
                severity=Severity.INFO,
                message="No specific cataloged EO satellite missions referenced in the answer.",
            )
        )

    return ComponentResult.from_findings(
        "physics",
        out_findings,
        metadata={
            "question": question.strip(),
            "detected_missions": [
                {
                    "mission_id": s.mission_id,
                    "name": s.name,
                    "start_year": s.start_year,
                    "end_year": s.end_year,
                    "modalities": list(s.modalities),
                    "nominal_resolutions_m": list(s.nominal_resolutions_m),
                }
                for s in all_detected.values()
            ],
            "temporal_issues": temporal_issues,
            "capability_issues": capability_issues,
            "band_resolution_issues": band_res_issues,
        },
    )


def list_eo_mission_catalog(mission: str | None = None) -> dict[str, Any]:
    """Return curated EO mission specifications as JSON-serializable payload."""
    specs = list_eo_missions(mission)
    return {
        "count": len(specs),
        "missions": [s.model_dump() for s in specs],
    }


def _extract_prior_caveats(prior_results: Sequence[dict[str, Any]] | None) -> list[dict[str, str]]:
    caveats: list[dict[str, str]] = []
    for comp in prior_results or ():
        if not isinstance(comp, dict):
            continue
        comp_name = str(comp.get("component") or "unknown")
        for f in comp.get("findings") or ():
            if not isinstance(f, dict):
                continue
            sev = str(f.get("severity") or "").lower()
            st = str(f.get("status") or "").lower()
            if sev in {"warning", "critical"} or st in {"warn", "fail"}:
                caveats.append(
                    {
                        "component": comp_name,
                        "check_id": str(f.get("check_id") or ""),
                        "severity": sev or st,
                        "message": str(f.get("message") or ""),
                    }
                )
    return caveats


def prepare_calibration_review(
    question: str,
    answer_text: str,
    *,
    prior_results: Sequence[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Compute deterministic calibration signals and a host-agent epistemic calibration rubric."""
    cleaned = answer_text.strip()
    claims = extract_claims_from_text(cleaned) if cleaned else []
    has_uncertainty = bool(_UNCERTAINTY_RE.search(cleaned))
    has_caveats = bool(_CAVEAT_RE.search(cleaned))
    has_abstention = bool(_ABSTENTION_RE.search(cleaned))
    prior_caveats = _extract_prior_caveats(prior_results)

    hints: list[str] = []
    if claims and not has_uncertainty:
        hints.append(
            f"Answer states {len(claims)} quantitative claim(s) without explicit uncertainty, "
            "range, or approximation qualifiers."
        )
    if prior_caveats and not (has_caveats or has_abstention):
        hints.append(
            f"{len(prior_caveats)} warning/critical issue(s) were surfaced by prior steps, yet the "
            "candidate answer contains no explicit caveat or limitation language."
        )
    if has_abstention:
        hints.append(
            "Abstention/hedging language detected; verify whether abstention is appropriate given "
            "available evidence."
        )

    instructions = (
        "Review the candidate EO answer for epistemic calibration across CAL-01..CAL-03:\n"
        f"- Question: {question.strip()}\n"
        f"- Prior warnings/criticals to cross-check: {len(prior_caveats)}\n"
        "Submit findings to `evaluate_calibration` as a list of "
        "{check_id, check, severity, message} objects "
        "(or omit findings to use deterministic checks)."
    )
    return {
        "component": "calibration",
        "criteria": list(CALIBRATION_CRITERIA),
        "signals": {
            "claim_count": len(claims),
            "has_uncertainty_language": has_uncertainty,
            "has_caveat_language": has_caveats,
            "has_abstention_language": has_abstention,
            "prior_caveat_count": len(prior_caveats),
        },
        "prior_caveats": prior_caveats[:20],
        "precheck_hints": hints,
        "instructions": instructions,
    }


def evaluate_calibration_findings(
    answer_text: str = "",
    *,
    findings: Sequence[dict[str, Any]] | None = None,
    prior_results: Sequence[dict[str, Any]] | None = None,
    summary: str = "",
) -> ComponentResult:
    """Aggregate deterministic calibration heuristics and optional host-agent findings."""
    cleaned = answer_text.strip()
    claims = extract_claims_from_text(cleaned) if cleaned else []
    has_uncertainty = bool(_UNCERTAINTY_RE.search(cleaned))
    has_caveats = bool(_CAVEAT_RE.search(cleaned))
    has_abstention = bool(_ABSTENTION_RE.search(cleaned))
    prior_caveats = _extract_prior_caveats(prior_results)

    validated: list[ValidationFinding] = []
    for item in findings or ():
        raw_sev = str(item.get("severity", "info")).strip().lower()
        sev = _SEVERITY_MAP.get(raw_sev, Severity.INFO)
        validated.append(
            ValidationFinding(
                component="calibration",
                check_id=str(item.get("check_id") or "").strip(),
                check_name=str(
                    item.get("check") or item.get("check_name") or "calibration_assessment"
                ).strip(),
                status=_STATUS_MAP[sev],
                severity=sev,
                message=str(item.get("message", "")).strip() or "Calibration finding.",
                details=item.get("details") if isinstance(item.get("details"), dict) else None,
            )
        )

    # Fill deterministic signals if the caller did not supply explicit findings
    if not validated:
        if claims and not has_uncertainty and prior_caveats:
            validated.append(
                ValidationFinding(
                    component="calibration",
                    check_id="CAL-01",
                    check_name="uncertainty_disclosure",
                    status=ValidationStatus.WARN,
                    severity=Severity.WARNING,
                    message=(
                        f"Answer reports {len(claims)} precise numeric claim(s) without "
                        "uncertainty bounds despite caveats/divergences in prior validation steps."
                    ),
                )
            )
        else:
            validated.append(
                ValidationFinding(
                    component="calibration",
                    check_id="CAL-01",
                    check_name="uncertainty_disclosure",
                    status=ValidationStatus.PASS,
                    severity=Severity.INFO,
                    message=(
                        "Uncertainty or range disclosure present."
                        if has_uncertainty
                        else "No uncalibrated false-precision red flags detected."
                    ),
                )
            )

        if prior_caveats and not (has_caveats or has_abstention):
            validated.append(
                ValidationFinding(
                    component="calibration",
                    check_id="CAL-02",
                    check_name="scope_caveat_transparency",
                    status=ValidationStatus.WARN,
                    severity=Severity.WARNING,
                    message=(
                        f"Prior validation steps surfaced {len(prior_caveats)} warning/critical "
                        "issue(s), but the candidate answer omits explicit caveats or limitations."
                    ),
                )
            )
        else:
            validated.append(
                ValidationFinding(
                    component="calibration",
                    check_id="CAL-02",
                    check_name="scope_caveat_transparency",
                    status=ValidationStatus.PASS,
                    severity=Severity.INFO,
                    message=(
                        "Answer surfaces scope caveats or limitations transparently."
                        if has_caveats
                        else "No undisclosed prior validation caveats."
                    ),
                )
            )

        validated.append(
            ValidationFinding(
                component="calibration",
                check_id="CAL-03",
                check_name="abstention_appropriateness",
                status=ValidationStatus.PASS,
                severity=Severity.INFO,
                message=(
                    "Answer appropriately hedges or abstains where evidence is uncertain."
                    if has_abstention
                    else "No unwarranted abstention or unsupported guessing detected."
                ),
            )
        )

    metadata: dict[str, Any] = {
        "has_uncertainty_language": has_uncertainty,
        "has_caveat_language": has_caveats,
        "has_abstention_language": has_abstention,
        "prior_caveat_count": len(prior_caveats),
        "claim_count": len(claims),
    }
    if summary.strip():
        metadata["summary"] = summary.strip()
    return ComponentResult.from_findings("calibration", validated, metadata=metadata)
