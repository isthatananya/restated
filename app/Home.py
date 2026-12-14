"""Point-in-time SEC viewer, independent of the FinanceBench data directory."""
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from restated import xbrl

st.set_page_config(page_title="Restated | Filing history", layout="wide")
st.markdown("""<style>
.block-container {max-width:1180px;padding-top:3rem}
h1 {letter-spacing:-.045em}
.kicker {font:600 12px monospace;letter-spacing:.13em;color:#fa777b}
</style>""", unsafe_allow_html=True)


@st.cache_resource
def sample():
    folder = TemporaryDirectory()
    db = Path(folder.name) / "sample.sqlite"
    facts = {}
    for tag, label, values in [
        ("Revenues", "Revenue", [100, 86, 86]),
        ("OperatingIncomeLoss", "Operating income", [24, 21, 22]),
        ("Assets", "Total assets", [150, 150, 150]),
        ("NetCashProvidedByUsedInOperatingActivities", "Operating cash flow", [18, 16, 16]),
    ]:
        rows = [dict(end="2022-12-31", val=v * 1000000, form="10-K", filed=f"{year}-02-15",
                     accn=f"sample-{year}", fy=year-1, fp="FY") for year, v in enumerate(values, 2023)]
        if tag != "Assets":
            for row in rows:
                row["start"] = "2022-01-01"
        facts[tag] = dict(label=label, units={"USD": rows})
    company = xbrl.build(dict(entityName="Example Industries", cik=0, facts={"us-gaap": facts}), db)
    return dict(company, db=db), folder


def section(tag):
    if "CashProvidedByUsedIn" in tag or tag.startswith(("PaymentsTo", "ProceedsFrom")):
        return "Cash flow"
    if tag in {"Assets", "AssetsCurrent", "Liabilities", "LiabilitiesCurrent", "StockholdersEquity",
               "CashAndCashEquivalentsAtCarryingValue", "LongTermDebt", "InventoryNet"}:
        return "Balance sheet"
    if tag in {"Revenues", "SalesRevenueNet", "RevenueFromContractWithCustomerExcludingAssessedTax",
               "OperatingIncomeLoss", "GrossProfit", "NetIncomeLoss", "EarningsPerShareDiluted",
               "EarningsPerShareBasic", "CostOfRevenue", "IncomeTaxExpenseBenefit"}:
        return "Income statement"
    return "Other"


def number(value):
    return f"{value:,.12g}" if abs(value) < 1 else f"{value:,.4f}".rstrip("0").rstrip(".")


st.markdown('<div class="kicker">RESTATED &nbsp; / &nbsp; FILING HISTORY</div>', unsafe_allow_html=True)
xbrl.load_dotenv(xbrl.ROOT / ".env")
if "SEC_USER_AGENT" not in os.environ:
    try:
        if "SEC_USER_AGENT" in st.secrets:
            os.environ["SEC_USER_AGENT"] = st.secrets["SEC_USER_AGENT"]
    except FileNotFoundError:
        pass
demo = st.sidebar.toggle("Use synthetic example", value=not bool(os.getenv("SEC_USER_AGENT")))
ticker = st.sidebar.text_input("SEC ticker", "JNJ", disabled=demo).strip().upper()
if demo:
    st.info("Synthetic example · All figures and filing dates are fictional.")
try:
    with st.spinner("Reading filing history…"):
        company = sample()[0] if demo else xbrl.load(ticker)
except (ValueError, xbrl.requests.RequestException) as exc:
    st.error(str(exc))
    st.stop()
metrics = company["metrics"]
if not metrics:
    st.warning("No eligible filings found.")
    st.stop()
changes = xbrl.changes(company)
st.title(company["name"])
st.caption(f"{len(changes):,} figures changed across filings. A revision alone does not establish an error.")
machine, feed = st.tabs(["Time machine", "Changes"])
with machine:
    core = {k: m for k, m in metrics.items() if section(m["concept"]) != "Other"}
    if not core:
        core = metrics
    periods = sorted({(m["end"], m["start"] or "") for m in core.values()}, reverse=True)
    example = ("2023-01-01", "2022-01-03")
    default = periods.index(example) if ticker == "JNJ" and example in periods else 0
    period = st.selectbox("Fiscal period", periods, index=default, format_func=lambda p: f"{p[1]} to {p[0]}" if p[1] else p[0])
    selected = {k: m for k, m in core.items() if m["end"] == period[0] and
                (m["start"] or "") in ("", period[1])}
    first = min(m["versions"][0]["filed"] for m in selected.values())
    dates = sorted(d for d in company["clocks"] if d >= first)
    st.caption("Filing dates   /   " + "   ·   ".join(dates))
    day = st.select_slider("Known on", dates, value=dates[0]) if len(dates) > 1 else dates[0]
    values = xbrl.snapshot(company, selected, day)
    for group in ["Income statement", "Balance sheet", "Cash flow", "Other"]:
        keys = [k for k in selected if k in values and section(selected[k]["concept"]) == group]
        if keys:
            st.subheader(group)
        for k in keys:
            m, row = selected[k], values[k]
            later = next((v for v in m["versions"] if v["filed"] > day), None)
            label, amount, source = st.columns([5, 3, 2])
            label.text(m["label"])
            display = f'{number(row["val"])} {m["unit"]}'
            hint = f'Later revised to {number(later["val"])} in {later["form"]} on {later["filed"]}' if later else None
            amount.markdown(f":red[{display}]" if later else display, help=hint)
            source.caption(row["form"] + " · " + row["filed"])
with feed:
    material = st.checkbox("Only moves above 0.5% and, for USD, $1 million", True)
    group = st.selectbox("Statement", ["All", "Income statement", "Balance sheet", "Cash flow", "Other"])
    kind = st.radio("Period type", ["All", "Instant", "Duration"], horizontal=True)
    rows = []
    for m in changes:
        if group != "All" and group != section(m["concept"]):
            continue
        if kind != "All" and kind != ("Duration" if m["start"] else "Instant"):
            continue
        a, b = m["original"], m["latest"]
        if material and (abs(m["percent"] or 0) <= .5 or
                         (m["unit"] == "USD" and abs(b["val"] - a["val"]) <= 1000000)):
            continue
        item = {"Figure": m["label"], "Start": m["start"], "End": m["end"], "Unit": m["unit"],
                "Original": a["val"], "Latest revision": b["val"],
                "Change %": round(m["percent"], 2) if m["percent"] is not None else None,
                "First filed": a["form"] + " " + a["filed"], "Revised": b["form"] + " " + b["filed"]}
        if not demo:
            item.update(OriginalEDGAR=m["original_url"], RevisedEDGAR=m["latest_url"])
        rows.append(item)
    st.caption(f"{len(rows):,} matching figures. Percent change is undefined for a zero starting value.")
    st.dataframe(rows, hide_index=True, column_config={key: st.column_config.LinkColumn(display_text="EDGAR")
                 for key in ("OriginalEDGAR", "RevisedEDGAR")})
