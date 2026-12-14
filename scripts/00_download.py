"""Download FinanceBench open sample (150 questions) and only the PDFs they reference.

FinanceBench is CC BY-NC 4.0: data lands in data/ (gitignored) and is never committed.
"""

from __future__ import annotations

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
PDFS = DATA / "pdfs"
GH_RAW = "https://raw.githubusercontent.com/patronus-ai/financebench/main"
HF_URL = "https://huggingface.co/datasets/PatronusAI/financebench/resolve/main/financebench_merged.jsonl"
EXPECTED = {
    "financebench_id", "company", "doc_name", "question_type", "question_reasoning", "question",
    "answer", "justification", "evidence", "doc_period", "doc_type", "gics_sector",
}


def get_jsonl(url: str) -> list[dict]:
    r = requests.get(url, timeout=60)
    r.raise_for_status()
    return [json.loads(line) for line in r.text.splitlines() if line.strip()]


def fetch_pdf(doc: str) -> tuple[str, str]:
    out = PDFS / f"{doc}.pdf"
    if out.exists() and out.stat().st_size > 10_000:
        return doc, "cached"
    url = f"{GH_RAW}/pdfs/{doc}.pdf"
    for attempt in range(3):
        try:
            r = requests.get(url, timeout=120)
            if r.status_code == 200 and r.content[:4] == b"%PDF":
                out.write_bytes(r.content)
                return doc, "ok"
            last = f"http {r.status_code}"
        except requests.RequestException as e:  # retry
            last = type(e).__name__
    return doc, f"FAILED {last}"


def main() -> None:
    PDFS.mkdir(parents=True, exist_ok=True)
    try:
        rows = get_jsonl(HF_URL)
        src = "hf"
    except Exception as e:  # noqa: BLE001
        print(f"HF failed ({e}); falling back to GitHub jsonl", file=sys.stderr)
        rows = get_jsonl(f"{GH_RAW}/data/financebench_open_source.jsonl")
        src = "github"
    cols = set(rows[0].keys())
    print(f"source={src} rows={len(rows)}")
    print(f"missing expected cols: {sorted(EXPECTED - cols)}; extra cols: {sorted(cols - EXPECTED)}")
    assert len(rows) == 150, f"expected 150 questions, got {len(rows)}"
    with open(DATA / "questions.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")

    docinfo = get_jsonl(f"{GH_RAW}/data/financebench_document_information.jsonl")
    with open(DATA / "doc_info.jsonl", "w") as f:
        for r in docinfo:
            f.write(json.dumps(r) + "\n")

    docs = sorted({r["doc_name"] for r in rows})
    print(f"unique referenced docs: {len(docs)}")
    with ThreadPoolExecutor(max_workers=8) as ex:
        results = list(ex.map(fetch_pdf, docs))
    failed = [d for d, s in results if s.startswith("FAILED")]
    print(f"pdfs ok={len(docs) - len(failed)} failed={len(failed)} {failed}")
    total = sum(p.stat().st_size for p in PDFS.glob("*.pdf")) / 1e6
    print(f"pdf bytes on disk: {total:.1f} MB")


if __name__ == "__main__":
    main()
