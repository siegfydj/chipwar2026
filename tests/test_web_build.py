"""What goes into the single-file web page (tools/build_web.py).

Owner decision 2026-11-19: the FX history is not bundled into the page. The engine does not use it yet; the
history mode will fetch it on demand (docs/design/HISTORY_MODE_FX.md §3.4). The Python lint and tests still
read it from chipwar/data/. The FILES list in web/index.html must match what is bundled.
"""
import json
import re
import unittest
from pathlib import Path

from chipwar.fx_data_lint import lint_fx_file
from tools import build_web

ROOT = Path(__file__).resolve().parents[1]
FX_FILES = ("data/fx_history.json", "fx_data_lint.py")


def files_list():
    html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    return json.loads("[" + re.search(r"const FILES = \[(.*?)\];", html, re.S).group(1) + "]")


class WebBuildTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = build_web.build()
        blob = re.search(r'<script type="application/json" id="chipwar-bundle">(.*?)</script>', cls.html, re.S)
        cls.bundled = json.loads(blob.group(1).replace("<\\/", "</"))

    def test_fx_history_is_not_bundled(self):
        for name in FX_FILES:
            self.assertIn(name, build_web.NOT_BUNDLED)
            self.assertNotIn(name, self.bundled)
        self.assertEqual([k for k in self.bundled if "fx_history" in k], [])
        fx_text = (ROOT / "chipwar" / "data" / "fx_history.json").read_text(encoding="utf-8")
        self.assertNotIn(fx_text, self.bundled.values())

    def test_files_list_matches_bundle(self):
        listed = files_list()
        self.assertEqual(len(listed), len(set(listed)), "FILES has duplicate entries")
        self.assertEqual(sorted(set(listed) - set(self.bundled)), [], "FILES lists files that are not bundled")
        self.assertEqual(sorted(set(self.bundled) - set(listed)), [], "bundled files missing from FILES")

    def test_python_side_still_reads_fx_history(self):
        data = ROOT / "chipwar" / "data"
        self.assertTrue((data / "fx_history.json").exists())
        errors, _ = lint_fx_file(data)
        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()


class FxSideFileTest(unittest.TestCase):
    def test_build_writes_fx_history_next_to_page(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            out = build_web.write_fx_history(Path(d))
            self.assertEqual(out, Path(d) / "data" / "fx_history.json")
            self.assertEqual(out.read_bytes(), (ROOT / "chipwar" / "data" / "fx_history.json").read_bytes())

    def test_page_fetches_fx_history_before_engine_start(self):
        html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
        self.assertIn("async function loadFxHistory", html)
        self.assertLess(html.index("await loadFxHistory("), html.index('py.pyimport("chipwar.webapi")'))
        self.assertIn('location.protocol === "file:"', html)
