from collections import Counter
from pathlib import Path

import pytest
from pydantic import ValidationError

from filings_rag.parse import Section
from filings_rag.questions import Passage, Place, Question, find_missing_passages, load_questions

QUESTIONS = Path(__file__).parent.parent / "eval" / "questions.yaml"


def make_question(text, section="7"):
    return Question(
        id="q1",
        kind="number",
        question="?",
        answer="22%",
        passages=[Passage(filing="A", section=section, text=text)],
    )


def test_finds_passages_despite_stray_spaces_and_line_breaks():
    section = Section(
        ticker="T",
        accession="A",
        period_end="",
        item="7",
        title="",
        text="sales were\xa0 22 %\nof total",
    )
    assert find_missing_passages([make_question("sales were 22 % of total")], [section]) == []


def test_reports_wrong_text_and_wrong_section():
    section = Section(ticker="T", accession="A", period_end="", item="7", title="", text="22%")
    assert len(find_missing_passages([make_question("23%")], [section])) == 1
    assert len(find_missing_passages([make_question("22%", section="8")], [section])) == 1


def test_an_answer_must_come_with_a_passage():
    with pytest.raises(ValidationError):
        Question(id="q1", kind="number", question="?", answer="1")
    with pytest.raises(ValidationError):
        Question(id="q1", kind="no_answer", question="?", answer="1")


def test_question_file_is_valid():
    questions = load_questions(QUESTIONS)
    assert Counter(q.kind for q in questions).keys() == {
        "number",
        "change",
        "explanation",
        "comparison",
        "no_answer",
    }


def test_duplicate_ids_are_rejected(tmp_path):
    entry = "  - {id: q1, kind: no_answer, question: 'x', answer: null}\n"
    path = tmp_path / "q.yaml"
    path.write_text("questions:\n" + entry * 2)
    with pytest.raises(ValueError, match="Duplicate"):
        load_questions(path)


def test_reports_a_wrong_equal_place():
    section = Section(ticker="T", accession="A", period_end="", item="7", title="", text="22%")
    question = make_question("22%")
    question.passages[0].also = [Place(section="7", text="23%")]
    assert len(find_missing_passages([question], [section])) == 1
