from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from src.agent.llm.client import LLMClient, LLMError


def _fake_response(text: str):
    block = MagicMock()
    block.type = "text"
    block.text = text
    response = MagicMock()
    response.content = [block]
    return response


def test_complete_json_parses_clean_json(test_settings):
    client = LLMClient(test_settings)
    fake_anthropic_client = MagicMock()
    fake_anthropic_client.messages.create.return_value = _fake_response('{"a": 1}')
    client._client = fake_anthropic_client

    result = client.complete_json("sys", "user")

    assert result == {"a": 1}


def test_complete_json_strips_markdown_fences(test_settings):
    client = LLMClient(test_settings)
    fake_anthropic_client = MagicMock()
    fake_anthropic_client.messages.create.return_value = _fake_response(
        '```json\n{"a": 1}\n```'
    )
    client._client = fake_anthropic_client

    result = client.complete_json("sys", "user")

    assert result == {"a": 1}


def test_complete_json_raises_llm_error_on_malformed_output(test_settings):
    client = LLMClient(test_settings)
    fake_anthropic_client = MagicMock()
    fake_anthropic_client.messages.create.return_value = _fake_response("not json at all")
    client._client = fake_anthropic_client

    with pytest.raises(LLMError):
        client.complete_json("sys", "user")


def test_openai_provider_not_implemented(test_settings):
    test_settings.llm_provider = "openai"
    client = LLMClient(test_settings)
    with pytest.raises(NotImplementedError):
        client._get_client()
