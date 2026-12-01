"""Card negotiation engine (T4 P1): docs/design/CARD_BATTLE_ENGINE.md §3–§7, §9."""
import copy
import hashlib
import importlib.util
import json
import pathlib

import pytest

from chipwar import ActionError, SemiconductorEngine
from chipwar import competitors as comp
from chipwar import engine as engine_mod
from chipwar import i18n
from chipwar import negotiation as nego
from chipwar.models import Fab
from chipwar.save import VERSION, from_dict, to_dict

ROOT = pathlib.Path(__file__).parents[1]
spec = importlib.util.spec_from_file_location("sim", ROOT / "tools" / "simulate.py")
sim = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sim)


# ------------------------------------------------------------------ helpers
def quiet(seed=0, company="tsmc", **kw):
    """Classic meeting rules: card_rules (and GIGO) off, so these tests pin the base engine."""
    g = SemiconductorEngine(seed=seed, company=company, **kw)
    g.cfg["card_rules"] = dict(g.cfg["card_rules"], enabled=False)
    g.event_defs = []
    g.pending_event = None
    return g


def advance_to(g, year, quarter=1):
    """Step quarters (delegating meetings) until (year, quarter); keeps the company solvent."""
    while (g.year, g.quarter) < (year, quarter):
        g.player.cash = max(g.player.cash, 5000)
        while g.pending_event:
            sim._resolve_event(g)
        if g.pending_meeting:
            g.auto_meeting()
        g.step_quarter()


def meeting_game(seed=3, year=2001, events=False):
    """A TSMC game (quiet unless events=True) paused at the start of a contested annual meeting."""
    g = SemiconductorEngine(seed=seed) if events else quiet(seed)
    advance_to(g, year, 3)
    g.player.cash = max(g.player.cash, 5000)
    while g.pending_event:
        sim._resolve_event(g)
    if g.pending_meeting:
        g.auto_meeting()
    g.step_quarter()                        # -> Q4, meeting starts
    while g.pending_event:
        sim._resolve_event(g)
    assert g.pending_meeting, "expected a meeting with rivals"
    return g


def synthetic_card(cid, **over):
    c = {"id": cid, "name_zh": cid, "name_en": cid, "side": "player", "category": "price", "ap": 1,
         "effects": [{"criterion": "price", "value": 2}],
         "cost": {"cash": 0, "margin_pct": 0, "reserve_capacity_pct": 0, "penalty_risk": "low"},
         "requires": {"tech": None, "company_type": "any", "min_relationship": 0},
         "real_basis_zh": "x", "flavor_zh": "x", "confidence": "med"}
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(c.get(k), dict):
            c[k] = {**c[k], **v}
        else:
            c[k] = v
    return c


def with_card(g, card):
    nego.cards(g)[card["id"]] = card
    g.pending_meeting["hand"].append(card["id"])
    return card


# ------------------------------------------------------------------ config
def test_config_block_has_spec_keys():
    cb = engine_mod.load_json("config.json")["card_battle"]
    for k in ("enabled", "meeting_quarter", "committee_size", "rounds", "ap_per_round", "hand_size",
              "rival_ap_per_round", "support_k", "support_clamp", "direct_support_mult", "penalty_mult",
              "allocation_quarters", "scripted_quarter"):
        assert k in cb
    assert set(cb["penalty_mult"]) == {"none", "low", "med", "high"}


def test_lint_rejects_bad_card_battle_config():
    from chipwar.card_data_lint import lint_card_battle_config
    good = engine_mod.load_json("config.json")["card_battle"]
    assert lint_card_battle_config(good) == []
    bad = copy.deepcopy(good)
    bad["support_clamp"] = [90, 10]
    bad["meeting_quarter"] = 5
    del bad["penalty_mult"]["high"]
    errs = lint_card_battle_config(bad)
    assert len(errs) == 3


