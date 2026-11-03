import pytest

from chipwar import ActionError, SemiconductorEngine
from chipwar import events as ev
from chipwar import finance
from chipwar.models import Contract


def new(seed=0):
    g = SemiconductorEngine(seed=seed)
    g.event_defs = []          # isolate from random events
    g.pending_event = None
    return g


def test_deterministic_with_seed():
    a, b = SemiconductorEngine(seed=7), SemiconductorEngine(seed=7)
    assert [(o.client_name, o.wafers_per_quarter) for o in a.offers] == \
           [(o.client_name, o.wafers_per_quarter) for o in b.offers]


def test_revenue_capped_by_contract_volume():
    """Regression: original engine paid full fab output for *every* contract."""
    g = new()
    g.cfg["spot_fill"] = 0
    co = g.player
    co.contracts = [Contract("A", "2um", 5, 5.0, 4), Contract("B", "2um", 5, 5.0, 4)]
    r = g.step_quarter()
    assert r["revenue"] == pytest.approx(10 * 5.0 * 0.1)


def test_shortfall_penalty_and_trust_loss():
    g = new()
    co = g.player
    out = co.fabs[0].quarterly_output
    co.contracts = [Contract("A", "2um", out + 10, 5.0, 4)]
    trust = co.trust
    r = g.step_quarter()
    assert r["penalty"] > 0 and co.trust < trust


def test_time_advances_and_contract_expires():
    g = new()
    for _ in range(4):
        g.step_quarter()
    assert g.date == "1988 Q1"
    assert not any(c.client_name == "Texas Instruments" for c in g.player.contracts)


def test_research_unlocks_next_node_and_build_fab():
    g = new()
    g.player.cash = 1000
    assert g.research(g.effective_rd_cost("1.5um"))
    assert g.player.best_node == "1.5um"
    fab = g.build_fab()
    assert not fab.operational and fab.node == "1.5um"
    for _ in range(fab.quarters_to_complete):
        g.step_quarter()
    assert fab.operational


def test_early_research_costs_more():
    g = new()
    late = g.tech_tree["0.18um"].rd_cost
    assert g.effective_rd_cost("0.18um") > late


def test_bank_loan_amortizes():
    g = new()
    g.take_loan(30)
    assert g.player.debt == pytest.approx(30)
    for _ in range(g.cfg["finance"]["bank_term"]):
        g.step_quarter()
    assert g.player.debt == pytest.approx(0, abs=1e-6)


def test_loan_limit_enforced():
    g = new()
    with pytest.raises(ActionError):
        g.take_loan(finance.bank_credit_available(g) + 1)


def test_bond_requires_listing():
    g = new()
    with pytest.raises(ActionError):
        g.issue_bond(100)


def test_ipo_requires_profit_then_dilutes():
    g = new()
    with pytest.raises(ActionError):
        g.ipo(0.2)
    g.history = [{"net_income": 5.0}] * 4
    cash, stake = g.player.cash, g.player.stake
    proceeds = g.ipo(0.2)
    assert g.player.listed and proceeds > 0
    assert g.player.cash == pytest.approx(cash + proceeds)
    assert g.player.stake == pytest.approx(stake * 0.8)


def test_temporary_modifier_reverts():
    g = new()
    ev.apply_effects(g, [{"path": "market.demand_mult", "op": "mul", "value": 0.5, "duration": 2}])
    assert g.market.demand_mult == pytest.approx(0.5)
    g.step_quarter()
    g.step_quarter()
    assert g.market.demand_mult == pytest.approx(1.0)


def test_dated_event_fires_with_choices():
    g = SemiconductorEngine(seed=1)
    while g.date != "1988 Q2":
        if g.pending_event:
            g.resolve_event(0)
        g.step_quarter()
    assert g.pending_event and g.pending_event["id"] == "intel_audit"
    with pytest.raises(ActionError):
        g.step_quarter()
    trust = g.player.trust
    g.resolve_event(0)                      # choice 1: +10 trust, -15 cash
    assert g.player.trust == pytest.approx(min(100, trust + 10))


