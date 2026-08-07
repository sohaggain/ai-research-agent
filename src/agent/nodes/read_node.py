"""Read node — selects the best unique URLs from search results and fetches them."""

from __future__ import annotations

from src.agent.state import ResearchState, SearchResult, SourceDocument
from src.agent.tools.reader_tool import ReaderTool
from src.config.logging_config import get_logger
from src.config.settings import Settings

logger = get_logger(__name__)


def _select_top_urls(results: list[SearchResult], limit: int) -> list[SearchResult]:
    """Dedupe by URL, keep the highest-scoring result per URL, sort by score."""
    best_by_url: dict[str, SearchResult] = {}
    for r in results:
        existing = best_by_url.get(r.url)
        if existing is None or r.score > existing.score:
            best_by_url[r.url] = r
    ranked = sorted(best_by_url.values(), key=lambda r: r.score, reverse=True)
    return ranked[:limit]


def read_node(state: ResearchState, settings: Settings) -> dict:
    """Fetch and clean the top-ranked, deduplicated search result pages."""
    results = state.get("search_results", [])
    top = _select_top_urls(results, settings.max_sources_to_read)
    reader = ReaderTool(settings)

    documents: list[SourceDocument] = []
    step_log = [f"Selected {len(top)} unique URLs to read (of {len(results)} results)"]
    errors: list[str] = []

    for result in top:
        doc = reader.read(result.url)
        documents.append(doc)
        if doc.fetched_successfully:
            step_log.append(f"Read OK: {doc.url} ({doc.char_count} chars)")
        else:
            errors.append(f"Failed to read {doc.url}: {doc.error}")
            step_log.append(f"Read FAILED: {doc.url}")

    return {
        "documents": documents,
        "status": "read",
        "step_log": step_log,
        "errors": errors,
    }
