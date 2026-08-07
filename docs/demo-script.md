# Demo Video Script

Target length: 2–3 minutes (Technical Project tier).

## 0:00–0:20 — Problem
"Researching a topic thoroughly means running several searches, opening a
dozen tabs, and manually cross-checking what each source says — and it's
easy to lose track of which claim came from where."

## 0:20–0:40 — Architecture
Show the Mermaid architecture diagram from the README. "This is a LangGraph
agent with five stages: it plans search queries, searches the web, reads
and cleans the pages, extracts sourced claims with Claude, compares them
across sources, and writes a structured report — every claim tagged with
its source."

## 0:40–2:00 — Live demo
```bash
python -m src.cli research "current state of AI coding agents" -o report.json
```
- Show the terminal output: executive summary, key findings with source
  URLs and confidence scores, comparison dimensions with agreement labels.
- Open `report.json` briefly to show the structured schema.
- (Optional) Show `pytest` passing to demonstrate the project is tested.

## 2:00–2:30 — Technology
"Built with LangGraph for orchestration, Claude for the reasoning steps,
Tavily for search, and packaged with Docker and GitHub Actions CI — all
configuration is environment-variable driven, no secrets in code."

## 2:30–3:00 — Business value
"The goal isn't to replace human judgment — it's to produce a fast,
auditable first-pass research brief so a human reviewer starts from sourced
findings instead of a blank page."
