"""R-030 step 3b: the rivals axis (rival timelines, entry and exit move with the offset; GF events follow GF)."""
import dataclasses
import statistics

import pytest

from chipwar import competitors as comp, scenario, techtree as tt
from chipwar.engine import SemiconductorEngine, load_json
from chipwar.finance import ActionError
from chipwar.save import from_dict, to_dict

CFG = load_json("config.json")
BASE, END = CFG["start_year"], CFG["end_year"]
LEVEL = CFG["history_offset"]
LIMIT = {"small": 2, "mid": 4, "big": 8}
EXTRA = LEVEL["rival_extra_quarters"]
STAY = LEVEL["rival_min_presence_quarters"]
GAP = LEVEL["node_min_gap_quarters"]
NODES = {n["name"]: n["year"] for n in sorted(load_json("tech_nodes.json"), key=lambda d: d["year"])}
TECHS = load_json("tech_tree.json")
TECH_YEARS = {t["id"]: t["year"] for t in TECHS}
ANCHOR = tt.TechTree(TECHS, list(NODES), {n: 1.0 for n in NODES}).anchor
COMPANIES = load_json("companies.json")
COMP = load_json("competitors.json")


def _world(seed, level, start=BASE):
    w = scenario.make_world(seed, level)
    w = dataclasses.replace(w, axes={"nodes": scenario.make_node_axis(w, NODES, TECH_YEARS, ANCHOR, start, BASE, END)})
    return scenario.with_rivals(w, COMP["rivals"], start, BASE, END)


def _applied(world, start=BASE):
    rivals = comp.load_rivals(COMP)
    rival0 = {r.id: {"enter_year": r.enter_year, "exit_year": r.exit_year, "timeline": dict(r.timeline)} for r in rivals}
    scenario.apply_rival_years(world, rivals, rival0, start, BASE, END)
    return rivals, rival0


# --- Rival.active ------------------------------------------------------------------------------------------------------

def test_active_with_whole_years_is_the_old_rule_for_every_quarter():
    for enter, exit_ in [(1990, 9999), (1989, 2009), (2005, 2005)]:
        r = comp.Rival(id="x", name="x", enter_year=enter, strength=1, timeline={}, exit_year=exit_)
        for year in range(1985, 2032):
            for q in range(1, 5):
                assert r.active(year + (q - 1) / 4) == (enter <= year <= exit_), (enter, exit_, year, q)


def test_active_follows_a_moved_entry_and_exit_by_the_quarter():
    r = comp.Rival(id="x", name="x", enter_year=1990.5, strength=1, timeline={}, exit_year=2009.25)
    assert not r.active(1990.25) and r.active(1990.5)               # enters in 1990 Q3
    assert r.active(2010.0) and not r.active(2010.25)               # 2009.25 + a year: the last quarter is 2010 Q1


# --- the draw ----------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("level", ["small", "mid", "big"])
@pytest.mark.parametrize("company", [c["id"] for c in COMPANIES])
def test_rivals_stay_inside_the_level_and_the_game(company, level):
    start = next(c["start_year"] for c in COMPANIES if c["id"] == company)
    T = LIMIT[level]
    for seed in range(30):
        w = _world(seed, level, start)
        ax = w.axes["rivals"]
        assert all(abs(v) <= EXTRA[level] for v in ax["offset"].values())
        assert all(abs(v) <= T for v in ax["enter"].values()) and all(abs(v) <= T for v in ax["exit"].values())
        rivals, rival0 = _applied(w, start)
        for r in rivals:
            o = rival0[r.id]
            if o["enter_year"] <= start:                             # already in the market: not moved
                assert r.enter_year == o["enter_year"] and r.id not in ax["enter"]
            else:
                assert abs(r.enter_year - o["enter_year"]) * 4 <= T and (r.enter_year - start) * 4 >= 1
            if o["exit_year"] != 9999:
                assert abs(r.exit_year - o["exit_year"]) * 4 <= T
                if r.id in ax["enter"] or r.id in ax["exit"]:           # moved: still the minimum presence (F3)
                    need = min(STAY, (o["exit_year"] + 1 - o["enter_year"]) * 4)
                    assert (r.exit_year + 1 - r.enter_year) * 4 >= need
            prev = None
            for name, year in o["timeline"].items():
                new = r.timeline[name]
                if year <= start:
                    assert new == year                               # reached before the company starts: history
                else:
                    assert abs(new - year) * 4 <= T                  # shared shift + its own, never past the level
                    assert (new - start) * 4 >= 1 and new <= END + 0.75
                if prev is not None:
                    assert new >= prev                               # a rival never reaches a node before its last one
                    if year > start:                                 # a node after the start keeps the gap (F4), except at the end
                        assert (new - prev) * 4 >= GAP or new == END + 0.75
                prev = new


