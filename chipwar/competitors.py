"""Rival foundries. They follow history with a lag and compete for offers, spot sales and price.

Rules
-----
* A rival covers every node up to its best node; its best node is the newest node in its
  `timeline` ({node: year reached}) with year + lag_offset <= now. Nodes missing from the
  timeline beyond its last entry are never reached (e.g. GF stops at 16nm).
* Each generated offer for node N is won by the player with probability
      share = P / (P + sum of strength of rivals covering N)
  where P = player_base_strength * trust / 50. Being alone on a node means share = 1.
  If a rival is ahead of the player's best node, leading-tier clients asking for the
  player's best node apply behind_penalty to the share.
* Wafer price on node N is multiplied by max(floor, 1 - price_pressure * sum(price_aggr)).
* Spot sales on node N are scaled by share.
Events can modify rivals via paths rival.<id>.<strength|lag_offset|price_aggr>.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Dict, List, Optional

if TYPE_CHECKING:
    from .engine import SemiconductorEngine

RIVAL_WRITABLE = ("strength", "lag_offset", "price_aggr")


@dataclass
class Rival:
    id: str
    name: str
    enter_year: float                   # first year in the market; a quarter fraction when R-030 moved it
    strength: float
    timeline: Dict[str, int]
    price_aggr: float = 1.0
    poach_aggr: float = 1.0             # T10: executive-poaching aggressiveness (executives.py)
    exit_year: float = 9999             # last year in the market (the whole year, as before); a fraction when moved
    lag_offset: float = 0.0             # years; events push a rival behind (+) or ahead (-)
    node: Optional[str] = None            # best node currently in production
    history: List[str] = field(default_factory=list)

    def active(self, now: float) -> bool:
        """In the market at ``now`` (year + (quarter - 1) / 4). With whole years this is the old
        ``enter_year <= year <= exit_year``; a moved exit year ends at the end of that (fractional) year."""
        return self.enter_year <= now < self.exit_year + 1

    def reached(self, node: str, now: float) -> bool:
        y = self.timeline.get(node)
        return y is not None and y + self.lag_offset <= now


def load_rivals(data: dict) -> List[Rival]:
    return [Rival(**r) for r in data["rivals"]]


def update(eng: "SemiconductorEngine"):
    """Advance rivals' technology. Called at the start of every quarter."""
    if not eng.comp_cfg.get("enabled", True):
        return
    now = eng.year + (eng.quarter - 1) / 4
    for r in eng.rivals:
        if not r.active(now):
            if r.node:
                eng.log(f"{r.name} 退出晶圓代工市場")
            r.node = None
            continue
        best = None
        for name in eng.node_order:
            if r.reached(name, now):
                best = name
        if best and best != r.node and (r.node is None or eng.node_order.index(best) > eng.node_order.index(r.node)):
            ahead = eng.node_order.index(best) > eng.node_order.index(eng.player.best_node)
            if r.node is not None or ahead:
                eng.log(f"{r.name} 宣布 {best} 量產" + ("（領先我方！）" if ahead else ""))
            r.node = best
            r.history.append(f"{eng.date} {best}")


def covering(eng: "SemiconductorEngine", node: str) -> List[Rival]:
    if not eng.comp_cfg.get("enabled", True):
        return []
    i = eng.node_order.index(node)
    return [r for r in eng.rivals if r.node and eng.node_order.index(r.node) >= i]


def rivals_ahead(eng: "SemiconductorEngine") -> List[Rival]:
    i = eng.node_order.index(eng.player.best_node)
    return [r for r in eng.rivals if r.node and eng.node_order.index(r.node) > i]


def player_strength(eng: "SemiconductorEngine") -> float:
    from .traits import mult
    return (eng.comp_cfg["player_base_strength"] * eng.diff["player_strength_mult"]
            * max(1.0, eng.player.trust) / 50 * mult(eng, "share_mult"))


def rival_weight(eng: "SemiconductorEngine", r: Rival, node: str) -> float:
    """A rival's pull on a node ramps up over market.rival_ramp_years after it reaches it."""
    y = r.timeline.get(node)
    if y is None:                       # older node than its timeline lists: long established
        return r.strength
    now = eng.year + (eng.quarter - 1) / 4
    ramp = eng.market_cfg.get("rival_ramp_years", 0) or 0
    age = now - (y + r.lag_offset)
    return r.strength * (1.0 if ramp <= 0 else max(0.0, min(1.0, age / ramp)))


def shares(eng: "SemiconductorEngine", node: str) -> dict:
    """{"player": s, <rival name>: s, ...} market shares on a node (sum = 1)."""
    rivals = covering(eng, node)
    p = player_strength(eng)
    w = {r.name: rival_weight(eng, r, node) for r in rivals}
    tot = p + sum(w.values())
    out = {"player": p / tot}
    out.update({k: v / tot for k, v in w.items()})
    return out


def share(eng: "SemiconductorEngine", node: str, leading: bool = False) -> float:
    rivals = covering(eng, node)
    if not rivals:
        s = 1.0
    else:
        p = player_strength(eng)
        s = p / (p + sum(rival_weight(eng, r, node) for r in rivals))
    if leading and node == eng.player.best_node and rivals_ahead(eng):
        s *= eng.comp_cfg["behind_penalty"]
    return s


def price_factor(eng: "SemiconductorEngine", node: str) -> float:
    c = eng.comp_cfg
    aggr = sum(r.price_aggr for r in covering(eng, node))
    pp = c["price_pressure"] * eng.diff["price_pressure_mult"]
    return max(c["price_pressure_floor"], 1 - pp * aggr)


def pick_winner(eng: "SemiconductorEngine", node: str) -> Optional[Rival]:
    rivals = covering(eng, node)
    if not rivals:
        return None
    ws = [rival_weight(eng, r, node) for r in rivals]
    x = eng.rng.uniform(0, sum(ws))
    for r, w in zip(rivals, ws):
        x -= w
        if x <= 0:
            return r
    return rivals[-1]


def get_rival(eng: "SemiconductorEngine", rid: str) -> Rival:
    for r in eng.rivals:
        if r.id == rid:
            return r
    raise ValueError(f"unknown rival {rid}")
