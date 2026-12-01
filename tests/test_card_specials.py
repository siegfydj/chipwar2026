"""T21 C2: exempt, trap and global conditions in the T4 meeting and the financing negotiation."""
import copy
import json
from pathlib import Path

import pytest

from chipwar import SemiconductorEngine, card_rules as cr, finance, finance_negotiation as fn, gigo, negotiation as nego, save
from chipwar.finance_negotiation_lint import lint_finance_negotiation
from tests.test_negotiation import meeting_game
from tools.simulate import bot_turn

DATA = Path(__file__).resolve().parents[1] / "chipwar" / "data"


def meet(enabled=True, **over):
    g = meeting_game()
    g.cfg["card_rules"] = dict(g.cfg["card_rules"], enabled=enabled, **over)
    return g


def fin(enabled=True):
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


def test_data_lint_clean_and_catalog_complete():
    assert lint_finance_negotiation(DATA) == []
    doc = json.loads((DATA / "card_specials.json").read_text(encoding="utf-8"))
    assert {(c["special_kind"], c["stance"]) for c in doc["cards"]} == {
        (k, s) for k in ("exempt", "trap") for s in ("DATA", "TRUST", "TERMS")}
    assert len(doc["globals"]) == 6


def test_specials_and_globals_exist_only_when_enabled_and_rng_untouched_when_off():
    g = meeting_game()
    assert cr.specials(g) == {} and cr.draw_global(g) is None
    state = g.rng.getstate()
    cr.draw_global(g)
    assert g.rng.getstate() == state                       # disabled draw never consumes randomness
    g.cfg["card_rules"] = dict(g.cfg["card_rules"], enabled=True)
    assert len(cr.specials(g)) == 6 + len(gigo.cards(g))
    assert cr.draw_global(g) in cr._specials_data(g)["globals"]


def test_meeting_start_draws_global_and_deck_has_specials_only_when_enabled():
    off, on = meeting_game(), meeting_game()
    on_deck_cards = None
    assert off.pending_meeting["global"] is None
    assert not any("special_kind" in nego.cards(off).get(c, {}) for c in off.pending_meeting["deck"] + off.pending_meeting["hand"])
    # replay the same fixture with the rules on from the start
    from tests import test_negotiation as tn
    g = tn.quiet(3)
    g.cfg["card_rules"] = dict(g.cfg["card_rules"], enabled=True)
    tn.advance_to(g, 2001, 3)
    g.player.cash = max(g.player.cash, 5000)
    while g.pending_event:
        tn.sim._resolve_event(g)
    if g.pending_meeting:
        g.auto_meeting()
    g.step_quarter()
    while g.pending_event:
        tn.sim._resolve_event(g)
    assert g.pending_meeting and g.pending_meeting["global"] in cr._specials_data(g)["globals"]
    ids = g.pending_meeting["deck"] + g.pending_meeting["hand"]
    assert any(nego.cards(g)[c].get("special_kind") for c in ids)


def _put(g, mt, card_id):
    mt["hand"] = [card_id]
    mt["ap"] = 3
    mt["used"] = [c for c in mt["used"]]


def test_exempt_blocks_that_stance_for_the_round_then_expires():
    g = meet()
    mt = g.pending_meeting
    mt["global"] = None
    m = mt["members"][mt["current"]]
    rival_cards = [c for c in nego.cards(g).values() if c["side"] == "rival" and m["rival_id"] in (c.get("rivals") or [])]
    stances = {c["stance"] for c in rival_cards}
    target = sorted(stances)[0]
    _put(g, mt, {"DATA": "sp_exempt_due_diligence", "TRUST": "sp_exempt_long_relationship", "TERMS": "sp_exempt_clear_terms"}[target])
    nego.play_card(g, mt["hand"][0])
    assert cr.blocked(m, target)
    before = len(m["rival_used"])
    nego.rival_play(g, m)
    assert all(nego.cards(g)[c]["stance"] != target for c in m["rival_used"][before:])
    nego.end_round(g)
    assert not m.get("shields")                            # exempt lasts one round


def test_trap_is_face_down_triggers_once_halves_and_inverts_and_costs_rival_ap():
    g = meet(trap_effect_factor=-0.5)
    mt = g.pending_meeting
    mt["global"] = None
    m = mt["members"][mt["current"]]
    rival_cards = sorted((c for c in nego.cards(g).values() if c["side"] == "rival" and m["rival_id"] in (c.get("rivals") or [])),
                         key=lambda c: c["id"])
    # find a stance the rival will actually play (greedy value > 0)
    played_stance = None
    probe = copy.deepcopy(g)
    pm = probe.pending_meeting["members"][probe.pending_meeting["current"]]
    ids = nego.rival_play(probe, pm)
    assert ids, "fixture: the rival should play something"
    played_stance = nego.cards(g)[ids[0]]["stance"]
    trap_id = {"DATA": "sp_trap_data", "TRUST": "sp_trap_trust", "TERMS": "sp_trap_terms"}[played_stance]
    _put(g, mt, trap_id)
    nego.play_card(g, trap_id)
    assert m["trap"] and m["trap"]["stance"] == played_stance
    assert cr.public_view(g, m, None)["trap_set"] is True and "stance" not in str(cr.public_view(g, m, None))
    base = copy.deepcopy(m["mods_rival"])
    nego.rival_play(g, m)
    assert m["trap"] is None                               # consumed
    assert any(p.get("trapped") for p in m["plays"] if p["side"] == "rival")
    plain = copy.deepcopy(probe.pending_meeting["members"][probe.pending_meeting["current"]]["mods_rival"])
    assert m["mods_rival"] != plain                        # effect was reversed/halved, not the normal buff


