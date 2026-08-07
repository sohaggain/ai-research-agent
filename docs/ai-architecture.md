# AI Architecture

## Model

Default: Anthropic Claude, model `claude-sonnet-4-6`
(`ANTHROPIC_MODEL` env var, see `.env.example`). Chosen for strong
instruction-following on structured-JSON tasks and long-context handling
of fetched web page content.

An `LLM_PROVIDER=openai` switch exists in configuration for future
flexibility, but the OpenAI branch is intentionally left as a documented
`NotImplementedError` in `src/agent/llm/client.py` rather than a fake or
partially-working implementation.

## Prompt strategy

Every LLM call in the pipeline uses:

1. A shared **system prompt** (`prompts/system_prompt.txt`) establishing the
   agent's persona and hard rules (ground every claim in supplied source
   text, flag insufficient information, respond in JSON only).
2. A **stage-specific user prompt** (`prompts/planning_prompt.txt`,
   `analysis_prompt.txt`, `comparison_prompt.txt`, `report_prompt.txt`)
   with a `{placeholder}`-based template filled in by the calling node.

Prompts are plain text files, not inline Python strings, so they can be
reviewed, diffed, and iterated on independently of code changes — a
lightweight version of prompt-as-config.

| Stage | Prompt file | Purpose | Output schema |
|---|---|---|---|
| Planning | `planning_prompt.txt` | Break topic into sub-queries | `{"sub_queries": [...]}` |
| Analysis | `analysis_prompt.txt` | Extract sourced claims from one document | `{"findings": [{"claim","confidence"}]}` |
| Comparison | `comparison_prompt.txt` | Synthesize cross-source dimensions | `{"comparison": [{"dimension","summary","supporting_sources","agreement_level"}]}` |
| Report | `report_prompt.txt` | Write executive summary + limitations | `{"executive_summary","limitations"}` |

## Structured output

Rather than parsing free-form prose with regex, every call goes through
`LLMClient.complete_json()`:

- The system prompt instructs "respond ONLY with JSON... no prose, no
  Markdown fences".
- `complete_json()` still defensively strips a leading/trailing triple
  backtick fence (including an optional `json` language tag) before
  parsing, since models occasionally add one despite instructions.
- On a `json.JSONDecodeError`, it raises a typed `LLMError` — callers
  (nodes) catch this, log it, and continue the run with an empty/partial
  result rather than crashing, per the fail-soft design described in
  [architecture.md](architecture.md).

## Context strategy

Each analysis call receives exactly one document's cleaned text (truncated
to `MAX_CHARS_PER_SOURCE`), not the full corpus of every fetched page. This
keeps individual calls small, cheap, and easy to ground ("does this claim
appear in *this* text"), at the cost of the model not seeing all sources
simultaneously during extraction — cross-source reasoning happens later,
explicitly, in the compare stage, which *does* receive all findings
together.

## Tool calling

The current implementation does not use the LLM's native tool-calling API
(e.g., Claude's `tools` parameter) — the pipeline's tool usage (search,
read) is orchestrated deterministically by the graph, not chosen by the
model at runtime. This matches the linear-pipeline design in
[architecture.md](architecture.md). Native tool calling would be the
natural mechanism if this were rearchitected as a ReAct-style loop (see
[Future Improvements](../README.md#future-improvements)).

## Memory

None. Every `run_research()` call is fully stateless; there is no
conversation history or cross-run memory. This is appropriate for a
single-shot report-generation tool and avoids the complexity/cost of a
memory store for an MVP.

## Guardrails

- System prompt explicitly forbids inventing facts not present in supplied
  source text.
- System prompt requires the model to flag missing/insufficient information
  rather than fill gaps.
- Analysis prompt asks for a confidence score per claim with explicit
  criteria, so downstream consumers can filter low-confidence claims.
- Comparison prompt requires an explicit `agreement_level` label
  (`consistent`/`mixed`/`conflicting`) instead of the model silently
  resolving disagreements between sources.

## Evaluation

Not yet implemented as an automated pipeline. Current testing (see
[testing.md](testing.md)) validates *plumbing* correctness (JSON parsing,
state wiring, error handling) with mocked LLM responses, not the
*quality* of real model outputs against a labeled benchmark. This is
called out explicitly in the README's Limitations section — a natural next
step is a small held-out set of topics with human-graded findings for
extraction-quality regression testing.
