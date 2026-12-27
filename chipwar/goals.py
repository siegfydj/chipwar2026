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


def company_adjust(eng) -> dict:
    """Per-company threshold handicap (data/goals.json company_adjust; PR-021). {} = the base thresholds."""
    return dict(data().get("company_adjust", {}).get(eng.company, {}))


def _adjusted(eng, goal: dict) -> dict:
    """The goal with this company's handicap applied: node_by later by node_shift nodes, growth targets'
    excess scaled by growth_scale, tech_lead relaxed to max_rank, clean_delivery allows extra_shortfalls more."""
    adj, g = company_adjust(eng), dict(goal)
    if g["type"] == "node_by" and adj.get("node_shift"):
        g["node"] = eng.node_order[max(0, _node_idx(eng, g["node"]) - int(adj["node_shift"]))]
    elif g["type"] == "revenue_growth" and "growth_scale" in adj:
        g["pct"] = round(g["pct"] * adj["growth_scale"], 3)
    elif g["type"] == "mcap_growth" and "growth_scale" in adj:
        g["mult"] = round(1 + (g["mult"] - 1) * adj["growth_scale"], 3)
    elif g["type"] == "tech_lead":
        g["max_rank"] = int(adj.get("max_rank", g.get("max_rank", 1)))
    elif g["type"] == "clean_delivery":
        g["max_quarters"] = int(g.get("max_quarters", 0)) + int(adj.get("extra_shortfalls", 0))
    return g


def _x(v: float) -> str:
    return f"{v:.2f}".rstrip("0").rstrip(".")


def _labels(eng, g: dict, ch: dict) -> Tuple[str, str]:
    """Goal text generated from the adjusted numbers, so per-company handicaps always read correctly."""
    t = g["type"]
    if t == "node_by":
        early = eng._node_year0.get(g["node"], 0) > ch["to"] if hasattr(eng, "_node_year0") else False
        return (f"量產 {g['node']} 製程" + ("（早於歷史）" if early else ""),
                f"Mass-produce {g['node']}" + (" (ahead of history)" if early else ""))
    if t == "tech_lead":
        k = g.get("max_rank", 1)
        if k <= 1:
            return f"{ch['to']} 年底製程不落後任何對手", f"No rival ahead on process at end of {ch['to']}"
        return f"{ch['to']} 年底製程排名前 {k}", f"Process rank top {k} at end of {ch['to']}"
    if t == "revenue_growth":
        return f"年營收成長到 {_x(1 + g['pct'])} 倍", f"Grow annual revenue {_x(1 + g['pct'])}×"
    if t == "mcap_growth":
        return f"市值成長到 {_x(g['mult'])} 倍", f"Grow market cap {_x(g['mult'])}×"
    if t == "clean_delivery":
        k = g.get("max_quarters", 0)
        return ("本章零短交", "No shortfall this chapter") if k == 0 else \
            (f"本章短交不超過 {k} 季", f"At most {k} shortfall quarter(s) this chapter")
    if t == "profit_years":
        return "本章每一年都獲利", "Profit every year this chapter"
    raise ValueError(f"unknown goal type '{t}'")


def _eval_goal(eng, goal: dict, hist: List[dict], lo: int, hi: int, closed: bool, ch: Optional[dict] = None) -> dict:
    """lo..hi = history indices of this chapter's quarters (hi exclusive). Returns status + progress."""
    goal = _adjusted(eng, goal)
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
        k = goal.get("max_rank", 1)
        target = k
        progress = 1.0 if r["rank"] <= k else k / r["rank"]
        if closed:
            status = "met" if r["rank"] <= k else "failed"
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
    zh, en = _labels(eng, goal, ch or {"to": 0})
    return {"id": goal["id"], "type": kind, "label_zh": zh, "label_en": en,
            "status": status, "progress": round(progress, 3), "value": value, "target": target}


# ---------------------------------------------------------------- chapter rewards (PR-021)
def rewards_cfg(eng) -> dict:
    return eng.cfg.get("goals", {}).get("rewards", {}) or {}


def rewards_enabled(eng) -> bool:
    return goals_enabled(eng) and bool(rewards_cfg(eng).get("enabled", False))


