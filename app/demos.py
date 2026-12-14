"""Precompute the demo questions into app/demo_answers.json so the app never waits on them."""

import json
from pathlib import Path

from pipeline import Engine

DEMOS = [
    # the first three hit figures that were later restated
    ("Johnson & Johnson", "What were Johnson & Johnson's sales to customers for FY2022, as currently reported?"),
    ("Adobe", "As originally reported, what was Adobe's debt and capital lease obligations balance at the end of FY2016?"),
    ("Corning", "What was Corning's income before income taxes for FY2020, as currently reported?"),
    ("3M", "What was 3M's capital expenditure in FY2018?"),
    ("Costco", "How much were Costco's total assets at the end of FY2021?"),
    ("Lockheed Martin", "What was Lockheed Martin's net working capital at the end of FY2021?"),
]

if __name__ == "__main__":
    e = Engine()
    out = [e.ask(c, q) for c, q in DEMOS]
    Path(__file__).with_name("demo_answers.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    for o in out:
        print("\n##", o["question"])
        print("  ->", o["answer"].split("Final answer:")[-1].strip()[:100])
        for c in o["facts"][:6]:
            n = c["older"]
            print(f"  {c['metric'][:40]} | {c['period']} | {c['value']} | {c['doc']} p{c['page']}"
                  + (f" | {n['head']} {n['value']} {n['doc']} {n['delta_pct']}%" if n else ""))
