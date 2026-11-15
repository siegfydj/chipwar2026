import json

import pytest

from chipwar import ActionError, SemiconductorEngine
from chipwar import save
from chipwar.engine import DATA_DIR
from chipwar.lint import lint_companies, lint_tech_tree


def data(name):
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


def new(company="tsmc", seed=0):
    g = SemiconductorEngine(seed=seed, company=company)
    g.event_defs = []
    g.pending_event = None
    return g


def test_shipped_tech_tree_and_companies_pass_lint():
    nodes = [d["name"] for d in data("tech_nodes.json")]
    assert lint_tech_tree(data("tech_tree.json"), nodes)[0] == []
    assert lint_companies(data("companies.json"), data("tech_tree.json"), nodes)[0] == []


def test_lint_catches_cycle_missing_ref_and_bad_effect():
    nodes = ["2um"]
    techs = [{"id": "2um", "kind": "node", "year": 1987, "requires": ["a"], "effect": {"type": "none", "value": 0}},
             {"id": "a", "kind": "process", "year": 1987, "requires": ["b"], "rd_cost_rel": 0.2,
              "effect": {"type": "teleport", "value": 1}},
             {"id": "b", "kind": "process", "year": 1987, "requires": ["a", "ghost"], "rd_cost_rel": 0.2,
              "effect": {"type": "none", "value": 0}}]
    text = " ".join(lint_tech_tree(techs, nodes)[0])
    assert "cycle" in text and "ghost" in text and "teleport" in text


def test_7nm_needs_no_euv_but_5nm_does():
    g = new()
    assert "euv_litho" not in g.techs.closure("7nm")
    assert "euv_litho" in g.techs.closure("5nm")


def test_only_available_techs_can_be_researched_and_effects_apply():
    g = new()
    g.player.cash = 10_000
    assert set(g.research_targets()) >= {"twin_well_cmos", "first_tapeout"}
    with pytest.raises(ActionError):
        g.research(100, "quality_cert")                    # needs first_tapeout
    trust = g.player.trust
    g.research(g.tech_cost("first_tapeout"), "first_tapeout")
    assert g.player.trust == pytest.approx(min(100, trust + 5))
    y = g.player.tech_yield
    g.research(g.tech_cost("twin_well_cmos"), "twin_well_cmos")
    assert g.player.tech_yield == pytest.approx(y + 0.02)


def test_research_does_not_overspend():
    g = new()
    g.player.cash = 10_000
    cost = g.tech_cost("twin_well_cmos")
    g.research(5_000, "twin_well_cmos")
    assert g.player.cash == pytest.approx(10_000 - cost)


@pytest.mark.parametrize("cid", [c["id"] for c in data("companies.json")])
def test_every_company_starts_and_plays(cid):
    g = SemiconductorEngine(seed=1, company=cid)
    c = {x["id"]: x for x in data("companies.json")}[cid]
    assert g.year == c["start_year"]
    assert g.player.company_id == cid and g.player.name == c["name_zh"]
    assert c["first_fab_node"] in g.player.unlocked_nodes
    assert cid not in [r.id for r in g.rivals]
    if cid != "tsmc":
        assert "tsmc" in [r.id for r in g.rivals]
    for _ in range(8):
        if g.pending_event:
            g.resolve_event([i for i, ok in enumerate(__import__("chipwar").events.available_choices(g, g.pending_event)) if ok][0])
        if g.game_over:
            break
        if g.pending_meeting:
            g.auto_meeting()
        g.step_quarter()


def test_company_bonus_applies():
    assert new("umc").fab_cost("1um") < new("tsmc").fab_cost("1um")
    g = new("samsung")
    assert g.player.capacity_mult == pytest.approx(1.2)


def test_tsmc_only_events_skipped_for_other_companies():
    g = SemiconductorEngine(seed=1, company="chartered")
    assert all(e["id"] != "tsmc_founded" for e in [g.pending_event] if e)
    from chipwar import events as ev
    e = next(x for x in g.event_defs if x["id"] == "tsmc_founded")
    g.year, g.quarter = 1987, 1
    assert not ev.is_eligible(g, e)


def test_save_roundtrip_keeps_company_and_v1_loads():
    g = new("umc", seed=3)
    g.player.cash = 5_000
    g.research(g.tech_cost(g.suggested_target()), g.suggested_target())
    d = save.to_dict(g)
    h = save.from_dict(d)
    assert h.company == "umc" and h.player.researched == g.player.researched
    v1 = save.to_dict(new("tsmc", seed=4))
    v1["version"] = 1
    v1.pop("company")
    for k in ("company_id", "researched", "tech_yield", "tech_price", "fab_cost_mult", "capacity_mult"):
        v1["player"].pop(k)
    old = save.from_dict(v1)
    assert old.company == "tsmc" and "2um" in old.player.researched and "cleanroom" in old.player.researched
