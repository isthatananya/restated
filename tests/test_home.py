import os
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


class TestViewer(unittest.TestCase):
    def test_slider(self):
        page = Path(__file__).resolve().parents[1] / "app" / "Home.py"
        with patch.dict(os.environ, SEC_USER_AGENT=""), patch("dotenv.load_dotenv", return_value=False):
            app = AppTest.from_file(str(page), default_timeout=90).run()
            self.assertFalse(app.exception)
            self.assertIn(":red[100,000,000 USD]", [m.value for m in app.markdown])
            self.assertEqual(len(app.dataframe[0].value), 3)
            app.select_slider[0].set_value("2024-02-15").run()
            self.assertFalse(app.exception)
            self.assertIn("86,000,000 USD", [m.value for m in app.markdown])
