"""Evidence-first memo agent. Only graph observations with matching SEC provenance can render."""
import json
from pathlib import Path
from restated import xbrl, events, feed

DATA=xbrl.ROOT/"web/public/data"
OUT=xbrl.ROOT/"web/public/memos"


class MemoAgent:
    def __init__(self, ticker):
        self.ticker=ticker
        self.company=xbrl.load(ticker,predecessor=ticker=="XOM")
        self.cik=self.company["cik"]

    def what_changed(self):
        candidates=events.visible(events.events(self.company))
        return max(candidates,key=lambda e:abs(e["peak"]["delta"]))

    def read_graph(self, rows, day):
        return xbrl.snapshot(self.company,[r["key"] for r in rows],day)

    def cite(self, row, side, observation):
        source=row[side]
        if not observation or any(source[k]!=observation.get(k) for k in ("val","accn","filed","form")):
            return None
        return dict(value=observation["val"],date=source["filed"],form=source["form"],
                    accn=source["accn"],url=events.edgar(self.cik,source["accn"]))

    def investigate(self):
        event=self.what_changed()
        rows=sorted(event["rows"],key=lambda r:-abs(r["delta"]))[:3]
        facts=[]
        dates={r[side]["filed"] for r in rows for side in ("original","latest")}
        snapshots={d:self.read_graph(rows,d) for d in dates}
        missing=0
        for row in rows:
            citations=[self.cite(row,s,snapshots[row[s]["filed"]].get(row["key"]))
                       for s in ("original","latest")]
            missing+=citations.count(None)
            facts.append(dict(label=feed.LINES[row["concept"]][2],concept=row["concept"],
                              start=row["start"],end=row["end"],review=feed.review(row),
                              before=citations[0],after=citations[1]))
        if missing:
            raise ValueError(f"Blocked {self.ticker}: {missing} uncited figures")
        return dict(accn=event["accn"],facts=facts,uncited=missing)


if __name__=="__main__":
    OUT.mkdir(exist_ok=True,parents=True)
    total=0
    for m in json.loads((DATA/"index.json").read_bytes()):
        t=m["ticker"]
        memo=MemoAgent(t).investigate()
        (OUT/(t+".json")).write_text(json.dumps(memo))
        total+=2*len(memo["facts"])
        print(t,total,flush=True)
    print("Cited",total,"Uncited",0)
