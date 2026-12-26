"""R-036 chapter goals and medals; R-037 annual report card (docs/design/FUN_REDESIGN.md).

Read-only projections over facts the engine already keeps (``eng.history`` quarter reports,
``Rival.history``, the player company). They never mutate simulation state, never draw from any
RNG and are not written to saves, so the engine stays bit-identical whether they are on or off.
Everything is recomputed from the same history after loading a save.

Chapters (``data/goals.json``) split 1987-2030 into eras; each chapter has three goals and awards
bronze / silver / gold for 1 / 2 / 3 goals met when the chapter closes. The game-over screen shows a
grade from the medal points of every chapter the company lived through.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple

DATA_DIR = Path(__file__).parent / "data"
_CACHE: dict = {}
MEDALS = (None, "bronze", "silver", "gold")


def goals_enabled(eng) -> bool:
    return bool(eng.cfg.get("goals", {}).get("enabled", False))


def year_report_enabled(eng) -> bool:
    return bool(eng.cfg.get("year_report", {}).get("enabled", False))


def data() -> dict:
    if "goals" not in _CACHE:
        _CACHE["goals"] = json.loads((DATA_DIR / "goals.json").read_text(encoding="utf-8"))
    return _CACHE["goals"]


# ---------------------------------------------------------------- history helpers
def _yq(date: str) -> Tuple[int, int]:
    y, q = date.split(" Q")
    return int(y), int(q)


def _now(y: int, q: int) -> float:
    return y + (q - 1) / 4


def _node_idx(eng, node: Optional[str]) -> int:
    return eng.node_order.index(node) if node in eng.node_order else -1


def rival_nodes_at(eng, y: int, q: int) -> List[Tuple[str, int]]:
    """(name, node index) of every rival in the market at the end of quarter (y, q), from Rival.history."""
    t = _now(y, q)
    out = []
    for r in eng.rivals:
        if not r.active(t):
            continue
        best = -1
        for entry in r.history:
            d, node = entry.rsplit(" ", 1)
            if _now(*_yq(d)) <= t:
                best = max(best, _node_idx(eng, node))
        if best >= 0:
            out.append((r.name, best))
    return out


def tech_rank(eng, y: int, q: int, player_node: str) -> dict:
    """1 + number of rivals strictly ahead of the player's node at (y, q); also who leads."""
    p = _node_idx(eng, player_node)
    rv = rival_nodes_at(eng, y, q)
    ahead = sorted([(i, n) for n, i in rv if i > p], reverse=True)
    return {"rank": 1 + len(ahead), "of": 1 + len(rv),
            "leader": (ahead[0][1] if ahead else None),
            "leader_node": (eng.node_order[ahead[0][0]] if ahead else None)}


def _trailing(hist: List[dict], end: int, key: str, n: int = 4) -> Optional[float]:
    """Sum of ``key`` over the n quarters ending at index end (exclusive); None if fewer than n."""
    if end < n:
        return None
    return sum(h.get(key, 0.0) for h in hist[end - n:end])


# ---------------------------------------------------------------- chapters
def _chapters(eng) -> List[dict]:
    start = eng.companies[eng.company]["start_year"]
    return [c for c in data()["chapters"] if c["to"] >= start]


