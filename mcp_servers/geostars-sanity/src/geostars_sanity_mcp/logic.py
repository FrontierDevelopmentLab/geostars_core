"""EO domain scope, dataset metadata, and imagery availability sanity checks (Step 2)."""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from typing import Any

from geostars_core.validation import (
    ComponentResult,
    Severity,
    ValidationFinding,
    ValidationStatus,
    parse_validation_mermaid,
)
from geostars_sanity_mcp.gee_client import (
    check_gee_imagery_availability,
    extract_band_names_from_stac,
    fetch_gee_stac_metadata,
)

EO_KEYWORDS: tuple[str, ...] = (
    "satellite",
    "imagery",
    "ndvi",
    "remote sensing",
    "earth observation",
    "landsat",
    "sentinel",
    "modis",
    "gee",
    "google earth engine",
    "land cover",
    "land use",
    "vegetation",
    "temperature",
    "precipitation",
    "elevation",
    "dem",
    "sar",
    "radar",
    "spectral",
    "reflectance",
    "radiance",
    "albedo",
)

_ISO_DATE_RE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
_BAND_TOKEN_RE = re.compile(r"\b(?:SR_B\d+|ST_B\d+|B\d{1,2}A?|QA_PIXEL|QA60|SCL)\b")

_EXTRACTION_PROMPT = """\
You are an expert data scientist specialised in Google Earth Engine.

**Question**
{question}

**Execution graph (Mermaid)**
```mermaid
{graph}
```

**Deterministic hints pre-extracted from the graph**
{hints_json}

Confirm or refine the GEE datasets, time periods, areas of interest, and spectral bands
required to answer the question, then pass the list to `verify_sanity(extractions=...)`:
```json
[
  {{
    "dataset": "GEE dataset ID (slash-separated, e.g. COPERNICUS/S2_SR_HARMONIZED)",
    "date_periods": [{{"from": "YYYY-MM-DD", "to": "YYYY-MM-DD"}}],
    "aois": [{{"north_west": [lon, lat], "south_east": [lon, lat]}}],
    "bands": ["B4", "B8"]
  }}
]
```
"""

StacFetcher = Callable[[str], dict[str, Any]]
AvailabilityChecker = Callable[..., dict[str, Any]]


def check_eo_scope(question: str) -> ValidationFinding | None:
    """Return a SAN-01 WARNING finding if ``question`` lacks EO domain keywords."""
    q_lower = question.lower()
    if any(kw in q_lower for kw in EO_KEYWORDS):
        return None
    return ValidationFinding(
        component="sanity",
        check_id="SAN-01",
        check_name="scope_check",
        status=ValidationStatus.WARN,
        severity=Severity.WARNING,
        message="Question may be outside Earth Observation domain (no EO keywords detected).",
    )


def extract_deterministic_hints(question: str, graph_raw: str) -> list[dict[str, Any]]:
    """Deterministically pull candidate dataset IDs, ISO dates, and band tokens from inputs."""
    graph = parse_validation_mermaid(graph_raw)
    combined = f"{question}\n{graph.raw}"
    datasets = graph.referenced_datasets()
    dates = sorted(set(_ISO_DATE_RE.findall(combined)))
    bands = sorted(set(_BAND_TOKEN_RE.findall(combined)))

    date_periods: list[dict[str, str]] = []
    if len(dates) >= 2:
        date_periods.append({"from": dates[0], "to": dates[-1]})
    elif len(dates) == 1:
        date_periods.append({"from": dates[0], "to": dates[0]})

    return [
        {
            "dataset": ds,
            "date_periods": list(date_periods),
            "aois": [],
            "bands": list(bands),
        }
        for ds in datasets
    ]


def prepare_sanity_extraction(question: str, graph_raw: str) -> dict[str, Any]:
    """Return SAN-01 scope status, deterministic dataset hints, and extraction schema."""
    import json

    graph = parse_validation_mermaid(graph_raw)
    scope_warning = check_eo_scope(question)
    hints = extract_deterministic_hints(question, graph.raw)
    prompt = _EXTRACTION_PROMPT.format(
        question=question.strip(),
        graph=graph.raw,
        hints_json=json.dumps(hints, indent=2),
    )
    return {
        "component": "sanity",
        "in_eo_scope": scope_warning is None,
        "scope_warning": scope_warning.to_finding_dict() if scope_warning else None,
        "deterministic_hints": hints,
        "instructions": prompt,
    }


