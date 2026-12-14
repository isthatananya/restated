"""Spot-check 10 random loaded facts (seed 7) against the PDF page text, read back through SelfGraph.

For each: read the value from the graph (as_of = period end), find the raw label on the page, and
check the printed number appears on that page. Writes results/spotcheck_facts.jsonl.
"""

from __future__ import annotations

import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from selfgraph import SQLiteStore, SyncSelfGraph  # noqa: E402

from restated.answer import read_value  # noqa: E402
from restated.load import cm_id, label_key  # noqa: E402
from restated.schema import metric_key  # noqa: E402

DATA = ROOT / "data"


def fmt_variants(v: float) -> list[str]:
    a = abs(v)
    out = {f"{a:,.0f}", f"{a:,.1f}", f"{a:,.2f}", f"{a:.2f}", f"{a:g}"}
    return [s for s in out if s != "0"]


def main() -> None:
    facts = [json.loads(line) for line in open(DATA / "facts.jsonl")]
    kmap = json.load(open(DATA / "known_at_map.json"))
    loaded_docs = set(kmap["filing_order"])
    pages = {(p["doc_name"], p["page"]): p["text"] for p in map(json.loads, open(DATA / "pages.jsonl"))
             if p["is_statement"]}
    rng = random.Random(7)
    sample = rng.sample([f for f in facts if f["doc_name"] in loaded_docs], 10)
    rows = []
    with SyncSelfGraph(store=SQLiteStore(str(DATA / "graph.sqlite"))) as g:
        for f in sample:
            cid = cm_id(f["company"], label_key(f), f["period_type"])
            rel = read_value(g, cid, f["fiscal_period_end"], known_at=kmap["known_at"][f["doc_name"]])
            text = pages[(f["doc_name"], f["page"])]
            flat = re.sub(r"\s+", " ", text)
            num_on_page = any(s in flat for s in fmt_variants(f["value"]))
            label_on_page = f["metric_raw_label"][:25].lower() in flat.lower()
            i = flat.lower().find(f["metric_raw_label"][:25].lower())
            rows.append({
                "fact": f"{f['company']} {metric_key(f)} {f['period_type']} {f['fiscal_period_end']} = {f['value']:,} "
                        f"({f['scale']}) [{f['doc_name']} p{f['page']}]",
                "graph_value_known_at_filing": rel.properties.get("value") if rel else None,
                "graph_matches_fact": bool(rel) and rel.properties.get("value") == f["value"],
                "label_on_page": label_on_page, "number_on_page": num_on_page,
                "page_snippet": flat[max(0, i - 10): i + 160] if i >= 0 else "",
            })
    with open(ROOT / "results" / "spotcheck_facts.jsonl", "w") as fo:
        for r in rows:
            fo.write(json.dumps(r) + "\n")
    for r in rows:
        print(json.dumps(r))


if __name__ == "__main__":
    main()
