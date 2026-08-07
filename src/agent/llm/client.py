"""
LLM client wrapper.

Centralizes all calls to the underlying language model so that:
- retry/backoff logic lives in one place
- structured-output parsing (JSON-mode prompting) lives in one place
- swapping providers (Anthropic <-> OpenAI) only touches this file

Only Anthropic Claude is implemented in full; the OpenAI branch is stubbed
with a clear TODO since no OpenAI-specific prompt tuning has been done here.
"""

from __future__ import annotations

import json
from typing import Any

from tenacity import retry, stop_after_attempt, wait_exponential

from src.config.logging_config import get_logger
from src.config.settings import Settings

logger = get_logger(__name__)


class LLMError(RuntimeError):
    """Raised when the LLM provider fails after retries or returns unusable output."""


class LLMClient:
    """Provider-agnostic facade over the active chat/completion model."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client = None

    def _get_client(self):
        if self._client is None:
            if self._settings.llm_provider == "anthropic":
                import anthropic

                api_key = self._settings.require_llm_key()
                self._client = anthropic.Anthropic(api_key=api_key)
            else:
                # TODO: implement OpenAI branch (chat.completions) if/when
                # LLM_PROVIDER=openai is required for a client engagement.
                raise NotImplementedError(
                    "OpenAI provider is not yet implemented in this template. "
                    "Set LLM_PROVIDER=anthropic or implement the OpenAI branch "
                    "in src/agent/llm/client.py."
                )
        return self._client

    @retry(reraise=True, stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10))
    def complete(self, system_prompt: str, user_prompt: str, max_tokens: int = 2000) -> str:
        """Return raw text completion from the model."""
        client = self._get_client()
        response = client.messages.create(
            model=self._settings.anthropic_model,
            max_tokens=max_tokens,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )
        text_parts = [block.text for block in response.content if block.type == "text"]
        return "".join(text_parts)

    def complete_json(
        self, system_prompt: str, user_prompt: str, max_tokens: int = 2000
    ) -> dict[str, Any]:
        """
        Return parsed JSON from the model.

        The system prompt MUST instruct the model to respond with JSON only
        (see prompts/*.txt). This helper strips common Markdown code-fence
        wrappers before parsing and raises LLMError on malformed output
        rather than silently returning partial/garbage data.
        """
        raw = self.complete(system_prompt, user_prompt, max_tokens=max_tokens)
        cleaned = raw.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.strip("`")
            if cleaned.lower().startswith("json"):
                cleaned = cleaned[4:]
        cleaned = cleaned.strip()
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as exc:
            logger.error("llm_json_parse_failed", extra={"raw_output": raw[:500]})
            raise LLMError(f"Model did not return valid JSON: {exc}") from exc
