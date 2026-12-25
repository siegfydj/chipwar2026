"""T10 executives: five attributes, positions, stamina, loyalty, rival poaching, talent market,
player poaching and domain managers (docs/design/EXECUTIVES_FACTIONS.md, TECH_CAPABILITY.md §6).

All numbers live in config.json `executives`; the roster lives in data/executives.json.
With `executives.enabled = false` nothing here runs, nothing draws from eng.rng, and every
multiplier the engine asks for is exactly 1.0 / 0.0, so the game is bit-identical to pre-T10.

State (JSON-safe, saved as-is in save.py) lives in ``eng.execs``::

    {"staff":   {exec_id: {"position", "domain", "stamina", "loyalty", "salary", "hired_t",
                           "idle_q", "leave_q", "promoted_year", "bonus_year"}},
     "rivals":  {exec_id: rival_id},        # executives currently working for a rival
     "market":  [exec_id, ...],             # this year's talent-market candidates
     "market_year": int,
     "poach_tried": {exec_id: year},        # one player-poaching attempt per target per year
     "rival_lag": {rival_id: years},        # cumulative timeline gain from poaching (capped)
     "capability_bonus": {domain: points}}  # extra capability points from domain managers
"""
from __future__ import annotations

import copy
from typing import Dict, List, Optional

from .finance import ActionError

OFFICERS = ("ceo", "cto", "coo", "cso")
OFFICER_ATTR = {"cto": "research", "coo": "operations", "cso": "business"}
ATTRS = ("research", "operations", "business")
RANK = {None: 0, "fab_manager": 1, "cso": 2, "coo": 2, "cto": 2, "ceo": 3}


# ------------------------------------------------------------------ config / data
def cfg(eng) -> dict:
    return eng.cfg.get("executives", {})


def enabled(eng) -> bool:
    return bool(cfg(eng).get("enabled", False))


def definitions(eng) -> Dict[str, dict]:
    """Roster definitions by id, honouring the special_characters switch."""
    cache = getattr(eng, "_exec_defs", None)
    if cache is None:
        from .engine import load_json
        rows = load_json("executives.json")["executives"]
        if not cfg(eng).get("special_characters", True):
            rows = [r for r in rows if not r.get("special")]
        if cfg(eng).get("people_mode", "historical") == "fictional":
            # 架空登場: historical people are no longer tied to their real company and start post;
            # they join the open talent market in their years like any free executive.
            rows = [dict(r, home="any", start_position=None) if r.get("historical") else r for r in rows]
        # R-030 step 4: tenures and abilities follow the world's offset (unchanged at offset "none")
        world = getattr(eng, "world", None)
        if world is not None:
            from . import scenario
            rows = scenario.apply_people(rows, world, getattr(eng, "_start_year", eng.cfg["start_year"]),
                                         eng.cfg["end_year"])
        cache = {r["id"]: r for r in rows}
        eng._exec_defs = cache
    return cache


def _now(eng) -> float:
    return eng.year + (eng.quarter - 1) / 4


def _available(d: dict, year: int) -> bool:
    return d["available"][0] <= year <= d["available"][1]


def _kind(position: Optional[str]) -> Optional[str]:
    return position.split(":", 1)[0] if position else None


def usd_to_money(eng, musd: float) -> float:
    """USD million -> game money (億). Single conversion hook: the planned multi-currency / historical
    exchange-rate system replaces this fixed rate (config executives.salary_to_money) later."""
    return musd * cfg(eng)["salary_to_money"]


def quarterly_salary(eng, salary_musd: float) -> float:
    """USD million per year -> game money (億) per quarter."""
    return usd_to_money(eng, salary_musd) / 4


def headcount_cap(eng) -> int:
    h = cfg(eng)["headcount"]
    fabs = sum(1 for f in eng.player.fabs if f.operational)
    return int(min(h["max"], h["base"] + h["per_operational_fab"] * fabs))


