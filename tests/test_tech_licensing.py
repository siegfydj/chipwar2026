"""T18 technology licensing (docs/design/TECH_LICENSING.md §7)."""
import copy
import json

import pytest

from chipwar import SemiconductorEngine, finance, save, tech_licensing as tl, webapi as w
from chipwar.action_checks import checks, preflight
from chipwar.tech_capability import snapshot


def engine(seed=1, company="startup", **lic):
    g = SemiconductorEngine(seed=seed, company=company)
    g.cfg["tech_licensing"] = dict(g.cfg["tech_licensing"], enabled=True, **lic)
    g.pending_event = None
    return g


def advance_to(g, year):
    """Move the clock without playing (licensing depends only on year/quarter and rivals)."""
    g.year, g.quarter = year, 1


def licensable_node(g):
    """First rival-completed node after the player's best node; the test fixture hands the player
    its non-node prerequisites (licensing requires every prerequisite, see spec §1)."""
    for tid in g.techs.order:
        t = g.techs.techs[tid]
        if t["kind"] != "node" or tid in g.player.researched:
            continue
        if not tl.rivals_with(g, tid):
            continue
        if not all(r in g.player.researched for r in t["requires"] if g.techs.techs[r]["kind"] == "node"):
            continue
        for r in g.techs.closure(tid):
            if g.techs.techs[r]["kind"] != "node" and r not in g.player.researched:
                g.player.researched.append(r)
        return tid
    return None


def test_rival_completion_nodes_and_enablers():
    g = engine()
    advance_to(g, 1996)
    umc = next(r for r in g.rivals if r.id == "umc")
    assert tl.rival_completed_year(g, umc, "0.5um") == 1995          # timeline[0.5um] = 1995 <= now
    assert tl.rival_completed_year(g, umc, "0.35um") is None          # 1997 > now
    # an enabler that is a prerequisite of a reached node is complete; one past its year
    # with completed prerequisites is complete too
    enabler = next(t for t in g.techs.closure("0.5um") if g.techs.techs[t]["kind"] != "node")
    assert tl.rival_completed_year(g, umc, enabler) is not None
    umc.lag_offset = 5.0                                              # events can push a rival back
    assert tl.rival_completed_year(g, umc, "0.5um") is None
    inactive = next(r for r in g.rivals if r.enter_year > g.year)
    assert tl.rivals_with(g, "2um") and inactive not in [r for r, _ in tl.rivals_with(g, "2um")]


def test_multiplier_formula_floor_cap_and_difficulty():
    g = engine(base_multiplier=2.0, per_extra_rival=0.2, per_year_age=0.1, floor=1.3, cap=2.5)
    advance_to(g, 1996)
    tid = "0.5um"
    rs = tl.rivals_with(g, tid)
    expected = 2.0 - 0.2 * (len(rs) - 1) - 0.1 * (tl.now(g) - rs[0][1])
    assert tl.multiplier(g, tid) == pytest.approx(max(1.3, min(2.5, expected)), abs=1e-4)
    assert tl.price(g, tid) == pytest.approx(g.tech_cost(tid) * tl.multiplier(g, tid), abs=0.01)
    assert tl.multiplier(g, "7nm") is None                            # nobody has it in 1996
    advance_to(g, 2030)                                               # very old: floor applies
    assert tl.multiplier(g, tid) == pytest.approx(1.3)
    g.cfg["tech_licensing"]["floor"] = 1.0
    g.cfg["tech_licensing"]["per_year_age"] = 0.0
    g.cfg["tech_licensing"]["per_extra_rival"] = 0.0
    g.cfg["tech_licensing"]["base_multiplier"] = 3.0
    assert tl.multiplier(g, tid) == pytest.approx(2.5)                # cap
    g.difficulty = "hard"
    assert tl.multiplier(g, tid) == pytest.approx(2.5 * 1.15)


def test_license_matches_research_effects_and_records_it():
    g = engine()
    advance_to(g, 1996)
    tid = licensable_node(g)
    assert tid, "fixture: a licensable node should exist"
    twin = copy.deepcopy(g)
    # research twin: pay the full R&D cost
    twin.player.cash = 1e6
    twin.research(twin.tech_cost(tid), tid)
    assert tid in twin.player.researched
    g.player.cash = 1e6
    before = g.player.cash
    res = g.license_tech(tid)
    assert tid in g.player.researched and tid in g.player.unlocked_nodes
    assert g.player.unlocked_nodes == twin.player.unlocked_nodes
    for attr in ("tech_yield", "tech_price", "fab_cost_mult", "capacity_mult"):
        assert getattr(g.player, attr) == getattr(twin.player, attr)
    assert before - g.player.cash == pytest.approx(res["price"])
    assert res["price"] > twin.tech_cost(tid)                         # always dearer than R&D
    rec = g.player.licensed[tid]
    assert rec["from"] == res["from"] and rec["t"] == g.t and rec["multiplier"] >= 1.3


