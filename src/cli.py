"""
Command-line interface for the AI Research Agent.

Usage:
    python -m src.cli research "impact of tariffs on semiconductor supply chains"
    python -m src.cli research "topic" --output report.json --max-sub-queries 3
"""

from __future__ import annotations

import json
from pathlib import Path

import typer
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel

from src.agent.graph import run_research
from src.config.logging_config import configure_logging
from src.config.settings import get_settings

app = typer.Typer(add_completion=False, help="AI Research Agent CLI")
console = Console()


@app.command()
def research(
    topic: str = typer.Argument(..., help="The research topic/question"),
    output: Path | None = typer.Option(
        None, "--output", "-o", help="Write the full report as JSON to this file"
    ),
    max_sub_queries: int | None = typer.Option(
        None, "--max-sub-queries", help="Override max sub-queries for this run"
    ),
) -> None:
    """Run the full search -> read -> analyze -> compare -> report pipeline."""
    settings = get_settings()
    configure_logging(settings.log_level, settings.log_format)

    if max_sub_queries:
        settings.max_sub_queries = max_sub_queries  # type: ignore[misc]

    console.print(Panel(f"[bold]Researching:[/bold] {topic}", style="cyan"))

    try:
        final_state = run_research(topic, settings)
    except Exception as exc:  # noqa: BLE001
        console.print(f"[bold red]Fatal error:[/bold red] {exc}")
        raise typer.Exit(code=1) from exc

    report = final_state.get("report")
    errors = final_state.get("errors", [])

    if report is None:
        console.print("[bold red]No report was generated.[/bold red]")
        raise typer.Exit(code=1)

    console.print(Markdown(f"## Executive Summary\n\n{report.executive_summary}"))

    console.print("\n[bold]Key Findings:[/bold]")
    for f in report.key_findings:
        console.print(f"  • ({f.confidence:.1f}) {f.claim}  [dim]— {f.source_url}[/dim]")

    console.print("\n[bold]Comparison:[/bold]")
    for c in report.comparison:
        console.print(f"  • [{c.agreement_level}] {c.dimension}: {c.summary}")

    console.print(f"\n[bold]Sources ({len(report.sources)}):[/bold]")
    for s in report.sources:
        console.print(f"  - {s}")

    if errors:
        console.print(f"\n[yellow]Completed with {len(errors)} non-fatal error(s):[/yellow]")
        for e in errors:
            console.print(f"  ! {e}")

    if output:
        output.write_text(
            json.dumps(json.loads(report.model_dump_json()), indent=2), encoding="utf-8"
        )
        console.print(f"\n[green]Full report written to {output}[/green]")


if __name__ == "__main__":
    app()