def test_the_draw_covers_both_directions_and_has_no_drift():
    offs, enters = [], []
    for seed in range(400):
        ax = _world(seed, "mid")
        offs += [ax.axes["rivals"]["offset"].get(r["id"], 0) for r in COMP["rivals"]]
        enters += [ax.axes["rivals"]["enter"].get(r["id"], 0) for r in COMP["rivals"] if r["enter_year"] > BASE]
    for xs, bound in ((offs, EXTRA["mid"]), (enters, LIMIT["mid"])):
        assert min(xs) == -bound and max(xs) == bound
        assert abs(statistics.mean(xs)) < 0.15


def test_same_seed_same_rivals_other_seeds_differ_and_none_moves_nothing():
    a, b, c = _world(5, "mid"), _world(5, "mid"), _world(6, "mid")
    assert a.axes["rivals"] == b.axes["rivals"] != c.axes["rivals"]
    none = SemiconductorEngine(seed=5)
    assert "rivals" not in none.world.axes
    for r in none.rivals:
        if r.id == "tsmc":
            continue
        row = next(x for x in COMP["rivals"] if x["id"] == r.id)
        assert (r.enter_year, r.timeline) == (row["enter_year"], row["timeline"]) and type(r.enter_year) is int
        assert r.exit_year == row.get("exit_year", 9999)


def test_one_rival_does_not_change_when_another_one_is_added_or_removed():
    full = scenario.make_rival_axis(scenario.make_world(7, "mid"), COMP["rivals"], BASE, BASE, END)
    some = scenario.make_rival_axis(scenario.make_world(7, "mid"), COMP["rivals"][:3], BASE, BASE, END)
    for key in ("offset", "enter", "exit"):
        for rid, v in some[key].items():
            assert full[key][rid] == v


# --- the timelines -----------------------------------------------------------------------------------------------------

def test_a_rival_moves_with_the_nodes_it_shares_with_the_player():
    """Without its own shift, a rival reaches a node as long after (or before) the engine's node as before -- except
    where the game's first quarter or its own previous node stops it."""
    exact = stopped = 0
    for seed in range(60):
        w = _world(seed, "mid")
        rivals, rival0 = _applied(w)
        node = w.axes["nodes"]["node"]
        for r in rivals:
            if w.axes["rivals"]["offset"].get(r.id, 0):
                continue
            prev = None
            for name, year in rival0[r.id]["timeline"].items():
                new = r.timeline[name]
                if name in node and year > BASE:
                    if new - year == pytest.approx(node[name] / 4):
                        exact += 1
                    else:
                        assert (new == pytest.approx(BASE + 0.25) or new == prev + GAP / 4    # clamped, never anything else
                                or new == END + 0.75)
                        stopped += 1
                prev = new
    assert exact > 200 and stopped < exact / 5


