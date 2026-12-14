"""Abstain-gate threshold by stratified 5-fold CV on the 130 non-dev items only.

Rule: refuse when signal < threshold. Three gate signals, declared before selection:
  coverage : fraction of needed (metric, period) facts found in the graph (or company-passage match if none needed)
  verdict  : check_answerable(terms=[company, metrics]) -> answerable 1.0, uncertain 0.6, partial 0.3, not 0.0
  coverage_nohedge : coverage, halved when the best-effort answer states uncertainty (hedge regex below)
(signal, threshold) is chosen jointly on the training folds. Objective (declared before looking at results):
maximize correct - incorrect; ties go to the lower threshold (answer more), then to the listed signal order.
- Each of the 130 untouched items gets the threshold chosen on the other 4 folds (held-out predictions).
- The 20 dev (smoke) items get the threshold chosen on all 130 (they never inform the choice).
Writes restated_best_effort_gate.jsonl (via results_io) and results/gate_cv.json (choices + full curve).
"""

from __future__ import annotations

import json
import re
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from restated.results_io import read_full, write_results  # noqa: E402

RES = ROOT / "results"


HEDGE = re.compile(r"unsure|uncertain|not (explicitly )?(provided|available|stated|given)|assum|estimate|unclear|"
                   r"cannot be (determined|confirmed)|lack|insufficient|not specified", re.I)
VSCORE = {"answerable": 1.0, "uncertain": 0.6, "partial": 0.3, "not_answerable": 0.0}
SIGNALS = ["coverage", "verdict", "coverage_nohedge"]


def add_signals(r):
    hedge = bool(HEDGE.search(r["prediction"]))
    r["sig"] = {"coverage": r["gate_score"], "verdict": VSCORE.get(r["verdict"], 0.0),
                "coverage_nohedge": r["gate_score"] * (0.5 if hedge else 1.0)}
    r["hedged"] = hedge
    return r


def outcome(rows, sig, thr):
    c = Counter("refused" if r["sig"][sig] < thr else r["bucket"] for r in rows)
    return {b: c.get(b, 0) for b in ("correct", "incorrect", "refused")}


def pick(rows, cands):
    best = None
    for sig in SIGNALS:
        for t in cands[sig]:  # ascending, so ties keep the lower threshold
            o = outcome(rows, sig, t)
            s = o["correct"] - o["incorrect"]
            if best is None or s > best[0]:
                best = (s, sig, t)
    return best[1], best[2]


def main() -> None:
    rows = [add_signals(r) for r in read_full("restated_best_effort.jsonl")]
    dev = {json.loads(line)["financebench_id"] for line in open(RES / "restated_smoke20.jsonl")}
    test = [r for r in rows if r["financebench_id"] not in dev]
    devrows = [r for r in rows if r["financebench_id"] in dev]
    cands = {sg: sorted({0.0} | {r["sig"][sg] for r in rows} | {1.01}) for sg in SIGNALS}

    # Stratified folds by question_type (seed 0).
    rng = random.Random(0)
    by_t = defaultdict(list)
    for r in test:
        by_t[r["question_type"]].append(r)
    fold_of = {}
    for t in sorted(by_t):
        items = sorted(by_t[t], key=lambda r: r["financebench_id"])
        rng.shuffle(items)
        for i, r in enumerate(items):
            fold_of[r["financebench_id"]] = i % 5
    thr_of, fold_thr = {}, {}
    for k in range(5):
        train = [r for r in test if fold_of[r["financebench_id"]] != k]
        fold_thr[k] = pick(train, cands)
        for r in test:
            if fold_of[r["financebench_id"]] == k:
                thr_of[r["financebench_id"]] = fold_thr[k]
    thr_all130 = pick(test, cands)
    for r in devrows:
        thr_of[r["financebench_id"]] = thr_all130

    out = []
    for r in rows:
        sig, thr = thr_of[r["financebench_id"]]
        gated = r["sig"][sig] < thr
        out.append({**r, "config": "restated_best_effort_gate", "gate_signal": sig, "threshold": thr,
                    "refused_by_gate": gated,
                    "bucket_ungated": r["bucket"], "bucket": "refused" if gated else r["bucket"]})
    write_results("restated_best_effort_gate.jsonl", out)
    curve = [{"signal": sg, "threshold": t, **outcome(test, sg, t)} for sg in SIGNALS for t in cands[sg]]
    summary = {"objective": "max correct - incorrect on training folds; refuse if gate_score < threshold",
               "fold_thresholds": fold_thr, "threshold_all130_for_dev20": thr_all130,
               "curve_130_in_sample_descriptive_only": curve,
               "gate_refusals": sum(r["refused_by_gate"] for r in out),
               "gated_items_that_were_incorrect_ungated": sum(r["refused_by_gate"] and r["bucket_ungated"] == "incorrect" for r in out),
               "gated_items_that_were_correct_ungated": sum(r["refused_by_gate"] and r["bucket_ungated"] == "correct" for r in out)}
    json.dump(summary, open(RES / "gate_cv.json", "w"), indent=2)
    print(json.dumps({k: v for k, v in summary.items() if k != "curve_130_in_sample_descriptive_only"}, indent=2))
    for c in curve:
        print(c)


if __name__ == "__main__":
    main()
