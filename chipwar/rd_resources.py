"""Multi-resource R&D recipes (R-035, owner playtest 2026-12-22: "the tech tree should need a combination
of resources, not just money"). Off unless config "rd_resources".enabled; when off nothing here runs and
the engine is bit-identical to before.

Resources (player.res holds the stock, player.res_progress[tid] what is already committed to a tech):
  labor   研發人力        produced every quarter: base + R&D team members (rd_team.py), capped stock
  energy  廠務能源        produced every quarter: base + per operational fab (power and ultrapure water)
  wafer   矽晶圓          bought, quarterly quota at the base unit price, emergency buys at a premium
  chem    化學品與特殊氣體  bought, as wafer
  rare    稀有金屬        bought, as wafer; only techs from rare_from_year on need it
製程數據 (rd_materials.py process data) is NOT an ingredient: the owner approved it on 2026-12-02 as a
bonus that is never required, so it keeps cutting the next node's money cost.

Recipe of a tech (static, from base_cost so it does not move with the early/late price curve):
  units[r] = round(weight[kind][r] x S / (unit_value[r] x E))   S = techtree base cost (億),
                                                                E = anchor node R&D / first node R&D
  so a recipe has about the same unit counts in every era (like a fixed pack recipe).
Money: research money needed = tech_cost x (1 - weights of the bought materials it uses). Buying those
materials at the base unit price (unit_value x current era scale) costs the rest, so money spent is the
same as before (value-neutral); labor and energy are gates that money cannot buy.
A tech completes when its money target is reached AND every resource in its recipe is committed.
Stock flows into techs in progress automatically (research() and every quarter start).
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Dict

from .finance import ActionError

if TYPE_CHECKING:
    from .engine import SemiconductorEngine

RESOURCES = ("labor", "energy", "wafer", "chem", "rare")
BOUGHT = ("wafer", "chem", "rare")
LABELS = {"labor": ("研發人力", "Engineering labor"), "energy": ("廠務能源", "Utilities"),
          "wafer": ("矽晶圓", "Silicon wafers"), "chem": ("化學品與特殊氣體", "Chemicals & gases"),
          "rare": ("稀有金屬", "Rare metals")}


def cfg(eng: "SemiconductorEngine") -> dict:
    return eng.cfg.get("rd_resources") or {}


def enabled(eng: "SemiconductorEngine") -> bool:
    return bool(cfg(eng).get("enabled", False))


# ------------------------------------------------------------------ recipes
def recipe(eng: "SemiconductorEngine", tid: str) -> Dict[str, int]:
    """Units of each non-money resource the tech needs (resources it does not use are left out)."""
    cache = eng.__dict__.setdefault("_res_recipes", {})
    if tid in cache:
        return cache[tid]
    c, t = cfg(eng), eng.techs.techs[tid]
    weights = (c.get("weights") or {}).get(t["kind"], {})
    tree = eng.techs
    first = tree.node_rd[tree.node_order[0]]
    era = tree.node_rd[tree.anchor[tid]] / first
    s = tree.base_cost(tid, eng.cfg)
    uv = c.get("unit_value", {})
    out: Dict[str, int] = {}
    for r in RESOURCES:
        w = weights.get(r, 0.0)
        if w <= 0 or (r == "rare" and t["year"] < c.get("rare_from_year", 2001)):
            continue
        out[r] = max(1, int(round(w * s / (uv.get(r, 0.25) * era))))
    cache[tid] = out
    return out


def money_share(eng: "SemiconductorEngine", tid: str) -> float:
    """Part of tech_cost paid as research money; the bought materials it uses cover the rest."""
    if not enabled(eng):
        return 1.0
    weights = (cfg(eng).get("weights") or {}).get(eng.techs.techs[tid]["kind"], {})
    rec = recipe(eng, tid)
    return 1.0 - sum(weights.get(r, 0.0) for r in BOUGHT if r in rec)


def missing(eng: "SemiconductorEngine", tid: str) -> Dict[str, int]:
    have = eng.player.res_progress.get(tid, {})
    return {r: n - have.get(r, 0) for r, n in recipe(eng, tid).items() if have.get(r, 0) < n}


def ready(eng: "SemiconductorEngine", tid: str) -> bool:
    return not enabled(eng) or not missing(eng, tid)


# ------------------------------------------------------------------ stock and flows
def _stock(eng, r: str) -> float:
    return eng.player.res.get(r, 0.0)


def _take(eng, r: str, n: int):
    eng.player.res[r] = round(eng.player.res.get(r, 0.0) - n, 2)


def commit(eng: "SemiconductorEngine", tid: str) -> Dict[str, int]:
    """Move whole units of stock into the tech's outstanding needs. Returns what moved."""
    if not enabled(eng) or tid in eng.player.researched:
        return {}
    moved: Dict[str, int] = {}
    have = eng.player.res_progress.setdefault(tid, {})
    for r, n in missing(eng, tid).items():
        k = min(n, int(_stock(eng, r) + 1e-9))
        if k > 0:
            _take(eng, r, k)
            have[r] = have.get(r, 0) + k
            moved[r] = k
    return moved