def test_event_data_is_valid():
    g = new()
    import json
    from chipwar.engine import DATA_DIR
    defs = json.loads((DATA_DIR / "events.json").read_text(encoding="utf-8"))
    ids = [e["id"] for e in defs]
    assert len(ids) == len(set(ids))
    for e in defs:
        for eff in e.get("effects", []) + [x for ch in e.get("choices", []) for x in ch.get("effects", [])]:
            ev.get_value(g, eff["path"])           # path resolves
            assert eff["op"] in ("add", "mul", "set")
        for c in e.get("trigger", {}).get("conditions", []):
            ev.get_value(g, c["path"])
            assert c["op"] in ev.OPS


def test_full_game_with_bot_finishes():
    import importlib.util, pathlib
    spec = importlib.util.spec_from_file_location(
        "sim", pathlib.Path(__file__).parents[1] / "tools" / "simulate.py")
    sim = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sim)
    res = sim.run(1, False)
    assert res["end"]


def test_events_pass_lint():
    import json
    from chipwar.engine import DATA_DIR
    from chipwar.lint import lint
    errors, _ = lint(json.loads((DATA_DIR / "events.json").read_text(encoding="utf-8")))
    assert errors == []


def test_lint_catches_common_ai_mistakes():
    from chipwar.lint import lint
    bad = [{"id": "x", "title": "t", "text": "t", "trigger": {"year": 2000, "quarter": 1},
            "effects": [{"path": "market.sentiment", "op": "add", "value": -15},
                        {"path": "company.debt", "op": "add", "value": 20}],
            "choices": [{"label": "a", "requires": [{"path": "company.cash", "op": ">=", "value": 40}],
                         "effects": [{"path": "company.cash", "op": "add", "value": -80}]},
                        {"label": "b", "requires": [{"path": "company.cash", "op": ">=", "value": 1}],
                         "effects": []}]}]
    errors, _ = lint(bad)
    text = " ".join(errors)
    for needle in ("read-only", "use op 'mul'", "needs a 'duration'", "costs 80", "gets stuck"):
        assert needle in text, needle


def test_dividend_paid_only_when_listed_and_profitable():
    g = new()
    g.cfg["spot_fill"] = 1.0
    r = g.step_quarter()
    assert r["dividend"] == 0                      # not listed
    g.player.listed = True
    r = g.step_quarter()
    if r["net_income"] > 0:
        assert r["dividend"] == pytest.approx(r["net_income"] * g.cfg["dividend_payout"])


def test_more_fabs_attract_more_offer_volume():
    import statistics
    from chipwar.models import Fab

    def total_volume(n_fabs, seed):
        g = new(seed)
        g.player.trust = 50
        f0 = g.player.fabs[0]
        g.player.fabs = [Fab(f"F{i}", f0.node, f0.capacity, f0.yield_rate, f0.cost, f0.cost) for i in range(n_fabs)]
        g.comp_cfg["enabled"] = False
        g._generate_offers()
        return sum(o.wafers_per_quarter for o in g.offers)
    small = statistics.mean(total_volume(1, s) for s in range(40))
    big = statistics.mean(total_volume(16, s) for s in range(40))
    assert 2 < big / small < 16                    # grows, but sub-linearly


def test_lint_checks_chinese_cost_labels():
    from chipwar.lint import lint
    ev = [{"id": "x", "title": "t", "text": "t", "trigger": {"year_min": 2000, "chance": 0.1},
           "choices": [{"label": "擴產（-40億）", "requires": [{"path": "company.cash", "op": ">=", "value": 400}],
                        "effects": [{"path": "company.cash", "op": "add", "value": -400}]},
                       {"label": "不做", "effects": []}]}]
    errors, _ = lint(ev)
    assert any("label says -40億" in e for e in errors)
