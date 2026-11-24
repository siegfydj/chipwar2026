"""PR-010 / R-022: multi-currency ledger, hedge, retention and the 3-month sub-steps (fx_engine.py)."""
import json

import pytest

import chipwar.engine as engine_mod
from chipwar import fx_engine as fxe
from chipwar.engine import SemiconductorEngine
from chipwar.finance import ActionError, book_equity
from chipwar.i18n import message
from chipwar.save import from_dict, to_dict


@pytest.fixture
def fx_on(monkeypatch):
    overrides = {}
    orig = engine_mod.load_json

    def patched(name):
        d = orig(name)
        if name == "config.json":
            d["fx"]["enabled"] = True
            d["fx"]["pass_through"] = 1.0       # tests check the raw mechanics; balance uses config
            d["fx"].update(overrides)
        return d

    monkeypatch.setattr(engine_mod, "load_json", patched)
    return overrides


def _game(company="tsmc", seed=3):
    g = SemiconductorEngine(seed=seed, company=company)
    g.pending_event = None
    g.pending_meeting = None
    return g


def _step(g):
    g.pending_event = None
    g.pending_meeting = None
    g.offers = []
    return g.step_quarter()


def test_off_by_default_and_on_switch(monkeypatch):
    # Owner decision 2026-11-23: off until the hedge / USD-retention UI exists (replaces default-on of 2026-11-22).
    g = _game()
    assert g.fx is None
    r = _step(g)
    assert "fx" not in r
    assert "fx" in to_dict(g) and to_dict(g)["fx"] is None
    orig = engine_mod.load_json

    def on(name):
        d = orig(name)
        if name == "config.json":
            d["fx"]["enabled"] = True
        return d
    monkeypatch.setattr(engine_mod, "load_json", on)
    g = _game()
    assert g.fx is not None and g.fx["home"] == "TWD"


def test_missing_rate_history_falls_back_to_fixed_rates(monkeypatch, tmp_path):
    from chipwar import fx as fxdata
    monkeypatch.setattr(fxdata, "DATA", tmp_path / "missing.json")
    g = _game()
    assert g.fx is None
    assert "fx" not in _step(g)


def test_home_currency_and_reference_rate(fx_on):
    g = _game("tsmc")
    assert g.fx["home"] == "TWD"
    assert 29 < g.fx["e_ref"] < 32                          # mean TWD rate 1987-2025
    assert (g.fx["hedge"], g.fx["retention"]) == (0.5, 0.2)
    k = _game("samsung")
    assert k.fx["home"] == "KRW" and k.year == 2005
    gf = _game("globalfoundries")
    assert gf.fx["home"] == "USD" and gf.fx["e_ref"] == 1.0 and gf.fx["hedge"] == 0.0


def test_cash_identity_each_quarter(fx_on):
    """Total home value moves by operating cash flow + realized + unrealized FX, exactly."""
    g = _game("tsmc")
    for _ in range(12):
        before = g.player.cash + fxe.usd_home_value(g)
        r = _step(g)
        f = r["fx"]
        after = g.player.cash + fxe.usd_home_value(g)
        cash_flow = r["revenue"] - r["penalty"]
        expect = (cash_flow * f["rate_open"] / g.fx["e_ref"] - r["opex"] - r["payroll"] - r["interest"]
                  - r["principal"] + f["fx_realized"] + f["fx_unrealized"] - r["dividend"])
        if r.get("emergency") or g.player.cash < 0:
            break
        assert after - before == pytest.approx(expect, abs=1e-6)
        assert r["net_income"] == pytest.approx(f["operating_income"] + f["fx_realized"] + f["fx_unrealized"])


def test_full_hedge_only_pays_hedge_cost(fx_on):
    g = _game("tsmc")
    fxe.set_policy(g, 1.0, 0.0)
    r = _step(g)
    f = r["fx"]
    usd = r["revenue"] - r["penalty"]
    cost = usd * f["rate_open"] / g.fx["e_ref"] * 0.004
    assert f["fx_realized"] == pytest.approx(-cost)
    assert f["fx_unrealized"] == pytest.approx(0.0)


