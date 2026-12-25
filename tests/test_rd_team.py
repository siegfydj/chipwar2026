"""R&D team recruiting (owner 2026-12-02): off by default; 3 random candidates a quarter, hire one,
specialists cut R&D cost of matching tech kinds up to the cap; the team survives save/load."""
import pytest

from chipwar import SemiconductorEngine
from chipwar import rd_team as rdt
from chipwar import save
from chipwar.finance import ActionError


def _on(seed=5):
    g = SemiconductorEngine(seed=seed)
    g.pending_event = None
    g.cfg["rd_team"]["enabled"] = True
    rdt.refresh_pool(g)
    return g


def test_off_by_default():
    g = SemiconductorEngine(seed=5)
    assert not rdt.enabled(g)
    g.pending_event = None
    g.step_quarter()
    assert g.player.recruit_pool == [] and rdt.tech_cost_mult(g, next(iter(g.techs.techs))) == 1.0


def test_pool_hire_and_cost_cut():
    g = _on()
    pool = g.player.recruit_pool
    assert len(pool) == 3 and len({c["look"] for c in pool}) == 3
    c = pool[0]
    kinds = rdt.SPECIALTIES[c["spec"]]["kinds"]
    tid = next(t for t, v in g.techs.techs.items() if v["kind"] in kinds)
    before, cash = g.tech_cost(tid), g.player.cash
    g.player.cash = max(cash, c["cost"] + 1)
    cash = g.player.cash
    rdt.hire(g, c["id"])
    assert g.player.recruit_pool == [] and g.player.cash == pytest.approx(cash - c["cost"])
    assert g.tech_cost(tid) == pytest.approx(before * (1 - c["pct"]))
    with pytest.raises(ActionError):
        rdt.hire(g, c["id"])


def test_cap_and_team_full():
    g = _on()
    g.player.rd_team = [dict(g.player.recruit_pool[0], spec="litho", pct=0.10) for _ in range(5)]
    tid = next(t for t, v in g.techs.techs.items() if v["kind"] == "litho")
    assert rdt.tech_cost_mult(g, tid) == pytest.approx(1 - g.cfg["rd_team"]["cap"])
    g.player.cash = 1e6
    with pytest.raises(ActionError) as e:
        rdt.hire(g, g.player.recruit_pool[0]["id"])
    assert e.value.code == "recruit_team_full"


def test_save_roundtrip():
    g = _on()
    g.player.cash = 1e6
    rdt.hire(g, g.player.recruit_pool[1]["id"])
    g2 = save.from_dict(save.to_dict(g))
    assert g2.player.rd_team == g.player.rd_team


# ---- cost model "salary" (owner playtest 2026-12-22: hiring felt free) ----
def _salary_on(seed=5):
    g = _on(seed)
    assert rdt.salary_model(g)                      # shipped default model
    return g


def test_flat_model_keeps_the_old_one_off_fee():
    g = _on()
    g.cfg["rd_team"]["cost_model"] = "flat"
    rdt.refresh_pool(g)
    c = g.player.recruit_pool[0]
    assert c["cost"] == pytest.approx(2.0 * {"R": 1, "SR": 2, "SSR": 4}[c["rarity"]])
    assert rdt.payroll(g) == 0.0 and rdt.max_team(g) == 5


def test_signing_fee_is_signing_quarters_salaries_and_grows_with_the_era():
    g = _salary_on()
    c = g.player.recruit_pool[0]
    sq = g.cfg["rd_team"]["salary"]["signing_quarters"]
    assert c["cost"] == pytest.approx(round(sq * rdt.salary(g, c["rarity"]), 1))
    e0, s0 = rdt.era_scale(g), rdt.salary(g, "R")
    g.player.researched += [n for n in g.techs.node_order[:10] if n not in g.player.researched]
    assert rdt.era_scale(g) > 5 * e0
    assert rdt.salary(g, "R") / rdt.era_scale(g) == pytest.approx(s0 / e0)
    assert rdt.salary(g, "SSR") == pytest.approx(3 * rdt.salary(g, "R"))


def test_salary_is_charged_every_quarter_as_payroll():
    g = _salary_on()
    g.player.cash = 1e4
    rdt.hire(g, g.player.recruit_pool[0]["id"])
    sal = rdt.payroll(g)
    assert sal > 0
    g2 = save.from_dict(save.to_dict(g))
    g2.cfg["rd_team"]["cost_model"] = "flat"          # same game without the salary
    g.pending_event = g2.pending_event = None
    g.step_quarter(); g2.step_quarter()
    assert g2.player.cash - g.player.cash == pytest.approx(sal, rel=1e-6)


def test_team_slots_follow_operational_fabs():
    g = _salary_on()
    fabs = sum(1 for f in g.player.fabs if f.operational)
    assert rdt.max_team(g) == min(8, 2 + fabs // 2)
    g.player.cash = 1e6
    g.player.rd_team = [dict(g.player.recruit_pool[0]) for _ in range(rdt.max_team(g))]
    with pytest.raises(ActionError) as e:
        rdt.hire(g, g.player.recruit_pool[0]["id"])
    assert e.value.code == "recruit_team_full"


def test_letting_go_costs_one_salary_and_needs_the_cash():
    g = _salary_on()
    g.player.cash = 1e4
    rdt.hire(g, g.player.recruit_pool[0]["id"])
    fee = rdt.severance(g, g.player.rd_team[0])
    assert fee == pytest.approx(rdt.salary(g, g.player.rd_team[0]["rarity"]))
    g.player.cash = fee / 2
    with pytest.raises(ActionError) as e:
        rdt.dismiss(g, 0)
    assert e.value.code == "recruit_severance_cash"
    g.player.cash = fee + 1
    rdt.dismiss(g, 0)
    assert g.player.rd_team == [] and g.player.cash == pytest.approx(1.0)


def test_view_shows_salary_payroll_and_slots():
    g = _salary_on()
    v = rdt.view(g)
    assert v["cost_model"] == "salary" and v["max"] == rdt.max_team(g)
    assert all(x["salary"] > 0 for x in v["pool"]) and v["payroll"] == 0
