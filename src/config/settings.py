"""
Centralized application configuration.

All runtime configuration is loaded from environment variables (or a local
.env file during development). No secrets or credentials are hardcoded here.
See .env.example for the full list of supported variables.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- LLM provider ---
    llm_provider: Literal["anthropic", "openai"] = Field(default="anthropic")
    anthropic_api_key: str | None = Field(default=None)
    anthropic_model: str = Field(default="claude-sonnet-4-6")
    openai_api_key: str | None = Field(default=None)
    openai_model: str = Field(default="gpt-4o-mini")

    # --- Search ---
    tavily_api_key: str | None = Field(default=None)

    # --- Agent behavior ---
    max_search_results: int = Field(default=6, ge=1, le=20)
    max_sources_to_read: int = Field(default=5, ge=1, le=15)
    max_chars_per_source: int = Field(default=8000, ge=500, le=50000)
    max_sub_queries: int = Field(default=4, ge=1, le=10)
    http_timeout_seconds: int = Field(default=20, ge=5, le=120)
    max_retries: int = Field(default=3, ge=0, le=10)

    # --- Observability ---
    log_level: str = Field(default="INFO")
    log_format: Literal["json", "text"] = Field(default="json")

    # --- Cost guardrails ---
    max_estimated_cost_usd: float = Field(default=1.00, ge=0.0)

    @field_validator("anthropic_api_key", "openai_api_key", "tavily_api_key")
    @classmethod
    def _empty_string_to_none(cls, v: str | None) -> str | None:
        if v is not None and v.strip() == "":
            return None
        return v

    def require_llm_key(self) -> str:
        """Return the active provider's API key or raise a clear config error."""
        if self.llm_provider == "anthropic":
            if not self.anthropic_api_key:
                raise RuntimeError(
                    "ANTHROPIC_API_KEY is not set. Add it to your .env file."
                )
            return self.anthropic_api_key
        if not self.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY is not set. Add it to your .env file.")
        return self.openai_api_key

    def require_search_key(self) -> str:
        if not self.tavily_api_key:
            raise RuntimeError(
                "TAVILY_API_KEY is not set. Add it to your .env file. "
                "Get a free key at https://tavily.com."
            )
        return self.tavily_api_key


@lru_cache
def get_settings() -> Settings:
    """Cached settings accessor — read once per process."""
    return Settings()
