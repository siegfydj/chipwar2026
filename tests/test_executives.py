"""T10 executives: formulas, stamina, loyalty and poaching, talent market, salary, unique positions,
domain managers, save/load, lint and the disabled regression (docs/design/EXECUTIVES_FACTIONS.md)."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import chipwar.engine as engine_mod  # noqa: E402
from chipwar import ActionError, SemiconductorEngine  # noqa: E402
from chipwar import executives as ex  # noqa: E402
from chipwar.save import from_dict, to_dict  # noqa: E402


@pytest.fixture
def exec_cfg(monkeypatch):
    """Turn the executive system on (optionally with overrides) for engines built in the test."""
    overrides = {}
    orig = engine_mod.load_json

    def patched(name):
        d = orig(name)
        if name == "config.json":
            d["executives"]["enabled"] = True
            for path, value in overrides.items():
                node = d["executives"]
                *head, last = path.split(".")
                for k in head:
                    node = node[k]
                node[last] = value
        return d
    monkeypatch.setattr(engine_mod, "load_json", patched)
    return overrides


def _game(company="tsmc", seed=1, start_team=False):
    """A fresh game; by default without the historical start team so formulas see only `_put` staff."""
    g = SemiconductorEngine(seed=seed, company=company)
    g.pending_event = None
    g.pending_meeting = None
    if g.execs is not None and not start_team:
        g.execs["staff"].clear()
    return g


def _put(g, eid, **state):
    """Place a roster executive on the player's staff, bypassing the market."""
    g.execs["staff"].pop(eid, None)
    g.execs["rivals"].pop(eid, None)
    ex._join(g, eid, announce=False)
    g.execs["staff"][eid].update(state)
    return g.execs["staff"][eid]


def _by(g, **attrs):
    return next(e for e, d in sorted(ex.definitions(g).items())
                if all(d[k] == v for k, v in attrs.items()))


# ------------------------------------------------------------------ disabled
def test_disabled_by_default_is_inert():
    g = SemiconductorEngine(seed=3, company="umc")
    assert g.execs is None and ex.snapshot(g) is None
    assert ex.rd_mult(g) == 1.0 and ex.payroll(g) == 0.0 and ex.yield_cap_bonus(g, "Fab 1") == 0.0
    assert ex.auto_manage(g) == []
    with pytest.raises(ActionError) as e:
        ex.hire(g, "exec_001")
    assert e.value.code == "exec_disabled"
    assert to_dict(g)["executives"] is None


def test_disabled_bot_runs_are_unchanged_by_the_hook():
    from tools.simulate import run
    base = run(4, False, "competent", "normal", "smic")
    assert run(4, False, "competent", "normal", "smic") == base


# ------------------------------------------------------------------ data
def test_roster_lints_clean_and_special_switch(exec_cfg):
    from chipwar.executives_lint import lint_executives
    assert lint_executives(ROOT / "chipwar" / "data") == []
    g = _game()
    n_special = sum(1 for d in ex.definitions(g).values() if d.get("special"))
    assert len(ex.definitions(g)) == 48 + n_special and n_special == 29
    exec_cfg["special_characters"] = False
    g2 = _game()
    assert len(ex.definitions(g2)) == 48
    assert not any(d.get("special") for d in ex.definitions(g2).values())


# ------------------------------------------------------------------ effects
def test_cto_research_formula_and_ceo_third(exec_cfg):
    g = _game()
    k = g.cfg["executives"]["effects"]["k_research"]
    cto = _by(g, research=92, archetype="cost_cutter")
    _put(g, cto)
    ex.assign(g, cto, "cto")
    assert ex.rd_mult(g) == pytest.approx(min(g.cfg["executives"]["effects"]["max_mult"], 1 + 42 * k))
    ex.assign(g, cto, "ceo")
    share = g.cfg["executives"]["effects"]["ceo_share"]
    assert ex.rd_mult(g) == pytest.approx(1 + 42 * k * share)


