"""
Web page reader tool.

Fetches a URL and extracts clean, readable text content, stripping
navigation, ads, and boilerplate. Used to turn raw search-result URLs into
evidence the LLM can reason over.

Safety notes:
- Enforces an HTTP timeout on every request (see settings.http_timeout_seconds)
- Truncates content to `max_chars_per_source` to bound token/cost usage
- Never executes any script/content found on the page — text-only extraction
- Fails soft: a failed fetch produces a SourceDocument with
  fetched_successfully=False rather than raising, so one bad URL does not
  crash the whole research run
"""

from __future__ import annotations

import httpx
from bs4 import BeautifulSoup
from readability import Document

from src.agent.state import SourceDocument
from src.config.logging_config import get_logger
from src.config.settings import Settings

logger = get_logger(__name__)

_USER_AGENT = (
    "Mozilla/5.0 (compatible; AIResearchAgent/1.0; "
    "+https://github.com/sohaggain/ai-research-agent)"
)


class ReaderTool:
    """Fetches and cleans web page content for downstream analysis."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def read(self, url: str) -> SourceDocument:
        try:
            response = httpx.get(
                url,
                timeout=self._settings.http_timeout_seconds,
                headers={"User-Agent": _USER_AGENT},
                follow_redirects=True,
            )
            response.raise_for_status()
        except Exception as exc:  # noqa: BLE001 - fail soft, log and continue
            logger.warning("fetch_failed", extra={"url": url, "error": str(exc)})
            return SourceDocument(
                url=url,
                title=url,
                content="",
                fetched_successfully=False,
                error=str(exc),
                char_count=0,
            )

        try:
            doc = Document(response.text)
            title = doc.short_title() or url
            cleaned_html = doc.summary()
            text = BeautifulSoup(cleaned_html, "html.parser").get_text(
                separator="\n", strip=True
            )
        except Exception as exc:  # noqa: BLE001 - fall back to raw text extraction
            logger.warning(
                "extraction_failed_falling_back", extra={"url": url, "error": str(exc)}
            )
            title = url
            text = BeautifulSoup(response.text, "html.parser").get_text(
                separator="\n", strip=True
            )

        truncated = text[: self._settings.max_chars_per_source]
        return SourceDocument(
            url=url,
            title=title,
            content=truncated,
            fetched_successfully=True,
            char_count=len(truncated),
        )
