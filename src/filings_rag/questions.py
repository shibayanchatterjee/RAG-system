"""The test set: questions with known answers and the passages that prove them."""

import re
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, model_validator

from filings_rag.parse import Section


class Place(BaseModel):
    section: str
    text: str


class Passage(BaseModel):
    """One piece of evidence. Reports repeat themselves, so `also` lists equally good places."""

    filing: str
    section: str
    text: str
    also: list[Place] = []

    @property
    def places(self) -> list[Place]:
        return [Place(section=self.section, text=self.text), *self.also]


class Question(BaseModel):
    id: str
    kind: Literal["number", "change", "explanation", "comparison", "no_answer"]
    question: str
    answer: str | None
    passages: list[Passage] = []
    note: str = ""
    checked: bool = False

    @model_validator(mode="after")
    def answer_needs_passages(self):
        answerable = self.kind != "no_answer"
        if answerable != bool(self.answer) or answerable != bool(self.passages):
            raise ValueError(f"{self.id}: only no_answer questions may lack an answer and passages")
        return self


def load_questions(path: Path) -> list[Question]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    questions = [Question.model_validate(q) for q in data["questions"]]
    ids = [q.id for q in questions]
    if duplicates := {i for i in ids if ids.count(i) > 1}:
        raise ValueError(f"Duplicate question ids: {sorted(duplicates)}")
    return questions


def squeeze(text: str) -> str:
    """Reports contain stray double and non-breaking spaces, so compare with single ones."""
    return re.sub(r"\s+", " ", text)


def find_missing_passages(questions: list[Question], sections: list[Section]) -> list[str]:
    """Describe every passage that is not, word for word, in the section it names."""
    texts = {(s.accession, s.item): squeeze(s.text) for s in sections}
    return [
        f"{q.id}: not found in {p.filing} section {place.section}: {place.text!r}"
        for q in questions
        for p in q.passages
        for place in p.places
        if squeeze(place.text) not in texts.get((p.filing, place.section), "")
    ]
