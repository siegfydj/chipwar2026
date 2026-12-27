"""R-040 local hall of fame (decisions/PR-021, F4): browser-only records, wired to the R-036 grade."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "web/index.html").read_text(encoding="utf-8")


def _fn(name):
    i = HTML.index("function " + name)
    return HTML[i:HTML.index("\n}\n", i)]


def test_storage_is_local_and_bounded():
    assert 'HOF_KEY = "chipwar.halloffame.v1"' in HTML and "HOF_MAX = 50" in HTML
    rec = _fn("hofRecord")
    assert "localStorage.setItem(HOF_KEY" in rec and "slice(0, HOF_MAX)" in rec
    assert "fetch(" not in rec                       # never leaves the browser


def test_record_fields_and_ranking():
    rec = _fn("hofRecord")
    for field in ("company:", "difficulty:", "offset:", "grade:", "score:", "medals:", "market_cap:", "survived:", "loaded,", "rewards:"):
        assert field in rec
    better = _fn("hofBetter")
    assert "GRADE_RANK" in better and "score" in better and "market_cap" in better


def test_recorded_once_on_game_over_and_shown():
    fb = _fn("goalFeedback")
    assert "S.game_over && prev && !prev.game_over && S.goals && S.goals.grade" in fb and "hofRecord()" in fb
    assert "hofTableHtml(10)" in _fn("goalsSummaryHtml")
    assert "hofBest(x.id)" in _fn("showNew")


def test_loaded_save_marked_and_cleared_on_new_game():
    assert "hofMarkLoaded(true); closeModal(); apply(r)" in HTML
    assert 'hofMarkLoaded(false); HOF_LAST = null; act("new_game"' in HTML
