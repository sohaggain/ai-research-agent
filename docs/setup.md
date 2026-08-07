# Setup Guide

## 1. Clone and enter the project

```bash
git clone https://github.com/sohaggain/ai-research-agent.git
cd ai-research-agent
```

## 2. Create a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
```

## 3. Install dependencies

```bash
pip install -r requirements.txt
```

## 4. Get API keys

| Service | Where to get it | Free tier? |
|---|---|---|
| Anthropic Claude | https://console.anthropic.com/ | Pay-as-you-go, no free tier at time of writing — check current pricing |
| Tavily Search | https://tavily.com/ | Yes, generous free tier for development |

## 5. Configure environment variables

```bash
cp .env.example .env
```

Open `.env` and fill in at minimum:

```env
ANTHROPIC_API_KEY=sk-ant-...
TAVILY_API_KEY=tvly-...
```

Every other variable in `.env.example` has a sensible default and is
optional to change.

## 6. Verify the install

```bash
pytest
```

All tests should pass without needing real API keys — the test suite mocks
every external call.

## 7. Run your first research query

```bash
python -m src.cli research "current state of open-source LLM agent frameworks"
```

## 8. (Optional) Run via Docker instead

```bash
docker build -f docker/Dockerfile -t ai-research-agent .
docker run --env-file .env ai-research-agent research "your topic"
```

## Troubleshooting the setup itself

- **`ModuleNotFoundError` on `src`** — make sure you're running commands
  from the project root (where `requirements.txt` lives), since imports
  are `src.` prefixed.
- **`lxml.html.clean` import error** — this project pins
  `lxml[html_clean]`; if you installed dependencies from a stale
  `requirements.txt`, re-run `pip install -r requirements.txt`.
- See [troubleshooting.md](troubleshooting.md) for runtime (not setup)
  issues.
