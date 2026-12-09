"""Standardized XML <RESULT> output contracts for geospatial pipeline answers."""

from __future__ import annotations

import math
import re
from collections.abc import Sequence

from pydantic import BaseModel, ConfigDict, Field

from geostars_core.core.errors import PipelineError

_RESULT_BLOCK_RE = re.compile(r"<RESULT>(.*?)</RESULT>", flags=re.DOTALL)


class StructuredResultItem(BaseModel):
    """Single numeric or textual measurement emitted by a geospatial computation."""

    model_config = ConfigDict(frozen=True)

    variable_name: str = Field(..., min_length=1)
    value: float | str
    units: str = ""
    raw_value: str = ""


def extract_xml_tag(text: str, tag: str) -> str:
    """Extract stripped content between ``<tag>`` and ``</tag>``."""
    open_tag = f"<{tag}>"
    close_tag = f"</{tag}>"
    start = text.find(open_tag)
    if start == -1:
        raise PipelineError(f"Missing opening XML tag <{tag}>.")
    end = text.find(close_tag, start + len(open_tag))
    if end == -1:
        raise PipelineError(f"Missing closing XML tag </{tag}>.")
    return text[start + len(open_tag) : end].strip()


def parse_result_xml(text: str) -> list[StructuredResultItem]:
    """Parse all ``<RESULT>`` blocks from a script's structured output string.

    Each block must contain ``<VARIABLE_NAME>`` and ``<VALUE>`` tags, with an
    optional ``<UNITS>`` tag. Finite numeric strings are coerced to ``float``;
    non-numeric or non-finite values remain strings so JSON serialization stays
    strictly valid.
    """
    items: list[StructuredResultItem] = []
    for match in _RESULT_BLOCK_RE.finditer(text):
        block = match.group(1).strip()
        variable_name = extract_xml_tag(block, "VARIABLE_NAME")
        if not variable_name:
            raise PipelineError("<VARIABLE_NAME> inside <RESULT> cannot be empty.")

        raw_value = extract_xml_tag(block, "VALUE")
        if not raw_value:
            raise PipelineError(
                f"<VALUE> inside <RESULT> for '{variable_name}' cannot be empty."
            )

        units = ""
        if "<UNITS>" in block:
            units = extract_xml_tag(block, "UNITS")

        parsed_value: float | str = raw_value
        try:
            numeric = float(raw_value)
            if math.isfinite(numeric):
                parsed_value = numeric
        except ValueError:
            pass

        items.append(
            StructuredResultItem(
                variable_name=variable_name,
                value=parsed_value,
                units=units,
                raw_value=raw_value,
            )
        )
    return items


def format_result_xml(items: Sequence[StructuredResultItem]) -> str:
    """Render structured result items into canonical ``<RESULT>`` XML blocks."""
    blocks: list[str] = []
    for item in items:
        val_str = item.raw_value if item.raw_value else str(item.value)
        blocks.append(
            "<RESULT>\n"
            f"  <VARIABLE_NAME>{item.variable_name}</VARIABLE_NAME>\n"
            f"  <VALUE>{val_str}</VALUE>\n"
            f"  <UNITS>{item.units}</UNITS>\n"
            "</RESULT>"
        )
    return "\n".join(blocks)
