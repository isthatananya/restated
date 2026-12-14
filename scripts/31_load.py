"""Load data/facts.jsonl into SelfGraph (SQLiteStore data/graph.sqlite), filings in filing-date order.

Writes data/known_at_map.json: doc_name -> write clock right after that filing's insert, the
known_at to use for "as known when this filing was published" (selfgraph cannot backdate known_at).
"""

from __future__ import annotations

import json
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from selfgraph import SQLiteStore, SyncSelfGraph  # noqa: E402
from selfgraph._serde import now  # noqa: E402,PLC2701 -- same monotonic clock that stamps created_at

from restated.load import assign_keys, filing_facts  # noqa: E402
from restated.schema import SCHEMA  # noqa: E402

DATA = ROOT / "data"


def main() -> None:
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else None
    db = DATA / "graph.sqlite"
    for p in DATA.glob("graph.sqlite*"):
        p.unlink()
    filings = json.load(open(DATA / "filings.json"))
    by_doc = defaultdict(list)
    known_at, stats, warns = {}, Counter(), Counter()
    for f in map(json.loads, open(DATA / "facts.jsonl")):
        # A filing cannot report a period that ends after it was filed (maturity schedules etc.).
        if f["fiscal_period_end"] > filings[f["doc_name"]]["filing_date"]:
            stats["dropped_future_period"] += 1
            continue
        by_doc[f["doc_name"]].append(f)
    order = sorted(by_doc, key=lambda d: (filings[d]["filing_date"], d))[:limit]
    t0 = time.time()
    with SyncSelfGraph(store=SQLiteStore(str(db)), schema=SCHEMA, contradiction="supersede",
                       resolver="exact") as g:  # deterministic ids; default fuzzy resolver merged 207 entities
        for doc in order:
            keyed, st = assign_keys(by_doc[doc])
            stats["facts_in"] += len(by_doc[doc])
            stats["facts_loaded"] += len(keyed)
            stats["vocab_keyed"] += sum(len(k) > 1 or k[0] == f["metric"] for f, k in keyed)
            stats["label_dupes_dropped"] += st["label_dupes"]
            stats["vocab_conflicts_resolved"] += st["vocab_conflicts"]
            res = g.insert.facts(filing_facts(doc, filings[doc], keyed))
            for w in res.warnings:
                warns[w.code] += 1
            known_at[doc] = now().isoformat()
        ns = g.namespaces()
    with open(DATA / "known_at_map.json", "w") as f:
        json.dump({"filing_order": order, "known_at": known_at,
                   "filing_date": {d: filings[d]["filing_date"] for d in order}}, f, indent=1)
    summary = {"filings_loaded": len(order), **stats, "warnings": dict(warns),
               "load_seconds": round(time.time() - t0, 1), "namespaces": [str(n) for n in ns]}
    with open(ROOT / "results" / "load_summary.json", "w") as f:
        json.dump(summary, f, indent=2)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
