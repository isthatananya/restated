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
- List EVERY (metric, period) the calculation needs, one entry per metric per period. Expand standard formulas:
  * averages of balances (average total assets, average inventory, average payables...) need the balance at the end
    of the year AND at the end of the prior year (two "I" entries);
  * growth / change / CAGR needs every endpoint year;
  * margins and ratios need numerator and denominator (e.g. EBITDA margin: OperatingIncome, DepreciationAndAmortization,
    Revenue; effective tax rate: IncomeTaxExpense, IncomeBeforeTax; free cash flow: OperatingCashFlow, CapEx;
    quick ratio: CashAndEquivalents, ShortTermInvestments, AccountsReceivable, TotalCurrentLiabilities;
    working capital / current ratio: TotalCurrentAssets, TotalCurrentLiabilities; inventory turnover: CostOfRevenue,
    InventoryNet for both year ends; DPO: AccountsPayable both year ends, CostOfRevenue, InventoryNet both year ends;
    ROA: NetIncome, TotalAssets both year ends; dividend payout: DividendsPaid, NetIncome).
- Balance sheet items use period_type "I"; income and cash flow items use "FY" (or "Q"/"YTD" for quarters).
- Balance sheet items (assets, liabilities, equity, inventory, receivables, payables, debt, cash) are "I".
- mode is "as_originally_reported" only if the question asks what was originally reported or before a restatement.
- kind is "narrative" when the answer is text (reasons, segments, risks, descriptions) not computed from statement numbers.
Vocabulary: """ + ", ".join(METRICS)


def parse_question(llm: LLMClient, question: str, companies: list[str]) -> dict:
    user = f"Company list: {', '.join(companies)}\n\nQuestion: {question}"
    out = parse_json(llm.chat([{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}],
                              max_tokens=900, tag="qparse", json_mode=True)) or {}
    out.setdefault("needs", [])
    out.setdefault("kind", "numeric")
    out.setdefault("mode", "current")
    return out
