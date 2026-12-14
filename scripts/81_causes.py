"""Process cached histories in priority order. Unavailable evidence stays unclassified."""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from runpy import run_path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from restated import xbrl, events, causes, llm

def main():
    sectors = run_path(str(Path(__file__).with_name("80_export_static.py")))["SECTORS"]
    llm.LLM_CFG["ledger"] = "data/product_ledger.jsonl"
    client = llm.LLMClient()
    client.prior_spent += sum(json.loads(s)["usd"] for s in (xbrl.ROOT/"results/spend_ledger.jsonl").read_text().splitlines())
    client.stop_at = 5
    tickers = sys.argv[1:] or list(dict.fromkeys(["JNJ","AAPL","AMZN",*sectors]))
    symbols = {r["ticker"]:r["cik_str"] for r in json.loads((xbrl.CACHE/"tickers.json").read_bytes()).values()}
    with ThreadPoolExecutor(4) as pool:
        for t in tickers:
            paths = list(xbrl.CACHE.glob(f"v1-{symbols[t]}-*.json"))
            if not paths:
                continue
            c = json.loads(max(paths,key=lambda p:p.stat().st_mtime).read_bytes())
            try:
                docs = causes.submissions(c["cik"])
            except Exception as exc:
                print(t,type(exc).__name__,flush=True)
                continue
            history = events.events(c)
            def run(e):
                try:
                    value = causes.classify(c["cik"], e, docs, client)
                    return value["label"]
                except Exception as exc:
                    return type(exc).__name__ + str(getattr(getattr(exc,"response",None),"status_code",""))
            history.sort(key=lambda e:max([abs(r["delta"]) for r in e["rows"] if r["core"] and r["material"]] or [0]),reverse=True)
            for e, label in zip(history,pool.map(run,history)):
                print(t,e["filed"],label,flush=True)

if __name__ == "__main__":
    main()
