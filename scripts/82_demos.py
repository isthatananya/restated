"""Precompute six comparisons on the same two JNJ filings."""
import json
from pathlib import Path
from restated import compare, xbrl

QUESTIONS = {
    "RevenueFromContractWithCustomerExcludingAssessedTax": "sales",
    "GrossProfit": "gross profit",
    "CostOfGoodsAndServicesSold": "cost of products sold",
    "IncomeTaxExpenseBenefit": "income tax expense",
    "Assets": "total assets",
    "NetIncomeLoss": "net income",
}


def main():
    c = xbrl.load("JNJ")
    keys = {m["concept"]:key for key,m in c["metrics"].items() if m["concept"] in QUESTIONS
            and m["end"] == "2023-01-01" and m["start"] in (None, "2022-01-03")}
    dates = c["metrics"][keys[next(iter(QUESTIONS))]]["versions"]
    snaps = [xbrl.snapshot(c, keys.values(), v["filed"]) for v in dates]
    index, links = compare.corpus(c, dates)
    model = compare.client()
    demos = []
    for tag, label in QUESTIONS.items():
        q = f"What did Johnson & Johnson report for FY2022 {label}, originally and after the Kenvue separation?"
        versions = {s[keys[tag]]["filed"]:s[keys[tag]]["val"] for s in snaps}
        history = "\n".join(f"JNJ FY2022 {label} USD {v} [10-K {d}]" for d,v in versions.items())
        item = compare.paired(model, q, index.retrieve(q), history)
        demos.append(dict(item, versions=versions, sources=links))
        print(label, item["rag"], item["graph"], flush=True)
    (Path(__file__).resolve().parents[1]/"web/public/data/demos.json").write_text(json.dumps(demos),encoding="utf8")


if __name__ == "__main__":
    main()
