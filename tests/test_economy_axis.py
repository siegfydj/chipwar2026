"""R-030 step 4b: the economy axis (FX monthly noise, wafer demand and price noise around history)."""
import json
import math

import pytest

import chipwar.engine as engine_mod
from chipwar import fx as fxdata, fx_engine as fxe, market as mkt, scenario
from chipwar.engine import SemiconductorEngine, load_json
from chipwar.finance import ActionError
from chipwar.save import from_dict, to_dict

CFG = load_json("config.json")
BASE, END = CFG["start_year"], CFG["end_year"]
LEVEL = CFG["history_offset"]
START = {c["id"]: c["start_year"] for c in load_json("companies.json")}


@pytest.fixture
def fx_on(monkeypatch):
    orig = engine_mod.load_json

    def patched(name):
        d = orig(name)
        if name == "config.json":
            d["fx"]["enabled"] = True
        return d
    monkeypatch.setattr(engine_mod, "load_json", patched)


def test_offset_none_has_no_economy_axis_and_no_multiplier():
    g = SemiconductorEngine(seed=1)
    assert "economy" not in g.world.axes and not g._econ
    assert g.econ_mult("demand") == g.econ_mult("price") == 1.0


@pytest.mark.parametrize("level", ["small", "mid", "big"])
@pytest.mark.parametrize("company", ["tsmc", "globalfoundries", "intel_foundry"])
def test_market_noise_stays_inside_the_level_and_starts_at_one(company, level):
    V = LEVEL[level]["value_pct"]
    start_t = (START[company] - BASE) * 4
    signs = set()
    for seed in range(10):
        g = SemiconductorEngine(seed=seed, company=company, offset=level)
        for name in scenario.ECONOMY_SERIES:
            s = g._econ[name]
            assert len(s) == (END - BASE) * 4 + 4
            assert all(v == 1.0 for v in s[:start_t + 1])                  # history and the opening quarter
            assert all(1 - V - 1e-12 <= v <= 1 + V + 1e-12 for v in s)
            signs |= {v > 1 for v in s[start_t + 1:]}
    assert signs == {True, False}


def test_demand_and_price_follow_the_multiplier():
    node = "0.18um"
    plain = SemiconductorEngine(seed=5, offset="mid")
    plain.year, plain.quarter = 2000, 2
    m_d, m_p = plain.econ_mult("demand"), plain.econ_mult("price")
    econ, plain._econ = plain._econ, {}
    d0, p0 = mkt.node_demand(plain, node), plain.wafer_price(node)
    plain._econ = econ
    assert mkt.node_demand(plain, node) == pytest.approx(d0 * m_d)
    assert plain.wafer_price(node) == pytest.approx(p0 * m_p)
    assert (m_d, m_p) != (1.0, 1.0)


@pytest.mark.parametrize("level", ["small", "mid", "big"])
def test_fx_noise_stays_inside_the_level_and_leaves_history_before_the_start(level, fx_on):
    V = LEVEL[level]["value_pct"]
    raw = fxdata.FxTable(seed=0)
    signs = set()
    for seed in range(4):
        g = SemiconductorEngine(seed=seed, company="umc", offset=level)
        t = fxe.table(g)
        for ccy in ("TWD", "KRW", "JPY", "EUR", "DEM"):
            for m, (a, e) in raw.hist[ccy].items():
                r = t.hist[ccy][m][0] / a
                if m <= f"{START['umc']}-01":
                    assert r == 1.0
                else:
                    assert 1 / (1 + V) - 1e-9 <= r <= 1 + V + 1e-9, (ccy, m)
                    assert t.hist[ccy][m][1] / e == pytest.approx(r)
                    signs.add(r > 1)
    assert signs == {True, False}


def test_fx_noise_size_follows_the_level(fx_on):
    def spread(level):
        devs = []
        for seed in range(4):
            t = fxe.table(SemiconductorEngine(seed=seed, offset=level))
            raw = fxdata.FxTable(seed=0)
            devs += [abs(math.log(t.hist["TWD"][m][0] / a)) for m, (a, _) in raw.hist["TWD"].items() if m > "1988-01"]
        return sum(devs) / len(devs)
    assert spread("small") < spread("mid") < spread("big")


def test_fx_is_unchanged_without_the_axis_or_with_fx_off(fx_on):
    g = SemiconductorEngine(seed=3)
    assert fxe.table(g).hist == fxdata.FxTable(seed=g.fx["seed"]).hist
    assert SemiconductorEngine(seed=3, offset="mid").fx is not None


def test_fx_off_ignores_the_noise():
    g = SemiconductorEngine(seed=3, offset="mid")
    assert g.fx is None                                                     # fx.enabled is false by default


def test_same_seed_same_series_and_a_save_rebuilds_them(fx_on):
    a = SemiconductorEngine(seed=8, offset="mid")
    for _ in range(3):
        a.pending_event = None
        a.pending_meeting = None
        a.step_quarter()
    assert a._econ == SemiconductorEngine(seed=8, offset="mid")._econ
    assert a._econ != SemiconductorEngine(seed=9, offset="mid")._econ
    h = from_dict(json.loads(json.dumps(to_dict(a))))
    assert h.world.axes["economy"] == a.world.axes["economy"]
    assert h._econ == a._econ
    assert fxe.table(h).hist == fxe.table(a).hist


@pytest.mark.parametrize("bad", [
    [], {"fx": {}}, {"fx": {"coef": 1, "theta": 0.1, "cap": 0.1}},
    {"fx": {"coef": 1, "theta": 0.1, "cap": 0.5}, "market": {"theta": 0.25, "sigma": 0.035, "cap": 0.1}},
    {"fx": {"coef": 1, "theta": 2, "cap": 0.1}, "market": {"theta": 0.25, "sigma": 0.035, "cap": 0.1}},
    {"fx": {"coef": True, "theta": 0.1, "cap": 0.1}, "market": {"theta": 0.25, "sigma": 0.035, "cap": 0.1}},
])
def test_a_malformed_economy_axis_is_rejected_on_load(bad):
    d = to_dict(SemiconductorEngine(seed=3, offset="mid"))
    d = {**d, "world": {**d["world"], "axes": {**d["world"]["axes"], "economy": bad}}}
    with pytest.raises(ActionError) as exc:
        from_dict(d)
    assert exc.value.code == "save_invalid"


def test_the_economy_axis_never_touches_the_engine_rng():
    a, b = SemiconductorEngine(seed=7, offset="mid"), SemiconductorEngine(seed=7, offset="mid")
    scenario.market_noise(b.world, 0, 175)
    assert a.rng.getstate() == b.rng.getstate()


@pytest.mark.parametrize("level", ["mid", "big"])
def test_a_game_with_fx_on_runs_at_the_moved_rates(level, fx_on):
    import tools.simulate as sim
    g = SemiconductorEngine(seed=2, company="umc", offset=level)
    for _ in range(40):
        g.player.cash = max(g.player.cash, 2000)
        while g.pending_event:
            sim._resolve_event(g)
        if g.pending_meeting:
            g.auto_meeting()
        g.step_quarter()
    assert g.fx["last"] is not None
