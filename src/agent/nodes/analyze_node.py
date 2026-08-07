"""Analyze node — extracts atomic, sourced findings from each fetched document."""

from __future__ import annotations

from pathlib import Path

from src.agent.llm.client import LLMClient, LLMError
from src.agent.state import Finding, ResearchState
from src.config.logging_config import get_logger
from src.config.settings import Settings

logger = get_logger(__name__)
_PROMPTS_DIR = Path(__file__).resolve().parents[3] / "prompts"


def _load_prompt(name: str) -> str:
    return (_PROMPTS_DIR / name).read_text(encoding="utf-8")


def analyze_node(state: ResearchState, settings: Settings) -> dict:
    """Extract sourced findings from every successfully-read document."""
    topic = state["topic"]
    documents = [d for d in state.get("documents", []) if d.fetched_successfully and d.content]
    llm = LLMClient(settings)
    system_prompt = _load_prompt("system_prompt.txt")
    template = _load_prompt("analysis_prompt.txt")

    findings: list[Finding] = []
    step_log: list[str] = []
    errors: list[str] = []

    for doc in documents:
        user_prompt = template.format(
            topic=topic, url=doc.url, title=doc.title, content=doc.content
        )
        try:
            data = llm.complete_json(system_prompt, user_prompt, max_tokens=1200)
            for item in data.get("findings", []):
                findings.append(
                    Finding(
                        claim=item["claim"],
                        source_url=doc.url,
                        confidence=float(item.get("confidence", 0.7)),
                    )
                )
            step_log.append(
                f"Extracted {len(data.get('findings', []))} findings from {doc.url}"
            )
        except (LLMError, KeyError, ValueError) as exc:
            logger.error("analysis_failed", extra={"url": doc.url, "error": str(exc)})
            errors.append(f"Analysis failed for {doc.url}: {exc}")

    return {
        "findings": findings,
        "status": "analyzed",
        "step_log": step_log,
        "errors": errors,
    }
