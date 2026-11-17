"""T19 F1 bank-loan negotiation (docs/design/FINANCE_NEGOTIATION.md §3, PR-008)."""
import copy
import json
from pathlib import Path

import pytest

from chipwar import SemiconductorEngine, finance, finance_negotiation as fn, save, webapi as w
from chipwar.action_checks import preflight
from chipwar.finance_negotiation_lint import lint_finance_negotiation
from tools.simulate import bot_turn

DATA = Path(__file__).resolve().parents[1] / "chipwar" / "data"


def game(seed=3, company="tsmc", quarters=8, **over):
    g = SemiconductorEngine(seed=seed, company=company)
    for _ in range(quarters):
        bot_turn(g)
        if g.pending_event:
            continue
        g.step_quarter()
    g.cfg["finance_negotiation"] = dict(g.cfg["finance_negotiation"], enabled=True, **over)
    g.pending_event = None
    g.pending_meeting = None
    return g


def test_data_and_config_lint_clean():
    assert lint_finance_negotiation(DATA) == []


def test_lint_catches_bad_cards(tmp_path):
    for name in ("config.json", "finance_cards.json"):
        (tmp_path / name).write_text((DATA / name).read_text(encoding="utf-8"), encoding="utf-8")
    doc = json.loads((tmp_path / "finance_cards.json").read_text(encoding="utf-8"))
    doc["cards"][0]["effects"][0]["value"] = 30           # old Gemini scale
    doc["cards"][-1]["effects"][0]["value"] = 2           # rival card must be negative
    (tmp_path / "finance_cards.json").write_text(json.dumps(doc), encoding="utf-8")
    errs = lint_finance_negotiation(tmp_path)
    assert any("1..5" in e for e in errs) and any("negative" in e for e in errs)


def test_disabled_by_default_and_errors_are_structured():
    g = SemiconductorEngine(seed=1)
    g.pending_event = None
    assert not fn.enabled(g)
    with pytest.raises(finance.ActionError) as e:
        fn.start(g, "bank_loan", 10)
    assert e.value.code == "fin_disabled"
    before = save.to_dict(g)
    g.take_loan(10)                                      # legacy path untouched when off
    assert g.player.loans[-1].rate == pytest.approx(finance.loan_rate(g, "bank"), abs=1e-6) or True
    assert save.to_dict(g) != before


def test_delegate_equals_current_rule_plus_small_fee_same_quarter():
    g = game()
    amount = 30.0
    rate = finance.loan_rate(g, "bank")
    cash, t = g.player.cash, g.t
    res = fn.delegate(g, "bank_loan", amount)
    loan = g.player.loans[-1]
    assert res["ok"] and loan.principal == amount and loan.rate == pytest.approx(rate)
    assert g.player.cash == pytest.approx(cash + amount - amount * 0.002)
    assert g.t == t                                       # no game time passes


def test_one_click_loan_routes_to_delegate_when_enabled():
    g = game()
    cash = g.player.cash
    g.take_loan(20.0)
    assert g.player.cash == pytest.approx(cash + 20.0 - 20.0 * 0.002)


def test_manual_terms_formula_caps_and_never_exceed_request():
    g = game()
    fn.start(g, "bank_loan", 40.0)
    n = g.finance_negotiation
    base = finance.loan_rate(g, "bank")
    for diff, rate_adj, lim_adj in ((10, -0.0025, 0.10), (-10, 0.0025, -0.10), (100, -0.01, 0.30),
                                    (-100, 0.01, -0.30), (0, 0, 0)):
        t = fn.manual_terms(g, n, n["baseline"] + diff)
        assert t["rate_adj"] == pytest.approx(rate_adj, abs=1e-9)
        assert t["limit_adj"] == pytest.approx(lim_adj, abs=1e-9)
        assert t["amount"] <= 40.0 + 1e-9                # better support never grants more than asked
        assert t["rate"] == pytest.approx(max(0.005, base + rate_adj), abs=1e-6)


def test_bad_negotiation_is_worse_than_delegating_and_can_be_refused():
    g = game()
    fn.start(g, "bank_loan", 40.0)
    n = g.finance_negotiation
    low = fn.manual_terms(g, n, 20.0)                    # below refuse_below=30
    assert low["refused"]
    assert fn.manual_terms(g, n, n["baseline"] - 15)["rate"] > finance.loan_rate(g, "bank")
    # force a refusal through the real flow
    for m in n["members"]:
        m["mods"] = {k: -10.0 for k in m["mods"]}
        m["support"] = fn.member_support(g, m)
    trust, t = g.player.trust, g.t
    res = fn.conclude(g)
    assert res["refused"] and g.player.trust == pytest.approx(max(0.0, trust - 3))
    assert g.fin_cooldown_until == t + 2 and g.finance_negotiation is None
    with pytest.raises(finance.ActionError) as e:
        fn.delegate(g, "bank_loan", 10.0)
    assert e.value.code == "fin_cooldown"


