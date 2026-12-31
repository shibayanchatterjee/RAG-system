"""Cut report sections into overlapping chunks."""

from pydantic import BaseModel

from filings_rag.parse import Section


class Chunk(BaseModel):
    ticker: str
    filing: str       # section.accession
    period_end: str
    section: str      # section.item
    position: int     # 0, 1, 2... within the section
    text: str


def chunk_section(section: Section, size: int = 2000, overlap: int = 200) -> list[Chunk]:
    if not 0 <= overlap < size:
        raise ValueError("overlap must be at least 0 and smaller than size")

    chunks: list[Chunk] = []
    start = 0
    while True:
        end = start + size
        chunks.append(
            Chunk(
                ticker=section.ticker,
                filing=section.accession,
                period_end=section.period_end,
                section=section.item,
                position=len(chunks),
                text=section.text[start:end],
            )
        )
        if end >= len(section.text):
            return chunks
        start += size - overlap