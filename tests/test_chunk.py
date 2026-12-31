import pytest

from filings_rag.chunk import chunk_section
from filings_rag.parse import Section


def make_section(length: int) -> Section:
    text = "".join(chr(97 + i % 26) for i in range(length))
    return Section(
        ticker="TEST",
        accession="0001",
        period_end="2024-12-31",
        item="7",
        title="MD&A",
        text=text,
    )


@pytest.mark.parametrize("length", [1, 1999, 2000, 2001, 3800, 3801, 10_000])
def test_no_text_is_lost(length):
    section = make_section(length)
    chunks = chunk_section(section)
    rebuilt = chunks[0].text + "".join(c.text[200:] for c in chunks[1:])
    assert rebuilt == section.text


@pytest.mark.parametrize("length, expected", [(1, 1), (2000, 1), (2001, 2), (3800, 2), (3801, 3)])
def test_no_extra_chunk_at_the_end(length, expected):
    assert len(chunk_section(make_section(length))) == expected


def test_chunks_say_where_they_came_from():
    chunks = chunk_section(make_section(5000))
    assert [c.position for c in chunks] == [0, 1, 2]
    assert (chunks[0].filing, chunks[0].section) == ("0001", "7")
