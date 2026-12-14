"""Three-bucket grader: correct / incorrect / refused (FinanceBench paper buckets).

1. Refusal: the final answer line declines (regex), else
2. Numeric fast path: gold is a short numeric answer and the final answer's first number matches
   within 1% relative or after rounding to gold precision, with unit rescaling (x1e3, x1e6, x1e9,
   and x100 for percent vs ratio). A match is graded correct without an LLM.
3. Everything else goes to the LLM grader (same model, temperature 0), identical for both arms.
"""

from __future__ import annotations

import re

from .llm import LLMClient, parse_json
from .prompts import REFUSAL, grade_messages

_REFUSE_PAT = re.compile(
    r"cannot answer|can't answer|unable to (answer|determine)|not (available|provided|present|included) in the (provided )?context|insufficient (information|data)",
    re.I,
)
_NUM = re.compile(r"-?\(?\$?\s?\d[\d,]*\.?\d*\)?")


def final_line(pred: str) -> str:
    m = re.findall(r"final answer:\s*(.+)", pred, re.I)
    return m[-1].strip() if m else pred.strip().splitlines()[-1] if pred.strip() else ""


def is_refusal(pred: str) -> bool:
    fl = final_line(pred)
    return REFUSAL.lower() in pred.lower() and len(pred) < 400 or bool(_REFUSE_PAT.search(fl))


def numbers(text: str) -> list[float]:
    out = []
    for m in _NUM.finditer(text):
        raw = m.group(0)
        neg = raw.startswith("-") or (raw.startswith("(") and raw.endswith(")"))
        s = re.sub(r"[^\d.]", "", raw)
        if not s or s == ".":
            continue
        try:
            v = float(s)
        except ValueError:
            continue
        out.append(-v if neg else v)
    return out


def gold_is_numeric(gold: str) -> bool:
    g = gold.strip()
    return len(g) <= 30 and bool(numbers(g)) and len(re.sub(r"[\d\s$%,.()\-]|usd|million|billion|x|times", "", g.lower())) <= 6


def _decimals(gold: str) -> int:
    m = re.search(r"\d+\.(\d+)", gold)
    return len(m.group(1)) if m else 0


def numeric_match(gold: str, pred_final: str) -> bool:
    gnums, pnums = numbers(gold), numbers(pred_final)
    if not gnums or not pnums:
        return False
    g, p = gnums[0], pnums[0]
    dec = _decimals(gold)
    for scale in (1, 1e3, 1e-3, 1e6, 1e-6, 1e9, 1e-9, 100, 0.01):
        q = p * scale
        if g == 0:
            if abs(q) < 1e-9:
                return True
            continue
        if abs(q - g) / abs(g) <= 0.01 or round(q, dec) == round(g, dec):
            return True
    return False


def grade(llm: LLMClient, q: dict, pred: str) -> dict:
    if not pred or is_refusal(pred):
        return {"bucket": "refused", "reason": "refusal detected", "method": "rule"}
    fl = final_line(pred)
    if gold_is_numeric(q["answer"]) and numeric_match(q["answer"], fl):
        return {"bucket": "correct", "reason": "numeric match", "method": "rule"}
    out = parse_json(llm.chat(grade_messages(q["question"], q["answer"], q.get("justification") or "", pred),
                              max_tokens=150, tag="grade", json_mode=True)) or {}
    bucket = out.get("bucket") if out.get("bucket") in {"correct", "incorrect", "refused"} else "incorrect"
    return {"bucket": bucket, "reason": out.get("reason", "unparsed grader output"), "method": "llm"}
