"""Report node — assembles the final structured, cited research report."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from src.agent.llm.client import LLMClient, LLMError
from src.agent.nodes.compare_node import _findings_block
from src.agent.state import ResearchReport, ResearchState
from src.config.logging_config import get_logger
from src.config.settings import Settings

logger = get_logger(__name__)
_PROMPTS_DIR = Path(__file__).resolve().parents[3] / "prompts"


def _load_prompt(name: str) -> str:
    return (_PROMPTS_DIR / name).read_text(encoding="utf-8")


def _comparison_block(state: ResearchState) -> str:
    lines = []
    for c in state.get("comparison", []):
        lines.append(
            f"- {c.dimension} [{c.agreement_level}]: {c.summary} "
            f"(sources: {', '.join(c.supporting_sources)})"
        )
    return "\n".join(lines) if lines else "(no comparison data)"


def report_node(state: ResearchState, settings: Settings) -> dict:
    """Generate the executive summary + limitations, then assemble the report."""
    topic = state["topic"]
    findings = state.get("findings", [])
    llm = LLMClient(settings)
    system_prompt = _load_prompt("system_prompt.txt")

    summary = ""
    limitations = "Not generated due to an error; see errors log."
    errors: list[str] = []

    if findings:
        user_prompt = _load_prompt("report_prompt.txt").format(
            topic=topic,
            findings_block=_findings_block(state),
            comparison_block=_comparison_block(state),
        )
        try:
            data = llm.complete_json(system_prompt, user_prompt, max_tokens=800)
            summary = data.get("executive_summary", "")
            limitations = data.get("limitations", "")
        except LLMError as exc:
            logger.error("report_generation_failed", extra={"error": str(exc)})
            errors.append(f"Report generation failed: {exc}")
            summary = (
                "Automated summary generation failed. Raw findings and "
                "comparison data below remain available for manual review."
            )
    else:
        summary = "No findings were extracted; unable to produce a research summary."
        limitations = (
            "Search or document reading may have failed for all sources. "
            "Check the errors log and re-run with a broader topic or verify "
            "API keys / network access."
        )

    sources = sorted({f.source_url for f in findings})
    report = ResearchReport(
        topic=topic,
        executive_summary=summary,
        key_findings=findings,
        comparison=state.get("comparison", []),
        sources=sources,
        limitations=limitations,
        generated_at=datetime.now(UTC).isoformat(),
    )

    return {
        "report": report,
        "status": "reported",
        "step_log": [f"Report assembled with {len(findings)} findings, {len(sources)} sources"],
        "errors": errors,
    }
