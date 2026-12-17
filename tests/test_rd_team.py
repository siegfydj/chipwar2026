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
    assert rdt.tech_cost_mult(g, tid) == pytest.approx(0.70)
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
