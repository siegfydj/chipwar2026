"""R-030 step 1: WorldSpec plumbing (mode / offset level, own RNG, save field). Nothing is shifted yet."""
import copy
import dataclasses
import json
import random

import pytest

from chipwar import scenario, webapi as w
from chipwar.engine import SemiconductorEngine
from chipwar.finance import ActionError
from chipwar.save import VERSION, from_dict, to_dict


def _step(g):
    g.pending_event = None
    g.pending_meeting = None
    g.offers = []
    return g.step_quarter()


def _without_world(d):
    d = json.loads(json.dumps(d))
    d.pop("world")
    return d


def test_level_table_matches_the_owner_and_drafted_magnitudes():
    got = {lv: (scenario.make_world(1, lv).time_quarters, scenario.make_world(1, lv).value_pct)
           for lv in scenario.LEVELS}
    # mid = +-1 year, +-10% (owner 2026-11-23); small / big drafted by Claude under delegation 2026-11-24
    assert got == {"none": (0, 0.0), "small": (2, 0.05), "mid": (4, 0.10), "big": (8, 0.20)}


def test_unknown_mode_or_level_is_rejected():
    with pytest.raises(ValueError):
        scenario.make_world(1, "huge")
    with pytest.raises(ValueError):
        scenario.make_world(1, "none", mode="fictional")         # arrives with R-031
    with pytest.raises(ValueError):
        SemiconductorEngine(seed=1, offset="huge")


def test_engine_default_is_history_with_offset_none_and_no_shifts():
    g = SemiconductorEngine(seed=3)
    assert (g.world.mode, g.world.offset) == ("history", "none")
    assert g.world.axes == {} and g.world.time_quarters == 0 and g.world.value_pct == 0.0
    # offset "none" carries no shifts; every other level fills the events and nodes axes (R-030 steps 2 and 3a),
    # and no other axis yet
    for lv in scenario.LEVELS:
        axes = SemiconductorEngine(seed=3, offset=lv).world.axes
        assert set(axes) == (set() if lv == "none" else {"events", "nodes", "rivals", "directory", "people", "economy"})


def test_same_seed_and_level_give_the_same_spec_and_other_seeds_differ():
    a, b = scenario.make_world(11, "mid"), scenario.make_world(11, "mid")
    assert a == b and a.to_dict() == b.to_dict()
    assert scenario.make_world(12, "mid").seed != a.seed
    assert scenario.make_world(11, "small").offset == "small"


def test_unseeded_world_is_not_drawn_from_the_global_or_engine_rng():
    random.seed(99)
    before = random.getstate()
    scenario.make_world(None, "mid")
    assert random.getstate() == before


def test_axis_streams_are_reproducible_and_independent():
    w1 = scenario.make_world(5, "mid")
    first = [scenario.axis_rng(w1, "events").random() for _ in range(3)]
    again = [scenario.axis_rng(w1, "events").random() for _ in range(3)]
    other_axis = [scenario.axis_rng(w1, "rivals").random() for _ in range(3)]
    other_seed = [scenario.axis_rng(scenario.make_world(6, "mid"), "events").random() for _ in range(3)]
    assert first == again and first != other_axis and first != other_seed


@pytest.mark.parametrize("level", scenario.LEVELS)
def test_the_level_never_touches_the_engine_rng(level):
    base = SemiconductorEngine(seed=7)
    g = SemiconductorEngine(seed=7, offset=level)
    assert g.rng.getstate() == base.rng.getstate()
    for _ in range(4):                       # step 1 shifts nothing, so the stream also stays aligned in play
        _step(base), _step(g)
        assert g.rng.getstate() == base.rng.getstate()


def test_offset_none_plays_exactly_like_the_default_engine():
    a, b = SemiconductorEngine(seed=4), SemiconductorEngine(seed=4, offset="none")
    for _ in range(16):
        ra, rb = _step(a), _step(b)
        assert ra == rb
    assert to_dict(a) == to_dict(b) and a.rng.getstate() == b.rng.getstate()


