"""Vector RAG baseline on all 150 FinanceBench questions: retrieve, answer, grade.

Usage: 20_baseline.py [bge|api]  (bge = BAAI/bge-small-en-v1.5 on CPU; api = text-embedding-3-small via router)

Writes results/baseline.jsonl (one row per question) and results/baseline_summary.json.
"""

from __future__ import annotations

import json
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from restated.baseline import ApiVectorIndex, VectorIndex, chunk_pages, format_context  # noqa: E402
from restated.grade import grade  # noqa: E402
from restated.llm import CFG, LLMClient  # noqa: E402
from restated.prompts import answer_messages  # noqa: E402
from restated.results_io import write_results  # noqa: E402

DATA = ROOT / "data"
RES = ROOT / "results"


def summarize(rows: list[dict]) -> dict:
    def table(rs):
        c = Counter(r["bucket"] for r in rs)
        n = len(rs)
        return {"n": n, **{b: c.get(b, 0) for b in ("correct", "incorrect", "refused")},
                **{f"{b}_pct": round(100 * c.get(b, 0) / n, 1) for b in ("correct", "incorrect", "refused")}}
    by_type = defaultdict(list)
    for r in rows:
        by_type[r["question_type"]].append(r)
    lat = sorted(r["latency_s"] for r in rows)
    return {"all": table(rows), "by_type": {k: table(v) for k, v in sorted(by_type.items())},
            "p50_latency_s": round(lat[len(lat) // 2], 2),
            "usd_per_q_answer": round(sum(r["answer_usd"] for r in rows) / len(rows), 5)}


def main() -> None:
    bcfg = CFG["baseline"]
    emb = sys.argv[1] if len(sys.argv) > 1 else "bge"
    llm = LLMClient()
    if emb == "api":
        idx = ApiVectorIndex(llm, bcfg["api_embedding_model"], bcfg["api_embedding_price_per_m"],
                             DATA / "vector_index_api")
    else:
        idx = VectorIndex(bcfg["embedding_model"], DATA / "vector_index")
    if not idx.load():
        pages = [json.loads(line) for line in open(DATA / "pages.jsonl")]
        chunks = chunk_pages(pages, CFG["chunk"]["tokens"], CFG["chunk"]["overlap"])
        print(f"building shared index over {len(chunks)} chunks", flush=True)
        t = time.time()
        idx.build(chunks)
        print(f"index built in {time.time() - t:.0f}s", flush=True)
    qs = [json.loads(line) for line in open(DATA / "questions.jsonl")]

    # Retrieval is CPU-bound and sequential; LLM calls run in a thread pool.
    retrieved = {}
    for q in qs:
        t = time.time()
        hits = idx.search(q["question"], bcfg["top_k"])
        retrieved[q["financebench_id"]] = (hits, time.time() - t)

    def run(q: dict) -> dict:
        hits, t_ret = retrieved[q["financebench_id"]]
        ctx = format_context(hits, bcfg["max_context_tokens"])
        before = llm.spent
        t = time.time()
        pred = llm.chat(answer_messages(q["question"], ctx), tag="baseline_answer")
        lat = t_ret + (time.time() - t)
        ans_usd = llm.spent - before  # approx under threads; ledger has exact totals
        g = grade(llm, q, pred)
        return {
            "financebench_id": q["financebench_id"], "question_type": q["question_type"],
            "company": q["company"], "doc_name": q["doc_name"], "question": q["question"],
            "gold": q["answer"], "prediction": pred, **g,
            "retrieved": [f"{h['doc_name']}#p{h['page']}" for h in hits],
            "retrieved_right_doc": any(h["doc_name"] == q["doc_name"] for h in hits),
            "latency_s": round(lat, 3), "answer_usd": ans_usd,
        }

    with ThreadPoolExecutor(max_workers=8) as ex:
        rows = list(ex.map(run, qs))
    RES.mkdir(exist_ok=True)
    write_results(f"baseline_{emb}.jsonl", rows)
    s = summarize(rows)
    s["right_doc_in_topk_pct"] = round(100 * sum(r["retrieved_right_doc"] for r in rows) / len(rows), 1)
    s["grade_method"] = dict(Counter(r["method"] for r in rows))
    s["embeddings"] = emb
    s["llm"] = llm.summary()
    with open(RES / f"baseline_{emb}_summary.json", "w") as f:
        json.dump(s, f, indent=2)
    print(json.dumps(s, indent=2))


if __name__ == "__main__":
    main()
