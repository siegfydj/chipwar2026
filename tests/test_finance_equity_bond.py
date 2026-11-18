"""T19 F2: IPO, bond and secondary-offering negotiations (docs/design/FINANCE_NEGOTIATION.md §3)."""
import copy
import json

import pytest

from chipwar import SemiconductorEngine, finance, finance_negotiation as fn, save, webapi as w
from chipwar.action_checks import preflight
from tools.simulate import bot_turn


def listed_game(seed=3, quarters=14):
    g = SemiconductorEngine(seed=seed, company="tsmc")
    for _ in range(quarters):
        bot_turn(g)
        if g.pending_event:
            continue
        g.step_quarter()
    g.cfg["finance_negotiation"] = dict(g.cfg["finance_negotiation"], enabled=True)
    g.pending_event = None
    g.pending_meeting = None
    g.player.cash = max(g.player.cash, 100.0)
    return g


def unlisted_game(seed=3):
    g = listed_game(seed)
    g.player.listed = False
    g.player.last_offering_t = None
    for h in g.history[-4:]:
        h["net_income"] = max(h["net_income"], 5.0)           # profitable 4 of 4 quarters
    return g


def force_support(g, delta):
    n = g.finance_negotiation
    for m in n["members"]:
        m["mods"] = {k: v + delta for k, v in m["mods"].items()}
        m["support"] = fn.member_support(g, m)


def test_config_and_committees_cover_all_kinds_and_lint_clean():
    from chipwar.finance_negotiation_lint import lint_finance_negotiation
    from pathlib import Path
    assert lint_finance_negotiation(Path(__file__).resolve().parents[1] / "chipwar" / "data") == []
    g = SemiconductorEngine(seed=1)
    for kind in fn.KINDS:
        assert fn._data(g)["committees"][kind]


def test_disabled_and_kinds_gate():
    g = SemiconductorEngine(seed=1)
    g.pending_event = None
    with pytest.raises(finance.ActionError) as e:
        fn.start(g, "ipo", 0.2)
    assert e.value.code == "fin_disabled"
    g2 = unlisted_game()
    g2.cfg["finance_negotiation"]["kinds"] = ["bank_loan"]
    with pytest.raises(finance.ActionError) as e:
        fn.start(g2, "ipo", 0.2)
    assert e.value.code == "fin_kind"


def test_ipo_delegate_equals_current_rules_plus_underwriting_fee():
    g = unlisted_game()
    q = finance.offering_quote(g, 0.2)
    cash = g.player.cash
    res = fn.delegate(g, "ipo", 0.2)
    assert res["ok"] and g.player.listed
    assert res["discount"] == pytest.approx(g.cfg["finance"]["offering_discount"])
    assert res["proceeds"] == pytest.approx(q["proceeds"], rel=1e-6)
    assert g.player.cash == pytest.approx(cash + q["proceeds"] - q["proceeds"] * 0.03, rel=1e-6)   # 3% underwriting fee


def test_ipo_manual_discount_moves_with_support_and_is_capped():
    g = unlisted_game()
    fn.start(g, "ipo", 0.2)
    n = g.finance_negotiation
    base = g.cfg["finance"]["offering_discount"]
    assert fn.manual_terms(g, n, n["baseline"])["discount"] == pytest.approx(base)
    better = fn.manual_terms(g, n, n["baseline"] + 20)
    worse = fn.manual_terms(g, n, n["baseline"] - 20)
    assert better["discount"] < base < worse["discount"]
    assert fn.manual_terms(g, n, n["baseline"] + 500)["discount"] == pytest.approx(base - 0.05)    # cap: best 5%
    assert fn.manual_terms(g, n, n["baseline"] - 500)["discount"] == pytest.approx(base + 0.10)    # cap: worst 20%
    assert better["proceeds"] > worse["proceeds"]


def test_ipo_low_support_caps_the_fraction_and_refusal_closes_the_window_four_quarters():
    g = unlisted_game()
    fn.start(g, "ipo", 0.3)
    n = g.finance_negotiation
    low = fn.manual_terms(g, n, 35.0)
    assert low["fraction"] == pytest.approx(0.2) and low["fraction_capped"] and not low["refused"]
    force_support(g, -20.0)
    trust, t = g.player.trust, g.t
    res = fn.conclude(g)
    assert res["refused"] and not g.player.listed
    assert fn.closed_until(g, "ipo") == t + 4 and g.player.trust == pytest.approx(max(0.0, trust - 3))
    with pytest.raises(finance.ActionError) as e:
        fn.delegate(g, "ipo", 0.2)
    assert e.value.code == "fin_cooldown"


def test_ipo_prerequisite_still_applies_and_negotiation_lists_after_success():
    g = unlisted_game()
    for h in g.history[-4:]:
        h["net_income"] = -1.0
    with pytest.raises(finance.ActionError) as e:
        fn.start(g, "ipo", 0.2)
    assert e.value.code == "ipo_profit"
    g = unlisted_game()
    fn.start(g, "ipo", 0.2)
    force_support(g, 3.0)
    mods_before = len(g.modifiers)
    res = fn.conclude(g)
    assert res["ok"] and g.player.listed and len(g.modifiers) == mods_before + 1      # honeymoon sentiment boost
    assert fn.attempt_t(g, "ipo") == g.t