def _eval_goal(eng, goal: dict, hist: List[dict], lo: int, hi: int, closed: bool) -> dict:
    """lo..hi = history indices of this chapter's quarters (hi exclusive). Returns status + progress."""
    kind = goal["type"]
    qs = hist[lo:hi]
    status, progress, value, target = "pending", 0.0, None, None
    if kind == "node_by":
        tgt = _node_idx(eng, goal["node"])
        best = max([_node_idx(eng, h.get("node")) for h in qs] + [_node_idx(eng, eng.player.best_node) if not closed else -1])
        target, value = goal["node"], (eng.node_order[best] if best >= 0 else None)
        if best >= tgt:
            status, progress = "met", 1.0
        else:
            first = max(0, tgt - 4)
            progress = max(0.0, (best - first) / max(1, tgt - first))
            if closed:
                status = "failed"
    elif kind == "tech_lead":
        if qs:
            y, q = _yq(qs[-1]["date"])
            r = tech_rank(eng, y, q, qs[-1].get("node"))
        else:
            r = tech_rank(eng, eng.year, eng.quarter, eng.player.best_node)
        value, target = r["rank"], 1
        progress = 1.0 if r["rank"] == 1 else 1.0 / r["rank"]
        if closed:
            status = "met" if r["rank"] == 1 else "failed"
        value = {"rank": r["rank"], "of": r["of"], "leader": r["leader"], "leader_node": r["leader_node"]}
    elif kind in ("revenue_growth", "mcap_growth"):
        if kind == "revenue_growth":
            base = _trailing(hist, lo, "revenue")
            if base is None:
                base = _trailing(hist, min(hi, lo + 4), "revenue")
            cur = _trailing(hist, hi, "revenue") if hi - lo >= 4 or lo >= 4 else None
            target = 1 + goal["pct"]
        else:
            base = hist[lo - 1].get("market_cap") if lo >= 1 else (qs[0].get("market_cap") if qs else None)
            cur = qs[-1].get("market_cap") if qs else None
            target = goal["mult"]
        ratio = (cur / base) if (base and base > 0 and cur is not None) else None
        value = round(ratio, 3) if ratio is not None else None
        progress = 0.0 if ratio is None else max(0.0, min(1.0, (ratio - 1) / max(1e-9, target - 1)))
        if ratio is not None and ratio >= target and closed:
            status = "met"
        elif closed:
            status = "failed"
    elif kind == "clean_delivery":
        bad = sum(1 for h in qs if h.get("penalty", 0.0) > 1e-6)
        value, target = bad, goal.get("max_quarters", 0)
        if bad > target:
            status = "failed"
        elif closed:
            status = "met"
        progress = 0.0 if bad > target else 1.0 - bad / (target + 1)
    elif kind == "profit_years":
        years: Dict[int, List[float]] = {}
        for h in qs:
            years.setdefault(_yq(h["date"])[0], []).append(h.get("net_income", 0.0))
        done = {y: sum(v) for y, v in years.items() if len(v) == 4}
        losses = [y for y, v in done.items() if v <= 0]
        value, target = len(losses), 0
        if losses:
            status = "failed"
        elif closed:
            status = "met" if done else "failed"
        progress = 0.0 if losses else 1.0
    else:
        raise ValueError(f"unknown goal type '{kind}'")
    return {"id": goal["id"], "type": kind, "label_zh": goal["label_zh"], "label_en": goal["label_en"],
            "status": status, "progress": round(progress, 3), "value": value, "target": target}


def view(eng) -> Optional[dict]:
    """R-036 goal board: every chapter with goal statuses, medals and the overall grade. None when off."""
    if not goals_enabled(eng):
        return None
    hist = eng.history
    dates = [_yq(h["date"]) for h in hist]
    out, points, counted, current = [], 0, 0, None
    for ch in _chapters(eng):
        lo = next((i for i, (y, _) in enumerate(dates) if y >= ch["from"]), len(hist))
        hi = next((i for i, (y, _) in enumerate(dates) if y > ch["to"]), len(hist))
        closed = eng.year > ch["to"]          # the clock has moved past the chapter's last quarter
        if closed:
            status = "closed"
        elif eng.game_over is not None:       # bankrupt / delisted / acquired before the chapter ended
            status = "unreached"
        else:
            status = "current" if eng.year >= ch["from"] else "future"
        goals = [_eval_goal(eng, g, hist, lo, hi, closed) for g in ch["goals"]] if status in ("closed", "current") else []
        met = sum(1 for g in goals if g["status"] == "met")
        medal = MEDALS[met] if status == "closed" else None
        if status == "closed":
            points += met
            counted += 1
        elif status == "unreached":
            counted += 1
        row = {"id": ch["id"], "from": ch["from"], "to": ch["to"], "title_zh": ch["title_zh"],
               "title_en": ch["title_en"], "blurb_zh": ch.get("blurb_zh", ""), "blurb_en": ch.get("blurb_en", ""),
               "status": status, "goals": goals, "met": met, "medal": medal}
        if status == "current" and current is None:
            current = ch["id"]
        out.append(row)
    score = points / (3 * counted) if counted else 0.0
    grade = None
    if eng.game_over is not None and counted:
        grade = next(g for th, g in data()["grades"] if score >= th)
    return {"chapters": out, "current": current, "points": points, "max_points": 3 * counted,
            "score": round(score, 3), "grade": grade,
            "medals": {m: sum(1 for c in out if c["medal"] == m) for m in ("gold", "silver", "bronze")}}


