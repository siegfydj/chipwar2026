"""Build a single self-contained web page: dist/chipwar.html

Inlines the chipwar Python sources and data JSON into web/index.html.
    python tools/build_web.py                       # Pyodide from jsDelivr (works on any normal web host)
    python tools/build_web.py --pyodide-base pyodide/   # Pyodide from files published next to the page
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "chipwar"
CDN = "https://cdn.jsdelivr.net/npm/pyodide@0.26.4/"


def collect() -> dict:
    files = {}
    for p in sorted(PKG.glob("*.py")):
        if p.name in ("cli.py", "__main__.py", "lint.py"):
            continue
        files[p.name] = p.read_text(encoding="utf-8")
    for p in sorted((PKG / "data").glob("*.json")):
        files[f"data/{p.name}"] = p.read_text(encoding="utf-8")
    return files


def build(pyodide_base: str = CDN) -> str:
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
    return html


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--pyodide-base", default=CDN)
    ap.add_argument("--out", default=str(ROOT / "dist" / "chipwar.html"))
    a = ap.parse_args()
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build(a.pyodide_base), encoding="utf-8")
    print(f"wrote {out} ({out.stat().st_size / 1024:.0f} KB)")