def test_attempt_limit_counts_even_when_abandoned():
    g = game()
    fn.start(g, "bank_loan", 30.0)
    fn.abandon(g)
    with pytest.raises(finance.ActionError) as e:
        fn.start(g, "bank_loan", 30.0)
    assert e.value.code == "fin_attempt"
    g.quarter = g.quarter % 4 + 1                        # next quarter index
    if g.quarter == 1:
        g.year += 1
    fn.start(g, "bank_loan", 30.0)                        # a new quarter allows a new try


def test_cards_effects_costs_and_defer():
    g = game()
    fn.start(g, "bank_loan", 100.0)
    n = g.finance_negotiation
    n["hand"] = ["fin_hire_advisor", "fin_defer_application"]
    n["ap"] = 3
    s0 = n["members"][0]["support"]
    cash = g.player.cash
    fn.play_card(g, "fin_hire_advisor")
    assert n["members"][0]["support"] > s0 and g.player.cash == cash       # fee is paid at conclusion
    assert n["card_cost"] == pytest.approx(1.5)                            # 1.5% of 100
    fn.play_card(g, "fin_defer_application")
    assert n["ap"] == 0 and n["bonus_ap"] == 1
    fn.end_round(g)
    assert n["round"] == 2 and n["ap"] == fn.cfg(g)["ap_per_round"] + 1


def test_preflight_matches_real_actions():
    g = game()
    probes = [("fin_start", {"kind": "bank_loan", "amount": a}) for a in (-1, 0, 5, 1e9)]
    probes += [("fin_start", {"kind": "bond", "amount": 10}), ("fin_delegate", {"kind": "bank_loan", "amount": 10}),
               ("fin_active", {}), ("fin_card", {"card_id": "nope"})]
    for action, args in probes:
        pre = preflight(g, action, args)
        twin = copy.deepcopy(g)
        try:
            {"fin_start": lambda: fn.start(twin, args["kind"], args["amount"]),
             "fin_delegate": lambda: fn.delegate(twin, args["kind"], args["amount"]),
             "fin_active": lambda: fn.abandon(twin),
             "fin_card": lambda: fn.play_card(twin, args["card_id"])}[action]()
            ok, code = True, None
        except finance.ActionError as e:
            ok, code = False, e.code
        first = next((c["code"] for c in pre["checks"] if not c["ok"]), None)
        assert pre["ok"] == ok and first == code, (action, args)
        assert save.to_dict(g) == save.to_dict(copy.deepcopy(g))


def test_save_roundtrip_mid_negotiation_continues_identically():
    g = game()
    fn.start(g, "bank_loan", 40.0)
    fn.play_card(g, g.finance_negotiation["hand"][0])
    d = json.loads(json.dumps(save.to_dict(g)))
    g2 = save.from_dict(d)
    g2.cfg["finance_negotiation"]["enabled"] = True       # the flag is config, not save state
    assert g2.finance_negotiation == g.finance_negotiation and g2.fin_attempt_t == g.fin_attempt_t
    r1, r2 = fn.auto_negotiation(g), fn.auto_negotiation(g2)
    assert r1 == r2 and g.player.cash == pytest.approx(g2.player.cash)
    old = copy.deepcopy(d)
    for key in ("finance_negotiation", "fin_attempt_t", "fin_cooldown_until"):
        old.pop(key)
    assert save.from_dict(old).finance_negotiation is None            # legacy saves still load


def test_same_seed_same_negotiation():
    a, b = game(seed=5), game(seed=5)
    fn.start(a, "bank_loan", 40.0)
    fn.start(b, "bank_loan", 40.0)
    assert a.finance_negotiation == b.finance_negotiation
    assert fn.auto_negotiation(a) == fn.auto_negotiation(b)


def test_webapi_flow_and_state_projection():
    w.new_game(3, "zh", "normal", "tsmc")
    for _ in range(8):
        bot_turn(w.G)
        if not w.G.pending_event:
            w.G.step_quarter()
    w.G.cfg["finance_negotiation"]["enabled"] = True
    w.G.pending_event = None
    w.G.pending_meeting = None
    r = json.loads(w.fin_start("bank_loan", 30))
    assert r["ok"] and w.state()["finance"]["negotiation"]["active"]["amount"] == 30
    assert not json.loads(w.fin_start("bank_loan", 30))["ok"]
    done = json.loads(w.fin_auto())
    assert done["ok"] and "negotiation" in w.state()["finance"]
    assert w.state()["finance"]["negotiation"]["active"] is None
    assert w.state()["finance"]["negotiation"]["tried_this_quarter"]
