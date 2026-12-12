"""R&D materials (owner 2026-12-02): process data, co-development and the 調機 minigame; off by default."""
import pytest

from chipwar import SemiconductorEngine
from chipwar import order_battle as ob
from chipwar import rd_materials as rm
from chipwar import save
from chipwar.finance import ActionError


def _g(on=True, seed=5):
    g = SemiconductorEngine(seed=seed)
    g.pending_event = None
    g.cfg["rd_materials"]["enabled"] = on
    return g


def _node(g):
    return next(t for t in g.research_targets() if g.techs.techs[t]["kind"] == "node") \
        if any(g.techs.techs[t]["kind"] == "node" for t in g.research_targets()) \
        else next(t for t, v in g.techs.techs.items() if v["kind"] == "node" and t not in g.player.researched)


def test_off_by_default_no_effect():
    g = _g(on=False)
    g.player.process_data = 4
    tid = _node(g)
    assert rm.tech_cost_mult(g, tid) == 1.0
    rm.on_node_done(g, tid)
    assert g.player.tuning is None


def test_process_data_cuts_node_cost_up_to_cap():
    g = _g()
    tid = _node(g)
    base = g.tech_cost(tid)
    g.player.process_data = 2
    assert g.tech_cost(tid) == pytest.approx(base * 0.90)
    rm.add_data(g, 10)
    assert g.player.process_data == 4 and g.tech_cost(tid) == pytest.approx(base * 0.80)


def test_tuning_fast_slow_fail_auto():
    for tries, reward in ((1, 4), (3, 2)):
        g = _g()
        rm.on_node_done(g, "1.5um")
        t = g.player.tuning
        wrong = [(x + 1) % t["steps"] for x in t["target"]]
        for _ in range(tries - 1):
            rm.tune(g, wrong)
        v = rm.tune(g, t["target"])
        assert v["tuning"]["status"] == "done" and g.player.process_data == reward
    g = _g()
    rm.on_node_done(g, "1.5um")
    t = g.player.tuning
    wrong = [(x + 1) % t["steps"] for x in t["target"]]
    for _ in range(t["max_tries"]):
        rm.tune(g, wrong)
    assert t["status"] == "done" and g.player.process_data == 0
    with pytest.raises(ActionError):
        rm.tune(g, wrong)
    g = _g()
    rm.on_node_done(g, "1.5um")
    rm.quarter_start(g)                 # left open: AI resolves it
    assert g.player.process_data == 1.5 and g.player.tuning["auto"]


def test_codev_from_leading_big_win_and_bonus():
    g = _g()
    g.cfg["order_battle"]["enabled"] = True
    g.step_quarter()
    o = g.offers[0]
    o.battle = ob.new_battle(g, {"tier": "leading"}, o.tech_node, True)
    ob._apply(g, 0, o, "big_win")
    assert g.player.codev == 1
    cost = g.tech_cost("1.5um")
    assert rm.codev_bonus(g, "1.5um") == pytest.approx(0.10 * cost) and g.player.codev == 0


def test_research_applies_codev_bonus(monkeypatch):
    g = _g()
    tid = g.research_targets()[0]
    monkeypatch.setattr(rm, "codev_bonus", lambda eng, t: 1.0)
    g.player.cash = 1e6
    g.research(0.5, tid)
    assert g.player.rd_progress.get(tid, 0) >= 1.0 or tid in g.player.researched


def test_save_roundtrip():
    g = _g()
    rm.on_node_done(g, "1.5um")
    g.player.codev = 2
    g2 = save.from_dict(save.to_dict(g))
    assert g2.player.tuning == g.player.tuning and g2.player.codev == 2


def test_rd_bonuses_clamped_and_floored():
    g = _g()
    g.cfg["event_rd_effects"]["enabled"] = True
    tid = _node(g)
    g.player.rd_cost_mult = 1.0
    base = g.tech_cost(tid)
    g.player.process_data = 0
    g.player.rd_cost_mult = 0.4                     # stacked events: clamped to 0.75
    assert g.tech_cost(tid) == pytest.approx(base * 0.75)
    g.player.process_data = 4                       # 0.75 * 0.80 = 0.60
    assert g.tech_cost(tid) == pytest.approx(base * 0.60)
    g.cfg["rd_bonus_floor"] = 0.65
    assert g.tech_cost(tid) == pytest.approx(base * 0.65)
