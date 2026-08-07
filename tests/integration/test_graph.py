"""
Integration test for the full research graph.

All external calls (LLM, search API, HTTP fetch) are mocked so this test
runs offline and deterministically, while still exercising the real
LangGraph wiring, state reducers, and node handoffs end to end.
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

from src.agent.graph import run_research
from src.agent.state import SearchResult, SourceDocument


@patch("src.agent.nodes.read_node.ReaderTool")
@patch("src.agent.nodes.search_node.SearchTool")
@patch("src.agent.llm.client.LLMClient.complete_json")
def test_full_pipeline_end_to_end(mock_complete_json, mock_search_cls, mock_reader_cls, test_settings):
    # LLM calls happen in this order across the pipeline:
    # 1. planning (search_node)   2. analysis x N docs (analyze_node)
    # 3. comparison (compare_node) 4. report summary (report_node)
    mock_complete_json.side_effect = [
        {"sub_queries": ["topic overview", "topic recent news"]},
        {"findings": [{"claim": "Claim from doc one.", "confidence": 0.9}]},
        {"comparison": [
            {
                "dimension": "Adoption",
                "summary": "Sources agree adoption is increasing.",
                "supporting_sources": ["https://a.com"],
                "agreement_level": "consistent",
            }
        ]},
        {"executive_summary": "Overall summary.", "limitations": "Small sample of sources."},
    ]

    mock_search_instance = MagicMock()
    mock_search_instance.search.return_value = [
        SearchResult(title="A", url="https://a.com", query="q", score=0.9),
    ]
    mock_search_cls.return_value = mock_search_instance

    mock_reader_instance = MagicMock()
    mock_reader_instance.read.return_value = SourceDocument(
        url="https://a.com",
        title="A",
        content="Some article content.",
        fetched_successfully=True,
        char_count=22,
    )
    mock_reader_cls.return_value = mock_reader_instance

    final_state = run_research("test topic", test_settings)

    assert final_state["status"] == "reported"
    report = final_state["report"]
    assert report is not None
    assert report.topic == "test topic"
    assert report.executive_summary == "Overall summary."
    assert len(report.key_findings) == 1
    assert report.key_findings[0].source_url == "https://a.com"
    assert len(report.comparison) == 1
    assert report.sources == ["https://a.com"]


@patch("src.agent.nodes.read_node.ReaderTool")
@patch("src.agent.nodes.search_node.SearchTool")
@patch("src.agent.llm.client.LLMClient.complete_json")
def test_pipeline_degrades_gracefully_with_no_findings(
    mock_complete_json, mock_search_cls, mock_reader_cls, test_settings
):
    """If every source fails to read, the pipeline should still finish and
    produce a report that honestly states no findings were extracted,
    rather than crashing."""
    mock_complete_json.side_effect = [
        {"sub_queries": ["topic"]},
    ]
    mock_search_instance = MagicMock()
    mock_search_instance.search.return_value = [
        SearchResult(title="A", url="https://a.com", query="q", score=0.9),
    ]
    mock_search_cls.return_value = mock_search_instance

    mock_reader_instance = MagicMock()
    mock_reader_instance.read.return_value = SourceDocument(
        url="https://a.com",
        title="https://a.com",
        content="",
        fetched_successfully=False,
        error="timeout",
    )
    mock_reader_cls.return_value = mock_reader_instance

    final_state = run_research("test topic", test_settings)

    report = final_state["report"]
    assert report is not None
    assert report.key_findings == []
    assert "No findings" in report.executive_summary