def test_research_progress_uses_the_multiplier(exec_cfg):
    g = _game()
    target = g.suggested_target()
    g.research(1.0, target)
    base = g.player.rd_progress[target]
    g2 = _game()
    eid = _by(g2, research=98)
    _put(g2, eid)
    ex.assign(g2, eid, "cto")
    g2.research(1.0, target)
    assert g2.player.rd_progress[target] == pytest.approx(base * ex.rd_mult(g2))


def test_fab_manager_only_affects_own_fab(exec_cfg):
    g = _game()
    from chipwar.models import Fab
    g.player.fabs.append(Fab("Fab 2", g.player.fabs[0].node, 10, 0.5, 1, 1))
    eid = _by(g, operations=100)
    _put(g, eid)
    ex.assign(g, eid, "fab_manager:Fab 1")
    assert ex.learning_mult(g, "Fab 1") > 1.0 and ex.learning_mult(g, "Fab 2") == 1.0
    assert ex.yield_cap_bonus(g, "Fab 1") > 0 and ex.yield_cap_bonus(g, "Fab 2") == 0.0


def test_cso_business_raises_trust_gain(exec_cfg):
    g = _game()
    eid = _by(g, business=91, archetype="deal_maker")
    _put(g, eid)
    ex.assign(g, eid, "cso")
    assert ex.trust_mult(g) > 1.0 and ex.relation_mult(g) > 1.0


def test_multiplier_is_clamped(exec_cfg):
    exec_cfg["effects.k_research"] = 1.0
    g = _game()
    eid = _by(g, research=98)
    _put(g, eid)
    ex.assign(g, eid, "cto")
    assert ex.rd_mult(g) == g.cfg["executives"]["effects"]["max_mult"]


# ------------------------------------------------------------------ positions
def test_positions_are_unique_and_one_per_person(exec_cfg):
    g = _game()
    a, b = sorted(ex.definitions(g))[:2]
    _put(g, a)
    _put(g, b)
    ex.assign(g, a, "cto")
    ex.assign(g, b, "cto")
    assert g.execs["staff"][a]["position"] is None and ex.holder(g, "cto") == b
    ex.assign(g, b, "coo")
    assert ex.holder(g, "cto") is None and ex.holder(g, "coo") == b
    with pytest.raises(ActionError) as e:
        ex.assign(g, a, "fab_manager:Fab 99")
    assert e.value.code == "exec_position"


def test_promotion_raises_loyalty_once_per_year(exec_cfg):
    g = _game()
    eid = sorted(ex.definitions(g))[0]
    s = _put(g, eid, loyalty=50.0)
    gain = g.cfg["executives"]["loyalty"]["promotion_gain"]
    ex.assign(g, eid, "cso")
    assert s["loyalty"] == 50 + gain
    ex.assign(g, eid, None)
    ex.assign(g, eid, "ceo")
    assert s["loyalty"] == 50 + gain          # no repeat in the same year


# ------------------------------------------------------------------ salary
def test_salary_is_charged_quarterly_in_payroll(exec_cfg):
    g = _game()
    eid = sorted(ex.definitions(g))[0]
    _put(g, eid)
    expected = ex.definitions(g)[eid]["salary"] * g.cfg["executives"]["salary_to_money"] / 4
    assert ex.payroll(g) == pytest.approx(expected)
    report = g.step_quarter()
    base = sum(s.salary for s in g.player.staff) + g.cfg["overhead"]
    assert report["payroll"] == pytest.approx(base + expected)


# ------------------------------------------------------------------ stamina
def test_stamina_drain_half_effect_and_leave(exec_cfg):
    g = _game()
    c = g.cfg["executives"]["stamina"]
    eid = _by(g, research=98)
    s = _put(g, eid, stamina=c["half_effect_below"] + 1.0)
    ex.assign(g, eid, "cto")
    full = ex.rd_mult(g) - 1
    s["stamina"] = c["half_effect_below"] - 1.0
    assert ex.rd_mult(g) - 1 == pytest.approx(full / 2)
    s["stamina"] = c["leave_below"] + 0.5
    ex.quarter_end(g, 1.0, 1.0)
    assert s["leave_q"] == c["leave_quarters"] and ex.rd_mult(g) == 1.0
    with pytest.raises(ActionError):
        ex.assign(g, eid, "coo")
    ex.quarter_end(g, 1.0, 1.0)
    assert s["leave_q"] == 0 and s["stamina"] >= c["recover_after_leave"]


