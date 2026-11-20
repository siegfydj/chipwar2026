"""Monthly FX rates: history lookup and seeded post-2025 generation (PR-010, R-022).

Quote convention: units of currency per 1 USD (direct quote; a rise means the currency weakened).
History: chipwar/data/fx_history.json (1987-01..2025-12, FRB G.5/H.10). After the last historical
month, rates come from a seeded log Ornstein-Uhlenbeck model (docs/design/HISTORY_MODE_FX.md §3.2):

    ln E[t+1] = ln E[t] + theta * (ln anchor - ln E[t]) + sigma * eps,   eps ~ N(0, 1)

with the monthly log move clipped to +-monthly_cap. The anchor is the geometric mean of the monthly
averages over anchor_years; sigma is the stdev of monthly log changes over sigma_years.

The generated path depends only on the seed and the history, never on the engine RNG, and can be
saved and restored (to_dict / from_dict) so a loaded game sees the same future.

Nothing in the engine reads this module unless config "fx.enabled" is true.
"""
from __future__ import annotations

import json
import math
import random
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

DATA = Path(__file__).parent / "data" / "fx_history.json"

# Order matters: the generator draws currencies in this order from one RNG.
GENERATED = ("TWD", "KRW", "SGD", "CNY", "JPY", "EUR")
LEGACY = {"NLG": 2.20371, "DEM": 1.95583}  # fixed units per EUR from 1999-01
EURO_START = (1999, 1)

DEFAULTS = {
    "monthly_cap": 0.045,
    "ou_theta": 0.03,
    "anchor_years": [2015, 2025],
    "sigma_years": [1987, 2025],
}

Month = Tuple[int, int]


def month_key(year: int, month: int) -> str:
    return f"{year}-{month:02d}"


def quarter_months(year: int, quarter: int) -> List[Month]:
    """The three (year, month) pairs of a quarter, in order."""
    first = 3 * (quarter - 1) + 1
    return [(year, first + i) for i in range(3)]


def prev_month(year: int, month: int) -> Month:
    return (year - 1, 12) if month == 1 else (year, month - 1)


def next_month(year: int, month: int) -> Month:
    return (year + 1, 1) if month == 12 else (year, month + 1)


class FxTable:
    """Rates for every supported currency, history plus a generated future up to end_year."""

    def __init__(self, doc: Optional[dict] = None, seed: int = 0, end_year: int = 2030,
                 cfg: Optional[dict] = None, generated: Optional[dict] = None):
        if doc is None:
            doc = json.loads(DATA.read_text(encoding="utf-8"))
        self.cfg = {**DEFAULTS, **(cfg or {})}
        self.seed = seed
        self.end_year = end_year
        self.hist: Dict[str, Dict[str, Tuple[float, float]]] = {}
        for ccy, rows in doc["series"].items():
            self.hist[ccy] = {r["m"]: (float(r["avg"]), float(r["end"] if r.get("end") is not None else r["avg"]))
                              for r in rows}
        self.last_hist = max(max(v) for k, v in self.hist.items() if k in GENERATED)
        if generated is not None:
            self.gen = {c: {m: (float(a), float(e)) for m, (a, e) in s.items()} for c, s in generated.items()}
        else:
            self.gen = self._generate()

    # ---------- generation ----------

    def _params(self, ccy: str) -> Tuple[float, float]:
        a0, a1 = self.cfg["anchor_years"]
        s0, s1 = self.cfg["sigma_years"]
        h = self.hist[ccy]
        anchor_logs = [math.log(v[0]) for m, v in sorted(h.items()) if a0 <= int(m[:4]) <= a1]
        if not anchor_logs:
            raise ValueError(f"{ccy}: no history in anchor_years {a0}-{a1}")
        series = [math.log(v[0]) for m, v in sorted(h.items()) if s0 <= int(m[:4]) <= s1]
        diffs = [b - a for a, b in zip(series, series[1:])]
        mean = sum(diffs) / len(diffs)
        sigma = math.sqrt(sum((d - mean) ** 2 for d in diffs) / (len(diffs) - 1))
        return sum(anchor_logs) / len(anchor_logs), sigma

    def _generate(self) -> Dict[str, Dict[str, Tuple[float, float]]]:
        rng = random.Random(f"fx:{self.seed}")
        theta, cap = float(self.cfg["ou_theta"]), float(self.cfg["monthly_cap"])
        y, m = (int(self.last_hist[:4]), int(self.last_hist[5:]))
        months: List[Month] = []
        cur = next_month(y, m)
        while cur[0] <= self.end_year:
            months.append(cur)
            cur = next_month(*cur)
        params = {c: self._params(c) for c in GENERATED}
        level = {c: math.log(self.hist[c][self.last_hist][1]) for c in GENERATED}   # start from last month-end
        out: Dict[str, Dict[str, Tuple[float, float]]] = {c: {} for c in GENERATED}
        for ym in months:
            for c in GENERATED:
                anchor, sigma = params[c]
                step = theta * (anchor - level[c]) + sigma * rng.gauss(0.0, 1.0)
                step = max(-cap, min(cap, step))
                start = level[c]
                level[c] = start + step
                # month average ~ midpoint of the start and end levels (geometric)
                out[c][month_key(*ym)] = (math.exp((start + level[c]) / 2), math.exp(level[c]))
        return out

    # ---------- lookup ----------

    def rate(self, ccy: str, year: int, month: int, kind: str = "avg") -> float:
        """Units of ccy per 1 USD in that month. kind: "avg" (monthly average) or "end" (month end)."""
        if kind not in ("avg", "end"):
            raise ValueError(kind)
        if ccy == "USD":
            return 1.0
        idx = 0 if kind == "avg" else 1
        key = month_key(year, month)
        if ccy in LEGACY and (year, month) >= EURO_START:
            return self.rate("EUR", year, month, kind) * LEGACY[ccy]
        if ccy == "EUR" and (year, month) < EURO_START:
            return self.rate("DEM", year, month, kind) / LEGACY["DEM"]   # synthetic pre-1999 euro
        for table in (self.hist.get(ccy, {}), self.gen.get(ccy, {})):
            if key in table:
                return table[key][idx]
        raise KeyError(f"no {ccy} rate for {key}")

    def is_generated(self, ccy: str, year: int, month: int) -> bool:
        return month_key(year, month) in self.gen.get(ccy, {})

    def quarter(self, ccy: str, year: int, quarter: int) -> dict:
        """Rates a quarter close needs: opening (previous month end), 3 monthly averages, closing."""
        months = quarter_months(year, quarter)
        py, pm = prev_month(*months[0])
        try:
            opening = self.rate(ccy, py, pm, "end")
        except KeyError:                       # first month of the data: fall back to its average
            opening = self.rate(ccy, *months[0], "avg")
        return {"opening": opening,
                "monthly": [self.rate(ccy, y, m, "avg") for y, m in months],
                "closing": self.rate(ccy, *months[-1], "end")}

    # ---------- save / load ----------

    def to_dict(self) -> dict:
        return {"seed": self.seed, "end_year": self.end_year, "cfg": dict(self.cfg),
                "generated": {c: {m: [a, e] for m, (a, e) in s.items()} for c, s in self.gen.items()}}

    @classmethod
    def from_dict(cls, d: dict, doc: Optional[dict] = None) -> "FxTable":
        return cls(doc, seed=d["seed"], end_year=d["end_year"], cfg=d["cfg"], generated=d["generated"])


def currencies() -> Iterable[str]:
    return ("USD",) + GENERATED + tuple(LEGACY)
