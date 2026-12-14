import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from restated import xbrl


def fact(year, val, start="2021-01-01", form="10-K"):
    return dict(start=start, end="2021-12-31", filed=f"{year}-02-01", form=form,
                val=val, accn=f"0000000001-{year % 100}-000001", fy=year-1, fp="FY")


def payload(rows):
    return dict(cik=1, entityName="Sample", facts={"us-gaap": {
        "Revenue": {"label": "Revenue", "units": {"USD": rows}}}})


class TestHistory(unittest.TestCase):
    def test_ambiguity(self):
        rows = [fact(2022, 2), fact(2022, 3), fact(2023, 4, form="8-K")]
        self.assertEqual(xbrl.histories(payload(rows)), {})

    def test_cache_and_history(self):
        rows = [fact(2024, 80, form="10-K/A"), fact(2022, 100), fact(2023, 100),
                fact(2023, 55, "2021-10-01", "10-Q"), fact(2025, 100)]
        with tempfile.TemporaryDirectory() as d, patch.object(xbrl, "CACHE", Path(d)):
            Path(d, "tickers.json").write_text('{"0":{"ticker":"ABC","cik_str":1}}')
            Path(d, "CIK0000000001.json").write_text(json.dumps(payload(rows)))
            company = xbrl.load("abc")
            with patch.object(xbrl, "build", side_effect=AssertionError):
                change, = xbrl.changes("ABC")
            self.assertEqual(len(company["metrics"]), 2)
            self.assertEqual([r["val"] for r in change["versions"]], [100, 80, 100])
            key = next(k for k, m in company["metrics"].items() if m["start"] == "2021-01-01")
            for year, expected in [(2021, None), (2022, 100), (2023, 100), (2024, 80), (2025, 100)]:
                values = xbrl.snapshot(company, [key], f"{year}-02-01")
                self.assertEqual(values.get(key, {}).get("val"), expected, year)