@pytest.mark.parametrize("level", ["mid", "big"])
def test_two_moved_rival_nodes_never_land_in_the_same_quarter(level):
    """F4 (owner ruling 2026-11-25): like the player's nodes, a rival's moved nodes stay node_min_gap_quarters apart.
    Before the ruling about two thirds of the mid worlds had a rival reaching two nodes in one quarter."""
    pushed = 0
    for seed in range(200):
        rivals, rival0 = _applied(_world(seed, level))
        for r in rivals:
            years = list(r.timeline.values())
            for (a, b), b0 in zip(zip(years, years[1:]), list(rival0[r.id]["timeline"].values())[1:]):
                if b != b0 and b != END + 0.75:
                    assert (b - a) * 4 >= GAP
                    pushed += (b - a) * 4 == GAP
    assert pushed > 0                                                # the rule really binds in these worlds


def test_the_tsmc_rival_runs_on_the_engines_node_years_and_does_not_move_on_its_own():
    g = SemiconductorEngine(seed=2, company="umc", offset="big")
    ts = next(r for r in g.rivals if r.id == "tsmc")
    assert ts.timeline == {n: d.year for n, d in g.tech_tree.items()} and ts.enter_year == BASE
    assert "tsmc" not in g.world.axes["rivals"]["offset"]


# --- the engine --------------------------------------------------------------------------------------------------------

def _seen(g, hide=None):
    """Play the rivals' updates over every quarter of the game: {rival id: (first, last) quarter it has a node}.
    ``hide`` is a test double for a broken update: it may change the rivals after each real update."""
    first, last = {}, {}
    for year in range(BASE, END + 1):
        for q in range(1, 5):
            g.year, g.quarter = year, q
            comp.update(g)
            if hide:
                hide(g)
            for r in g.rivals:
                if r.node is not None:
                    first.setdefault(r.id, g.now)
                    last[r.id] = g.now
    return first, last


def _expected(g):
    """{rival id: (first, last) quarter} worked out from the rival's own moved entry, exit and timeline: the first quarter
    in the market that has a node of the game reached, and the last quarter in the market. Rivals never seen are absent."""
    quarters = [y + (q - 1) / 4 for y in range(BASE, END + 1) for q in range(1, 5)]
    out = {}
    for r in g.rivals:
        inside = [t for t in quarters if r.enter_year <= t < r.exit_year + 1]
        with_node = [t for t in inside if any(r.timeline.get(n, 9999) <= t for n in g.node_order)]
        if with_node:
            out[r.id] = (with_node[0], inside[-1])
    return out


def _mismatches(g, seen):
    first, last = seen
    want = _expected(g)
    got = {rid: (first[rid], last[rid]) for rid in first}
    return {rid: (want.get(rid), got.get(rid)) for rid in set(want) | set(got) if want.get(rid) != got.get(rid)}


@pytest.mark.parametrize("seed", [1, 2, 3, 4])
def test_a_rival_is_in_the_market_exactly_between_its_moved_entry_and_exit(seed):
    """Every rival that should show up does, in its first quarter in the market with a node, and is gone after its last
    quarter (F5: no rival may be silently missing or arbitrarily late)."""
    g = SemiconductorEngine(seed=seed, offset="big")
    moved = [r.id for r in g.rivals if r.id in g.world.axes["rivals"]["enter"]]
    assert moved and set(moved) <= set(_expected(g))                # the seed really moves someone who enters in-game
    assert _mismatches(g, _seen(g)) == {}


def test_a_moved_entry_switches_the_rival_on_in_exactly_that_quarter():
    """Rival.active on its own, at each moved rival's entry boundary (the node it brings is checked above)."""
    checked = 0
    for seed in range(20):
        g = SemiconductorEngine(seed=seed, offset="big")
        for r in g.rivals:
            if r.id in g.world.axes["rivals"]["enter"]:
                assert not r.active(r.enter_year - 0.25) and r.active(r.enter_year)
                checked += 1
            if r.id in g.world.axes["rivals"]["exit"]:
                assert r.active(r.exit_year + 0.75) and not r.active(r.exit_year + 1)
                checked += 1
    assert checked >= 20


