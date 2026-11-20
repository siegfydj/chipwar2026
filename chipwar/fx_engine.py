"""Multi-currency ledger, hedging and the 3-month sub-steps of a quarter (PR-010, R-022).

Off by default (config "fx.enabled" = false): then eng.fx is None, nothing here runs and the engine is
bit-identical to the single-currency game. Spec: docs/design/HISTORY_MODE_FX.md §2, §5 (Gemini final
spec of 2026-11-20, owner decisions of 2026-11-20).

Money model
-----------
All game money stays in the existing units (億, calibrated in NT$ at a constant rate). With fx on:

* co.cash is the HOME-currency account, measured in game units at today's prices.
* eng.fx["cash_usd"] is the USD account, measured in game units at the company's reference rate
  e_ref (reference_rate(): the mean rate over the company's historical years, so that the currency
  is neutral over a full historical run). Its home value at rate E is cash_usd * E / e_ref.
* Revenue (contracts, spot) and penalties are USD-priced; opex, payroll, interest and principal are
  home-currency costs; fab equipment is USD-priced and paid from the USD account first.
* Rates are units of home currency per 1 USD (fx.py). For a USD-home company every rate is 1, so
  nothing changes, and hedge / retention are forced to 0.

Quarter close (three monthly sub-steps m = 1..3, E0 = opening rate, Em = month average, E3 = closing):

    R_m = (revenue - penalty) / 3,  C_m = (opex + payroll + interest + principal) / 3
    F   = E0 * (1 - hedge_cost_per_quarter)                    # forward rate locked for the quarter
    home += hedge * R_m * F/e_ref + (1-hedge)(1-ret) * R_m * Em/e_ref - C_m
    usd  += (1-hedge) * ret * R_m
    if home < 0 and usd > 0: sell USD at Em * (1 - emergency_spread) to cover the gap

    operating income = (revenue - penalty) * E0/e_ref - opex - payroll - interest - rd - depreciation
    realized FX      = sum of (rate received - E0) on every USD converted this quarter
    unrealized FX    = usd_end * (E3 - E0) / e_ref
    net income       = operating income + realized FX + unrealized FX

Loans stay in the home currency (owner decision 4); historical USD debt is a later step.
"""
from __future__ import annotations

import math
import random
from typing import Optional

from . import fx as fxdata

HEDGE_STEPS = (0.0, 0.5, 1.0)
RETENTION_STEP = 0.2
BOT_HEDGE, BOT_RETENTION = 0.5, 0.2   # owner decision 5; also the starting policy for players

HOME_CCY = {"tsmc": "TWD", "umc": "TWD", "startup": "TWD", "chartered": "SGD", "samsung": "KRW",
            "smic": "CNY", "globalfoundries": "USD", "intel_foundry": "USD"}


def settings(eng) -> dict:
    return eng.cfg.get("fx") or {}


def enabled(eng) -> bool:
    return bool(settings(eng).get("enabled", False))


def home_ccy(eng) -> str:
    cdef = eng.companies.get(eng.company, {})
    return cdef.get("home_ccy") or HOME_CCY.get(eng.company, "USD")


def table(eng) -> fxdata.FxTable:
    t = getattr(eng, "_fx_table", None)
    if t is None or t.seed != eng.fx["seed"]:
        s = settings(eng)
        cfg = {k: s[k] for k in ("monthly_cap", "ou_theta", "anchor_years", "sigma_years") if k in s}
        t = fxdata.FxTable(seed=eng.fx["seed"], end_year=eng.cfg["end_year"], cfg=cfg)
        eng._fx_table = t
    return t


def init_state(eng, seed: Optional[int] = None) -> Optional[dict]:
    eng.fx = None
    if not enabled(eng):
        return None
    if seed is None:
        seed = random.SystemRandom().randrange(2 ** 31)   # never draws from eng.rng
    ccy = home_ccy(eng)
    usd_home = ccy == "USD"
    eng.fx = {"home": ccy, "seed": int(seed), "e_ref": 1.0, "cash_usd": 0.0,
              "hedge": 0.0 if usd_home else BOT_HEDGE, "retention": 0.0 if usd_home else BOT_RETENTION,
              "last": None}
    eng.fx["e_ref"] = reference_rate(eng)
    return eng.fx


def reference_rate(eng) -> float:
    """The rate the game's money is calibrated at (spec §2.3): the geometric mean of the monthly
    averages from the company's start year to the last historical year. At this rate a USD-priced
    amount is worth exactly what it was worth in the single-currency game, so over a whole
    historical run the currency is neither a systematic bonus nor a systematic penalty."""
    ccy = eng.fx["home"]
    if ccy == "USD":
        return 1.0
    t = table(eng)
    last = int(t.last_hist[:4])
    y0 = min(eng.year, last)
    logs = [math.log(t.rate(ccy, y, m)) for y in range(y0, last + 1) for m in range(1, 13)]
    return math.exp(sum(logs) / len(logs))


def restore(eng, saved: Optional[dict]):
    """Load-time: keep a saved fx state when fx is on; start fresh when the switch changed."""
    if enabled(eng) and isinstance(saved, dict):
        eng.fx = dict(saved)
        eng._fx_table = None
    elif enabled(eng):
        init_state(eng)
    else:
        eng.fx = None


