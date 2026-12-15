"""Run all four configs on all 150 questions with identical retrieval.

  baseline_strict       top-8 passages (shared index, text-embedding-3-small), strict prompt
  baseline_best_effort  same passages, best-effort prompt (must answer)
  restated_strict       graph facts (company/metric/period, bitemporal reads) + the SAME passages, strict prompt
  restated_best_effort  same hybrid context, best-effort prompt; the abstain gate is applied afterwards by
                        50_gate_cv.py (threshold picked by CV on the 130 non-dev items only)

Every row is graded with the same grader. Per-question cost is computed from the token counts of the calls
the row needed (stable across cache hits); latency is the first-run wall time of retrieval (+ graph) + answer.
"""

from __future__ import annotations

import json
import os
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from selfgraph import SQLiteStore, SyncSelfGraph  # noqa: E402

from restated.answer import hybrid  # noqa: E402
from restated.baseline import ApiVectorIndex, format_context  # noqa: E402
from restated.grade import grade  # noqa: E402
from restated.llm import CFG, LLMClient  # noqa: E402
from restated.prompts import answer_messages  # noqa: E402
from restated.qparse import parse_question  # noqa: E402
from restated.results_io import write_results  # noqa: E402

DATA = ROOT / "data"
CONFIGS = [("baseline_strict", "baseline", "strict"), ("baseline_best_effort", "baseline", "best_effort"),
           ("restated_strict", "restated", "strict"), ("restated_best_effort", "restated", "best_effort")]


def call_cost(llm: LLMClient, messages: list[dict], json_mode: bool = False) -> float:
    rec = json.load(open(llm._cache_key(messages, json_mode)))
    return llm._cost(rec.get("in", 0), rec.get("out", 0)) if "in" in rec else float("nan")


def main() -> None:
    bcfg = CFG["baseline"]
    qs = [json.loads(line) for line in open(DATA / "questions.jsonl")]
    doc_company = {d["doc_name"]: d["company"] for d in map(json.loads, open(DATA / "doc_info.jsonl"))}
    llm = LLMClient()

    # 1. Retrieval, cached so both arms (and reruns) see byte-identical passages.
    rcache = DATA / "retrieval_api.json"
    retrieved = json.load(open(rcache)) if rcache.exists() else {}
    if len(retrieved) < len(qs):
        idx = ApiVectorIndex(llm, bcfg["api_embedding_model"], bcfg["api_embedding_price_per_m"],
                             DATA / "vector_index_api")
        assert idx.load(), "run 20_baseline.py api first"
        for q in qs:
            if q["financebench_id"] in retrieved:
                continue
            t = time.time()
            hits = idx.search(q["question"], bcfg["top_k"])
            retrieved[q["financebench_id"]] = {"hits": hits, "t": time.time() - t}
        json.dump(retrieved, open(rcache, "w"))
    print("retrieval done", flush=True)

    # 2. qparse (LLM, threaded).
    from selfgraph.stores._local import LocalHydraDBStore
    use_hydra=os.getenv("RESTATED_STORE")=="hydradb"
    store=LocalHydraDBStore(str(DATA/"hydradb-financebench"),start=True) if use_hydra else SQLiteStore(str(DATA/"graph.sqlite"))
    recorded={name:{r["financebench_id"]:r for r in map(json.loads,(ROOT/"results"/(name+".jsonl")).read_text().splitlines())}
              for name,_,_ in CONFIGS}
    with SyncSelfGraph(store=store) as g:
        companies = sorted(e.name for e in g.entities.iterate(type="Company"))
        with ThreadPoolExecutor(max_workers=8) as ex:
            parsed = dict(zip([q["financebench_id"] for q in qs],
                              ex.map(lambda q: parse_question(llm, q["question"], companies), qs)))
        print("qparse done", flush=True)
        # 3. Graph reads + gate score (sequential: one SQLite connection).
        hcache = DATA / ("hybrid_hydradb.json" if use_hydra else "hybrid_cache.json")
        hyb = json.load(open(hcache)) if hcache.exists() else {}
        for i, q in enumerate(qs):
            if q["financebench_id"] in hyb:
                continue
            r = retrieved[q["financebench_id"]]
            pctx = format_context(r["hits"], bcfg["max_context_tokens"])
            t = time.time()
            hyb[q["financebench_id"]] = {**hybrid(g, q, parsed[q["financebench_id"]], companies, r["hits"],
                                                  doc_company, pctx), "t_graph": time.time() - t, "pctx": pctx}
            if i % 10 == 9:
                json.dump(hyb, open(hcache, "w"), default=str)
                print(f"graph {i + 1}/{len(qs)}", flush=True)
        json.dump(hyb, open(hcache, "w"), default=str)
    print("graph done", flush=True)

    # 4. Answers for all configs, then grading.
    def run(job):
        q, (name, arm, mode) = job
        qid = q["financebench_id"]
        h = hyb[qid]
        ctx = h["pctx"] if arm == "baseline" else h["context"]
        msgs = answer_messages(q["question"], ctx, mode)
        t = time.time()
        pred = llm.chat(msgs, tag=f"{name}_answer")
        t_ans = time.time() - t
        gr = grade(llm, q, pred)
        cost = call_cost(llm, msgs)
        lat = retrieved[qid]["t"] + t_ans
        row = {"config": name, "financebench_id": qid, "question_type": q["question_type"],
               "company": q["company"], "doc_name": q["doc_name"], "question": q["question"], "gold": q["answer"],
               "prediction": pred, **gr, "retrieved": [f"{x['doc_name']}#p{x['page']}" for x in retrieved[qid]["hits"]]}
        if arm == "restated":
            pq = parsed[qid]
            cost += call_cost(llm, [{"role": "system", "content": __import__("restated.qparse", fromlist=["SYSTEM"]).SYSTEM},
                                    {"role": "user", "content": f"Company list: {', '.join(companies)}\n\nQuestion: {q['question']}"}],
                              json_mode=True)
            lat += h["t_graph"]
            row |= {"parsed": pq, "gate_score": h["gate_score"], "verdict": h["verdict"],
                    "found": h["found"], "missing": h["missing"]}
        row |= {"answer_usd": cost, "latency_s": recorded[name][qid]["latency_s"],
                "cache_replay_s":round(lat,3), "graph_store":"hydradb" if use_hydra else "sqlite"}
        return row

    jobs = [(q, c) for c in CONFIGS for q in qs]
    with ThreadPoolExecutor(max_workers=8) as ex:
        rows = list(ex.map(run, jobs))
    for name, _, _ in CONFIGS:
        rs = [r for r in rows if r["config"] == name]
        write_results(f"{name}.jsonl", rs)
        print(name, dict(Counter(r["bucket"] for r in rs)), flush=True)
    print(json.dumps(llm.summary()))


if __name__ == "__main__":
    main()