def _reward(eng, medal: Optional[str], hist: List[dict], hi: int, end_year: int) -> Optional[dict]:
    """What a medal pays: cash = share of the chapter's last 4 quarters of revenue; gold also delays the most
    advanced rival by gold_rival_delay_years (customers commit their next design to you first)."""
    if not medal:
        return None
    rc = rewards_cfg(eng)
    rev = _trailing(hist, hi, "revenue") or (sum(h.get("revenue", 0.0) for h in hist[:hi]) if hi else 0.0)
    out = {"cash": round(rev * rc.get("cash_pct_of_revenue", {}).get(medal, 0.0), 1), "rival": None,
           "rival_delay": 0.0}
    if medal == "gold" and rc.get("gold_rival_delay_years", 0) > 0:
        strength = {r.name: r.strength for r in eng.rivals}
        rv = rival_nodes_at(eng, end_year, 4)        # who led at the chapter's last quarter (stable on reload)
        if rv:
            top = max(rv, key=lambda ni: (ni[1], strength.get(ni[0], 0.0), ni[0]))
            out["rival"], out["rival_delay"] = top[0], float(rc["gold_rival_delay_years"])
    return out


def grant_chapter_reward(eng) -> Optional[dict]:
    """Engine hook, called once per quarter right after the clock advances. When the clock has just left a
    chapter (Q1 of the year after its last year) and the game goes on, pay that chapter's medal reward.
    Deterministic, no RNG, no saved state: the transition happens exactly once per chapter."""
    if not rewards_enabled(eng) or eng.quarter != 1 or eng.game_over is not None:
        return None
    if eng.year > eng.cfg["end_year"]:
        return None                            # the last chapter counts for the grade only
    ch = next((c for c in _chapters(eng) if c["to"] == eng.year - 1), None)
    if ch is None:
        return None
    v = view(eng)
    row = next(c for c in v["chapters"] if c["id"] == ch["id"])
    rw = row.get("reward")
    if not rw:
        eng.log(f"章節「{ch['title_zh']}」結束：未得獎牌")
        return None
    eng.player.cash += rw["cash"]
    msg = f"章節「{ch['title_zh']}」{ {'gold': '金', 'silver': '銀', 'bronze': '銅'}[row['medal']] }牌：獎勵現金 {rw['cash']:.1f} 億"
    if rw["rival"]:
        r = next(x for x in eng.rivals if x.name == rw["rival"])
        r.lag_offset += rw["rival_delay"]
        msg += f"；客戶優先把新設計交給我們，{r.name} 進度延後 {int(rw['rival_delay'] * 4)} 季"
    eng.log(msg)
    return rw


def view(eng) -> Optional[dict]:
    """R-036 goal board: every chapter with goal statuses, medals and the overall grade. None when off."""
    if not goals_enabled(eng):
        return None
    hist = eng.history
    dates = [_yq(h["date"]) for h in hist]
    out, points, counted, current = [], 0, 0, None
    rewards_on = rewards_enabled(eng)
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
        goals = [_eval_goal(eng, g, hist, lo, hi, closed, ch) for g in ch["goals"]] \
            if status in ("closed", "current") else []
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
        if rewards_on and ch["to"] < eng.cfg["end_year"]:
            if status == "closed":
                row["reward"] = _reward(eng, medal, hist, hi, ch["to"])
            elif status == "current":         # preview: what each medal would pay at today's revenue
                rc = rewards_cfg(eng).get("cash_pct_of_revenue", {})
                rev = _trailing(hist, len(hist), "revenue") or 0.0
                row["reward_preview"] = {m: round(rev * rc.get(m, 0.0), 1) for m in ("bronze", "silver", "gold")}
                row["reward_preview"]["gold_rival_delay"] = float(rewards_cfg(eng).get("gold_rival_delay_years", 0.0))
        if status == "current" and current is None:
            current = ch["id"]
        out.append(row)
    score = points / (3 * counted) if counted else 0.0
    grade = None
    if eng.game_over is not None and counted:
        grade = next(g for th, g in data()["grades"] if score >= th)
    return {"chapters": out, "current": current, "points": points, "max_points": 3 * counted,
            "score": round(score, 3), "grade": grade, "rewards": rewards_on,
            "company_adjust": company_adjust(eng),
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
