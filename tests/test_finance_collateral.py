"""T19 F1b: fab collateral, covenants with warning-then-acceleration, early repayment."""
import copy
import json

import pytest

from chipwar import SemiconductorEngine, finance, finance_collateral as fc, finance_negotiation as fn, save, webapi as w
from chipwar.action_checks import preflight
from chipwar.models import Fab, Loan
from tools.simulate import bot_turn


def game(seed=3, quarters=10, **over):
    g = SemiconductorEngine(seed=seed, company="tsmc")
    for _ in range(quarters):
        bot_turn(g)
        if g.pending_event:
            continue
        g.step_quarter()
    g.cfg["finance_negotiation"] = dict(g.cfg["finance_negotiation"], enabled=True, **over)
    g.pending_event = None
    g.pending_meeting = None
    return g


def negotiate(g, amount, play=()):
    """Run a manual negotiation, forcing support high enough, with the given cards recorded as played."""
    fn.start(g, "bank_loan", amount)
    n = g.finance_negotiation
    for m in n["members"]:                              # make the support clearly above the baseline
        m["mods"] = {k: m["mods"][k] + 2.0 for k in m["mods"]}
        m["support"] = fn.member_support(g, m)
    n["used"] = list(play)
    return fn.conclude(g)


def test_collateral_and_covenant_data_in_loan_defaults_and_old_saves():
    l = Loan("bank", 10.0, 0.05, 4)
    assert l.collateral_fab is None and l.covenants == {} and l.covenant_strikes == 0 and not l.accelerated
    g = game()
    d = json.loads(json.dumps(save.to_dict(g)))
    for ln in d["player"]["loans"]:                     # a pre-F1b save has none of the new keys
        for k in ("collateral_fab", "covenants", "covenant_strikes", "violation_t", "accelerated"):
            ln.pop(k, None)
    assert save.from_dict(d).player.loans is not None


def test_pledge_card_locks_best_fab_raises_credit_and_discounts_rate():
    g = game()
    fab = fc.best_pledgeable(g)
    assert fab is not None
    avail = finance.bank_credit_available(g)
    plain_rate = finance.loan_rate(g, "bank")
    res = negotiate(g, avail + 50.0, play=("fin_pledge_collateral",))      # ask for more than the plain credit
    loan = g.player.loans[-1]
    assert res["ok"] and loan.collateral_fab == fab.name
    assert loan.principal > avail - 1e-6                                   # the pledge's credit bonus was usable
    assert loan.rate < plain_rate - 0.004                                  # about -0.5% discount (plus negotiation shift)
    assert fab.name in fc.pledged_names(g)
    assert fab.name not in [f.name for f in fc.pledgeable_fabs(g)]         # cannot be pledged twice
    assert finance.bank_credit_available(g) >= 0


def test_pledge_card_unplayable_without_a_free_fab_and_preflight_agrees():
    g = game()
    for f in list(fc.pledgeable_fabs(g)):
        g.player.loans.append(Loan("bank", 1.0, 0.05, 8, collateral_fab=f.name))
    fn.start(g, "bank_loan", 5.0)
    n = g.finance_negotiation
    n["hand"], n["ap"] = ["fin_pledge_collateral"], 3
    pre = preflight(g, "fin_card", {"card_id": "fin_pledge_collateral"})
    assert not pre["ok"] and next(c["code"] for c in pre["checks"] if not c["ok"]) == "fin_no_collateral"
    with pytest.raises(finance.ActionError) as e:
        fn.play_card(g, "fin_pledge_collateral")
    assert e.value.code == "fin_no_collateral"


def test_covenant_card_sets_min_cash_and_capex_cap():
    g = game()
    res = negotiate(g, 20.0, play=("fin_accept_covenants",))
    loan = g.player.loans[-1]
    assert res["ok"] and loan.covenants["min_cash"] == pytest.approx(loan.principal * 0.15, abs=0.01)
    assert loan.covenants["capex_cap"] == pytest.approx(max(0, finance.book_equity(g)) * 0.5, abs=0.2)
    d = negotiate_delegate(game())
    assert d.covenants == {} and d.collateral_fab is None                  # delegated loans are plain


def negotiate_delegate(g):
    fn.delegate(g, "bank_loan", 20.0)
    return g.player.loans[-1]


def test_min_cash_breach_warns_then_accelerates_and_compliance_resets():
    g = game()
    negotiate(g, 30.0, play=("fin_accept_covenants",))
    loan = g.player.loans[-1]
    floor = loan.covenants["min_cash"]
    g.player.cash = floor - 5
    fc.quarter_end(g)
    assert loan.covenant_strikes == 1 and not loan.accelerated             # first breach: warning only
    g.quarter += 1
    g.player.cash = floor + 50
    fc.quarter_end(g)
    assert loan.covenant_strikes == 0                                      # compliant quarter clears the strikes
    g.quarter += 1
    g.player.cash = floor - 5
    fc.quarter_end(g)
    g.quarter += 1
    g.player.cash = floor - 5
    fc.quarter_end(g)
    assert loan.accelerated and loan.quarters_left == 1                    # two in a row: falls due next quarter
    q0 = loan.principal
    interest, principal = finance.service_debt(g)
    assert principal >= q0 - 1e-6                                          # the whole balance was due


