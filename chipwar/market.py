"""Bounded foundry market: demand per node, the player's addressable share, oversupply pricing,
contract-risk forecasts. All numbers in data/market.json.

Rules
-----
* Total demand for node N (K wafers/quarter, all foundries):
      peak_fab_equiv * growth_per_year^(N.year - 1987) * fab_equiv(N) * lifecycle(age) * demand_mult * difficulty
  lifecycle: `early` before the historical year (pioneers), ramps to 1.0 over `ramp_years`, holds until
  `peak_years`, then declines `decline_per_year` down to `tail` (mature nodes never quite die).
* The player can sell at most demand × share on a node (share from competitors.share: rivals take the rest).
  contract_fraction of that is sold through contracts (offers), the remainder on the spot market.
* Oversupply: if the player's capacity on N exceeds its addressable demand, spot and new-offer prices fall
  by (capacity / addressable)^-oversupply_elasticity, floored at oversupply_floor.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Dict, List

from . import competitors as comp

if TYPE_CHECKING:
    from .engine import SemiconductorEngine


def lifecycle(eng: "SemiconductorEngine", age: float) -> float:
    lc = eng.market_cfg["lifecycle"]
    if age < 0:
        return lc["early"]
    if age < lc["ramp_years"]:
        return lc["early"] + (1 - lc["early"]) * age / lc["ramp_years"]
    if age < lc["peak_years"]:
        return 1.0
    return max(lc["tail"], 1.0 - lc["decline_per_year"] * (age - lc["peak_years"]))


def fab_equiv(eng: "SemiconductorEngine", node: str) -> float:
    n = eng.tech_tree[node]
    return n.fab_capacity * 3 * eng.market_cfg["fab_equiv_yield"]


def node_demand(eng: "SemiconductorEngine", node: str) -> float:
    m, n = eng.market_cfg, eng.tech_tree[node]
    now = eng.year + (eng.quarter - 1) / 4
    # the size of a node's market is its historical era's (R-030: a moved node keeps its size, only its timing moves)
    peak = m["peak_fab_equiv"] * m["growth_per_year"] ** (eng._node_year0[node] - eng.cfg["start_year"])
    return (peak * fab_equiv(eng, node) * lifecycle(eng, now - n.year)
            * eng.market.demand_mult * eng.diff["demand_mult"])


def addressable(eng: "SemiconductorEngine", node: str) -> float:
    return node_demand(eng, node) * comp.share(eng, node)


def oversupply_factor(eng: "SemiconductorEngine", node: str) -> float:
    m = eng.market_cfg
    cap = eng.capacity_by_node().get(node, 0.0)
    dem = addressable(eng, node)
    if cap <= dem or cap <= 0:
        return 1.0
    if dem <= 1e-9:
        return m["oversupply_floor"]
    return max(m["oversupply_floor"], (cap / dem) ** -m["oversupply_elasticity"])


def capacity_forecast(eng: "SemiconductorEngine", node: str, quarters: int) -> List[float]:
    """Good wafers per quarter on `node` for the next `quarters` quarters (current yields;
    fabs under construction count from the quarter they finish)."""
    out = []
    for q in range(quarters):
        cap = 0.0
        for f in eng.player.fabs:
            if f.node == node and f.quarters_to_complete - q <= 0:
                cap += f.capacity * 3 * f.yield_rate
        out.append(cap)
    return out


def offer_risk(eng: "SemiconductorEngine", index: int) -> Dict[str, float]:
    """Expected shortfall if offer `index` is accepted on top of existing contracts.
    New contracts are served last, so they absorb any shortfall."""
    o = eng.offers[index]
    caps = capacity_forecast(eng, o.tech_node, o.quarters_left)
    short_q, total_short = 0, 0.0
    for q, cap in enumerate(caps):
        committed = sum(c.wafers_per_quarter for c in eng.player.contracts
                        if c.tech_node == o.tech_node and c.quarters_left > q)
        short = min(o.wafers_per_quarter, max(0.0, committed + o.wafers_per_quarter - cap))
        if short > 1e-6:
            short_q += 1
            total_short += short
    k, rate = eng.cfg["wafers_to_yi"], eng.cfg["penalty_rate"]
    cancel_after = eng.market_cfg["relation"]["cancel_after_shortfalls"]
    return {
        "risky": short_q > 0,
        "quarters_short": short_q,
        "shortfall_per_quarter": round(total_short / max(1, o.quarters_left), 2),
        "expected_penalty": round(total_short * o.price_per_wafer * k * rate, 2),
        "cancel_risk": short_q >= cancel_after,
    }