def test_idle_recovers_stamina(exec_cfg):
    g = _game()
    eid = sorted(ex.definitions(g))[0]
    s = _put(g, eid, stamina=40.0)
    ex.quarter_end(g, 1.0, 1.0)
    assert s["stamina"] == 40 + g.cfg["executives"]["stamina"]["idle_recovery"]


# ------------------------------------------------------------------ loyalty and poaching
def test_loyalty_drivers(exec_cfg):
    g = _game()
    lc = g.cfg["executives"]["loyalty"]
    eid = sorted(ex.definitions(g))[0]
    s = _put(g, eid, loyalty=80.0, salary=0.1, idle_q=lc["frozen_after_quarters"])
    ex.quarter_end(g, -5.0, 0.0)
    assert s["loyalty"] == pytest.approx(80 - lc["underpaid_loss"] - lc["net_loss_loss"] - lc["frozen_loss"])


def test_poaching_only_below_threshold_and_accelerates_rival(exec_cfg):
    exec_cfg["rival_poaching.base_prob"] = 1e9
    g = _game("umc")
    thr = g.cfg["executives"]["loyalty"]["poach_threshold"]
    safe, risky = sorted(e for e in ex.definitions(g) if ex.definitions(g)[e]["home"] == "any")[:2]
    _put(g, safe, loyalty=float(thr))
    _put(g, risky, loyalty=0.0)
    assert ex.poach_risk(g, safe) == 0.0 and ex.poach_risk(g, risky) > 0
    lag_before = {r.id: r.lag_offset for r in g.rivals}
    ex._rival_poaching(g)
    assert safe in g.execs["staff"] and risky not in g.execs["staff"]
    rid = g.execs["rivals"][risky]
    gain = g.cfg["executives"]["rival_poaching"]["rival_lag_gain_years"]
    assert next(r for r in g.rivals if r.id == rid).lag_offset == pytest.approx(lag_before[rid] - gain)


def test_rival_acceleration_is_capped(exec_cfg):
    exec_cfg["rival_poaching.base_prob"] = 1e9
    g = _game("umc")
    cap = g.cfg["executives"]["rival_poaching"]["rival_lag_cap_years"]
    for r in g.rivals:
        r.poach_aggr = 1.0 if r.id == "tsmc" else 1e-9
    free = [e for e in sorted(ex.definitions(g)) if e not in g.execs["rivals"]][:10]
    for eid in free:
        _put(g, eid, loyalty=0.0)
    before = next(r for r in g.rivals if r.id == "tsmc").lag_offset
    ex._rival_poaching(g)
    after = next(r for r in g.rivals if r.id == "tsmc").lag_offset
    assert before - after == pytest.approx(cap)


def test_bonus_raises_loyalty_once_a_year(exec_cfg):
    g = _game()
    eid = sorted(ex.definitions(g))[0]
    s = _put(g, eid, loyalty=60.0)
    cash = g.player.cash
    ex.give_bonus(g, eid)
    assert s["loyalty"] == 60 + g.cfg["executives"]["loyalty"]["bonus_gain"]
    assert g.player.cash == pytest.approx(cash - ex.bonus_cost(g, eid))
    with pytest.raises(ActionError) as e:
        ex.give_bonus(g, eid)
    assert e.value.code == "exec_cooldown"


