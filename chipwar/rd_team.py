"""R&D team recruiting (owner 2026-12-02): materials for research, starting with talent.

Off unless config "rd_team".enabled. Each quarter three random fictional engineers are offered
(player.recruit_pool); hiring one costs cash (booked as R&D) and empties the pool until next quarter.
Each member has a specialty that cuts the R&D cost of techs of matching kinds by their pct; the
combined cut is capped (config cap). Bonus only: research works without a team.
Portraits are drawn client-side from member["look"] (a seed), so every candidate looks different.

Cost model (config "cost_model"; owner playtest 2026-12-22: hiring felt free):
  flat   : the 2026-12-02 one-off fee cost_base x (1 + cost_growth_per_year x years) x cost_mult[rarity],
           no salary, team size max_team.
  salary : every member draws a quarterly salary  salary.base x E x salary.rarity[rarity]  (charged with
           payroll each quarter, recomputed with the current E so late-game hires are not cheap); hiring
           costs a signing fee of salary.signing_quarters salaries; letting go costs severance_quarters
           salaries; team size = slots.base + operational fabs // slots.per_fabs, at most slots.max.
           E (era scale) = R&D cost of the player's next process node / R&D cost of the first node
           (1.0 in 1987), so people cost grows with the size of the research they make cheaper.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Dict, List

from .finance import ActionError

if TYPE_CHECKING:
    from .engine import SemiconductorEngine

SPECIALTIES: Dict[str, dict] = {
    "litho": {"zh": "微影", "en": "Lithography", "kinds": ["litho"]},
    "node": {"zh": "製程整合", "en": "Process integration", "kinds": ["node"]},
    "process": {"zh": "材料與製程", "en": "Materials & process", "kinds": ["process"]},
    "packaging": {"zh": "先進封裝", "en": "Advanced packaging", "kinds": ["packaging"]},
    "fab": {"zh": "廠務與產線", "en": "Fab operations", "kinds": ["wafer", "milestone"]},
}
SURNAMES = [("陳", "Chen"), ("林", "Lin"), ("黃", "Huang"), ("張", "Chang"), ("李", "Lee"), ("王", "Wang"),
            ("吳", "Wu"), ("劉", "Liu"), ("蔡", "Tsai"), ("楊", "Yang"), ("許", "Hsu"), ("鄭", "Cheng"),
            ("謝", "Hsieh"), ("郭", "Kuo"), ("洪", "Hung"), ("曾", "Tseng"), ("周", "Chou"), ("葉", "Yeh")]
GIVEN = [("志", "Chih"), ("明", "Ming"), ("家", "Chia"), ("怡", "Yi"), ("宏", "Hung"), ("婷", "Ting"),
         ("俊", "Chun"), ("雅", "Ya"), ("文", "Wen"), ("佳", "Chia"), ("建", "Chien"), ("欣", "Hsin"),
         ("偉", "Wei"), ("芳", "Fang"), ("宗", "Tsung"), ("瑜", "Yu"), ("翔", "Hsiang"), ("萱", "Hsuan")]
RARITIES = ("R", "SR", "SSR")


def cfg(eng: "SemiconductorEngine") -> dict:
    return eng.cfg.get("rd_team") or {}


def enabled(eng: "SemiconductorEngine") -> bool:
    return bool(cfg(eng).get("enabled", False))


def salary_model(eng: "SemiconductorEngine") -> bool:
    return cfg(eng).get("cost_model", "flat") == "salary"


def era_scale(eng: "SemiconductorEngine") -> float:
    """R&D cost of the next node the player has not researched, over the first node's (1987 = 1.0)."""
    order, rd = eng.techs.node_order, eng.techs.node_rd
    done = set(eng.player.researched)
    nxt = next((n for n in order if n not in done), order[-1])
    return rd[nxt] / rd[order[0]]


def salary(eng: "SemiconductorEngine", rarity: str) -> float:
    """Quarterly salary of one member of this rarity right now (億); 0 under the flat model."""
    if not salary_model(eng):
        return 0.0
    s = cfg(eng).get("salary") or {}
    return s.get("base", 0.4) * era_scale(eng) * (s.get("rarity") or {"R": 1.0, "SR": 1.8, "SSR": 3.0})[rarity]


