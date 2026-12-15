"""Restatement slice.

  mine  : candidates where a later filing's prior-period comparative differs > 0.5% from the value the
          company originally reported for that period (same company, same printed line item, same period
          type and end date). Writes data/restatement_candidates.json with page snippets for manual reading.
  run   : for the hand-confirmed items in results/restatement_confirmed.json, ask both
          "as originally reported" and "as currently reported", run vector RAG (same retriever and prompts)
          and Restated (graph read with known_at from the load-order map, plus the same passages).
          Strict numeric check: within 0.1% of the gold, and we also record which version an answer matches.
  diff  : print graph.diff between the two filings' known_at times for one confirmed item.
"""

from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

DATA, RES = ROOT / "data", ROOT / "results"


def mine() -> None:
    from restated.load import label_key
    filings = json.load(open(DATA / "filings.json"))
    pages = {(p["doc_name"], p["page"]): re.sub(r"\s+", " ", p["text"])
             for p in map(json.loads, open(DATA / "pages.jsonl")) if p["is_statement"]}
    by_key = defaultdict(list)
    for f in map(json.loads, open(DATA / "facts.jsonl")):
        if f["period_type"] not in ("FY", "I") or f["fiscal_period_end"] > filings[f["doc_name"]]["filing_date"]:
            continue
        by_key[(f["company"], label_key(f).lower(), f["period_type"], f["fiscal_period_end"])].append(f)
    cands = []
    for (company, lab, pt, pe), fs in by_key.items():
        docs = sorted({f["doc_name"] for f in fs}, key=lambda d: filings[d]["filing_date"])
        if len(docs) < 2:
            continue
        first = docs[0]
        # "Originally reported" = the filing whose own period end is this period.
        if filings[first]["period_end"] != pe:
            continue
        orig = next(f for f in fs if f["doc_name"] == first)
        latest_doc = docs[-1]
        later = next(f for f in fs if f["doc_name"] == latest_doc)
        a, b = orig["scale_applied_value"], later["scale_applied_value"]
        if a == 0 or abs(b - a) / abs(a) <= 0.005:
            continue
        cands.append({"company": company, "label": orig["metric_raw_label"], "metric": orig["metric"],
                      "period_type": pt, "period_end": pe,
                      "orig": {"doc": first, "page": orig["page"], "value": orig["value"], "scale": orig["scale"],
                               "filing_date": filings[first]["filing_date"]},
                      "current": {"doc": latest_doc, "page": later["page"], "value": later["value"],
                                  "scale": later["scale"], "filing_date": filings[latest_doc]["filing_date"]},
                      "rel_diff_pct": round(100 * (b - a) / abs(a), 2), "n_filings": len(docs)})
    for c in cands:
        for side in ("orig", "current"):
            t = pages[(c[side]["doc"], c[side]["page"])]
            i = t.lower().find(c["label"][:30].lower())
            c[side]["snippet"] = t[max(0, i - 20): i + 220] if i >= 0 else t[:200]
    cands.sort(key=lambda c: (c["metric"] == "OTHER", abs(c["rel_diff_pct"])))
    json.dump(cands, open(DATA / "restatement_candidates.json", "w"), indent=1)
    print(f"candidates: {len(cands)}; companies: {sorted({c['company'] for c in cands})}")


def fmt(v: float) -> str:
    return f"{v:,.2f}".rstrip("0").rstrip(".")


def questions(item: dict) -> list[dict]:
    o, c = item["orig"], item["current"]
    fy = item["period_end"][:4]
    what = f"\"{item['label']}\" for the fiscal period ending {item['period_end']} (FY{fy})"
    unit = f"USD {o['scale']}" if o["scale"] in ("thousands", "millions", "billions") else "the units printed"
    return [
        {"id": f"{item['id']}-orig", "mode": "as_originally_reported", "gold": o["value"], "other": c["value"],
         "question": f"As originally reported by {item['company']} in its filing for that period ({o['doc']}, filed "
                     f"{o['filing_date']}), what was {item['company']}'s {what}? Answer in {unit}."},
        {"id": f"{item['id']}-curr", "mode": "current", "gold": c["value"], "other": o["value"],
         "question": f"As currently reported by {item['company']} (in its most recent filing that reports that period), "
                     f"what was {item['company']}'s {what}? Answer in {unit}."},
    ]


def match(pred: str, v: float) -> bool:
    from restated.grade import final_line, numbers
    for p in numbers(final_line(pred))[:2]:
        for s in (1, 1e3, 1e-3):
            if v != 0 and abs(p * s - v) / abs(v) <= 0.001:
                return True
    return False


