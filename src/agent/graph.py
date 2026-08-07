"""
Graph assembly.

Wires the five research stages into a linear LangGraph state machine:

    search -> read -> analyze -> compare -> report

The graph is intentionally linear rather than a free-form ReAct loop: for a
research-report use case, a deterministic pipeline is easier to test, debug,
cost-control, and reason about than an open-ended agent loop, while each
node still uses the LLM for the "intelligent" sub-tasks (query planning,
claim extraction, synthesis). See docs/ai-architecture.md for the tradeoffs.
"""

from __future__ import annotations

from functools import partial

from langgraph.graph import END, StateGraph

from src.agent.nodes.analyze_node import analyze_node
from src.agent.nodes.compare_node import compare_node
from src.agent.nodes.read_node import read_node
from src.agent.nodes.report_node import report_node
from src.agent.nodes.search_node import search_node
from src.agent.state import ResearchState
from src.config.settings import Settings, get_settings


def build_graph(settings: Settings | None = None):
    """Construct and compile the research agent graph."""
    settings = settings or get_settings()

    graph = StateGraph(ResearchState)

    graph.add_node("search", partial(search_node, settings=settings))
    graph.add_node("read", partial(read_node, settings=settings))
    graph.add_node("analyze", partial(analyze_node, settings=settings))
    graph.add_node("compare", partial(compare_node, settings=settings))
    graph.add_node("generate_report", partial(report_node, settings=settings))

    graph.set_entry_point("search")
    graph.add_edge("search", "read")
    graph.add_edge("read", "analyze")
    graph.add_edge("analyze", "compare")
    graph.add_edge("compare", "generate_report")
    graph.add_edge("generate_report", END)

    return graph.compile()


def run_research(topic: str, settings: Settings | None = None) -> ResearchState:
    """Convenience entry point: run the full pipeline for a topic and return final state."""
    settings = settings or get_settings()
    app = build_graph(settings)
    initial_state: ResearchState = {
        "topic": topic,
        "max_sub_queries": settings.max_sub_queries,
        "search_results": [],
        "documents": [],
        "findings": [],
        "comparison": [],
        "errors": [],
        "step_log": [],
        "status": "started",
    }
    final_state = app.invoke(initial_state)
    return final_state
