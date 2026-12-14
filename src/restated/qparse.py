"""Question -> {company, needs: [{metric, period_type, fiscal_year, quarter}], mode, needs_calc, kind}.

Uses only the question text plus the corpus company list and metric vocabulary (never doc_name or gold).
"""

from __future__ import annotations

from .extract import METRICS
from .llm import LLMClient, parse_json

SYSTEM = """You parse a finance question into the data it needs. Output JSON:
{"company": <one name from the company list, or null>,
 "needs": [{"metric": <metric from the vocabulary, or the line item name as written if none fits>,
            "period_type": "FY" | "Q" | "YTD" | "I",
            "fiscal_year": <int, the fiscal year label the question uses>,
            "quarter": <1-4 or null>}],
 "mode": "current" | "as_originally_reported",
 "needs_calc": true | false,
 "kind": "numeric" | "narrative"}
- List every (metric, period) a calculation needs: e.g. a ratio of two metrics, an average of two year-end balances
  (use period_type "I" for balance sheet items, include both year ends), or a growth rate (both years).
- Balance sheet items (assets, liabilities, equity, inventory, receivables, payables, debt, cash) are "I".
- mode is "as_originally_reported" only if the question asks what was originally reported or before a restatement.
- kind is "narrative" when the answer is text (reasons, segments, risks, descriptions) not computed from statement numbers.
Vocabulary: """ + ", ".join(METRICS)


def parse_question(llm: LLMClient, question: str, companies: list[str]) -> dict:
    user = f"Company list: {', '.join(companies)}\n\nQuestion: {question}"
    out = parse_json(llm.chat([{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}],
                              max_tokens=500, tag="qparse", json_mode=True)) or {}
    out.setdefault("needs", [])
    out.setdefault("kind", "numeric")
    out.setdefault("mode", "current")
    return out
