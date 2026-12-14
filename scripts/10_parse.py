"""Parse every downloaded PDF into data/pages.jsonl and verify page indexing against evidence."""

from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from restated.parse import parse_pdf, squash  # noqa: E402

DATA = ROOT / "data"


def _one(path: Path) -> list[dict]:
    return parse_pdf(str(path), path.stem)


def main() -> None:
    pdfs = sorted((DATA / "pdfs").glob("*.pdf"))
    with ProcessPoolExecutor(max_workers=6) as ex:
        all_pages = [p for pages in ex.map(_one, pdfs) for p in pages]
    with open(DATA / "pages.jsonl", "w") as f:
        for p in all_pages:
            f.write(json.dumps(p) + "\n")
    n_stmt = sum(p["is_statement"] for p in all_pages)
    print(f"docs={len(pdfs)} pages={len(all_pages)} statement_pages={n_stmt}")

    # Verify evidence_page_num indexing: does the evidence text land on page n (0-idx) or n+1?
    by_key = {(p["doc_name"], p["page"]): squash(p["text"]) for p in all_pages}
    qs = [json.loads(line) for line in open(DATA / "questions.jsonl")]
    hits = {"page==num": 0, "page==num+1": 0, "neither": 0}
    ev_stmt = {"flagged": 0, "not_flagged": 0}
    stmt_keys = {(p["doc_name"], p["page"]) for p in all_pages if p["is_statement"]}
    for q in qs:
        for ev in q["evidence"]:
            snippet = squash(ev["evidence_text"])[:120]
            n = ev["evidence_page_num"]
            d = ev.get("doc_name", q["doc_name"])
            if snippet and snippet in by_key.get((d, n), ""):
                hits["page==num"] += 1
            elif snippet and snippet in by_key.get((d, n + 1), ""):
                hits["page==num+1"] += 1
                ev_stmt["flagged" if (d, n + 1) in stmt_keys else "not_flagged"] += 1
            else:
                hits["neither"] += 1
    print(f"evidence page indexing check: {hits}")
    print(f"evidence pages flagged as statement (of those located 0-indexed): {ev_stmt}")


if __name__ == "__main__":
    main()
