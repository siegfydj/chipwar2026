"""Technology tree with prerequisites (data/tech_tree.json).

Every process node of data/tech_nodes.json appears as a tech of kind "node" (same id); the other
techs (milestones, process modules, lithography, wafer sizes, packaging) are enablers that nodes
or other techs require. Research picks one available tech (all prerequisites done) and invests in it.

Cost of a tech (before the history multiplier of SemiconductorEngine.tech_cost):
  node     : tech_nodes.rd_cost × config.node_cost_scale
  enabler  : rd_cost_rel × rd_cost(anchor node) × config.enabler_cost_scale
             anchor = the earliest node that needs it (directly or transitively); for techs no node
             needs (e.g. packaging), the newest node it requires itself.

Effects applied when a tech is researched (also for starting techs):
  yield_bonus    added to the base yield of fabs built afterwards
  price_mult     multiplies the wafer price of the player's leading node (capped by config.tech_price_cap)
  fab_cost_mult  multiplies the cost of fabs built afterwards
  capacity_mult  multiplies the capacity of fabs built afterwards
  trust_bonus    one-off trust gain
  none           gate only
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Dict, List, Optional, Set

if TYPE_CHECKING:
    from .engine import SemiconductorEngine

EFFECT_TYPES = ("none", "yield_bonus", "price_mult", "fab_cost_mult", "capacity_mult", "trust_bonus")
KINDS = ("milestone", "node", "process", "litho", "wafer", "packaging")


class TechTree:
    def __init__(self, techs: List[dict], node_order: List[str], node_rd: Dict[str, float]):
        self.techs: Dict[str, dict] = {t["id"]: t for t in techs}
        self.order: List[str] = [t["id"] for t in techs]
        self.node_order = node_order
        self.node_rd = node_rd
        self._closure: Dict[str, Set[str]] = {}
        for tid in self.order:
            self.closure(tid)
        self.anchor: Dict[str, str] = {tid: self._anchor(tid) for tid in self.order}

    def closure(self, tid: str) -> Set[str]:
        """All prerequisites of tid (transitive), excluding tid itself."""
        if tid not in self._closure:
            out: Set[str] = set()
            for r in self.techs[tid]["requires"]:
                out.add(r)
                out |= self.closure(r)
            self._closure[tid] = out
        return self._closure[tid]

    def _anchor(self, tid: str) -> str:
        if self.techs[tid]["kind"] == "node":
            return tid
        for n in self.node_order:
            if tid in self.closure(n):
                return n
        own = [n for n in self.node_order if n in self.closure(tid)]
        return own[-1] if own else self.node_order[0]

    def base_cost(self, tid: str, cfg: dict) -> float:
        t = self.techs[tid]
        if t["kind"] == "node":
            return self.node_rd[tid] * cfg["node_cost_scale"]
        return t.get("rd_cost_rel", 0.5) * self.node_rd[self.anchor[tid]] * cfg["enabler_cost_scale"]

    def with_closure(self, ids) -> Set[str]:
        out = set(ids)
        for i in list(out):
            out |= self.closure(i)
        return out


def available(eng: "SemiconductorEngine") -> List[str]:
    from .traits import banned_techs
    done = set(eng.player.researched)
    banned = banned_techs(eng)
    tt = eng.techs
    return [tid for tid in tt.order if tid not in done and tid not in banned
            and all(r in done for r in tt.techs[tid]["requires"])]


def suggested_target(eng: "SemiconductorEngine") -> Optional[str]:
    """Cheapest available tech on the path to the next node; else the cheapest available tech."""
    avail = available(eng)
    if not avail:
        return None
    nxt = eng.next_research_node()
    if nxt:
        need = eng.techs.closure(nxt) | {nxt}
        path = [t for t in avail if t in need]
        if path:
            return min(path, key=eng.tech_cost)
    return min(avail, key=eng.tech_cost)


def apply_effect(eng: "SemiconductorEngine", tid: str, initial: bool = False):
    co = eng.player
    eff = eng.techs.techs[tid].get("effect", {"type": "none"})
    typ, val = eff.get("type", "none"), eff.get("value", 0)
    if typ == "yield_bonus":
        co.tech_yield += val
    elif typ == "price_mult":
        co.tech_price *= val
    elif typ == "fab_cost_mult":
        co.fab_cost_mult *= val
    elif typ == "capacity_mult":
        co.capacity_mult *= val
    elif typ == "trust_bonus" and not initial:
        co.trust = min(100.0, co.trust + val)
