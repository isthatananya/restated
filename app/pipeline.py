"""The Restated question path (best-effort, no gate) for the app, plus version history and page rendering."""

from __future__ import annotations

import json
import sys
import threading
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import fitz  # noqa: E402
from selfgraph import SQLiteStore, SyncSelfGraph  # noqa: E402

from restated.answer import hybrid, read_value  # noqa: E402
from restated.baseline import ApiVectorIndex, format_context  # noqa: E402
from restated.llm import CFG, LLMClient  # noqa: E402
from restated.prompts import answer_messages  # noqa: E402
from restated.qparse import parse_question  # noqa: E402

DATA, RES = ROOT / "data", ROOT / "results"


def fmt(v) -> str:
    s = f"{abs(v):,.2f}".rstrip("0").rstrip(".")
    return f"({s})" if v < 0 else s  # as printed in filings


class Engine:
    def __init__(self):
        self.llm = LLMClient()
        b = CFG["baseline"]
        self.idx = ApiVectorIndex(self.llm, b["api_embedding_model"], b["api_embedding_price_per_m"],
                                  DATA / "vector_index_api")
        self.idx.load()
        self.g = SyncSelfGraph(store=SQLiteStore(str(DATA / "graph.sqlite")))
        self.companies = sorted(e.name for e in self.g.entities.iterate(type="Company"))
        self.filings = json.load(open(DATA / "filings.json"))
        self.kmap = json.load(open(DATA / "known_at_map.json"))
        self.doc_company = {d["doc_name"]: d["company"] for d in map(json.loads, open(DATA / "doc_info.jsonl"))}
        self.lock = threading.Lock()  # one graph and one spend ledger, shared by all browser sessions

    def _known_at(self, company, period_end):
        for d in self.kmap["filing_order"]:
            if self.filings[d]["company"] == company and self.filings[d]["period_end"] == period_end:
                return self.kmap["known_at"][d]
        return None

    def _card(self, company, f, as_original):
        """One fact card. Compares the version that was read with every other stored version of that period."""
        pe = f["period_end"]
        rel = read_value(self.g, f["cm"], pe, self._known_at(company, pe) if as_original else None)
        p = dict(rel.properties)
        versions = sorted(
            (dict(r.properties) for r in self.g.relations.list(
                from_entity=f["cm"], type="HAS_VALUE", include_invalidated=True, limit=500).items
             if r.event_time and abs((date.fromisoformat(str(r.event_time)[:10]) - date.fromisoformat(pe)).days) <= 5),
            key=lambda x: x["filing_date"])
        other = versions[-1] if as_original else versions[0]
        note = None
        a, b = versions[0]["usd_value"], versions[-1]["usd_value"]
        if a and abs(b - a) / abs(a) > 0.001:
            if as_original:
                head = "Later restated"
            else:
                own = self.filings[other["doc_name"]]["period_end"] == other["fiscal_period_end"]
                head = "Originally reported" if own else "Earlier reported"
            note = {"head": head, "value": other["value"], "doc": other["doc_name"], "page": other["page"],
                    "date": other["filing_date"], "delta_pct": round(100 * (b - a) / abs(a), 2)}
        return {"metric": p.get("raw_label") or f.get("metric"), "period": f"{p['period_type']} ending {pe}",
                "value": p["value"], "unit": f"{p['unit']} {p.get('scale', '')}".strip(), "doc": p["doc_name"],
                "page": p["page"], "filed": p["filing_date"], "older": note}

    def ask(self, company: str, question: str) -> dict:
        with self.lock:
            q = question if company.lower() in question.lower() else f"{question} (Company: {company})"
            b = CFG["baseline"]
            hits = self.idx.search(q, b["top_k"])
            pctx = format_context(hits, b["max_context_tokens"])
            parsed = parse_question(self.llm, q, self.companies)
            parsed["company"] = company
            as_original = parsed.get("mode") == "as_originally_reported"
            h = hybrid(self.g, {"question": q}, parsed, self.companies, hits, self.doc_company, pctx,
                       self._known_at if as_original else None)
            answer = self.llm.chat(answer_messages(q, h["context"], "best_effort"), tag="app_answer")
            cards, seen = [], set()
            for f in h["found"]:
                if (f["cm"], f["period_end"]) not in seen:
                    seen.add((f["cm"], f["period_end"]))
                    cards.append(self._card(company, f, as_original))
            return {"company": company, "question": question, "answer": answer, "facts": cards}


def render_page(doc: str, page: int, values=()) -> bytes:
    """PNG of one filing page (1-indexed), with the given numbers highlighted where printed."""
    with fitz.open(DATA / "pdfs" / f"{doc}.pdf") as pdf:
        pg = pdf[page - 1]
        for v in values:
            for rect in pg.search_for(fmt(abs(v))):
                pg.draw_rect(rect + (-2, -1, 2, 1), color=(0.9, 0.28, 0.3), width=1.6)
        return pg.get_pixmap(dpi=110).tobytes("png")