# ------------------------------------------------------------------ state
def init_state(eng) -> Optional[dict]:
    if not enabled(eng):
        return None
    st = {"staff": {}, "rivals": {}, "market": [], "market_year": -1, "poach_tried": {},
          "rival_lag": {}, "capability_bonus": {}}
    eng.execs = st
    for eid, d in sorted(definitions(eng).items()):
        if d["home"] == eng.company and _available(d, eng.year):
            _join(eng, eid, announce=False)
            pos = d.get("start_position")       # historical start team: the post they held (no promotion bonus)
            if pos and _valid_position(eng, pos) and holder(eng, pos) is None:
                st["staff"][eid]["position"] = pos
    _rival_arrivals(eng)
    return st


def no_poach(eng, eid: str) -> bool:
    """Founders (data flag no_poach) are never poached by rivals or by the player."""
    return bool(definitions(eng)[eid].get("no_poach"))


def sanitize(eng) -> list:
    """Drop every executive id the current roster does not define (for example the special
    characters after `special_characters` was switched off, or rows removed from the data) from
    the saved staff, talent market, rival rosters and poaching history. Returns the dropped ids."""
    st, defs = eng.execs, definitions(eng)
    if not st:
        return []
    dropped = sorted({e for e in list(st["staff"]) + list(st["market"]) + list(st["rivals"])
                      + list(st["poach_tried"]) if e not in defs})
    for eid in dropped:
        st["staff"].pop(eid, None)
        st["rivals"].pop(eid, None)
        st["poach_tried"].pop(eid, None)
    st["market"] = [e for e in st["market"] if e in defs]
    return dropped


def _join(eng, eid: str, loyalty: Optional[float] = None, announce: bool = True):
    d = definitions(eng)[eid]
    eng.execs["staff"][eid] = {
        "position": None, "domain": None, "stamina": float(d["stamina"]),
        "loyalty": float(d["loyalty"] if loyalty is None else loyalty), "salary": float(d["salary"]),
        "hired_t": eng.t, "idle_q": 0, "leave_q": 0, "promoted_year": -1, "bonus_year": -1,
    }
    eng.execs["rivals"].pop(eid, None)
    if eid in eng.execs["market"]:
        eng.execs["market"].remove(eid)
    if announce:
        eng.log(f"高管加入：{name(eng, eid)}")


def name(eng, eid: str) -> str:
    d = definitions(eng)[eid]
    return d["name_en"] if eng.lang == "en" else d["name_zh"]


def _rival(eng, rid: str):
    return next((r for r in eng.rivals if r.id == rid), None)


def _rival_arrivals(eng):
    """Home executives of a rival company join that rival when their window opens."""
    st = eng.execs
    held = set(st["staff"]) | set(st["rivals"])
    for eid, d in sorted(definitions(eng).items()):
        if eid in held or d["home"] in ("any", eng.company) or not _available(d, eng.year):
            continue
        r = _rival(eng, d["home"])
        if r is not None and r.active(eng.now):
            st["rivals"][eid] = r.id


def _retirements(eng):
    st = eng.execs
    for eid in sorted(st["staff"]):
        if eng.year > definitions(eng)[eid]["available"][1]:
            del st["staff"][eid]
            eng.log(f"高管退休：{name(eng, eid)}")
    for eid in sorted(st["rivals"]):
        r = _rival(eng, st["rivals"][eid])
        if eng.year > definitions(eng)[eid]["available"][1] or r is None or not r.active(eng.now):
            del st["rivals"][eid]


