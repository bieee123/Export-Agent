from __future__ import annotations

import pytest

from app.core.errors.base import AppError
from app.modules.products.domain.extraction_parser import parse_extraction_output


def test_parser_keeps_only_allowed_fields_and_clamps_confidence():
    raw = """
    {"fields": [
      {"field_key": "moq_kg", "value_numeric": 1000, "unit": "kg",
       "source_snippet": "MOQ 1000 kg", "confidence": 2},
      {"field_key": "unknown", "value_text": "x", "source_snippet": "x", "confidence": 1}
    ]}
    """
    rows = parse_extraction_output(raw, {"moq_kg"})
    assert len(rows) == 1
    assert rows[0]["field_key"] == "moq_kg"
    assert rows[0]["confidence"] == 1.0


def test_parser_rejects_value_without_snippet():
    raw = '{"fields":[{"field_key":"moq_kg","value_numeric":1000}]}'
    with pytest.raises(AppError):
        parse_extraction_output(raw, {"moq_kg"})


def test_parser_rejects_non_json():
    with pytest.raises(AppError):
        parse_extraction_output("not json", {"moq_kg"})
