"""
Web search tool.

Wraps the Tavily search API (purpose-built for AI agents: returns clean
snippets and relevance scores, which reduces the amount of HTML parsing the
agent has to do). Swappable behind `SearchTool` if another provider (Bing,
SerpAPI, Google CSE) is preferred later — see docs/architecture.md.
"""

from __future__ import annotations

from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from src.agent.state import SearchResult
from src.config.logging_config import get_logger
from src.config.settings import Settings

logger = get_logger(__name__)


class SearchToolError(RuntimeError):
    """Raised when the search provider fails after all retries."""


class SearchTool:
    """Thin, retry-safe wrapper around the Tavily search API."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client = None  # lazily constructed — see _get_client

    def _get_client(self):
        if self._client is None:
            from tavily import TavilyClient  # local import: optional dependency

            api_key = self._settings.require_search_key()
            self._client = TavilyClient(api_key=api_key)
        return self._client

    @retry(
        reraise=True,
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=8),
        retry=retry_if_exception_type(Exception),
    )
    def search(self, query: str, max_results: int | None = None) -> list[SearchResult]:
        """Run a single search query and return normalized results.

        Raises:
            SearchToolError: if the provider fails after retries or the API
                key is missing.
        """
        limit = max_results or self._settings.max_search_results
        try:
            client = self._get_client()
            raw = client.search(
                query=query,
                max_results=limit,
                search_depth="advanced",
                include_answer=False,
            )
        except Exception as exc:  # noqa: BLE001 - normalize all provider errors
            logger.error("search_failed", extra={"query": query, "error": str(exc)})
            raise SearchToolError(f"Search failed for query={query!r}: {exc}") from exc

        results: list[SearchResult] = []
        for item in raw.get("results", []):
            results.append(
                SearchResult(
                    title=item.get("title", "Untitled"),
                    url=item.get("url", ""),
                    snippet=item.get("content", "")[:500],
                    query=query,
                    score=float(item.get("score", 0.0)),
                )
            )
        logger.info(
            "search_completed",
            extra={"query": query, "result_count": len(results)},
        )
        return results
