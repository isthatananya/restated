"""Run the Restated arm. `--smoke N` runs a seeded, type-stratified sample of N questions only.

Gate threshold comes from configs/default.yaml (answer.gate_threshold). Until 50_gate_cv.py picks
it on held-out folds, the smoke test uses the untuned placeholder; smoke numbers are NOT results.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from selfgraph import SQLiteStore, SyncSelfGraph  # noqa: E402

from restated.answer import answer  # noqa: E402
from restated.grade import grade  # noqa: E402
from restated.llm import CFG, LLMClient  # noqa: E402
from restated.qparse import parse_question  # noqa: E402

DATA = ROOT / "data"
RES = ROOT / "results"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", type=int, default=0)
    args = ap.parse_args()
    qs = [json.loads(line) for line in open(DATA / "questions.jsonl")]
    if args.smoke:
        rng = random.Random(2026)
        by_t = defaultdict(list)
        for q in qs:
            by_t[q["question_type"]].append(q)
        per = -(-args.smoke // len(by_t))
        qs = [q for t in sorted(by_t) for q in rng.sample(by_t[t], per)][: args.smoke]
    thr = float(CFG["answer"]["gate_threshold"])
    llm = LLMClient()
    rows = []
    with SyncSelfGraph(store=SQLiteStore(str(DATA / "graph.sqlite"))) as g:
        companies = sorted(e.name for e in g.entities.iterate(type="Company"))
        for q in qs:
            t = time.time()
            parsed = parse_question(llm, q["question"], companies)
            out = answer(llm, g, q, parsed, companies, thr)
            out["latency_s"] = round(time.time() - t, 3)
            gr = grade(llm, q, out["prediction"])
            rows.append({"financebench_id": q["financebench_id"], "question_type": q["question_type"],
                         "question": q["question"], "gold": q["answer"], **out, **gr})
    name = f"restated_smoke{args.smoke}.jsonl" if args.smoke else "restated.jsonl"
    with open(RES / name, "w") as f:
        for r in rows:
            f.write(json.dumps(r, default=str) + "\n")
    c = Counter(r["bucket"] for r in rows)
    print(json.dumps({"n": len(rows), "threshold_placeholder": thr, "buckets": dict(c),
                      "gate_refusals": sum(r["refused_by_gate"] for r in rows),
                      "verdicts": dict(Counter(r["verdict"] for r in rows)),
                      "kinds": dict(Counter(r["parsed"].get("kind") for r in rows)),
                      "llm": llm.summary()}, indent=2))


if __name__ == "__main__":
    main()
