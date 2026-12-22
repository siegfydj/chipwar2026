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


def test_money_spent_is_unchanged_when_materials_are_bought_at_base_price():
    g = _on()
    tid = "1.5um"
    rec = rr.recipe(g, tid)
    w = g.cfg["rd_resources"]["weights"]["node"]
    from chipwar import rd_team as rdt
    first = g.techs.node_rd[g.techs.node_order[0]]
    era_tech = g.techs.node_rd[g.techs.anchor[tid]] / first
    s = g.techs.base_cost(tid, g.cfg)
    for r in rr.BOUGHT:
        if r in rec:
            assert rec[r] == round(w[r] * s / (0.25 * era_tech))
    assert g.money_cost(tid) == pytest.approx(g.tech_cost(tid) * (1 - w["wafer"] - w["chem"]))


def test_money_alone_does_not_finish_a_tech():
    g = _on()
    tid = g.suggested_target()
    g.player.cash = 1e5
    g.research(1e5, tid)
    assert tid not in g.player.researched
    assert g.player.rd_progress[tid] == pytest.approx(g.money_cost(tid))
    need = rr.missing(g, tid)
    assert need                                    # still waiting for resources
    g.player.res = {r: 99.0 for r in ("labor", "energy", "wafer", "chem", "rare")}
    g.research(1.0, tid)
    assert tid in g.player.researched and tid not in g.player.res_progress


def test_buying_respects_quota_cash_and_emergency_premium():
    g = _on()
    g.player.cash = 1e4
    q = rr.quota(g, "wafer")
    p = rr.unit_price(g, "wafer")
    cash = g.player.cash
    rr.buy(g, "wafer", q)
    assert g.player.cash == pytest.approx(cash - q * p) and g.player.res["wafer"] == q
    with pytest.raises(ActionError) as e:
        rr.buy(g, "wafer", 1)
    assert e.value.code == "res_quota"
    cash = g.player.cash
    rr.buy(g, "wafer", 1, emergency=True)
    assert cash - g.player.cash == pytest.approx(p * g.cfg["rd_resources"]["emergency_mult"])
    with pytest.raises(ActionError) as e:
        rr.buy(g, "labor", 1)
    assert e.value.code == "res_not_for_sale"
    assert rr.quota(g, "rare") == 0                # 1987: no rare metals yet
    g.player.cash = 0.0
    with pytest.raises(ActionError) as e:
        rr.buy(g, "chem", 1)
    assert e.value.code == "res_cash"


def test_quarter_produces_labor_and_energy_and_resets_quota():
    g = _on()
    g.player.cash = max(g.player.cash, 100)
    g.player.rd_progress = {}                      # nothing in progress, so the stock stays in storage
    rr.buy(g, "chem", 2)
    prod = rr.production(g)
    g.step_quarter()
    assert g.player.res_bought == {}
    assert g.player.res["labor"] == pytest.approx(min(prod["labor"], rr.cap(g, "labor")))
    assert prod["energy"] == g.cfg["rd_resources"]["energy"]["base"] + sum(1 for f in g.player.fabs if f.operational)


def test_engineers_add_labor():
    g = _on()
    base = rr.production(g)["labor"]
    g.cfg["rd_team"]["enabled"] = True
    g.player.rd_team = [{"rarity": "SR", "spec": "node", "pct": 0.06}]
    assert rr.production(g)["labor"] == base + g.cfg["rd_resources"]["labor"]["per_member"]["SR"]


def test_supply_buys_what_the_tech_lacks_and_commits_it():
    g = _on()
    g.player.cash = 1e4
    tid = g.suggested_target()
    bought = rr.supply(g, tid)
    rec = rr.recipe(g, tid)
    have = g.player.res_progress[tid]
    for r in ("wafer", "chem"):
        assert have[r] == min(rec[r], rr.quota(g, r))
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
