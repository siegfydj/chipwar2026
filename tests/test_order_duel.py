"""R-033 order duel (docs/design/ORDER_DUEL.md): optional three-round card contest per contested order."""
import copy

import pytest

from chipwar import SemiconductorEngine
from chipwar import order_duel as od
from chipwar.save import from_dict, to_dict


def quiet(seed=0, enabled=True):
    g = SemiconductorEngine(seed=seed, company="tsmc")
    g.event_defs = []
    g.pending_event = None
    g.cfg["order_duel"] = dict(g.cfg["order_duel"], enabled=enabled)
    return g


def fake_order(g, p=0.5):
    cl = g.clients[0]
    return od.make_contested(g, cl, g.player.best_node, 10.0, 100.0, 6, p, "對手甲")


def test_default_off_and_roundtrip_config():
    g = SemiconductorEngine(seed=1, company="tsmc")
    assert not od.enabled(g)
    assert g.contested == []


def test_off_draws_identical_offers():
    a, b = quiet(3, enabled=False), SemiconductorEngine(seed=3, company="tsmc")
    b.event_defs = []
    b.pending_event = None
    for _ in range(12):
        for g in (a, b):
            g.player.cash = max(g.player.cash, 5000)
            g.step_quarter()
    assert [(o.client_name, o.tech_node, o.price_per_wafer) for o in a.offers] == \
           [(o.client_name, o.tech_node, o.price_per_wafer) for o in b.offers]


def test_round_win_prob_inverts_majority():
    for p in (0.2, 0.5, 0.8):
        q = od.round_win_prob(p)
        assert abs(3 * q ** 2 * (1 - q) + q ** 3 - p) < 1e-6


def test_enabled_creates_contested_orders_when_rivals_exist():
    g = quiet(5)
    found = False
    for _ in range(40):
        g.player.cash = max(g.player.cash, 5000)
        g.step_quarter()
        if g.contested:
            found = True
            break
    assert found
    c = g.contested[0]
    assert len(c["criteria"]) == 2 and c["rival"] and 0 < c["p"] <= 1


def test_play_full_duel_and_apply_outcome():
    g = quiet(7)
    g.contested = [fake_order(g, 0.5)]
    n0 = len(g.offers)
    c = od.start(g, 0)
    assert len(c["duel"]["hand"]) == 5
    for card in c["duel"]["hand"][:3]:
        od.play(g, 0, card)
    r = c["duel"]["result"]
    assert c["duel"]["done"] and r["score"] in ("3-0", "2-1", "1-2", "0-3")
    if r["score"] == "0-3":
        assert g.battle["lost"].get("對手甲") == 1 and len(g.offers) == n0
    else:
        assert len(g.offers) == n0 + 1


def test_cannot_replay_card_or_finished_duel():
    g = quiet(8)
    g.contested = [fake_order(g)]
    c = od.start(g, 0)
    card = c["duel"]["hand"][0]
    od.play(g, 0, card)
    with pytest.raises(ValueError):
        od.play(g, 0, card)
    with pytest.raises(ValueError):
        od.play(g, 0, "not-a-card")


def test_price_card_wins_round_and_cuts_price():
    g = quiet(9)
    g.contested = [fake_order(g, 0.5)]
    c = od.start(g, 0)
    c["duel"]["hand"] = ["price", "tech", "yield", "capacity", "trust"]
    c["duel"]["hand_vals"] = {k: 1.0 for k in c["duel"]["hand"]}
    c["duel"]["hand_vals"]["price"] = 1.0
    c["duel"]["rival_vals"] = [999.0, 999.0, 999.0]
    od.play(g, 0, "price")
    assert c["duel"]["round_results"][0]["win"] is True
    od.play(g, 0, "tech")
    od.play(g, 0, "yield")
    assert c["duel"]["result"]["score"] == "1-2"
    o = g.offers[-1]
    assert o.price_per_wafer == pytest.approx(100.0 * 0.95 * 0.95, abs=0.02)
    assert o.wafers_per_quarter == pytest.approx(5.0)
    assert o.quarters_left == 4


def test_big_win_pays_more():
    g = quiet(10)
    g.contested = [fake_order(g, 0.5)]
    c = od.start(g, 0)
    c["duel"]["hand_vals"] = {k: 1000.0 for k in c["duel"]["hand"]}
    c["duel"]["rival_vals"] = [1.0, 1.0, 1.0]
    rel0 = g.relation(c["client"])
    for card in [x for x in c["duel"]["hand"] if x != "price"][:3]:
        od.play(g, 0, card)
    assert c["duel"]["result"]["score"] == "3-0"
    assert g.offers[-1].price_per_wafer == pytest.approx(110.0)
    assert g.offers[-1].quarters_left == 8
    assert g.relation(c["client"]) == pytest.approx(min(100.0, rel0 + 5))


def test_random_play_win_rate_tracks_p():
    """Calibration: a player picking non-price cards at random wins about p of the time."""
    for p in (0.3, 0.5, 0.7):
        wins = n = 0
        for seed in range(300):
            g = quiet(seed)
            g.contested = [fake_order(g, p)]
            c = od.start(g, 0)
            pool = [x for x in c["duel"]["hand"] if x != "price"]
            g.rng.shuffle(pool)
            for card in pool[:3]:
                od.play(g, 0, card)
            n += 1
            wins += c["duel"]["result"]["score"] in ("3-0", "2-1")
        assert abs(wins / n - p) < 0.12, (p, wins / n)


def test_matching_client_criteria_beats_random():
    wins_smart = wins_rand = 0
    for seed in range(200):
        for smart in (True, False):
            g = quiet(seed)
            g.contested = [fake_order(g, 0.5)]
            c = od.start(g, 0)
            hand = [x for x in c["duel"]["hand"] if x != "price"]
            if smart:
                hand.sort(key=lambda x: (x not in c["criteria"], -c["duel"]["hand_vals"][x]))
            else:
                g.rng.shuffle(hand)
            for card in hand[:3]:
                od.play(g, 0, card)
            if c["duel"]["result"]["score"] in ("3-0", "2-1"):
                if smart:
                    wins_smart += 1
                else:
                    wins_rand += 1
    assert wins_smart > wins_rand


def test_auto_matches_old_roll_and_auto_all():
    g = quiet(11)
    g.contested = [fake_order(g, 1.0), fake_order(g, 0.0)]
    assert od.pending(g) == [0, 1]
    n0 = len(g.offers)
    assert od.auto_all(g) == 2
    assert od.pending(g) == []
    assert len(g.offers) == n0 + 1 and g.battle["lost"]["對手甲"] == 1
    with pytest.raises(ValueError):
        od.auto(g, 0)


def test_save_roundtrip_midduel():
    g = quiet(12)
    g.contested = [fake_order(g, 0.5)]
    c = od.start(g, 0)
    od.play(g, 0, c["duel"]["hand"][0])
    h = from_dict(copy.deepcopy(to_dict(g)))
    assert h.contested == g.contested
    od.play(h, 0, h.contested[0]["duel"]["hand"][1])
    assert len(h.contested[0]["duel"]["played"]) == 2


def test_bad_index_rejected():
    g = quiet(13)
    with pytest.raises(ValueError):
        od.start(g, 0)
