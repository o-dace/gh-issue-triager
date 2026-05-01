"""Command-line interface for issue-triager."""

from __future__ import annotations

import sys
from pathlib import Path

import click
from rich.console import Console

from issue_triager.github import GitHubClient
from issue_triager.llm import MockLLM, OllamaLLM
from issue_triager.report import render
from issue_triager.triager import triage_issues

console = Console()


def _parse_repo(repo: str) -> tuple[str, str]:
    if "/" not in repo:
        raise click.BadParameter("repo must be of the form owner/name")
    owner, name = repo.split("/", 1)
    return owner, name


@click.command()
@click.argument("repo")
@click.option("--limit", default=20, type=int, help="Max number of issues to triage.")
@click.option(
    "--model",
    default="ollama:llama3.1",
    help="LLM spec. Use 'mock' for an offline deterministic backend.",
)
@click.option("--out", "out_path", default=None, help="Where to write the markdown report.")
def main(repo: str, limit: int, model: str, out_path: str | None) -> None:
    """Triage open issues for REPO (owner/name)."""
    owner, name = _parse_repo(repo)

    if model == "mock":
        llm = MockLLM()
    elif model.startswith("ollama:"):
        llm = OllamaLLM(model.split(":", 1)[1])
    else:
        console.print(f"[red]Unknown model: {model}[/red]")
        sys.exit(2)

    console.print(f"[bold]Fetching[/bold] open issues for {owner}/{name} (limit={limit})")
    client = GitHubClient()
    issues = client.list_open_issues(owner, name, limit=limit)
    console.print(f"  Got {len(issues)} issue(s)")

    if not issues:
        console.print("[yellow]No open issues found.[/yellow]")
        return

    console.print(f"[bold]Triaging with[/bold] {llm.name}...")
    triages = triage_issues(llm, issues)
    md = render(repo, triages)

    if out_path:
        Path(out_path).write_text(md)
        console.print(f"[green]Wrote[/green] {out_path}")
    else:
        click.echo(md)


if __name__ == "__main__":
    main()
