"""Embed chunks with Ollama and store them in Postgres."""

from collections.abc import Iterator

import time

import ollama
import psycopg

from filings_rag.chunk import Chunk, chunk_section
from filings_rag.config import Settings
from filings_rag.download import load_filings
from filings_rag.parse import load_sections

BATCH = 32

INSERT = """
INSERT INTO chunks (ticker, filing, period_end, section, position, text, embedding)
VALUES (%s, %s, %s, %s, %s, %s, %s::vector)
ON CONFLICT (filing, section, position) DO NOTHING
"""


def load_chunks(settings: Settings) -> list[Chunk]:
    return [
        chunk
        for meta in load_filings(settings.raw_dir)
        for section in load_sections(settings.sections_dir, meta)
        for chunk in chunk_section(section)
    ]


def embed(texts: list[str], model: str, attempts: int = 6) -> list[list[float]]:
    # truncate=False: fail loudly if a text is too long, instead of cutting it silently.
    for attempt in range(1, attempts + 1):
        try:
            return ollama.embed(model=model, input=texts, truncate=False).embeddings
        except ollama.ResponseError as error:
            # Windows can run out of network ports for a while. Any other error is a real one.
            if "buffer space" not in str(error) or attempt == attempts:
                raise
            time.sleep(60)


def index(settings: Settings) -> Iterator[str]:
    """Store every chunk that isn't in the database yet. Yields progress lines."""
    with psycopg.connect(settings.database_url) as conn:
        done = set(conn.execute("SELECT filing, section, position FROM chunks").fetchall())
        chunks = load_chunks(settings)
        todo = [c for c in chunks if (c.filing, c.section, c.position) not in done]
        yield f"{len(chunks)} chunks, {len(todo)} still to embed"

        for i in range(0, len(todo), BATCH):
            batch = todo[i : i + BATCH]
            vectors = embed([f"search_document: {c.text}" for c in batch], settings.embed_model)
            rows = [
                (c.ticker, c.filing, c.period_end, c.section, c.position, c.text, str(v))
                for c, v in zip(batch, vectors, strict=True)
            ]
            with conn.cursor() as cur:
                cur.executemany(INSERT, rows)
            conn.commit()  # after each batch, so an interrupted run keeps its progress
            yield f"{i + len(batch)} of {len(todo)}"
