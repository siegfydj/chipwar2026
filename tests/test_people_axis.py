"""R-030 step 4: the people axis (executives' tenures and abilities follow the offset)."""
import json
import re

import pytest

import chipwar.engine as engine_mod
from chipwar import executives as ex, scenario
from chipwar.engine import SemiconductorEngine, load_json
from chipwar.finance import ActionError
from chipwar.save import from_dict, to_dict

CFG = load_json("config.json")
END = CFG["end_year"]
LEVEL = CFG["history_offset"]
LIMIT = {"small": 2, "mid": 4, "big": 8}
START = {c["id"]: c["start_year"] for c in load_json("companies.json")}
ROWS = {r["id"]: r for r in load_json("executives.json")["executives"]}
YEAR = re.compile(r"(?<![0-9])(19[5-9][0-9]|20[0-3][0-9])(?![0-9])")


@pytest.fixture
def execs_on(monkeypatch):
    orig = engine_mod.load_json

    def patched(name):
        d = orig(name)
        if name == "config.json":
            d["executives"]["enabled"] = True
        return d
    monkeypatch.setattr(engine_mod, "load_json", patched)


def _defs(g):
    g._exec_defs = None
    return ex.definitions(g)


def test_offset_none_has_no_people_axis_and_the_roster_as_shipped(execs_on):
    g = SemiconductorEngine(seed=2)
    assert "people" not in g.world.axes
    assert all(d == ROWS[i] for i, d in _defs(g).items())


@pytest.mark.parametrize("level", ["small", "mid", "big"])
@pytest.mark.parametrize("company", sorted(START))
def test_tenures_and_abilities_stay_inside_the_level(company, level, execs_on):
    T, V, start = LIMIT[level], LEVEL[level]["value_pct"], START[company]
    for seed in range(8):
        defs = _defs(SemiconductorEngine(seed=seed, company=company, offset=level))
        for pid, d in defs.items():
            r = ROWS[pid]
            a0, a1 = r["available"]
            n0, n1 = d["available"]
            assert n0 <= n1
            if a0 <= start:
                assert n0 == a0                                          # already on the scene at the start
            else:
                assert start < n0 <= END and abs(n0 - a0) <= (T + 3) // 4
            if a1 <= start or a1 >= END:
                assert n1 == a1
            else:
                assert abs(n1 - a1) <= (T + 3) // 4 or n1 == n0
            for a in scenario.PEOPLE_ABILITIES:
                assert 0 <= d[a] <= 100 and abs(d[a] - r[a]) <= r[a] * V + 0.5, (pid, a)
            assert d["loyalty"] == r["loyalty"] and d["salary"] == r["salary"]


@pytest.mark.parametrize("company", sorted(START))
def test_the_opening_roster_never_changes(company, execs_on):
    base = SemiconductorEngine(seed=1, company=company)
    for level in ("small", "mid", "big"):
        for seed in range(6):
            g = SemiconductorEngine(seed=seed, company=company, offset=level)
            assert sorted(g.execs["staff"]) == sorted(base.execs["staff"])
            start = START[company]
            on_stage = lambda defs: {i for i, d in defs.items() if d["available"][0] <= start <= d["available"][1]}
            assert on_stage(_defs(g)) == on_stage(_defs(base))


def test_the_draws_cover_both_directions_and_every_ability(execs_on):
    for level in ("small", "mid", "big"):
        tenure, ability = set(), set()
        for seed in range(20):
            axis = SemiconductorEngine(seed=seed, offset=level).world.axes["people"]
            tenure |= {d > 0 for d in axis["tenure"].values()}
            ability |= {(a, d > 0) for moved in axis["ability"].values() for a, d in moved.items()}
        assert tenure == {True, False}, level
        assert ability == {(a, s) for a in scenario.PEOPLE_ABILITIES for s in (True, False)}, level


def test_bio_years_and_years_at_company_move_with_the_tenure(execs_on):
    moved = 0
    for seed in range(10):
        g = SemiconductorEngine(seed=seed, offset="big")
        d_of = g.world.axes["people"]["tenure"]
        for pid, d in _defs(g).items():
            r = ROWS[pid]
            for k in ("bio_zh", "bio_en"):
                assert YEAR.sub("Y", r[k]) == YEAR.sub("Y", d[k])
                for y0, y1 in zip(YEAR.findall(r[k]), YEAR.findall(d[k])):
                    y0, y1 = int(y0), int(y1)
                    if y0 <= START["tsmc"] or not d_of.get(pid):
                        assert y1 == y0
                    else:
                        assert y1 == max(START["tsmc"] + 1, min(END, y0 + d_of[pid]))
                        moved += y1 != y0
            if r.get("historical"):
                assert d["historical"]["years_at_company"] == scenario.moved_tenure(
                    r["historical"]["years_at_company"], d_of.get(pid, 0), START["tsmc"], END) if d_of.get(pid) \
                    else d["historical"] == r["historical"]
    assert moved > 0


def test_same_seed_same_axis_and_a_save_keeps_the_roster(execs_on):
    a = SemiconductorEngine(seed=11, offset="mid")
    assert a.world.axes["people"] == SemiconductorEngine(seed=11, offset="mid").world.axes["people"]
    assert a.world.axes["people"] != SemiconductorEngine(seed=12, offset="mid").world.axes["people"]
    h = from_dict(json.loads(json.dumps(to_dict(a))))
    assert h.world.axes["people"] == a.world.axes["people"]
    assert _defs(h) == _defs(a) != {i: r for i, r in ROWS.items()}


def test_a_save_without_the_people_axis_keeps_the_shipped_roster(execs_on):
    d = to_dict(SemiconductorEngine(seed=3, offset="mid"))
    axes = {k: v for k, v in d["world"]["axes"].items() if k != "people"}
    h = from_dict({**d, "world": {**d["world"], "axes": axes}})
    assert all(x == ROWS[i] for i, x in _defs(h).items())


@pytest.mark.parametrize("bad", [
    [], {"x": {}}, {"tenure": []}, {"tenure": {"exec_001": 0}}, {"tenure": {"exec_001": 1.0}},
    {"tenure": {"exec_001": 99}}, {"ability": {"exec_001": {"loyalty": 3}}}, {"ability": {"exec_001": {"research": True}}},
])
def test_a_malformed_people_axis_is_rejected_on_load(bad):
    d = to_dict(SemiconductorEngine(seed=3, offset="mid"))
    d = {**d, "world": {**d["world"], "axes": {**d["world"]["axes"], "people": bad}}}
    with pytest.raises(ActionError) as exc:
        from_dict(d)
    assert exc.value.code == "save_invalid"


def test_the_people_axis_never_touches_the_engine_rng():
    a, b = SemiconductorEngine(seed=7, offset="mid"), SemiconductorEngine(seed=7, offset="mid")
    b.world = scenario.with_people(b.world, list(ROWS.values()))
    assert a.rng.getstate() == b.rng.getstate()


@pytest.mark.parametrize("level", ["mid", "big"])
def test_a_game_with_executives_on_runs_through_the_moved_tenures(level, execs_on):
    import tools.simulate as sim
    for seed in (1, 2):
        g = SemiconductorEngine(seed=seed, offset=level)
        for _ in range(40):
            g.player.cash = max(g.player.cash, 2000)
            while g.pending_event:
                sim._resolve_event(g)
            if g.pending_meeting:
                g.auto_meeting()
            g.step_quarter()
        assert g.year >= 1996
