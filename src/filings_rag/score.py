"""Measure how often search finds the evidence for the test questions."""

from collections.abc import Callable
from statistics import mean

from pydantic import BaseModel

from filings_rag.questions import Question, squeeze
from filings_rag.search import Hit


class SearchScore(BaseModel):
    """Share of a question's passages found in its results, from 0 to 1."""

    id: str
    kind: str
    filing: float
    section: float
    passage: float


def score_question(question: Question, hits: list[Hit]) -> SearchScore:
    filings = {h.filing for h in hits}
    sections = {(h.filing, h.section) for h in hits}

    def text_found(p) -> bool:
        return any(h.filing == p.filing and squeeze(p.text) in squeeze(h.text) for h in hits)

    return SearchScore(
        id=question.id,
        kind=question.kind,
        filing=mean(p.filing in filings for p in question.passages),
        section=mean((p.filing, p.section) in sections for p in question.passages),
        passage=mean(text_found(p) for p in question.passages),
    )


def score_search(
    questions: list[Question], search: Callable[[str], list[Hit]]
) -> list[SearchScore]:
    """Score every question that has passages. Those with no answer have nothing to find."""
    return [score_question(q, search(q.question)) for q in questions if q.passages]


def format_table(scores: list[SearchScore]) -> str:
    def row(name: str, group: list[SearchScore]) -> str:
        cells = [mean(getattr(s, m) for s in group) for m in ("filing", "section", "passage")]
        return f"{name:<12} {len(group):>9}" + "".join(f"{c:>10.0%}" for c in cells)

    lines = [f"{'kind':<12} {'questions':>9}{'filing':>10}{'section':>10}{'passage':>10}"]
    for kind in dict.fromkeys(s.kind for s in scores):
        lines.append(row(kind, [s for s in scores if s.kind == kind]))
    lines.append(row("all", scores))
    return "\n".join(lines)
