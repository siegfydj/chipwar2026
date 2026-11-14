import importlib.util
import json
import pathlib

from chipwar import SemiconductorEngine
from chipwar.save import from_dict, load_game, save_game, to_dict

spec = importlib.util.spec_from_file_location(
    "sim", pathlib.Path(__file__).parents[1] / "tools" / "simulate.py")
sim = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sim)


def play(g, quarters):
    for _ in range(quarters):
        while g.pending_event and not g.game_over:
            sim.bot_turn(g)
        if g.game_over:
            return
        sim.bot_turn(g)
        if g.pending_event:
            continue
        g.step_quarter()


def test_round_trip_mid_game(tmp_path):
    g = SemiconductorEngine(seed=7)
    play(g, 30)
    d = to_dict(g)
    path = tmp_path / "s.json"
    save_game(g, path)
    g2 = load_game(path)
    assert to_dict(g2) == json.loads(json.dumps(d))


def test_loaded_game_continues_identically():
    g = SemiconductorEngine(seed=11)
    play(g, 20)
    g2 = from_dict(json.loads(json.dumps(to_dict(g))))
    play(g, 8)
    play(g2, 8)
    assert g.history == g2.history
    assert to_dict(g) == to_dict(g2)


def test_pending_event_survives_save():
    g = SemiconductorEngine(seed=1)
    while not g.pending_event:
        if g.pending_event:
            break
        g.step_quarter()
    eid = g.pending_event["id"]
    g2 = from_dict(json.loads(json.dumps(to_dict(g))))
    assert g2.pending_event and g2.pending_event["id"] == eid
    g2.resolve_event(len(g2.pending_event["choices"]) - 1)
    assert g2.pending_event is None



def test_phase_b_quarterly_research_cap_survives_save_load():
    g = SemiconductorEngine(seed=19)
    g.event_defs = []
    g.pending_event = None
    g.player.cash = 1000
    g.research(1000, "twin_well_cmos")
    g2 = from_dict(json.loads(json.dumps(to_dict(g))))
    assert g2._q_rd_by_tech == g._q_rd_by_tech
    from chipwar import ActionError
    try:
        g2.research(1000, "twin_well_cmos")
        assert False, "saved quarterly cap should prevent a second investment"
    except ActionError as exc:
        assert "投入上限" in str(exc)