def rates(eng, year: Optional[int] = None, quarter: Optional[int] = None) -> dict:
    ccy = eng.fx["home"]
    if ccy == "USD":
        return {"opening": 1.0, "monthly": [1.0, 1.0, 1.0], "closing": 1.0}
    return table(eng).quarter(ccy, year or eng.year, quarter or eng.quarter)


def ratio_now(eng) -> float:
    """Home-currency cost of 1 game unit of USD at this quarter's opening rate."""
    return rates(eng)["opening"] / eng.fx["e_ref"]


def usd_home_value(eng) -> float:
    if eng.fx is None:
        return 0.0
    return eng.fx["cash_usd"] * ratio_now(eng)


def available_cash(eng) -> float:
    """Home cash plus the home value of the USD account (what a USD-priced purchase can draw on)."""
    return eng.player.cash + usd_home_value(eng)


def fab_cost(eng, base_cost: float) -> float:
    return base_cost * ratio_now(eng) if eng.fx is not None else base_cost


def pay_capex(eng, cost_home: float):
    """Pay a USD-priced purchase (given in home units at today's rate): USD account first."""
    r = ratio_now(eng)
    usd_need = cost_home / r
    use = min(eng.fx["cash_usd"], usd_need)
    eng.fx["cash_usd"] -= use
    eng.player.cash -= cost_home - use * r


def set_policy(eng, hedge: float, retention: float):
    from .finance import ActionError
    if eng.fx is None:
        raise ActionError("fx_disabled", {})
    if eng.fx["home"] == "USD":
        raise ActionError("fx_usd_home", {})
    hedge, retention = float(hedge), float(retention)
    cap = float(settings(eng).get("max_usd_retention_ratio", 0.8))
    if not any(abs(hedge - h) < 1e-9 for h in HEDGE_STEPS):
        raise ActionError("fx_hedge_ratio", {"value": hedge})
    steps = round(retention / RETENTION_STEP)
    if retention < -1e-9 or retention > cap + 1e-9 or abs(steps * RETENTION_STEP - retention) > 1e-9:
        raise ActionError("fx_retention_ratio", {"value": retention, "max": cap})
    eng.fx["hedge"], eng.fx["retention"] = hedge, round(steps * RETENTION_STEP, 10)


def convert_usd(eng, amount_usd: float) -> float:
    """Sell `amount_usd` (game units at e_ref) from the USD account at this quarter's opening rate.
    Returns the home cash received. Gains or losses against the opening rate are zero by construction."""
    from .finance import ActionError
    if eng.fx is None:
        raise ActionError("fx_disabled", {})
    amount_usd = float(amount_usd)
    if not 0 < amount_usd <= eng.fx["cash_usd"] + 1e-9:
        raise ActionError("fx_convert_amount", {"value": amount_usd, "available": eng.fx["cash_usd"]})
    amount_usd = min(amount_usd, eng.fx["cash_usd"])
    got = amount_usd * ratio_now(eng)
    eng.fx["cash_usd"] -= amount_usd
    eng.player.cash += got
    return got


def settle_quarter(eng, usd_revenue: float, home_costs: float, op_costs_pnl: float) -> dict:
    """Run the three monthly sub-steps and the quarter-end revaluation.

    usd_revenue: revenue - penalty (USD-priced, game units at e_ref)
    home_costs:  opex + payroll + interest + principal (cash out, home currency)
    op_costs_pnl: opex + payroll + interest + rd + depreciation (P&L costs, home currency)
    Updates co.cash and the USD account; returns the figures for the quarterly report.
    """
    st, co, s = eng.fx, eng.player, settings(eng)
    q = rates(eng)
    e0, e3, eref = q["opening"], q["closing"], st["e_ref"]
    phi = float(s.get("hedge_cost_per_quarter", 0.004))
    spread = float(s.get("emergency_spread", 0.002))
    a, b = st["hedge"], st["retention"]
    if st["home"] == "USD":
        a = b = 0.0
    fwd = e0 * (1 - phi)
    r_m, c_m = usd_revenue / 3.0, home_costs / 3.0
    realized = emergency = 0.0
    months = []
    for em in q["monthly"]:
        hedged = a * r_m
        spot = (1 - a) * (1 - b) * r_m
        kept = (1 - a) * b * r_m
        co.cash += hedged * fwd / eref + spot * em / eref - c_m
        st["cash_usd"] += kept
        realized += hedged * (fwd - e0) / eref + spot * (em - e0) / eref
        sold = 0.0
        if co.cash < 0 and st["cash_usd"] > 0:
            rate = em * (1 - spread)
            sold = min(st["cash_usd"], -co.cash * eref / rate)
            st["cash_usd"] -= sold
            co.cash += sold * rate / eref
            realized += sold * (rate - e0) / eref
            emergency += sold
        months.append({"rate": em, "hedged": hedged, "spot": spot, "kept": kept, "sold": sold})
    unrealized = st["cash_usd"] * (e3 - e0) / eref
    operating = usd_revenue * e0 / eref - op_costs_pnl
    out = {"home": st["home"], "rate_open": e0, "rate_close": e3, "rate_months": q["monthly"],
           "hedge": a, "retention": b, "operating_income": operating, "fx_realized": realized,
           "fx_unrealized": unrealized, "net_income": operating + realized + unrealized,
           "cash_usd": st["cash_usd"], "cash_usd_home": st["cash_usd"] * e3 / eref,
           "emergency_usd_sold": emergency, "months": months}
    st["last"] = {k: v for k, v in out.items() if k != "months"}
    return out