def test_no_double_conversion(fx_on):
    """Changing only the closing rate changes only the revaluation of the USD balance."""
    g1, g2 = _game("tsmc"), _game("tsmc")
    fxe.set_policy(g1, 0.0, 0.6)
    fxe.set_policy(g2, 0.0, 0.6)
    q = fxe.rates(g1)
    bumped = dict(q, closing=q["closing"] * 1.1)
    g2.__dict__["_fx_table"] = g1.__dict__.get("_fx_table")
    orig = fxe.rates
    try:
        fxe.rates = lambda eng, *a: bumped if eng is g2 else orig(eng, *a)
        r2 = _step(g2)
    finally:
        fxe.rates = orig
    r1 = _step(g1)
    assert r1["fx"]["fx_realized"] == pytest.approx(r2["fx"]["fx_realized"])
    assert r1["fx"]["operating_income"] == pytest.approx(r2["fx"]["operating_income"])
    expect = r2["fx"]["cash_usd"] * (bumped["closing"] - q["closing"]) / g2.fx["e_ref"]
    assert r2["fx"]["fx_unrealized"] - r1["fx"]["fx_unrealized"] == pytest.approx(expect)


def test_retention_builds_usd_account_and_counts_in_equity(fx_on):
    g = _game("tsmc")
    fxe.set_policy(g, 0.0, 0.8)
    _step(g)
    assert g.fx["cash_usd"] > 0
    eq = book_equity(g)
    assert eq == pytest.approx(g.player.cash + sum(f.book_value for f in g.player.fabs) - g.player.debt
                               + fxe.usd_home_value(g))


def test_emergency_conversion_avoids_false_default(fx_on):
    g = _game("tsmc")
    g.fx["cash_usd"] = 500.0
    g.player.cash = -1.0
    r = _step(g)
    assert g.player.cash >= -1e-9
    assert r["fx"]["emergency_usd_sold"] > 0


def test_capex_draws_usd_first(fx_on):
    g = _game("tsmc")
    g.fx["cash_usd"] = 30.0
    node = g.player.best_node
    cost = g.fab_cost(node)
    cash0 = g.player.cash
    g.player.cash += cost              # make sure the check passes
    g.build_fab(node)
    paid_home = cash0 + cost - g.player.cash
    assert g.fx["cash_usd"] == pytest.approx(max(0.0, 30.0 - cost / fxe.ratio_now(g)))
    assert paid_home == pytest.approx(cost - (30.0 - g.fx["cash_usd"]) * fxe.ratio_now(g))


def test_policy_validation(fx_on):
    g = _game("tsmc")
    for bad in ((0.3, 0.2), (0.5, 0.9), (0.5, 0.3), (0.5, -0.2)):
        with pytest.raises(ActionError):
            fxe.set_policy(g, *bad)
    fxe.set_policy(g, 1.0, 0.8)
    with pytest.raises(ActionError):
        fxe.set_policy(_game("globalfoundries"), 0.5, 0.2)


def test_convert_usd(fx_on):
    g = _game("tsmc")
    g.fx["cash_usd"] = 10.0
    cash = g.player.cash
    got = fxe.convert_usd(g, 4.0)
    assert g.fx["cash_usd"] == pytest.approx(6.0)
    assert g.player.cash - cash == pytest.approx(got) == pytest.approx(4.0 * fxe.ratio_now(g))
    with pytest.raises(ActionError):
        fxe.convert_usd(g, 7.0)


def test_twd_appreciation_hurts_tsmc_revenue(fx_on):
    """1987 vs 1989: TWD rose from 35 to 26 per USD; the same USD revenue buys less TWD."""
    g = _game("tsmc")
    fxe.set_policy(g, 0.0, 0.0)
    start = fxe.ratio_now(g)
    g.year, g.quarter = 1989, 2
    assert start > 1.1 and fxe.ratio_now(g) / start < 0.8


