"""R-029 inventory script (tools/scan_real_names.py): structure only, no counts are pinned."""
from __future__ import annotations

import json
import unittest
from unittest import mock

from tools import scan_real_names as scan


class ScanRealNamesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entities, _ = scan.build_registry()
        cls.files, cls.hits, cls.sensitive = scan.scan(cls.entities)
        cls.rows = scan.summarize(cls.entities, cls.hits)

    def test_registry_covers_every_flagged_executive(self):
        flagged = [e for e in scan.load("executives.json")["executives"]
                   if e.get("historical") or e.get("based_on_real_person")]
        keys = {e["key"] for e in self.entities}
        self.assertTrue(flagged)
        self.assertTrue(all(e["id"] in keys for e in flagged))

    def test_every_playable_real_company_is_registered(self):
        """New real companies added to companies.json must get an alias entry (or this fails)."""
        known = {a.lstrip("=").lower() for e in self.entities for a in e["aliases"] if not a.startswith("re:")}
        for c in scan.load("companies.json"):
            if c.get("real"):
                self.assertIn(c["name_en"].lower().split()[0], {k.split()[0] for k in known}, c["id"])

    def test_scan_finds_core_companies_and_ignores_its_own_outputs(self):
        by_key = {r["key"]: r for r in self.rows}
        self.assertGreater(by_key["tsmc"]["total"], 0)
        self.assertGreater(by_key["asml"]["total"], 0)
        self.assertFalse([f for f in self.files if f.startswith(scan.SELF_EXCLUDE_PREFIXES)])

    def test_fictional_template_is_not_counted_as_real(self):
        row = next(r for r in self.rows if r["key"] == "apex")
        self.assertTrue(row["status"].startswith("fictional"))
        self.assertFalse(scan.is_real(row) and row["kind"] in ("company", "person", "product"))

    def _cached_scan(self):
        return mock.patch.object(scan, "scan", return_value=(self.files, self.hits, self.sensitive))

    def test_check_flag_matches_real_hit_count(self):
        real = sum(r["total"] for r in self.rows if r["kind"] in ("company", "person", "product"))
        with self._cached_scan():
            self.assertEqual(scan.main(["--check"]), 1 if real else 0)

    def test_json_and_csv_outputs_are_well_formed(self):
        import csv
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            j, c, m = (str(Path(tmp) / n) for n in ("o.json", "o.csv", "o.md"))
            with self._cached_scan():
                scan.main(["--json", j, "--csv", c, "--md", m])
            self.assertEqual(json.loads(Path(j).read_text(encoding="utf-8"))["scanned_files"], len(self.files))
            rows = list(csv.DictReader(open(c, encoding="utf-8-sig", newline="")))
            self.assertEqual(len(rows), len(self.rows))
            self.assertIn("owner_decision", rows[0])
            self.assertIn("## 1. 摘要", Path(m).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
