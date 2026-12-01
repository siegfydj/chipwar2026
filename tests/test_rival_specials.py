"""T21 C3: the rival uses exempts (normal+), a hidden trap and a telegraph (hard)."""
import copy
import json

import pytest

from chipwar import SemiconductorEngine, card_rules as cr, finance, finance_negotiation as fn, negotiation as nego, save
from tests.test_negotiation import meeting_game
from tools.simulate import bot_turn


def meet(difficulty="normal", enabled=True):
    g = meeting_game()
    g.difficulty = difficulty
    g.cfg["card_rules"] = dict(g.cfg["card_rules"], enabled=enabled)
    return g


def reopen(g):
    """Re-run the member-open hook (the fixture opened the meeting before difficulty was set)."""
    mt = g.pending_meeting
    m = mt["members"][mt["current"]]
    for k in ("rival_trap", "rival_exempt_used", "blocked", "telegraph"):
        m.pop(k, None)
    nego._open_member(g, m)
    return m


def test_levels_by_difficulty_and_disabled_is_zero():
    g = meet("easy")
    assert [cr.rival_level(SemiconductorEngine(seed=1, difficulty=d)) for d in ("easy", "normal", "hard")] == [0, 1, 2]  # config on by default (2026-12-01)
    for d, want in (("easy", 0), ("normal", 1), ("hard", 2)):
        g.difficulty = d
        assert cr.rival_level(g) == want
    g.cfg["card_rules"]["enabled"] = False
    assert cr.rival_level(g) == 0


def test_easy_rival_uses_no_specials():
    g = meet("easy")
    m = reopen(g)
    assert "rival_trap" not in m and m.get("telegraph") is None
    nego.end_round(g)
    assert not m.get("blocked")


def test_normal_rival_exempts_the_stance_you_used_most_for_next_round_only():
    g = meet("normal")
    m = reopen(g)
    mt = g.pending_meeting
    pool = nego.cards(g)
    mine = [c for c in pool.values() if c["side"] == "player" and not c.get("special_kind") and nego._static_ok(g, c)]
    data_card = next(c for c in mine if c["stance"] == "DATA")
    mt["hand"], mt["ap"] = [data_card["id"]], 3
    nego.play_card(g, data_card["id"])
    nego.end_round(g)
    assert m["blocked"] == [{"stance": "DATA", "round": 2}] and mt["round"] == 2
    assert cr.public_view(g, m, None)["blocked"] == ["DATA"]
    other = next((c for c in mine if c["stance"] == "DATA" and c["id"] != data_card["id"]), None)
    if other:
        mt["hand"], mt["ap"] = [other["id"]], 3
        with pytest.raises(finance.ActionError) as e:
            nego.play_card(g, other["id"])
        assert e.value.code == "card_blocked"
    nego.end_round(g)
    assert not [b for b in m.get("blocked", []) if b["round"] == 2]       # expired after round 2


def test_exempt_is_once_per_member():
    g = meet("normal")
    m = reopen(g)
    mt = g.pending_meeting
    pool = nego.cards(g)
    card = next(c for c in pool.values() if c["side"] == "player" and not c.get("special_kind") and nego._static_ok(g, c))
    mt["hand"], mt["ap"] = [card["id"]], 3
    nego.play_card(g, card["id"])
    nego.end_round(g)
    assert m["rival_exempt_used"] == 1
    mt["hand"], mt["ap"] = [next(c["id"] for c in pool.values() if c["side"] == "player" and c["stance"] != card["stance"] and not c.get("special_kind") and nego._static_ok(g, c))], 3
    nego.play_card(g, mt["hand"][0])
    nego.end_round(g)
    assert m["rival_exempt_used"] == 1                                    # no second exempt


def test_hard_rival_sets_a_hidden_trap_and_telegraphs():
    g = meet("hard")
    m = reopen(g)
    mt = g.pending_meeting
    assert m["rival_trap"]["stance"] in cr.STANCES
    view = cr.public_view(g, m, None)
    assert view["rival_trap_set"] is True
    assert "rival_trap\"" not in json.dumps(view)                          # the trap's stance key is never exposed
    assert view["telegraph"] in cr.STANCES or view["telegraph"] is None
    trap_stance = m["rival_trap"]["stance"]
    pool = nego.cards(g)
    victim = next(c for c in pool.values() if c["side"] == "player" and not c.get("special_kind") and c["stance"] == trap_stance and nego._static_ok(g, c))
    mt["hand"], mt["ap"] = [victim["id"]], 3
    before = copy.deepcopy(m["mods_player"])
    nego.play_card(g, victim["id"])
    crit = victim["effects"][0]["criterion"]
    assert m["rival_trap"] is None and m["rival_trap_sprung"] == trap_stance
    assert m["plays"][-1]["trapped"] == "rival"
    assert mt["ap"] == max(0, 3 - victim["ap"] - 1)                       # the trap also costs you 1 AP
    factor = cr.cfg(g)["trap_effect_factor"]
    assert m["mods_player"][crit] - before[crit] == pytest.approx(victim["effects"][0]["value"] * factor * cr.multiplier(g, [], "player", victim, pool, mt.get("global")) * cr.criterion_factor(g, mt.get("global"), crit), abs=1e-6) or crit.startswith("rival_")
    assert cr.public_view(g, m, None)["rival_trap_sprung"] == trap_stance


