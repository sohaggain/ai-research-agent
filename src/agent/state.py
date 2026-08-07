"""
Domain models and the LangGraph state schema shared by every node in the
research agent graph.

The graph is intentionally state-machine style: each node reads a subset of
`ResearchState`, does one job, and returns a partial state update. This keeps
nodes independently testable and keeps the control flow explicit instead of
hidden inside a single monolithic "agent loop".
"""

from __future__ import annotations

import operator
from typing import Annotated, TypedDict

from pydantic import BaseModel, Field


class SearchResult(BaseModel):
    """A single result returned by the search tool."""

    title: str
    url: str
    snippet: str = ""
    query: str = Field(description="The sub-query that produced this result")
    score: float = Field(default=0.0, description="Search engine relevance score")


class SourceDocument(BaseModel):
    """A fetched and cleaned web page used as research evidence."""

    url: str
    title: str
    content: str = Field(description="Cleaned, truncated text content")
    fetched_successfully: bool = True
    error: str | None = None
    char_count: int = 0


class Finding(BaseModel):
    """A single atomic, sourced claim extracted during analysis."""

    claim: str
    source_url: str
    confidence: float = Field(ge=0.0, le=1.0, default=0.7)


class ComparisonPoint(BaseModel):
    """A dimension along which multiple sources are compared."""

    dimension: str
    summary: str
    supporting_sources: list[str] = Field(default_factory=list)
    agreement_level: str = Field(
        default="mixed", description="one of: consistent, mixed, conflicting"
    )


class ResearchReport(BaseModel):
    """Final structured output of the agent."""

    topic: str
    executive_summary: str
    key_findings: list[Finding]
    comparison: list[ComparisonPoint]
    sources: list[str]
    limitations: str
    generated_at: str


def _keep_last(a: str, b: str) -> str:
    """Reducer: newer node output wins for scalar status-like fields."""
    return b or a


class ResearchState(TypedDict, total=False):
    """
    Shared graph state.

    Fields using `Annotated[..., operator.add]` are accumulated across nodes
    (LangGraph merges partial updates using the reducer). Plain fields are
    simply overwritten by whichever node returns them.
    """

    # --- input ---
    topic: str
    max_sub_queries: int

    # --- search stage ---
    sub_queries: list[str]
    search_results: Annotated[list[SearchResult], operator.add]

    # --- read stage ---
    documents: Annotated[list[SourceDocument], operator.add]

    # --- analyze stage ---
    findings: Annotated[list[Finding], operator.add]

    # --- compare stage ---
    comparison: list[ComparisonPoint]

    # --- report stage ---
    report: ResearchReport | None

    # --- control / observability ---
    status: Annotated[str, _keep_last]
    errors: Annotated[list[str], operator.add]
    step_log: Annotated[list[str], operator.add]
