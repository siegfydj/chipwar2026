import pytest

from chipwar import SemiconductorEngine
from chipwar import competitors as comp
from chipwar import events as ev


def new(seed=0):
    g = SemiconductorEngine(seed=seed)
    g.event_defs = []
    g.pending_event = None
    return g


def advance_to(g, year):
    while g.year < year:
        g.player.cash = max(g.player.cash, 1000)      # keep alive; we test rivals
        if g.pending_meeting:                         # annual card negotiation (delegated)
            g.auto_meeting()
        g.step_quarter()


def test_rivals_follow_their_timeline():
    g = new()
    advance_to(g, 1995)
    umc = comp.get_rival(g, "umc")
    assert umc.node == "0.5um"                     # UMC timeline: 0.5um in 1995
    advance_to(g, 1998)
    assert umc.node == "0.35um"                    # 0.25um only in 1999


def test_timeline_end_caps_rival():
    g = new()
    gf = comp.get_rival(g, "globalfoundries")
    g.year = 2029
    comp.update(g)
    assert gf.node == "16nm"                       # GF never reaches 10nm or below


def test_exited_rival_drops_out():
    g = new()
    g.year = 2012
    comp.update(g)
    assert comp.get_rival(g, "chartered").node is None


def test_sole_supplier_gets_full_share():
    g = new()
    assert comp.covering(g, "2um") == [] and comp.share(g, "2um") == 1.0


def test_share_drops_with_rivals_and_price_pressure():
    g = new()
    advance_to(g, 1996)
    assert comp.covering(g, "1um")
    assert comp.share(g, "1um") < 1.0
    assert comp.price_factor(g, "1um") < 1.0


def test_behind_penalty_when_rival_ahead():
    g = new()
    advance_to(g, 1996)
    umc = comp.get_rival(g, "umc")
    umc.node = g.node_order[-1]                     # pretend UMC leapfrogs
    best = g.player.best_node
    assert comp.share(g, best, leading=True) < comp.share(g, best, leading=False)


def test_strong_rivals_steal_all_offers():
    g = new()
    advance_to(g, 1996)
    for r in g.rivals:
        r.strength = 1e9
    g.allocations = {}              # committee allocations replace this roll; test the legacy path
    g._generate_offers()
    assert g.offers == [] or all(not comp.covering(g, o.tech_node) for o in g.offers)


def test_disabled_competitors_are_inert():
    g = new()
    g.comp_cfg["enabled"] = False
    advance_to(g, 2000)
    assert all(comp.share(g, n) == 1.0 and comp.price_factor(g, n) == 1.0 for n in g.player.unlocked_nodes)


def test_event_can_modify_rival_temporarily():
    g = new()
    ev.apply_effects(g, [{"path": "rival.samsung.lag_offset", "op": "add", "value": 0.5, "duration": 2}])
    assert not comp.get_rival(g, "samsung").reached("7nm", 2018.25)
    assert comp.get_rival(g, "samsung").lag_offset == pytest.approx(0.5)
    g.step_quarter(); g.step_quarter()
    assert comp.get_rival(g, "samsung").lag_offset == pytest.approx(0.0)


def test_lint_accepts_rival_paths_and_rejects_unknown():
    from chipwar.lint import lint
    base = {"title": "t", "text": "t", "trigger": {"year_min": 2020, "chance": 0.1}}
    ok, _ = lint([{**base, "id": "a", "effects": [{"path": "rival.samsung.strength", "op": "mul", "value": 0.8}]}])
    bad, _ = lint([{**base, "id": "b", "effects": [{"path": "rival.nobody.strength", "op": "mul", "value": 0.8}]}])
    assert ok == [] and bad
