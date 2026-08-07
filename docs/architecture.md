# Architecture

## Overview

The AI Research Agent is a linear, deterministic pipeline built on
LangGraph. It is not an open-ended autonomous agent that decides its own
next action at each step — the control flow (search → read → analyze →
compare → report) is fixed, while the *content* of each step (which
queries, which claims, which comparisons) is produced by the LLM.

This is a deliberate architectural choice, not a limitation. See
[ai-architecture.md](ai-architecture.md) and
[agent-architecture.md](agent-architecture.md) for the reasoning.

## Component diagram

```mermaid
flowchart TD
    CLI[CLI: src/cli.py] --> Graph[graph.py: build_graph / run_research]

    Graph --> Search[nodes/search_node.py]
    Search --> Read[nodes/read_node.py]
    Read --> Analyze[nodes/analyze_node.py]
    Analyze --> Compare[nodes/compare_node.py]
    Compare --> Report[nodes/report_node.py]

    Search -.uses.-> SearchTool[tools/search_tool.py]
    Read -.uses.-> ReaderTool[tools/reader_tool.py]
    Search -.uses.-> LLM[llm/client.py]
    Analyze -.uses.-> LLM
    Compare -.uses.-> LLM
    Report -.uses.-> LLM

    SearchTool --> TavilyAPI[(Tavily API)]
    ReaderTool --> WebHTTP[(Web pages over HTTP)]
    LLM --> AnthropicAPI[(Anthropic API)]

    Search -.reads.-> Prompts[prompts/*.txt]
    Analyze -.reads.-> Prompts
    Compare -.reads.-> Prompts
    Report -.reads.-> Prompts

    Settings[config/settings.py] -.injected into.-> Search
    Settings -.injected into.-> Read
    Settings -.injected into.-> Analyze
    Settings -.injected into.-> Compare
    Settings -.injected into.-> Report
```

## Data flow

State flows through the graph as a single `ResearchState` `TypedDict`
(`src/agent/state.py`). Each node receives the current state and the
injected `Settings` object, and returns a **partial** state update.
LangGraph merges partial updates using per-field reducers:

- Scalar fields (`topic`, `comparison`, `report`) are overwritten by the
  latest node output.
- List fields (`search_results`, `documents`, `findings`, `errors`,
  `step_log`) are **accumulated** across nodes via `operator.add`, so e.g.
  every node's log lines and errors are preserved, not overwritten.

## Why a linear graph instead of a ReAct loop

A free-form agent loop (the model decides at each step whether to search
again, read more, or stop) is a better fit when the number of steps is
genuinely unpredictable. For a "research this topic and produce a report"
task, the stages are well understood in advance, so a linear graph gives:

- **Predictable cost** — a bounded, known number of LLM/search calls per run.
- **Testability** — each stage is a pure function of state that can be unit
  tested independently, and the whole graph can be integration-tested with
  mocks.
- **Debuggability** — `state["step_log"]` gives a readable trace of exactly
  what happened, in a fixed order.

The tradeoff (documented honestly in the README's Limitations section) is
that the agent cannot dynamically decide to run more searches if the first
round of sources is insufficient — a natural extension for
[Future Improvements](../README.md#future-improvements).

## Configuration flow

All runtime configuration flows through `src/config/settings.py`
(`Settings`, a `pydantic-settings` `BaseSettings` subclass). It is
constructed once per process (`get_settings()`, `lru_cache`d) and passed
explicitly into every node and tool via `functools.partial` at graph-build
time — no global mutable state, no hidden environment reads scattered
through the codebase.