@pytest.mark.parametrize("broken", ["never enters", "a quarter late", "stays after exit"])
def test_the_entry_check_catches_a_broken_update(broken):
    """The check above is not vacuous: an update that drops a rival, delays it or keeps it too long fails it."""
    g = SemiconductorEngine(seed=1, offset="big")
    rid = next(r.id for r in g.rivals if r.id in g.world.axes["rivals"]["enter"])
    target = next(r for r in g.rivals if r.id == rid)
    want_first = _expected(g)[rid][0]
    if broken == "stays after exit":
        target = next(r for r in g.rivals if r.exit_year < END)
        last_in = _expected(g)[target.id][1]

    def hide(eng):
        if broken == "never enters":
            target.node = None
        elif broken == "a quarter late" and eng.now == want_first:
            target.node = None
        elif broken == "stays after exit" and eng.now > last_in:
            target.node = eng.node_order[0]

    assert target.id in _mismatches(g, _seen(g, hide))


def test_a_rival_too_late_to_move_freely_still_keeps_its_minimum_presence():
    """F3: a rival that enters and leaves in the last year of the game. Entry and exit are bounded together, so the
    worst draws (entry late, exit early) still leave it STAY quarters in the market."""
    row = {"id": "late", "enter_year": END, "exit_year": END, "timeline": {}}
    for seed in range(300):
        w = scenario.make_world(seed, "big")
        ax = scenario.make_rival_axis(w, [row], BASE, BASE, END)
        e = ax["enter"].get("late", 0)
        x = ax["exit"].get("late", 0)
        assert abs(e) <= LIMIT["big"] and abs(x) <= LIMIT["big"]
        assert (END + 1) * 4 + x - (END * 4 + e) >= STAY            # quarters in the market
        assert END * 4 + e <= END * 4 + 3                           # still enters inside the game


def test_a_rival_shorter_than_the_minimum_presence_keeps_its_historical_presence():
    row = {"id": "brief", "enter_year": 2020.5, "exit_year": 2020, "timeline": {}}   # in the market two quarters
    for seed in range(200):
        ax = scenario.make_rival_axis(scenario.make_world(seed, "big"), [row], BASE, BASE, END)
        stay = (2021 * 4 + ax["exit"].get("brief", 0)) - (2020.5 * 4 + ax["enter"].get("brief", 0))
        assert stay >= 2


def test_a_saved_game_keeps_its_rivals_and_does_not_recompute_them():
    g = SemiconductorEngine(seed=11, offset="mid")
    before = {r.id: (r.enter_year, r.exit_year, dict(r.timeline)) for r in g.rivals}
    h = from_dict(to_dict(g))
    assert h.world.axes["rivals"] == g.world.axes["rivals"]
    assert {r.id: (r.enter_year, r.exit_year, dict(r.timeline)) for r in h.rivals} == before


def test_a_world_without_a_rivals_axis_has_only_the_shared_node_shift():
    """No individual offset, entry or exit; the rivals still follow the nodes they share with the player."""
    g = SemiconductorEngine(seed=11, offset="mid")
    axes = {k: v for k, v in g.world.axes.items() if k != "rivals"}
    g.set_world(dataclasses.replace(g.world, axes=axes))
    node = axes["nodes"]["node"]
    shifted = 0
    for r in g.rivals:
        if r.id == "tsmc":
            continue
        row = next(x for x in COMP["rivals"] if x["id"] == r.id)
        assert r.enter_year == row["enter_year"] and r.exit_year == row.get("exit_year", 9999)
        for name, year in row["timeline"].items():
            if year <= BASE or not node.get(name):
                continue
            assert abs(r.timeline[name] - year) * 4 <= abs(node[name])          # at most the shared shift (or a clamp)
            shifted += r.timeline[name] != year
    assert shifted > 0


