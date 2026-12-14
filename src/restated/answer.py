"""Restated answer path: qparse -> bitemporal graph reads -> check_answerable + gate -> answer or REFUSE.

Graph reads per required (company, metric, period):
  neighbors(CompanyMetric, out, HAS_VALUE, as_of=period_end[, known_at=map[filing]]) and the returned
  relation's event_time must equal the requested period end (a different period is a miss, never a
  substitute: that is exactly the wrong-year error vector RAG makes).
"""

from __future__ import annotations

from datetime import date

from .load import cm_id
from .prompts import REFUSAL, answer_messages
from .schema import metric_key


def period_candidates(g, cmid: str) -> list[str]:
    """All period ends stored for a CompanyMetric (current and superseded versions)."""
    rels = g.relations.list(from_entity=cmid, type="HAS_VALUE", include_invalidated=True, limit=500).items
    return sorted({str(r.event_time)[:10] for r in rels if r.event_time})


def resolve_period(cands: list[str], fy: int | None, quarter: int | None, ptype: str) -> str | None:
    """Map a fiscal-year label to a stored period end. FY label Y: period end in year Y, else a Jan to Mar
    period end in Y+1 (retail fiscal years). Quarters: the q-th period end within that fiscal year."""
    if not fy:
        return cands[-1] if cands else None
    in_y = [c for c in cands if c.startswith(str(fy))]
    spill = [c for c in cands if c.startswith(str(fy + 1)) and int(c[5:7]) <= 3]
    if ptype in ("FY", "I") and not quarter:
        pool = in_y or spill
        return max(pool) if pool else None
    pool = sorted(in_y + spill)
    if quarter and pool:
        months = {1: (1, 5), 2: (4, 8), 3: (7, 11), 4: (10, 13)}[int(quarter)]
        hits = [c for c in pool if months[0] <= int(c[5:7]) <= months[1]]
        return hits[0] if hits else None
    return pool[-1] if pool else None


def read_value(g, cmid: str, period_end: str, known_at: str | None = None):
    kw = {"as_of": period_end}
    if known_at:
        kw["known_at"] = known_at
    r = g.neighbors(cmid, direction="out", types=["HAS_VALUE"], **kw)
    for rel in r.relations:
        if rel.type == "HAS_VALUE" and rel.event_time and abs(
                (date.fromisoformat(str(rel.event_time)[:10]) - date.fromisoformat(period_end)).days) <= 5:
            return rel
    return None


def gather(g, parsed: dict, company_names: list[str], known_at_for=None) -> dict:
    company = parsed.get("company")
    found, missing = [], []
    if company not in company_names:
        return {"found": [], "missing": [{"why": "company not in graph", "company": company}], "required": 1}
    for need in parsed.get("needs", []):
        ptype = need.get("period_type") or "FY"
        key = metric_key({"metric": need.get("metric", "OTHER"), "metric_raw_label": need.get("metric", "")})
        cmid = cm_id(company, key, ptype)
        cands = period_candidates(g, cmid)
        pe = resolve_period(cands, need.get("fiscal_year"), need.get("quarter"), ptype)
        rel = read_value(g, cmid, pe, known_at_for(company, pe) if known_at_for else None) if pe else None
        if rel is None:
            missing.append({**need, "cm": cmid, "period_end": pe})
        else:
            found.append({**need, "cm": cmid, "period_end": pe, "props": dict(rel.properties)})
    return {"found": found, "missing": missing, "required": max(1, len(parsed.get("needs", [])))}


def gate_score(verdict: str, got: dict) -> float:
    if verdict == "not_answerable":
        return 0.0
    return len(got["found"]) / got["required"]


def facts_context(found: list[dict], company: str) -> str:
    lines = []
    for f in found:
        p = f["props"]
        unit = {"USD": f"USD {p.get('scale', '')}".strip(), "USD_per_share": "USD per share",
                "shares": f"shares {p.get('scale', '')}"}.get(p.get("unit"), p.get("unit"))
        v = p["value"]
        printed = f"({abs(v):,})" if v < 0 else f"{v:,}"  # as printed: parentheses = negative / outflow
        fy = f.get("fiscal_year")
        label = f"FY{fy}" + (f" Q{f['quarter']}" if f.get("quarter") else "") if fy else ""
        lines.append(f"[{p['doc_name']} p.{p['page']}] {company} | {f.get('metric')} | {label} "
                     f"({p['period_type']} period ending {p['fiscal_period_end']}) | line item "
                     f"\"{p.get('raw_label')}\": {printed} ({unit})")
    return f"Facts for {company} from its SEC filings (via the filing graph):\n" + "\n".join(lines)


def hybrid(g, q: dict, parsed: dict, company_names: list[str], hits: list[dict], doc_company: dict,
           passages_ctx: str, known_at_for=None) -> dict:
    """Restated context = graph facts for (company, metric, period) + the SAME passages the baseline gets.

    Gate score (computed before any answer, never from gold):
      - question with fact needs: fraction of needed (metric, period) facts found in the graph (0 if the
        company is not in the graph);
      - question with no fact needs (narrative): 1.0 if any retrieved passage comes from the asked-about
        company's filings, else 0.0.
    """
    got = gather(g, parsed, company_names, known_at_for)
    # Explicit terms (company + needed metrics): ~5 s and discriminative; the raw question took 6-30 s on 23k
    # entities and always returned "partial" (words like "fy2016" or "ratio" never match an entity).
    terms = [t for t in [parsed.get("company")] + [n.get("metric") for n in parsed.get("needs", [])] if t]
    try:
        verdict = g.check_answerable(q["question"], terms=list(dict.fromkeys(terms)) or None).verdict
    except Exception as e:  # noqa: BLE001
        verdict = f"error:{type(e).__name__}"
    if parsed.get("needs"):
        score = gate_score(verdict, got)
    else:
        score = float(any(doc_company.get(h["doc_name"]) == parsed.get("company") for h in hits))
    ctx = passages_ctx
    if got["found"]:
        ctx = facts_context(got["found"][:40], parsed["company"]) + "\n\n---\n\nPassages:\n" + passages_ctx
    return {"verdict": verdict, "gate_score": score, "context": ctx,
            "found": [{k: v for k, v in f.items() if k != "props"} | {"value": f["props"]["value"],
                       "src": f"{f['props']['doc_name']}#p{f['props']['page']}"} for f in got["found"]],
            "missing": got["missing"]}


def answer(llm, g, q: dict, parsed: dict, company_names: list[str], threshold: float) -> dict:
    got = gather(g, parsed, company_names)
    try:
        ca = g.check_answerable(q["question"])
        verdict = ca.verdict
    except Exception as e:  # noqa: BLE001
        verdict = f"error:{type(e).__name__}"
    # Fact coverage decides whenever the question needs statement facts, whatever qparse's kind label says.
    # A question with no fact needs (pure narrative) scores 0 until passages are loaded into the graph.
    score = gate_score(verdict, got) if parsed.get("needs") else 0.0
    base = {"parsed": parsed, "verdict": verdict, "gate_score": score,
            "found": [{k: v for k, v in f.items() if k != "props"} | {"value": f["props"]["value"],
                       "src": f"{f['props']['doc_name']}#p{f['props']['page']}"} for f in got["found"]],
            "missing": got["missing"]}
    if score < threshold:
        return {**base, "prediction": f"{REFUSAL} Missing: {got['missing']}"[:600], "refused_by_gate": True}
    pred = llm.chat(answer_messages(q["question"], facts_context(got["found"], parsed["company"])), tag="restated_answer")
    return {**base, "prediction": pred, "refused_by_gate": False}
