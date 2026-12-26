"""R-036 chapter goals / R-037 annual report card: read-only projections, default off."""
import copy
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import simulate as sim  # noqa: E402
from chipwar import SemiconductorEngine, goals, save, webapi  # noqa: E402

KNOWN = {"node_by", "tech_lead", "revenue_growth", "mcap_growth", "clean_delivery", "profit_years"}


def _play(g, until_year=None):
    while not g.game_over and (until_year is None or g.year < until_year):
        sim.bot_turn(g)
        if g.game_over:
            break
        g.step_quarter()
    return g


def _on(g):
    g.cfg["goals"] = {"enabled": True}
    g.cfg["year_report"] = {"enabled": True}
    return g


@pytest.fixture(scope="module")
def full_game():
    return _play(_on(SemiconductorEngine(seed=7)))


def test_default_off():
    cfg = json.loads((ROOT / "chipwar/data/config.json").read_text(encoding="utf-8"))
    assert cfg["goals"]["enabled"] is False and cfg["year_report"]["enabled"] is False
    g = SemiconductorEngine(seed=1)
    assert goals.view(g) is None and goals.year_report(g) is None
    st = webapi.state(g)
    assert "goals" not in st and "year_report" not in st


def test_projection_does_not_change_simulation():
    """Same seed with the flags on (and the views queried every quarter) = identical save."""
    a, b = SemiconductorEngine(seed=11), _on(SemiconductorEngine(seed=11))
    for _ in range(40):
        for g in (a, b):
            sim.bot_turn(g)
            g.step_quarter()
        goals.view(b), goals.year_report(b), webapi.state(b)
    da, db = save.to_dict(a), save.to_dict(b)
    assert da == db


def test_data_valid():
    d = goals.data()
    nodes = {n["name"] for n in json.loads((ROOT / "chipwar/data/tech_nodes.json").read_text(encoding="utf-8"))}
    prev_to = 1986
    for ch in d["chapters"]:
        assert ch["from"] == prev_to + 1 and ch["to"] >= ch["from"]
        prev_to = ch["to"]
        assert len(ch["goals"]) == 3
        for gl in ch["goals"]:
            assert gl["type"] in KNOWN and gl["label_zh"] and gl["label_en"]
            if gl["type"] == "node_by":
                assert gl["node"] in nodes
    assert prev_to == 2030
    ids = [gl["id"] for ch in d["chapters"] for gl in ch["goals"]]
    assert len(ids) == len(set(ids))
    assert [t for t, _ in d["grades"]] == sorted([t for t, _ in d["grades"]], reverse=True) and d["grades"][-1][0] == 0


def test_full_game_grades(full_game):
    v = goals.view(full_game)
    assert full_game.game_over and v["grade"] in {"S", "A", "B", "C", "D"}
    assert all(c["status"] == "closed" for c in v["chapters"])
    assert all(c["medal"] == goals.MEDALS[c["met"]] for c in v["chapters"])
    assert v["points"] == sum(c["met"] for c in v["chapters"]) <= v["max_points"] == 3 * len(v["chapters"])
    assert sum(v["medals"].values()) == sum(1 for c in v["chapters"] if c["medal"])
    assert all(gl["status"] in ("met", "failed") for c in v["chapters"] for gl in c["goals"])


def test_save_load_same_view():
    g = _play(_on(SemiconductorEngine(seed=5)), until_year=1999)
    before = goals.view(g)
    g2 = _on(save.from_dict(json.loads(json.dumps(save.to_dict(g)))))
    assert goals.view(g2) == before
    assert before["current"] == "c3"


def test_mid_game_statuses():
    g = _play(_on(SemiconductorEngine(seed=3)), until_year=1993)
    v = goals.view(g)
    st = {c["id"]: c["status"] for c in v["chapters"]}
    assert st["c1"] == "closed" and st["c2"] == "current" and st["c3"] == "future"
    assert v["grade"] is None
    cur = next(c for c in v["chapters"] if c["id"] == "c2")
    assert cur["medal"] is None and all(gl["status"] in ("pending", "met", "failed") for gl in cur["goals"])


def _fake(g, rows):
    g.history = [dict(date=d, revenue=r, net_income=n, penalty=p, market_cap=m, node=nd)
                 for d, r, n, p, m, nd in rows]


def test_goal_rules_on_synthetic_history():
    g = _on(SemiconductorEngine(seed=1))
    rows = []
    for i, y in enumerate(range(1987, 1992)):
        for q in range(1, 5):
            rows.append((f"{y} Q{q}", 10 * (i + 1), 1.0, 0.0, 100.0 * (i + 1), "1um" if y >= 1990 else "2um"))
    _fake(g, rows)
    g.year, g.quarter = 1992, 1
    c1 = goals.view(g)["chapters"][0]
    by = {gl["type"]: gl for gl in c1["goals"]}
    assert c1["status"] == "closed"
    assert by["node_by"]["status"] == "met"
    assert by["clean_delivery"]["status"] == "met"
    assert by["revenue_growth"]["status"] == "met"        # 50 / 10 = 5x >= 3.5x
    # two shortfall quarters break the 1-quarter limit immediately, even mid-chapter
    rows[3] = rows[3][:3] + (2.0,) + rows[3][4:]
    rows[5] = rows[5][:3] + (2.0,) + rows[5][4:]
    _fake(g, rows[:8])
    g.year, g.quarter = 1989, 1
    c1 = goals.view(g)["chapters"][0]
    assert {gl["type"]: gl["status"] for gl in c1["goals"]}["clean_delivery"] == "failed"


def test_profit_years_rule():
    g = _on(SemiconductorEngine(seed=1))
    rows = [(f"{y} Q{q}", 10, (-5.0 if y == 1998 else 1.0), 0.0, 100.0, "0.18um")
            for y in range(1996, 2002) for q in range(1, 5)]
    _fake(g, rows)
    g.year, g.quarter = 2002, 1
    c3 = next(c for c in goals.view(g)["chapters"] if c["id"] == "c3")
    assert {gl["type"]: gl["status"] for gl in c3["goals"]}["profit_years"] == "failed"


def test_year_report_only_after_q4():
    g = _on(SemiconductorEngine(seed=2))
    seen = []
    for _ in range(12):
        sim.bot_turn(g)
        g.step_quarter()
        yr = goals.year_report(g)
        last = g.history[-1]["date"]
        assert (yr is not None) == last.endswith("Q4")
        if yr:
            seen.append(yr)
            assert yr["year"] == int(last[:4]) and 0 <= yr["stars"] <= 5
            assert set(yr["records"]) <= {"revenue", "net_income", "market_cap", "first_tech_lead"}
            assert yr["rank"]["rank"] >= 1
    assert len(seen) == 3 and seen[0]["revenue_yoy"] is None and seen[1]["revenue_yoy"] is not None


def test_bankrupt_game_marks_unreached():
    g = _on(SemiconductorEngine(seed=1))
    g.game_over = "test"
    v = goals.view(g)
    assert v["grade"] == "D" and all(c["status"] == "unreached" for c in v["chapters"])


def test_web_wiring():
    html = (ROOT / "web/index.html").read_text(encoding="utf-8")
    assert '"goals.py","data/goals.json"' in html
    assert 'id="goalbar"' in html and 'id="yearcard"' in html
    # the URL switch can only enable the two projection flags
    body = html[html.index("function playtestFlags"):html.index("const MEDAL_ICON")]
    assert "cfg.goals" in body and "cfg.year_report" in body
    assert body.count("enabled: true") == 2