def _talent_market(eng):
    """Once a year: 3-5 candidates (more with higher customer trust). Unhired home executives of
    the player's company always appear; the rest are drawn from free 'any' executives."""
    c, st = cfg(eng)["talent_market"], eng.execs
    size = c["size_min"] + sum(1 for x in c["trust_for_extra"] if eng.player.trust >= x)
    size = min(c["size_max"], size)
    held = set(st["staff"]) | set(st["rivals"])
    free = [eid for eid, d in sorted(definitions(eng).items())
            if eid not in held and _available(d, eng.year)]
    home = [eid for eid in free if definitions(eng)[eid]["home"] == eng.company]
    pool = [eid for eid in free if definitions(eng)[eid]["home"] == "any"]
    pick = home[:size]
    if len(pick) < size and pool:
        pick += eng.rng.sample(pool, min(len(pool), size - len(pick)))
    st["market"], st["market_year"] = pick, eng.year
    if pick:
        eng.log(f"人才市場開放：{len(pick)} 位候選高管")


def quarter_start(eng):
    if not enabled(eng):
        return
    if eng.execs is None:
        init_state(eng)
    _retirements(eng)
    _rival_arrivals(eng)
    _vacate_missing_fabs(eng)
    if eng.quarter == cfg(eng)["talent_market"]["quarter"] and eng.execs["market_year"] != eng.year:
        _talent_market(eng)


def _vacate_missing_fabs(eng):
    names = {f.name for f in eng.player.fabs}
    for s in eng.execs["staff"].values():
        if _kind(s["position"]) == "fab_manager" and s["position"].split(":", 1)[1] not in names:
            s["position"] = None


# ------------------------------------------------------------------ effects
def _factor(eng, s: dict) -> float:
    """Effect strength from stamina: 0 on leave, halved below the threshold."""
    if s["leave_q"] > 0:
        return 0.0
    return 0.5 if s["stamina"] < cfg(eng)["stamina"]["half_effect_below"] else 1.0


def holder(eng, position: str) -> Optional[str]:
    if not enabled(eng) or not eng.execs:
        return None
    return next((eid for eid, s in sorted(eng.execs["staff"].items()) if s["position"] == position), None)


def _dev(eng, attr: str, k: float, fab: Optional[str] = None) -> float:
    """Sum of (attribute − 50) × k over the officer for `attr`, the CEO (1/3) and a fab manager."""
    e = cfg(eng)["effects"]
    staff, defs = eng.execs["staff"], definitions(eng)
    dev = 0.0
    slots = [(p, 1.0) for p, a in OFFICER_ATTR.items() if a == attr] + [("ceo", e["ceo_share"])]
    if fab is not None and attr == "operations":
        slots.append((f"fab_manager:{fab}", 1.0))
    for pos, share in slots:
        eid = holder(eng, pos)
        if eid is not None:
            dev += (defs[eid][attr] - 50) * k * share * _factor(eng, staff[eid])
    return dev


def _clamp_mult(eng, dev: float) -> float:
    e = cfg(eng)["effects"]
    return max(e["min_mult"], min(e["max_mult"], 1.0 + dev))


def rd_mult(eng) -> float:
    if not enabled(eng) or not eng.execs:
        return 1.0
    return _clamp_mult(eng, _dev(eng, "research", cfg(eng)["effects"]["k_research"]))


def learning_mult(eng, fab: str) -> float:
    if not enabled(eng) or not eng.execs:
        return 1.0
    return _clamp_mult(eng, _dev(eng, "operations", cfg(eng)["effects"]["k_operations_learning"], fab))


def yield_cap_bonus(eng, fab: str) -> float:
    if not enabled(eng) or not eng.execs:
        return 0.0
    return _dev(eng, "operations", cfg(eng)["effects"]["k_operations_yield_cap"], fab)


def trust_mult(eng) -> float:
    if not enabled(eng) or not eng.execs:
        return 1.0
    return _clamp_mult(eng, _dev(eng, "business", cfg(eng)["effects"]["k_business_trust"]))


def relation_mult(eng) -> float:
    if not enabled(eng) or not eng.execs:
        return 1.0
    return _clamp_mult(eng, _dev(eng, "business", cfg(eng)["effects"]["k_business_relation"]))


