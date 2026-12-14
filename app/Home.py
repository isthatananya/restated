"""Point-in-time SEC viewer, independent of the FinanceBench data directory."""
import os
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from restated import events, xbrl, feed as rules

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
history = events.events(company)
counts = events.counts(history)
st.title(company["name"])
noun = "event" if counts["events"] == 1 else "events"
st.caption(f"{counts['events']} revision {noun} \u00b7 {counts['core']} core figures changed")
feed, machine = st.tabs(["Revision events", "Time machine"])
with machine:
    core = {k: m for k, m in metrics.items() if m["concept"] in rules.LINES}
    if not core:
        core = metrics
    periods = sorted({(m["end"], m["start"] or "") for m in core.values()}, reverse=True)
    focus = events.opening(history)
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
    left, right = st.columns(2)
    show_all = left.checkbox("Show all revisions")
    largest = right.checkbox("Largest first")
    visible = events.visible(history, show_all)
    if largest:
        visible.sort(key=lambda e: abs(e["peak"]["delta"]) if e["peak"] else 0, reverse=True)
    if not show_all:
        st.caption("Core USD figures above both 0.5% and $1 million. A revision alone does not establish an error.")
    if not visible:
        st.info("No matching events. Show all revisions to include notes and smaller changes.")
    for event in visible:
        peak, pct = event["peak"], event["pct"]
        delta = f' | {peak["label"]} {peak["delta"]:+,.0f} USD' if peak else ""
        with st.expander(f'{event["filed"]} {event["form"]} | {len(event["rows"])} revised{delta}'):
            st.caption(", ".join(event["statements"]))
            if pct:
                st.text(f'Largest percentage move: {pct["label"]} {pct["percent"]:+.2f}%')
            st.link_button("Later filing on EDGAR", event["url"], key=event["accn"])
            st.dataframe([{"Figure": r["label"], "Start": r["start"], "End": r["end"],
                           "Unit": r["unit"], "Previous": r["original"]["val"],
                           "Revised": r["latest"]["val"], "Change %": r["percent"],
                           "Review": rules.review(r), "Prior filing": events.edgar(company["cik"], r["original"]["accn"])}
                          for r in event["rows"]], hide_index=True, key="rows-" + event["accn"],
                         column_config={"Prior filing": st.column_config.LinkColumn(display_text="EDGAR")})
