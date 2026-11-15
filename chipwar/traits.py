"""Company traits: data-driven historical handicaps (and perks) of a playable company.

Traits live in companies.json ("traits": [...]) and are copied onto the player's Company at the
start of a game; events can add more ({"add_trait": {...}} in an effect list). A trait is active
when from_year <= year <= until_year (both optional). All numbers are data.

Types
-----
tech_ban         {"techs": [...]}                       cannot research these techs (nor anything needing them)
client_ban       {"clients": [...]}                     these clients never place orders
client_wary      {"clients": [...] | "all", "value": p} each offer from them survives with probability p
price_mult       {"value": x}                           your wafer prices × x (sanctions discount, premium ...)
trust_gain_mult  {"value": x}                           trust gained per delivered contract × x
opex_mult        {"value": x}                           fab operating cost × x
share_mult       {"value": x}                           your competitive strength for orders and market share × x
rd_cost_mult     {"value": x, "min_tech_year": y}       R&D cost × x for techs whose year >= y
cash_shock       {"chance": p, "frac": [lo, hi]}        each quarter with probability p, cash += cash × U(lo, hi)
start_debt       {"amount": a, "rate": r, "quarters": q, "kind": "bond"|"bank"}   applied once at start
Every trait may carry label_zh / desc_zh for the UI.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Iterable, List

if TYPE_CHECKING:
    from .engine import SemiconductorEngine

TYPES = {"tech_ban", "client_ban", "client_wary", "price_mult", "share_mult", "trust_gain_mult", "opex_mult",
         "rd_cost_mult", "cash_shock", "start_debt"}
REQUIRED = {"tech_ban": ["techs"], "client_ban": ["clients"], "client_wary": ["clients", "value"],
            "price_mult": ["value"], "share_mult": ["value"], "trust_gain_mult": ["value"], "opex_mult": ["value"],
            "rd_cost_mult": ["value"], "cash_shock": ["chance", "frac"],
            "start_debt": ["amount", "rate", "quarters"]}


def is_active(eng: "SemiconductorEngine", t: dict) -> bool:
    return t.get("from_year", -10**9) <= eng.year <= t.get("until_year", 10**9)


def active(eng: "SemiconductorEngine", typ: str) -> Iterable[dict]:
    return (t for t in eng.player.traits if t["type"] == typ and is_active(eng, t))


def mult(eng: "SemiconductorEngine", typ: str) -> float:
    m = 1.0
    for t in active(eng, typ):
        m *= t["value"]
    return m


def banned_techs(eng: "SemiconductorEngine") -> set:
    out = set()
    for t in active(eng, "tech_ban"):
        out |= set(t["techs"])
    return out


def client_banned(eng: "SemiconductorEngine", name: str) -> bool:
    return any(name in t["clients"] for t in active(eng, "client_ban"))


def client_keep_prob(eng: "SemiconductorEngine", name: str) -> float:
    p = 1.0
    for t in active(eng, "client_wary"):
        if t["clients"] == "all" or name in t["clients"]:
            p *= t["value"]
    return p


def rd_cost_mult(eng: "SemiconductorEngine", tech_year: int) -> float:
    m = 1.0
    for t in active(eng, "rd_cost_mult"):
        if tech_year >= t.get("min_tech_year", -10**9):
            m *= t["value"]
    return m


def add(eng: "SemiconductorEngine", trait: dict, announce: bool = True):
    eng.player.traits.append(dict(trait))
    if announce and trait.get("label_zh"):
        eng.log(f"公司特性：{trait['label_zh']}")


def apply_start(eng: "SemiconductorEngine"):
    """One-off traits at game start."""
    from .models import Loan
    for t in eng.player.traits:
        if t["type"] == "start_debt":
            eng.player.loans.append(Loan(t.get("kind", "bond"), t["amount"], t["rate"], t["quarters"]))


def quarter_start(eng: "SemiconductorEngine"):
    """Random per-quarter traits (memory-cycle cash swings ...)."""
    co = eng.player
    for t in active(eng, "cash_shock"):
        if co.cash > 0 and eng.rng.random() < t["chance"]:
            lo, hi = t["frac"]
            delta = co.cash * eng.rng.uniform(lo, hi)
            co.cash += delta
            eng.log(f"{t.get('label_zh', '現金波動')}：現金 {delta:+.0f} 億")


def lint(traits: List[dict], tech_ids: set, client_names: set, where: str) -> List[str]:
    errors = []
    for t in traits:
        typ = t.get("type")
        if typ not in TYPES:
            errors.append(f"{where}: unknown trait type {typ}")
            continue
        for k in REQUIRED[typ]:
            if k not in t:
                errors.append(f"{where}: trait {typ} missing '{k}'")
        if typ == "tech_ban" and tech_ids is not None:
            errors += [f"{where}: tech_ban unknown tech {x}" for x in t.get("techs", []) if x not in tech_ids]
        if typ in ("client_ban", "client_wary") and t.get("clients") != "all" and client_names is not None:
            errors += [f"{where}: {typ} unknown client {x}" for x in t.get("clients", [])
                       if x not in client_names]
        if typ == "client_wary" and not 0 < t.get("value", 0) <= 1:
            errors.append(f"{where}: client_wary value must be in (0, 1]")
        if typ == "cash_shock" and not (len(t.get("frac", [])) == 2 and 0 < t.get("chance", 0) <= 1):
            errors.append(f"{where}: cash_shock needs chance in (0,1] and frac [lo, hi]")
    return errors
