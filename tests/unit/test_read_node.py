from __future__ import annotations

from unittest.mock import MagicMock, patch

from src.agent.nodes.read_node import _select_top_urls, read_node
from src.agent.state import SearchResult, SourceDocument


def test_select_top_urls_dedupes_and_ranks():
    results = [
        SearchResult(title="A", url="https://a.com", query="q", score=0.5),
        SearchResult(title="A dup", url="https://a.com", query="q", score=0.9),
        SearchResult(title="B", url="https://b.com", query="q", score=0.3),
    ]
    top = _select_top_urls(results, limit=5)
    assert len(top) == 2
    assert top[0].url == "https://a.com"
    assert top[0].score == 0.9  # kept the higher-scoring duplicate


def test_select_top_urls_respects_limit():
    results = [
        SearchResult(title=f"T{i}", url=f"https://{i}.com", query="q", score=i)
        for i in range(10)
    ]
    top = _select_top_urls(results, limit=3)
    assert len(top) == 3
    assert [r.score for r in top] == [9, 8, 7]


@patch("src.agent.nodes.read_node.ReaderTool")
def test_read_node_calls_reader_for_each_selected_url(mock_reader_cls, test_settings):
    mock_reader = MagicMock()
    mock_reader.read.return_value = SourceDocument(
        url="https://a.com", title="A", content="text", fetched_successfully=True, char_count=4
    )
    mock_reader_cls.return_value = mock_reader

    state = {
        "search_results": [
            SearchResult(title="A", url="https://a.com", query="q", score=0.9),
        ]
    }
    result = read_node(state, test_settings)

    assert len(result["documents"]) == 1
    assert result["documents"][0].fetched_successfully is True
    mock_reader.read.assert_called_once_with("https://a.com")
