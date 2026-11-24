"""R-030 step 3a: the nodes axis (process-node and tech years move with the offset; node-bound events follow)."""
import json
import statistics

import pytest

from chipwar import scenario, techtree as tt, webapi as w
from chipwar.engine import SemiconductorEngine, load_json
from chipwar.finance import ActionError
from chipwar.save import from_dict, to_dict

CFG = load_json("config.json")
BASE, END = CFG["start_year"], CFG["end_year"]
LIMIT = {"small": 2, "mid": 4, "big": 8}
GAP = CFG["history_offset"]["node_min_gap_quarters"]
NODES = {n["name"]: n["year"] for n in sorted(load_json("tech_nodes.json"), key=lambda d: d["year"])}
TECHS = load_json("tech_tree.json")
TECH_YEARS = {t["id"]: t["year"] for t in TECHS}
ANCHOR = tt.TechTree(TECHS, list(NODES), {n: 1.0 for n in NODES}).anchor
COMPANIES = load_json("companies.json")
EVENTS = load_json("events.json")
LINKS = scenario.load_event_links()


def _axis(seed, level, start_year=BASE):
    return scenario.make_node_axis(scenario.make_world(seed, level), NODES, TECH_YEARS, ANCHOR, start_year, BASE, END)


# --- the draw ---------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("level", ["small", "mid", "big"])
@pytest.mark.parametrize("company", [c["id"] for c in COMPANIES])
def test_nodes_stay_in_order_apart_inside_the_level_and_the_game(company, level):
    start = next(c["start_year"] for c in COMPANIES if c["id"] == company)
    t_start, t_end = (start - BASE) * 4, (END - BASE) * 4 + 3
    for seed in range(50):
        ax = _axis(seed, level, start)
        times = {}
        for name, year in NODES.items():
            s = ax["node"].get(name, 0)
            assert abs(s) <= LIMIT[level]
            if (year - BASE) * 4 <= t_start:
                assert s == 0, f"{name} exists when {company} starts and must not move"
            times[name] = (year - BASE) * 4 + s
            assert times[name] <= t_end
            if s:
                assert times[name] >= t_start
        ordered = list(times.values())
        assert all(b - a >= GAP for a, b in zip(ordered, ordered[1:])), f"nodes too close or reordered (seed {seed})"
        for tid, s in ax["tech"].items():
            assert abs(s) <= LIMIT[level] and tid not in NODES
            assert t_start <= (TECH_YEARS[tid] - BASE) * 4 + s <= t_end


def test_an_enabler_moves_with_the_node_it_is_anchored_to():
    for seed in range(30):
        ax = _axis(seed, "mid")
        for tid, year in TECH_YEARS.items():
            if tid in NODES or year <= BASE:                    # nodes have their own draw; start-year techs are history
                continue
            moved = ax["tech"].get(tid, 0)
            anchor = ax["node"].get(ANCHOR[tid], 0)
            lo, hi = max(-4, -(year - BASE) * 4), min(4, (END - BASE) * 4 + 3 - (year - BASE) * 4)
            assert moved == min(max(anchor, lo), hi)


def test_node_shifts_cover_both_directions_and_have_no_drift():
    for level, limit in LIMIT.items():
        shifts = [_axis(s, level)["node"].get("28nm", 0) for s in range(1000)]
        assert min(shifts) < 0 < max(shifts) and abs(statistics.mean(shifts)) < 0.2 * limit
        assert max(abs(x) for x in shifts) <= limit
        means = [statistics.mean(_axis(s, level)["node"].get(n, 0) for n in NODES) for s in range(300)]
        assert abs(statistics.mean(means)) < 0.15 * limit, "the ladder drifts one way"


def test_same_seed_same_nodes_other_seeds_differ_and_none_moves_nothing():
    assert _axis(7, "mid") == _axis(7, "mid")
    assert any(_axis(s, "mid") != _axis(7, "mid") for s in range(8, 14))
    assert scenario.make_node_axis(scenario.make_world(7, "none"), NODES, TECH_YEARS, ANCHOR, BASE, BASE, END) == {}


# --- the engine reads the moved years ---------------------------------------------------------------------------

