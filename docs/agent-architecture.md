# Agent Architecture

## Agent role

There is a single agent role in this system: a **research analyst agent**
that executes a fixed 5-stage pipeline per run. There is no multi-agent
handoff (e.g., separate "planner agent" / "writer agent" processes) — each
stage is a node in one LangGraph graph, sharing one state object.

## State

`src/agent/state.py` defines `ResearchState`, a `TypedDict` with:

- **Overwrite fields:** `topic`, `sub_queries`, `comparison`, `report`,
  `status` — latest node's value wins.
- **Accumulate fields** (`Annotated[..., operator.add]`): `search_results`,
  `documents`, `findings`, `errors`, `step_log` — every node's contribution
  is appended, not replaced, across the run.

Domain objects (`SearchResult`, `SourceDocument`, `Finding`,
`ComparisonPoint`, `ResearchReport`) are Pydantic models nested inside the
state, giving validation (e.g., `Finding.confidence` is bounded `0.0-1.0`)
at every stage boundary rather than passing around untyped dicts.

## Tools

| Tool | File | Responsibility |
|---|---|---|
| `SearchTool` | `tools/search_tool.py` | Calls Tavily search API, normalizes results into `SearchResult` |
| `ReaderTool` | `tools/reader_tool.py` | Fetches a URL, extracts clean text via readability, truncates |

Both tools are plain classes taking a `Settings` instance in their
constructor — no framework-specific base class, no hidden global state —
so they can be instantiated and unit tested (with a fake/mocked underlying
client) with zero LangGraph or LLM involvement, which is exactly how
`tests/unit/test_search_tool.py` and `tests/unit/test_reader_tool.py` work.

## Planning

Query planning is a single LLM call at the start of the `search_node`
(`plan_sub_queries()`), not an iterative planner. It expands one topic into
up to `MAX_SUB_QUERIES` distinct search angles in one shot. If planning
fails (LLM error), the node falls back to using the raw topic as a single
query rather than aborting the run — see `search_node.py`.

## Execution

Execution is fully sequential and synchronous within a single
`app.invoke(initial_state)` call (`src/agent/graph.py:run_research`).
There is no parallelism across sub-queries or documents in the current
implementation — a straightforward extension point (e.g., `asyncio.gather`
over `ReaderTool.read()` calls) noted for future work, since it does not
change the state shape or node contracts.

## Handoff

"Handoff" between stages is simply the LangGraph edge from one node to the
next (`search → read → analyze → compare → generate_report`), carrying the
accumulated `ResearchState`. There is no negotiation or delegation protocol
between stages — each node trusts the previous node's output shape, which
is enforced by the shared Pydantic models.

## Human approval

Not implemented in this MVP. The full run (search through report
generation) executes without a pause point. A natural extension (see
[Future Improvements](../README.md#future-improvements)) is a
`--human-approve` CLI flag that halts after `compare_node` and prompts the
user to confirm the comparison findings look reasonable before spending the
final LLM call on `report_node` — cheap to add because LangGraph supports
interrupting a compiled graph between nodes natively.