@pytest.mark.parametrize("bad", [
    [], {"offset": []}, {"offset": {"umc": 1.5}}, {"enter": {"umc": True}}, {"exit": {3: 1}}, {"extra": {}},
])
def test_a_malformed_rivals_axis_is_rejected_on_load(bad):
    d = to_dict(SemiconductorEngine(seed=3, offset="mid"))
    d = {**d, "world": {**d["world"], "axes": {**d["world"]["axes"], "rivals": bad}}}
    with pytest.raises(ActionError):
        from_dict(d)


# --- the GF events -----------------------------------------------------------------------------------------------------

def test_the_gf_7nm_events_are_bound_to_gf_and_the_7nm_node():
    links = scenario.load_event_links()["node_bound"]
    for eid in ("gf_drop_7nm", "gf_7nm_decision"):
        assert links[eid]["rival"] == "globalfoundries" and links[eid]["nodes"] == ["7nm"]


def test_a_bound_event_adds_its_rivals_own_shift_to_the_node_shift():
    b = {"nodes": ["7nm"], "kind": "numeric", "rival": "globalfoundries"}
    assert scenario.bound_delta(b, {"7nm": 3}, {"globalfoundries": -2}) == 1
    assert scenario.bound_delta(b, {"7nm": 3}) == 3                 # no rivals axis: the node shift alone
    assert scenario.bound_delta({"nodes": ["7nm"], "kind": "narrative"}, {"7nm": 3}, {"globalfoundries": -2}) == 3


@pytest.mark.parametrize("level", ["small", "mid", "big"])
def test_the_gf_events_follow_the_7nm_shift_and_gf_shift_and_stay_inside_the_level(level):
    T, exact, n = LIMIT[level], 0, 0
    events = {e["id"]: e["trigger"] for e in load_json("events.json") if e["id"] in ("gf_drop_7nm", "gf_7nm_decision")}
    for seed in range(60):
        for company in ("tsmc", "globalfoundries"):
            g = SemiconductorEngine(seed=seed, company=company, offset=level)
            fixed = g.world.axes["events"]["fixed"]
            eid = "gf_7nm_decision" if company == "globalfoundries" else "gf_drop_7nm"
            if eid not in fixed:
                continue
            t0 = (events[eid]["year"] - BASE) * 4 + events[eid]["quarter"] - 1
            t1 = (fixed[eid][0] - BASE) * 4 + fixed[eid][1] - 1
            assert abs(t1 - t0) <= T
            want = max(-T, min(T, g.world.axes["nodes"]["node"].get("7nm", 0)
                               + g.world.axes["rivals"]["offset"].get("globalfoundries", 0)))
            exact += t1 - t0 == want
            n += 1
    assert n >= 100 and exact / n > 0.7           # the rest were pushed by a clash or by the order with 7nm_race


def _saved(rivals, d=None):
    d = d or to_dict(SemiconductorEngine(seed=3, offset="mid"))
    return {**d, "world": {**d["world"], "axes": {**d["world"]["axes"], "rivals": rivals}}}


@pytest.mark.parametrize("bad", [
    {"enter": {"umc": 10 ** 500}},          # used to escape as an OverflowError
    {"exit": {"chartered": -10 ** 6}},      # used to load with a rival that is never there
    {"offset": {"umc": 201}},               # beyond any game span
    {"offset": {"no_such_rival": 1}},       # unknown id
    {"frozen": False},
    {"enter": {"umc": 200}},                # within the absolute cap, far beyond the save's level (mid: 4)
    {"offset": {"umc": 5}},                 # beyond the level
    {"exit": {"umc": 1}},                   # umc never leaves: the draw never moves its exit
])
def test_an_out_of_range_or_unknown_rivals_axis_is_rejected_on_load(bad):
    good = to_dict(SemiconductorEngine(seed=3, offset="mid"))["world"]["axes"]["rivals"]
    with pytest.raises(ActionError):
        from_dict(_saved({**good, **bad}))


def test_an_entry_shift_for_a_rival_already_in_the_market_is_rejected_on_load():
    d = to_dict(SemiconductorEngine(seed=3, company="samsung", offset="mid"))      # starts 2005: umc is already there
    rivals = d["world"]["axes"]["rivals"]
    with pytest.raises(ActionError):
        from_dict(_saved({**rivals, "enter": {**rivals["enter"], "umc": 1}}, d))


