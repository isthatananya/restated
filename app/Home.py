"""Point-in-time SEC viewer, independent of the FinanceBench data directory."""
import os
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from restated import xbrl, feed as rules

st.set_page_config(page_title="Restated | Filing history", layout="wide")
st.markdown("""<style>
.block-container {max-width:1180px;padding-top:3rem}
h1 {letter-spacing:-.045em}
.kicker {font:600 12px monospace;letter-spacing:.13em;color:#fa777b}
</style>""", unsafe_allow_html=True)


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
ticker = st.sidebar.text_input("SEC ticker", "JNJ").strip().upper()
try:
    with st.spinner("Reading filing history…"):
        company = xbrl.load(ticker)
except (ValueError, xbrl.requests.RequestException) as exc:
    st.error(str(exc))
    st.stop()
metrics = company["metrics"]
if not metrics:
    st.warning("No eligible filings found.")
    st.stop()
changes = xbrl.changes(company)
rules.flag_overlaps(metrics, changes)
st.title(company["name"])
material_count = sum(map(rules.material, changes))
st.caption(f"{material_count:,} material changes · {len(changes):,} total revisions")
st.caption("Across all filings, including notes. A revision alone does not establish an error.")
machine, feed = st.tabs(["Time machine", "Changes"])
with machine:
    core = {k: m for k, m in metrics.items() if m["concept"] in rules.LINES}
    if not core:
        core = metrics
    periods = sorted({(m["end"], m["start"] or "") for m in core.values()}, reverse=True)
    focus = rules.opening(changes)
    example = (focus["end"], focus["start"] or "") if focus else periods[0]
    default = periods.index(example)
    period = st.selectbox("Fiscal period", periods, index=default, key=f"period-{ticker}", format_func=lambda p: f"{p[1]} to {p[0]}" if p[1] else p[0])
    selected = {k: m for k, m in core.items() if m["end"] == period[0] and
                (m["start"] or "") in ("", period[1])}
    first = min(m["versions"][0]["filed"] for m in selected.values())
    dates = sorted(d for d in company["clocks"] if d >= first)
    initial = focus["original"]["filed"] if focus and period == example else first
    st.caption(f"{len(dates)} filing dates · {dates[0]} to {dates[-1]} · Red figures changed later")
    day = st.select_slider("Known on", dates, value=initial,
                           key=f"day-{ticker}-{period}") if len(dates) > 1 else dates[0]
    values = xbrl.snapshot(company, selected, day)
    for group in ["Income statement", "Balance sheet", "Cash flow", "Other"]:
        keys = [k for k in selected if k in values and rules.section(selected[k]["concept"]) == group]
        keys.sort(key=lambda k: rules.LINES.get(selected[k]["concept"], ("", 99, ""))[1])
        if keys:
            st.subheader(group)
        for k in keys:
            m, row = selected[k], values[k]
            later = next((v for v in m["versions"] if v["filed"] > day), None)
            label, amount, source = st.columns([5, 3, 2])
            label.markdown(rules.LINES.get(m["concept"], ("", 0, m["label"]))[2], help=m["label"])
            display = f'{number(row["val"])} {m["unit"]}'
            hint = f'Later revised to {number(later["val"])} in {later["form"]} on {later["filed"]}' if later else None
            amount.markdown(f":red[{display}]" if later else display, help=hint)
            source.caption(row["form"] + " · " + row["filed"])
with feed:
    material = st.checkbox("Material changes only", True)
    st.caption("USD only · More than 0.5% and $1 million in either direction. Clear the filter for other units and zero bases.")
    left, right = st.columns(2)
    group = left.selectbox("Statement", ["All", *rules.STATEMENTS, "Other"])
    kind = right.selectbox("Period type", ["All", "Annual", "Quarter", "Six or nine months", "Instant", "Other duration"])
    rows, flagged = [], []
    for m in changes:
        if material and not rules.material(m):
            continue
        if group != "All" and group != rules.section(m["concept"]):
            continue
        if kind != "All" and kind != rules.period_type(m):
            continue
        a, b = m["original"], m["latest"]
        target = flagged if rules.needs_review(m) else rows
        target.append({"Figure": m["label"], "Period end": m["end"], "Change %": m["percent"],
                     "Original": a["val"], "Latest revision": b["val"], "Unit": m["unit"],
                     "Review": rules.review(m), "Period start": m["start"],
                     "First filed": a["form"] + " " + a["filed"], "Original filing": m["original_url"],
                     "Revised": b["form"] + " " + b["filed"], "Later filing": m["latest_url"],
                     "Concept": m["concept"]})
    st.caption(f"{len(rows) + len(flagged):,} matching figures · Ranked by absolute percentage change")
    def table(items):
        st.dataframe(items, hide_index=True, column_config={
            "Figure": st.column_config.TextColumn(width="large"),
            "Change %": st.column_config.NumberColumn(format="%.2f%%"),
            "Original filing": st.column_config.LinkColumn(display_text="EDGAR"),
            "Later filing": st.column_config.LinkColumn(display_text="EDGAR"),
        })
    if rows:
        table(rows)
    if flagged:
        with st.expander(f"{len(flagged)} additional figures need review"):
            st.caption("Exact sign flips, scale shifts and repeated quarterly values may reflect tagging differences.")
            table(flagged)
    if not rows and not flagged:
        st.info("No revisions match these filters.")