def payroll(eng) -> float:
    if not enabled(eng) or not eng.execs:
        return 0.0
    return sum(quarterly_salary(eng, s["salary"]) for s in eng.execs["staff"].values())


# ------------------------------------------------------------------ domain managers (TECH_CAPABILITY §6)
def _dm(eng) -> dict:
    return cfg(eng).get("domain_managers", {})


def domain_holder(eng, domain: str) -> Optional[str]:
    if not enabled(eng) or not eng.execs or not _dm(eng).get("enabled", False):
        return None
    return next((eid for eid, s in sorted(eng.execs["staff"].items()) if s["domain"] == domain), None)


def domain_mult(eng, domain: str, eid: Optional[str] = None) -> float:
    """m_d = clamp(1 + k × Σ w × (attr − 50)/100 + archetype bonus, min, max); stamina < 30 halves
    the effect, an executive on leave gives 1.0. `eid` previews a candidate."""
    eid = eid or domain_holder(eng, domain)
    if eid is None:
        return 1.0
    c, d, s = _dm(eng), definitions(eng)[eid], eng.execs["staff"].get(eid)
    dev = c["k"] * sum(w * (d[a] - 50) / 100 for a, w in c["weights"][domain].items())
    arch = d["archetype"]
    if arch == "rising_star":
        years = max(0.0, (eng.t - (s["hired_t"] if s else eng.t)) / 4)
        dev += min(c["archetype_bonus"], c["rising_star_per_year"] * int(years))
    elif domain in c["archetype_domains"].get(arch, []):
        dev += c["archetype_bonus"]
    if s is not None:
        dev *= _factor(eng, s)
    return max(c["min"], min(c["max"], 1.0 + dev))


def add_capability_points(eng, grants: Dict[str, float]):
    """Domain managers amplify earned capability points (never grant points on their own)."""
    if not enabled(eng) or not eng.execs or not _dm(eng).get("enabled", False):
        return
    bonus = eng.execs["capability_bonus"]
    for domain, pts in grants.items():
        if pts > 0:
            m = domain_mult(eng, domain)
            if m != 1.0:
                bonus[domain] = round(bonus.get(domain, 0.0) + pts * (m - 1.0), 4)


def tech_cost_mult(eng, tid: str) -> float:
    """Cost cutter heading a domain the tech grants points to: −5 % cash cost (once)."""
    if not enabled(eng) or not eng.execs or not _dm(eng).get("enabled", False):
        return 1.0
    grant = next((r.get("grant", {}) for r in eng.tech_capability_data.get("techs", []) if r["id"] == tid), {})
    for domain, pts in grant.items():
        eid = domain_holder(eng, domain)
        if pts > 0 and eid and definitions(eng)[eid]["archetype"] == "cost_cutter" \
                and eng.execs["staff"][eid]["leave_q"] == 0:
            return 1.0 - _dm(eng)["cost_cutter_cost_cut"]
    return 1.0


# ------------------------------------------------------------------ quarter end
def market_salary(eng, eid: str) -> float:
    c, d = cfg(eng)["loyalty"], definitions(eng)[eid]
    return max(c["market_salary_base"],
               c["market_salary_base"] + c["market_salary_per_point"] * (d["operations"] + d["research"] + d["business"] - 150))


def _load(eng, s: dict) -> float:
    load = cfg(eng)["stamina"]["load"]
    out = load.get(_kind(s["position"]), 0) if s["position"] else 0
    if s["domain"]:
        out += load["domain"]
    return out