def max_team(eng: "SemiconductorEngine") -> int:
    if not salary_model(eng):
        return int(cfg(eng).get("max_team", 5))
    sl = cfg(eng).get("slots") or {}
    fabs = sum(1 for f in eng.player.fabs if f.operational)
    return min(int(sl.get("max", 8)), int(sl.get("base", 2)) + fabs // max(1, int(sl.get("per_fabs", 2))))


def payroll(eng: "SemiconductorEngine") -> float:
    """Quarterly R&D team salaries (0 when off or under the flat model), added to company payroll."""
    if not enabled(eng) or not salary_model(eng):
        return 0.0
    return sum(salary(eng, m["rarity"]) for m in getattr(eng.player, "rd_team", []))


def severance(eng: "SemiconductorEngine", m: dict) -> float:
    return (cfg(eng).get("salary") or {}).get("severance_quarters", 1) * salary(eng, m["rarity"])


def _candidate(eng: "SemiconductorEngine", i: int) -> dict:
    c, rng = cfg(eng), eng.rng
    rarity = rng.choices(RARITIES, c.get("rarity_weights", [70, 25, 5]))[0]
    spec = rng.choice(list(SPECIALTIES))
    s, g1, g2 = rng.choice(SURNAMES), rng.choice(GIVEN), rng.choice(GIVEN)
    pct = c.get("pct", {"R": 0.03, "SR": 0.06, "SSR": 0.10})[rarity]
    if salary_model(eng):
        cost = (c.get("salary") or {}).get("signing_quarters", 4) * salary(eng, rarity)
    else:
        years = max(0, eng.year - eng.cfg["start_year"])
        cost = c.get("cost_base", 2.0) * (1 + c.get("cost_growth_per_year", 0.12) * years) \
            * c.get("cost_mult", {"R": 1.0, "SR": 2.0, "SSR": 4.0})[rarity]
    return {"id": f"rd{eng.t}_{i}", "name_zh": s[0] + g1[0] + g2[0], "name_en": f"{g1[1]}-{g2[1].lower()} {s[1]}",
            "spec": spec, "rarity": rarity, "pct": pct, "cost": round(cost, 1), "look": rng.randrange(1, 2 ** 31)}


def refresh_pool(eng: "SemiconductorEngine"):
    """Called at the start of every quarter (when enabled): three new candidates."""
    if enabled(eng):
        eng.player.recruit_pool = [_candidate(eng, i) for i in range(int(cfg(eng).get("pool_size", 3)))]


def hire(eng: "SemiconductorEngine", cid: str) -> dict:
    eng._require_no_event()
    co = eng.player
    cand = next((x for x in co.recruit_pool if x["id"] == cid), None)
    if cand is None:
        raise ActionError("recruit_missing")
    cap = max_team(eng)
    if len(co.rd_team) >= cap:
        raise ActionError("recruit_team_full", {"max": cap})
    if cand["cost"] > co.cash + 1e-9:
        raise ActionError("recruit_cash", {"cost": f"{cand['cost']:.1f}", "cash": f"{co.cash:.1f}"})
    co.cash -= cand["cost"]
    eng._q_rd += cand["cost"]
    co.rd_team.append(cand)
    co.recruit_pool = []
    spec = SPECIALTIES[cand["spec"]]["zh"]
    eng.log(f"研發團隊：延攬 {cand['rarity']} {cand['name_zh']}（{spec}），簽約金 {cand['cost']:.1f} 億")
    return cand


def dismiss(eng: "SemiconductorEngine", index: int) -> dict:
    co = eng.player
    if not 0 <= index < len(co.rd_team):
        raise ActionError("recruit_missing")
    fee = severance(eng, co.rd_team[index])
    if fee > co.cash + 1e-9:
        raise ActionError("recruit_severance_cash", {"cost": f"{fee:.1f}", "cash": f"{co.cash:.1f}"})
    m = co.rd_team.pop(index)
    if fee:
        co.cash -= fee
        eng._q_rd += fee
        eng.log(f"研發團隊：{m['name_zh']} 離開，資遣費 {fee:.1f} 億")
    else:
        eng.log(f"研發團隊：{m['name_zh']} 離開")
    return m


def tech_cost_mult(eng: "SemiconductorEngine", tid: str) -> float:
    team = getattr(eng.player, "rd_team", None)
    if not team or not enabled(eng):
        return 1.0
    kind = eng.techs.techs[tid]["kind"]
    m = 1.0
    for x in team:
        if kind in SPECIALTIES[x["spec"]]["kinds"]:
            m *= 1 - x["pct"]
    return max(1 - cfg(eng).get("cap", 0.30), m)


def view(eng: "SemiconductorEngine") -> dict:
    zh = eng.lang != "en"

    def show(x):
        return {**x, "name": x["name_zh"] if zh else x["name_en"],
                "spec_label": SPECIALTIES[x["spec"]]["zh" if zh else "en"],
                "salary": round(salary(eng, x["rarity"]), 2), "severance": round(severance(eng, x), 2)}
    co = eng.player
    return {"enabled": enabled(eng), "team": [show(x) for x in co.rd_team],
            "pool": [show(x) for x in co.recruit_pool], "max": max_team(eng),
            "cost_model": cfg(eng).get("cost_model", "flat"), "payroll": round(payroll(eng), 2),
            "cap": cfg(eng).get("cap", 0.30),
            "cuts": {k: round(1 - min(1.0, _kind_mult(eng, v["kinds"][0])), 3) for k, v in SPECIALTIES.items()}}


def _kind_mult(eng: "SemiconductorEngine", kind: str) -> float:
    m = 1.0
    for x in eng.player.rd_team:
        if kind in SPECIALTIES[x["spec"]]["kinds"]:
            m *= 1 - x["pct"]
    return max(1 - cfg(eng).get("cap", 0.30), m)
