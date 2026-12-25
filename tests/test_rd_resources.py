"""R-035 multi-resource R&D recipes (rd_resources.py): off by default and bit-identical when off;
value-neutral money; resources gate completion; buying within quota; save round trip; data lint."""
import json
from pathlib import Path

import pytest

from chipwar import SemiconductorEngine, save
from chipwar import rd_resources as rr
from chipwar.finance import ActionError

DATA = Path(__file__).resolve().parents[1] / "chipwar" / "data"


def _on(seed=3, **kw):
    g = SemiconductorEngine(seed=seed, **kw)
    g.pending_event = None
    g.cfg["rd_resources"]["enabled"] = True
    return g


def test_off_by_default_and_no_effect():
    g = SemiconductorEngine(seed=3)
    assert not rr.enabled(g)
    tid = g.suggested_target()
    assert g.money_cost(tid) == g.tech_cost(tid) and rr.ready(g, tid) and rr.view(g) == {"enabled": False}
    g.pending_event = None
    g.step_quarter()
    assert g.player.res == {} and g.player.res_progress == {}


def test_shipped_weights_pass_the_lint():
    cfg = json.loads((DATA / "config.json").read_text(encoding="utf-8"))
    techs = json.loads((DATA / "tech_tree.json").read_text(encoding="utf-8"))
    assert rr.lint(cfg, techs) == []


def test_lint_catches_bad_weights_and_missing_sources():
    cfg = json.loads((DATA / "config.json").read_text(encoding="utf-8"))
    techs = json.loads((DATA / "tech_tree.json").read_text(encoding="utf-8"))
    cfg["rd_resources"]["weights"]["node"]["labor"] = 0.5
    cfg["rd_resources"]["quota"]["rare"] = 0
    errs = rr.lint(cfg, techs)
    assert any("node: weights sum" in e for e in errs) and any("'rare'" in e for e in errs)


def test_recipes_have_similar_unit_counts_in_every_era_and_rare_metals_start_in_2001():
    g = _on()
    early, late = rr.recipe(g, "2um"), rr.recipe(g, "28nm")
    assert "rare" not in early and late.get("rare", 0) > 0
    for r in ("labor", "energy", "wafer", "chem"):
        assert abs(early[r] - late[r]) <= 2
    g.cfg["rd_materials"]["enabled"] = True        # process data stays a bonus (owner 2026-12-02), never an ingredient
    g.__dict__.pop("_res_recipes", None)
    assert "data" not in rr.recipe(g, "28nm")


def test_research_money_stays_tech_cost_and_recipe_units_follow_the_formula():
    g = _on()
    tid = "1.5um"
    rec = rr.recipe(g, tid)
    w = g.cfg["rd_resources"]["weights"]["node"]
    first = g.techs.node_rd[g.techs.node_order[0]]
    era_tech = g.techs.node_rd[g.techs.anchor[tid]] / first
    s = g.techs.base_cost(tid, g.cfg)
    for r in ("labor", "energy", "wafer", "chem"):
        assert rec[r] == max(1, round(w[r] * s / (0.25 * era_tech)))
    assert g.money_cost(tid) == g.tech_cost(tid)


def test_money_alone_does_not_finish_a_tech():
    g = _on()
    tid = "1.5um"
    g.player.researched += [t for t in g.techs.closure(tid) if t not in g.player.researched]
    g.player.res = {"_started": 1.0}               # empty storage
    g.player.cash = 1e5
    g.research(1e5, tid)
    assert tid not in g.player.researched
    assert g.player.rd_progress[tid] == pytest.approx(g.money_cost(tid))
    need = rr.missing(g, tid)
    assert need                                    # still waiting for resources
    g.player.res = {r: 99.0 for r in ("labor", "energy", "wafer", "chem", "rare")}
    g.player.res["_started"] = 1.0
    g.research(1.0, tid)
    assert tid in g.player.researched and tid not in g.player.res_progress