# ---------------------------------------------------------------- R-037 annual report card
def year_report(eng) -> Optional[dict]:
    """The latest completed calendar year: totals, YoY change, tech rank, node share and new records."""
    if not year_report_enabled(eng):
        return None
    hist = eng.history
    if len(hist) < 4 or not hist[-1]["date"].endswith("Q4"):
        return None
    year = _yq(hist[-1]["date"])[0]
    cur = hist[-4:]
    if any(_yq(h["date"])[0] != year for h in cur):
        return None

    def tot(rows, k):
        return sum(h.get(k, 0.0) for h in rows)

    rev, ni, pen = tot(cur, "revenue"), tot(cur, "net_income"), tot(cur, "penalty")
    prev = hist[-8:-4] if len(hist) >= 8 else []
    prev_rev = tot(prev, "revenue") if prev else None
    mcap = cur[-1].get("market_cap", 0.0)
    prev_mcap = prev[-1].get("market_cap") if prev else None
    rank = tech_rank(eng, year, 4, cur[-1].get("node"))
    # earlier full years for records
    by_year: Dict[int, List[dict]] = {}
    for h in hist[:-4]:
        by_year.setdefault(_yq(h["date"])[0], []).append(h)
    full = [v for v in by_year.values() if len(v) == 4]
    records = []
    if full:
        if rev > max(tot(v, "revenue") for v in full):
            records.append("revenue")
        if ni > 0 and ni > max(tot(v, "net_income") for v in full):
            records.append("net_income")
        if mcap > max(h.get("market_cap", 0.0) for h in hist[:-4]):
            records.append("market_cap")
        was_first = any(tech_rank(eng, y, 4, v[-1].get("node"))["rank"] == 1 for y, v in by_year.items() if len(v) == 4)
        if rank["rank"] == 1 and not was_first:
            records.append("first_tech_lead")
    shares = None
    try:
        from . import competitors as comp
        node = eng.player.best_node
        sh = comp.shares(eng, node)
        shares = {"node": node, "player": round(sh.get("player", 0.0), 3),
                  "top_rival": max(((k, v) for k, v in sh.items() if k != "player"), key=lambda kv: kv[1],
                                   default=(None, 0.0))[0]}
    except Exception:       # defensive: a projection must never break state()
        shares = None
    stars = 0
    stars += 1 if (prev_rev and rev > prev_rev) else 0
    stars += 1 if ni > 0 else 0
    stars += 1 if rank["rank"] == 1 else 0
    stars += 1 if pen <= 1e-6 else 0
    stars += 1 if records else 0
    return {"year": year, "revenue": round(rev, 1), "net_income": round(ni, 1), "penalty": round(pen, 1),
            "revenue_yoy": (round(rev / prev_rev - 1, 3) if prev_rev else None),
            "market_cap": round(mcap, 0),
            "market_cap_yoy": (round(mcap / prev_mcap - 1, 3) if prev_mcap else None),
            "rank": rank, "share": shares, "records": records, "stars": stars}
