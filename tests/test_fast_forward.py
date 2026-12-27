"""R-038 fast-forward through quiet quarters (decisions/PR-021, F3)."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from chipwar import SemiconductorEngine, action_checks, save, webapi  # noqa: E402
from chipwar import events as ev  # noqa: E402
from chipwar.finance import ActionError  # noqa: E402


def _clear(g):
    """Resolve whatever needs a decision, the way a simple player would (first choice / delegate meeting)."""
    while g.pending_event or g.pending_meeting:
        if g.pending_event:
            g.resolve_event(ev.available_choices(g, g.pending_event).index(True))
        elif g.pending_meeting:
            g.auto_meeting()


def _manual_quarter(g, rd, target):
    while True:
        safe = [i for i in range(len(g.offers)) if action_checks.acceptable(g, i)]
        if not safe:
            break
        g.accept_offer(max(safe, key=lambda i: g.offers[i].price_per_wafer))
    if rd > 0:
        t = target if target in g.research_targets() else g.suggested_target()
        if t is not None:
            g.research(rd, t)
    g.step_quarter()


@pytest.mark.parametrize("seed,rd", [(3, 0.0), (5, 2.0)])
def test_same_game_as_playing_by_hand(seed, rd):
    """Fast-forward = the same actions a player would take by hand, in the same order: identical saves."""
    a, b = SemiconductorEngine(seed=seed), SemiconductorEngine(seed=seed)
    for _ in range(12):
        _clear(a), _clear(b)
        if a.game_over:
            break
        res = webapi.ff_run(a, 8, rd, None)
        assert 1 <= res["played"] <= 8 and res["stop"] in webapi.FF_STOPS
        for _ in range(res["played"]):
            _manual_quarter(b, rd, None)
        assert save.to_dict(a) == save.to_dict(b)


def test_stops_for_decisions():
    g = SemiconductorEngine(seed=2)
    for _ in range(30):
        _clear(g)
        if g.game_over:
            break
        res = webapi.ff_run(g, 8)
        assert 1 <= res["played"] <= 8
        if res["stop"] == "limit":
            assert res["played"] == 8
        if res["stop"] in ("event", "meeting"):
            assert g.pending_event or g.pending_meeting


def test_blocked_with_pending_decision():
    webapi.new_game(seed=1)
    g = webapi.G
    assert g.pending_event                         # the founding event at 1987 Q1
    out = json.loads(webapi.fast_forward(8, 0, None))
    assert not out["ok"] and out["error_code"] == "fast_forward_blocked"
    _clear(g)
    out = json.loads(webapi.fast_forward(8, 0, None))
    assert out["ok"] and out["result"]["played"] >= 1 and out["state"]["last_report"] is not None


def test_cash_stop_before_spending():
    g = SemiconductorEngine(seed=1)
    _clear(g)
    res = webapi.ff_run(g, 8, g.player.cash + 1e6, None)
    assert res == {"played": 0, "stop": "cash", "accepted": 0, "rd": 0.0, "report": None}


def test_max_quarters_clamped():
    g = SemiconductorEngine(seed=4)
    _clear(g)
    res = webapi.ff_run(g, 1)
    assert res["played"] == 1


def test_web_button_wired():
    html = (ROOT / "web/index.html").read_text(encoding="utf-8")
    assert 'id="btn-ff"' in html and '"fast_forward", 4,' in html and "function ffReason" in html
    errors = json.loads((ROOT / "chipwar/data/action_errors.json").read_text(encoding="utf-8"))
    assert "fast_forward_blocked" in errors
