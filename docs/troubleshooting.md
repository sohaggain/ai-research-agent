# Troubleshooting

## `RuntimeError: ANTHROPIC_API_KEY is not set. Add it to your .env file.`

You haven't configured your `.env` file, or you're running from a
directory where `.env` isn't loaded.

**Fix:**
```bash
cp .env.example .env
# edit .env and set ANTHROPIC_API_KEY=sk-ant-...
```
Make sure you run commands from the project root — `pydantic-settings`
loads `.env` relative to the working directory.

## `RuntimeError: TAVILY_API_KEY is not set...`

Same cause/fix as above, for the Tavily key. Get a free key at
https://tavily.com.

## `SearchToolError: Search failed for query='...'`

Usually means:
- The Tavily API key is invalid or expired.
- You've hit a rate limit / quota on your Tavily plan.
- A transient network issue (the tool already retries 3 times with
  backoff before raising this).

**Fix:** verify the key in the Tavily dashboard; check your quota; try
again after a short wait.

## Report says "No findings were extracted; unable to produce a research summary."

This means every source URL failed to fetch or produced no usable content
(common with paywalled sites, aggressive bot-blocking, or JS-only pages).

**Fix:**
- Check `state["errors"]` / the printed error list in the CLI output for
  the specific per-URL failures.
- Try a broader or differently-phrased topic — different search results
  may be more accessible.
- Increase `MAX_SOURCES_TO_READ` in `.env` so more candidate URLs are
  attempted.

## `LLMError: Model did not return valid JSON: ...`

The model deviated from the requested JSON-only response format for one
call in the pipeline. The calling node catches this, logs it, and the run
continues (that stage's contribution will simply be empty/partial).

**Fix:** usually transient — re-run. If it happens consistently for a
particular prompt, check that the corresponding file in `prompts/` hasn't
been edited in a way that removed the "respond ONLY with JSON" instruction.

## `ImportError: lxml.html.clean module is now a separate project`

Your installed `lxml` version split out the HTML-cleaning extra.

**Fix:**
```bash
pip install "lxml[html_clean]"
# or simply:
pip install -r requirements.txt   # already pins lxml[html_clean]
```

## Tests fail locally but pass in CI (or vice versa)

Make sure you're using Python 3.11+ and a fresh virtual environment with
exactly `requirements.txt` installed — version drift in `lxml`/`readability`
is the most common source of local-only failures.

## The agent seems slow

Expected — it makes multiple sequential LLM calls (roughly
`3 + MAX_SOURCES_TO_READ`, see
[Cost Considerations](../README.md#cost-considerations)) plus HTTP fetches
for each source, entirely sequentially in this MVP. Lowering
`MAX_SUB_QUERIES` and `MAX_SOURCES_TO_READ` in `.env` will speed up runs at
the cost of shallower research.