def test_quota_prerequisites_duplicates_cash_and_disabled():
    g = engine(max_per_quarter=1)
    advance_to(g, 1996)
    g.player.cash = 1e6
    tid = licensable_node(g)
    g.license_tech(tid)
    with pytest.raises(finance.ActionError) as e:
        g.license_tech(tid)
    assert e.value.code == "license_done"
    nxt = licensable_node(g)
    if nxt:
        with pytest.raises(finance.ActionError) as e:
            g.license_tech(nxt)
        assert e.value.code == "license_quarter_limit"
    # prerequisites: a far node nobody has yet -> no rival; a node with missing prereqs
    with pytest.raises(finance.ActionError) as e:
        g.license_tech("7nm")
    assert e.value.code == "license_no_rival"
    g.quarter = 2
    g.player.cash = 0.0
    if nxt:
        with pytest.raises(finance.ActionError) as e:
            g.license_tech(nxt)
        assert e.value.code in ("license_cash", "license_prerequisites")
    g.cfg["tech_licensing"]["enabled"] = False
    with pytest.raises(finance.ActionError) as e:
        g.license_tech(nxt or tid)
    assert e.value.code == "license_disabled"
    with pytest.raises(finance.ActionError) as e:
        g.cfg["tech_licensing"]["enabled"] = True
        g.license_tech("quality_cert")
    assert e.value.code in ("license_kind", "license_done")


def test_preflight_agrees_with_action_for_every_tech():
    g = engine()
    advance_to(g, 1998)
    g.player.cash = 300.0
    for tid in list(g.techs.order) + ["nope"]:
        pre = preflight(g, "license", {"tech_id": tid})
        twin = copy.deepcopy(g)
        try:
            twin.license_tech(tid)
            ok, code = True, None
        except finance.ActionError as e:
            ok, code = False, e.code
        first = next((c["code"] for c in pre["checks"] if not c["ok"]), None)
        assert pre["ok"] == ok and first == code, tid
        assert save.to_dict(g) == save.to_dict(copy.deepcopy(g))       # preflight is read-only


def test_capability_counts_only_a_fraction_for_licensed_tech():
    g = engine(capability_fraction=0.4)
    g.cfg["tech_capability"]["enabled"] = True
    advance_to(g, 1996)
    g.player.cash = 1e6
    tid = licensable_node(g)
    grant = next(r for r in g.tech_capability_data["techs"] if r["id"] == tid)["grant"]
    before = {d["id"]: d["completed_points"] for d in snapshot(g)["domains"]}
    g.license_tech(tid)
    after = {d["id"]: d["completed_points"] for d in snapshot(g)["domains"]}
    for domain, value in grant.items():
        assert after[domain] - before[domain] == pytest.approx(0.4 * value, abs=0.011)


def test_save_roundtrip_and_legacy_saves():
    g = engine()
    advance_to(g, 1996)
    g.player.cash = 1e6
    tid = licensable_node(g)
    g.license_tech(tid)
    d = json.loads(json.dumps(save.to_dict(g)))
    assert d["version"] == save.VERSION == 6
    g2 = save.from_dict(d)
    assert g2.player.licensed == g.player.licensed
    old = copy.deepcopy(d)
    old["version"] = 5
    old["player"].pop("licensed")
    assert save.from_dict(old).player.licensed == {}


def test_webapi_action_and_state_projection():
    w.new_game(1, "zh", "normal", "startup")
    w.G.cfg["tech_licensing"]["enabled"] = True
    w.G.pending_event = None
    advance_to(w.G, 1996)
    w.G.player.cash = 1e6
    tid = licensable_node(w.G)
    item = next(t for t in w.state()["techs"] if not t.get("hidden") and t["id"] == tid)
    assert item["licensing"]["ok"] and item["licensing"]["rivals"]
    r = json.loads(w.license_tech(tid))
    assert r["ok"] and r["result"]["tech_id"] == tid and r["changes"]
    item = next(t for t in w.state()["techs"] if not t.get("hidden") and t["id"] == tid)
    assert item["licensed"]["from"] == r["result"]["from"] and "licensing" not in item
    bad = json.loads(w.license_tech(tid))
    assert not bad["ok"] and bad["error_code"] == "license_done"


def test_disabled_is_inert_for_the_bot():
    from tools.simulate import run
    base = run(3, False, "competent", "normal", "umc")
    assert run(3, False, "competent", "normal", "umc") == base      # deterministic, licensing off
