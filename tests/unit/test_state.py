from __future__ import annotations

import pytest
from pydantic import ValidationError

from src.agent.state import ComparisonPoint, Finding, SearchResult, SourceDocument


def test_search_result_defaults():
    r = SearchResult(title="Title", url="https://example.com", query="q")
    assert r.snippet == ""
    assert r.score == 0.0


def test_source_document_failure_state():
    doc = SourceDocument(
        url="https://example.com",
        title="https://example.com",
        content="",
        fetched_successfully=False,
        error="timeout",
    )
    assert doc.fetched_successfully is False
    assert doc.char_count == 0


def test_finding_confidence_bounds():
    Finding(claim="x", source_url="https://a.com", confidence=0.0)
    Finding(claim="x", source_url="https://a.com", confidence=1.0)
    with pytest.raises(ValidationError):
        Finding(claim="x", source_url="https://a.com", confidence=1.5)
    with pytest.raises(ValidationError):
        Finding(claim="x", source_url="https://a.com", confidence=-0.1)


def test_comparison_point_defaults():
    c = ComparisonPoint(dimension="Cost", summary="Sources disagree on cost.")
    assert c.agreement_level == "mixed"
    assert c.supporting_sources == []