# ------------------------------------------------------------------ committee (§4)
def test_committee_selection_order_size_and_rivals():
    g = quiet(3)
    advance_to(g, 2001, 4)
    members = nego.select_committee(g)
    assert len(members) == g.cfg["card_battle"]["committee_size"]["normal"]
    keys = []
    by = {c["name"]: c for c in g.clients}
    for m in members:
        cl = by[m["client"]]
        assert cl["from"] <= g.year <= cl.get("to", 9999)
        keys.append(cl["vol_max"] * (0.5 + g.relation(cl["name"]) / 100))
        node = m["node"]
        if cl["tier"] == "leading":
            assert node == g.player.best_node
        cov = [r for r in comp.covering(g, node) if comp.rival_weight(g, r, node) > 0]
        if cov:
            best = max(comp.rival_weight(g, r, node) for r in cov)
            assert comp.rival_weight(g, comp.get_rival(g, m["rival_id"]), node) == best
        else:
            assert m["rival_id"] is None
    assert keys == sorted(keys, reverse=True)


def test_committee_skips_banned_and_trait_banned_clients():
    g = quiet(3)
    advance_to(g, 2001, 4)
    first = nego.select_committee(g)[0]["client"]
    g.player.banned_until[first] = g.t + 5
    assert first not in [m["client"] for m in nego.select_committee(g)]
    g.player.banned_until.pop(first)
    g.player.traits.append({"type": "client_ban", "clients": [first]})
    assert first not in [m["client"] for m in nego.select_committee(g)]


def test_monopoly_members_get_full_allocation_without_meeting():
    g = quiet(0)
    advance_to(g, 1987, 3)                     # 1987: no rival has entered yet
    g.step_quarter()                           # -> 1987 Q4 meeting quarter
    assert g.pending_meeting is None           # nobody to negotiate with: finished immediately
    assert g.meeting_log and g.allocations
    for a in g.allocations.values():
        assert a["share"] == 1.0 and a["rival_id"] is None and a["price_mult"] == 1.0
    g.step_quarter()                           # not blocked


# ------------------------------------------------------------------ base scores (§5)
def test_base_scores_clamped_and_formulas():
    g = meeting_game()
    m = nego.current_member(g)
    for s in (m["player_score"], m["rival_score"]):
        assert all(0.0 <= v <= 10.0 for v in s.values())
    assert m["player_score"]["tech"] + m["rival_score"]["tech"] == pytest.approx(10.0)
    assert m["player_score"]["trust"] == pytest.approx(min(10, g.relation(m["client"]) / 10), abs=1e-5)


def test_base_score_edges():
    g = quiet(0)
    advance_to(g, 2005, 1)
    cl = next(c for c in g.clients if c["name"] == "Qualcomm")
    rival = comp.get_rival(g, "samsung")
    node = g.player.best_node
    g.player.relations["Qualcomm"] = 100
    rival.price_aggr = 5.0                                   # 5 × 5 = 25 -> clamped
    g.player.fabs = [Fab("F", node, 10_000, 0.95, 1, 1)]     # huge free capacity, top yield
    ps, rs = nego.base_scores(g, cl, node, rival)
    assert rs["price"] == 10.0 and ps["capacity"] == 10.0 and ps["trust"] == 10.0
    assert ps["yield"] == pytest.approx(10.0)
    assert rs["trust"] == 3.0 and rs["ecosystem"] == 6.0      # samsung is an IDM
    g.player.fabs = [Fab("F", node, 1, 0.3, 1, 1)]            # yield below 0.5 -> 0
    g.player.relations["Qualcomm"] = 0
    rival.price_aggr = 0.0
    ps, rs = nego.base_scores(g, cl, node, rival)
    assert ps["yield"] == 0.0 and ps["trust"] == 0.0 and rs["price"] == 0.0
    umc = comp.get_rival(g, "umc")
    _, rs = nego.base_scores(g, cl, node, umc)
    assert rs["trust"] == 5.0 and rs["ecosystem"] == 5.0
    g.player.researched += ["flip_chip", "cowos_pkg", "info_pkg", "soic_pkg"]
    ps, _ = nego.base_scores(g, cl, node, umc)
    assert ps["ecosystem"] == 8.0


def test_support_formula_and_clamp():
    g = meeting_game()
    m = nego.current_member(g)
    cb = g.cfg["card_battle"]
    p = nego.weighted(m, m["player_score"], m["mods_player"])
    r = nego.weighted(m, m["rival_score"], m["mods_rival"])
    lo, hi = cb["support_clamp"]
    assert m["support"] == pytest.approx(max(lo, min(hi, 50 + cb["support_k"] * (p - r))), abs=1e-5)
    m["direct_support"] = 1000
    assert nego.compute_support(g, m) == hi
    m["direct_support"] = -1000
    assert nego.compute_support(g, m) == lo


