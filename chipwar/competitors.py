"""Rival foundries. They follow history with a lag and compete for offers, spot sales and price.

Rules
-----
* A rival covers every node up to its best node; its best node is the newest one with
  node.year + lag <= now (capped by max_node). lag comes from lag_schedule + lag_offset.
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
from typing import TYPE_CHECKING, List, Optional

if TYPE_CHECKING:
    from .engine import SemiconductorEngine

RIVAL_WRITABLE = ("strength", "lag_offset", "price_aggr")


@dataclass
class Rival:
    id: str
    name: str
    enter_year: int
    strength: float
    lag_schedule: List[List[float]]
    price_aggr: float = 1.0
    exit_year: int = 9999
    max_node: Optional[str] = None
    lag_offset: float = 0.0
    node: Optional[str] = None            # best node currently in production
    history: List[str] = field(default_factory=list)

    def active(self, year: int) -> bool:
        return self.enter_year <= year <= self.exit_year

    def lag(self, year: int) -> float:
        lag = self.lag_schedule[0][1]
        for y, l in self.lag_schedule:
            if year >= y:
                lag = l
        return lag + self.lag_offset


def load_rivals(data: dict) -> List[Rival]:
    return [Rival(**r) for r in data["rivals"]]


def update(eng: "SemiconductorEngine"):
    """Advance rivals' technology. Called at the start of every quarter."""
    if not eng.comp_cfg.get("enabled", True):
        return
    now = eng.year + (eng.quarter - 1) / 4
    for r in eng.rivals:
        if not r.active(eng.year):
            if r.node:
                eng.log(f"{r.name} 退出晶圓代工市場")
            r.node = None
            continue
        best = None
        for name in eng.node_order:
            if eng.tech_tree[name].year + r.lag(eng.year) <= now:
                best = name
            if name == r.max_node:
                break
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
    return eng.comp_cfg["player_base_strength"] * max(1.0, eng.player.trust) / 50


def share(eng: "SemiconductorEngine", node: str, leading: bool = False) -> float:
    rivals = covering(eng, node)
    if not rivals:
        s = 1.0
    else:
        p = player_strength(eng)
        s = p / (p + sum(r.strength for r in rivals))
    if leading and node == eng.player.best_node and rivals_ahead(eng):
        s *= eng.comp_cfg["behind_penalty"]
    return s


def price_factor(eng: "SemiconductorEngine", node: str) -> float:
    c = eng.comp_cfg
    aggr = sum(r.price_aggr for r in covering(eng, node))
    return max(c["price_pressure_floor"], 1 - c["price_pressure"] * aggr)


def pick_winner(eng: "SemiconductorEngine", node: str) -> Optional[Rival]:
    rivals = covering(eng, node)
    if not rivals:
        return None
    x = eng.rng.uniform(0, sum(r.strength for r in rivals))
    for r in rivals:
        x -= r.strength
        if x <= 0:
            return r
    return rivals[-1]


def get_rival(eng: "SemiconductorEngine", rid: str) -> Rival:
    for r in eng.rivals:
        if r.id == rid:
            return r
    raise ValueError(f"unknown rival {rid}")
