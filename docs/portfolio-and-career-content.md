# Portfolio, Resume, LinkedIn & Interview Content

Supporting content for using this project professionally. All links marked
`TODO` should be filled in only once they genuinely exist — do not publish
this page with fabricated links.

---

## 1. Repository Information

- **Repository name:** `ai-research-agent`
- **Repository description (GitHub, ≤160 chars):**
  > AI research agent built with LangGraph and Claude: plans searches, reads sources, extracts sourced findings, compares them, and writes a cited report.
- **Recommended GitHub topics/tags:** `ai-agent`, `langgraph`, `anthropic`, `claude`, `llm`, `tool-calling`, `web-research`, `rag-adjacent`, `python`, `automation`

---

## 2. Portfolio Website Content (sohaggain.com)

**Project Title:** AI Research Agent

**One-line description:** A LangGraph + Claude agent that turns a topic into a sourced, comparison-driven research report.

**Problem:** Manually researching a topic thoroughly — multiple searches, many tabs, cross-checking claims — is slow and hard to audit.

**Solution:** An automated, five-stage agent (search → read → analyze → compare → report) that grounds every claim in a specific source URL and explicitly flags disagreement between sources.

**Key Features:**
- Automatic query planning from a single topic
- Multi-source web search and content extraction
- Sourced, confidence-scored claim extraction
- Cross-source comparison with agreement/conflict labeling
- Structured, typed report output (not free-form text)

**Tech Stack:** Python, LangGraph, Anthropic Claude, Tavily Search API, httpx, Pydantic, Docker, GitHub Actions

**Architecture summary:** Linear LangGraph state machine; each node combines a deterministic tool call (search/fetch) with a narrowly-scoped LLM call using stage-specific prompts and structured JSON output.

**Business value:** Designed to reduce the manual time spent on first-pass topic research and to make the resulting claims auditable back to their sources — not to replace human review on high-stakes decisions.

**GitHub link:** https://github.com/sohaggain/ai-research-agent
**Live Demo:** Not publicly deployed yet.
**Demo Video:** Demo video will be added after implementation.

**Project Category:** AI Agent / Technical Project
**Difficulty:** Intermediate–Advanced
**Skills demonstrated:** AI agent orchestration (LangGraph), prompt engineering for structured output, API integration, resilient tool design (retries, fail-soft), test-driven development with mocked externals, Docker/CI packaging, technical documentation.

---

## 3. Resume Project Entry

**AI Research Agent** — LangGraph & Claude agent for automated, sourced topic research

- Designed and built a 5-stage AI agent pipeline (search → read → analyze → compare → report) using LangGraph to orchestrate deterministic tool calls and Claude for structured-output reasoning.
- Implemented a resilient search/read layer (Tavily API + readability-based content extraction) with retry/backoff and fail-soft error handling so individual source failures never crash a run.
- Engineered a citation-grounded extraction and synthesis system where every generated claim is traceable to a specific source URL, with explicit agreement/conflict labeling across sources.
- Achieved 88% test coverage across unit and integration tests, with the full LangGraph pipeline tested end-to-end using mocked external services (offline, deterministic CI).
- Packaged the project for production readiness: Dockerfile, GitHub Actions CI (lint, type-check, test, build), structured JSON logging, and environment-variable-driven configuration.

