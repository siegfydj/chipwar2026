"""Order card battle and bank briefing quiz (owner 2026-12-02): both off by default; with them off the
game is unchanged; AI resolve keeps the hidden roll's outcome."""
import json

from chipwar import SemiconductorEngine
from chipwar import loan_quiz as lq
from chipwar import order_battle as ob
from chipwar import webapi as w
from chipwar.finance import ActionError


def _play(g, quarters):
    for _ in range(quarters):
        if g.pending_event:
            ch = g.pending_event.get("choices")
            if ch:
                g.resolve_event(len(ch) - 1)
            else:
                g.pending_event = None
        if g.pending_meeting:
            g.auto_meeting()
        g.step_quarter()


def test_defaults_off_and_no_battles():
    g = SemiconductorEngine(seed=3)
    assert not ob.enabled(g) and not lq.enabled(g)
    _play(g, 30)
    assert all(o.battle is None for o in g.offers)


def _battle_game(seed=4):
    g = SemiconductorEngine(seed=seed)
    g.cfg["order_battle"]["enabled"] = True
    for _ in range(60):
        _play(g, 1)
        if any(o.battle for o in g.offers):
            return g
    raise AssertionError("no offer in 60 quarters")


def test_every_offer_has_a_battle_from_the_first_quarter():
    g = SemiconductorEngine(seed=1)
    g.cfg["order_battle"]["enabled"] = True
    g.offers = []
    g._generate_offers()
    assert g.offers and all(o.battle for o in g.offers)


def test_open_battle_blocks_accept_and_auto_follows_the_roll():
    g = _battle_game()
    i = next(i for i, o in enumerate(g.offers) if o.battle)
    o = g.offers[i]
    try:
        g.accept_offer(i)
        raise AssertionError("accepted an open battle")
    except ActionError as e:
        assert e.code == "battle_open"
    want = "small_win" if o.battle["auto"] == "win" else "big_loss"
    n = len(g.offers)
    ob.auto(g, i)
    assert o.battle["result"] == want
    assert len(g.offers) == (n if want == "small_win" else n - 1)


def test_three_rounds_finish_a_battle():
    g = _battle_game(5)
    i = next(i for i, o in enumerate(g.offers) if o.battle)
    o = g.offers[i]
    v = ob.start(g, i)
    assert len(v["hand"]) == g.cfg["order_battle"]["hand_size"]
    for _ in range(3):
        if o.battle["status"] != "open":
            break
        ob.play_card(g, i if i < len(g.offers) and g.offers[i] is o else i, next(iter(o.battle["hand"])))
    assert o.battle["status"] == "done" and o.battle["result"] in ("big_win", "small_win", "small_loss", "big_loss")


def test_quiz_scores_counters_and_moves_the_rate():
    j = json.loads(w.new_game(2))
    g = w.G
    g.pending_event = None
    g.cfg["loan_quiz"]["enabled"] = True
    r = json.loads(w.quiz_start(50))
    assert r["ok"], r["error"]
    best = [lq._data(g)["personas"][q["persona"]]["beats_by"] for q in g.loan_quiz["questions"]]
    base = r["result"]["base_rate"]
    r = json.loads(w.quiz_submit(json.dumps(best)))
    assert r["ok"], r["error"]
    assert r["result"]["score"] == 3 and abs(r["result"]["rate"] - (base - 0.015)) < 1e-9
    assert json.loads(w.quiz_submit(json.dumps(best)))["ok"] is False      # one quiz, one loan
