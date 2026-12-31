"""R-042 sound pacing (decisions/PR-021, F10): cues exist, are rate-limited and never carry information alone."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "web/index.html").read_text(encoding="utf-8")


def _fn(name):
    i = HTML.index("function " + name)
    return HTML[i:HTML.index("\n}\n", i)]


def test_cues_are_synthesised_with_existing_sfx():
    sfx = HTML[HTML.index("const SFX = "):HTML.index("cancelScheduled,")]
    for name in ("heartbeat:", "heartbeatFast:", "lastYear:", '"chapter" + n'):
        assert name in sfx
    assert "new Audio(" not in sfx and ".mp3" not in HTML and ".ogg" not in HTML


def test_one_cue_per_quarter_only_on_next():
    cue = _fn("pacingCue")
    assert 'kind !== "next"' in cue
    assert cue.count("return {") == 3                 # chapter / warning / last year: exclusive branches
    fb = _fn("pacingFeedback")
    assert fb.count("SFX.play(") == 1


def test_uses_engine_warning_field_and_guards_goal_board():
    cue = _fn("pacingCue")
    assert "quarters_remaining" in cue
    assert "G && PG" in cue and "G && G.current" in cue    # works without the R-036 goal board


def test_last_year_cue_also_has_text():
    assert "FX.banner(" in _fn("pacingFeedback")


def test_wired_into_quarter_feedback():
    i = HTML.index("FX.report(S.last_report);")
    assert "pacingFeedback(prev, kind);" in HTML[i:i + 120]
