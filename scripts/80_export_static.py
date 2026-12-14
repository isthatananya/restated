"""Export a compact, lossless projection of statement versions and filing events."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from restated import xbrl, feed, events, causes

OUT = ROOT / "web/public/data"
SECTORS = {
    "JNJ": "Health care",
    "PFE": "Health care",
    "MRK": "Health care",
    "ABBV": "Health care",
    "LLY": "Health care",
    "UNH": "Health care",
    "ABT": "Health care",
    "AAPL": "Technology",
    "ADBE": "Technology",
    "MSFT": "Technology",
    "NVDA": "Technology",
    "AMD": "Technology",
    "CRM": "Technology",
    "ORCL": "Technology",
    "CSCO": "Technology",
    "IBM": "Technology",
    "INTC": "Technology",
    "AMZN": "Consumer discretionary",
    "TSLA": "Consumer discretionary",
    "HD": "Consumer discretionary",
    "MCD": "Consumer discretionary",
    "NKE": "Consumer discretionary",
    "SBUX": "Consumer discretionary",
    "GOOGL": "Communication",
    "META": "Communication",
    "NFLX": "Communication",
    "DIS": "Communication",
    "VZ": "Communication",
    "T": "Communication",
    "JPM": "Financials",
    "BAC": "Financials",
    "GS": "Financials",
    "MS": "Financials",
    "V": "Financials",
    "MA": "Financials",
    "XOM": "Energy",
    "CVX": "Energy",
    "COP": "Energy",
    "WMT": "Consumer staples",
    "COST": "Consumer staples",
    "KO": "Consumer staples",
    "PEP": "Consumer staples",
    "PG": "Consumer staples",
    "CAT": "Industrials",
    "GE": "Industrials",
    "HON": "Industrials",
    "UPS": "Industrials",
    "NEE": "Utilities",
    "DUK": "Utilities",
    "LIN": "Materials"
}


def project(ticker, company):
    issuers = [company]
    if ticker == "XOM" and company["cik"] == 2115436:
        old = xbrl.load("XOM", predecessor=True)
        issuers.insert(0, old)
        # Never create revisions across issuer identities. The transition filing appears under both.
        cutoff = max(old["clocks"])
        filtered = {}
        for k, m in company["metrics"].items():
            versions = [v for v in m["versions"] if v["filed"] > cutoff]
            if versions:
                filtered["new:" + k] = dict(m, versions=versions)
        company = dict(company, metrics={**old["metrics"], **filtered})
    history = events.events(company)
    focus = events.opening(history)
    metrics = company["metrics"]
    # Include filings with no change, too. Repeated facts are omitted from the graph.
    stamps = {}
    for issuer in issuers:
        src = xbrl.CACHE / f"CIK{issuer['cik']:010}.json"
        raw = json.loads(src.read_bytes())["facts"]
        for ns in ("us-gaap", "dei"):
            for info in raw.get(ns, {}).values():
                for rows in info["units"].values():
                    for r in rows:
                        if r["form"] in {"10-Q", "10-K", "10-Q/A", "10-K/A"}:
                            stamps.setdefault((r["filed"], r["accn"], r["form"]),issuer["cik"])
    filings = [dict(date=d, form=f, accn=a, url=events.edgar(cik, a))
               for (d,a,f),cik in sorted(stamps.items())]
    if not filings:
        raise ValueError("No eligible SEC filings")
    ix = {f["accn"]: i for i, f in enumerate(filings)}
    tags, lines, ids = {}, [], {}
    for key, m in metrics.items():
        tag = m["concept"]
        core = tag in feed.LINES
        if not core and len(m["versions"]) < 2:
            continue
        group, rank, label = feed.LINES.get(tag, (feed.section(tag), 99, m["label"]))
        tags[tag] = dict(group=group, rank=rank, label=label, core=core)
        ids[key] = len(lines)
        lines.append([tag, m["unit"], m["start"], m["end"],
                      [[ix[v["accn"]], v["val"]] for v in m["versions"]]])
    revisions = []
    for e in history:
        proof = ROOT / "data/edgar" / (e["accn"] + ".cause.json")
        if proof.exists():
            e["cause"] = causes.evidence(e["accn"])
        rows = [[ids[r["key"]], ix[r["original"]["accn"]], feed.review(r)] for r in e["rows"]]
        revisions.append(dict(filing=ix[e["accn"]], rows=rows, cause=e.get("cause")))
    meta = dict(ticker=ticker, name=company["name"], cik=company["cik"], sector=SECTORS.get(ticker,"Other"),
                **events.counts(history), latest=filings[-1]["date"],
                biggest=abs(focus["delta"]) if focus else 0)
    return dict(meta=meta, filings=filings, tags=tags, lines=lines, events=revisions,
                focus=[ids[focus["key"]], ix[focus["original"]["accn"]]] if focus else None)


def save(path, obj):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, separators=(",", ":"), ensure_ascii=False, allow_nan=False), encoding="utf8")
    tmp.replace(path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("tickers", nargs="*", default=list(SECTORS))
    parser.add_argument("--classify", action="store_true", help="Run the metered filing classifier before exporting")
    args = parser.parse_args()
    if args.classify:
        import subprocess
        for t in args.tickers:
            xbrl.load(t)
        subprocess.run([sys.executable, str(ROOT/"scripts/81_causes.py"), *args.tickers], check=True)
    OUT.mkdir(parents=True, exist_ok=True)
    for ticker in args.tickers:
        data = project(ticker, xbrl.load(ticker))
        save(OUT / f"{ticker}.json", data)
        print(ticker, data["meta"]["core"], flush=True)
    files = sorted(p for p in OUT.glob("*.json") if p.stem in SECTORS)
    save(OUT / "index.json", [json.loads(p.read_bytes())["meta"] for p in files])
    size = sum(p.stat().st_size for p in OUT.glob("*.json"))
    print(len(files), size)
    if size >= 50_000_000:
        raise ValueError("Static data exceeds the deployment budget")


if __name__ == "__main__":
    main()