# ------------------------------------------------------------------ recruitment
def test_talent_market_is_annual_reproducible_and_capped(exec_cfg):
    g1, g2 = _game("smic", seed=5), _game("smic", seed=5)       # 2000 start: plenty of free executives
    assert g1.execs["market"] == g2.execs["market"] and g1.execs["market_year"] == 2000
    c = g1.cfg["executives"]["talent_market"]
    assert c["size_min"] <= len(g1.execs["market"]) <= c["size_max"]
    assert not set(g1.execs["market"]) & (set(g1.execs["staff"]) | set(g1.execs["rivals"]))
    first = list(g1.execs["market"])
    g1.execs["market"] = ["sentinel"]
    ex.quarter_start(g1)                    # same year: the market is not redrawn
    assert g1.execs["market"] == ["sentinel"]
    g1.year += 1
    ex.quarter_start(g1)
    assert g1.execs["market_year"] == 2001 and g1.execs["market"] != ["sentinel"]
    assert first


def test_hire_pays_signing_and_respects_headcount(exec_cfg):
    exec_cfg["headcount.base"] = 1
    exec_cfg["headcount.per_operational_fab"] = 0
    g = _game("smic")
    g.execs["staff"].clear()
    a, b = g.execs["market"][:2]
    cash = g.player.cash
    ex.hire(g, a)
    assert a in g.execs["staff"] and a not in g.execs["market"]
    assert g.player.cash == pytest.approx(cash - ex.hire_cost(g, a))
    with pytest.raises(ActionError) as e:
        ex.hire(g, b)
    assert e.value.code == "exec_headcount"
    with pytest.raises(ActionError) as e:
        ex.hire(g, "exec_999")
    assert e.value.code == "exec_not_in_market"


def test_player_poaching_success_cost_and_cooldown(exec_cfg):
    g = _game("umc")
    exec_cfg["player_poaching.min"] = 1.0
    exec_cfg["player_poaching.max"] = 1.0
    g = _game("umc")
    target = next(iter(g.execs["rivals"]), None) or _by(g, home="any")
    g.execs["rivals"][target] = g.rivals[0].id
    g.execs["staff"].pop(target, None)
    cost = ex.poach_cost(g, target)
    cash = g.player.cash
    r = ex.poach(g, target)
    assert r["success"] and target in g.execs["staff"] and g.player.cash == pytest.approx(cash - cost)


def test_player_poaching_failure_is_free_and_once_a_year(exec_cfg):
    exec_cfg["player_poaching.min"] = 0.0
    exec_cfg["player_poaching.max"] = 0.0
    g = _game("umc")
    target = _by(g, home="any")
    g.execs["rivals"][target] = g.rivals[0].id
    cash = g.player.cash
    r = ex.poach(g, target)
    assert not r["success"] and g.player.cash == cash and target in g.execs["rivals"]
    with pytest.raises(ActionError) as e:
        ex.poach(g, target)
    assert e.value.code == "exec_cooldown"


def test_retirement_after_window(exec_cfg):
    g = _game()
    eid = min(ex.definitions(g), key=lambda e: ex.definitions(g)[e]["available"][1])
    _put(g, eid)
    g.year = ex.definitions(g)[eid]["available"][1] + 1
    ex._retirements(g)
    assert eid not in g.execs["staff"]


# ------------------------------------------------------------------ domain managers
def test_domain_multiplier_formula_bounds_and_uniqueness(exec_cfg):
    g = _game()
    c = g.cfg["executives"]["domain_managers"]
    eid = _by(g, archetype="process_pioneer")
    d = ex.definitions(g)[eid]
    _put(g, eid)
    ex.assign_domain(g, eid, "litho")
    expected = 1 + c["k"] * (d["research"] - 50) / 100 + c["archetype_bonus"]
    assert ex.domain_mult(g, "litho") == pytest.approx(max(c["min"], min(c["max"], expected)))
    ex.assign_domain(g, eid, "process")                 # one domain per person
    assert ex.domain_holder(g, "litho") is None and ex.domain_holder(g, "process") == eid
    other = _by(g, archetype="yield_master")
    _put(g, other)
    ex.assign_domain(g, other, "process")               # one person per domain
    assert ex.domain_holder(g, "process") == other and g.execs["staff"][eid]["domain"] is None
    exec_cfg["domain_managers.k"] = 50.0
    g2 = _game()
    _put(g2, eid)
    ex.assign_domain(g2, eid, "litho")
    assert ex.domain_mult(g2, "litho") == c["max"]


