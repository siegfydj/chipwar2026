"""T18 technology licensing: buy a technology any rival has already completed, instantly, at a premium.

Spec: docs/design/TECH_LICENSING.md. Everything here is read-only; the one mutating action is
SemiconductorEngine.license_tech. With ``config.tech_licensing.enabled`` false nothing is offered,
the bot never licenses and no simulation result changes.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

DEFAULTS = {
    "enabled": False, "base_multiplier": 2.5, "per_extra_rival": 0.2, "per_year_age": 0.1,
    "floor": 2.0, "cap": 3.0, "relation": {"alliance": -0.1, "hostile": 0.25},
    "difficulty": {"easy": 0.9, "normal": 1.0, "hard": 1.15},
    "max_per_quarter": 1, "capability_fraction": 0.4, "bot_cash_fraction": 0.4,
    "kinds": ["node"],
}


def settings(eng) -> dict:
    s = dict(DEFAULTS)
    s.update(eng.cfg.get("tech_licensing", {}))
    return s


def enabled(eng) -> bool:
    return bool(eng.cfg.get("tech_licensing", {}).get("enabled", False))


def now(eng) -> float:
    return eng.year + (eng.quarter - 1) / 4


def rival_completed_year(eng, rival, tid: str, _memo: Optional[dict] = None) -> Optional[float]:
    """Year (fractional) at which `rival` is considered to have completed `tid`; None if not yet.

    Nodes: the rival's timeline (plus event lag) has been reached.
    Other techs (spec §2): either a prerequisite of a node the rival has reached, or every
    prerequisite is complete and the tech's historical year has passed.
    """
    memo = _memo if _memo is not None else {}
    if tid in memo:
        return memo[tid]
    memo[tid] = None                      # cycle guard
    techs = eng.techs.techs
    t = techs.get(tid)
    if t is None or not rival.active(eng.year):
        return None
    current = now(eng)
    result: Optional[float] = None
    if t["kind"] == "node":
        y = rival.timeline.get(tid)
        if y is not None and y + rival.lag_offset <= current:
            result = y + rival.lag_offset
    else:
        for node, y in rival.timeline.items():
            if node in techs and y + rival.lag_offset <= current and tid in eng.techs.closure(node):
                yy = y + rival.lag_offset
                result = yy if result is None else min(result, yy)
        if result is None and t["year"] <= current:
            years = [rival_completed_year(eng, rival, r, memo) for r in t.get("requires", [])]
            if all(y is not None for y in years):
                result = max([float(t["year"])] + [y for y in years if y is not None])
    memo[tid] = result
    return result


def rivals_with(eng, tid: str) -> List[Tuple[object, float]]:
    """Active rivals that have completed `tid`, earliest first."""
    out = []
    for r in eng.rivals:
        y = rival_completed_year(eng, r, tid)
        if y is not None:
            out.append((r, y))
    return sorted(out, key=lambda ry: (ry[1], ry[0].id))


def multiplier(eng, tid: str) -> Optional[float]:
    """Price multiplier m (spec §1), or None when no rival has the tech."""
    rs = rivals_with(eng, tid)
    if not rs:
        return None
    s = settings(eng)
    age = max(0.0, now(eng) - rs[0][1])
    m = s["base_multiplier"] - s["per_extra_rival"] * (len(rs) - 1) - s["per_year_age"] * age
    m = min(float(s["cap"]), max(float(s["floor"]), m))
    # relation adjustments (alliance/hostile) wait for T13; difficulty applies now
    m *= float(s.get("difficulty", {}).get(eng.difficulty, 1.0))
    return round(m, 4)


def price(eng, tid: str) -> Optional[float]:
    m = multiplier(eng, tid)
    return None if m is None else round(eng.tech_cost(tid) * m, 2)


def licensed_this_quarter(eng) -> int:
    return sum(1 for v in eng.player.licensed.values() if v.get("t") == eng.t)


def capability_factor(eng, tid: str) -> float:
    """Share of a tech's capability grant that counts when it was licensed rather than researched."""
    if tid in eng.player.licensed:
        return float(settings(eng)["capability_fraction"])
    return 1.0


def status(eng, tid: str) -> Dict:
    """UI projection for one tech (only meaningful when licensing is enabled)."""
    from .action_checks import checks
    rs = rivals_with(eng, tid)
    cks = checks(eng, "license", {"tech_id": tid})
    failed = next((c for c in cks if not c["ok"]), None)
    return {
        "rivals": [r.name for r, _ in rs],
        "first_year": int(rs[0][1]) if rs else None,
        "multiplier": multiplier(eng, tid),
        "price": price(eng, tid),
        "ok": failed is None,
        "reason": failed["label"] if failed else None,
        "reason_code": failed["code"] if failed else None,
        "licensed": eng.player.licensed.get(tid),
    }
