from __future__ import annotations

import pytest

from src.config.settings import Settings


def test_defaults_are_sane():
    s = Settings(_env_file=None)
    assert s.llm_provider == "anthropic"
    assert s.max_search_results >= 1
    assert s.max_sources_to_read >= 1


def test_empty_string_keys_normalize_to_none():
    s = Settings(_env_file=None, anthropic_api_key="", tavily_api_key="   ")
    assert s.anthropic_api_key is None
    assert s.tavily_api_key is None


def test_require_llm_key_raises_when_missing():
    s = Settings(_env_file=None, llm_provider="anthropic", anthropic_api_key=None)
    with pytest.raises(RuntimeError, match="ANTHROPIC_API_KEY"):
        s.require_llm_key()


def test_require_llm_key_returns_key_when_present():
    s = Settings(_env_file=None, llm_provider="anthropic", anthropic_api_key="sk-test")
    assert s.require_llm_key() == "sk-test"


def test_require_search_key_raises_when_missing():
    s = Settings(_env_file=None, tavily_api_key=None)
    with pytest.raises(RuntimeError, match="TAVILY_API_KEY"):
        s.require_search_key()
