from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from src.agent.state import SearchResult
from src.agent.tools.search_tool import SearchTool, SearchToolError


def test_search_returns_normalized_results(test_settings, monkeypatch):
    fake_client = MagicMock()
    fake_client.search.return_value = {
        "results": [
            {"title": "A", "url": "https://a.com", "content": "snippet a", "score": 0.9},
            {"title": "B", "url": "https://b.com", "content": "snippet b", "score": 0.5},
        ]
    }
    tool = SearchTool(test_settings)
    tool._client = fake_client  # bypass lazy construction

    results = tool.search("test query")

    assert len(results) == 2
    assert all(isinstance(r, SearchResult) for r in results)
    assert results[0].url == "https://a.com"
    assert results[0].query == "test query"


def test_search_raises_search_tool_error_on_failure(test_settings):
    fake_client = MagicMock()
    fake_client.search.side_effect = RuntimeError("provider down")
    tool = SearchTool(test_settings)
    tool._client = fake_client

    with pytest.raises(SearchToolError):
        tool.search("test query")


def test_search_respects_max_results_param(test_settings):
    fake_client = MagicMock()
    fake_client.search.return_value = {"results": []}
    tool = SearchTool(test_settings)
    tool._client = fake_client

    tool.search("q", max_results=9)

    _, kwargs = fake_client.search.call_args
    assert kwargs["max_results"] == 9