def test_offset_none_keeps_the_original_whole_years():
    g = SemiconductorEngine(seed=3)
    assert "nodes" not in g.world.axes
    assert {n: d.year for n, d in g.tech_tree.items()} == NODES
    assert {tid: t["year"] for tid, t in g.techs.techs.items()} == TECH_YEARS
    assert all(type(d.year) is int for d in g.tech_tree.values())


def test_the_player_side_years_are_the_moved_ones():
    g = SemiconductorEngine(seed=3, offset="mid")
    node, tech = g.world.axes["nodes"]["node"], g.world.axes["nodes"]["tech"]
    assert node and tech
    for name, year in NODES.items():
        assert g.tech_tree[name].year == scenario.moved_year(year, node.get(name, 0))
        assert g.techs.techs[name]["year"] == g.tech_tree[name].year        # the tree's node entry agrees with the node
    for tid, year in TECH_YEARS.items():
        if tid not in NODES:
            assert g.techs.techs[tid]["year"] == scenario.moved_year(year, tech.get(tid, 0))


def test_research_cost_is_priced_on_the_historical_year():
    """Moving a node must not change what its research costs: the early penalty is steep (35%/yr), a half-year
    later node raised every R&D bill ~10% and sank most bot runs (HISTORY_MODE_FX 4.1a). The bill is still
    the original-history one, so the same ahead/behind-history rule applies as with offset none."""
    base, moved = SemiconductorEngine(seed=3), SemiconductorEngine(seed=3, offset="big")
    checked = 0
    for name in NODES:
        if not moved.world.axes["nodes"]["node"].get(name):
            continue
        assert moved.tech_tree[name].year != NODES[name]            # the node really moved
        assert moved.tech_cost(name) == base.tech_cost(name)
        checked += 1
    assert checked >= 5
    for tid, y in moved._tech_year0.items():                        # and so do the enablers
        assert moved.tech_cost(tid) == base.tech_cost(tid), tid


def test_a_moved_node_keeps_its_market_size_only_its_timing_moves():
    from chipwar import market as mkt
    base, moved = SemiconductorEngine(seed=3), SemiconductorEngine(seed=3, offset="big")
    now = lambda g: g.year + (g.quarter - 1) / 4
    checked = 0
    for name in NODES:
        if not moved.world.axes["nodes"]["node"].get(name):
            continue
        a = mkt.node_demand(base, name) / mkt.lifecycle(base, now(base) - NODES[name])
        b = mkt.node_demand(moved, name) / mkt.lifecycle(moved, now(moved) - moved.tech_tree[name].year)
        assert b == pytest.approx(a)                                   # same size once the lifecycle is divided out
        checked += 1
    assert checked >= 5


def test_the_tech_list_shows_whole_years():
    state = json.loads(w.new_game(seed=3, offset="big"))["state"]
    years = {t["id"]: t["year"] for t in state["techs"] if not t.get("hidden")}   # techs behind the fog have no year
    assert years and all(type(y) is int for y in years.values())
    g = SemiconductorEngine(seed=3, offset="big")
    assert any(not float(v["year"]).is_integer() for v in g.techs.techs.values())      # fractions exist inside


def test_the_tsmc_rival_runs_on_the_moved_node_years_also_after_a_load():
    g = SemiconductorEngine(seed=3, company="umc", offset="mid")
    rival = next(r for r in g.rivals if r.id == "tsmc")
    assert rival.timeline == {n: d.year for n, d in g.tech_tree.items()}
    g2 = from_dict(json.loads(json.dumps(to_dict(g))))
    assert next(r for r in g2.rivals if r.id == "tsmc").timeline == rival.timeline


# --- node-bound events follow their nodes ------------------------------------------------------------------------

def _schedule(seed, level, company, node_shift):
    cdef = next(c for c in COMPANIES if c["id"] == company)
    return scenario.schedule_events(scenario.make_world(seed, level), EVENTS, LINKS, company, cdef["start_year"],
                                    BASE, END, node_shift)