def test_emergency_buying_respects_quota_cash_and_premium():
    g = _on()
    g.player.cash = 1e4
    q = int(rr.quota(g, "wafer") * g.cfg["rd_resources"]["emergency_quota_mult"])
    p = rr.unit_price(g, "wafer", True)
    assert p == pytest.approx(rr.unit_price(g, "wafer") * g.cfg["rd_resources"]["emergency_mult"])
    have = g.player.res.get("wafer", 0.0) if g.player.res else None
    cash = g.player.cash
    rr.buy(g, "wafer", q)
    assert g.player.cash == pytest.approx(cash - q * p)
    with pytest.raises(ActionError) as e:
        rr.buy(g, "wafer", 1)
    assert e.value.code == "res_quota"
    with pytest.raises(ActionError) as e:
        rr.buy(g, "labor", 1)
    assert e.value.code == "res_not_for_sale"
    assert rr.quota(g, "rare") == 0                # 1987: no rare metals yet
    g.player.cash = 0.0
    with pytest.raises(ActionError) as e:
        rr.buy(g, "chem", 1)
    assert e.value.code == "res_cash"


def test_a_new_game_starts_with_two_quarters_of_stock():
    g = _on()
    prod = rr.production(g)
    v = rr.view(g)
    have = {x["id"]: x["have"] for x in v["stock"]}
    q = g.cfg["rd_resources"]["start_stock_quarters"]
    for r, n in prod.items():
        assert have[r] == pytest.approx(min(rr.cap(g, r), q * n))


def test_quarter_produces_labor_and_energy_and_resets_quota():
    g = _on()
    g.player.cash = max(g.player.cash, 100)
    g.player.rd_progress = {}                      # nothing in progress, so the stock stays in storage
    rr.buy(g, "chem", 2)
    before = dict(g.player.res)
    prod = rr.production(g)
    g.step_quarter()
    assert g.player.res_bought == {}
    for r in ("labor", "energy", "wafer", "chem"):
        assert g.player.res[r] == pytest.approx(min(rr.cap(g, r), before[r] + prod[r]))
    c = g.cfg["rd_resources"]["energy"]
    assert prod["energy"] == c["base"] + c["per_fab"] * sum(1 for f in g.player.fabs if f.operational)
    assert prod["wafer"] == rr.quota(g, "wafer")       # the supply contract delivers the quota


def test_engineers_add_labor():
    g = _on()
    base = rr.production(g)["labor"]
    g.cfg["rd_team"]["enabled"] = True
    g.player.rd_team = [{"rarity": "SR", "spec": "node", "pct": 0.06}]
    assert rr.production(g)["labor"] == base + g.cfg["rd_resources"]["labor"]["per_member"]["SR"]


def test_emergency_supply_buys_only_what_the_tech_lacks_and_commits_it():
    g = _on()
    g.player.cash = 1e4
    tid = "1.5um"
    g.player.res.update({"_started": 1.0, "wafer": 0.0, "chem": 0.0})
    bought = rr.supply(g, tid)
    rec = rr.recipe(g, tid)
    have = g.player.res_progress[tid]
    for r in ("wafer", "chem"):
        assert have[r] == min(rec[r], rr.room(g, r) + bought[r])
        assert bought[r] == have[r]


def test_save_round_trip_keeps_stock_and_progress():
    g = _on()
    g.player.cash = 1e4
    tid = g.suggested_target()
    rr.supply(g, tid)
    g.player.res["labor"] = 3.0
    d = save.to_dict(g)
    assert d["version"] == save.VERSION == 10
    g2 = save.from_dict(json.loads(json.dumps(d)))
    assert g2.player.res == g.player.res and g2.player.res_progress == g.player.res_progress
    assert g2.player.res_bought == g.player.res_bought


def test_bot_finishes_a_game_with_resources_on():
    import sys
    sys.path.insert(0, str(DATA.parents[1] / "tools"))
    import simulate as S
    orig = S.SemiconductorEngine

    class E(orig):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            self.cfg["rd_resources"]["enabled"] = True
    S.SemiconductorEngine = E
    try:
        r = S.run(2, False)
    finally:
        S.SemiconductorEngine = orig
    assert r["outcome"] == "term" and r.get("28nm") is not None