def test_domain_manager_amplifies_but_never_grants_points(exec_cfg):
    g = _game()
    eid = _by(g, archetype="process_pioneer")
    _put(g, eid)
    ex.assign_domain(g, eid, "litho")
    ex.add_capability_points(g, {"litho": 0.0})
    assert g.execs["capability_bonus"].get("litho", 0.0) == 0.0
    m = ex.domain_mult(g, "litho")
    ex.add_capability_points(g, {"litho": 10.0})
    assert g.execs["capability_bonus"]["litho"] == pytest.approx(10 * (m - 1))


def test_domain_multiplier_resets_when_manager_leaves(exec_cfg):
    g = _game()
    eid = _by(g, archetype="process_pioneer")
    _put(g, eid)
    ex.assign_domain(g, eid, "litho")
    assert ex.domain_mult(g, "litho") > 1.0
    ex.fire(g, eid)
    assert ex.domain_mult(g, "litho") == 1.0


def test_cost_cutter_domain_cuts_tech_cost(exec_cfg):
    g = _game()
    tid = g.suggested_target()
    grant = g._capability_grant(tid)
    domain = next(d for d, v in grant.items() if v > 0)
    before = g.tech_cost(tid)
    eid = _by(g, archetype="cost_cutter")
    _put(g, eid)
    ex.assign_domain(g, eid, domain)
    assert g.tech_cost(tid) == pytest.approx(before * (1 - g.cfg["executives"]["domain_managers"]["cost_cutter_cost_cut"]))


# ------------------------------------------------------------------ save / bot / web
def test_save_roundtrip_and_old_save(exec_cfg):
    g = _game()
    eid = sorted(ex.definitions(g))[0]
    _put(g, eid, loyalty=42.0)
    ex.assign(g, eid, "coo")
    d = json.loads(json.dumps(to_dict(g)))
    assert d["version"] >= 7          # v8 (PR-010) keeps the T10 executives block
    g2 = from_dict(d)
    assert g2.execs == g.execs
    d.pop("executives")
    d["version"] = 6
    g3 = from_dict(d)
    assert g3.execs is not None and set(g3.execs) == set(g.execs)


def test_bot_manages_a_full_game_deterministically(exec_cfg):
    from tools.simulate import run
    a = run(2, False, "competent", "normal", "tsmc")
    assert run(2, False, "competent", "normal", "tsmc") == a


def test_snapshot_shape(exec_cfg):
    g = _game()
    ex.auto_manage(g)
    snap = ex.snapshot(g)
    assert snap["enabled"] and snap["headcount"] <= snap["headcount_cap"]
    assert {"staff", "market", "rivals", "domains", "multipliers", "positions"} <= set(snap)
    assert all(row["position"] in snap["positions"] + [None] for row in snap["staff"])


def test_corporate_spy_raises_poaching_chance(exec_cfg):
    g = _game("umc")
    target = _by(g, home="any", archetype="deal_maker")
    g.execs["rivals"][target] = g.rivals[0].id
    base = ex.poach_chance(g, target)
    _put(g, "exec_049")
    bonus = g.cfg["executives"]["abilities"]["corporate_spy"]["player_poach_bonus"]
    assert ex.poach_chance(g, target) == pytest.approx(min(g.cfg["executives"]["player_poaching"]["max"], base + bonus))
    exec_cfg["special_characters"] = False
    g2 = _game("umc")
    assert "exec_049" not in ex.definitions(g2)


# ------------------------------------------------------------------ R-021 review follow-ups
SPECIAL = ["exec_049", "exec_050", "exec_051", "exec_052", "exec_053", "exec_054"] + [f"exec_{i:03d}" for i in range(55, 79) if i != 66]


