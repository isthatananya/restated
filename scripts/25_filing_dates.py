"""Filing date per doc from SEC EDGAR submissions; fall back to period_end + 60 days (logged as approximate).

The doc's period end is the latest fiscal_period_end carrying >= 10 extracted facts.
Match: 10-K/10-Q whose reportDate is within 10 days of that period end; 8-K (earnings) is the first
8-K with reportDate in (period_end, period_end + 75d]. Writes data/filings.json.
"""

from __future__ import annotations

import json
import time
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
UA = {"User-Agent": "restated-research research@example.com", "Accept-Encoding": "gzip, deflate"}
TICKERS = {
    "3M": "MMM", "AES Corporation": "AES", "AMD": "AMD", "Activision Blizzard": "ATVI", "Adobe": "ADBE",
    "Amazon": "AMZN", "Amcor": "AMCR", "American Express": "AXP", "American Water Works": "AWK",
    "Best Buy": "BBY", "Block": "XYZ", "Boeing": "BA", "CVS Health": "CVS", "Coca-Cola": "KO", "Corning": "GLW",
    "Costco": "COST", "Foot Locker": "FL", "General Mills": "GIS", "JPMorgan": "JPM", "Johnson & Johnson": "JNJ",
    "Kraft Heinz": "KHC", "Lockheed Martin": "LMT", "MGM Resorts": "MGM", "Microsoft": "MSFT", "Netflix": "NFLX",
    "Nike": "NKE", "Paypal": "PYPL", "PepsiCo": "PEP", "Pfizer": "PFE", "Ulta Beauty": "ULTA", "Verizon": "VZ",
    "Walmart": "WMT",
}
CIK_FALLBACK = {"ATVI": 718877, "XYZ": 1512673, "SQ": 1512673, "FL": 850209}
FORMS = {"10k": "10-K", "10q": "10-Q", "8k": "8-K", "earnings": "8-K"}


def submissions(cik: int) -> list[dict]:
    url = f"https://data.sec.gov/submissions/CIK{cik:010d}.json"
    d = requests.get(url, headers=UA, timeout=30).json()
    blocks = [d["filings"]["recent"]]
    for extra in d["filings"].get("files", []):
        time.sleep(0.15)
        blocks.append(requests.get(f"https://data.sec.gov/submissions/{extra['name']}", headers=UA, timeout=30).json())
    rows = []
    for b in blocks:
        for i in range(len(b["form"])):
            rows.append({"form": b["form"][i], "filingDate": b["filingDate"][i], "reportDate": b["reportDate"][i],
                         "accession": b["accessionNumber"][i]})
    return rows


def main() -> None:
    qdocs = {json.loads(line)["doc_name"] for line in open(DATA / "questions.jsonl")}
    info = {d["doc_name"]: d for d in map(json.loads, open(DATA / "doc_info.jsonl")) if d["doc_name"] in qdocs}
    # Period end = latest date carrying >= 10 facts (a few far-future dates come from maturity tables).
    counts = defaultdict(lambda: defaultdict(int))
    for f in map(json.loads, open(DATA / "facts.jsonl")):
        counts[f["doc_name"]][f["fiscal_period_end"]] += 1
    pend = {d: max((p for p, n in c.items() if n >= 10), default=max(c)) for d, c in counts.items()}
    tick = requests.get("https://www.sec.gov/files/company_tickers.json", headers=UA, timeout=30).json()
    cik_of = {v["ticker"]: int(v["cik_str"]) for v in tick.values()}
    cache: dict[int, list[dict]] = {}
    out, stats = {}, defaultdict(int)
    for doc, d in sorted(info.items()):
        pe = pend.get(doc) or f"{d['doc_period']}-12-31"
        pe_d = date.fromisoformat(pe)
        rec = {"doc_name": doc, "company": d["company"], "doc_type": d["doc_type"], "period_end": pe,
               "filing_date": (pe_d + timedelta(days=60)).isoformat(), "source": "approx_period_end_plus_60d"}
        t = TICKERS.get(d["company"])
        cik = cik_of.get(t) or CIK_FALLBACK.get(t)
        try:
            if cik and cik not in cache:
                time.sleep(0.15)
                cache[cik] = submissions(cik)
            form = FORMS.get(d["doc_type"].lower())
            cands = [r for r in cache.get(cik, []) if r["form"] == form and r["reportDate"]]
            best = None
            if form in ("10-K", "10-Q"):
                close = [r for r in cands if abs((date.fromisoformat(r["reportDate"]) - pe_d).days) <= 10]
                best = min(close, key=lambda r: r["filingDate"]) if close else None
            elif form == "8-K":
                win = [r for r in cands if 0 < (date.fromisoformat(r["reportDate"]) - pe_d).days <= 75]
                best = min(win, key=lambda r: r["reportDate"]) if win else None
            if best:
                rec.update(filing_date=best["filingDate"], accession=best["accession"], source="edgar")
        except Exception as e:  # noqa: BLE001 -- network/parse; keep the approximation
            rec["error"] = f"{type(e).__name__}: {e}"[:150]
        stats[rec["source"]] += 1
        out[doc] = rec
    with open(DATA / "filings.json", "w") as f:
        json.dump(out, f, indent=1)
    print(dict(stats))
    print([k for k, v in out.items() if v["source"] != "edgar"])


if __name__ == "__main__":
    main()
