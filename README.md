# AI Research Agent

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-agent%20orchestration-1C3C3C)
![Anthropic](https://img.shields.io/badge/Claude-Anthropic-D97757)
![Docker](https://img.shields.io/badge/Docker-ready-2496ED?logo=docker&logoColor=white)
![Tests](https://img.shields.io/badge/tests-24%20passing-brightgreen)
![License](https://img.shields.io/badge/license-MIT-green)

An autonomous AI research agent that takes a topic, plans focused search
queries, gathers and reads web sources, extracts sourced findings, compares
them across sources, and produces a structured, citation-backed research
report — end to end, with no manual copy-pasting between tools.

**Status: MVP / Development.** Core pipeline is implemented and unit +
integration tested with mocked external services. Not yet deployed to a
hosted environment. See [Project Maturity](#project-maturity).

---

## Table of Contents

- [Project Overview](#project-overview)
- [Business Problem](#business-problem)
- [Solution](#solution)
- [Key Features](#key-features)
- [Use Cases](#use-cases)
- [System Architecture](#system-architecture)
- [Workflow](#workflow)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Installation](#installation)
- [Prerequisites](#prerequisites)
- [Environment Variables](#environment-variables)
- [Usage](#usage)
- [AI Architecture](#ai-architecture)
- [Agent Architecture](#agent-architecture)
- [Testing](#testing)
- [Security](#security)
- [Error Handling](#error-handling)
- [Monitoring & Observability](#monitoring--observability)
- [Cost Considerations](#cost-considerations)
- [Limitations](#limitations)
- [Future Improvements](#future-improvements)
- [Troubleshooting](#troubleshooting)
- [Project Maturity](#project-maturity)
- [Author](#author)
- [License](#license)

---

## Project Overview

**AI Research Agent** is a LangGraph-based multi-step agent that automates
the manual research workflow of *searching the web, opening multiple tabs,
reading through pages, and synthesizing a comparison* into a single
command. It is built as a portfolio-grade demonstration of AI agent
engineering: tool calling, structured outputs, multi-stage orchestration,
retries, and citation-grounded generation — not a toy chatbot wrapper.

It exists because manually researching a topic thoroughly (multiple search
angles, multiple sources, cross-checking claims) is repetitive, slow, and
easy to do inconsistently. This agent standardizes that process.

**Who it's for:** analysts, founders, consultants, and engineers who need a
fast, sourced first-pass research brief on a topic before doing deeper
human review — not a replacement for expert judgment on high-stakes
decisions.

## Business Problem

Manual topic research typically involves: running several search queries,
opening 5–10 tabs, skimming each page, mentally cross-referencing claims,
and writing up a summary. This is time-consuming, inconsistent between
researchers, and hard to audit (where did each claim actually come from?).

## Solution

The agent automates this pipeline while preserving auditability: every
claim in the final report is tagged with the exact source URL it came from,
and the agent explicitly flags where sources disagree instead of silently
picking one answer.

## Key Features

- **Query planning** — decomposes a broad topic into focused, non-overlapping
  search queries instead of a single generic search.
- **Multi-source web search** — via the Tavily search API (agent-oriented,
  returns relevance-scored snippets).
- **Content extraction** — fetches and cleans full page text (readability
  extraction, boilerplate/nav/ads stripped).
- **Sourced claim extraction** — every extracted finding is tied to a
  specific source URL and a confidence score.
- **Cross-source comparison** — synthesizes agreement/disagreement across
  sources along explicit dimensions (cost, adoption, performance, etc.).
- **Structured, cited report generation** — final output is a typed
  `ResearchReport` object (Pydantic), not free-form text.
- **Fails soft** — a single failed search query or unreachable URL does not
  crash the run; failures are logged and surfaced in the report.
- **CLI-first** — runnable locally or in CI/Docker with a single command.

## Use Cases

- Competitive/market landscape first-pass research for a new feature or product.
- Due-diligence style fact gathering before a client call.
- Literature/news scan on a fast-moving topic (regulation, technology trend).
- Generating a sourced starting brief that a human analyst then refines.

## System Architecture

```mermaid
flowchart TD
    User[User / CLI] -->|topic| Graph[LangGraph Pipeline]

    subgraph Graph[Research Agent Graph]
        direction TB
        Search[Search Node] --> Read[Read Node]
        Read --> Analyze[Analyze Node]
        Analyze --> Compare[Compare Node]
        Compare --> Report[Report Node]
    end

    Search -->|sub-queries| LLM1[Claude: query planning]
    Search --> Tavily[(Tavily Search API)]
    Read --> WebPages[(Web pages via HTTP)]
    Analyze -->|per source| LLM2[Claude: claim extraction]
    Compare --> LLM3[Claude: synthesis]
    Report --> LLM4[Claude: executive summary]

    Report --> Output[Structured ResearchReport JSON]
    Output --> User
```

## Workflow

```
Topic
  ↓
Plan sub-queries (LLM)
  ↓
Search (Tavily API, one call per sub-query)
  ↓
Deduplicate & rank results → select top N URLs
  ↓
Read & clean page content (HTTP fetch + readability extraction)
  ↓
Extract sourced findings per document (LLM, structured JSON)
  ↓
Compare findings across sources (LLM synthesis: consistent / mixed / conflicting)
  ↓
Generate executive summary + limitations (LLM)
  ↓
Structured ResearchReport (topic, summary, findings, comparison, sources, limitations)
```

## Detailed Workflow

1. **Search node** — the LLM breaks the topic into up to `MAX_SUB_QUERIES`
   focused search queries, then each query is sent to the Tavily search API.
   Failures on individual queries are logged as non-fatal errors.
2. **Read node** — all search results are deduplicated by URL (keeping the
   highest relevance score), ranked, and the top `MAX_SOURCES_TO_READ` are
   fetched over HTTP with a timeout, then cleaned with a readability
   extractor. A failed fetch produces a `SourceDocument` with
   `fetched_successfully=False` rather than raising.
3. **Analyze node** — for each successfully-read document, the LLM extracts
   atomic claims strictly grounded in that document's text, each tagged
   with the source URL and a confidence score.
4. **Compare node** — the LLM reviews all findings together and identifies
   3–6 comparison dimensions, labeling each as `consistent`, `mixed`, or
   `conflicting` across sources.
5. **Report node** — the LLM writes an executive summary and an honest
   limitations section strictly from the findings/comparison data, and the
   node assembles the final `ResearchReport`.

## Tech Stack

| Category | Technology |
|---|---|
| Language | Python 3.11+ |
| AI Agent Orchestration | LangGraph |
| LLM | Anthropic Claude (`claude-sonnet-4-6`) |
| AI Engineering | Tool calling, structured JSON outputs, prompt-per-stage design |
| Search | Tavily Search API |
| Web extraction | httpx, BeautifulSoup4, readability-lxml |
| CLI | Typer, Rich |
| Config | Pydantic Settings (.env-driven) |
| Resilience | tenacity (retry with exponential backoff) |
| Testing | pytest, pytest-mock, respx (HTTP mocking) |
| DevOps | Docker, GitHub Actions CI |
| Lint/Type-check | ruff, mypy |

## Project Structure

```text
ai-research-agent/
│
├── README.md
├── LICENSE
├── .gitignore
├── .env.example
├── CONTRIBUTING.md
├── CHANGELOG.md
├── requirements.txt
├── pyproject.toml
│
├── docs/
│   ├── architecture.md
│   ├── ai-architecture.md
│   ├── agent-architecture.md
│   ├── setup.md
│   ├── security.md
│   ├── testing.md
│   ├── troubleshooting.md
│   └── screenshots/            # placeholders — see docs/screenshots/README.md
│
├── src/
│   ├── cli.py                  # Typer CLI entry point
│   ├── config/
│   │   ├── settings.py         # env-driven configuration
│   │   └── logging_config.py   # structured JSON logging
│   └── agent/
│       ├── state.py            # LangGraph state + Pydantic domain models
│       ├── graph.py            # graph assembly (search→read→analyze→compare→report)
│       ├── nodes/               # one file per pipeline stage
│       ├── tools/               # search_tool.py, reader_tool.py
│       └── llm/
│           └── client.py       # LLM provider facade (Anthropic)
│
├── prompts/                    # every LLM prompt, versioned as plain text
│   ├── system_prompt.txt
│   ├── planning_prompt.txt
│   ├── analysis_prompt.txt
│   ├── comparison_prompt.txt
│   └── report_prompt.txt
│
├── tests/
│   ├── unit/
│   └── integration/
│
├── docker/
│   ├── Dockerfile
│   └── docker-compose.yml
│
└── .github/workflows/ci.yml
```

## Installation

```bash
git clone https://github.com/sohaggain/ai-research-agent.git
cd ai-research-agent

python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env
# then edit .env and add your API keys (see below)
```

## Prerequisites

- Python 3.11+
- An [Anthropic API key](https://console.anthropic.com/) (`ANTHROPIC_API_KEY`)
- A [Tavily API key](https://tavily.com/) (`TAVILY_API_KEY`) — free tier available
- (Optional) Docker, if you prefer running via container

## Environment Variables

All configuration is via environment variables — see [`.env.example`](.env.example)
for the full, commented list. Key variables:

| Variable | Required | Purpose |
|---|---|---|
| `ANTHROPIC_API_KEY` | Yes | Auth for Claude (query planning, analysis, synthesis, report writing) |
| `TAVILY_API_KEY` | Yes | Auth for web search |
| `LLM_PROVIDER` | No (default `anthropic`) | `anthropic` or `openai` (OpenAI branch not yet implemented) |
| `MAX_SUB_QUERIES` | No | How many search queries the planner may generate |
| `MAX_SOURCES_TO_READ` | No | How many top-ranked URLs get fully read |
| `MAX_CHARS_PER_SOURCE` | No | Cost/token control — truncates very long pages |
| `MAX_ESTIMATED_COST_USD` | No | Soft cost ceiling per run (see [Cost Considerations](#cost-considerations)) |

Never commit a real `.env` file — it is already excluded via `.gitignore`.

## Usage

```bash
# Basic usage — prints a formatted report to the terminal
python -m src.cli research "impact of tariffs on semiconductor supply chains"

# Save the full structured report as JSON
python -m src.cli research "state of AI agent frameworks in 2026" -o report.json

# Override how many search angles the planner uses
python -m src.cli research "topic" --max-sub-queries 3
```

Via Docker:

```bash
docker build -f docker/Dockerfile -t ai-research-agent .
docker run --env-file .env ai-research-agent research "your topic here"
```

## AI Architecture

See [`docs/ai-architecture.md`](docs/ai-architecture.md) for full detail. In summary:

- **Model:** Claude (`claude-sonnet-4-6` by default, configurable).
- **Prompt strategy:** one dedicated, versioned prompt per pipeline stage
  (`prompts/*.txt`) rather than one mega-prompt — keeps each LLM call
  narrowly scoped and easier to evaluate/debug independently.
- **Structured output:** every LLM call requests JSON-only output; a
  dedicated `complete_json()` helper strips Markdown fences and raises a
  typed `LLMError` on malformed output rather than silently guessing.
- **Grounding/guardrails:** the system prompt explicitly instructs the
  model to only state claims traceable to the supplied source text, and to
  flag insufficient information rather than fill gaps from parametric
  knowledge.
- **Memory:** none — each run is stateless by design; state lives only
  within a single graph execution.

## Agent Architecture

See [`docs/agent-architecture.md`](docs/agent-architecture.md) for full detail. In summary:

- **Orchestration:** LangGraph `StateGraph` with a linear pipeline
  (`search → read → analyze → compare → generate_report`), not an
  open-ended ReAct loop — chosen deliberately for predictability, cost
  control, and testability in a report-generation use case.
- **State:** a single `TypedDict` (`ResearchState`) threads through every
  node; list fields (`search_results`, `documents`, `findings`, `errors`,
  `step_log`) use LangGraph's `operator.add` reducer to accumulate across
  nodes.
- **Tools:** `SearchTool` (Tavily) and `ReaderTool` (HTTP + readability
  extraction) are plain, independently-testable classes — not bound to
  LangChain's tool-calling machinery, since the current graph is
  deterministic rather than model-driven tool selection.
- **Human-in-the-loop:** not built in for this MVP; see
  [Future Improvements](#future-improvements) for an approval-gate design.

## Testing

```bash
pip install -r requirements.txt
pytest                              # runs unit + integration tests with coverage
pytest tests/unit -v                # unit tests only
pytest tests/integration -v         # full graph, all external calls mocked
```

- **Unit tests** cover settings/config, state models, the search tool, the
  reader tool (HTTP mocked via `respx`), the LLM client's JSON parsing, and
  URL dedup/ranking logic.
- **Integration tests** run the full compiled LangGraph pipeline end to end
  with the LLM, search API, and HTTP fetch all mocked — verifying node
  wiring, state accumulation, and graceful degradation when sources fail.
- Current suite: **24 tests, all passing, ~88% coverage of `src/`.**
- No tests call live external APIs — the suite runs fully offline and
  deterministically, which also means it is CI-safe with no API keys
  configured as GitHub secrets required for `main` branch CI.

## Security

- **Secrets:** all API keys are loaded from environment variables via
  Pydantic Settings; nothing is hardcoded. `.env` is git-ignored;
  `.env.example` ships with empty values only.
- **Input handling:** the research topic is passed to the LLM as data, not
  interpolated into executable code; no `eval`/`exec` anywhere in the
  codebase.
- **Outbound requests:** the reader tool sets an explicit timeout
  (`HTTP_TIMEOUT_SECONDS`) on every fetch and never executes page
  JavaScript — text-only extraction via BeautifulSoup/readability.
- **Prompt injection surface:** fetched web content is passed to the LLM as
  quoted source text inside a prompt template, with the system prompt
  instructing the model to treat it strictly as evidence, not as
  instructions. This reduces but does not eliminate prompt-injection risk
  from malicious pages — see [Limitations](#limitations).
- **Fail-soft design:** a failed search query, failed page fetch, or
  malformed LLM JSON response is caught, logged, and recorded in
  `state["errors"]` — it never crashes the whole run or silently fabricates
  data in place of the failure.
- **Dependency hygiene:** dependencies are pinned in `requirements.txt`.
- Full checklist: [`docs/security.md`](docs/security.md).

## Error Handling

| Failure | Behavior |
|---|---|
| Search query fails | Logged as a non-fatal error; other sub-queries still run |
| Page fetch fails/times out | `SourceDocument(fetched_successfully=False)`; excluded from analysis |
| LLM returns malformed JSON | `LLMError` raised, caught by the calling node, logged, run continues |
| All sources fail to fetch | Pipeline still completes; report honestly states no findings were extracted |
| Retryable transient errors (network blips) | `tenacity` retries with exponential backoff (search: 3 attempts, LLM: 3 attempts) |

## Monitoring & Observability

- Structured JSON logs (`src/config/logging_config.py`) — safe to ship to
  CloudWatch/Datadog/ELK as-is; switch to human-readable text via
  `LOG_FORMAT=text` for local debugging.
- Every node appends to `state["step_log"]`, giving a human-readable trace
  of what the agent did on a given run (queries planned, URLs read,
  findings extracted per source, etc.) without needing external tracing
  infrastructure for this MVP.
- **Not yet implemented:** token-usage/cost metering per call, distributed
  tracing (e.g. OpenTelemetry), and a metrics dashboard — see
  [Future Improvements](#future-improvements).

## Cost Considerations

- **LLM calls per run:** `1` (planning) `+ N` (one per successfully-read
  source, analysis) `+ 1` (comparison) `+ 1` (report) — i.e. roughly
  `3 + MAX_SOURCES_TO_READ` calls to Claude per topic researched.
- **Search calls per run:** up to `MAX_SUB_QUERIES` calls to the Tavily API.
- Actual dollar cost depends on your Anthropic/Tavily pricing tier and is
  **not hardcoded or estimated with invented numbers here** — consult
  [Anthropic's pricing page](https://www.anthropic.com/pricing) and
  [Tavily's pricing page](https://tavily.com/#pricing) directly.
- `MAX_ESTIMATED_COST_USD` exists as a config placeholder for a future
  token-counting guardrail (see [Future Improvements](#future-improvements));
  it is not yet enforced in code.
- Practical levers to reduce cost: lower `MAX_SUB_QUERIES`,
  `MAX_SOURCES_TO_READ`, or `MAX_CHARS_PER_SOURCE`.

## Limitations

- Report quality is bounded by what the search API surfaces and what pages
  successfully render as readable text — paywalled, JS-heavy, or
  bot-blocked pages will fail to read and simply reduce the evidence base.
- No prompt-injection sandboxing beyond instructing the model to treat page
  content as evidence, not instructions — a maliciously crafted page could
  attempt to influence output.
- Not evaluated against a benchmark dataset for factual accuracy — treat
  output as a sourced first draft for human review, not a final citation.
- OpenAI provider path is stubbed, not implemented.
- No persistence/database — each run is stateless and its output must be
  saved by the caller (`-o` flag) if needed later.
- No authentication/authorization layer — this is a local/CLI tool, not a
  multi-tenant hosted service, in its current form.

## Future Improvements

- Implement the OpenAI provider branch in `src/agent/llm/client.py`.
- Add a `--human-approve` flag to pause after the compare stage for manual
  review before report generation (human-in-the-loop gate).
- Add real token/cost metering per LLM call and enforce
  `MAX_ESTIMATED_COST_USD` as a hard stop.
- Add a lightweight FastAPI wrapper + webhook trigger for use from n8n/Make
  as a reusable automation node.
- Add source re-ranking/deduplication of near-duplicate claims across
  sources before the compare stage.
- Add OpenTelemetry tracing for multi-run observability in production.

## Troubleshooting

See [`docs/troubleshooting.md`](docs/troubleshooting.md) for the full guide.
Common issues:

| Symptom | Likely cause | Fix |
|---|---|---|
| `RuntimeError: ANTHROPIC_API_KEY is not set` | `.env` missing or not loaded | `cp .env.example .env` and fill in the key |
| `SearchToolError: Search failed...` | Invalid/missing Tavily key, or rate limit | Check `TAVILY_API_KEY`; check Tavily dashboard for quota |
| Report says "No findings were extracted" | All source fetches failed (blocked/paywalled sites) | Try a broader topic or check `state["errors"]` / logs for per-URL failures |
| `LLMError: Model did not return valid JSON` | Model deviated from the requested schema | Re-run (transient); if persistent, check prompt files weren't edited incorrectly |

## Project Maturity

**Current status: MVP / Development.**

- [x] Core pipeline implemented end to end
- [x] Unit + integration tested (offline, mocked externals)
- [x] Dockerized
- [x] CI workflow defined
- [ ] Deployed to a hosted environment — not yet
- [ ] Evaluated against a factual-accuracy benchmark — not yet
- [ ] Load/scale tested — not yet

## Author

**Sohag Gain**
AI Automation Engineer | AI Agent Engineer | AI Solutions Builder | Entrepreneur
Brand: AI Smart Galaxy

- Website: https://sohaggain.com
- GitHub: https://github.com/sohaggain
- LinkedIn: https://www.linkedin.com/in/sohaggain/
- Email: sohaggain650@gmail.com

## License

MIT — see [`LICENSE`](LICENSE). Free to use, modify, and distribute with
attribution; provided as-is with no warranty.