def quarter_end(eng, net_income: float, revenue: float):
    if not enabled(eng) or not eng.execs:
        return
    sc, lc = cfg(eng)["stamina"], cfg(eng)["loyalty"]
    staff = eng.execs["staff"]
    prev = eng.history[-4]["revenue"] if len(eng.history) >= 4 else None
    for eid in sorted(staff):
        s = staff[eid]
        # stamina
        if s["leave_q"] > 0:
            s["leave_q"] -= 1
            if s["leave_q"] == 0:
                s["stamina"] = max(s["stamina"], sc["recover_after_leave"])
                eng.log(f"{name(eng, eid)} 休假結束，回到工作崗位")
        else:
            load = _load(eng, s)
            if load:
                s["stamina"] -= max(0.0, load - sc["assigned_recovery"])
                s["idle_q"] = 0
            else:
                s["stamina"] += sc["idle_recovery"]
                s["idle_q"] += 1
            s["stamina"] = max(0.0, min(sc["max"], s["stamina"]))
            if s["stamina"] < sc["leave_below"]:
                s["leave_q"] = sc["leave_quarters"]
                eng.log(f"⚠ {name(eng, eid)} 精力耗盡，請假 {sc['leave_quarters']} 季")
        # loyalty
        delta = 0.0
        if s["salary"] < market_salary(eng, eid) * lc["market_salary_tolerance"]:
            delta -= lc["underpaid_loss"]
        if net_income < 0:
            delta -= lc["net_loss_loss"]
        if s["idle_q"] >= lc["frozen_after_quarters"]:
            delta -= lc["frozen_loss"]
        if prev is not None and revenue > prev:
            delta += lc["growth_gain"]
        s["loyalty"] = max(0.0, min(lc["max"], s["loyalty"] + delta))
    _rival_poaching(eng)


def poach_risk(eng, eid: str) -> float:
    """Per-quarter probability that a rival poaches `eid` (0 at or above the threshold)."""
    s, thr = eng.execs["staff"][eid], cfg(eng)["loyalty"]["poach_threshold"]
    rivals = [r for r in eng.rivals if r.active(eng.now)]
    if s["loyalty"] >= thr or not rivals or no_poach(eng, eid):
        return 0.0
    aggr = sum(r.poach_aggr for r in rivals) / len(rivals)
    return min(1.0, cfg(eng)["rival_poaching"]["base_prob"] * (thr - s["loyalty"]) / thr * aggr)


def _rival_poaching(eng):
    c, st = cfg(eng)["rival_poaching"], eng.execs
    for eid in sorted(st["staff"]):
        p = poach_risk(eng, eid)
        if p <= 0 or eng.rng.random() >= p:
            continue
        rivals = [r for r in eng.rivals if r.active(eng.now)]
        r = eng.rng.choices(rivals, [x.poach_aggr for x in rivals])[0]
        del st["staff"][eid]
        st["rivals"][eid] = r.id
        used = st["rival_lag"].get(r.id, 0.0)
        gain = max(0.0, min(c["rival_lag_gain_years"], c["rival_lag_cap_years"] - used))
        if gain > 0:
            r.lag_offset -= gain
            st["rival_lag"][r.id] = round(used + gain, 4)
        eng.log(f"⚠ {r.name} 挖走了 {name(eng, eid)}")


# ------------------------------------------------------------------ player actions
def _require(eng):
    if not enabled(eng) or eng.execs is None:
        raise ActionError("exec_disabled")
    if eng.game_over:
        raise ActionError("game_over", {"reason": eng.game_over})
    if eng.pending_event:
        raise ActionError("pending_event")


def _staff(eng, eid: str) -> dict:
    s = eng.execs["staff"].get(eid)
    if s is None:
        raise ActionError("exec_not_staff", {"name": eid})
    return s


def _valid_position(eng, position: str) -> bool:
    if position in OFFICERS:
        return True
    if position.startswith("fab_manager:"):
        return position.split(":", 1)[1] in {f.name for f in eng.player.fabs}
    return False


