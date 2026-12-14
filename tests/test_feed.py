import unittest

from restated import feed


def change(a, b, unit="USD", end="2023-03-31"):
    first = dict(val=a, filed="2023-04-30", fp="Q1")
    last = dict(val=b, filed="2024-04-30", fp="Q1")
    return dict(concept="Revenues", start=end[:4] + "-01-01", end=end,
                original=first, latest=last, versions=[first, last], unit=unit,
                percent=100 * (b - a) / abs(a) if a else None)


class FeedTests(unittest.TestCase):
    def test_strict_thresholds(self):
        self.assertFalse(feed.material(change(400_000_000, 402_000_000)))
        self.assertFalse(feed.material(change(10_000_000, 11_000_000)))
        self.assertFalse(feed.material(change(0, 11_000_000)))
        self.assertFalse(feed.material(change(10_000_000, 13_000_000, "shares")))
        self.assertTrue(feed.material(change(-10_000_000, -11_000_001)))

    def test_opening_and_period_overlap(self):
        large = change(100_000_000, 120_000_000)
        other = change(100_000_000, 150_000_000, end="2022-03-31")
        small = change(1_000_000, 3_000_000)
        self.assertIs(feed.opening([small, large]), large)
        feed.flag_overlaps({"this": large, "last": other}, [small, large])
        self.assertTrue(feed.needs_review(large))
        self.assertIs(feed.opening([small, large]), small)
        self.assertTrue(feed.needs_review(change(10, -10)))
        self.assertTrue(feed.needs_review(change(10, 10_000)))

    def test_income_order(self):
        tags = ["EarningsPerShareDiluted", "OperatingIncomeLoss", "NetIncomeLoss",
                "GrossProfit", "CostOfGoodsSold", "SalesRevenueNet"]
        ordered = sorted(tags, key=lambda tag: feed.LINES[tag][1])
        self.assertEqual(ordered, ["SalesRevenueNet", "CostOfGoodsSold", "GrossProfit",
                                   "OperatingIncomeLoss", "NetIncomeLoss", "EarningsPerShareDiluted"])
