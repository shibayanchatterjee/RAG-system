from datetime import date

import pytest

from filings_rag.download import FilingMeta


@pytest.fixture
def meta() -> FilingMeta:
    return FilingMeta(
        ticker="TEST",
        company="Test Corp",
        industry="testing",
        form="10-K",
        accession="0000000000-25-000001",
        filed=date(2025, 2, 1),
        period_end=date(2024, 12, 31),
        url="https://example.com/test.htm",
    )
