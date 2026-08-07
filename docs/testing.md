# Testing

## Philosophy

Every external dependency (LLM API, search API, HTTP fetch) is mocked in
tests. This keeps the suite fast, deterministic, free to run (no API
usage), and safe to run in CI without provisioning real credentials.

## Running tests

```bash
pip install -r requirements.txt

pytest                              # full suite with coverage report
pytest tests/unit -v                # unit tests only, verbose
pytest tests/integration -v         # integration tests only, verbose
pytest --cov=src --cov-report=html  # generate an HTML coverage report
```

## Test layout

```text
tests/
├── conftest.py                  # shared `test_settings` fixture (dummy API keys)
├── unit/
│   ├── test_settings.py         # config validation, key normalization, required-key errors
│   ├── test_state.py            # Pydantic model constraints (e.g. confidence bounds)
│   ├── test_search_tool.py      # SearchTool with a mocked Tavily client
│   ├── test_reader_tool.py      # ReaderTool with respx-mocked HTTP responses
│   ├── test_llm_client.py       # LLMClient JSON parsing, fence-stripping, error cases
│   └── test_read_node.py        # URL dedup/ranking logic + node wiring to ReaderTool
└── integration/
    └── test_graph.py            # full compiled LangGraph pipeline, all externals mocked
```

## What is covered

- **Configuration correctness** — required keys raise clear errors when
  missing; empty-string env vars normalize to `None`.
- **Domain model validation** — e.g. `Finding.confidence` bounds enforced
  by Pydantic.
- **Tool behavior under failure** — search API errors raise
  `SearchToolError`; failed HTTP fetches produce a `SourceDocument` with
  `fetched_successfully=False` instead of raising; long pages are
  truncated to `MAX_CHARS_PER_SOURCE`.
- **LLM response parsing** — clean JSON parses correctly; JSON wrapped in
  Markdown fences is unwrapped correctly; malformed output raises a typed
  `LLMError`.
- **End-to-end graph wiring** — a full `run_research()` call with every
  external dependency mocked produces a correctly-assembled
  `ResearchReport`, and state accumulates correctly across nodes
  (`operator.add` reducers).
- **Graceful degradation** — when every source fails to fetch, the
  pipeline still completes and produces a report that honestly states no
  findings were extracted, rather than crashing or fabricating findings.

## What is NOT covered (see also Limitations in the README)

- **Real-world output quality** — no tests call live APIs, so the *content*
  quality of real LLM-generated findings/summaries is not automatically
  evaluated. This would require a separate evaluation harness against a
  labeled dataset of topics and expected findings — noted as a future
  improvement.
- **Load/concurrency behavior** — the pipeline is exercised for a single
  sequential run per test; no load or concurrency testing exists yet.

## CI

`.github/workflows/ci.yml` runs `ruff check`, `mypy` (non-blocking), the
full `pytest` suite with coverage, and a Docker build on every push/PR to
`main`. No API keys are required as GitHub Actions secrets for this CI
pipeline to pass, since the test suite is fully mocked.