def assign(eng, eid: str, position: Optional[str]) -> dict:
    """Give `eid` a position (one per person, one person per position); None clears it. A previous
    holder of the position becomes unassigned. Moving up the ladder is a promotion (loyalty +)."""
    _require(eng)
    s = _staff(eng, eid)
    if s["leave_q"] > 0 and position:
        raise ActionError("exec_on_leave", {"name": name(eng, eid)})
    if position and not _valid_position(eng, position):
        raise ActionError("exec_position", {"position": position})
    if position:
        other = holder(eng, position)
        if other and other != eid:
            eng.execs["staff"][other]["position"] = None
    old = s["position"]
    s["position"] = position
    if position and RANK[_kind(position)] > RANK[_kind(old)] and s["promoted_year"] != eng.year:
        lc = cfg(eng)["loyalty"]
        s["loyalty"] = min(lc["max"], s["loyalty"] + lc["promotion_gain"])
        s["promoted_year"] = eng.year
    return {"id": eid, "position": position}


def assign_domain(eng, eid: str, domain: Optional[str]) -> dict:
    _require(eng)
    if not _dm(eng).get("enabled", False):
        raise ActionError("exec_disabled")
    s = _staff(eng, eid)
    if domain and domain not in eng.tech_capability_data["domains"]:
        raise ActionError("exec_position", {"position": domain})
    if domain:
        other = domain_holder(eng, domain)
        if other and other != eid:
            eng.execs["staff"][other]["domain"] = None
    s["domain"] = domain
    return {"id": eid, "domain": domain}


def _check_headcount(eng):
    if len(eng.execs["staff"]) >= headcount_cap(eng):
        raise ActionError("exec_headcount", {"cap": headcount_cap(eng)})


def hire_cost(eng, eid: str) -> float:
    return quarterly_salary(eng, definitions(eng)[eid]["salary"]) * cfg(eng)["talent_market"]["signing_salary_quarters"]


def hire(eng, eid: str) -> dict:
    _require(eng)
    if eid not in eng.execs["market"]:
        raise ActionError("exec_not_in_market", {"name": eid})
    _check_headcount(eng)
    cost = hire_cost(eng, eid)
    if eng.player.cash < cost:
        raise ActionError("exec_cash", {"need": f"{cost:.1f}", "have": f"{eng.player.cash:.1f}"})
    eng.player.cash -= cost
    _join(eng, eid)
    return {"id": eid, "cost": cost}


def fire(eng, eid: str) -> dict:
    _require(eng)
    _staff(eng, eid)
    del eng.execs["staff"][eid]
    eng.log(f"高管離職：{name(eng, eid)}")
    return {"id": eid}


def bonus_cost(eng, eid: str) -> float:
    return quarterly_salary(eng, _staff(eng, eid)["salary"]) * cfg(eng)["loyalty"]["bonus_salary_quarters"]


def give_bonus(eng, eid: str) -> dict:
    _require(eng)
    s = _staff(eng, eid)
    if s["bonus_year"] == eng.year:
        raise ActionError("exec_cooldown", {"name": name(eng, eid)})
    cost = bonus_cost(eng, eid)
    if eng.player.cash < cost:
        raise ActionError("exec_cash", {"need": f"{cost:.1f}", "have": f"{eng.player.cash:.1f}"})
    lc = cfg(eng)["loyalty"]
    eng.player.cash -= cost
    s["loyalty"] = min(lc["max"], s["loyalty"] + lc["bonus_gain"])
    s["bonus_year"] = eng.year
    return {"id": eid, "cost": cost, "loyalty": s["loyalty"]}


def _negotiator_business(eng) -> float:
    for pos in ("cso", "ceo"):
        eid = holder(eng, pos)
        if eid is not None and eng.execs["staff"][eid]["leave_q"] == 0:
            return definitions(eng)[eid]["business"]
    return 50.0


def _ability_bonus(eng, key: str) -> float:
    """Sum of an ability bonus over working staff whose archetype or abilities carry it."""
    table = cfg(eng).get("abilities", {})
    out = 0.0
    for eid, s in sorted(eng.execs["staff"].items()):
        if s["leave_q"] > 0:
            continue
        d = definitions(eng)[eid]
        for ab in {d["archetype"], *d.get("abilities", [])}:
            out += table.get(ab, {}).get(key, 0.0)
    return out