# ------------------------------------------------------------------ playability (§6)
def test_card_playable_five_blocking_conditions_with_bilingual_messages():
    g = meeting_game()
    m = nego.current_member(g)
    cases = [
        (synthetic_card("t_ap", ap=99), "談判點數不足", "Not enough negotiation points"),
        (synthetic_card("t_tech", requires={"tech": "2nm"}), "尚未研發所需技術", "Required technology"),
        (synthetic_card("t_cash", cost={"cash": 1e9}), "現金不足", "Insufficient cash"),
        (synthetic_card("t_rel", requires={"min_relationship": 101}), "關係不足", "Relationship with"),
        (synthetic_card("t_type", requires={"company_type": "idm"}), "公司類型不符", "Company type"),
    ]
    for card, zh, en in cases:
        with_card(g, card)
        ok, why = nego.card_playable(g, card, m)
        assert not ok and zh in why
        assert i18n.message(why, "en").startswith(en)
        with pytest.raises(ActionError):
            g.play_card(card["id"])
    ok, _ = nego.card_playable(g, with_card(g, synthetic_card("t_ok")), m)
    assert ok


def test_played_card_cannot_be_reused_and_not_in_hand_rejected():
    g = meeting_game()
    cid = with_card(g, synthetic_card("t_once"))["id"]
    g.play_card(cid)
    assert cid in g.pending_meeting["used"] and cid not in g.pending_meeting["hand"]
    with pytest.raises(ActionError):
        g.play_card(cid)
    ok, why = nego.card_playable(g, nego.cards(g)[cid], nego.current_member(g))
    assert not ok and "已使用" in why


# ------------------------------------------------------------------ effects and costs
def test_card_effects_costs_and_deferred_costs():
    g = meeting_game()
    m = nego.current_member(g)
    g.pending_meeting["ap"] = 10
    cash0 = g.player.cash
    s0 = m["support"]
    a = with_card(g, synthetic_card("t_a", effects=[{"criterion": "price", "value": 3},
                                                   {"criterion": "rival_tech", "value": 2},
                                                   {"criterion": "support", "value": 4}],
                                   cost={"cash": 7, "margin_pct": 2, "reserve_capacity_pct": 5,
                                         "penalty_risk": "med"}))
    b = with_card(g, synthetic_card("t_b", cost={"margin_pct": 3, "reserve_capacity_pct": 5,
                                                 "penalty_risk": "low"}))
    g.play_card(a["id"])
    assert g.player.cash == pytest.approx(cash0 - 7)
    assert m["mods_player"]["price"] == 3 and m["mods_rival"]["tech"] == -2 and m["direct_support"] == 4
    assert m["support"] > s0 or m["support"] == g.cfg["card_battle"]["support_clamp"][1]
    g.play_card(b["id"])
    assert m["margin_pct"] == 5 and m["reserve_pct"] == 10 and m["max_risk"] == "med"   # max level kept
    assert g.pending_meeting["ap"] == 10 - 2
    summary = g.auto_meeting()
    res = next(r for r in summary["results"] if r["client"] == m["client"])
    pm = g.cfg["card_battle"]["penalty_mult"]
    al = g.allocations[m["client"]]
    assert al["price_mult"] <= 0.95 + 1e-9 and al["reserve"] >= 0.10 - 1e-9
    assert al["penalty_mult"] >= pm["med"]
    assert res["share"] == al["share"] == pytest.approx(m["support"] / 100)


def test_rival_card_strengthens_rival():
    g = meeting_game()
    m = nego.current_member(g)
    card = {"effects": [{"criterion": "rival_price", "value": 4}]}
    before = m["mods_rival"]["price"]
    nego._apply_effects(g, m, card, "rival")
    assert m["mods_rival"]["price"] == before + 4