def test_special_characters_off_strips_them_from_a_saved_game(exec_cfg):
    """A v7 save made with special characters on must not bring them back when the switch is off:
    not in staff, talent market, rival rosters or poaching history, and the snapshot still works."""
    g = _game("umc")
    _put(g, "exec_050", position="cso")
    _put(g, "exec_051")
    g.execs["market"] = ["exec_052"] + [e for e in g.execs["market"] if e not in SPECIAL]
    g.execs["rivals"]["exec_053"] = g.rivals[0].id
    g.execs["poach_tried"]["exec_054"] = g.year
    d = json.loads(json.dumps(to_dict(g)))
    exec_cfg["special_characters"] = False
    g2 = from_dict(d)
    held = (set(g2.execs["staff"]) | set(g2.execs["market"]) | set(g2.execs["rivals"])
            | set(g2.execs["poach_tried"]))
    assert not held & set(SPECIAL)
    assert ex.holder(g2, "cso") is None
    snap = ex.snapshot(g2)
    assert not {row["id"] for row in snap["staff"] + snap["market"] + snap["rivals"]} & set(SPECIAL)
    assert not set(SPECIAL) & set(json.dumps(to_dict(g2)["executives"]).split('"'))
    g2.pending_event = None
    g2.pending_meeting = None
    g2.step_quarter()                       # keeps running without KeyError


def test_special_characters_off_never_enter_a_new_game(exec_cfg):
    exec_cfg["special_characters"] = False
    for company in ("tsmc", "smic", "intel_foundry"):
        g = _game(company)
        for _ in range(8):
            ex.auto_manage(g)
            g.pending_event = None
            g.pending_meeting = None
            g.step_quarter()
        held = set(g.execs["staff"]) | set(g.execs["market"]) | set(g.execs["rivals"])
        assert not held & set(SPECIAL)


def _legacy(d: dict, version: int) -> dict:
    """Strip the keys each save version added after `version` (see save.py VERSION history)."""
    d = json.loads(json.dumps(d))
    d["version"] = version
    d.pop("executives", None)                                   # v7
    if version <= 5:
        d["player"].pop("licensed", None)                       # v6
    if version <= 4:
        d["player"].pop("tech_capability_experience", None)     # v5
    if version <= 2:
        for k in ("pending_meeting", "allocations", "meeting_log"):
            d.pop(k, None)
    if version == 1:
        d.pop("company", None)
        for k in ("company_id", "researched", "traits"):
            d["player"].pop(k, None)
    for k in ("finance_negotiation", "fin_attempt_t", "fin_cooldown_until", "fin_kind_state",
              "end_state_streaks", "end_state_warning", "end_state_result"):
        if version <= 5:
            d.pop(k, None)
    return d


@pytest.mark.parametrize("version", [1, 2, 3, 4, 5, 6])
@pytest.mark.parametrize("enabled", [False, True])
def test_old_saves_v1_to_v6_load(version, enabled, exec_cfg):
    exec_cfg["enabled"] = enabled
    g = _game("tsmc")
    for _ in range(3):
        g.pending_event = None
        g.pending_meeting = None
        g.step_quarter()
    g2 = from_dict(_legacy(to_dict(g), version))
    assert (g2.execs is not None) == enabled
    assert (g2.year, g2.quarter) == (g.year, g.quarter)
    g2.pending_event = None
    g2.pending_meeting = None
    g2.step_quarter()
    assert to_dict(g2)["version"] >= 7


# ------------------------------------------------------------------ historical start teams (exec_055-064)
START_TEAMS = {"tsmc": {"exec_055": "ceo", "exec_056": "cto"},
               "umc": {"exec_057": "ceo", "exec_067": "coo", "exec_068": "cso"},
               "chartered": {"exec_069": "ceo"},
               "samsung": {"exec_058": "ceo", "exec_059": "coo", "exec_060": "cto"},
               "globalfoundries": {"exec_061": "ceo", "exec_073": None, "exec_074": "coo", "exec_075": None},
               "smic": {"exec_062": "ceo"},
               "intel_foundry": {"exec_063": "ceo", "exec_064": "cso", "exec_078": "coo"}, "startup": {}}


