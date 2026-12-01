"""T21 C5: the GIGO ("Garbage In, Garbage Out") card family (docs/design/GIGO_CARD.md)."""
import copy

import pytest

from chipwar import card_rules as cr, finance, finance_negotiation as fn, gigo, negotiation as nego, save
from chipwar.action_checks import checks
from tests import test_negotiation as tn
from tests.test_card_specials import fin


def _on(g, gigo_on=True, **over):
    g.cfg["card_rules"] = dict(g.cfg["card_rules"], enabled=True,
                               gigo=dict(g.cfg["card_rules"]["gigo"], enabled=gigo_on, **over))


def gmeet(difficulty="normal", gigo_on=True, seed=3):
    """A contested annual meeting that started with card_rules and GIGO on."""
    g = tn.quiet(seed)
    g.difficulty = difficulty
    _on(g, gigo_on)
    tn.advance_to(g, 2001, 3)
    g.player.cash = max(g.player.cash, 5000)
    while g.pending_event:
        tn.sim._resolve_event(g)
    if g.pending_meeting:
        g.auto_meeting()
    g.step_quarter()
    while g.pending_event:
        tn.sim._resolve_event(g)
    assert g.pending_meeting
    mt = g.pending_meeting
    mt["global"] = None
    return g, mt, mt["members"][mt["current"]]


def _plain_card(g, m):
    """A positive-value ordinary player card id (added to the hand)."""
    best = max((c for c in nego.cards(g).values() if c["side"] == "player" and not c.get("special_kind")
                and nego._static_ok(g, c) and not (c.get("requires") or {}).get("min_relationship")
                and c["ap"] == 1 and nego.card_value(g, m, c) > 0),
               key=lambda c: (nego.card_value(g, m, c), c["id"]))
    return best["id"]


def _hand(mt, *ids, ap=3):
    mt["hand"] = list(ids)
    mt["ap"] = ap


# ------------------------------------------------------------------ off = untouched
def test_gigo_off_or_card_rules_off_adds_nothing():
    g, mt, m = gmeet(gigo_on=False)
    assert "gigo" not in mt and not any(k.startswith("gigo") for k in m)
    assert len(cr.specials(g)) == 6 and gigo.cards(g) == {}
    assert "gigo" not in save.to_dict(g)
    assert "gigo" not in cr.public_view(g, m, None)
    # gigo on but card_rules off: still nothing
    g2 = tn.quiet(3)
    g2.cfg["card_rules"] = dict(g2.cfg["card_rules"], enabled=False,
                                gigo=dict(g2.cfg["card_rules"]["gigo"], enabled=True))
    assert not gigo.enabled(g2) and cr.specials(g2) == {}


def test_full_games_identical_when_gigo_off():
    from tools.simulate import bot_turn
    a, b = tn.quiet(5), tn.quiet(5)
    for g in (a, b):
        g.cfg["card_rules"] = dict(g.cfg["card_rules"], enabled=True)
    a.cfg["card_rules"]["gigo"] = dict(a.cfg["card_rules"]["gigo"], enabled=False)
    b.cfg["card_rules"].pop("gigo")
    for g in (a, b):
        for _ in range(24):
            bot_turn(g)
            if not g.pending_event:
                g.step_quarter()
    assert save.to_dict(a) == save.to_dict(b)


# ------------------------------------------------------------------ player GIGO
def test_lv1_voids_round_keeps_costs_and_rival_skips():
    g, mt, m = gmeet()
    snap_support = m["support"]
    plain = _plain_card(g, m)
    _hand(mt, plain, "sp_gigo_lv1")
    cash = g.player.cash
    nego.play_card(g, plain)
    assert m["support"] != snap_support
    spent = cash - g.player.cash
    nego.play_card(g, "sp_gigo_lv1")
    assert m["support"] == pytest.approx(snap_support)
    assert g.player.cash == pytest.approx(cash - spent)           # no refund
    assert mt["ap"] == 0 and all(p.get("void") for p in m["plays"] if p["round"] == 1)
    rival_before = len(m["rival_used"])
    nego.end_round(g)
    assert len(m["rival_used"]) == rival_before and mt["round"] == 2
    assert cr.last_opposing_stance(m["plays"], "rival", nego.cards(g)) is None   # voided cards don't set the wheel


def test_lv2_skips_next_round_and_costs_trust_and_a_curse():
    g, mt, m = gmeet()
    trust = g.player.trust
    _hand(mt, "sp_gigo_lv2")
    nego.play_card(g, "sp_gigo_lv2")
    nego.end_round(g)
    assert mt["round"] == 3 and mt["members"][mt["current"]] is m
    assert g.player.trust == pytest.approx(trust - 1)
    assert g.gigo == {"curses": {"annual": 1}}
    assert save.from_dict(save.to_dict(g)).gigo == g.gigo


def test_lv3_ends_member_at_round_start_support():
    g, mt, m = gmeet()
    support = m["support"]
    trust = g.player.trust
    _hand(mt, "sp_gigo_lv3")
    nego.play_card(g, "sp_gigo_lv3")
    nego.end_round(g)
    assert m["done"] and m["support"] == pytest.approx(support)
    assert g.player.trust == pytest.approx(trust - 2)
    assert g.gigo["curses"]["annual"] == 2