# ------------------------------------------------------------------ AI
def test_rival_ai_is_deterministic_greedy_with_id_tiebreak():
    g = meeting_game()
    m = nego.current_member(g)
    m2 = copy.deepcopy(m)
    played = nego.rival_play(g, m)
    assert played == nego.rival_play(g, m2) and m == m2           # same state -> same plays
    deck = [c for c in nego.cards(g).values() if c["side"] == "rival" and m["rival_id"] in c.get("rivals", [])]
    if played:
        first = nego.cards(g)[played[0]]
        ap = nego._by_difficulty(g, "rival_ap_per_round")
        best = max(nego.card_value(g, m, c) for c in deck if c["ap"] <= ap)
        assert nego.card_value(g, m, first) == best
        tied = sorted(c["id"] for c in deck if c["ap"] <= ap and nego.card_value(g, m, c) == best)
        assert first["id"] == tied[0]
        assert sum(nego.cards(g)[c]["ap"] for c in played) <= ap


def test_rival_tiebreak_by_id():
    g = meeting_game()
    m = nego.current_member(g)
    m["rival_used"] = []
    rid = m["rival_id"]
    for cid in ("zz_tie", "aa_tie"):
        nego.cards(g)[cid] = synthetic_card(cid, side="rival", rivals=[rid], ap=1,
                                            effects=[{"criterion": "rival_price", "value": 5}])
    for c in nego.cards(g).values():                      # make the two synthetic cards the best
        if c["side"] == "rival" and c["id"] not in ("zz_tie", "aa_tie"):
            c["rivals"] = []
    m["weights"] = {"price": 100, "tech": 0, "yield": 0, "capacity": 0, "trust": 0, "ecosystem": 0}
    played = nego.rival_play(g, m)
    assert played[:2] == ["aa_tie", "zz_tie"]


def test_auto_play_is_greedy_and_skips_expensive_cash_cards():
    g = meeting_game()
    g.player.cash = 100
    rich = with_card(g, synthetic_card("t_rich", ap=1, effects=[{"criterion": "price", "value": 5}],
                                       cost={"cash": 30}))          # 30 > 20% of 100
    played = nego.auto_play(g)
    assert rich["id"] not in played
    assert g.pending_meeting["ap"] >= 0
    m = nego.current_member(g)
    for cid in g.pending_meeting["hand"]:
        c = nego.cards(g)[cid]
        if cid != rich["id"]:
            assert not nego.card_playable(g, c, m)[0] or nego.card_value(g, m, c) <= 0


def test_auto_meeting_is_reproducible():
    a, b = meeting_game(), meeting_game()
    assert a.pending_meeting == b.pending_meeting
    assert a.auto_meeting() == b.auto_meeting()
    assert a.allocations == b.allocations and a.rng.getstate() == b.rng.getstate()


# ------------------------------------------------------------------ flow (§3)
def test_step_rejected_during_meeting_and_meeting_log():
    g = meeting_game()
    with pytest.raises(ActionError) as e:
        g.step_quarter()
    assert "會議" in str(e.value)
    assert i18n.message(str(e.value), "en") == "Finish the annual capacity-allocation meeting first."
    rounds = g.cfg["card_battle"]["rounds"]
    n = sum(1 for m in g.pending_meeting["members"] if not m["done"])
    calls = 0
    while g.pending_meeting:
        g.end_round()
        calls += 1
    assert calls == n * rounds
    assert g.meeting_log[-1]["results"]
    assert any("年度產能分配會議" in msg for msg in g.messages[-3:])
    g.step_quarter()


def test_meeting_log_keeps_last_8():
    g = meeting_game()
    g.meeting_log = [{"date": str(i)} for i in range(8)]
    g.auto_meeting()
    assert len(g.meeting_log) == 8 and g.meeting_log[0]["date"] == "1"


def test_event_has_priority_over_meeting_same_quarter():
    g = SemiconductorEngine(seed=3)
    advance_to(g, 2001, 3)
    while g.pending_event:
        sim._resolve_event(g)
    ev = {"id": "t_ev", "title": "T", "text": "t", "trigger": {"year": g.year, "quarter": 4},
          "choices": [{"label": "a", "effects": []}, {"label": "b", "effects": []}]}
    g.event_defs = [ev]
    g.fired_events = set()
    g.player.cash = 5000
    g.step_quarter()
    assert g.pending_event and g.pending_event["id"] == "t_ev"
    assert g.pending_meeting                              # built, but waits for the event
    with pytest.raises(ActionError, match="事件"):
        g.auto_meeting()
    with pytest.raises(ActionError):
        g.play_card(g.pending_meeting["hand"][0])
    with pytest.raises(ActionError):
        g.step_quarter()
    g.resolve_event(0)
    g.auto_meeting()
    g.step_quarter()


