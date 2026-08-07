"""Compare node — synthesizes cross-source agreement/disagreement dimensions."""

from __future__ import annotations

from pathlib import Path

from src.agent.llm.client import LLMClient, LLMError
from src.agent.state import ComparisonPoint, ResearchState
from src.config.logging_config import get_logger
from src.config.settings import Settings

logger = get_logger(__name__)
_PROMPTS_DIR = Path(__file__).resolve().parents[3] / "prompts"


def _load_prompt(name: str) -> str:
    return (_PROMPTS_DIR / name).read_text(encoding="utf-8")


def _findings_block(state: ResearchState) -> str:
    lines = []
    for f in state.get("findings", []):
        lines.append(f"- [{f.source_url}] ({f.confidence:.1f}) {f.claim}")
    return "\n".join(lines) if lines else "(no findings extracted)"


def compare_node(state: ResearchState, settings: Settings) -> dict:
    """Ask the LLM to synthesize comparison dimensions across all findings."""
    findings = state.get("findings", [])
    if not findings:
        return {
            "comparison": [],
            "status": "compared",
            "step_log": ["No findings available to compare; skipping."],
            "errors": [],
        }

    llm = LLMClient(settings)
    system_prompt = _load_prompt("system_prompt.txt")
    user_prompt = _load_prompt("comparison_prompt.txt").format(
        topic=state["topic"], findings_block=_findings_block(state)
    )

    try:
        data = llm.complete_json(system_prompt, user_prompt, max_tokens=1500)
        comparison = [ComparisonPoint(**item) for item in data.get("comparison", [])]
        step_log = [f"Synthesized {len(comparison)} comparison dimensions"]
        errors: list[str] = []
    except (LLMError, TypeError, ValueError) as exc:
        logger.error("comparison_failed", extra={"error": str(exc)})
        comparison = []
        step_log = []
        errors = [f"Comparison synthesis failed: {exc}"]

    return {
        "comparison": comparison,
        "status": "compared",
        "step_log": step_log,
        "errors": errors,
    }
