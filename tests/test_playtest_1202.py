"""Playtest feedback 2026-12-02: build an older researched node, readable event effects,
R&D-cost event effects gated behind config.event_rd_effects (default off)."""
import json

from chipwar import events as ev
from chipwar import webapi as w


def j(s):
    return json.loads(s)


def _fresh(seed=3):
    j(w.new_game(seed, "zh"))
    g = w.G
    g.pending_event = None
    return g


def test_build_options_list_every_researched_node_and_build_accepts_an_older_one():
    g = _fresh()
    g.player.unlocked_nodes += ["1.5um", "1um"]
    g.player.researched += ["1.5um", "1um"]
    g.player.cash = 10_000
    st = w.state()
    nodes = [o["node"] for o in st["build"]["options"]]
    assert nodes == ["1um", "1.5um", "2um"]
    assert st["build"]["options"][0]["best"] and not st["build"]["options"][1]["has_fab"]
    r = j(w.build_fab("1.5um"))
    assert r["ok"], r["error"]
    assert g.player.fabs[-1].node == "1.5um"
    assert all(o["has_fab"] in (True, False) for o in r["state"]["offers"])
    r = j(w.build_fab())                       # default stays the leading node
    assert r["ok"] and g.player.fabs[-1].node == "1um"


def test_event_effect_summary_shows_non_cash_effects():
    g = _fresh()
    e = next(x for x in g.event_defs if x["id"] == "euv_mass_production")
    a, b = (w.effect_summary(g, c.get("effects")) for c in e["choices"])
    assert {"text": "全廠良率 +12%", "good": True} in a
    assert not any("資金" in x["text"] for x in a)          # cash is already in the label
    assert b and not b[0]["good"]
    assert not any("研發成本" in x["text"] for x in a)       # gated off by default


def test_rd_cost_effects_are_off_by_default_and_cut_cost_when_on():
    g = _fresh()
    eff = [{"path": "company.rd_cost_mult", "op": "mul", "value": 0.8, "duration": 4}]
    tid = g.suggested_target()
    base = g.tech_cost(tid)
    ev.apply_effects(g, eff, "t")
    assert g.tech_cost(tid) == base and not g.modifiers
    g.cfg["event_rd_effects"]["enabled"] = True
    ev.apply_effects(g, eff, "t")
    assert abs(g.tech_cost(tid) - base * 0.8) < 1e-9
    assert any("研發成本 -20%（4 季）" == x["text"] for x in w.effect_summary(g, eff))
