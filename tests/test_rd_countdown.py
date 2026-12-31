"""R-039 R&D countdown (decisions/PR-021, F9): the predicted completion quarter matches the real game."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from chipwar import SemiconductorEngine, save, webapi  # noqa: E402
from chipwar import events as ev  # noqa: E402


def _clear(g):
    while g.pending_event or g.pending_meeting:
        if g.pending_event:
            g.resolve_event(ev.available_choices(g, g.pending_event).index(True))
        else:
            g.auto_meeting()


def _actual(g, tid, per_q):
    g = save.from_dict(json.loads(json.dumps(save.to_dict(g))))
    for k in range(64):
        _clear(g)
        if g.game_over:
            return None
        g.player.cash = 1e6                    # only the timing is under test
        g.research(per_q, tid)
        if tid in g.player.researched:
            return k
        g.step_quarter()
    return None


@pytest.mark.parametrize("seed,years", [(1, 0), (2, 3), (6, 8)])
def test_prediction_matches_play(seed, years):
    g = SemiconductorEngine(seed=seed)
    for _ in range(years * 4):
        _clear(g)
        g.step_quarter()
    _clear(g)
    targets = g.research_targets()
    assert targets
    checked = 0
    for tid in targets[:4]:
        cost = g.tech_cost(tid)
        for per_q in (cost / 6, cost / 2.5):
            pred = webapi.rd_eta(g, tid, per_q)
            assert pred == _actual(g, tid, per_q), (tid, per_q)
            checked += 1
    assert checked >= 2


def test_state_has_eta_for_every_target_and_is_read_only():
    g = SemiconductorEngine(seed=3)
    before = json.dumps(save.to_dict(g), sort_keys=True)
    st = webapi.state(g)["research"]
    assert set(st["eta"]) == {t["id"] for t in st["targets"]}
    for d in st["eta"].values():
        assert len(d["costs"]) == webapi.RD_ETA_YEARS and d["speed"] > 0
    assert json.dumps(save.to_dict(g), sort_keys=True) == before


def test_rival_on_node_targets():
    g = SemiconductorEngine(seed=1)
    for _ in range(12):
        _clear(g)
        g.step_quarter()
    _clear(g)
    nodes = [t for t in g.research_targets() if t in g.tech_tree]
    if nodes:
        d = webapi.rd_eta_data(g, nodes[0])
        assert d["rival"] is None or (d["rival"]["name"] and d["rival"]["year"] > 1980)
    assert webapi.rd_eta(g, g.research_targets()[0], 0) is None


def test_web_mirror_present():
    html = (ROOT / "web/index.html").read_text(encoding="utf-8")
    assert "function rdEta(" in html and 'id="rd-eta"' in html