def test_one_strike_per_quarter_and_capex_cap_breach():
    g = game()
    negotiate(g, 30.0, play=("fin_accept_covenants",))
    loan = g.player.loans[-1]
    cap = loan.covenants["capex_cap"]
    fc.on_build(g, cap + 10)
    fc.on_build(g, cap + 10)                                               # same quarter: still one strike
    assert loan.covenant_strikes == 1
    fc.on_build(g, cap - 1)                                                # within the cap: no strike
    assert loan.covenant_strikes == 1
    g.quarter += 1
    fc.on_build(g, cap + 10)
    assert loan.accelerated


def test_early_repayment_fee_partial_full_and_unlock():
    g = game()
    negotiate(g, 20.0, play=("fin_pledge_collateral",))
    loan = g.player.loans[-1]
    name = loan.collateral_fab
    g.player.cash = 500.0
    r = fc.repay_loan(g, len(g.player.loans) - 1, 5.0)
    assert r["repaid"] == 5.0 and r["fee"] == pytest.approx(0.05)
    assert g.player.cash == pytest.approx(500.0 - 5.0 - 0.05) and loan.collateral_fab == name
    r = fc.repay_loan(g, len(g.player.loans) - 1, 1e6)                     # repays what is left
    assert r["released"] == name and loan not in g.player.loans
    assert name in [f.name for f in fc.pledgeable_fabs(g)]                 # unlocked automatically


def test_repay_checks_shared_by_preflight_and_action():
    g = game()
    negotiate(g, 20.0)
    idx = len(g.player.loans) - 1
    g.player.loans.append(Loan("bond", 10.0, 0.05, 10))
    probes = [(idx, 5.0), (idx, 0), (idx, -1), (99, 5.0), (len(g.player.loans) - 1, 5.0), (idx, 1e9)]
    for index, amount in probes:
        pre = preflight(g, "repay", {"index": index, "amount": amount})
        twin = copy.deepcopy(g)
        try:
            fc.repay_loan(twin, index, amount)
            ok, code = True, None
        except finance.ActionError as e:
            ok, code = False, e.code
        first = next((c["code"] for c in pre["checks"] if not c["ok"]), None)
        assert pre["ok"] == ok and first == code, (index, amount)
        assert save.to_dict(g) == save.to_dict(copy.deepcopy(g))


def test_save_roundtrip_keeps_collateral_covenants_and_strikes():
    g = game()
    negotiate(g, 25.0, play=("fin_pledge_collateral", "fin_accept_covenants"))
    loan = g.player.loans[-1]
    loan.covenant_strikes, loan.violation_t = 1, g.t
    g2 = save.from_dict(json.loads(json.dumps(save.to_dict(g))))
    l2 = g2.player.loans[-1]
    assert (l2.collateral_fab, l2.covenants, l2.covenant_strikes) == (loan.collateral_fab, loan.covenants, 1)
    assert fc.pledged_names(g2) == fc.pledged_names(g)


def test_webapi_state_shows_security_and_repay_action():
    w.new_game(3, "zh", "normal", "tsmc")
    for _ in range(10):
        bot_turn(w.G)
        if not w.G.pending_event:
            w.G.step_quarter()
    w.G.cfg["finance_negotiation"]["enabled"] = True
    w.G.pending_event = None
    w.G.pending_meeting = None
    negotiate(w.G, 20.0, play=("fin_pledge_collateral", "fin_accept_covenants"))
    loans = w.state()["finance"]["loans"]
    assert loans[-1]["collateral_fab"] and loans[-1]["covenants"] and loans[-1]["repay_fee"] > 0
    w.G.player.cash = 500.0
    r = json.loads(w.repay_loan(len(loans) - 1, 5))
    assert r["ok"] and r["result"]["repaid"] == 5.0
    bad = json.loads(w.repay_loan(99, 5))
    assert not bad["ok"] and bad["error_code"] == "repay_index"


def test_delegate_and_disabled_paths_never_touch_collateral():
    g = game()
    fn.delegate(g, "bank_loan", 20.0)
    assert g.player.loans[-1].collateral_fab is None and finance.bank_credit_available(g) >= 0
    g2 = SemiconductorEngine(seed=2)
    g2.pending_event = None
    g2.take_loan(10.0)
    assert fc.collateral_bonus(g2) == 0.0 and g2.player.loans[-1].covenants == {}
