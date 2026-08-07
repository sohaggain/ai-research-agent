"""Search node — plans sub-queries with the LLM, then calls the search tool."""

from __future__ import annotations

from pathlib import Path

from src.agent.llm.client import LLMClient
from src.agent.state import ResearchState
from src.agent.tools.search_tool import SearchTool, SearchToolError
from src.config.logging_config import get_logger
from src.config.settings import Settings

logger = get_logger(__name__)
_PROMPTS_DIR = Path(__file__).resolve().parents[3] / "prompts"


def _load_prompt(name: str) -> str:
    return (_PROMPTS_DIR / name).read_text(encoding="utf-8")


def plan_sub_queries(topic: str, max_sub_queries: int, llm: LLMClient) -> list[str]:
    system_prompt = _load_prompt("system_prompt.txt")
    user_prompt = _load_prompt("planning_prompt.txt").format(
        topic=topic, max_sub_queries=max_sub_queries
    )
    data = llm.complete_json(system_prompt, user_prompt, max_tokens=500)
    queries = data.get("sub_queries", [])
    if not queries:
        # Guardrail: never let the graph proceed with zero queries
        queries = [topic]
    return queries[:max_sub_queries]


def search_node(state: ResearchState, settings: Settings) -> dict:
    """Plan sub-queries for the topic, then search for each one."""
    topic = state["topic"]
    max_sub_queries = state.get("max_sub_queries", settings.max_sub_queries)
    llm = LLMClient(settings)
    search_tool = SearchTool(settings)

    step_log = [f"Planning up to {max_sub_queries} sub-queries for topic: {topic!r}"]
    errors: list[str] = []

    try:
        sub_queries = plan_sub_queries(topic, max_sub_queries, llm)
    except Exception as exc:  # noqa: BLE001
        logger.error("query_planning_failed", extra={"error": str(exc)})
        sub_queries = [topic]
        errors.append(f"Query planning failed, falling back to raw topic: {exc}")

    step_log.append(f"Sub-queries: {sub_queries}")

    all_results = []
    for query in sub_queries:
        try:
            results = search_tool.search(query)
            all_results.extend(results)
            step_log.append(f"Search '{query}' -> {len(results)} results")
        except SearchToolError as exc:
            errors.append(str(exc))
            step_log.append(f"Search '{query}' failed: {exc}")

    return {
        "sub_queries": sub_queries,
        "search_results": all_results,
        "status": "searched",
        "step_log": step_log,
        "errors": errors,
    }
