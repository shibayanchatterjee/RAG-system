import pytest
from typer.testing import CliRunner

from filings_rag.cli import app
from filings_rag.download import save_filing


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("EDGAR_IDENTITY", raising=False)
    monkeypatch.delenv("DATA_DIR", raising=False)


def test_download_refuses_to_run_without_an_identity():
    result = CliRunner().invoke(app, ["download"])
    assert result.exit_code == 1
    assert "EDGAR_IDENTITY" in result.output


def test_parse_reports_bad_filings_and_fails(tmp_path, meta):
    save_filing(tmp_path / "data" / "raw", meta, "<html><body><p>Nothing here</p></body></html>")
    result = CliRunner().invoke(app, ["parse"])
    assert result.exit_code == 1
    assert "Item 1A is missing" in result.output
    assert "0 of 1 filings parsed cleanly" in result.output
