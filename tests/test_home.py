from tempfile import TemporaryDirectory
from restated import xbrl
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


def sample():
    folder = TemporaryDirectory()
    db = Path(folder.name) / "sample.sqlite"
    facts = {}
    for tag, label, values in [
        ("Revenues", "Revenue", [100, 86, 86]),
        ("OperatingIncomeLoss", "Operating income", [24, 21, 22]),
        ("Assets", "Total assets", [150, 150, 150]),
        ("NetCashProvidedByUsedInOperatingActivities", "Operating cash flow", [18, 16, 16]),
    ]:
        rows = [dict(end="2022-12-31", val=v * 1000000, form="10-K", filed=f"{year}-02-15",
                     accn=f"sample-{year}", fy=year-1, fp="FY") for year, v in enumerate(values, 2023)]
        if tag != "Assets":
            for row in rows:
                row["start"] = "2022-01-01"
        facts[tag] = dict(label=label, units={"USD": rows})
    company = xbrl.build(dict(entityName="Example Industries", cik=0, facts={"us-gaap": facts}), db)
    return dict(company, db=db), folder


class TestViewer(unittest.TestCase):
    def test_slider(self):
        page = Path(__file__).resolve().parents[1] / "app" / "Home.py"
        company, folder = sample()
        self.addCleanup(folder.cleanup)
        with patch.object(xbrl, "load", return_value=company):
            app = AppTest.from_file(str(page), default_timeout=90).run()
            self.assertFalse(app.exception)
            self.assertFalse(app.toggle)
            self.assertFalse(app.checkbox[0].value)
            self.assertEqual(app.caption[0].value, "1 revision event \u00b7 3 core figures changed")
            self.assertEqual(app.select_slider[0].value, "2023-02-15")
            self.assertIn(":red[100,000,000 USD]", [m.value for m in app.markdown])
            self.assertEqual(len(app.dataframe[0].value), 3)
            app.select_slider[0].set_value("2024-02-15").run()
            self.assertFalse(app.exception)
            self.assertIn("86,000,000 USD", [m.value for m in app.markdown])