@pytest.mark.parametrize("level", ["small", "mid", "big"])
@pytest.mark.parametrize("company", [c["id"] for c in COMPANIES])
def test_node_bound_events_move_with_their_nodes_and_keep_every_rule(company, level):
    cdef = next(c for c in COMPANIES if c["id"] == company)
    t_start, t_end = (cdef["start_year"] - BASE) * 4, (END - BASE) * 4 + 3
    original = {e["id"]: (e["trigger"]["year"] - BASE) * 4 + e["trigger"]["quarter"] - 1
                for e in EVENTS if "year" in e["trigger"]}
    moved_any = False
    for seed in range(60):
        ax = _axis(seed, level, cdef["start_year"])
        placed, windows, fallbacks = _schedule(seed, level, company, ax["node"])
        assert fallbacks == 0
        assert len(set(placed.values())) == len(placed)
        assert all(t_start <= t <= t_end for t in placed.values())
        for a, b in LINKS["order"]:
            if a in placed and b in placed:
                assert placed[a] < placed[b], f"{a} -> {b} reversed (seed {seed})"
            if a in placed and b in windows:
                assert windows[b][0] > placed[a]
        want = {i: min(max(original[i] + scenario.bound_delta(b, ax["node"]), t_start), t_end)
                for i, b in LINKS["node_bound"].items() if i in placed and original[i] != t_start}
        if len(set(want.values())) == len(want) and not any(
                a in want and b in want and want[a] >= want[b] for a, b in LINKS["order"]):
            for i, t in want.items():
                assert placed[i] == t, f"{i} should follow its node (seed {seed})"
                moved_any |= t != original[i]
    assert moved_any or level == "small" or company in ("intel_foundry",)


def test_the_7nm_events_share_the_7nm_shift():
    for seed in range(40):
        ax = _axis(seed, "big")
        placed, _, _ = _schedule(seed, "big", "tsmc", ax["node"])
        s7 = ax["node"].get("7nm", 0)
        assert placed["7nm_race"] - (2017 - BASE) * 4 == s7
        assert placed["gf_drop_7nm"] - ((2018 - BASE) * 4 + 2) == s7


def test_bound_events_that_would_clash_are_kept_apart_and_in_order():
    # two pinned events asked for the same quarter: the later one (in the data) is deferred, nothing is lost
    placed, _, fb = _schedule(1, "big", "tsmc", {"7nm": 4, "5nm": -4, "0.25um": 0})
    assert fb == 0 and len(set(placed.values())) == len(placed)
    assert placed["7nm_race"] < placed["euv_mass_production"]


def test_a_node_bound_event_keeps_its_place_at_the_company_start_quarter():
    placed, _, _ = _schedule(2, "big", "smic", {"0.25um": 3})
    assert placed["umc_five_in_one"] == (2000 - BASE) * 4


# --- save and load ------------------------------------------------------------------------------------------------------

def test_a_saved_game_keeps_its_node_years_and_does_not_recompute_them():
    g = SemiconductorEngine(seed=4, offset="mid")
    d = json.loads(json.dumps(to_dict(g)))
    g2 = from_dict(d)
    assert {n: x.year for n, x in g2.tech_tree.items()} == {n: x.year for n, x in g.tech_tree.items()}
    assert {t: v["year"] for t, v in g2.techs.techs.items()} == {t: v["year"] for t, v in g.techs.techs.items()}
    d["world"]["axes"]["nodes"]["node"]["28nm"] = 2                       # the saved world is the truth
    g3 = from_dict(d)
    assert g3.tech_tree["28nm"].year == 2011.5 and g3.techs.techs["28nm"]["year"] == 2011.5


def test_a_world_without_a_nodes_axis_keeps_the_original_years():
    g = SemiconductorEngine(seed=4, offset="mid")
    d = json.loads(json.dumps(to_dict(g)))
    d["world"]["axes"].pop("nodes")
    g2 = from_dict(d)
    assert {n: x.year for n, x in g2.tech_tree.items()} == NODES
    assert {t: v["year"] for t, v in g2.techs.techs.items()} == TECH_YEARS


@pytest.mark.parametrize("bad", [
    [],
    {"node": [], "tech": {}},
    {"node": {"28nm": 1.5}, "tech": {}},
    {"node": {"28nm": True}, "tech": {}},
    {"node": {}, "tech": {"euv_litho": "4"}},
    {"node": {}, "tech": {}, "extra": {}},
])
def test_a_malformed_nodes_axis_is_rejected_on_load(bad):
    d = json.loads(json.dumps(to_dict(SemiconductorEngine(seed=4, offset="mid"))))
    d["world"]["axes"]["nodes"] = bad
    with pytest.raises(ActionError) as err:
        from_dict(d)
    assert err.value.code == "save_invalid"