def test_save_round_trip_and_old_save(fx_on):
    g = _game("tsmc")
    fxe.set_policy(g, 1.0, 0.4)
    _step(g)
    d = json.loads(json.dumps(to_dict(g)))
    assert d["version"] >= 8             # v8 introduced the ledger; later versions only add keys
    g2 = from_dict(d)
    assert g2.fx == g.fx
    assert fxe.table(g2).rate("TWD", 2029, 3) == fxe.table(g).rate("TWD", 2029, 3)
    d.pop("fx")
    d["version"] = 7
    g3 = from_dict(d)                  # v7 save loaded with fx on: fresh ledger, default policy
    assert g3.fx is not None and g3.fx["cash_usd"] == 0.0


def test_fx_off_ignores_saved_ledger(fx_on):
    g = _game("tsmc")
    d = json.loads(json.dumps(to_dict(g)))
    fx_on["enabled"] = False
    assert from_dict(d).fx is None


def test_same_seed_same_game(fx_on):
    a, b = _game("tsmc", seed=11), _game("tsmc", seed=11)
    for _ in range(6):
        ra, rb = _step(a), _step(b)
    assert ra["fx"] == rb["fx"] and a.player.cash == b.player.cash


def test_log_line_is_translated():
    zh = "匯率 TWD 35.30→34.68：已實現匯兌損益 -0.1 億，未實現 +0.0 億"
    assert message(zh, "en").startswith("FX TWD 35.30→34.68: realized FX gain/loss -0.1")


def test_webapi_actions(fx_on):
    from chipwar import webapi
    webapi.G = _game("tsmc")
    s = json.loads(webapi.set_fx_policy(1.0, 0.4))
    assert s["ok"] and s["state"]["fx"]["hedge"] == 1.0 and s["state"]["fx"]["retention"] == 0.4
    bad = json.loads(webapi.set_fx_policy(0.3, 0.0))
    assert not bad["ok"] and bad["error_code"] == "fx_hedge_ratio"
    webapi.G.fx["cash_usd"] = 5.0
    c = json.loads(webapi.convert_usd(2.0))
    assert c["ok"] and c["state"]["fx"]["cash_usd"] == 3.0


def test_webapi_state_has_no_fx_when_off(monkeypatch, tmp_path):
    from chipwar import fx as fxdata
    from chipwar import webapi
    monkeypatch.setattr(fxdata, "DATA", tmp_path / "missing.json")
    webapi.G = _game("tsmc")
    assert "fx" not in webapi.state()


def test_auto_treasury_sells_excess_and_keeps_capex_reserve(fx_on):
    g = _game("tsmc")
    for _ in range(4):
        _step(g)
    g.fx["cash_usd"] = 1000.0
    cost = g.fab_cost(g.player.best_node)
    d = fxe.auto_treasury(g, cost)
    if d["runway"] >= 2:
        assert g.fx["cash_usd"] == pytest.approx(cost / fxe.ratio_now(g))
    assert d["hedge"] in fxe.HEDGE_STEPS
    fxe.auto_treasury(g, 0.0)
    assert g.fx["cash_usd"] == pytest.approx(0.0) and g.fx["retention"] == 0.0


def test_usd_opex_share_identity(fx_on):
    fx_on["usd_opex_share"] = 0.5
    g = _game("tsmc")
    fxe.set_policy(g, 0.0, 0.0)
    before = g.player.cash
    r = _step(g)
    f = r["fx"]
    assert r["net_income"] == pytest.approx(f["operating_income"] + f["fx_realized"] + f["fx_unrealized"])
    assert g.player.cash != before


def test_pass_through_damps_rates(fx_on):
    g = _game("tsmc")
    full = fxe.rates(g)["opening"]
    fx_on["pass_through"] = 0.5
    g2 = _game("tsmc")
    half = fxe.rates(g2)["opening"]
    e = g2.fx["e_ref"]
    assert half == pytest.approx(e * (full / e) ** 0.5)