def commit_all(eng: "SemiconductorEngine"):
    """Every quarter start: stock flows into techs in progress, oldest investment first."""
    if not enabled(eng):
        return
    for tid in list(eng.player.rd_progress):
        commit(eng, tid)


def production(eng: "SemiconductorEngine") -> Dict[str, float]:
    c, co = cfg(eng), eng.player
    from . import rd_team as rdt
    lab = c.get("labor", {})
    labor = lab.get("base", 3.5)
    if rdt.enabled(eng):
        per = lab.get("per_member", {"R": 2, "SR": 4, "SSR": 6})
        labor += sum(per.get(m["rarity"], 0) for m in co.rd_team)
    en = c.get("energy", {})
    fabs = sum(1 for f in co.fabs if f.operational)
    return {"labor": labor, "energy": en.get("base", 1.0) + en.get("per_fab", 1.0) * fabs}


def cap(eng: "SemiconductorEngine", r: str) -> float:
    c = cfg(eng)
    if r in BOUGHT:
        return c.get("stock_quarters", {}).get(r, 6) * quota(eng, r)
    return c.get("stock_quarters", {}).get(r, 8) * production(eng)[r]


def quarter_end(eng: "SemiconductorEngine"):
    """Labor and utilities for the quarter, capped stock; quotas reset for the next quarter."""
    if not enabled(eng):
        return
    co = eng.player
    for r, n in production(eng).items():
        co.res[r] = round(min(cap(eng, r), co.res.get(r, 0.0) + n), 2)
    co.res_bought = {}


# ------------------------------------------------------------------ buying materials
def quota(eng: "SemiconductorEngine", r: str) -> int:
    if r == "rare" and eng.year < cfg(eng).get("rare_from_year", 2001):
        return 0
    return int((cfg(eng).get("quota") or {}).get(r, 3))


def unit_price(eng: "SemiconductorEngine", r: str, emergency: bool = False) -> float:
    from . import rd_team as rdt
    p = (cfg(eng).get("unit_value") or {}).get(r, 0.25) * rdt.era_scale(eng)
    return p * (cfg(eng).get("emergency_mult", 2.5) if emergency else 1.0)


def room(eng: "SemiconductorEngine", r: str, emergency: bool = False) -> int:
    """Units still buyable this quarter (normal quota, or the emergency quota on top of it)."""
    used = eng.player.res_bought.get(("e_" if emergency else "") + r, 0)
    q = quota(eng, r) * (cfg(eng).get("emergency_quota_mult", 1.0) if emergency else 1.0)
    return max(0, int(q) - used)


def buy(eng: "SemiconductorEngine", r: str, n: int, emergency: bool = False) -> dict:
    eng._require_no_event()
    if not enabled(eng):
        raise ActionError("res_disabled")
    if r not in BOUGHT:
        raise ActionError("res_not_for_sale", {"res": LABELS.get(r, (r, r))[0]})
    n = int(n)
    left = room(eng, r, emergency)
    if n <= 0 or n > left:
        raise ActionError("res_quota", {"res": LABELS[r][0], "left": left})
    cost = n * unit_price(eng, r, emergency)
    co = eng.player
    if cost > co.cash + 1e-9:
        raise ActionError("res_cash", {"cost": f"{cost:.1f}", "cash": f"{co.cash:.1f}"})
    if co.res.get(r, 0.0) + n > cap(eng, r) + 1e-9:
        raise ActionError("res_full", {"res": LABELS[r][0], "cap": f"{cap(eng, r):g}"})
    co.cash -= cost
    eng._q_rd += cost                          # materials are R&D spending in the quarterly P&L
    key = ("e_" if emergency else "") + r
    co.res_bought[key] = co.res_bought.get(key, 0) + n
    co.res[r] = round(co.res.get(r, 0.0) + n, 2)
    eng.log(f"研發材料：{'緊急' if emergency else ''}採購{LABELS[r][0]} {n} 單位，{cost:.1f} 億")
    return {"res": r, "units": n, "cost": cost}


