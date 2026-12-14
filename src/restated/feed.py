"""Presentation rules shared by the filing viewer and revision feed."""
from datetime import date

STATEMENTS = {
    "Income statement": {
        "Revenue": ("Revenues", "SalesRevenueNet", "RevenueFromContractWithCustomerExcludingAssessedTax",
                    "RevenueFromContractWithCustomerIncludingAssessedTax"),
        "Cost of revenue": ("CostOfRevenue", "CostOfGoodsSold", "CostOfGoodsAndServicesSold"),
        "Gross profit": ("GrossProfit",),
        "Operating income": ("OperatingIncomeLoss",),
        "Net income": ("NetIncomeLoss", "ProfitLoss"),
        "EPS · basic": ("EarningsPerShareBasic",),
        "EPS · diluted": ("EarningsPerShareDiluted",),
        "Operating expenses": ("OperatingExpenses",),
        "Pretax income": ("IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
                          "IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments"),
        "Research and development": ("ResearchAndDevelopmentExpense",),
        "Selling and administration": ("SellingGeneralAndAdministrativeExpense",),
        "Interest expense": ("InterestExpense",),
        "Income tax expense": ("IncomeTaxExpenseBenefit",),
    },
    "Balance sheet": {
        "Cash and equivalents": ("CashAndCashEquivalentsAtCarryingValue",),
        "Receivables": ("AccountsReceivableNetCurrent",),
        "Accounts payable": ("AccountsPayableCurrent",),
        "Short-term debt": ("ShortTermBorrowings", "LongTermDebtCurrent"),
        "Shares outstanding": ("CommonStockSharesOutstanding", "EntityCommonStockSharesOutstanding"),
        "Inventory": ("InventoryNet",),
        "Current assets": ("AssetsCurrent",),
        "Total assets": ("Assets",),
        "Current liabilities": ("LiabilitiesCurrent",),
        "Long-term debt": ("LongTermDebt", "LongTermDebtNoncurrent"),
        "Total liabilities": ("Liabilities",),
        "Stockholders’ equity": ("StockholdersEquity",),
    },
    "Cash flow": {
        "Operating cash flow": ("NetCashProvidedByUsedInOperatingActivities",),
        "Investing cash flow": ("NetCashProvidedByUsedInInvestingActivities",),
        "Financing cash flow": ("NetCashProvidedByUsedInFinancingActivities",),
        "Dividends paid": ("PaymentsOfDividends",),
        "Share repurchases": ("PaymentsForRepurchaseOfCommonStock",),
        "Capital expenditure": ("PaymentsToAcquirePropertyPlantAndEquipment",),
    },
}
LINES = {tag: (group, rank, name) for group, lines in STATEMENTS.items()
         for rank, (name, tags) in enumerate(lines.items()) for tag in tags}


def section(tag):
    if tag in LINES:
        return LINES[tag][0]
    if tag.startswith(("PaymentsTo", "ProceedsFrom", "IncreaseDecreaseIn", "NetCashProvidedByUsedIn")):
        return "Cash flow"
    if tag.startswith(("OtherComprehensiveIncome", "OtherNonoperating", "OperatingExpenses",
                       "ResearchAndDevelopmentExpense", "SellingGeneralAndAdministrativeExpense")):
        return "Income statement"
    return "Other"


def period_type(m):
    if not m["start"]:
        return "Instant"
    days = (date.fromisoformat(m["end"]) - date.fromisoformat(m["start"])).days + 1
    if 80 <= days <= 100:
        return "Quarter"
    if 350 <= days <= 380:
        return "Annual"
    if 160 <= days <= 200 or 250 <= days <= 290:
        return "Six or nine months"
    return "Other duration"


def material(m):
    return (m["unit"] == "USD" and abs(m["percent"] or 0) > 0.5
            and abs(m["latest"]["val"] - m["original"]["val"]) > 1_000_000)


def review(m):
    a, b = m["original"], m["latest"]
    if m.get("period_overlap"):
        return "Value also reported a year apart"
    if a["val"] == b["val"]:
        return "Reverted"
    if a["val"] == -b["val"]:
        return "Sign reversal"
    if min(abs(a["val"]), abs(b["val"])) and any(
            max(abs(a["val"]), abs(b["val"])) == scale * min(abs(a["val"]), abs(b["val"]))
            for scale in (1000, 1000000, 1000000000)):
        return "Possible scale change"
    if a["val"] * b["val"] < 0:
        return "Crosses zero"
    if a["fp"] != b["fp"]:
        return "Different filing periods"
    return ""


def flag_overlaps(metrics, changes):
    """Comparative quarterly tables can carry another year's value under the same tag."""
    quarters = {}
    for m in metrics.values():
        if period_type(m) == "Quarter":
            for v in m["versions"]:
                key = (m["concept"], m["unit"], v["val"])
                quarters.setdefault(key, set()).add(date.fromisoformat(m["end"]))
    for m in changes:
        if period_type(m) == "Quarter":
            end = date.fromisoformat(m["end"])
            m["period_overlap"] = any(
                350 <= abs((end - other).days) <= 380
                for v in (m["original"], m["latest"]) if v["val"]
                for other in quarters.get((m["concept"], m["unit"], v["val"]), ())
            )


def needs_review(m):
    return review(m) in {"Sign reversal", "Possible scale change", "Value also reported a year apart"}


def opening(changes):
    candidates = [m for m in changes if m["concept"] in LINES
                  and m["original"]["filed"] < m["latest"]["filed"]]
    return max(candidates, key=lambda m: (material(m), not needs_review(m),
               abs(m["latest"]["val"] - m["original"]["val"]), m["end"]), default=None)
