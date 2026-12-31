# RAG-system

Answers plain-English questions about US company filings, cites the filing and section behind each answer, and says so when the filings don't contain one.

**Status:** early. This version downloads annual reports and splits them into sections. Search, answers and accuracy results come next.

## The filings

The last three annual reports (10-K) from 10 companies in 9 industries, 30 filings in all: Apple, Microsoft, Nvidia, Tesla, Costco, Coca-Cola, Johnson & Johnson, ExxonMobil, Caterpillar and Visa. To change the list, edit [companies.yaml](src/filings_rag/companies.yaml).

They come from [SEC EDGAR](https://www.sec.gov/search-filings/edgar-application-programming-interfaces), which is free and needs no key.

## Setup

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dev]"
copy .env.example .env   # then add your name and email, which the SEC asks for
.\.venv\Scripts\activate
```

## Usage

```powershell
filings download   # save the original reports to data/raw/ (skips any already there)
filings parse      # split them into sections in data/sections/ and flag any that look wrong
```

`filings parse` checks the four sections that hold most answers: Business (Item 1), Risk Factors (1A), Management's Discussion (7) and Financial Statements (8). It lists any that are missing or very short, and exits with an error if it finds one.

Some companies leave Item 7 or 8 as a one-line pointer. Nvidia puts its financial statements in Item 15, and ExxonMobil's 2023 report puts both items in a Financial Section after Item 16. `filings parse` says where the content is in those cases, and the text stays under the section where it appears in the report.

## Test questions

[eval/questions.yaml](eval/questions.yaml) holds questions with known answers and the passages that prove them. They measure how well search and answers work.

```powershell
filings questions   # list the ones still to check by hand, with links to the reports
```

It also confirms that every passage appears word for word in the section it names. A person still has to confirm that each answer is right: open the report, compare, then set `checked: true`.

Reports often say the same thing in several places. `also` lists the other places that prove the answer equally well, and finding any one of them counts.

## Search

Needs Docker and [Ollama](https://ollama.com) running, with the `nomic-embed-text` model pulled.

```powershell
docker compose up -d             # start Postgres with pgvector
filings index                    # embed the reports and store them, safe to rerun
filings search "your question"   # print the closest chunks
filings score                    # measure search on the test questions
```

Scores so far are in [eval/results.md](eval/results.md).

## Tests

```powershell
pytest
```

The tests run offline, on small made-up reports.