def test_a_rival_that_would_leave_before_it_enters_is_rejected():
    row = {"id": "brief", "enter_year": 2020, "exit_year": 2020, "timeline": {}}
    scenario.check_rival_axis_against({"enter": {"brief": 2}, "exit": {"brief": -1}}, [row], BASE, BASE, END)
    with pytest.raises(ValueError):
        scenario.check_rival_axis_against({"enter": {"brief": 3}, "exit": {"brief": -1}}, [row], BASE, BASE, END)


@pytest.mark.parametrize("company,key,rival,shift", [
    ("tsmc", "enter", "chartered", -8),  # would arrive in the opening quarter, rather than after it
    ("globalfoundries", "exit", "chartered", -4),  # would leave in the opening quarter
])
def test_rival_moved_outside_window_is_rejected_on_load(company, key, rival, shift):
    d = to_dict(SemiconductorEngine(seed=3, company=company, offset="big"))
    rivals = d["world"]["axes"]["rivals"]
    bad = {**rivals, key: {**rivals[key], rival: shift}}
    with pytest.raises(ActionError) as exc:
        from_dict(_saved(bad, d))
    assert exc.value.code == "save_invalid"
    assert "outside the game window" in exc.value.params["reason"]


@pytest.mark.parametrize("axis,row,start", [
    ({"enter": {"r": 4}}, {"id": "r", "enter_year": END}, BASE),
    ({"exit": {"r": 1}}, {"id": "r", "enter_year": BASE, "exit_year": END}, BASE),
])
def test_rival_moved_past_final_quarter_is_rejected(axis, row, start):
    with pytest.raises(ValueError, match="outside the game window"):
        scenario.check_rival_axis_against(axis, [row], start, BASE, END)


def test_rival_window_boundary_quarters_are_accepted():
    row = {"id": "r", "enter_year": BASE + 2, "exit_year": END}
    scenario.check_rival_axis_against({"enter": {"r": -7}}, [row], BASE, BASE, END)
    scenario.check_rival_axis_against({"exit": {"r": 0}}, [row], BASE, BASE, END)
    late = {"id": "late", "enter_year": END}
    scenario.check_rival_axis_against({"enter": {"late": 3}}, [late], BASE, BASE, END)


@pytest.mark.parametrize("level", ["small", "mid", "big"])
def test_every_drawn_rivals_axis_passes_the_load_checks(level):
    """The checks only reject what the draw can never produce: every company, level and seed loads."""
    for c in COMPANIES:
        for seed in range(40):
            g = SemiconductorEngine(seed=seed, company=c["id"], offset=level)
            h = from_dict(to_dict(g))
            assert h.world.axes["rivals"] == g.world.axes["rivals"]


def test_a_save_made_before_the_rivals_axis_keeps_its_rivals_unmoved():
    d = to_dict(SemiconductorEngine(seed=3, offset="mid"))
    axes = {k: v for k, v in d["world"]["axes"].items() if k != "rivals"}       # what the node-axis build wrote
    old = from_dict({**d, "world": {**d["world"], "axes": axes}})
    plain = SemiconductorEngine(seed=3, offset="none")
    assert old.world.axes["rivals"] == {"frozen": True}
    for r, p in zip(old.rivals, plain.rivals):
        if r.id == "tsmc":
            continue                                                            # follows the engine's node years
        assert (r.enter_year, r.exit_year, r.timeline) == (p.enter_year, p.exit_year, p.timeline)
    again = from_dict(to_dict(old))                                             # and it stays that way
    assert again.world.axes["rivals"] == {"frozen": True}
    assert [(r.id, r.enter_year, r.exit_year, r.timeline) for r in again.rivals] == \
           [(r.id, r.enter_year, r.exit_year, r.timeline) for r in old.rivals]
