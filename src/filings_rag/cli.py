"""Command line: `filings download`, then `filings parse`."""

import typer

from filings_rag.config import Settings, load_corpus
from filings_rag.download import download as run_download
from filings_rag.download import html_path, load_filings
from filings_rag.parse import ITEM_TITLES, find_moved, find_problems, parse_sections, save_sections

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
