import unittest
from restated import events


class TestEvents(unittest.TestCase):
    def test_reversion_and_notes(self):
        def metric(tag, values):
            return dict(concept=tag, unit="USD", start=None, end="2020-01-01",
                        versions=[dict(val=v * 1_000_000, accn=str(i), form="10-K",
                                       filed=f"202{i + 1}-02-01") for i, v in enumerate(values)])
        history = events.events(dict(cik=1, metrics={
            "note": metric("Other", [20, 1000]),
            "cash": metric("Assets", [100, 80, 100]),
            "debt": metric("Liabilities", [50, 51, 101])}))
        self.assertEqual(events.counts(history), dict(events=2, allEvents=2, core=2, all=3))
        self.assertEqual(history[0]["accn"], "2")
        self.assertEqual(events.opening(history)["key"], "debt")
        self.assertEqual(events.visible(history)[1]["peak"]["key"], "cash")
        self.assertEqual(events.visible(history, True)[1]["peak"]["key"], "note")
        self.assertFalse(history[1]["rows"][-1]["core"])
        self.assertEqual(history[0]["rows"][0]["original"]["val"], 51_000_000)