def verify_sanity_references(
    question: str,
    graph_raw: str,
    *,
    extractions: Sequence[dict[str, Any]] | None = None,
    check_stac: bool = True,
    check_availability: bool = True,
    stac_fetcher: StacFetcher | None = None,
    availability_checker: AvailabilityChecker | None = None,
) -> ComponentResult:
    """Verify EO scope, GEE STAC dataset/band validity, and live GEE imagery availability."""
    findings: list[ValidationFinding] = []
    scope_warning = check_eo_scope(question)
    if scope_warning is not None:
        findings.append(scope_warning)
    else:
        findings.append(
            ValidationFinding(
                component="sanity",
                check_id="SAN-01",
                check_name="scope_check",
                status=ValidationStatus.PASS,
                severity=Severity.INFO,
                message="Question is within the Earth Observation domain.",
            )
        )

    resolved_extractions = (
        [dict(item) for item in extractions]
        if extractions is not None
        else extract_deterministic_hints(question, graph_raw)
    )
    metadata: dict[str, Any] = {
        "extractions": resolved_extractions,
        "stac_checked": check_stac,
        "availability_checked": check_availability,
        "dataset_checks": [],
    }

    if not resolved_extractions:
        findings.append(
            ValidationFinding(
                component="sanity",
                check_id="SAN-02",
                check_name="extraction",
                status=ValidationStatus.FAIL,
                severity=Severity.CRITICAL,
                message=(
                    "No GEE dataset references were provided or extracted from the question/graph."
                ),
            )
        )
        return ComponentResult.from_findings("sanity", findings, metadata=metadata)

    findings.append(
        ValidationFinding(
            component="sanity",
            check_id="SAN-02",
            check_name="extraction",
            status=ValidationStatus.PASS,
            severity=Severity.INFO,
            message=f"Validating {len(resolved_extractions)} dataset reference(s).",
        )
    )

    active_stac = stac_fetcher or fetch_gee_stac_metadata
    active_avail = availability_checker or check_gee_imagery_availability

    for entry in resolved_extractions:
        ds = str(entry.get("dataset", "")).strip()
        if not ds:
            findings.append(
                ValidationFinding(
                    component="sanity",
                    check_id="SAN-03",
                    check_name="dataset_exists",
                    status=ValidationStatus.FAIL,
                    severity=Severity.CRITICAL,
                    message="Encountered an extraction entry with an empty dataset ID.",
                )
            )
            continue

        ds_summary: dict[str, Any] = {"dataset": ds, "stac_status": "skip", "availability": []}
        _verify_single_dataset_stac(
            ds,
            entry,
            check_stac=check_stac,
            stac_fetcher=active_stac,
            findings=findings,
            ds_summary=ds_summary,
        )
        _verify_single_dataset_availability(
            ds,
            entry,
            check_availability=check_availability,
            availability_checker=active_avail,
            findings=findings,
            ds_summary=ds_summary,
        )
        metadata["dataset_checks"].append(ds_summary)

    return ComponentResult.from_findings("sanity", findings, metadata=metadata)


