"""R-030 step 3c: the directory axis (company directory dates follow the offset; rival node years follow the rivals)."""
import json
import re

import pytest

from chipwar import scenario, webapi
from chipwar.engine import SemiconductorEngine, load_json
from chipwar.finance import ActionError
from chipwar.save import from_dict, to_dict

CFG = load_json("config.json")
END = CFG["end_year"]
LIMIT = {"small": 2, "mid": 4, "big": 8}
COMPANIES = load_json("companies.json")
START = {c["id"]: c["start_year"] for c in COMPANIES}
RAW = scenario.load_directory()
YEAR = re.compile(r"(?<![0-9])(19[5-9][0-9]|20[0-3][0-9])(?![0-9])")


def _texts(entry):
    out = [entry.get("relationship_notes_zh") or ""]
    out += [m.get("text_zh") or "" for m in (entry.get("as_customer") or {}).get("milestones") or []]
    out.append((entry.get("as_rival") or {}).get("notes_zh") or "")
    return out


def _numbers(entry):
    cu, rv = entry.get("as_customer") or {}, entry.get("as_rival") or {}
    nums = list(entry.get("active") or []) + [cu.get("since"), rv.get("foundry_since")]
    nums += [m.get("year") for m in cu.get("milestones") or []]
    nums += [i[0] for i in rv.get("best_node_history") or []]
    return [n for n in nums if isinstance(n, int)]


def test_offset_none_keeps_the_directory_as_shipped():
    g = SemiconductorEngine(seed=5)
    assert "directory" not in g.world.axes
    assert g.directory == RAW
    webapi.G = g
    assert webapi.state()["directory"] is None


@pytest.mark.parametrize("level", ["small", "mid", "big"])
@pytest.mark.parametrize("company", sorted(START))
def test_moves_stay_inside_the_level_the_game_and_the_order(company, level):
    T, start = LIMIT[level], START[company]
    for seed in range(12):
        g = SemiconductorEngine(seed=seed, company=company, offset=level)
        axis = g.world.axes["directory"]
        pinned = scenario.directory_pins(g.rivals, g._rival0, RAW)
        for entry in RAW:
            moves = axis.get(entry["id"], {})
            years = scenario._directory_years(entry)
            moved = [y + moves.get(str(y), 0) for y in years]
            assert moved == sorted(moved), (entry["id"], seed)                     # order kept
            for y, m in zip(years, moved):
                if y <= start or y > END:
                    assert m == y                                                   # history and after-game years stay
                    continue
                assert start <= m <= END
                if y not in pinned.get(entry["id"], {}):
                    assert abs(m - y) <= (T + 3) // 4                               # floor((q0 + s) / 4)


def test_the_draw_covers_both_directions_at_every_level():
    for level in ("small", "mid", "big"):
        seen = set()
        for seed in range(40):
            axis = SemiconductorEngine(seed=seed, offset=level).world.axes["directory"]
            seen |= {d > 0 for moves in axis.values() for d in moves.values()}
        assert seen == {True, False}, level


@pytest.mark.parametrize("company", ["tsmc", "umc", "smic"])
def test_a_game_rivals_node_years_follow_its_moved_timeline(company):
    checked = 0
    for seed in range(10):
        g = SemiconductorEngine(seed=seed, company=company, offset="mid")
        rivals = {r.id: r for r in g.rivals if r.id in g._rival0}
        for entry in g.directory:
            r = rivals.get(entry["id"])
            if not r:
                continue
            raw = next(e for e in RAW if e["id"] == entry["id"])
            for (y0, node), (y1, node1) in zip(raw["as_rival"]["best_node_history"], entry["as_rival"]["best_node_history"]):
                assert node == node1
                if g._rival0[r.id]["timeline"].get(node) == y0 and y0 > START[company]:
                    assert y1 == int(r.timeline[node]), (entry["id"], node, seed)
                    checked += 1
    assert checked > 0


@pytest.mark.parametrize("level", ["mid", "big"])
def test_every_year_in_numbers_and_texts_moves_together(level):
    changed = 0
    for seed in range(20):
        g = SemiconductorEngine(seed=seed, offset=level)
        axis = g.world.axes["directory"]
        for raw, shown in zip(RAW, g.directory):
            moves = axis.get(raw["id"], {})
            f = lambda y: y + moves.get(str(y), 0)
            assert _numbers(shown) == [f(y) for y in _numbers(raw)]
            for t0, t1 in zip(_texts(raw), _texts(shown)):
                assert YEAR.sub("Y", t0) == YEAR.sub("Y", t1)                     # only the years change
                assert [int(y) for y in YEAR.findall(t1)] == [f(int(y)) for y in YEAR.findall(t0)]
                changed += t0 != t1
    assert changed > 0


def test_same_seed_same_axis_and_a_save_keeps_it():
    a, b = SemiconductorEngine(seed=9, offset="mid"), SemiconductorEngine(seed=9, offset="mid")
    assert a.world.axes["directory"] == b.world.axes["directory"]
    assert a.world.axes["directory"] != SemiconductorEngine(seed=10, offset="mid").world.axes["directory"]
    h = from_dict(json.loads(json.dumps(to_dict(a))))
    assert h.world.axes["directory"] == a.world.axes["directory"]
    assert h.directory == a.directory


def test_the_page_gets_the_moved_directory():
    g = SemiconductorEngine(seed=4, offset="mid")
    webapi.G = g
    assert webapi.state()["directory"] == g.directory != RAW


def test_the_directory_axis_never_touches_the_engine_rng():
    a, b = SemiconductorEngine(seed=7, offset="mid"), SemiconductorEngine(seed=7, offset="mid")
    b.world = scenario.with_directory(b.world, RAW, 1987, END)
    assert a.rng.getstate() == b.rng.getstate()


@pytest.mark.parametrize("bad", [
    [], {"umc": []}, {"umc": {"1995": 1.5}}, {"umc": {"1995": 0}}, {"umc": {"95": 1}}, {"umc": {"1995": 99}},
    {"umc": {"1995": True}},
])
def test_a_malformed_directory_axis_is_rejected_on_load(bad):
    d = to_dict(SemiconductorEngine(seed=3, offset="mid"))
    d = {**d, "world": {**d["world"], "axes": {**d["world"]["axes"], "directory": bad}}}
    with pytest.raises(ActionError) as exc:
        from_dict(d)
    assert exc.value.code == "save_invalid"


def test_a_save_without_the_directory_axis_shows_the_shipped_directory():
    d = to_dict(SemiconductorEngine(seed=3, offset="mid"))
    axes = {k: v for k, v in d["world"]["axes"].items() if k != "directory"}
    h = from_dict({**d, "world": {**d["world"], "axes": axes}})
    assert h.directory == RAW