def supply(eng: "SemiconductorEngine", tid: str, emergency: bool = False) -> Dict[str, int]:
    """Buy (within this quarter's quota, normal first then emergency if asked) what the tech still lacks
    beyond the stock, then commit. The 補料 button and the bots use it."""
    if not enabled(eng):
        return {}
    bought: Dict[str, int] = {}
    for r, n in missing(eng, tid).items():
        if r not in BOUGHT:
            continue
        need = n - int(_stock(eng, r) + 1e-9)
        for em in ((False, True) if emergency else (False,)):
            if need <= 0:
                break
            k = min(need, room(eng, r, em), int(max(0.0, cap(eng, r) - eng.player.res.get(r, 0.0))))
            k = min(k, int(eng.player.cash // max(1e-9, unit_price(eng, r, em))))
            if k > 0:
                buy(eng, r, k, em)
                bought[r] = bought.get(r, 0) + k
                need -= k
    commit(eng, tid)
    return bought


# ------------------------------------------------------------------ view
def view(eng: "SemiconductorEngine") -> dict:
    zh = eng.lang != "en"
    if not enabled(eng):
        return {"enabled": False}
    co = eng.player
    prod = production(eng)
    stock = []
    for r in RESOURCES:
        stock.append({"id": r, "label": LABELS[r][0 if zh else 1], "have": round(_stock(eng, r), 2),
                      "cap": round(cap(eng, r), 1),
                      "per_quarter": prod.get(r), "bought": r in BOUGHT,
                      "quota_left": room(eng, r) if r in BOUGHT else None,
                      "emergency_left": room(eng, r, True) if r in BOUGHT else None,
                      "price": round(unit_price(eng, r), 2) if r in BOUGHT else None,
                      "emergency_price": round(unit_price(eng, r, True), 2) if r in BOUGHT else None})
    techs = {}
    for tid in eng.research_targets():
        rec = recipe(eng, tid)
        have = co.res_progress.get(tid, {})
        techs[tid] = {"recipe": rec, "have": {r: have.get(r, 0) for r in rec},
                      "money": round(eng.tech_cost(tid) * money_share(eng, tid), 1),
                      "money_share": round(money_share(eng, tid), 3)}
    return {"enabled": True, "stock": stock, "techs": techs}


# ------------------------------------------------------------------ lint
def lint(config: dict, techs: list) -> list:
    """Data checks: each used kind has weights summing to 1 (money included), every resource with a
    weight has a source, numbers are positive."""
    errors = []
    c = config.get("rd_resources") or {}
    weights = c.get("weights") or {}
    for kind in sorted({t["kind"] for t in techs}):
        w = weights.get(kind)
        if w is None:
            errors.append(f"rd_resources.weights: no weights for tech kind '{kind}'")
            continue
        total = sum(w.values())
        if abs(total - 1.0) > 1e-6:
            errors.append(f"rd_resources.weights.{kind}: weights sum to {total:.3f}, not 1")
        for r, v in w.items():
            if r != "money" and r not in RESOURCES:
                errors.append(f"rd_resources.weights.{kind}: unknown resource '{r}'")
            if v < 0:
                errors.append(f"rd_resources.weights.{kind}.{r}: negative weight")
        if w.get("money", 0) <= 0:
            errors.append(f"rd_resources.weights.{kind}: money weight must be positive")
    used = {r for w in weights.values() for r, v in w.items() if v > 0 and r != "money"}
    sources = {"labor": (c.get("labor") or {}).get("base", 0) > 0,
               "energy": (c.get("energy") or {}).get("base", 0) > 0}
    sources.update({r: (c.get("quota") or {}).get(r, 0) > 0 for r in BOUGHT})
    for r in sorted(used):
        if not sources.get(r):
            errors.append(f"rd_resources: '{r}' is used by a recipe but has no source (base production or quota)")
    for r, v in (c.get("unit_value") or {}).items():
        if v <= 0:
            errors.append(f"rd_resources.unit_value.{r}: must be positive")
    return errors