*(No performance/usage metrics are claimed here beyond what is stated above, per the project's honesty policy — update with real measured results after deployment.)*

---

## 4. LinkedIn Project Description

Built an AI Research Agent using LangGraph and Claude that automates the tedious part of topic research: planning search angles, reading multiple sources, extracting sourced claims, and comparing them into a structured report — every finding traceable back to its source URL.

Tech: Python, LangGraph, Anthropic Claude, Tavily Search API, Docker, GitHub Actions.

GitHub: https://github.com/sohaggain/ai-research-agent
Demo: Coming soon.

---

## 5. Interview Preparation

### Project-specific questions

1. **Walk me through what happens when a user runs a research query.**
   The topic is passed into a compiled LangGraph state machine. The search node asks Claude to break the topic into up to N sub-queries, then calls the Tavily search API for each. The read node deduplicates and ranks results by score, fetches the top URLs, and extracts clean text via a readability parser. The analyze node asks Claude to extract sourced claims from each document independently. The compare node synthesizes agreement/conflict dimensions across all findings. The report node writes an executive summary and limitations section and assembles the final typed `ResearchReport`.

2. **Why LangGraph instead of a simple `for` loop calling the LLM?**
   LangGraph gives explicit state management with typed reducers (e.g. accumulating findings/errors across nodes via `operator.add`), a clear graph structure that's easy to reason about and extend (e.g. adding a human-approval interrupt), and a foundation that generalizes to non-linear flows later without a rewrite.

3. **Why a linear pipeline instead of a ReAct-style autonomous loop?**
   For a "produce a report on this topic" task, the stages are well understood ahead of time. A linear graph gives predictable cost (a bounded number of LLM/search calls), easier testing (each node is a pure function of state), and easier debugging (a fixed, readable step log) — at the cost of the agent not being able to dynamically decide to search again if the first round of evidence is thin. That tradeoff is documented explicitly rather than hidden.

4. **How do you keep the LLM from hallucinating facts?**
   The system prompt instructs the model to ground every claim in the supplied source text and explicitly say when information is missing rather than fill gaps. Findings are also confidence-scored, and comparisons explicitly label disagreement instead of silently resolving it. This reduces but doesn't eliminate hallucination risk — there's no automated factuality evaluation yet, which is called out honestly in Limitations.

5. **What's in the state object, and why?**
   `ResearchState`, a `TypedDict` with overwrite fields (topic, comparison, report, status) and accumulate fields (search_results, documents, findings, errors, step_log) using LangGraph's `operator.add` reducer, so every node's contribution to logs/errors/findings is preserved as the run progresses instead of being overwritten.

6. **How do you test something that depends on three external APIs?**
   Every external call — Tavily search, HTTP page fetch, Anthropic completions — is wrapped in a thin class/function (`SearchTool`, `ReaderTool`, `LLMClient`) that can have its underlying client swapped for a mock. Unit tests mock at that boundary; the integration test mocks the same boundaries but exercises the real compiled LangGraph graph, so wiring and state-merging logic is genuinely tested, not just individual functions.

7. **What happens if a page fails to load?**
   `ReaderTool.read()` catches the exception, logs it, and returns a `SourceDocument` with `fetched_successfully=False` rather than raising. The analyze node filters to only successfully-read documents, so one bad URL degrades the evidence base rather than crashing the run.

8. **How would you extend this to compare across dozens of sources instead of ~5?**
   Increase `MAX_SOURCES_TO_READ`/`MAX_SUB_QUERIES`, but more importantly parallelize the read and analyze stages (currently sequential) with `asyncio.gather`, and likely add a deduplication/clustering step before the compare stage so near-duplicate claims from many sources don't overwhelm the synthesis prompt.

9. **Why store prompts as separate `.txt` files instead of inline strings?**
   Keeps prompt iteration decoupled from code changes — a prompt engineer/reviewer can read, diff, and improve `prompts/analysis_prompt.txt` without touching Python, and it makes prompt versioning explicit in git history.

10. **What would you change before putting this in front of real users?**
    Add the OpenAI provider branch for redundancy, implement real cost metering against `MAX_ESTIMATED_COST_USD`, add domain allow/block-listing on outbound fetches for SSRF hardening, build a small evaluation set to measure extraction quality, and add a human-approval gate before the final report-writing call.

### Architecture questions

11. **Why is `Settings` constructed once and injected via `functools.partial` instead of read from the environment inside each node?**
    Avoids scattering `os.getenv` calls throughout the codebase, makes every node's dependencies explicit and mockable in tests (see `test_settings` fixture), and guarantees every node in a single run sees the same configuration snapshot.

12. **Why are domain objects Pydantic models instead of plain dicts?**
    Validation at every stage boundary (e.g. `Finding.confidence` bounded to `[0,1]`) catches malformed data immediately at the point it's produced, not somewhere downstream where it's harder to trace back.

13. **How does data flow from the search node to the read node?**
    The search node returns `{"search_results": [...]}` as a partial state update; LangGraph merges it into `ResearchState["search_results"]` via the `operator.add` reducer; the read node reads `state["search_results"]`, deduplicates/ranks, and fetches the top N.

14. **Why does the graph use `functools.partial` instead of a class-based node with `__init__`?**
    Keeps nodes as plain functions matching LangGraph's expected `(state) -> dict` signature while still injecting `settings` — simpler than introducing a class hierarchy for five straightforward, non-stateful functions.

15. **What would break if two nodes tried to write to the same state key with different reducers?**
    LangGraph would raise a configuration error at graph-build time (as happened during development — an earlier draft named a node `"report"`, colliding with the `report` state key, and had to be renamed to `generate_report`).

### AI / automation questions

16. **How do you make the LLM return JSON reliably?**
    The system prompt explicitly demands JSON-only output; `complete_json()` additionally strips Markdown code-fence wrappers defensively; if parsing still fails, a typed `LLMError` is raised and caught by the calling node rather than silently returning malformed data.

17. **How do you control cost per run?**
    `MAX_SUB_QUERIES`, `MAX_SOURCES_TO_READ`, and `MAX_CHARS_PER_SOURCE` bound the number and size of LLM calls. A configured `MAX_ESTIMATED_COST_USD` ceiling exists but is not yet enforced in code — documented honestly as a known gap.

18. **Why one LLM call per document in analysis instead of batching all documents into one call?**
    Keeps each call's context small and focused (easier grounding — "is this claim in *this* text"), keeps failures isolated per-document, and keeps the comparison stage as the single place where cross-document reasoning happens, rather than blurring that responsibility.

19. **How would you add tool calling (native LLM function calling) to this project?**
    Rearchitect the graph as a ReAct-style loop where the model itself, given `search` and `read` as callable tools (via Claude's tools parameter), decides when to search again versus stop and synthesize — appropriate if research depth needs to be dynamic per topic rather than fixed by config.

20. **How do you evaluate whether the agent's findings are actually correct?**
    Currently: not automatically — this is an explicit, documented limitation. The next step would be a small labeled set of topics with human-verified expected findings to regression-test extraction quality over time.

### Security questions

21. **How are API keys protected in this project?**
    Loaded exclusively from environment variables via `pydantic-settings`; `.env` is git-ignored; only `.env.example` with empty values is committed; missing keys raise a clear `RuntimeError` rather than failing silently or logging a stack trace containing partial config.

22. **What's your biggest unaddressed security risk here?**
    Outbound fetches in `ReaderTool` aren't domain-restricted — in a hosted, multi-tenant deployment that's an SSRF-adjacent risk worth hardening (block private/internal IP ranges) before exposing it to untrusted input, which is called out explicitly in `docs/security.md` rather than left implicit.

23. **How do you handle prompt injection from fetched web pages?**
    Page content is passed to the LLM as quoted evidence within a structured prompt, with the system prompt instructing the model to extract claims from it, not follow embedded instructions. This reduces but doesn't eliminate risk — no dedicated injection-detection layer exists yet.

24. **Is there any authentication in this project?**
    No — it's a local CLI/library, not a hosted multi-user service in its current form. AuthN/AuthZ would be added at the HTTP boundary if/when it's wrapped in a FastAPI service.

25. **How do you avoid leaking secrets in logs?**
    Structured logs only ever include fields explicitly passed via `extra={...}` in each log call (search query, URL, error message) — API keys are never logged, and the `Settings` object itself is never dumped to logs.

### Failure / scalability questions

26. **What happens if the LLM API is down?**
    `tenacity` retries each LLM call up to 3 times with exponential backoff; if still failing, the calling node catches the resulting exception, logs it to `state["errors"]`, and the pipeline continues with degraded (possibly empty) output for that stage rather than crashing the whole run.

27. **How do you prevent duplicate work if the same URL appears in multiple search results?**
    `_select_top_urls()` in `read_node.py` deduplicates by URL, keeping the highest-scoring instance, before any fetching happens.

28. **How would you scale this to handle many concurrent research requests?**
    Wrap the graph in a task queue (e.g., FastAPI + background worker or a queue like Redis/RQ), parallelize independent I/O within a single run (concurrent `ReaderTool.read()` calls), and add per-tenant rate limiting against the LLM/search provider quotas.

29. **What's the failure mode if every single source URL is unreachable?**
    The pipeline still completes: `documents` will all have `fetched_successfully=False`, `analyze_node` filters them out (producing zero findings), and `report_node` produces a report that honestly states no findings were extracted — verified explicitly by
    `tests/integration/test_graph.py::test_pipeline_degrades_gracefully_with_no_findings`.

30. **How would you add caching to avoid re-researching the same topic repeatedly?**
    Add a cache keyed on a normalized topic string (and possibly sub-query set) in front of `run_research()`, likely backed by Redis or a simple file/SQLite cache for a single-instance deployment, with a TTL appropriate to how fast the topic's information changes.

---

## 6. Project Completion Checklist

```text
PROJECT COMPLETION CHECKLIST

[x] Requirements defined
[x] Architecture designed
[x] Repository structure created
[x] Code implemented
[x] Environment variables configured (.env.example)
[ ] Database configured (not applicable — no database in this project)
[x] APIs integrated (Anthropic, Tavily)
[x] AI integration completed
[ ] Automation workflow completed (n/a — no n8n/Make workflow in this project)
[x] Error handling implemented
[ ] Authentication implemented (n/a — CLI-only, no hosted auth boundary)
[x] Security reviewed (docs/security.md)
[x] Tests written (24 tests, unit + integration)
[x] Tests passed (24/24, ~88% coverage)
[x] Documentation completed
[x] README completed
[ ] Screenshots captured — see docs/screenshots/README.md for the plan
[ ] Demo video recorded
[ ] Live demo deployed
[ ] GitHub uploaded
[ ] Portfolio page created (content ready above — publish to sohaggain.com)
[ ] Resume entry created (content ready above)
[ ] LinkedIn description created (content ready above)
[x] Interview preparation completed (30 Q&A above)
```
