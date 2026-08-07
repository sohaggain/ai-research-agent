# Contributing

This is primarily a portfolio/reference project, but contributions,
bug reports, and suggestions are welcome.

## Development setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in your own API keys for local testing
```

## Before opening a PR

```bash
ruff check src tests        # lint
mypy src --ignore-missing-imports
pytest                      # unit + integration tests, must pass
```

## Guidelines

- Keep node logic in `src/agent/nodes/` small and single-purpose; one node
  = one pipeline stage.
- Every new external call (LLM, HTTP, search) should fail soft where
  reasonable and log via `src/config/logging_config.py`, not raise
  uncaught exceptions that crash the whole graph.
- New prompts go in `prompts/` as plain `.txt` files, not inline strings.
- Add or update tests for any behavior change — PRs without tests for new
  logic will be asked to add them.
- Do not commit real API keys, `.env` files, or sample data containing
  personal/client information.
