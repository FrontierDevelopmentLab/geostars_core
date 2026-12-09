"""Unit tests for geostars_core.pipelines.structured_output (<RESULT> XML contract)."""

from __future__ import annotations

import pytest

from geostars_core.core.errors import PipelineError
from geostars_core.pipelines import (
    StructuredResultItem,
    format_result_xml,
    parse_result_xml,
)


def test_parse_and_format_multiple_result_blocks() -> None:
    xml_text = """
    <RESULT>
      <VARIABLE_NAME>average_ndvi</VARIABLE_NAME>
      <VALUE>0.7712</VALUE>
      <UNITS>dimensionless</UNITS>
    </RESULT>
    <RESULT>
      <VARIABLE_NAME>flooded_area</VARIABLE_NAME>
      <VALUE>123.45</VALUE>
      <UNITS>km^2</UNITS>
    </RESULT>
    <RESULT>
      <VARIABLE_NAME>dominant_class</VARIABLE_NAME>
      <VALUE>Tree cover</VALUE>
      <UNITS>label</UNITS>
    </RESULT>
    """
    items = parse_result_xml(xml_text)
    assert len(items) == 3
    assert items[0] == StructuredResultItem(
        variable_name="average_ndvi",
        value=0.7712,
        units="dimensionless",
        raw_value="0.7712",
    )
    assert items[1].value == pytest.approx(123.45)
    assert items[2].value == "Tree cover"

    roundtrip = parse_result_xml(format_result_xml(items))
    assert roundtrip == items


def test_parse_result_xml_keeps_non_finite_as_string_and_rejects_malformed() -> None:
    items = parse_result_xml(
        "<RESULT><VARIABLE_NAME>x</VARIABLE_NAME><VALUE>nan</VALUE><UNITS>u</UNITS></RESULT>"
    )
    assert items[0].value == "nan"

    with pytest.raises(PipelineError, match="VARIABLE_NAME"):
        parse_result_xml("<RESULT><VALUE>1.0</VALUE></RESULT>")

    with pytest.raises(PipelineError, match="cannot be empty"):
        parse_result_xml("<RESULT><VARIABLE_NAME>x</VARIABLE_NAME><VALUE>  </VALUE></RESULT>")
