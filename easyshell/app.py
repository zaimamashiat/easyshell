from __future__ import annotations
import argparse
from pathlib import Path
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from .catalog import load_catalog
from .config import settings
from .executor import ShellSession
from .planner import plan
from .rag import CommandIndex

console = Console()
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
CACHE = ROOT / ".cache"

def show_candidates(candidates):
    table = Table(title="RAG candidates")
    table.add_column("Command")
    table.add_column("Score")
    table.add_column("Risk")
    table.add_column("Description")
    for c in candidates:
        table.add_row(c.name, f"{c.score:.3f}", c.risk, c.description)
    console.print(table)

def run_once(text: str, index: CommandIndex, session: ShellSession, explain: bool = False):
    candidates = index.search(text, settings.top_k)
    if explain:
        show_candidates(candidates)
    action = plan(text, candidates, settings.chat_model)
    console.print(Panel.fit(
        f"[bold]{action.command}[/bold]\nArguments: {action.arguments}\nConfidence: {action.confidence:.2f}\nReason: {action.reason}",
        title="Plan"
    ))
    if action.clarification:
        console.print(f"[yellow]{action.clarification}[/yellow]")
        return
    candidate = next(c for c in candidates if c.name == action.command)
    requires_confirmation = action.needs_confirmation or candidate.risk in {"medium", "high"}
    if requires_confirmation:
        answer = console.input(f"[yellow]{candidate.risk.upper()} risk. Execute trusted handler? [y/N]: [/yellow]").strip().lower()
        if answer not in {"y", "yes"}:
            console.print("Cancelled.")
            return
    result = session.execute(action, allow_mutations=settings.allow_mutations)
    if result.ok:
        console.print(result.output or "[green]Done.[/green]")
    else:
        console.print(f"[red]Not executed:[/red] {result.error}")

def main():
    parser = argparse.ArgumentParser(description="EasyShell - natural language to trusted Windows CMD actions using local Ollama RAG")
    parser.add_argument("query", nargs="*", help="Run one natural-language request and exit")
    parser.add_argument("--explain", action="store_true", help="Show retrieved RAG candidates")
    args = parser.parse_args()

    records = load_catalog(DATA)
    console.print(f"Loaded {len(records)} commands from the reference catalog.")
    console.print(f"Building/loading embeddings with [bold]{settings.embed_model}[/bold]...")
    index = CommandIndex(records, settings.embed_model, CACHE)
    session = ShellSession()

    if args.query:
        run_once(" ".join(args.query), index, session, args.explain)
        return

    console.print(Panel("Type natural language. Commands: :quit, :pwd, :help", title="EasyShell"))
    while True:
        try:
            text = console.input(f"[bold cyan]EasyShell[/bold cyan] [dim]{session.cwd}[/dim]> ").strip()
        except (EOFError, KeyboardInterrupt):
            console.print()
            break
        if not text:
            continue
        if text in {":quit", ":exit"}:
            break
        if text == ":pwd":
            console.print(session.cwd)
            continue
        if text == ":help":
            console.print("Examples: 'show files here', 'go to Downloads', 'what is my IP address', 'ping google.com', 'show running programs'")
            continue
        try:
            run_once(text, index, session, args.explain)
        except Exception as exc:
            console.print(f"[red]Planner/RAG error:[/red] {exc}")

if __name__ == "__main__":
    main()
