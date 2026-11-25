"""Static checks for fx_history.json (spec: docs/design/HISTORY_MODE_FX.md §3)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import List, Tuple

EXPECTED = {"TWD": (1987, 2025), "KRW": (1987, 2025), "SGD": (1987, 2025), "CNY": (1987, 2025),
            "JPY": (1987, 2025), "EUR": (1999, 2025), "NLG": (1987, 1998), "DEM": (1987, 1998)}
# Real crisis / regime-change months allowed to move more than JUMP_WARN month on month.
JUMP_OK = {("KRW", "1997-12"), ("KRW", "2008-10"), ("CNY", "1994-01")}
JUMP_WARN = 0.15


def _months(y0: int, y1: int) -> List[str]:
    return [f"{y}-{m:02d}" for y in range(y0, y1 + 1) for m in range(1, 13)]


def lint_fx(doc: dict) -> Tuple[List[str], List[str]]:
    errors: List[str] = []
    warnings: List[str] = []
    series = doc.get("series", {})
    for ccy, (y0, y1) in EXPECTED.items():
        rows = series.get(ccy)
        if not rows:
            errors.append(f"{ccy}: series missing")
            continue
        got = [r.get("m") for r in rows]
        if got != _months(y0, y1):
            errors.append(f"{ccy}: months must run {y0}-01..{y1}-12 with no gaps or duplicates")
        for r in rows:
            for k in ("avg", "end"):
                v = r.get(k)
                if v is None:
                    if k == "avg" or "end_note" not in r:
                        errors.append(f"{ccy} {r.get('m')}: {k} missing")
                elif not (isinstance(v, (int, float)) and v > 0):
                    errors.append(f"{ccy} {r.get('m')}: {k} must be > 0")
            if not r.get("src"):
                errors.append(f"{ccy} {r.get('m')}: src missing")
            if r.get("conf") not in ("high", "medium", "low"):
                errors.append(f"{ccy} {r.get('m')}: conf must be high/medium/low")
        for a, b in zip(rows, rows[1:]):
            if a.get("avg") and b.get("avg"):
                ch = abs(b["avg"] / a["avg"] - 1)
                if ch > JUMP_WARN and (ccy, b["m"]) not in JUMP_OK:
                    warnings.append(f"{ccy} {a['m']}->{b['m']}: monthly move {ch:.0%}")
    links = doc.get("fixed_links", {})
    for legacy, rate in (("NLG", 2.20371), ("DEM", 1.95583)):
        link = links.get(legacy, {})
        if link.get("to") != "EUR" or abs(float(link.get("rate", 0)) - rate) > 1e-9 or link.get("from") != "1999-01":
            errors.append(f"fixed_links.{legacy} must be EUR at {rate} from 1999-01")
    return errors, warnings


def lint_fx_file(data_dir: Path) -> Tuple[List[str], List[str]]:
    path = Path(data_dir) / "fx_history.json"
    if not path.exists():
        return [], []
    return lint_fx(json.loads(path.read_text(encoding="utf-8")))
