"""Restated product demo.  Run from the repo root:  streamlit run app/streamlit_app.py"""

import html
import json
import warnings
from pathlib import Path

import streamlit as st

warnings.filterwarnings("ignore", category=FutureWarning)
from pipeline import DATA, RES, Engine, fmt, render_page  # noqa: E402

st.set_page_config(page_title="Restated", layout="wide")
st.markdown("""<style>
 .block-container{padding-top:2.2rem}
 .brand{font-size:1.7rem;font-weight:700}.brand span{color:#e5484d}
 .fact-v{font-size:1.5rem;font-weight:700}.fact-m{color:#9ca0a8;font-size:.85rem}
 .older{border-left:3px solid #e5484d;padding:.25rem .6rem;margin-top:.4rem;background:#24161a;font-size:.9rem}
</style>""", unsafe_allow_html=True)


@st.cache_resource(show_spinner="Loading graph and index...")
def engine() -> Engine:
    return Engine()


@st.cache_data
def demos() -> list:
    return json.load(open(Path(__file__).with_name("demo_answers.json"), encoding="utf-8"))


@st.cache_data(show_spinner=False)
def page_png(doc: str, page: int, values: tuple) -> bytes:
    return render_page(doc, page, values)


def esc(text) -> str:
    return str(text).replace("$", "\\$")  # keep Streamlit from reading dollar amounts as LaTeX


def ask_screen(eng: Engine) -> None:
    left, right = st.columns([1, 1], gap="large")
    with left:
        ds = demos()
        qp = st.query_params.get("demo")
        pick = st.selectbox("Demo questions (precomputed)", range(len(ds)), index=int(qp) if qp else None,
                            format_func=lambda i: ds[i]["question"], placeholder="Pick one, or ask your own below")
        if pick is not None and st.session_state.get("last_pick") != pick:
            st.session_state.update(last_pick=pick, result=ds[pick], view=None, company=ds[pick]["company"])
        with st.form("ask"):
            company = st.selectbox("Company", eng.companies, key="company")
            question = st.text_input("Question", placeholder="What was capital expenditure in FY2018?")
            if st.form_submit_button("Ask", type="primary") and question.strip():
                with st.spinner("Reading the filing graph..."):
                    st.session_state.update(result=eng.ask(company, question.strip()), view=None)
        res = st.session_state.get("result")
        if not res:
            return
        st.subheader(res["question"])
        with st.container(border=True):
            st.markdown(esc(res["answer"]))
        if not res["facts"]:
            st.caption("No matching facts in the graph; the answer rests on retrieved passages only.")
        for i, c in enumerate(res["facts"]):
            with st.container(border=True):
                m = html.escape(f"{c['metric']} | {c['period']}")
                st.markdown(f"<div class='fact-m'>{m}</div><div class='fact-v'>{fmt(c['value'])} "
                            f"<span class='fact-m'>{html.escape(c['unit'])}</span></div>", unsafe_allow_html=True)
                if st.button(f"{c['doc']}, page {c['page']}", key=f"c{i}"):
                    st.session_state.view = (c["doc"], c["page"], (c["value"],))
                n = c["older"]
                if n:
                    st.markdown(f"<div class='older'>{n['head']}: <b>{fmt(n['value'])}</b> in "
                                f"{html.escape(n['doc'])}, {n['date']} (Δ {n['delta_pct']:+}%)</div>",
                                unsafe_allow_html=True)
                    if st.button(f"See {n['doc']}, page {n['page']}", key=f"o{i}"):
                        st.session_state.view = (n["doc"], n["page"], (n["value"],))
    with right:
        res = st.session_state.get("result")
        view = st.session_state.get("view")
        if not view and res and res["facts"]:
            c = res["facts"][0]
            view = (c["doc"], c["page"], (c["value"],))
        if view:
            st.caption(f"{view[0]}, page {view[1]}")
            st.image(page_png(*view), width="stretch")


eng = engine()
st.markdown("<div class='brand'>Re<span>stated</span></div>", unsafe_allow_html=True)
ask_screen(eng)
