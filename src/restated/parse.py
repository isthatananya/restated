"""PDF -> pages. Page numbers stored 1-indexed (`page`); FinanceBench `evidence_page_num`
indexing is verified in scripts/10_parse.py and recorded in STATUS.md.

Statement detection: a statement title in the top of the page plus a dense block of
numbers. Matching ignores whitespace because PDF text has artifacts like "Cash Flow s".
"""

from __future__ import annotations

import re

import pymupdf

# Titles of the primary financial statements (whitespace-free, lowercase).
STATEMENT_TITLES = [
    "statementsofoperations", "statementofoperations",
    "statementsofincome", "statementofincome",
    "statementsofearnings", "statementofearnings",
    "incomestatements", "incomestatement",
    "statementsofcomprehensive", "statementofcomprehensive",
    "balancesheets", "balancesheet",
    "statementsoffinancialposition", "statementoffinancialposition",
    "statementsofcashflows", "statementofcashflows", "statementsofcashflow", "statementofcashflow",
    "statementsofshareholders", "statementsofstockholders", "statementsofequity",
    "statementofshareholders", "statementofstockholders", "statementofequity",
    "statementsofchangesinequity",
]
_NUM = re.compile(r"\(?\$?\d{1,3}(?:,\d{3})+(?:\.\d+)?\)?|\(?\$?\d+\.\d+\)?")
_WS = re.compile(r"\s+")


def squash(text: str) -> str:
    return _WS.sub("", text.lower())


def statement_kind(text: str) -> str | None:
    """Return the matched statement title if this looks like a statement page, else None."""
    head = squash(text[:900])
    hit = next((t for t in STATEMENT_TITLES if t in head), None)
    if not hit:
        return None
    # Table of contents / notes pages mention titles but carry few numbers.
    nums = len(_NUM.findall(text))
    if nums < 25:
        return None
    if "tableofcontents" in head and "index" in head:
        return None
    return hit


def parse_pdf(path: str, doc_name: str) -> list[dict]:
    out = []
    with pymupdf.open(path) as doc:
        for i, page in enumerate(doc):
            text = page.get_text("text") or ""
            kind = statement_kind(text)
            out.append({
                "doc_name": doc_name,
                "page": i + 1,  # 1-indexed
                "text": text,
                "is_statement": kind is not None,
                "statement_kind": kind,
            })
    return out
