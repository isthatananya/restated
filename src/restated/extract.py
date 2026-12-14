"""Statement pages -> numeric facts (LLM, strict JSON, compact rows to keep output tokens low)."""

from __future__ import annotations

import re
from datetime import date

from .llm import LLMClient, parse_json

METRICS = [
    # income statement
    "Revenue", "CostOfRevenue", "GrossProfit", "SGA", "ResearchAndDevelopment", "OperatingExpenses",
    "OperatingIncome", "InterestExpense", "IncomeBeforeTax", "IncomeTaxExpense", "NetIncome",
    "NetIncomeAttributableToParent", "EPS_Basic", "EPS_Diluted", "SharesBasic", "SharesDiluted",
    "DividendsPerShare",
    # balance sheet
    "CashAndEquivalents", "ShortTermInvestments", "AccountsReceivable", "InventoryNet", "TotalCurrentAssets",
    "PPENet", "Goodwill", "IntangibleAssetsNet", "TotalAssets", "AccountsPayable", "ShortTermDebt",
    "TotalCurrentLiabilities", "LongTermDebt", "TotalLiabilities", "RetainedEarnings", "TotalEquity",
    "TotalLiabilitiesAndEquity",
    # cash flow
    "DepreciationAndAmortization", "StockBasedCompensation", "OperatingCashFlow", "CapEx",
    "InvestingCashFlow", "FinancingCashFlow", "DividendsPaid", "ShareRepurchases",
]
METRIC_SET = set(METRICS)

SYSTEM = f"""You extract numbers from one page of an SEC filing (a primary financial statement).
Return JSON: {{"scale": "<units|thousands|millions|billions, from the page header such as '(in millions)'>",
"rows": [[metric, raw_label, period_end, period_type, value], ...]}}
- One row per line item per period column on the page. Skip subtotal rows only if they repeat a row exactly.
- metric: one of {", ".join(METRICS)}; or "OTHER" if none fits. Map by meaning (e.g. "Net sales" -> Revenue,
  "Purchases of property, plant and equipment" -> CapEx, "Net earnings attributable to X" -> NetIncomeAttributableToParent,
  "Net income" incl. noncontrolling -> NetIncome, "Total shareholders' equity" -> TotalEquity, current portion of long-term debt and commercial paper -> ShortTermDebt).
- raw_label: the line item text as printed (short).
- period_end: YYYY-MM-DD end of the column's period (or the balance sheet date). Use the fiscal year end stated on the page.
- period_type: "FY" (12 months), "Q" (3 months), "YTD" (6 or 9 months), or "I" (balance sheet point in time).
- value: number exactly as printed in the page's scale; parentheses mean negative. Per-share values as printed.
Only rows with a numeric value. No prose."""


def extract_page(llm: LLMClient, company: str, doc_name: str, page: int, text: str) -> tuple[list[dict], dict]:
    user = f"Company: {company}\nDocument: {doc_name}\nPage {page} text:\n{text[:12000]}"
    raw = llm.chat([{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}],
                   max_tokens=6000, tag="extract", json_mode=True)
    obj = parse_json(raw) or {}
    scale = str(obj.get("scale", "units")).lower()
    mult = {"thousands": 1e3, "millions": 1e6, "billions": 1e9}.get(scale, 1.0)
    rows, stats = [], {"raw_rows": 0, "dropped": 0}
    for r in obj.get("rows") or []:
        stats["raw_rows"] += 1
        try:
            metric, label, pend, ptype, value = r[:5]
            value = float(str(value).replace(",", "").replace("$", "").replace("(", "-").replace(")", ""))
            date.fromisoformat(str(pend))
        except (ValueError, TypeError, IndexError):
            stats["dropped"] += 1
            continue
        metric = metric if metric in METRIC_SET else "OTHER"
        ptype = ptype if ptype in {"FY", "Q", "YTD", "I"} else "FY"
        per_share = metric in {"EPS_Basic", "EPS_Diluted", "DividendsPerShare"} or re.search(r"per (common )?share", str(label), re.I)
        is_shares = metric in {"SharesBasic", "SharesDiluted"}
        unit = "USD_per_share" if per_share else ("shares" if is_shares else "USD")
        scaled = value if per_share else value * mult
        rows.append({
            "company": company, "metric": metric, "metric_raw_label": str(label)[:120],
            "fiscal_period_end": str(pend), "period_type": ptype, "value": value, "scale": scale,
            "unit": unit, "scale_applied_value": scaled, "doc_name": doc_name, "page": page,
        })
    return rows, stats