def test_special_cards_do_not_spring_the_rival_trap():
    g = meet("hard")
    m = reopen(g)
    mt = g.pending_meeting
    stance = m["rival_trap"]["stance"]
    sp = {"DATA": "sp_exempt_due_diligence", "TRUST": "sp_exempt_long_relationship", "TERMS": "sp_exempt_clear_terms"}[stance]
    mt["hand"], mt["ap"] = [sp], 3
    nego.play_card(g, sp)
    assert m["rival_trap"] is not None


def test_telegraph_matches_what_the_rival_actually_leads_with():
    g = meet("hard")
    m = reopen(g)
    announced = m["telegraph"]
    probe = copy.deepcopy(g)
    pm = probe.pending_meeting["members"][probe.pending_meeting["current"]]
    played = nego.rival_play(probe, pm)
    if announced is None:
        assert not played
    else:
        assert nego.cards(g)[played[0]]["stance"] == announced


def test_disabled_or_off_state_never_touches_member_fields():
    g = meet("hard", enabled=False)
    m = g.pending_meeting["members"][g.pending_meeting["current"]]
    nego.end_round(g)
    assert "rival_trap" not in m and not m.get("blocked") and m.get("telegraph") is None


def fin(difficulty):
    g = SemiconductorEngine(seed=3, company="tsmc", difficulty=difficulty)
    for _ in range(8):
        bot_turn(g)
        if g.pending_event:
            continue
        g.step_quarter()
    g.cfg["finance_negotiation"] = dict(g.cfg["finance_negotiation"], enabled=True)
    g.cfg["card_rules"] = dict(g.cfg["card_rules"], enabled=True)
    g.pending_event = None
    g.pending_meeting = None
    return g


def test_finance_hard_banker_trap_exempt_and_telegraph_and_save():
    g = fin("hard")
    fn.start(g, "bank_loan", 20.0)
    n = g.finance_negotiation
    m = n["members"][0]
    assert m["rival_trap"]["stance"] in cr.STANCES
    view = fn.view(g)
    assert view["specials"]["rival_trap_set"] and "telegraph" in view["specials"]
    stance = m["rival_trap"]["stance"]
    victim = next(c for c in fn.cards(g).values() if c["side"] == "player" and not c.get("special_kind") and c["stance"] == stance and c["kind"] in ("bank_loan", "any"))
    n["hand"], n["ap"] = [victim["id"]], 3
    fn.play_card(g, victim["id"])
    assert m["rival_trap"] is None and n["ap"] == max(0, 3 - victim["ap"] - 1)
    g2 = save.from_dict(json.loads(json.dumps(save.to_dict(g))))
    g2.cfg["finance_negotiation"]["enabled"] = True
    g2.cfg["card_rules"]["enabled"] = True
    assert g2.finance_negotiation == g.finance_negotiation
    assert fn.auto_negotiation(g) == fn.auto_negotiation(g2)


def test_finance_normal_banker_blocks_your_main_stance_next_round_with_shared_check():
    g = fin("normal")
    fn.start(g, "bank_loan", 40.0)
    n = g.finance_negotiation
    cards = [c for c in fn.cards(g).values() if c["side"] == "player" and not c.get("special_kind") and c["kind"] in ("bank_loan", "any")]
    first = cards[0]
    n["hand"], n["ap"] = [first["id"]] + [c["id"] for c in cards if c["stance"] == first["stance"] and c["id"] != first["id"]][:1], 3
    fn.play_card(g, first["id"])
    fn.end_round(g)
    m = n["members"][0]
    assert m["blocked"] == [{"stance": first["stance"], "round": 2}]
    from chipwar.action_checks import preflight
    same = next((c for c in cards if c["stance"] == first["stance"] and c["id"] != first["id"]), None)
    if same:
        n["hand"], n["ap"] = [same["id"]], 3
        pre = preflight(g, "fin_card", {"card_id": same["id"]})
        assert not pre["ok"] and next(c["code"] for c in pre["checks"] if not c["ok"]) == "card_blocked"
        with pytest.raises(finance.ActionError) as e:
            fn.play_card(g, same["id"])
        assert e.value.code == "card_blocked"