def poach_chance(eng, eid: str) -> float:
    c, d = cfg(eng)["player_poaching"], definitions(eng)[eid]
    p = (c["base"] + (_negotiator_business(eng) - 50) * c["k_business"] - (d["loyalty"] - 50) * c["k_loyalty"]
         + _ability_bonus(eng, "player_poach_bonus"))
    return max(c["min"], min(c["max"], p))


def poach_cost(eng, eid: str) -> float:
    d = definitions(eng)[eid]
    return usd_to_money(eng, d["salary"]) * cfg(eng)["player_poaching"]["cost_salary_mult"]


def poach(eng, eid: str) -> dict:
    """Make an offer to a rival's executive. Cost (annual salary × multiple) is paid only on success;
    one attempt per target per year."""
    _require(eng)
    st = eng.execs
    if eid not in st["rivals"]:
        raise ActionError("exec_not_rival", {"name": eid})
    if no_poach(eng, eid):
        raise ActionError("exec_no_poach", {"name": name(eng, eid)})
    if st["poach_tried"].get(eid) == eng.year:
        raise ActionError("exec_cooldown", {"name": name(eng, eid)})
    _check_headcount(eng)
    cost = poach_cost(eng, eid)
    if eng.player.cash < cost:
        raise ActionError("exec_cash", {"need": f"{cost:.1f}", "have": f"{eng.player.cash:.1f}"})
    st["poach_tried"][eid] = eng.year
    chance = poach_chance(eng, eid)
    rid = st["rivals"][eid]
    r = _rival(eng, rid)
    if eng.rng.random() < chance:
        eng.player.cash -= cost
        _join(eng, eid, announce=False)
        loss = cfg(eng)["player_poaching"]["rival_lag_loss_years"]
        if loss and r is not None:
            r.lag_offset += loss
        eng.log(f"挖角成功：{name(eng, eid)} 從{r.name if r else rid}加入，簽約金 {cost:.1f} 億")
        return {"id": eid, "success": True, "cost": cost, "chance": chance}
    eng.log(f"挖角失敗：{name(eng, eid)} 婉拒了邀約")
    return {"id": eid, "success": False, "cost": 0.0, "chance": chance}


# ------------------------------------------------------------------ bot / "delegate"
def auto_manage(eng) -> List[str]:
    """Simple deterministic manager for the simulation bot (and a 'delegate' button): hire the best
    affordable candidate while under the cap, rest exhausted people, fill officer posts, fab-manager
    posts and domains by the matching attribute, and pay a bonus to anyone near the poaching line."""
    if not enabled(eng) or eng.execs is None or eng.game_over or eng.pending_event:
        return []
    done, defs, st = [], definitions(eng), eng.execs
    co = eng.player
    for eid in sorted(st["market"], key=lambda e: -(defs[e]["operations"] + defs[e]["research"] + defs[e]["business"])):
        if len(st["staff"]) >= headcount_cap(eng):
            break
        if co.cash > 40 * quarterly_salary(eng, defs[eid]["salary"]) + hire_cost(eng, eid):
            hire(eng, eid)
            done.append(f"hire:{eid}")
    staff = st["staff"]
    tired = cfg(eng)["stamina"]["half_effect_below"]
    for eid, s in staff.items():
        if s["stamina"] < tired or s["leave_q"] > 0:
            s["position"], s["domain"] = None, None
    ready = [e for e, s in sorted(staff.items()) if s["leave_q"] == 0 and s["stamina"] >= tired]
    wanted = [("ceo", lambda e: defs[e]["research"] + defs[e]["operations"] + defs[e]["business"])]
    wanted += [(p, (lambda a: lambda e: defs[e][a])(a)) for p, a in OFFICER_ATTR.items()]
    wanted += [(f"fab_manager:{f.name}", lambda e: defs[e]["operations"]) for f in co.fabs if f.operational]
    taken = {s["position"] for s in staff.values() if s["position"]}
    for pos, score in wanted:
        if pos in taken:
            continue
        free = [e for e in ready if staff[e]["position"] is None]
        if not free:
            break
        best = max(free, key=score)
        assign(eng, best, pos)
        taken.add(pos)
        done.append(f"assign:{best}:{pos}")
    if _dm(eng).get("enabled", False):
        for domain in eng.tech_capability_data["domains"]:
            if domain_holder(eng, domain):
                continue
            free = [e for e in ready if staff[e]["domain"] is None]
            if not free:
                break
            best = max(free, key=lambda e: domain_mult(eng, domain, e))
            if domain_mult(eng, domain, best) > 1.0:
                assign_domain(eng, best, domain)
                done.append(f"domain:{best}:{domain}")
    thr = cfg(eng)["loyalty"]["poach_threshold"]
    for eid, s in sorted(staff.items()):
        if s["loyalty"] < thr + 5 and s["bonus_year"] != eng.year and co.cash > 20 * bonus_cost(eng, eid):
            give_bonus(eng, eid)
            done.append(f"bonus:{eid}")
    return done


