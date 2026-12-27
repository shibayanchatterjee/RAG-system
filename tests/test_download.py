from datetime import date
from types import SimpleNamespace

import pytest

from filings_rag.config import Company, Corpus, Settings, load_corpus
from filings_rag.download import download, html_path, load_filings


class FakeFiling:
    company = "Test Corp"
    form = "10-K"
    filing_date = date(2025, 2, 1)
    document = SimpleNamespace(url="https://example.com/test.htm")

    def __init__(self, year: int, html: str | None = "<html>report</html>"):
        self.accession_no = f"0000000000-{year}-000001"
        self.period_of_report = f"{year}-12-31"
        self._html = html
        self.fetches = 0

    def html(self):
        self.fetches += 1
        return self._html


@pytest.fixture
def settings(tmp_path, monkeypatch):
    monkeypatch.setenv("EDGAR_IDENTITY", "Test test@example.com")
    return Settings(data_dir=tmp_path, _env_file=None)


CORPUS = Corpus(filings_per_company=2, companies=[Company(ticker="TEST", industry="testing")])


def test_downloads_and_records_where_each_filing_came_from(settings):
    filings = [FakeFiling(2024), FakeFiling(2023)]

    list(download(settings, CORPUS, find=lambda ticker, count: filings))

    saved = load_filings(settings.raw_dir)
    assert [m.period_end.year for m in saved] == [2023, 2024]
    assert saved[0].url == "https://example.com/test.htm"
    assert html_path(settings.raw_dir, saved[0]).read_text() == "<html>report</html>"


def test_second_run_does_not_download_again(settings):
    filings = [FakeFiling(2024), FakeFiling(2023)]
    for _ in range(2):
        lines = list(download(settings, CORPUS, find=lambda ticker, count: filings))

    assert [f.fetches for f in filings] == [1, 1]
    assert all("already downloaded" in line for line in lines)


def test_interrupted_download_is_retried(settings):
    filing = FakeFiling(2024)
    list(download(settings, CORPUS, find=lambda ticker, count: [filing]))
    # The metadata file is written last, so its absence means the filing is incomplete.
    html_path(settings.raw_dir, load_filings(settings.raw_dir)[0]).with_suffix(".json").unlink()

    list(download(settings, CORPUS, find=lambda ticker, count: [filing]))

    assert filing.fetches == 2


def test_warns_when_a_company_has_too_few_reports(settings):
    lines = list(download(settings, CORPUS, find=lambda ticker, count: [FakeFiling(2024)]))
    assert "found only 1" in lines[-1]


def test_missing_html_stops_the_run(settings):
    with pytest.raises(RuntimeError, match="no HTML"):
        list(download(settings, CORPUS, find=lambda t, c: [FakeFiling(2024, html=None)]))


def test_company_list_matches_the_design():
    corpus = load_corpus()
    assert len({c.ticker for c in corpus.companies}) == 10
    assert len({c.industry for c in corpus.companies}) >= 4
    assert corpus.filings_per_company == 3