def test_one_gigo_per_meeting_shared_by_checks_and_play():
    g, mt, m = gmeet()
    assert set(gigo.GIGO_IDS) <= set(mt["hand"])                 # always at hand from the start
    assert gigo.hand_count(mt) == len(mt["hand"]) - 3
    nego.play_card(g, "sp_gigo_lv1")
    assert not set(gigo.GIGO_IDS) & set(mt["hand"])                # the other levels leave the hand
    mt["hand"].append("sp_gigo_lv2")
    mt["ap"] = 3
    items = checks(g, "card_core", {"card_id": "sp_gigo_lv2"})
    assert any(i["id"] == "card_special_limit" and not i["ok"] for i in items)
    with pytest.raises(finance.ActionError) as e:
        nego.play_card(g, "sp_gigo_lv2")
    assert e.value.code == "card_special_limit"


# ------------------------------------------------------------------ rival GIGO
def _gain(g, mt, m, amount):
    plain = _plain_card(g, m)
    _hand(mt, plain)
    nego.play_card(g, plain)
    m["support"] = m["gigo_snap"]["vals"]["support"] + amount


def _trig(g, key="rival_trigger"):
    return float(gigo.cfg(g)["rival"][key])


def test_rival_gigo_threshold_is_exact():
    g, mt, m = gmeet()
    _gain(g, mt, m, _trig(g) - 0.1)
    nego.end_round(g)
    assert not any(p.get("gigo") for p in m["plays"]) and mt["gigo"]["rival_left"] == 1
    g, mt, m = gmeet()
    snap = None
    _gain(g, mt, m, _trig(g))
    snap = m["gigo_snap"]["vals"]["support"]
    before = len(m["rival_used"])
    nego.end_round(g)
    assert [p["gigo"] for p in m["plays"] if p.get("gigo")] == [1]
    assert m["support"] == pytest.approx(snap) and len(m["rival_used"]) == before
    assert mt["gigo"]["rival_left"] == 0 and mt["round"] == 2


def test_rival_gigo_by_difficulty():
    g, mt, m = gmeet("easy")
    assert mt["gigo"]["rival_left"] == 0
    _gain(g, mt, m, 50)
    nego.end_round(g)
    assert not any(p.get("gigo") for p in m["plays"])
    g, mt, m = gmeet("hard")
    _gain(g, mt, m, _trig(g, "rival_lv2_trigger"))
    nego.end_round(g)
    assert [p["gigo"] for p in m["plays"] if p.get("gigo")] == [2] and mt["round"] == 3


def test_lock_makes_rival_gigo_fizzle_and_costs_it_ap():
    g, mt, m = gmeet()
    plain = _plain_card(g, m)
    _hand(mt, "sp_gigo_lock", plain)
    nego.play_card(g, "sp_gigo_lock")
    nego.play_card(g, plain)
    m["support"] = m["gigo_snap"]["vals"]["support"] + _trig(g) + 2
    kept = m["support"]
    nego.end_round(g)
    gp = [p for p in m["plays"] if p.get("gigo")]
    assert gp and gp[0]["fizzled"] and m["support"] == pytest.approx(kept)
    assert gigo.rival_ap_delta(m, 2) == -1 and mt["round"] == 2
    assert not any(p.get("void") for p in m["plays"])


# ------------------------------------------------------------------ curses
def test_curses_injected_cost_ap_and_bots_discard_them():
    g, mt, m = gmeet()
    g.gigo = {"curses": {"annual": 2}}
    deck = list(mt["deck"])
    mt["deck"] = deck
    gigo.start(g, mt, "annual")
    assert mt["deck"][0] == "sp_curse_rambling_1" and mt["deck"][2] == "sp_curse_rambling_2"
    assert g.gigo["curses"]["annual"] == 0 and mt["gigo"]["curses"] == 2
    mt["hand"] = ["sp_curse_rambling_1", "sp_curse_rambling_2"]
    assert gigo.round_ap(g, 3, mt) == 1
    mt["ap"] = 3
    played = nego.auto_play(g)
    assert played[:2] == ["sp_curse_rambling_1", "sp_curse_rambling_2"]
    assert not any(c in gigo.CURSE_IDS for c in mt["hand"])


def test_staff_stay_below_the_public_threshold_while_the_rival_holds_gigo():
    g, mt, m = gmeet()
    base = m["support"]
    nego.auto_play(g)
    assert m["support"] - base < _trig(g)
    mt["gigo"]["rival_left"] = 0                      # threat gone: staff play freely again
    assert gigo.staff_ok(g, mt, m, mt["round"], base + 99)


def test_curses_never_enter_a_normal_deck():
    g, mt, m = gmeet()
    assert not any(c in gigo.CURSE_IDS for c in mt["deck"] + mt["hand"])
    assert {"sp_gigo_lv1", "sp_gigo_lv3", "sp_gigo_lock"} <= set(nego.cards(g))
    assert not set(gigo.GIGO_IDS) & set(mt["deck"])


def test_public_view_reports_gigo_state():
    g, mt, m = gmeet()
    v = cr.public_view(g, m, None)["gigo"]
    assert v["rival_left"] == 1 and v["rival_trigger"] == _trig(g) and v["timer_cut_seconds"] == 10


# ------------------------------------------------------------------ financing negotiation
def test_finance_lv1_voids_and_banker_skips():
    g = fin()
    _on(g)
    fn.start(g, "bank_loan", 50)
    n = g.finance_negotiation
    m = n["members"][n["current"]]
    support = m["support"]
    n["hand"], n["ap"] = ["sp_gigo_lv1"], 3
    fn.play_card(g, "sp_gigo_lv1")
    before = len(m["rival_used"])
    fn.end_round(g)
    assert len(m["rival_used"]) == before and m["support"] == pytest.approx(support) and n["round"] == 2