# ------------------------------------------------------------------ allocation -> offers (§7)
def _offers_with_allocation(alloc, seed=5, n=6):
    g = quiet(seed)
    advance_to(g, 2001, 1)
    g.pending_meeting = None
    pool_names = {c["name"] for node in g.player.unlocked_nodes for c in g._client_pool(node)}
    g.allocations = {name: dict(alloc, until_t=g.t + 10, rival_id="umc", label="simulated",
                                node=g.player.best_node) for name in pool_names}
    state = g.rng.getstate()
    out = []
    for _ in range(n):
        g._generate_offers()
        out += list(g.offers)
    g.rng.setstate(state)
    return g, out


def test_allocation_share_controls_offer_wins():
    _, none = _offers_with_allocation({"share": 0.0, "price_mult": 1.0, "reserve": 0.0, "penalty_mult": 1.0})
    _, allw = _offers_with_allocation({"share": 1.0, "price_mult": 1.0, "reserve": 0.0, "penalty_mult": 1.0})
    assert none == [] and len(allw) > 0


def test_allocation_price_mult_scales_prices():
    g1, a = _offers_with_allocation({"share": 1.0, "price_mult": 1.0, "reserve": 0.0, "penalty_mult": 1.0}, n=1)
    g2, b = _offers_with_allocation({"share": 1.0, "price_mult": 0.9, "reserve": 0.0, "penalty_mult": 1.0}, n=1)
    assert a and len(a) == len(b)
    for x, y in zip(a, b):
        assert y.price_per_wafer == pytest.approx(x.price_per_wafer * 0.9, abs=0.011)


def test_allocation_reserve_guarantees_an_offer():
    g, offers = _offers_with_allocation({"share": 0.0, "price_mult": 1.0, "reserve": 0.1, "penalty_mult": 1.0}, n=1)
    assert offers                                          # all rolls lost, reserve still yields orders
    for o in offers:
        cl = next(c for c in g.clients if c["name"] == o.client_name)
        tn = g.tech_tree[o.tech_node]
        assert o.wafers_per_quarter == pytest.approx(0.1 * tn.fab_capacity * 3 * tn.base_yield * cl["vol_max"], abs=0.06)


def test_expired_allocation_falls_back_to_legacy_roll():
    g = quiet(5)
    advance_to(g, 2001, 1)
    g.allocations = {}
    state = g.rng.getstate()
    g._generate_offers()
    legacy = list(g.offers)
    g.rng.setstate(state)
    g.allocations = {c["name"]: {"share": 0.0, "until_t": g.t, "price_mult": 0.5, "reserve": 0.5,
                                 "penalty_mult": 9.0, "rival_id": "umc", "label": "simulated",
                                 "node": g.player.best_node} for c in g.clients}
    g._generate_offers()
    assert g.offers == legacy


def test_allocation_penalty_mult_scales_shortfall_penalty():
    def run(mult):
        g = quiet(5)
        advance_to(g, 2001, 1)
        g.pending_meeting = None
        g.offers = []
        node = g.player.best_node
        from chipwar.models import Contract
        g.player.contracts = [Contract("Qualcomm", node, 10_000, 10.0, 4)]
        g.allocations = {"Qualcomm": {"share": 1.0, "until_t": g.t + 4, "price_mult": 1.0, "reserve": 0.0,
                                      "penalty_mult": mult, "rival_id": "umc", "label": "simulated",
                                      "node": node}}
        return g.step_quarter()["penalty"]
    assert run(1.5) == pytest.approx(run(1.0) * 1.5)


# ------------------------------------------------------------------ save / load
def test_save_v5_persists_meeting_state_and_old_saves_load():
    g = meeting_game()
    d = json.loads(json.dumps(to_dict(g)))
    assert d["version"] == VERSION >= 5
    assert d["pending_meeting"] == g.pending_meeting
    g2 = from_dict(d)
    assert g2.pending_meeting == g.pending_meeting and g2.allocations == g.allocations
    old = copy.deepcopy(d)
    old["version"] = 2
    for k in ("pending_meeting", "allocations", "meeting_log"):
        old.pop(k)
    g3 = from_dict(old)
    assert g3.pending_meeting is None and g3.allocations == {} and g3.meeting_log == []
    g3.step_quarter()


