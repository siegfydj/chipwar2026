import copy
import json
import pytest

from chipwar import ActionError, SemiconductorEngine
from chipwar.save import VERSION, from_dict, to_dict


def enabled_game(seed=13):
    g = SemiconductorEngine(seed=seed)
    g.cfg["tech_time"]["enabled"] = True
    g.tech_time_enabled = True
    g.event_defs = []
    g.pending_event = None
    g.player.cash = 5000
    return g


def test_config_defaults_off_and_uses_requested_values():
    g = SemiconductorEngine(seed=1)
    assert g.cfg["tech_time"] == {
        "enabled": False, "predevelopment_start_fraction": 0.6, "max_parallel_projects": 2
    }
    assert not g.tech_time_enabled


def test_quarter_cap_uses_effective_progress_units_and_rd_speed():
    g = enabled_game()
    target = "twin_well_cmos"
    g.player.staff[0].bonus_type = "rd_speed"
    g.player.staff[0].value = 1.5
    cap = g.research_progress_limit(target)
    assert g.research_budget_limit(target) == pytest.approx(cap / 1.5)
    g.research(g.research_budget_limit(target) * 2, target)
    assert g._q_rd_by_tech[target] == pytest.approx(cap)
    assert g.player.rd_progress[target] == pytest.approx(cap)
    with pytest.raises(ActionError, match="投入上限"):
        g.research(g.player.cash + 1, target)


def test_quarterly_usage_resets_and_project_cost_does_not_collapse():
    g = enabled_game()
    target = "twin_well_cmos"
    cost = g.tech_cost(target)
    g.research(g.research_budget_limit(target), target)
    for _ in range(4):
        g.step_quarter()
        if g.pending_event:
            g.resolve_event(0 if g.pending_event.get("choices") else -1)
    assert g._q_rd_by_tech == {}
    assert g.rd_project_cost(target) == pytest.approx(cost)


def test_predevelopment_starts_at_60_percent_but_unlock_waits_for_prerequisites():
    g = enabled_game()
    prereq, target = "twin_well_cmos", "1.5um"
    prereq_cost = g.tech_cost(prereq)
    g._rd_cost_by_tech[prereq] = prereq_cost
    g.player.rd_progress[prereq] = prereq_cost * 0.6
    assert target in g.research_targets()
    g._rd_cost_by_tech[target] = g.tech_cost(target)
    g.player.rd_progress[target] = g.rd_project_cost(target)
    assert target not in g.player.researched
    g._check_unlock()
    assert target not in g.player.researched
    g.player.researched.append(prereq)
    g._check_unlock()
    assert target in g.player.researched


def test_parallel_project_limit_and_dynamic_targets():
    g = enabled_game()
    targets = g.research_targets()
    assert len(targets) >= 2
    g.research(1, targets[0])
    g.research(1, targets[1])
    assert len(g.player.rd_progress) == 2
    fresh = next((tid for tid in g.techs.order
                  if tid not in g.player.rd_progress and tid not in g.player.researched), None)
    if fresh:
        with pytest.raises(ActionError):
            g.research(1, fresh)


def test_save_v5_preserves_quarter_usage_and_loads_v1_to_v4():
    g = enabled_game()
    target = "twin_well_cmos"
    g.research(g.research_budget_limit(target), target)
    saved = json.loads(json.dumps(to_dict(g)))
    assert saved["version"] == VERSION == 5
    restored = from_dict(saved)
    assert restored._q_rd_by_tech == g._q_rd_by_tech
    assert restored._rd_cost_by_tech == g._rd_cost_by_tech
    with pytest.raises(ActionError, match="投入上限"):
        restored.research(restored.player.cash + 1, target)
    for version in (1, 2, 3, 4):
        old = copy.deepcopy(saved)
        old["version"] = version
        old.pop("q_rd_by_tech", None)
        old.pop("rd_cost_by_tech", None)
        assert from_dict(old).year == g.year


def test_disabled_research_remains_instant():
    g = SemiconductorEngine(seed=9)
    g.cfg["tech_time"]["enabled"] = False
    g.tech_time_enabled = False
    g.event_defs = []
    g.pending_event = None
    g.player.cash = 5000
    assert g.research(g.tech_cost("twin_well_cmos"), "twin_well_cmos")
    assert "twin_well_cmos" in g.player.researched
    assert g._q_rd_by_tech == {}