@pytest.mark.parametrize("company", sorted(START_TEAMS))
def test_start_team_holds_its_historical_posts(company, exec_cfg):
    g = _game(company, start_team=True)
    team = {e: s["position"] for e, s in g.execs["staff"].items()
            if ex.definitions(g)[e].get("historical")}
    assert team == START_TEAMS[company]
    assert all(s["loyalty"] == ex.definitions(g)[e]["loyalty"] for e, s in g.execs["staff"].items())


def test_start_team_hidden_without_special_characters(exec_cfg):
    exec_cfg["special_characters"] = False
    g = _game("tsmc", start_team=True)
    assert not any(ex.definitions(g)[e].get("special") for e in g.execs["staff"])


def test_founders_cannot_be_poached(exec_cfg):
    exec_cfg["rival_poaching.base_prob"] = 1e9
    g = _game("tsmc", start_team=True)
    g.execs["staff"]["exec_055"]["loyalty"] = 0.0
    assert ex.poach_risk(g, "exec_055") == 0.0
    ex._rival_poaching(g)
    assert "exec_055" in g.execs["staff"]
    g2 = _game("umc")                          # TSMC is a rival here and holds its founder
    assert g2.execs["rivals"].get("exec_055") == "tsmc"
    with pytest.raises(ActionError) as e:
        ex.poach(g2, "exec_055")
    assert e.value.code == "exec_no_poach"
    assert not next(r for r in ex.snapshot(g2)["rivals"] if r["id"] == "exec_055")["poach_available"]


def test_historical_entries_researched_and_end_year_caveat_retained(exec_cfg):
    g = _game()
    hist = {e: d["historical"] for e, d in ex.definitions(g).items() if d.get("historical")}
    assert len(hist) == 23
    assert all(h["verified"] for h in hist.values())
    assert hist["exec_067"]["years_at_company"] == [1980, 2002]
    assert hist["exec_068"]["years_at_company"] == [1982, 2006]
    assert hist["exec_071"]["years_at_company"] == [1998, 2004]
    assert hist["exec_071"]["end_year_verified"] is False
    assert hist["exec_071"]["last_documented_year"] == 2004
    assert "2009" in hist["exec_071"]["gameplay_window_note"]


def test_fictional_mode_puts_historical_people_on_the_open_market(exec_cfg):
    exec_cfg["people_mode"] = "fictional"
    g = _game("tsmc", start_team=True)
    assert not any(ex.definitions(g)[e].get("historical") for e in g.execs["staff"])
    hist = [d for d in ex.definitions(g).values() if d.get("historical")]
    assert hist and all(d["home"] == "any" and not d.get("start_position") for d in hist)
    assert not any(ex.definitions(g)[e].get("historical") for e in g.execs["rivals"])


def test_historical_mode_uses_corrected_dates(exec_cfg):
    g = _game("smic", start_team=True)
    defs = ex.definitions(g)
    assert defs["exec_077"]["available"][0] == 2017 and "exec_077" not in g.execs["staff"]
    assert defs["exec_076"]["available"] == [2009, 2011] and "exec_076" not in g.execs["staff"]
    assert "exec_066" not in defs                 # duplicate of Morris Chang removed


def test_executive_snapshot_available_for_portrait_ui_only_when_enabled(exec_cfg):
    from chipwar import webapi
    g = _game("umc", start_team=True)
    data = webapi.state(g)
    assert "executives" in data
    staff = data["executives"]["staff"]
    assert any(row["id"] == "exec_057" for row in staff)
    assert all("id" in row and "name" in row for row in staff)


def test_executive_portraits_not_exposed_when_system_disabled(monkeypatch):
    from chipwar import webapi
    original = engine_mod.load_json

    def patched(name):
        result = original(name)
        if name == "config.json":
            result["executives"]["enabled"] = False
        return result

    monkeypatch.setattr(engine_mod, "load_json", patched)
    g = SemiconductorEngine(seed=3, company="tsmc")
    assert "executives" not in webapi.state(g)