def test_secondary_offering_negotiation_and_cooldown():
    g = listed_game()
    g.player.last_offering_t = None
    cash = g.player.cash
    fn.start(g, "secondary", 0.1)
    force_support(g, 3.0)
    res = fn.conclude(g)
    assert res["ok"] and g.player.cash > cash and g.player.last_offering_t == g.t
    with pytest.raises(finance.ActionError) as e:
        fn.start(g, "secondary", 0.1)                       # the 4-quarter spacing rule still applies
    assert e.value.code in ("secondary_cooldown", "fin_attempt")


def test_bond_negotiation_rate_limit_and_minimum():
    g = listed_game()
    cap = finance.bond_capacity(g)
    amount = min(max(60.0, g.cfg["finance"]["bond_min"]), cap) if cap >= g.cfg["finance"]["bond_min"] else None
    if amount is None:
        g.player.cash += 0
        pytest.skip("fixture has too little bond capacity")
    fn.start(g, "bond", amount)
    n = g.finance_negotiation
    base = finance.loan_rate(g, "bond")
    assert fn.manual_terms(g, n, n["baseline"] + 20)["rate"] < base < fn.manual_terms(g, n, n["baseline"] - 20)["rate"]
    assert fn.manual_terms(g, n, n["baseline"] - 500)["amount"] >= g.cfg["finance"]["bond_min"] - 1e-9 or amount < g.cfg["finance"]["bond_min"]
    force_support(g, 3.0)
    res = fn.conclude(g)
    assert res["ok"] and g.player.loans[-1].kind == "bond" and g.player.loans[-1].rate == pytest.approx(res["rate"])


def test_one_click_routes_to_delegate_when_enabled_and_legacy_when_not():
    g = unlisted_game()
    cash = g.player.cash
    q = finance.offering_quote(g, 0.2)
    g.ipo(0.2)
    assert g.player.listed and g.player.cash == pytest.approx(cash + q["proceeds"] * 0.97, rel=1e-6)   # 3% fee taken
    g2 = unlisted_game()
    g2.cfg["finance_negotiation"]["enabled"] = False
    cash2 = g2.player.cash
    q = finance.offering_quote(g2, 0.2)
    g2.ipo(0.2)
    assert g2.player.cash == pytest.approx(cash2 + q["proceeds"], rel=1e-6)           # legacy: no fee


def test_preflight_matches_real_actions_for_every_kind():
    g = unlisted_game()
    probes = [("fin_start", {"kind": k, "amount": a}) for k, amounts in
              (("ipo", (0, 5, 20, 31, 100)), ("secondary", (0, 10, 16)), ("bond", (0, 10, 60, 1e9)), ("bank_loan", (10, 1e9)))
              for a in amounts]
    probes += [("fin_delegate", {"kind": "ipo", "amount": 20}), ("fin_delegate", {"kind": "secondary", "amount": 10})]
    for action, args in probes:
        pre = preflight_via_webapi(g, action, args)
        twin = copy.deepcopy(g)
        try:
            a = args["amount"] / 100 if args["kind"] in fn.EQUITY else args["amount"]
            (fn.start if action == "fin_start" else fn.delegate)(twin, args["kind"], a)
            ok, code = True, None
        except finance.ActionError as e:
            ok, code = False, e.code
        first = next((c["code"] for c in pre["checks"] if not c["ok"]), None)
        assert pre["ok"] == ok and first == code, (action, args)
        assert save.to_dict(g) == save.to_dict(copy.deepcopy(g))


def preflight_via_webapi(g, action, args):
    old = w.G
    w.G = g
    try:
        return json.loads(w.preflight(action, args))
    finally:
        w.G = old


def test_save_roundtrip_mid_equity_negotiation_and_kind_state():
    g = unlisted_game()
    fn.start(g, "ipo", 0.2)
    fn.play_card(g, g.finance_negotiation["hand"][0])
    d = json.loads(json.dumps(save.to_dict(g)))
    g2 = save.from_dict(d)
    g2.cfg["finance_negotiation"]["enabled"] = True
    assert g2.finance_negotiation == g.finance_negotiation and g2.fin_kind_state == g.fin_kind_state
    assert fn.auto_negotiation(g) == fn.auto_negotiation(g2)
    old = copy.deepcopy(d)
    old.pop("fin_kind_state")
    assert save.from_dict(old).fin_kind_state == {}


def test_webapi_state_exposes_per_kind_status_and_pct_inputs():
    w.G = unlisted_game()
    st = w.state()["finance"]["negotiation"]
    assert set(st["kinds"]) == set(fn.KINDS) and st["kinds"]["ipo"]["enabled"]
    r = json.loads(w.fin_start("ipo", 20))                 # 20 means 20 %
    assert r["ok"] and abs(w.state()["finance"]["negotiation"]["active"]["amount"] - 0.2) < 1e-9
    done = json.loads(w.fin_auto())
    assert done["ok"] and "negotiation" in w.state()["finance"]