def run() -> None:
    from selfgraph import SQLiteStore, SyncSelfGraph

    from restated.answer import hybrid
    from restated.baseline import ApiVectorIndex, format_context
    from restated.grade import is_refusal
    from restated.llm import CFG, LLMClient
    from restated.prompts import answer_messages
    from restated.qparse import parse_question

    items = json.load(open(RES / "restatement_confirmed.json"))["confirmed"]
    kmap = json.load(open(DATA / "known_at_map.json"))
    filings = json.load(open(DATA / "filings.json"))
    doc_company = {d["doc_name"]: d["company"] for d in map(json.loads, open(DATA / "doc_info.jsonl"))}
    llm = LLMClient()
    bcfg = CFG["baseline"]
    idx = ApiVectorIndex(llm, bcfg["api_embedding_model"], bcfg["api_embedding_price_per_m"], DATA / "vector_index_api")
    idx.load()
    qs = [q | {"item": it} for it in items for q in questions(it)]

    def known_at_for(company, pe):
        # Original filing for (company, period end) = the earliest loaded filing whose own period end is pe.
        docs = [d for d in kmap["filing_order"] if filings[d]["company"] == company and filings[d]["period_end"] == pe]
        return kmap["known_at"][docs[0]] if docs else None

    rows = []
    with SyncSelfGraph(store=SQLiteStore(str(DATA / "graph.sqlite"))) as g:
        companies = sorted(e.name for e in g.entities.iterate(type="Company"))
        for q in qs:
            hits = idx.search(q["question"], bcfg["top_k"])
            pctx = format_context(hits, bcfg["max_context_tokens"])
            parsed = parse_question(llm, q["question"], companies)
            h = hybrid(g, {"question": q["question"]}, parsed, companies, hits, doc_company, pctx,
                       known_at_for if parsed.get("mode") == "as_originally_reported" else None)
            rows.append({"q": q, "parsed": parsed, "hits": [f"{x['doc_name']}#p{x['page']}" for x in hits],
                         "pctx": pctx, "rctx": h["context"], "found": h["found"], "gate_score": h["gate_score"]})

    def ans(job):
        r, arm, mode = job
        ctx = r["pctx"] if arm == "baseline" else r["rctx"]
        pred = llm.chat(answer_messages(r["q"]["question"], ctx, mode), tag=f"slice_{arm}_{mode}")
        q = r["q"]
        verdict = ("refused" if is_refusal(pred) else "correct" if match(pred, q["gold"])
                   else "other_version" if match(pred, q["other"]) else "incorrect")
        return {"id": q["id"], "mode": q["mode"], "arm": arm, "prompt": mode, "gold": q["gold"], "other": q["other"],
                "verdict": verdict, "final": pred.split("Final answer:")[-1].strip()[:120],
                "graph_found": r["found"], "parsed_mode": r["parsed"].get("mode"), "retrieved": r["hits"]}

    jobs = [(r, arm, mode) for r in rows for arm in ("baseline", "restated") for mode in ("strict", "best_effort")]
    with ThreadPoolExecutor(max_workers=8) as ex:
        out = list(ex.map(ans, jobs))
    with open(RES / "restatement_slice_results.jsonl", "w") as f:
        for o in out:
            f.write(json.dumps(o, default=str) + "\n")
    summ = defaultdict(lambda: defaultdict(int))
    for o in out:
        summ[f"{o['arm']}/{o['prompt']}/{o['mode']}"][o["verdict"]] += 1
    summ = {k: dict(v) for k, v in sorted(summ.items())}
    json.dump({"n_items": len(items), "n_questions": len(qs), "by_config": summ, "llm": llm.summary()},
              open(RES / "restatement_slice_summary.json", "w"), indent=2)
    print(json.dumps(summ, indent=1))


def diff() -> None:
    from selfgraph import SQLiteStore, SyncSelfGraph

    from restated.load import cm_id, label_key
    item = json.load(open(RES / "restatement_confirmed.json"))["confirmed"][0]
    kmap = json.load(open(DATA / "known_at_map.json"))
    order = kmap["filing_order"]
    o_doc, c_doc = item["orig"]["doc"], item["current"]["doc"]
    since = kmap["known_at"][order[order.index(c_doc) - 1]]  # just before the restating filing was loaded
    until = kmap["known_at"][c_doc]
    cid = cm_id(item["company"], label_key({"metric_raw_label": item["label"]}), item["period_type"])
    lines = [f"Item: {item['company']} \"{item['label']}\" {item['period_type']} {item['period_end']}",
             f"Originally reported: {item['orig']['value']} ({o_doc} p{item['orig']['page']}); "
             f"restated: {item['current']['value']} ({c_doc} p{item['current']['page']})",
             f"graph.diff(since=<known_at before {c_doc}>, until=<known_at after {c_doc}>, entity={cid})", ""]
    with SyncSelfGraph(store=SQLiteStore(str(DATA / "graph.sqlite"))) as g:
        d = g.diff(since, until, entity=cid)
        for e in d.timeline():
            rec = e.record
            props = getattr(rec, "properties", None) or {}
            lines.append(f"{str(e.at)[:26]}  {e.change:<18} {rec.id}  event_time={str(getattr(rec, 'event_time', ''))[:10]} "
                         f"value={props.get('value')} doc={props.get('doc_name')} p{props.get('page')}")
        lines.append("")
        for label, ka in (("known_at = after original filing", kmap["known_at"][o_doc]), ("current", None)):
            kw = {"as_of": item["period_end"]} | ({"known_at": ka} if ka else {})
            r = g.neighbors(cid, direction="out", types=["HAS_VALUE"], **kw)
            vals = [(x.properties.get("value"), x.properties.get("doc_name")) for x in r.relations
                    if str(x.event_time)[:10] == item["period_end"]]
            lines.append(f"neighbors(as_of={item['period_end']}, {label}): {vals}")
    text = "\n".join(lines)
    (RES / "restatement_diff_example.txt").write_text(text + "\n")
    print(text)


def rescore() -> None:
    """Recompute the slice summary from the committed per-question verdicts (no model or graph calls)."""
    out = [json.loads(line) for line in open(RES / "restatement_slice_results.jsonl")]
    summ = defaultdict(lambda: defaultdict(int))
    for o in out:
        summ[f"{o['arm']}/{o['prompt']}/{o['mode']}"][o["verdict"]] += 1
    summ = {k: dict(sorted(v.items())) for k, v in sorted(summ.items())}
    prev = json.load(open(RES / "restatement_slice_summary.json"))
    assert {k: dict(sorted(v.items())) for k, v in prev["by_config"].items()} == summ, "slice summary changed"
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    {"mine": mine, "run": run, "diff": diff, "rescore": rescore}[sys.argv[1]]()
