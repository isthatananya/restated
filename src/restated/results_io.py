"""Per-question results: full rows (with FinanceBench question/gold text) go to data/results_full/
(gitignored, CC BY-NC data); committed rows in results/ drop that text and keep financebench_id so
anyone can re-join with the dataset from scripts/00_download.py and re-grade."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATASET_FIELDS = {"question", "gold", "justification", "answer", "evidence"}


def write_results(name: str, rows: list[dict]) -> None:
    full = ROOT / "data" / "results_full"
    full.mkdir(parents=True, exist_ok=True)
    with open(full / name, "w") as f:
        for r in rows:
            f.write(json.dumps(r, default=str) + "\n")
    with open(ROOT / "results" / name, "w") as f:
        for r in rows:
            f.write(json.dumps({k: v for k, v in r.items() if k not in DATASET_FIELDS}, default=str) + "\n")


def read_full(name: str) -> list[dict]:
    """Full rows when the local dataset run exists, else the committed rows (enough for every rescoring step)."""
    p = ROOT / "data" / "results_full" / name
    return [json.loads(line) for line in open(p if p.exists() else ROOT / "results" / name)]
