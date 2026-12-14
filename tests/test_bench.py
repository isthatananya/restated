from pathlib import Path
from runpy import run_path
import unittest


class NumericScoring(unittest.TestCase):
    def test_grade(self):
        score = run_path(str(Path(__file__).parents[1] / "scripts/83_restatebench.py"))["grade"]
        for value, outcome in [(None,"refused"),(False,"refused"),(float("nan"),"refused"),
                               (-1005,"correct"),(-1006,"incorrect"),(3000,"other_version")]:
            self.assertEqual(score(value,-1000,3000),outcome)
        self.assertEqual(score(25,25,25),"correct")
