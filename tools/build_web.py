"""Build a single self-contained web page: dist/chipwar.html

Inlines the chipwar Python sources and data JSON into web/index.html.
    python tools/build_web.py                       # Pyodide from jsDelivr (works on any normal web host)
    python tools/build_web.py --pyodide-base pyodide/   # Pyodide from files published next to the page
    python tools/build_web.py --pyodide-base pyodide/ --inline-stdlib path/python_stdlib.zip
        # also embed the Python stdlib in the page (for hosts that cannot serve .zip files);
        # Pyodide's request for python_stdlib.zip is answered from memory, without network.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "chipwar"
CDN = "https://cdn.jsdelivr.net/npm/pyodide@0.26.4/"

# Files under chipwar/ that are never put in the web page (paths as in the FILES list of web/index.html).
NOT_BUNDLED = {
    # terminal only
    "cli.py", "__main__.py", "lint.py", "event_links_lint.py",
    # FX history (PR-010, R-022): not inlined. The build writes it next to the page (data/fx_history.json) and
    # the page fetches it at boot (docs/design/HISTORY_MODE_FX.md §3.4). Owner decision 2026-11-19.
    "data/fx_history.json", "fx_data_lint.py",
}


def collect() -> dict:
    files = {}
    for p in sorted(PKG.glob("*.py")):
        if p.name not in NOT_BUNDLED:
            files[p.name] = p.read_text(encoding="utf-8")
    for p in sorted((PKG / "data").glob("*.json")):
        if f"data/{p.name}" not in NOT_BUNDLED:
            files[f"data/{p.name}"] = p.read_text(encoding="utf-8")
    return files


STDLIB_SHIM = """<script type="text/plain" id="pystdlib">%s</script>
<script>
(() => {
  const b64 = document.getElementById("pystdlib").textContent.trim();
  const bin = atob(b64), bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  const realFetch = window.fetch.bind(window);
  window.fetch = (input, init) => {
    const url = input instanceof Request ? input.url : String(input);
    if (url.endsWith("python_stdlib.zip")) return Promise.resolve(new Response(bytes, {status: 200}));
    return realFetch(input, init);
  };
})();
</script>
"""


def build(pyodide_base: str = CDN, inline_stdlib: str = None) -> str:
    html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    files = collect()
    listed = set(re.search(r"const FILES = \[(.*?)\];", html, re.S).group(1).replace('"', "").replace("\n", "")
                 .replace(" ", "").split(","))
    missing = set(files) - listed
    if missing:
        raise SystemExit(f"web/index.html FILES list is missing: {sorted(missing)}")
    blob = json.dumps(files, ensure_ascii=False).replace("</", "<\\/")
    marker = '<script type="application/json" id="chipwar-bundle"></script>'
    assert marker in html
    html = html.replace(marker, f'<script type="application/json" id="chipwar-bundle">{blob}</script>')
    if pyodide_base != CDN:
        html = html.replace(CDN, pyodide_base)
    if inline_stdlib:
        import base64
        b64 = base64.b64encode(Path(inline_stdlib).read_bytes()).decode("ascii")
        anchor = "<script>window.PYODIDE_BASE"
        assert html.count(anchor) == 1
        html = html.replace(anchor, STDLIB_SHIM % b64 + anchor)
    return html


FX_HISTORY = "data/fx_history.json"


def write_fx_history(out_dir: Path) -> Path:
    """Copy the FX history next to the page; the page fetches it at boot (spec §3.4)."""
    dest = Path(out_dir) / FX_HISTORY
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes((PKG / FX_HISTORY).read_bytes())
    return dest


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--pyodide-base", default=CDN)
    ap.add_argument("--out", default=str(ROOT / "dist" / "chipwar.html"))
    ap.add_argument("--inline-stdlib", metavar="ZIP")
    a = ap.parse_args()
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build(a.pyodide_base, a.inline_stdlib), encoding="utf-8")
    # Portrait art is intentionally external to the single-file Pyodide bundle.
    # Keep the relative web/art path working in deployed builds.
    art_src = ROOT / "web" / "art"
    if art_src.is_dir():
        shutil.copytree(art_src, out.parent / "art", dirs_exist_ok=True)
    print(f"wrote {out} ({out.stat().st_size / 1024:.0f} KB)")
    side = write_fx_history(out.parent)
    print(f"wrote {side} ({side.stat().st_size / 1024:.0f} KB, fetched by the page at boot)")
