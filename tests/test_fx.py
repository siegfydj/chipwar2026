import json
import math
import unittest

from chipwar.fx import DATA, FxTable, GENERATED, quarter_months

DOC = json.loads(DATA.read_text(encoding="utf-8"))


class FxTableTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fx = FxTable(DOC, seed=7)

    def test_history_lookup(self):
        self.assertAlmostEqual(self.fx.rate("TWD", 1987, 1), 35.304)
        self.assertAlmostEqual(self.fx.rate("KRW", 1997, 12, "end"), 1695.0)
        self.assertEqual(self.fx.rate("USD", 2000, 5), 1.0)

    def test_legacy_links(self):
        eur = self.fx.rate("EUR", 2001, 3)
        self.assertAlmostEqual(self.fx.rate("NLG", 2001, 3), eur * 2.20371)
        self.assertAlmostEqual(self.fx.rate("EUR", 1990, 6), self.fx.rate("DEM", 1990, 6) / 1.95583)
        # NLG/DEM have no month-end in the data: falls back to the average
        self.assertAlmostEqual(self.fx.rate("DEM", 1990, 6, "end"), self.fx.rate("DEM", 1990, 6))

    def test_generated_through_end_year(self):
        for c in GENERATED:
            self.assertFalse(self.fx.is_generated(c, 2025, 12))
            self.assertTrue(self.fx.is_generated(c, 2026, 1))
            self.assertGreater(self.fx.rate(c, 2030, 12), 0)
        with self.assertRaises(KeyError):
            self.fx.rate("TWD", 2031, 1)

    def test_same_seed_same_path_and_different_seed_differs(self):
        a, b, c = FxTable(DOC, seed=7), FxTable(DOC, seed=7), FxTable(DOC, seed=8)
        self.assertEqual(a.gen, b.gen)
        self.assertNotEqual(a.gen, c.gen)

    def test_monthly_cap(self):
        cap = self.fx.cfg["monthly_cap"]
        for c in GENERATED:
            prev = math.log(self.fx.rate(c, 2025, 12, "end"))
            for y in range(2026, 2031):
                for m in range(1, 13):
                    cur = math.log(self.fx.rate(c, y, m, "end"))
                    self.assertLessEqual(abs(cur - prev), cap + 1e-12, (c, y, m))
                    prev = cur

    def test_mean_reversion_keeps_path_bounded(self):
        # 200 seeds: no generated rate drifts beyond +-60% of its anchor by 2030
        for seed in range(200):
            fx = FxTable(DOC, seed=seed)
            for c in GENERATED:
                anchor = math.exp(fx._params(c)[0])
                r = fx.rate(c, 2030, 12, "end")
                self.assertLess(abs(math.log(r / anchor)), math.log(1.6), (seed, c, r, anchor))

    def test_save_round_trip(self):
        restored = FxTable.from_dict(json.loads(json.dumps(self.fx.to_dict())), DOC)
        self.assertEqual(restored.rate("JPY", 2029, 7), self.fx.rate("JPY", 2029, 7))

    def test_quarter_rates(self):
        self.assertEqual(quarter_months(1997, 4), [(1997, 10), (1997, 11), (1997, 12)])
        q = self.fx.quarter("KRW", 1997, 4)
        self.assertAlmostEqual(q["opening"], self.fx.rate("KRW", 1997, 9, "end"))
        self.assertEqual(len(q["monthly"]), 3)
        self.assertAlmostEqual(q["closing"], 1695.0)
        first = self.fx.quarter("TWD", 1987, 1)
        self.assertAlmostEqual(first["opening"], 35.304)   # no 1986-12: uses 1987-01 average


if __name__ == "__main__":
    unittest.main()