# ------------------------------------------------------------------ read-only view
def snapshot(eng) -> Optional[dict]:
    if not enabled(eng) or eng.execs is None:
        return None
    defs, st, en = definitions(eng), eng.execs, eng.lang == "en"

    def card(eid):
        d = defs[eid]
        return {"id": eid, "name": d["name_en"] if en else d["name_zh"], "archetype": d["archetype"],
                "stamina": d["stamina"], "operations": d["operations"], "research": d["research"],
                "business": d["business"], "loyalty": d["loyalty"], "salary_musd": d["salary"],
                "bio": d["bio_en"] if en else d["bio_zh"], "special": bool(d.get("special"))}

    staff = []
    for eid, s in sorted(st["staff"].items()):
        row = card(eid)
        row.update({"stamina": round(s["stamina"], 1), "loyalty": round(s["loyalty"], 1),
                    "position": s["position"], "domain": s["domain"], "on_leave": s["leave_q"] > 0,
                    "poach_risk": round(poach_risk(eng, eid), 3),
                    "salary_quarter": round(quarterly_salary(eng, s["salary"]), 2),
                    "bonus_cost": round(bonus_cost(eng, eid), 2), "bonus_available": s["bonus_year"] != eng.year})
        staff.append(row)
    market = [dict(card(e), hire_cost=round(hire_cost(eng, e), 2)) for e in st["market"]]
    rivals = []
    for eid, rid in sorted(st["rivals"].items()):
        r = _rival(eng, rid)
        rivals.append(dict(card(eid), rival=rid, rival_name=r.name if r else rid,
                           poach_cost=round(poach_cost(eng, eid), 2),
                           poach_chance=round(poach_chance(eng, eid), 3),
                           poach_available=st["poach_tried"].get(eid) != eng.year and not no_poach(eng, eid)))
    domains = {d: {"holder": domain_holder(eng, d), "mult": round(domain_mult(eng, d), 3),
                   "bonus_points": round(st["capability_bonus"].get(d, 0.0), 2)}
               for d in eng.tech_capability_data["domains"]} if _dm(eng).get("enabled", False) else {}
    return {"enabled": True, "headcount": len(st["staff"]), "headcount_cap": headcount_cap(eng),
            "payroll_quarter": round(payroll(eng), 2), "positions": list(OFFICERS)
            + [f"fab_manager:{f.name}" for f in eng.player.fabs],
            "multipliers": {"research": round(rd_mult(eng), 3), "trust": round(trust_mult(eng), 3),
                            "relation": round(relation_mult(eng), 3)},
            "staff": staff, "market": market, "rivals": rivals, "domains": domains}


def to_json(eng):
    return copy.deepcopy(eng.execs)