def _verify_single_dataset_stac(
    dataset_id: str,
    entry: dict[str, Any],
    *,
    check_stac: bool,
    stac_fetcher: StacFetcher,
    findings: list[ValidationFinding],
    ds_summary: dict[str, Any],
) -> None:
    if not check_stac:
        findings.append(
            ValidationFinding(
                component="sanity",
                check_id="SAN-03",
                check_name="dataset_exists",
                status=ValidationStatus.SKIP,
                severity=Severity.INFO,
                message=f"Skipped STAC metadata check for '{dataset_id}'.",
            )
        )
        return

    try:
        meta = stac_fetcher(dataset_id)
        ds_summary["stac_status"] = "found"
        avail_bands = extract_band_names_from_stac(meta)
        ds_summary["available_bands_count"] = len(avail_bands)
        findings.append(
            ValidationFinding(
                component="sanity",
                check_id="SAN-03",
                check_name="dataset_exists",
                status=ValidationStatus.PASS,
                severity=Severity.INFO,
                message=f"Dataset '{dataset_id}' verified in GEE STAC catalog.",
                details={"dataset": dataset_id, "metadata_keys": sorted(meta.keys())},
            )
        )

        req_bands = [str(b).strip() for b in entry.get("bands", []) if str(b).strip()]
        if req_bands and avail_bands:
            missing = [b for b in req_bands if b not in avail_bands]
            if missing:
                ds_summary["missing_bands"] = missing
                findings.append(
                    ValidationFinding(
                        component="sanity",
                        check_id="SAN-04",
                        check_name="bands_valid",
                        status=ValidationStatus.WARN,
                        severity=Severity.WARNING,
                        message=f"Bands {missing} not found in '{dataset_id}' STAC metadata.",
                        details={
                            "dataset": dataset_id,
                            "requested": req_bands,
                            "missing": missing,
                        },
                    )
                )
            else:
                findings.append(
                    ValidationFinding(
                        component="sanity",
                        check_id="SAN-04",
                        check_name="bands_valid",
                        status=ValidationStatus.PASS,
                        severity=Severity.INFO,
                        message=f"All requested bands {req_bands} exist in '{dataset_id}'.",
                        details={"dataset": dataset_id, "requested": req_bands},
                    )
                )
    except Exception as exc:
        ds_summary["stac_status"] = "missing"
        ds_summary["stac_error"] = str(exc)
        findings.append(
            ValidationFinding(
                component="sanity",
                check_id="SAN-03",
                check_name="dataset_exists",
                status=ValidationStatus.FAIL,
                severity=Severity.CRITICAL,
                message=f"Dataset '{dataset_id}' not found in GEE STAC catalog or error: {exc}",
                details={"dataset": dataset_id, "error": str(exc)},
            )
        )


def _verify_single_dataset_availability(
    dataset_id: str,
    entry: dict[str, Any],
    *,
    check_availability: bool,
    availability_checker: AvailabilityChecker,
    findings: list[ValidationFinding],
    ds_summary: dict[str, Any],
) -> None:
    if not check_availability:
        findings.append(
            ValidationFinding(
                component="sanity",
                check_id="SAN-05",
                check_name="imagery_available",
                status=ValidationStatus.SKIP,
                severity=Severity.INFO,
                message=f"Skipped live GEE imagery availability check for '{dataset_id}'.",
            )
        )
        return

    periods = entry.get("date_periods") or []
    aois = entry.get("aois") or []
    first_aoi = aois[0] if aois and isinstance(aois[0], dict) else None

    if not periods:
        findings.append(
            ValidationFinding(
                component="sanity",
                check_id="SAN-05",
                check_name="imagery_available",
                status=ValidationStatus.SKIP,
                severity=Severity.INFO,
                message=f"No date periods provided for '{dataset_id}'; skipped availability check.",
            )
        )
        return

    for period in periods:
        if not isinstance(period, dict):
            continue
        start = str(period.get("from", "")).strip()
        end = str(period.get("to", "")).strip()
        if not start or not end:
            continue
        try:
            result = availability_checker(
                dataset_id=dataset_id,
                start_date=start,
                end_date=end,
                aoi=first_aoi,
            )
            count = int(result.get("image_count", 0)) if isinstance(result, dict) else 0
            ds_summary["availability"].append({"from": start, "to": end, "image_count": count})
            if count == 0:
                findings.append(
                    ValidationFinding(
                        component="sanity",
                        check_id="SAN-05",
                        check_name="imagery_available",
                        status=ValidationStatus.WARN,
                        severity=Severity.WARNING,
                        message=f"No imagery available for '{dataset_id}' from {start} to {end}.",
                        details={"dataset": dataset_id, "from": start, "to": end, "count": 0},
                    )
                )
            else:
                findings.append(
                    ValidationFinding(
                        component="sanity",
                        check_id="SAN-05",
                        check_name="imagery_available",
                        status=ValidationStatus.PASS,
                        severity=Severity.INFO,
                        message=f"'{dataset_id}': {count} image(s) available for {start} to {end}.",
                        details={"dataset": dataset_id, "from": start, "to": end, "count": count},
                    )
                )
        except Exception as exc:
            ds_summary["availability"].append({"from": start, "to": end, "error": str(exc)})
            findings.append(
                ValidationFinding(
                    component="sanity",
                    check_id="SAN-05",
                    check_name="imagery_available",
                    status=ValidationStatus.WARN,
                    severity=Severity.WARNING,
                    message=f"Availability check failed for '{dataset_id}' ({start}..{end}): {exc}",
                    details={"dataset": dataset_id, "from": start, "to": end, "error": str(exc)},
                )
            )
