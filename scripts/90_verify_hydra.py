"""Compare historical product reads through HydraDBStore and SQLiteStore."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from restated.product_store import query
rows=[]
for ticker in ("JNJ","AAPL","AMZN"):
    c=json.loads((ROOT/f"web/public/data/{ticker}.json").read_bytes())
    # Largest material core revision, then every distinct version of that series.
    candidates=[]
    for line in c["lines"]:
        if c["tags"][line[0]]["core"] and line[1]=="USD" and len(line[4])>1:
            candidates.append((max(abs(b[1]-a[1]) for a,b in zip(line[4],line[4][1:])),line))
    line=max(candidates,key=lambda x:x[0])[1]
    if ticker=="JNJ":
        line=next(l for l in c["lines"] if l[0]=="RevenueFromContractWithCustomerExcludingAssessedTax" and l[2]=="2022-01-03" and l[3]=="2023-01-01")
    series=[dict(c["filings"][i],value=v) for i,v in line[4]]
    source=json.dumps([ticker,line[:4],series],sort_keys=True)
    for cutoff in sorted({v["date"] for v in series}):
        hydra=query(source,line,series,cutoff,True)
        sqlite=query(source,line,series,cutoff,False)
        live_equal=None
        if "--live" in sys.argv:
            import requests
            r=requests.post("https://bhattacharya-ananya004--restated-service.us-east.modal.run/ask",
                 json=dict(ticker=ticker,question="verify figure",concept=line[0],start=line[2],end=line[3],known_at=cutoff),timeout=120)
            r.raise_for_status()
            live=r.json()
            live_equal=live["store"]=="hydradb" and live["observation"]==sqlite
            assert live_equal,(ticker,cutoff)
        rows.append(dict(live_equal=live_equal,ticker=ticker,concept=line[0],end=line[3],known_at=cutoff,equal=hydra==sqlite,
                         value=hydra["value"],accn=hydra["accn"]))
        print(ticker,cutoff,hydra["value"],hydra==sqlite,flush=True)
out=dict(store="hydradb",checks=len(rows),equal=sum(r["equal"] for r in rows),rows=rows)
(ROOT/"results/hydra_product_parity.json").write_text(json.dumps(out,indent=2)+"\n")
assert all(r["equal"] for r in rows)
