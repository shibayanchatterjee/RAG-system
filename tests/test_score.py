from datetime import date

from filings_rag.questions import Passage, Question
from filings_rag.score import format_table, score_question, score_search
from filings_rag.search import Hit


def hit(filing: str, section: str, text: str) -> Hit:
    return Hit(
        ticker="TEST",
        filing=filing,
        period_end=date(2024, 12, 31),
        section=section,
        position=0,
        text=text,
        score=0.5,
    )


def question(*passages: Passage, kind: str = "number") -> Question:
    return Question(
        id="q1",
        kind=kind,
        question="How much?",
        answer="1" if passages else None,
        passages=list(passages),
    )


RIGHT = Passage(filing="A", section="7", text="Sales were $1.")


def test_right_passage_counts_for_all_three():
    s = score_question(question(RIGHT), [hit("A", "7", "Intro. Sales  were $1. More.")])
    assert (s.filing, s.section, s.passage) == (1, 1, 1)


def test_right_filing_but_wrong_section():
    s = score_question(question(RIGHT), [hit("A", "1", "Other text.")])
    assert (s.filing, s.section, s.passage) == (1, 0, 0)


def test_same_sentence_in_another_filing_does_not_count():
    s = score_question(question(RIGHT), [hit("B", "7", "Sales were $1.")])
    assert (s.filing, s.section, s.passage) == (0, 0, 0)


def test_two_passages_with_one_found_scores_half():
    other = Passage(filing="B", section="7", text="Sales were $2.")
    s = score_question(question(RIGHT, other), [hit("A", "7", "Sales were $1.")])
    assert (s.filing, s.section, s.passage) == (0.5, 0.5, 0.5)


def test_questions_without_an_answer_are_skipped():
    scores = score_search(
        [question(RIGHT), question(kind="no_answer")], lambda q: [hit("A", "7", "Sales were $1.")]
    )
    assert len(scores) == 1
    assert "100%" in format_table(scores)


def test_an_equally_good_place_counts():
    passage = Passage(
        filing="A",
        section="8",
        text="| Sales | 1 |",
        also=[{"section": "7", "text": "Sales were $1."}],
    )
    s = score_question(question(passage), [hit("A", "7", "Sales were $1.")])
    assert (s.filing, s.section, s.passage) == (1, 1, 1)
    s = score_question(question(passage), [hit("B", "7", "Sales were $1.")])
    assert (s.filing, s.section, s.passage) == (0, 0, 0)
