"""SelfGraph schema for Restated (verified against selfgraph @955879a docs, see scripts/05_selfgraph_probe.py).

Modelling (PRD 7.4, the variant that works):
- CompanyMetric node per (company, metric, period_type), e.g. "3M | Revenue | FY".
- Each reported figure is a Value entity; CompanyMetric -HAS_VALUE-> Value with
  event_time = fiscal period end and from.max_count = 1 under contradiction="supersede".
  * as_of = period end selects that period's figure (a later period's figure takes effect later).
  * a later filing restating the same period has the same event_time and a later write, so it
    supersedes the earlier one; the old version is kept as history.
- known_at cannot be backdated (it reads created_at, the real write time; the probe shows a past
  calendar date returns nothing). So filings are loaded strictly in filing-date order and the write
  clock is captured after each filing: data/known_at_map.json maps doc -> created_at. "As known when
  filing D was published" = known_at=map[D].
"""

from __future__ import annotations

METRIC_SYNONYMS = {
    "Revenue": ["net sales", "total revenue", "revenues", "sales", "top line", "net revenue", "total net sales"],
    "CostOfRevenue": ["cost of sales", "cost of goods sold", "cogs", "cost of revenues"],
    "GrossProfit": ["gross margin", "gross income"],
    "SGA": ["selling, general and administrative", "sg&a", "operating expenses sga"],
    "ResearchAndDevelopment": ["r&d", "research and development"],
    "OperatingIncome": ["operating profit", "income from operations", "ebit", "operating earnings"],
    "InterestExpense": ["interest expense"],
    "IncomeBeforeTax": ["pretax income", "income before income taxes", "earnings before taxes"],
    "IncomeTaxExpense": ["provision for income taxes", "income tax expense", "taxes"],
    "NetIncome": ["net earnings", "profit", "bottom line", "net income"],
    "NetIncomeAttributableToParent": ["net income attributable", "net earnings attributable"],
    "EPS_Basic": ["basic eps", "basic earnings per share"],
    "EPS_Diluted": ["diluted eps", "diluted earnings per share", "eps"],
    "DepreciationAndAmortization": ["d&a", "depreciation", "amortization", "depreciation and amortization"],
    "CashAndEquivalents": ["cash", "cash and cash equivalents"],
    "AccountsReceivable": ["receivables", "accounts receivable", "trade receivables"],
    "InventoryNet": ["inventory", "inventories"],
    "PPENet": ["property, plant and equipment", "pp&e", "fixed assets"],
    "TotalAssets": ["total assets", "assets"],
    "TotalCurrentAssets": ["current assets"],
    "TotalCurrentLiabilities": ["current liabilities"],
    "AccountsPayable": ["payables", "accounts payable", "trade payables"],
    "ShortTermDebt": ["current portion of long-term debt", "short-term borrowings", "commercial paper"],
    "LongTermDebt": ["long-term debt", "long term debt"],
    "TotalLiabilities": ["total liabilities", "liabilities"],
    "TotalEquity": ["shareholders' equity", "stockholders' equity", "total equity", "book value"],
    "OperatingCashFlow": ["cash from operations", "cash flow from operating activities", "operating cash flow",
                          "net cash provided by operating activities"],
    "CapEx": ["capital expenditures", "capital expenditure", "capex", "purchases of property and equipment",
              "purchases of property, plant and equipment"],
    "DividendsPaid": ["dividends paid", "cash dividends"],
    "ShareRepurchases": ["buybacks", "share repurchases", "repurchases of common stock", "treasury stock purchases"],
    "StockBasedCompensation": ["stock-based compensation", "share-based compensation"],
}

SCHEMA = {
    "version": "1",
    "entities": [
        {"name": "Company", "aliases": ["issuer", "registrant"], "synonyms": ["firm"]},
        {"name": "Filing", "synonyms": ["10-K", "10-Q", "annual report", "quarterly report"],
         "properties": [{"name": "filing_date", "type": "string"}, {"name": "doc_type", "type": "string"}]},
        {"name": "Metric", "synonyms": ["line item", "financial metric"]},
        {"name": "CompanyMetric"},
        {"name": "Value", "properties": [
            {"name": "value", "type": "float"}, {"name": "usd_value", "type": "float"},
            {"name": "unit", "type": "string"}, {"name": "doc_name", "type": "string"},
            {"name": "page", "type": "integer"}, {"name": "filing_date", "type": "string"},
            {"name": "fiscal_period_end", "type": "string"}, {"name": "period_type", "type": "string"},
            {"name": "scale", "type": "string"}, {"name": "raw_label", "type": "string"},
        ]},
    ],
    "relations": [
        {"type": "FILED", "from": {"types": ["Company"]}, "to": {"types": ["Filing"], "max_count": 1}},
        {"type": "REPORTS", "from": {"types": ["Company"]}, "to": {"types": ["CompanyMetric"], "max_count": 1}},
        {"type": "MEASURES", "from": {"types": ["CompanyMetric"], "max_count": 1}, "to": {"types": ["Metric"]}},
        {"type": "HAS_VALUE", "from": {"types": ["CompanyMetric"], "max_count": 1}, "to": {"types": ["Value"]},
         "synonyms": ["was", "amounted to"]},
    ],
}


def metric_key(fact: dict) -> str:
    """Vocabulary metric, or the raw label for unmapped line items (schema synonyms/aliases do the matching)."""
    if fact["metric"] != "OTHER":
        return fact["metric"]
    return " ".join(fact["metric_raw_label"].replace("|", " ").replace(":", " ").split())[:80]


def cm_name(company: str, key: str, ptype: str) -> str:
    return f"{company} {key} {ptype}"
