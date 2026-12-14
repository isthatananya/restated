"""SEC Company Facts histories. Each cache generation has its own graph and clock."""
import hashlib
import json
import os
import re
import time
from collections import defaultdict
from pathlib import Path
from threading import Lock
from uuid import uuid4

import requests
from dotenv import load_dotenv
from selfgraph import SQLiteStore, SyncSelfGraph
from selfgraph._serde import now

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / "data" / "xbrl"
SCHEMA = {
    "entities": [{"name": "Metric"}, {"name": "Observation"}],
    "relations": [{"type": "HAS_VALUE", "from": {"types": ["Metric"], "max_count": 1},
                   "to": {"types": ["Observation"]}}],
}
_lock = Lock()


def fetch(url, path):
    if path.exists() and time.time() - path.stat().st_mtime < 86400:
        return path.read_bytes()
    load_dotenv(ROOT / ".env")
    agent = os.getenv("SEC_USER_AGENT")
    if not agent:
        raise ValueError("Set SEC_USER_AGENT to your application name and contact email.")
    time.sleep(0.15)
    response = requests.get(url, headers={"User-Agent": agent}, timeout=30)
    response.raise_for_status()
    json.loads(response.content)
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(response.content)
    tmp.replace(path)
    return response.content


def histories(payload):
    """Discard ambiguous same-filing duplicates. Keep reversions and the first source of each value."""
    groups = defaultdict(dict)
    for ns in ("us-gaap", "dei"):
        for concept, info in payload["facts"].get(ns, {}).items():
            for unit, rows in info["units"].items():
                for row in rows:
                    if row["form"] not in {"10-K", "10-Q", "10-K/A", "10-Q/A"}:
                        continue
                    key = (ns, concept, unit, row.get("start"), row["end"])
                    events = groups[key]
                    stamp = row["filed"], row["accn"]
                    previous = events.get(stamp, row)
                    events[stamp] = row if previous and previous["val"] == row["val"] else None
    result = {}
    for key, events in groups.items():
        ns, concept, unit, start, end = key
        info = payload["facts"][ns][concept]
        versions = []
        for stamp in sorted(events):
            row = events[stamp]
            if row is None or (versions and versions[-1]["val"] == row["val"]):
                continue
            versions.append({k: row.get(k) for k in ("val", "filed", "accn", "form", "fy", "fp")})
        if versions:
            ident = hashlib.sha256(json.dumps(key).encode()).hexdigest()[:32]
            result[ident] = dict(namespace=ns, concept=concept, label=info.get("label") or concept,
                                 unit=unit, start=start, end=end, versions=versions)
    return result


def graph(path):
    return SyncSelfGraph(store=SQLiteStore(str(path)), schema=SCHEMA,
                         resolver="exact", contradiction="supersede")


def build(payload, path):
    metrics = histories(payload)
    batches = defaultdict(list)
    for ident, metric in metrics.items():
        for index, row in enumerate(metric["versions"]):
            batches[row["filed"]].append((ident, index, row))
    clocks = {}
    for namespace in ("us-gaap", "dei"):
        for info in payload["facts"].get(namespace, {}).values():
            for rows in info["units"].values():
                for row in rows:
                    if row["form"] in {"10-K", "10-Q", "10-K/A", "10-Q/A"}:
                        batches.setdefault(row["filed"], [])
    with graph(path) as g:
        for filed in sorted(batches):
            entities, relations = [], []
            for ident, index, row in batches[filed]:
                source = {"type": "Metric", "name": ident}
                target = {"type": "Observation", "name": f"{ident}v{index}"}
                if index == 0:
                    entities.append(source)
                entities.append(target)
                relations.append(dict(from_entity=source, to_entity=target, type="HAS_VALUE",
                                      event_time=metrics[ident]["end"], properties=row))
            if relations:
                g.insert.facts({"entities": entities, "relations": relations})
            clocks[filed] = str(now())
    return dict(cik=int(payload["cik"]), name=payload["entityName"], metrics=metrics, clocks=clocks)


def load(ticker, *, predecessor=False):
    ticker = ticker.strip().upper()
    if not re.fullmatch(r"[A-Z0-9.-]{1,12}", ticker):
        raise ValueError("Invalid ticker")
    with _lock:
        CACHE.mkdir(parents=True, exist_ok=True)
        symbols = json.loads(fetch("https://www.sec.gov/files/company_tickers.json", CACHE / "tickers.json"))
        cik = next((int(r["cik_str"]) for r in symbols.values() if r["ticker"] == ticker), None)
        if not cik:
            raise ValueError(f"Unknown SEC ticker {ticker}")
        if predecessor:
            if ticker != "XOM":
                raise ValueError("No predecessor mapping")
            cik = 34088
        filename = f"CIK{cik:010}.json"
        raw = fetch("https://data.sec.gov/api/xbrl/companyfacts/" + filename, CACHE / filename)
        key = f"v1-{cik}-" + hashlib.sha256(raw).hexdigest()[:16]
        db, meta = CACHE / (key + ".sqlite"), CACHE / (key + ".json")
        if not (meta.exists() and db.exists()):
            tmp = CACHE / (uuid4().hex + ".sqlite")
            result = build(json.loads(raw), tmp)
            tmp.replace(db)
            scratch = tmp.with_suffix(".json")
            scratch.write_text(json.dumps(result), encoding="utf8")
            scratch.replace(meta)
        return dict(json.loads(meta.read_text(encoding="utf8")), db=db)


def snapshot(company, ids, filed):
    cutoff = max((d for d in company["clocks"] if d <= filed), default=None)
    if cutoff is None:
        return {}
    values = {}
    with graph(company["db"]) as g:
        for ident in ids:
            rows = g.neighbors("metric:" + ident, direction="out", types=["HAS_VALUE"],
                               as_of=company["metrics"][ident]["end"],
                               known_at=company["clocks"][cutoff]).relations
            if rows:
                values[ident] = rows[0].properties
    return values


def changes(ticker):
    company = load(ticker) if isinstance(ticker, str) else ticker
    result = []
    for metric in company["metrics"].values():
        versions = metric["versions"]
        if len(versions) < 2:
            continue
        first, last = versions[0], versions[-1]
        pct = 100 * (last["val"] - first["val"]) / abs(first["val"]) if first["val"] else None
        def link(row):
            accession = row["accn"].replace("-", "")
            return f"https://www.sec.gov/Archives/edgar/data/{company['cik']}/{accession}/"
        result.append(dict(metric, original=first, latest=last, percent=pct,
                           original_url=link(first), latest_url=link(last)))
    return sorted(result, key=lambda item: abs(item["percent"] or 0), reverse=True)
