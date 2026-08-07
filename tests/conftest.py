from __future__ import annotations

import pytest

from src.config.settings import Settings


@pytest.fixture
def test_settings() -> Settings:
    """Settings instance populated with dummy keys, safe for unit tests."""
    return Settings(
        anthropic_api_key="test-anthropic-key",
        tavily_api_key="test-tavily-key",
        llm_provider="anthropic",
        max_search_results=3,
        max_sources_to_read=2,
        max_chars_per_source=1000,
        max_sub_queries=2,
        http_timeout_seconds=5,
        max_retries=1,
    )
