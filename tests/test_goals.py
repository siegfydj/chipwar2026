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
    g.cfg["goals"] = dict(g.cfg["goals"], enabled=True)
    g.cfg["year_report"] = dict(g.cfg["year_report"], enabled=True)
    return g


@pytest.fixture(scope="module")
def full_game():
    return _play(_on(SemiconductorEngine(seed=7)))


def test_defaults():
    """Owner 2026-12-27: goal board and report card on by default (read-only); medal rewards off (PR-021)."""
    cfg = json.loads((ROOT / "chipwar/data/config.json").read_text(encoding="utf-8"))
    assert cfg["goals"]["enabled"] is True and cfg["year_report"]["enabled"] is True
    assert cfg["goals"]["rewards"]["enabled"] is False
    g = SemiconductorEngine(seed=1)
    assert goals.view(g) is not None and not goals.rewards_enabled(g)
    g.cfg["goals"]["enabled"] = False
    g.cfg["year_report"]["enabled"] = False
    assert goals.view(g) is None and goals.year_report(g) is None
    st = webapi.state(g)
    assert "goals" not in st and "year_report" not in st


def _cfg_off(g):
    g.cfg["goals"]["enabled"] = False
    g.cfg["year_report"]["enabled"] = False
    return g


def test_projection_does_not_change_simulation():
    """Same seed with the board off vs on (views queried every quarter, rewards off) = identical save."""
    a, b = _cfg_off(SemiconductorEngine(seed=11)), _on(SemiconductorEngine(seed=11))
    for _ in range(40):
        for g in (a, b):
            sim.bot_turn(g)
            g.step_quarter()
        goals.view(b), goals.year_report(b), webapi.state(b)
    da, db = save.to_dict(a), save.to_dict(b)
    assert da == db


def _with_rewards(g):
    _on(g)
    g.cfg["goals"]["rewards"] = dict(g.cfg["goals"]["rewards"], enabled=True)
    return g


def test_rewards_paid_once_at_chapter_end():
    a, b = SemiconductorEngine(seed=4), _with_rewards(SemiconductorEngine(seed=4))
    while (b.year, b.quarter) != (1992, 1):
        for g in (a, b):
            sim.bot_turn(g)
            g.step_quarter()
    paid = [m for m in b.messages if "牌：獎勵現金" in m]
    c1 = goals.view(b)["chapters"][0]
    assert c1["status"] == "closed" and c1["medal"]          # seed 4 earns a medal in chapter 1
    assert len(paid) == 1 and "1992 Q1" in paid[0]
    rate = b.cfg["goals"]["rewards"]["cash_pct_of_revenue"][c1["medal"]]
    rev = sum(h["revenue"] for h in b.history if h["date"].startswith("1991"))
    assert c1["reward"]["cash"] == pytest.approx(round(rev * rate, 1))
    assert not any("牌：獎勵現金" in m for m in a.messages)
    # reload at 1992 Q1 and keep playing: the transition is past, nothing is paid again
    g2 = _with_rewards(save.from_dict(json.loads(json.dumps(save.to_dict(b)))))
    for _ in range(3):
        sim.bot_turn(g2)
        g2.step_quarter()
    assert sum("牌：獎勵現金" in m for m in g2.messages) == 1


def test_rewards_off_by_default_keeps_simulation():
    """Rewards flag off (default) = same simulation as the goal board off: the engine hook is a no-op."""
    a, b = _cfg_off(SemiconductorEngine(seed=8)), SemiconductorEngine(seed=8)
    _play(a, until_year=1998), _play(b, until_year=1998)
    assert save.to_dict(a) == save.to_dict(b)


def test_gold_reward_delays_leading_rival():
    g = _with_rewards(SemiconductorEngine(seed=1))
    rows = [(f"{y} Q{q}", 10.0 * (y - 1986), 1.0, 0.0, 100.0 * (y - 1986), "1um" if y >= 1990 else "2um")
            for y in range(1987, 1992) for q in range(1, 5)]
    _fake(g, rows)
    g.year, g.quarter = 1992, 1
    c1 = goals.view(g)["chapters"][0]
    assert c1["medal"] == "gold"
    rw = c1["reward"]
    assert rw["cash"] == pytest.approx(round(50.0 * 4 * 0.1, 1))
    lags = {r.name: r.lag_offset for r in g.rivals}
    cash = g.player.cash
    out = goals.grant_chapter_reward(g)
    assert out == rw and g.player.cash == pytest.approx(cash + rw["cash"])
    if rw["rival"]:
        r = next(x for x in g.rivals if x.name == rw["rival"])
        assert r.lag_offset == pytest.approx(lags[r.name] + 0.25)


def test_company_handicap_and_labels():
    g = SemiconductorEngine(seed=1, company="smic")
    adj = goals.company_adjust(g)
    assert adj["node_shift"] == 3 and adj["max_rank"] == 3
    c4 = goals.data()["chapters"][3]
    node_goal = goals._adjusted(g, c4["goals"][0])
    assert g.node_order.index(node_goal["node"]) == g.node_order.index(c4["goals"][0]["node"]) - 3
    lead = goals._adjusted(g, c4["goals"][1])
    zh, en = goals._labels(g, lead, c4)
    assert lead["max_rank"] == 3 and "前 3" in zh and "top 3" in en
    t = SemiconductorEngine(seed=1)
    assert goals.company_adjust(t) == {}
    zh, _ = goals._labels(t, goals._adjusted(t, c4["goals"][1]), c4)
    assert "不落後任何對手" in zh


def test_data_valid():
    d = goals.data()
    nodes = {n["name"] for n in json.loads((ROOT / "chipwar/data/tech_nodes.json").read_text(encoding="utf-8"))}
    prev_to = 1986
    for ch in d["chapters"]:
        assert ch["from"] == prev_to + 1 and ch["to"] >= ch["from"]
        prev_to = ch["to"]
        assert len(ch["goals"]) == 3
        for gl in ch["goals"]:
            assert gl["type"] in KNOWN
            zh, en = goals._labels(SemiconductorEngine(seed=1), gl, ch)
            assert zh and en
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
    known = {n["id"] for n in json.loads((ROOT / "chipwar/data/companies.json").read_text(encoding="utf-8"))}
    assert set(goals.data()["company_adjust"]) <= known
    assert 'id="goalbar"' in html and 'id="yearcard"' in html
    # the URL switch can only enable the two projection flags
    body = html[html.index("function playtestFlags"):html.index("const MEDAL_ICON")]
    assert "cfg.goals" in body and "cfg.year_report" in body
    assert body.count("enabled: true") == 3 and body.count("enabled: false") == 2
