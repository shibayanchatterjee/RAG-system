import pytest

from filings_rag.parse import (
    Section,
    find_moved,
    find_problems,
    load_sections,
    parse_sections,
    save_sections,
)

ITEMS = [
    ("1", "Business", "We make widgets."),
    ("1A", "Risk Factors", "Demand for widgets may fall."),
    ("7", "Management's Discussion and Analysis", "Widget sales grew this year."),
    ("8", "Financial Statements and Supplementary Data", "The statements follow."),
    ("10", "Directors, Executive Officers and Corporate Governance", "See the proxy statement."),
]
TABLE = """<table>
<tr><td>Millions of dollars</td><td>2024</td><td>2023</td></tr>
<tr><td>Widget revenue</td><td>1,234</td><td>1,100</td></tr>
<tr><td>Gadget revenue</td><td>567</td><td>(89)</td></tr>
</table>"""


@pytest.fixture
def report() -> str:
    """A small 10-K with a linked table of contents, as real filings have."""
    contents = "".join(
        f'<tr><td><a href="#i{n}">Item {n}.</a></td><td><a href="#i{n}">{t}</a></td></tr>'
        for n, t, _ in ITEMS
    )
    body = "".join(
        f'<div id="i{n}"><b>Item {n}. {t}</b></div>'
        + f"<p>{text}</p>" * 40
        + (TABLE if n == "7" else "")
        for n, t, text in ITEMS
    )
    return f"<html><body><p>FORM 10-K</p><table>{contents}</table>{body}</body></html>"


def test_splits_a_report_into_ordered_sections(report, meta):
    sections = parse_sections(report, meta)

    assert [s.item for s in sections] == ["1", "1A", "7", "8", "10"]
    by_item = {s.item: s.text for s in sections}
    assert "Demand for widgets may fall" in by_item["1A"]
    assert "Widget sales grew" not in by_item["1A"]


def test_table_rows_keep_their_labels_and_values(report, meta):
    text = next(s.text for s in parse_sections(report, meta) if s.item == "7")
    row = next(line for line in text.splitlines() if "Widget revenue" in line)
    assert "1,234" in row and "1,100" in row


def make_section(item, text):
    return Section(
        ticker="TEST", accession="x", period_end="2024-12-31", item=item, title="", text=text
    )


def test_flags_missing_and_short_key_sections():
    problems = find_problems(
        [
            make_section("1", "a" * 6_000),
            make_section("1A", "a" * 50_000),
            make_section("8", "a" * 300),
        ]
    )
    assert problems == ["Item 7 is missing", "Item 8 has only 300 characters"]


def test_accepts_financial_statements_filed_under_item_15():
    """Nvidia does this: Item 8 is one sentence, and the statements are in Item 15."""
    pointer = make_section("8", "Set forth in our Consolidated Financial Statements.")
    statements = make_section("15", "Consolidated Balance Sheets" + "a" * 30_000)
    exhibits_only = make_section("15", "Exhibit index" + "a" * 30_000)

    assert find_moved([pointer, statements]) == {"8": "15"}
    assert "Item 8" not in " ".join(find_problems([pointer, statements]))
    assert find_moved([pointer, exhibits_only]) == {}


def test_splits_off_a_financial_section_that_follows_item_16(report, meta):
    """ExxonMobil does this: Items 7 and 8 point to pages placed after Item 16."""
    extra = (
        '<div id="i16"><b>Item 16. Form 10-K Summary</b></div><p>None.</p>'
        "<p><b>FINANCIAL SECTION</b></p><p>Consolidated balance sheet follows.</p>"
    )
    link = '<tr><td><a href="#i16">Item 16.</a></td><td><a href="#i16">Summary</a></td></tr>'
    html = report.replace("</table>", link + "</table>", 1).replace("</body>", extra + "</body>")

    texts = {s.item: s.text for s in parse_sections(html, meta)}

    assert "balance sheet" in texts["F"]
    assert "FINANCIAL SECTION" not in texts["16"] and "None." in texts["16"]


def test_text_has_no_markdown_escapes(report, meta):
    html = report.replace("We make widgets.", "See our Form 10-K (2024).")
    text = next(s.text for s in parse_sections(html, meta) if s.item == "1")
    assert "Form 10-K (2024)." in text


def test_sections_survive_saving_and_loading(tmp_path, meta):
    # U+2028 is a line break to str.splitlines(), so it would corrupt a naive reader.
    section = Section(
        ticker="TEST",
        accession=meta.accession,
        period_end="2024-12-31",
        item="7",
        title="MD&A",
        text="line one\nline two\u2028still two",
    )
    save_sections(tmp_path, meta, [section])
    assert load_sections(tmp_path, meta) == [section]
