"""Extract statement facts from is_statement pages -> data/facts.jsonl.

Only parser-flagged statement pages. Gold evidence pages are NOT added (PRD 7.3 suggests it, but
choosing pages by gold evidence would leak test labels into the Restated arm; see STATUS.md).
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from restated.extract import extract_page  # noqa: E402
from restated.llm import BudgetExceeded, LLMClient  # noqa: E402

DATA = ROOT / "data"


def main() -> None:
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else None
    info = {json.loads(line)["doc_name"]: json.loads(line) for line in open(DATA / "doc_info.jsonl")}
    pages = [p for p in map(json.loads, open(DATA / "pages.jsonl")) if p["is_statement"]]
    pages = pages[:limit] if limit else pages
    llm = LLMClient()
    print(f"statement pages: {len(pages)}; spent so far ${llm.total_spent:.4f}", flush=True)

    def run(p):
        try:
            return extract_page(llm, info[p["doc_name"]]["company"], p["doc_name"], p["page"], p["text"])
        except BudgetExceeded as e:
            return [], {"budget": str(e)}
        except Exception as e:  # noqa: BLE001 -- log and continue; counted below
            return [], {"error": f"{type(e).__name__}: {e}"[:200]}

    with ThreadPoolExecutor(max_workers=8) as ex:
        results = list(ex.map(run, pages))
    facts = [f for rows, _ in results for f in rows]
    stats = Counter()
    errors = []
    for _, s in results:
        stats["raw_rows"] += s.get("raw_rows", 0)
        stats["dropped"] += s.get("dropped", 0)
        if "error" in s or "budget" in s:
            errors.append(s.get("error") or s.get("budget"))
    with open(DATA / "facts.jsonl", "w") as f:
        for r in facts:
            f.write(json.dumps(r) + "\n")
    summary = {
        "pages": len(pages), "page_errors": len(errors), "error_examples": errors[:3],
        "facts": len(facts), "raw_rows": stats["raw_rows"], "dropped_non_numeric": stats["dropped"],
        "drop_rate_pct": round(100 * stats["dropped"] / max(1, stats["raw_rows"]), 2),
        "mapped_pct": round(100 * sum(f["metric"] != "OTHER" for f in facts) / max(1, len(facts)), 1),
        "by_period_type": dict(Counter(f["period_type"] for f in facts)),
        "docs_with_facts": len({f["doc_name"] for f in facts}),
        "llm": llm.summary(),
    }
    (ROOT / "results").mkdir(exist_ok=True)
    with open(ROOT / "results" / "extract_summary.json", "w") as f:
        json.dump(summary, f, indent=2)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
