"""T21 C1: stance wheel shared by the T4 annual meeting and the T19 financing negotiation."""
import copy
import json

import pytest

from chipwar import SemiconductorEngine, card_rules as cr, finance_negotiation as fn, gigo, negotiation as nego, save
from tools.simulate import bot_turn


def test_wheel_is_a_proper_cycle():
    assert cr.relation("DATA", "TRUST") == "win" and cr.relation("TRUST", "DATA") == "lose"
    assert cr.relation("TRUST", "TERMS") == "win" and cr.relation("TERMS", "TRUST") == "lose"
    assert cr.relation("TERMS", "DATA") == "win" and cr.relation("DATA", "TERMS") == "lose"
    for s in cr.STANCES:
        assert cr.relation(s, s) == "even"
        assert sum(cr.relation(s, o) == "win" for o in cr.STANCES) == 1      # each beats exactly one
        assert sum(cr.relation(s, o) == "lose" for o in cr.STANCES) == 1
    assert cr.relation(None, "DATA") == cr.relation("DATA", None) == "even"


def test_all_cards_have_a_stance_in_both_decks():
    g = SemiconductorEngine(seed=1)
    for c in list(nego.cards(g).values()) + list(fn.cards(g).values()):
        # GIGO-family specials (gigo / lock / curse) are stance-less by design (GIGO_CARD.md §1)
        assert c["stance"] in cr.STANCES or c.get("special_kind") in gigo.KINDS
        if c.get("special_kind") in gigo.KINDS:
            assert c["stance"] is None


def _meeting_engine(enabled):
    from tests.test_negotiation import meeting_game        # contested 2001 annual meeting fixture
    g = meeting_game()
    g.cfg["card_rules"] = dict(g.cfg["card_rules"], enabled=enabled)
    return g


def test_disabled_multiplier_is_exactly_one():
    g = _meeting_engine(False)
    m = g.pending_meeting["members"][g.pending_meeting["current"]]
    card = next(c for c in nego.cards(g).values() if c["side"] == "player")
    m["plays"].append({"side": "rival", "card": next(i for i, c in nego.cards(g).items() if c["side"] == "rival"), "round": 1})
    assert cr.multiplier(g, m["plays"], "player", card, nego.cards(g)) == 1.0


def test_t4_effect_scales_by_wheel_only_when_enabled():
    for enabled, want in ((False, 1.0), (True, 1.5)):
        g = _meeting_engine(enabled)
        mt = g.pending_meeting
        m = mt["members"][mt["current"]]
        pool = nego.cards(g)
        winner = next(c for c in pool.values() if c["side"] == "player" and c["stance"] == "DATA"
                      and nego._static_ok(g, c) and c["effects"][0]["criterion"] in nego.CRITERIA)
        rival = next(i for i, c in pool.items() if c["side"] == "rival" and c["stance"] == "TRUST")
        m["plays"] = [{"side": "rival", "card": rival, "round": 1}]       # DATA beats TRUST
        crit, v = winner["effects"][0]["criterion"], float(winner["effects"][0]["value"])
        before = m["mods_player"][crit]
        m["plays"].append({"side": "player", "card": winner["id"], "round": 1})
        nego._apply_effects(g, m, winner, "player")
        assert m["mods_player"][crit] - before == pytest.approx(v * want)


def test_losing_card_is_halved_and_same_stance_is_neutral():
    g = _meeting_engine(True)
    pool = nego.cards(g)
    terms = next(c for c in pool.values() if c["side"] == "player" and c["stance"] == "TERMS")
    data_rival = next(i for i, c in pool.items() if c["side"] == "rival" and c["stance"] == "DATA")
    terms_rival = next((i for i, c in pool.items() if c["side"] == "rival" and c["stance"] == "TERMS"), None)
    plays = [{"side": "rival", "card": data_rival, "round": 1}]
    assert cr.multiplier(g, plays, "player", terms, pool) == 1.5          # TERMS beats DATA
    trust = next(c for c in pool.values() if c["side"] == "player" and c["stance"] == "TRUST")
    assert cr.multiplier(g, plays, "player", trust, pool) == 0.5          # DATA beats TRUST
    if terms_rival:
        assert cr.multiplier(g, [{"side": "rival", "card": terms_rival, "round": 1}], "player", terms, pool) == 1.0
    assert cr.multiplier(g, [], "player", terms, pool) == 1.0              # opponent has not played


def _fin_game(enabled):
    g = SemiconductorEngine(seed=3, company="tsmc")
    for _ in range(8):
        bot_turn(g)
        if g.pending_event:
            continue
        g.step_quarter()
    g.cfg["finance_negotiation"] = dict(g.cfg["finance_negotiation"], enabled=True)
    g.cfg["card_rules"] = dict(g.cfg["card_rules"], enabled=enabled)
    g.pending_event = None
    g.pending_meeting = None
    return g


def test_financing_cards_use_the_wheel_and_view_exposes_preview():
    on = _fin_game(True)
    fn.start(on, "bank_loan", 40.0)
    n = on.finance_negotiation
    m = n["members"][0]
    pool = fn.cards(on)
    rival = next(i for i, c in pool.items() if c["side"] == "rival" and c["stance"] == "DATA")
    m["plays"] = [{"side": "rival", "card": rival, "round": 1}]
    terms_card = next(c for c in pool.values() if c["side"] == "player" and c["stance"] == "TERMS")
    n["hand"] = [terms_card["id"]]
    n["ap"] = 3
    view = fn.view(on)
    assert view["rules_enabled"] and view["hand"][0]["rules"]["relation"] == "win"
    crit, v = terms_card["effects"][0]["criterion"], float(terms_card["effects"][0]["value"])
    before = m["mods"][crit]
    fn.play_card(on, terms_card["id"])
    assert m["mods"][crit] - before == pytest.approx(v * 1.5)


def test_disabled_negotiation_results_identical_to_before_rules():
    """With card_rules off, a full negotiation equals one with the key removed entirely."""
    a, b = _fin_game(False), _fin_game(False)
    del b.cfg["card_rules"]
    fn.start(a, "bank_loan", 40.0)
    fn.start(b, "bank_loan", 40.0)
    assert fn.auto_negotiation(a) == fn.auto_negotiation(b)


def test_save_roundtrip_keeps_stance_state_consistent():
    g = _fin_game(True)
    fn.start(g, "bank_loan", 40.0)
    fn.play_card(g, g.finance_negotiation["hand"][0])
    g2 = save.from_dict(json.loads(json.dumps(save.to_dict(g))))
    g2.cfg["finance_negotiation"]["enabled"] = True
    g2.cfg["card_rules"]["enabled"] = True
    assert fn.auto_negotiation(g) == fn.auto_negotiation(g2)
