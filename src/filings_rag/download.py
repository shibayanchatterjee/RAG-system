"""Download annual reports from SEC EDGAR.

Each filing becomes two files in data/raw/<ticker>/: the original HTML, and a
JSON file saying where it came from. The HTML is kept unchanged so that parsing
can be rerun, and test-set labels checked, without downloading again.
"""

import os
from collections.abc import Iterable, Iterator
from datetime import date
from pathlib import Path

from pydantic import BaseModel

from filings_rag.config import Corpus, Settings


class FilingMeta(BaseModel):
    ticker: str
    company: str
    industry: str
    form: str
    accession: str
    filed: date
    period_end: date
    url: str


def write_atomic(path: Path, text: str) -> None:
    """Write through a temporary file, so an interrupted run leaves no partial file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8", newline="")  # no newline conversion on Windows
    tmp.replace(path)


def html_path(raw_dir: Path, meta: FilingMeta) -> Path:
    return raw_dir / meta.ticker / f"{meta.accession}.html"


def save_filing(raw_dir: Path, meta: FilingMeta, html: str) -> None:
    """Save the HTML first: a metadata file on disk means the filing is complete."""
    path = html_path(raw_dir, meta)
    write_atomic(path, html)
    write_atomic(path.with_suffix(".json"), meta.model_dump_json(indent=2))


def load_filings(raw_dir: Path) -> list[FilingMeta]:
    metas = [
        FilingMeta.model_validate_json(p.read_text(encoding="utf-8"))
        for p in raw_dir.glob("*/*.json")
    ]
    return sorted(metas, key=lambda m: (m.ticker, m.period_end))


def latest_annual_reports(ticker: str, count: int) -> Iterable:
    """Newest `count` original 10-K filings. Amendments (10-K/A) are often partial, so skip them."""
    from edgar import Company

    return Company(ticker).get_filings(form="10-K", amendments=False).latest(count)


def download(settings: Settings, corpus: Corpus, find=latest_annual_reports) -> Iterator[str]:
    """Download every filing not already on disk, yielding one status line for each."""
    # EdgarTools reads the identity from the environment and limits the request rate itself.
    os.environ["EDGAR_IDENTITY"] = settings.edgar_identity

    for company in corpus.companies:
        found = 0
        for filing in find(company.ticker, corpus.filings_per_company):
            found += 1
            meta = FilingMeta(
                ticker=company.ticker,
                company=filing.company,
                industry=company.industry,
                form=filing.form,
                accession=filing.accession_no,
                filed=filing.filing_date,
                period_end=filing.period_of_report,
                url=filing.document.url,
            )
            label = f"{meta.ticker} year ending {meta.period_end}"
            if html_path(settings.raw_dir, meta).with_suffix(".json").exists():
                yield f"{label}: already downloaded"
                continue
            html = filing.html()
            if not html:
                raise RuntimeError(f"{label}: the filing has no HTML document ({meta.url})")
            save_filing(settings.raw_dir, meta, html)
            yield f"{label}: downloaded"
        if found < corpus.filings_per_company:
            yield f"{company.ticker}: WARNING, found only {found} annual reports"
