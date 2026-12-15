"""Shared LLM client for BOTH arms (baseline and Restated).

- OpenAI-compatible router (OPENAI_BASE_URL / OPENAI_API_KEY in .env).
- One model, temperature 0, recorded in configs/default.yaml.
- Retries with exponential backoff (3 tries).
- Disk cache keyed by hash(model, messages, temperature, json mode): reruns are free.
- Persistent append-only spend ledger (results/spend_ledger.jsonl) so the cap holds
  across scripts. A pre-call estimate stops before stop_at_usd ($6 overnight) or the
  hard cap ($10) would be crossed.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import threading
import time
from pathlib import Path

import yaml
from dotenv import load_dotenv
from openai import OpenAI

ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "configs" / "default.yaml"


def load_config() -> dict:
    with open(CONFIG_PATH) as f:
        return yaml.safe_load(f)


CFG = load_config()
LLM_CFG = CFG["llm"]


class BudgetExceeded(RuntimeError):
    pass


class LLMClient:
    """One client, one model, used by every arm. Caches on disk, tracks cost."""

    def __init__(self, verbose: bool = False):
        load_dotenv(ROOT / ".env")
        base_url = os.environ.get("OPENAI_BASE_URL")
        api_key = os.environ.get("OPENAI_API_KEY")
        if os.getenv("RESTATED_CACHE_ONLY")=="1":
            base_url,api_key=base_url or "http://127.0.0.1:9",api_key or "cache-only"
        if not base_url or not api_key:
            raise RuntimeError("OPENAI_BASE_URL / OPENAI_API_KEY missing; copy secrets.example to .env")
        self.client = OpenAI(base_url=base_url, api_key=api_key, timeout=180.0, max_retries=0)
        self.model = LLM_CFG["model"]
        self.temperature = float(LLM_CFG["temperature"])
        self.max_output_tokens = int(LLM_CFG["max_output_tokens"])
        self.retries = int(LLM_CFG["retries"])
        self.price_in = float(LLM_CFG["price_in_per_m"])
        self.price_out = float(LLM_CFG["price_out_per_m"])
        self.cap = float(LLM_CFG["budget_cap_usd"])
        self.stop_at = min(self.cap, float(LLM_CFG.get("stop_at_usd", self.cap)))
        self.cache_dir = ROOT / LLM_CFG["cache_dir"]
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.ledger = ROOT / LLM_CFG.get("ledger", "results/spend_ledger.jsonl")
        self.ledger.parent.mkdir(parents=True, exist_ok=True)
        self.prior_spent = self._ledger_total()
        self._lock = threading.Lock()
        self.spent = 0.0
        self.calls = 0
        self.cache_hits = 0
        self.verbose = verbose

    # -- cost ---------------------------------------------------------------

    def _cost(self, in_tok: int, out_tok: int) -> float:
        return (in_tok / 1e6) * self.price_in + (out_tok / 1e6) * self.price_out

    def _ledger_total(self) -> float:
        if not self.ledger.exists():
            return 0.0
        with open(self.ledger) as f:
            return sum(json.loads(line)["usd"] for line in f if line.strip())

    @property
    def total_spent(self) -> float:
        return self.prior_spent + self.spent

    def _log(self, msg: str) -> None:
        if self.verbose:
            print(f"[llm] {msg}", file=sys.stderr, flush=True)

    # -- cache ---------------------------------------------------------------

    def _cache_key(self, messages: list[dict], json_mode: bool) -> Path:
        payload = json.dumps(
            {"model": self.model, "messages": messages, "temperature": self.temperature,
             **({"json": True} if json_mode else {})},
            sort_keys=True,
        )
        digest = hashlib.sha256(payload.encode()).hexdigest()[:24]
        return self.cache_dir / f"{digest}.json"

    # -- call ----------------------------------------------------------------

    def chat(self, messages: list[dict], max_tokens: int | None = None, tag: str = "",
             json_mode: bool = False) -> str:
        """Returns assistant text. Raises BudgetExceeded before a call that could cross the stop."""
        max_tokens = max_tokens or self.max_output_tokens
        key = self._cache_key(messages, json_mode)
        if key.exists():
            with self._lock:
                self.cache_hits += 1
            with open(key) as f:
                return json.load(f)["text"]

        if os.getenv("RESTATED_CACHE_ONLY")=="1":
            raise RuntimeError(f"Missing cached model response: {key.name}")
        est_in = sum(len(m.get("content") or "") for m in messages) / 3.5
        est = self._cost(int(est_in), max_tokens)
        with self._lock:
            if self.total_spent + est > self.stop_at:
                raise BudgetExceeded(
                    f"Stop: total ${self.total_spent:.4f} + est ${est:.4f} would pass ${self.stop_at:.2f}"
                )
            self.calls += 1
        extra = {"response_format": {"type": "json_object"}} if json_mode else {}
        response = None
        for attempt in range(1, self.retries + 1):
            try:
                response = self.client.chat.completions.create(
                    model=self.model, messages=messages, temperature=self.temperature,
                    max_tokens=max_tokens, **extra,
                )
                break
            except Exception as e:  # noqa: BLE001 -- connection/5xx/timeout retry policy
                if attempt == self.retries:
                    raise
                wait = 2 ** attempt
                self._log(f"attempt {attempt} failed ({type(e).__name__}); retry in {wait}s")
                time.sleep(wait)

        usage = response.usage
        cost = self._cost(usage.prompt_tokens, usage.completion_tokens)
        with self._lock:
            self.spent += cost
            with open(self.ledger, "a") as f:
                f.write(json.dumps({"t": round(time.time(), 1), "tag": tag, "in": usage.prompt_tokens,
                                    "out": usage.completion_tokens, "usd": cost}) + "\n")
        self._log(f"{tag} cost ${cost:.6f}; total ${self.total_spent:.4f}")
        if self.total_spent > self.cap:
            raise BudgetExceeded(f"Hard cap exceeded: ${self.total_spent:.4f} > ${self.cap:.2f}")

        text = response.choices[0].message.content or ""
        with open(key, "w") as f:
            json.dump({"model": self.model, "text": text,
                       "in": usage.prompt_tokens, "out": usage.completion_tokens}, f)
        return text

    def embed(self, texts: list[str], model: str, price_per_m: float, tag: str = "embed") -> list[list[float]]:
        """Embeddings through the same router, metered in the same ledger (no disk cache: callers store vectors)."""
        if os.getenv("RESTATED_CACHE_ONLY")=="1":
            raise RuntimeError("Embedding cache unavailable in cache-only mode")
        est = self._cost(0, 0) + sum(len(t) for t in texts) / 3.5 / 1e6 * price_per_m
        with self._lock:
            if self.total_spent + est > self.stop_at:
                raise BudgetExceeded(f"Stop: embedding batch would pass ${self.stop_at:.2f}")
        for attempt in range(1, self.retries + 1):
            try:
                r = self.client.embeddings.create(model=model, input=texts)
                break
            except Exception:  # noqa: BLE001
                if attempt == self.retries:
                    raise
                time.sleep(2 ** attempt)
        cost = r.usage.prompt_tokens / 1e6 * price_per_m
        with self._lock:
            self.spent += cost
            with open(self.ledger, "a") as f:
                f.write(json.dumps({"t": round(time.time(), 1), "tag": tag, "in": r.usage.prompt_tokens,
                                    "out": 0, "usd": cost}) + "\n")
        return [d.embedding for d in sorted(r.data, key=lambda d: d.index)]

    def remaining_budget(self) -> float:
        return self.stop_at - self.total_spent

    def summary(self) -> dict:
        return {
            "model": self.model,
            "calls": self.calls,
            "cache_hits": self.cache_hits,
            "spent_usd_this_run": round(self.spent, 4),
            "spent_usd_total": round(self.total_spent, 4),
            "stop_at_usd": self.stop_at,
            "cap_usd": self.cap,
        }


def parse_json(text: str):
    """Lenient JSON parse: strips code fences, falls back to the first {...} or [...] block."""
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t)
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        m = re.search(r"(\{.*\}|\[.*\])", t, re.S)
        if m:
            try:
                return json.loads(m.group(1))
            except json.JSONDecodeError:
                return None
    return None
