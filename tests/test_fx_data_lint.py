import copy
import json
import unittest
from pathlib import Path

from chipwar.fx_data_lint import lint_fx

DATA = Path(__file__).resolve().parents[1] / "chipwar" / "data" / "fx_history.json"


class FxDataLintTest(unittest.TestCase):
    def setUp(self):
        self.doc = json.loads(DATA.read_text(encoding="utf-8"))

    def test_shipped_data_is_clean(self):
        errors, warnings = lint_fx(self.doc)
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_gap_is_an_error(self):
        doc = copy.deepcopy(self.doc)
        del doc["series"]["TWD"][5]
        errors, _ = lint_fx(doc)
        self.assertTrue(any("TWD" in e for e in errors))

    def test_non_positive_rate_is_an_error(self):
        doc = copy.deepcopy(self.doc)
        doc["series"]["KRW"][0]["avg"] = 0
        errors, _ = lint_fx(doc)
        self.assertTrue(any("KRW 1987-01" in e for e in errors))

    def test_missing_end_needs_a_note(self):
        doc = copy.deepcopy(self.doc)
        doc["series"]["JPY"][0]["end"] = None
        errors, _ = lint_fx(doc)
        self.assertTrue(any("JPY 1987-01: end missing" in e for e in errors))

    def test_unexpected_jump_warns(self):
        doc = copy.deepcopy(self.doc)
        doc["series"]["SGD"][10]["avg"] *= 1.5
        _, warnings = lint_fx(doc)
        self.assertTrue(any("SGD" in w for w in warnings))

    def test_known_values(self):
        rows = {(c, r["m"]): r for c, s in self.doc["series"].items() for r in s}
        self.assertAlmostEqual(rows[("KRW", "1997-12")]["end"], 1695.0)
        self.assertAlmostEqual(rows[("TWD", "1987-01")]["avg"], 35.304)
        self.assertAlmostEqual(rows[("EUR", "1999-01")]["avg"], 0.8627)


if __name__ == "__main__":
    unittest.main()
