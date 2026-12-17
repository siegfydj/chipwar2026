"""Data-driven historical event system. Event definitions live in data/events.json.

Event schema
------------
{
  "id": "asian_crisis_1997",            unique
  "title": "亞洲金融風暴",
  "text": "...",                        flavour text shown to the player
  "once": true,                         default true
  "trigger": {
     "year": 1997, "quarter": 3,        exact date (either may be omitted)
     "year_min": 1995, "year_max": 2000, window
     "t_min": 32, "t_max": 55,          quarter-level window (quarter index = eng.t); set by R-030 when a window is moved
     "chance": 0.3,                     per-quarter probability once eligible (default 1)
     "conditions": [ {"path": "company.cash", "op": "<", "value": 50} ]
  },
  "effects": [ ... ],                   applied immediately (events without choices)
  "choices": [                          player must pick one
     {"label": "...", "requires": [conditions], "effects": [ ... ], "result": "text"}
  ]
}

Effect: {"path": "market.demand_mult", "op": "add|mul|set", "value": 0.8, "duration": 4}
  `duration` (quarters) makes it temporary; it is reverted on expiry (add/mul only).

Paths: company.<cash|trust|yield_all|...>, market.<base_rate|demand_mult|price_mult|sentiment>,
       rival.<id>.<strength|lag_offset|price_aggr>   (ids in data/competitors.json)
"""
from __future__ import annotations

import operator
from typing import TYPE_CHECKING, List, Optional

if TYPE_CHECKING:
    from .engine import SemiconductorEngine

OPS = {"<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge,
       "==": operator.eq, "!=": operator.ne}

READ_ONLY = {"company.debt", "company.stake", "company.best_node_year", "company.listed",
             "company.fab_count"}


def _absent_rival(eng: "SemiconductorEngine", path: str) -> bool:
    """rival.<id>.x where <id> is the company the player runs (so it is not a rival): ignored."""
    if not path.startswith("rival."):
        return False
    rid = path.split(".")[1]
    return all(r.id != rid for r in eng.rivals) and rid == getattr(eng, "company", None)


def _root(eng: "SemiconductorEngine", path: str):
    root, attr = path.split(".", 1)
    if root == "rival":
        from .competitors import RIVAL_WRITABLE, get_rival
        rid, attr = attr.split(".", 1)
        if attr not in RIVAL_WRITABLE:
            raise ValueError(f"rival attribute not writable: {attr}")
        return get_rival(eng, rid), attr
    obj = {"company": eng.player, "market": eng.market}.get(root)
    if obj is None:
        raise ValueError(f"unknown path root: {path}")
    return obj, attr


def get_value(eng: "SemiconductorEngine", path: str):
    co = eng.player
    if path == "company.yield_all":
        fabs = [f for f in co.fabs if f.operational]
        return sum(f.yield_rate for f in fabs) / len(fabs) if fabs else 0.0
    if path == "company.best_node_year":
        return eng.tech_tree[co.best_node].year
    if path == "company.fab_count":
        return len(co.fabs)
    if _absent_rival(eng, path):
        return 0.0
    obj, attr = _root(eng, path)
    return getattr(obj, attr)


def _apply(eng: "SemiconductorEngine", path: str, op: str, value: float):
    if path in READ_ONLY:
        raise ValueError(f"{path} is read-only")
    if path == "company.yield_all":
        for f in eng.player.fabs:
            f.yield_rate = _combine(f.yield_rate, op, value)
            f.yield_rate = min(eng.cfg["yield_cap"], max(0.05, f.yield_rate))
        return
    if _absent_rival(eng, path):
        return
    obj, attr = _root(eng, path)
    setattr(obj, attr, _combine(getattr(obj, attr), op, value))
    if path == "company.trust":
        eng.player.trust = min(100.0, max(0.0, eng.player.trust))


def _combine(cur: float, op: str, value: float) -> float:
    if op == "add":
        return cur + value
    if op == "mul":
        return cur * value
    if op == "set":
        return value
    raise ValueError(f"unknown op {op}")


def apply_effects(eng: "SemiconductorEngine", effects: List[dict], source: str = ""):
    for e in effects:
        if "add_trait" in e:
            from .traits import add
            add(eng, e["add_trait"])
            continue
        if e.get("path") == "company.rd_cost_mult" and not eng.cfg.get("event_rd_effects", {}).get("enabled", False):
            continue                    # R&D-cost event effects stay off until balance passes
        dur = e.get("duration")
        if dur:
            eng.add_modifier(e["path"], e["op"], e["value"], dur, source)
        else:
            _apply(eng, e["path"], e["op"], e["value"])


def revert(eng: "SemiconductorEngine", path: str, op: str, value: float):
    if op == "add":
        _apply(eng, path, "add", -value)
    elif op == "mul":
        _apply(eng, path, "mul", 1 / value)


def conditions_met(eng: "SemiconductorEngine", conds: Optional[List[dict]]) -> bool:
    for c in conds or []:
        if not OPS[c["op"]](get_value(eng, c["path"]), c["value"]):
            return False
    return True


def is_eligible(eng: "SemiconductorEngine", ev: dict) -> bool:
    if ev.get("once", True) and ev["id"] in eng.fired_events:
        return False
    if ev.get("only_company") and ev["only_company"] != getattr(eng, "company", "tsmc"):
        return False
    if getattr(eng, "company", "tsmc") in ev.get("exclude_company", []):
        return False
    t = ev.get("trigger", {})
    if "year" in t and t["year"] != eng.year:
        return False
    if "quarter" in t and t["quarter"] != eng.quarter:
        return False
    if eng.year < t.get("year_min", -10**9) or eng.year > t.get("year_max", 10**9):
        return False
    if eng.t < t.get("t_min", -10**9) or eng.t > t.get("t_max", 10**9):
        return False
    return conditions_met(eng, t.get("conditions"))


def roll_event(eng: "SemiconductorEngine") -> Optional[dict]:
    """Pick at most one event for this quarter. Dated events take priority."""
    eligible = [e for e in eng.event_defs if is_eligible(eng, e)]
    eligible.sort(key=lambda e: 0 if "year" in e.get("trigger", {}) else 1)
    for ev in eligible:
        if eng.rng.random() < ev.get("trigger", {}).get("chance", 1.0):
            return ev
    return None


def available_choices(eng: "SemiconductorEngine", ev: dict) -> List[bool]:
    return [conditions_met(eng, ch.get("requires")) for ch in ev.get("choices", [])]