def test_mid_meeting_save_load_resumes_identically():
    def drive(g, quarters):
        for _ in range(quarters):
            sim.bot_turn(g)
            if g.pending_event:
                sim.bot_turn(g)
            g.step_quarter()

    a = meeting_game(seed=7, year=2003, events=True)      # real game: events reload on load
    # play partway: a card and one closed round, then a second member's first card
    nego.auto_play(a)
    a.end_round()
    snapshot = json.loads(json.dumps(to_dict(a)))
    mt = snapshot["pending_meeting"]
    assert mt["round"] == 2 and mt["used"] and mt["hand"] and mt["members"][mt["current"]]["plays"]
    b = from_dict(snapshot)
    for g in (a, b):
        g.auto_meeting()
        drive(g, 12)
    assert a.history == b.history and a.meeting_log == b.meeting_log and a.allocations == b.allocations
    assert to_dict(a) == to_dict(b)


# ------------------------------------------------------------------ disabled regression
GOLDEN = ROOT / "tests" / "golden_disabled_history.json"


def _disabled_fingerprints():
    orig = engine_mod.load_json

    def patched(name):
        d = orig(name)
        if name == "config.json":
            d["card_battle"]["enabled"] = False
            d["fx"]["enabled"] = False      # PR-010 postdates the golden run (also off by default since 2026-11-23)
        return d
    engine_mod.load_json = patched
    try:
        out = {}
        for company, seed in (("tsmc", 1), ("tsmc", 2), ("samsung", 3), ("smic", 4), ("umc", 5)):
            g = SemiconductorEngine(seed=seed, company=company)
            while len(g.history) < 20 and not g.game_over:
                sim.bot_turn(g)
                if g.pending_event:
                    continue
                g.step_quarter()
            assert g.pending_meeting is None and g.allocations == {} and g.meeting_log == []
            out[f"{company}/{seed}"] = hashlib.sha256(
                json.dumps(g.history, sort_keys=True).encode()).hexdigest()
        return out
    finally:
        engine_mod.load_json = orig


def test_disabled_card_battle_is_bit_identical_to_pre_t4():
    """Golden hashes of 20 quarters of history were produced by origin/main 75cd67c (pre-T4) with the
    same bot and seeds; with card_battle.enabled = false the engine must reproduce them exactly."""
    golden = json.loads(GOLDEN.read_text(encoding="utf-8"))["history_sha256"]
    assert _disabled_fingerprints() == golden


def test_web_bridge_exposes_and_completes_interactive_meeting():
    """P2 replaces the P1 web auto-play stopgap with a playable bilingual meeting API."""
    from chipwar import webapi as w
    r = json.loads(w.new_game(5, "zh"))
    met = False
    while r["state"]["date"] < "1993":
        st = r["state"]
        if st["game_over"]:
            break
        if st["pending_event"]:
            ch = [i for i, c in enumerate(st["pending_event"]["choices"]) if c["enabled"]][-1]
            r = json.loads(w.resolve(ch))
            continue
        if st.get("meeting_active"):
            met = True
            meeting = json.loads(w.meeting_state())
            assert meeting["ok"], meeting["error"]
            payload = meeting["result"]
            assert payload["client"] and payload["member_count"] >= 1
            assert set(payload["weights"]) == {"price", "tech", "yield", "capacity", "trust", "ecosystem"}
            assert payload["hand"]
            # Exercise a real player action when the dealt hand contains a playable card.
            playable = next((card for card in payload["hand"] if card["playable"]), None)
            if playable:
                played = json.loads(w.play_card(playable["id"]))
                assert played["ok"], played["error"]
                r = played
            closed = json.loads(w.end_round())
            assert closed["ok"], closed["error"]
            r = closed
            continue
        r = json.loads(w.next_quarter())
        assert r["ok"], r["error"]
    assert met and w.G.meeting_log
    assert not w.G.pending_meeting
    assert json.loads(w.auto_meeting())["ok"] is False