def test_world_is_frozen_for_the_whole_game():
    g = SemiconductorEngine(seed=2, offset="mid")
    with pytest.raises(dataclasses.FrozenInstanceError):
        g.world.offset = "none"
    with pytest.raises(dataclasses.FrozenInstanceError):
        g.world.mode = "fictional"


def test_save_carries_the_world_and_loads_it_back_whole():
    g = SemiconductorEngine(seed=9, offset="big")
    for _ in range(3):
        _step(g)
    d = json.loads(json.dumps(to_dict(g)))
    assert d["version"] == VERSION >= 9
    world = dict(d["world"])
    axes = world.pop("axes")
    assert world == {"mode": "history", "offset": "big", "seed": 9, "time_quarters": 8, "value_pct": 0.2}
    assert set(axes) == {"events", "nodes", "rivals", "directory", "people", "economy"}                  # the moved dates are saved whole, not recomputed on load
    g2 = from_dict(d)
    assert g2.world == g.world and to_dict(g2) == to_dict(g)


def test_a_running_game_keeps_the_magnitudes_it_started_with(monkeypatch):
    g = SemiconductorEngine(seed=9, offset="mid")
    d = json.loads(json.dumps(to_dict(g)))
    table = copy.deepcopy(scenario._level_table())
    table["mid"]["time_quarters"] = 99                       # a later rebalance must not change a saved game
    monkeypatch.setattr(scenario, "_level_table", lambda: table)
    assert from_dict(d).world.time_quarters == 4
    assert scenario.make_world(9, "mid").time_quarters == 99


def test_older_saves_without_a_world_load_as_offset_none():
    d = _without_world(to_dict(SemiconductorEngine(seed=5, offset="mid")))
    d["version"] = 8
    g = from_dict(d)
    assert (g.world.mode, g.world.offset, g.world.axes) == ("history", "none", {})


@pytest.mark.parametrize("bad", [
    "mid", [], {"mode": "history"},
    {"mode": "fictional", "offset": "none", "seed": 1, "time_quarters": 0, "value_pct": 0.0, "axes": {}},
    {"mode": "history", "offset": "huge", "seed": 1, "time_quarters": 0, "value_pct": 0.0, "axes": {}},
    {"mode": "history", "offset": "mid", "seed": True, "time_quarters": 4, "value_pct": 0.1, "axes": {}},
    {"mode": "history", "offset": "mid", "seed": 1, "time_quarters": -1, "value_pct": 0.1, "axes": {}},
    {"mode": "history", "offset": "mid", "seed": 1, "time_quarters": 4, "value_pct": True, "axes": {}},
    {"mode": "history", "offset": "mid", "seed": 1, "time_quarters": 4, "value_pct": 0.1, "axes": []},
    {"mode": "history", "offset": "none", "seed": 1, "time_quarters": 4, "value_pct": 0.0, "axes": {}},
    {"mode": "history", "offset": "none", "seed": 1, "time_quarters": 0, "value_pct": 0.0, "axes": {"events": {}}},
])
def test_a_malformed_or_inconsistent_world_in_a_save_is_rejected(bad):
    d = json.loads(json.dumps(to_dict(SemiconductorEngine(seed=5))))
    d["world"] = bad
    with pytest.raises(ActionError) as e:
        from_dict(d)
    assert e.value.code == "save_invalid"


def test_web_bridge_defaults_to_none_records_the_level_and_keeps_it_through_a_save():
    r = json.loads(w.new_game(5, "zh"))
    assert r["ok"] and r["state"]["world"] == {"mode": "history", "offset": "none"}
    r = json.loads(w.new_game(5, "zh", "normal", "tsmc", "mid"))
    assert r["state"]["world"] == {"mode": "history", "offset": "mid"}
    r2 = json.loads(w.load_json(w.save_json()))
    assert r2["ok"] and r2["state"]["world"] == {"mode": "history", "offset": "mid"}
    with pytest.raises(ValueError):
        w.new_game(5, "zh", "normal", "tsmc", "huge")
