"""Find the chunks closest in meaning to a question."""

from datetime import date

import psycopg
from psycopg.rows import class_row
from pydantic import BaseModel

from filings_rag.config import Settings
from filings_rag.index import embed

SEARCH = """
SELECT ticker, filing, period_end, section, position, text,
       1 - (embedding <=> %(vector)s::vector) AS score
FROM chunks
ORDER BY embedding <=> %(vector)s::vector
LIMIT %(k)s
"""


class Hit(BaseModel):
    ticker: str
    filing: str
    period_end: date
    section: str
    position: int
    text: str
    score: float


def search(question: str, settings: Settings, k: int = 5) -> list[Hit]:
    [vector] = embed([f"search_query: {question}"], settings.embed_model)
    with psycopg.connect(settings.database_url, row_factory=class_row(Hit)) as conn:
        return conn.execute(SEARCH, {"vector": str(vector), "k": k}).fetchall()
