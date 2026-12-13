"""Shared numerical extraction and tolerance comparison helpers for EO validation."""

from __future__ import annotations

import math
import re
from typing import Literal

from pydantic import BaseModel

from geostars_core.core.errors import PipelineError
from geostars_core.pipelines.structured_output import parse_result_xml

_NUMBER_RE = re.compile(
    r"(?<![A-Za-z0-9_])(-?\d[\d,]*\.?\d*)\s*(%|°C|km²|km2|m²|m2|ha|hectares?|m/yr|mm|km|m)?"
)


class ExtractedNumber(BaseModel):
    """Numerical measurement extracted from structured ``<RESULT>`` XML or free text."""

    value: float
    unit: str = ""
    variable_name: str = ""
    source: Literal["xml", "regex"] = "regex"
    context: str = ""


def extract_numeric_results(text: str) -> list[ExtractedNumber]:
    """Extract numeric measurements from ``text``.

    Structured ``<RESULT>`` XML blocks (emitted by ``geostars-gee-analysis`` scripts) take
    precedence whenever at least one numeric ``<RESULT>`` block is present. Otherwise,
    falls back to regular-expression extraction with common EO unit suffixes.
    """
    if not text or not text.strip():
        return []

    xml_numbers: list[ExtractedNumber] = []
    if "<RESULT>" in text:
        try:
            items = parse_result_xml(text)
            for item in items:
                if isinstance(item.value, (int, float)) and math.isfinite(float(item.value)):
                    xml_numbers.append(
                        ExtractedNumber(
                            value=float(item.value),
                            unit=item.units,
                            variable_name=item.variable_name,
                            source="xml",
                            context=f"{item.variable_name}={item.value} {item.units}".strip(),
                        )
                    )
        except PipelineError:
            xml_numbers = []

    if xml_numbers:
        return xml_numbers

    results: list[ExtractedNumber] = []
    for match in _NUMBER_RE.finditer(text):
        raw_num = match.group(1).replace(",", "")
        if raw_num in {"", "-", ".", "-."}:
            continue
        try:
            val = float(raw_num)
        except ValueError:
            continue
        if not math.isfinite(val):
            continue
        results.append(
            ExtractedNumber(
                value=val,
                unit=match.group(2) or "",
                source="regex",
                context=text[max(0, match.start() - 40) : match.end() + 20].strip(),
            )
        )
    return results


def relative_within_tolerance(actual: float, expected: float, tolerance: float) -> bool:
    """Return True when ``actual`` is within relative ``tolerance`` of ``expected``."""
    if not (math.isfinite(actual) and math.isfinite(expected) and math.isfinite(tolerance)):
        return False
    if expected == 0:
        return abs(actual) <= tolerance
    return abs(actual - expected) / abs(expected) <= tolerance
