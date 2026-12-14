import json
from pathlib import Path
import unittest


class MemoAudit(unittest.TestCase):
    def test_every_source_matches_export(self):
        public=Path(__file__).resolve().parents[1]/"web/public"
        total=0
        for meta in json.loads((public/"data/index.json").read_bytes()):
            file=meta["ticker"]+".json"
            memo=json.loads((public/"memos"/file).read_bytes())
            c=json.loads((public/"data"/file).read_bytes())
            self.assertEqual(memo["uncited"],0)
            for f in memo["facts"]:
                observations=[(c["filings"][i],v) for tag,unit,start,end,versions in c["lines"]
                              if (tag,unit,start,end)==(f["concept"],"USD",f["start"],f["end"])
                              for i,v in versions]
                for source in (f["before"],f["after"]):
                    self.assertIn(({k:source[k] for k in ("accn","form","date","url")},source["value"]),observations)
                    total+=1
        self.assertGreaterEqual(total,100)
