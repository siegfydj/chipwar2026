import json

import pytest

from chipwar import SemiconductorEngine
from chipwar import competitors as comp
from chipwar import events as ev
from chipwar import save
from chipwar import traits as tr
from chipwar.engine import DATA_DIR
from chipwar.lint import lint as lint_events
from chipwar.traits import lint as lint_traits


def game(company, seed=0):
    g = SemiconductorEngine(seed=seed, company=company)
    g.event_defs = []
    g.pending_event = None
    return g


def advance_to(g, year):
    while g.year < year:
        g.player.cash = max(g.player.cash, 10**6)
        g.pending_event = None
        g.step_quarter()


def test_tsmc_has_no_traits():
    assert game("tsmc").player.traits == []


def test_smic_cannot_research_euv_after_2019():
    g = game("smic")
    g.player.researched = [t for t in g.techs.order]          # everything but pretend EUV is missing
    g.player.researched.remove("euv_litho")
    g.year = 2018
    assert "euv_litho" in g.research_targets()
    g.year = 2020
    assert "euv_litho" not in g.research_targets()


def test_smic_loses_us_clients_from_2021():
    g = game("smic")
    g.year = 2020
    assert not tr.client_banned(g, "Apple")
    g.year = 2021
    assert tr.client_banned(g, "Apple") and not tr.client_banned(g, "MediaTek")
    assert all(c["name"] != "NVIDIA" for c in g._client_pool("7nm"))


def test_smic_sanction_discount_lowers_price():
    g = game("smic")
    g.year = 2020
    p0 = g.wafer_price("0.35um")
    g.year = 2021
    assert g.wafer_price("0.35um") < p0 * 0.95


def test_samsung_wary_clients_and_slow_trust():
    g = game("samsung")
    assert tr.client_keep_prob(g, "Apple") < 1.0
    assert tr.client_keep_prob(g, "Texas Instruments") == 1.0
    assert tr.mult(g, "trust_gain_mult") < 1.0


def test_samsung_memory_cycle_cash_shock():
    g = game("samsung")
    for t in g.player.traits:
        if t["type"] == "cash_shock":
            t["chance"], t["frac"] = 1.0, [-0.5, -0.5]
    g.player.cash = 1000
    tr.quarter_start(g)
    assert g.player.cash == pytest.approx(500)


def test_intel_opex_debt_and_wariness():
    g = game("intel_foundry")
    assert tr.mult(g, "opex_mult") > 1.5
    assert g.player.debt >= 3000
    assert tr.client_keep_prob(g, "Apple") < 1.0
    g.year = 2027
    assert tr.client_keep_prob(g, "Apple") == 1.0          # wariness ends after 2026


def test_gf_starts_with_debt_and_legacy_opex():
    g = game("globalfoundries")
    assert g.player.debt >= 1500
    assert tr.mult(g, "opex_mult") > 1.0
    g.year = 2015
    assert tr.mult(g, "opex_mult") == 1.0


def test_umc_rd_cost_mult_only_for_newer_techs():
    g = game("umc")
    t = game("tsmc")
    g.year = t.year = 2010
    assert g.tech_cost("28nm") > t.tech_cost("28nm") * 1.5
    assert g.tech_cost("0.25um") == pytest.approx(t.tech_cost("0.25um"))


def test_share_mult_weakens_competition():
    g, t = game("samsung"), game("tsmc")
    g.player.trust = t.player.trust = 50
    assert comp.player_strength(g) < comp.player_strength(t)


def test_gf_2018_decision_event_bans_7nm():
    g = SemiconductorEngine(seed=0, company="globalfoundries")
    e = next(x for x in g.event_defs if x["id"] == "gf_7nm_decision")
    g.pending_event = e
    g.resolve_event(1)                                       # abandon 7nm
    assert "7nm" in tr.banned_techs(g)
    assert "gf_7nm_decision" not in [x["id"] for x in g.event_defs if ev.is_eligible(game("tsmc"), x)]


def test_rival_specific_events_skip_the_player_company():
    g = SemiconductorEngine(seed=0, company="globalfoundries")
    e = next(x for x in g.event_defs if x["id"] == "gf_drop_7nm")
    g.year, g.quarter = 2018, 3
    assert not ev.is_eligible(g, e)


def test_traits_survive_save_load_including_event_added():
    g = game("globalfoundries")
    tr.add(g, {"type": "tech_ban", "techs": ["7nm"]})
    g2 = save.from_dict(save.to_dict(g))
    assert g2.player.traits == g.player.traits


def test_lint_rejects_bad_traits_and_accepts_shipped_data():
    errs = lint_traits([{"type": "nope"}, {"type": "tech_ban", "techs": ["warp_drive"]},
                        {"type": "client_wary", "clients": ["Nobody"], "value": 2}],
                       {"euv_litho"}, {"Apple"}, "x")
    assert len(errs) >= 3
    events = json.loads((DATA_DIR / "events.json").read_text(encoding="utf-8"))
    errors, _ = lint_events(events)
    assert errors == []