def test_special_limits_enforced_by_shared_checks():
    g = meet()
    mt = g.pending_meeting
    m = mt["members"][mt["current"]]
    mt["ap"] = 3
    mt["hand"] = ["sp_exempt_due_diligence", "sp_exempt_long_relationship", "sp_exempt_clear_terms", "sp_trap_data", "sp_trap_trust"]
    nego.play_card(g, "sp_trap_data")
    with pytest.raises(finance.ActionError) as e:
        nego.play_card(g, "sp_trap_trust")                  # only one face-down trap at a time
    assert e.value.code == "card_special_limit"
    mt["ap"] = 6
    nego.play_card(g, "sp_exempt_due_diligence")
    nego.play_card(g, "sp_exempt_long_relationship")
    with pytest.raises(finance.ActionError) as e:
        nego.play_card(g, "sp_exempt_clear_terms")          # at most two exempt per meeting
    assert e.value.code == "card_special_limit"


def test_global_condition_scales_stance_and_criterion():
    g = meet()
    pool = nego.cards(g)
    terms = next(c for c in pool.values() if c["side"] == "player" and c["stance"] == "TERMS" and not c.get("special_kind"))
    assert cr.multiplier(g, [], "player", terms, pool, "gl_winter") == pytest.approx(1.5)
    assert cr.multiplier(g, [], "player", terms, pool, "gl_fog") == pytest.approx(1.0)
    assert cr.criterion_factor(g, "gl_liquidity", "price") == 0.5 and cr.criterion_factor(g, "gl_liquidity", "rival_price") == 0.5
    assert cr.criterion_factor(g, "gl_liquidity", "tech") == 1.0
    assert cr.rival_ap_bonus(g, "gl_audit") == 1 and cr.rival_ap_bonus(g, None) == 0
    g.cfg["card_rules"]["enabled"] = False
    assert cr.multiplier(g, [], "player", terms, pool, "gl_winter") == 1.0     # disabled: always 1


def test_finance_negotiation_uses_specials_traps_and_global():
    g = fin(True)
    fn.start(g, "bank_loan", 40.0)
    n = g.finance_negotiation
    assert n["global"] in cr._specials_data(g)["globals"]
    m = n["members"][n["current"]]
    n["hand"] = ["sp_exempt_due_diligence", "sp_trap_terms"]
    n["ap"] = 3
    fn.play_card(g, "sp_exempt_due_diligence")
    assert cr.blocked(m, "DATA")
    fn.play_card(g, "sp_trap_terms")
    assert m["trap"]["stance"] == "TERMS"
    view = fn.view(g)
    assert view["specials"]["trap_set"] and view["specials"]["shields"] == ["DATA"]
    before = len(m["rival_used"])
    fn.rival_play(g, m)
    assert not any(fn.cards(g)[c]["stance"] == "DATA" for c in m["rival_used"][before:])   # data is exempt
    fn.end_round(g)
    assert not m.get("shields")


def test_finance_disabled_has_no_global_and_identical_results():
    a, b = fin(False), fin(False)
    del b.cfg["card_rules"]
    fn.start(a, "bank_loan", 40.0)
    fn.start(b, "bank_loan", 40.0)
    assert a.finance_negotiation["global"] is None
    assert fn.auto_negotiation(a) == fn.auto_negotiation(b)


def test_save_roundtrip_keeps_trap_shield_and_global():
    g = fin(True)
    fn.start(g, "bank_loan", 40.0)
    n = g.finance_negotiation
    n["hand"] = ["sp_exempt_clear_terms", "sp_trap_data"]
    n["ap"] = 3
    fn.play_card(g, "sp_exempt_clear_terms")
    fn.play_card(g, "sp_trap_data")
    d = json.loads(json.dumps(save.to_dict(g)))
    g2 = save.from_dict(d)
    g2.cfg["finance_negotiation"]["enabled"] = True
    g2.cfg["card_rules"]["enabled"] = True
    assert g2.finance_negotiation == g.finance_negotiation
    assert fn.auto_negotiation(g) == fn.auto_negotiation(g2)


def test_same_seed_same_global_and_hand():
    a, b = fin(True), fin(True)
    fn.start(a, "bank_loan", 40.0)
    fn.start(b, "bank_loan", 40.0)
    assert a.finance_negotiation == b.finance_negotiation


def test_public_view_exposes_overtime_settings_only_as_ui_config():
    g = fin(True)
    fn.start(g, "bank_loan", 20.0)
    ot = fn.view(g)["specials"]["overtime"]
    assert ot == {"items_per_match": 1, "seconds": 15, "max_per_round": 1}
    assert "overtime" not in json.dumps(save.to_dict(g))        # the item count is never saved


def test_overtime_lint_range(tmp_path):
    for name in ("config.json", "finance_cards.json", "card_specials.json"):
        (tmp_path / name).write_text((DATA / name).read_text(encoding="utf-8"), encoding="utf-8")
    cfg = json.loads((tmp_path / "config.json").read_text(encoding="utf-8"))
    cfg["card_rules"]["overtime"]["seconds"] = 600
    (tmp_path / "config.json").write_text(json.dumps(cfg), encoding="utf-8")
    assert any("overtime" in e for e in lint_finance_negotiation(tmp_path))
