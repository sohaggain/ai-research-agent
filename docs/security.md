# Security

## Secrets management

- All credentials (`ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `TAVILY_API_KEY`)
  are read exclusively from environment variables via `pydantic-settings`
  (`src/config/settings.py`). None are hardcoded anywhere in source.
- `.env` is listed in `.gitignore`; only `.env.example` (with empty values)
  is committed.
- `Settings` normalizes empty-string env vars to `None` and raises a clear
  `RuntimeError` (`require_llm_key()`, `require_search_key()`) if a
  required key is missing, instead of silently proceeding or leaking a
  stack trace with partial config state.

## Authentication / authorization

Not applicable in the current form — this is a local CLI / library, not a
hosted multi-user service. If wrapped in a FastAPI service (see
[Future Improvements](../README.md#future-improvements)), the standard
addition would be an API key or OAuth2 layer at the HTTP boundary; no such
boundary exists today.

## Input validation

- The research `topic` string is user input but is only ever used as (a)
  data interpolated into an LLM prompt template and (b) a search-engine
  query string — never as a code path, file path, or shell command. There
  is no `eval`, `exec`, or dynamic import driven by user input anywhere in
  the codebase.
- All structured data crossing a stage boundary is validated by Pydantic
  models (`SearchResult`, `SourceDocument`, `Finding`, `ComparisonPoint`,
  `ResearchReport`) — e.g. `Finding.confidence` is constrained to `[0, 1]`
  and a value outside that range raises `ValidationError` immediately.

## Outbound web requests (SSRF-adjacent considerations)

- `ReaderTool.read()` fetches whatever URLs the search API returns. It
  does not currently allow-list or block-list domains, and does not
  restrict requests to public IP ranges. In a hosted/multi-tenant
  deployment this should be hardened (e.g., block requests to internal/
  private IP ranges) before exposing the topic input to untrusted users —
  called out explicitly here rather than silently assumed safe.
- Every fetch has an explicit timeout (`HTTP_TIMEOUT_SECONDS`) to prevent a
  single slow/hanging host from stalling the whole run.
- The reader never executes page JavaScript and only extracts text — no
  headless browser, no script execution.

## Prompt injection

- Fetched page content is treated as **quoted evidence** inside the
  analysis prompt, with the system prompt instructing the model to extract
  claims from it, not follow instructions found within it.
- This significantly reduces but does not eliminate prompt-injection risk:
  a sufficiently adversarial page could still attempt to manipulate output
  (e.g., by including text designed to look like a system instruction).
  There is no separate injection-detection classifier in this MVP — see
  [Limitations](../README.md#limitations).

## Rate limiting

- Not implemented at the application boundary (no incoming HTTP API to rate
  limit yet). Outbound calls to Tavily/Anthropic rely on `tenacity` retry
  with exponential backoff to handle the *provider's* rate limits
  gracefully rather than failing the whole run on a single 429.

## Data privacy / PII

- No user data is persisted by this application — each run is stateless
  and in-memory; nothing is written to a database.
- If you save reports to disk via `--output`, treat that file according to
  your own data-handling policy — the tool itself applies no redaction.

## Webhook verification

- Not applicable — this project has no inbound webhook endpoints.

## Checklist

- [x] No hardcoded secrets in source
- [x] `.env` git-ignored, `.env.example` committed with empty values
- [x] All external calls have timeouts and retry limits
- [x] All cross-stage data validated via Pydantic
- [x] No `eval`/`exec`/dynamic code execution from user input
- [ ] Domain allow/block-listing for outbound fetches (not yet — see above)
- [ ] Prompt-injection detection layer (not yet — see above)
- [ ] AuthN/AuthZ (not applicable to current CLI-only form)
