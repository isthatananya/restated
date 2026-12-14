"""Error taxonomy on baseline best-effort errors (up to 30, seeded sample if more).

  propose : rule signals + an LLM proposal per error -> data/taxonomy_proposals.json (for manual review)
  finalize: merge the hand-reviewed labels in results/error_taxonomy_labels.json -> results/error_taxonomy.json

Categories: wrong_company, wrong_year (right company and metric, wrong fiscal period), wrong_metric,
calc_error (right inputs, wrong arithmetic/rounding/formula), retrieval_miss (needed evidence not in the
top-8 and the model guessed), other (judgment/narrative disagreement).
"""

from __future__ import annotations

import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from restated.llm import LLMClient, parse_json  # noqa: E402
from restated.results_io import read_full  # noqa: E402

DATA, RES = ROOT / "data", ROOT / "results"
CATS = ["wrong_company", "wrong_year", "wrong_metric", "calc_error", "retrieval_miss", "other"]
SYSTEM = f"""Classify why a RAG system's answer to a finance question is wrong. Output JSON
{{"category": one of {CATS}, "reason": "<one line>"}}.
- wrong_company: it used numbers or text from a different company.
- wrong_year: right company and line item but a different fiscal period (e.g. prior-year column, other filing year).
- wrong_metric: right company and period but the wrong line item.
- calc_error: the right inputs but wrong arithmetic, formula, sign or rounding.
- retrieval_miss: the needed evidence was not in the retrieved context and the answer is a guess from unrelated text.
- other: judgment or narrative disagreement with the gold answer.
Use the retrieval facts given (whether the gold evidence page was retrieved, which docs were cited)."""


def propose() -> None:
    rows = [r for r in read_full("baseline_best_effort.jsonl") if r["bucket"] == "incorrect"]
    rng = random.Random(11)
    rows = sorted(rows, key=lambda r: r["financebench_id"])
    sample = rng.sample(rows, min(30, len(rows)))
    qs = {q["financebench_id"]: q for q in map(json.loads, open(DATA / "questions.jsonl"))}
    hits = json.load(open(DATA / "retrieval_api.json"))
    llm = LLMClient()
    out = []
    for r in sample:
        q = qs[r["financebench_id"]]
        gold_pages = {f"{e.get('doc_name', q['doc_name'])}#p{e['evidence_page_num'] + 1}" for e in q["evidence"]}
        retrieved = [f"{h['doc_name']}#p{h['page']}" for h in hits[r["financebench_id"]]["hits"]]
        cited = sorted(set(re.findall(r"\[([A-Za-z0-9_\-]+) p\.(\d+)\]", r["prediction"])))
        cited = [f"{d}#p{p}" for d, p in cited]
        sig = {"gold_doc": q["doc_name"], "gold_pages": sorted(gold_pages),
               "gold_page_retrieved": bool(gold_pages & set(retrieved)),
               "gold_doc_retrieved": any(x.startswith(q["doc_name"] + "#") for x in retrieved),
               "retrieved_docs": sorted({x.split("#")[0] for x in retrieved}), "cited": cited,
               "cited_other_company_doc": any(not c.split("_")[0].lower().startswith(q["doc_name"].split("_")[0].lower()[:5]) for c in cited),
               "cited_same_company_other_doc": any(c.split("#")[0] != q["doc_name"] and c.split("_")[0] == q["doc_name"].split("_")[0] for c in cited)}
        user = (f"Question: {q['question']}\nGold answer: {q['answer']}\nGold justification: {q.get('justification') or ''}\n"
                f"Retrieval facts: {json.dumps(sig)}\n\nSystem answer:\n{r['prediction'][-1500:]}")
        p = parse_json(llm.chat([{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}],
                                max_tokens=150, tag="taxonomy", json_mode=True)) or {}
        out.append({"financebench_id": r["financebench_id"], "question": q["question"], "gold": q["answer"],
                    "final": r["prediction"].split("Final answer:")[-1].strip()[:200], **sig,
                    "llm_category": p.get("category"), "llm_reason": p.get("reason")})
    json.dump(out, open(DATA / "taxonomy_proposals.json", "w"), indent=1)
    print(len(rows), "errors;", len(out), "sampled;", Counter(o["llm_category"] for o in out))


def finalize() -> None:
    props = {p["financebench_id"]: p for p in json.load(open(DATA / "taxonomy_proposals.json"))}
    labels = json.load(open(RES / "error_taxonomy_labels.json"))
    rows = []
    for fid, lab in labels["labels"].items():
        p = props[fid]
        rows.append({"financebench_id": fid, "final_category": lab["category"], "note": lab.get("note", ""),
                     "llm_category": p["llm_category"], "gold_page_retrieved": p["gold_page_retrieved"],
                     "gold_doc_retrieved": p["gold_doc_retrieved"], "cited": p["cited"]})
    c = Counter(r["final_category"] for r in rows)
    agree = sum(r["final_category"] == r["llm_category"] for r in rows)
    summ = {"n": len(rows), "counts": dict(c), "llm_proposal_agreement_with_review": f"{agree}/{len(rows)}",
            "population": labels.get("population"), "rows": rows}
    json.dump(summ, open(RES / "error_taxonomy.json", "w"), indent=1)
    print(json.dumps({k: v for k, v in summ.items() if k != "rows"}, indent=1))


if __name__ == "__main__":
    {"propose": propose, "finalize": finalize}[sys.argv[1]]()
