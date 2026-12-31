"""Command line: `filings download`, then `filings parse`."""

from pathlib import Path
from filings_rag.index import index as run_index

import typer

from filings_rag.config import Settings, load_corpus
from filings_rag.download import download as run_download
from filings_rag.download import html_path, load_filings
from filings_rag.parse import (
    ITEM_TITLES,
    find_moved,
    find_problems,
    load_sections,
    parse_sections,
    save_sections,
)
from filings_rag.questions import find_missing_passages, load_questions

app = typer.Typer(help=__doc__, no_args_is_help=True)


@app.command()
def download() -> None:
    """Download the annual reports listed in companies.yaml."""
    settings = Settings()
    if "@" not in settings.edgar_identity:
        typer.echo(
            "Error: set EDGAR_IDENTITY to your name and email, for example in .env. "
            "The SEC asks automated clients to identify themselves.",
            err=True,
        )
        raise typer.Exit(1)
    for line in run_download(settings, load_corpus()):
        typer.echo(line)


@app.command()
def parse() -> None:
    """Split downloaded reports into sections. Exits with 1 if any look wrong."""
    settings = Settings()
    filings = load_filings(settings.raw_dir)
    if not filings:
        typer.echo("Error: nothing to parse. Run `filings download` first.", err=True)
        raise typer.Exit(1)

    flagged = 0
    for meta in filings:
        html = html_path(settings.raw_dir, meta).read_text(encoding="utf-8")
        sections = parse_sections(html, meta)
        save_sections(settings.sections_dir, meta, sections)
        problems = find_problems(sections)
        flagged += bool(problems)
        status = "; ".join(problems) or "ok"
        for item, place in find_moved(sections).items():
            status += f" (Item {item} content is in {place}, {ITEM_TITLES[place]})"
        typer.echo(f"{meta.ticker} {meta.period_end}: {len(sections)} sections, {status}")

    typer.echo(f"\n{len(filings) - flagged} of {len(filings)} filings parsed cleanly")
    if flagged:
        raise typer.Exit(1)


@app.command()
def questions(path: Path = Path("eval/questions.yaml")) -> None:
    """List test questions still to be checked. Exits with 1 if a passage isn't in its report."""
    settings = Settings()
    items = load_questions(path)
    filings = {m.accession: m for m in load_filings(settings.raw_dir)}
    sections = [s for m in filings.values() for s in load_sections(settings.sections_dir, m)]

    for q in items:
        if q.checked:
            continue
        typer.echo(f"\n{q.id} [{q.kind}] {q.question}")
        typer.echo(f"  Answer: {q.answer or 'not in the filings'}")
        for p in q.passages:
            url = filings[p.filing].url if p.filing in filings else "report not downloaded"
            typer.echo(f"  Section {p.section}: {p.text}\n    {url}")
        if q.note:
            typer.echo(f"  Note: {q.note}")

    missing = find_missing_passages(items, sections)
    typer.echo(f"\n{sum(q.checked for q in items)} of {len(items)} questions checked")
    for line in missing:
        typer.echo(f"PROBLEM {line}", err=True)
    if missing:
        raise typer.Exit(1)

@app.command()
def index() -> None:
    """Embed chunks with Ollama and store them in Postgres."""
    settings = Settings()
    for line in run_index(settings):
        typer.echo(line)
