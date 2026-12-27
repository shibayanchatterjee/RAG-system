"""Split each annual report into its standard sections (Item 1, Item 1A, ...)."""

import re
from pathlib import Path

from pydantic import BaseModel

from filings_rag.download import FilingMeta, write_atomic

# Item titles are fixed by the SEC's Form 10-K, so every filing uses the same names.
ITEM_TITLES = {
    "1": "Business",
    "1A": "Risk Factors",
    "1B": "Unresolved Staff Comments",
    "1C": "Cybersecurity",
    "2": "Properties",
    "3": "Legal Proceedings",
    "4": "Mine Safety Disclosures",
    "5": "Market for Common Equity",
    "6": "Reserved",
    "7": "Management's Discussion and Analysis",
    "7A": "Market Risk Disclosures",
    "8": "Financial Statements",
    "9": "Changes in and Disagreements with Accountants",
    "9A": "Controls and Procedures",
    "9B": "Other Information",
    "9C": "Disclosure Regarding Foreign Jurisdictions",
    "10": "Directors, Executive Officers and Corporate Governance",
    "11": "Executive Compensation",
    "12": "Security Ownership",
    "13": "Certain Relationships and Related Transactions",
    "14": "Principal Accountant Fees and Services",
    "15": "Exhibits and Financial Statement Schedules",
    "16": "Form 10-K Summary",
}

# Most answers come from these sections. A short one usually means that parsing
# failed, or that the text lives elsewhere and the item only points to it.
MIN_CHARS = {"1": 5_000, "1A": 10_000, "7": 10_000, "8": 20_000}


class Section(BaseModel):
    ticker: str
    accession: str
    period_end: str
    item: str
    title: str
    text: str


def item_order(item: str) -> tuple[int, str]:
    number, letter = re.fullmatch(r"(\d+)([A-Z]?)", item).groups()
    return int(number), letter


def parse_sections(html: str, meta: FilingMeta) -> list[Section]:
    """Return the filing's items in order, with tables kept as Markdown."""
    from edgar.documents import ParserConfig, parse_html

    document = parse_html(html, ParserConfig(form=meta.form))
    texts: dict[str, str] = {}
    for section in document.sections.values():
        item = (section.item or "").upper()
        if item not in ITEM_TITLES:
            continue
        text = section.markdown().strip()
        # If an item is detected twice, keep the longer text.
        if len(text) > len(texts.get(item, "")):
            texts[item] = text
    return [
        Section(
            ticker=meta.ticker,
            accession=meta.accession,
            period_end=meta.period_end.isoformat(),
            item=item,
            title=ITEM_TITLES[item],
            text=texts[item],
        )
        for item in sorted(texts, key=item_order)
    ]


def find_problems(sections: list[Section]) -> list[str]:
    """Describe key sections that are missing or suspiciously short."""
    lengths = {s.item: len(s.text) for s in sections}
    problems = []
    for item, minimum in MIN_CHARS.items():
        if item not in lengths:
            problems.append(f"Item {item} is missing")
        elif lengths[item] < minimum:
            problems.append(f"Item {item} has only {lengths[item]:,} characters")
    return problems


def sections_path(sections_dir: Path, meta: FilingMeta) -> Path:
    return sections_dir / meta.ticker / f"{meta.accession}.jsonl"


def save_sections(sections_dir: Path, meta: FilingMeta, sections: list[Section]) -> None:
    lines = "".join(s.model_dump_json() + "\n" for s in sections)
    write_atomic(sections_path(sections_dir, meta), lines)


def load_sections(sections_dir: Path, meta: FilingMeta) -> list[Section]:
    text = sections_path(sections_dir, meta).read_text(encoding="utf-8")
    # Split on "\n" only: filing text can hold other characters that splitlines() breaks on.
    return [Section.model_validate_json(line) for line in text.split("\n") if line]
