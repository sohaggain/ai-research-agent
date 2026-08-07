# Changelog

All notable changes to this project are documented here.
Format loosely follows [Keep a Changelog](https://keepachangelog.com/).

## [0.1.0] - Unreleased (MVP)

### Added
- Initial LangGraph pipeline: search → read → analyze → compare → generate_report.
- `SearchTool` (Tavily API integration) with retry/backoff.
- `ReaderTool` (HTTP fetch + readability content extraction) with fail-soft
  behavior on unreachable/blocked pages.
- `LLMClient` facade over Anthropic Claude with structured JSON output
  parsing and error handling.
- Per-stage prompt files under `prompts/`.
- Typer-based CLI (`src/cli.py`) with formatted terminal output and
  optional JSON export.
- Pydantic-based configuration (`src/config/settings.py`) driven entirely
  by environment variables.
- Structured JSON logging.
- Unit test suite (settings, state models, search tool, reader tool, LLM
  client, read-node URL selection) and integration test suite (full graph,
  externally mocked) — 24 tests, ~88% coverage.
- Dockerfile + docker-compose for containerized runs.
- GitHub Actions CI workflow (lint, type-check, test, Docker build).

### Known limitations
- OpenAI provider path is stubbed but not implemented.
- No hosted deployment yet.
- No cost-metering enforcement yet (`MAX_ESTIMATED_COST_USD` is a
  placeholder for future work).
