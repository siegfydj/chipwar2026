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
    """On when the config says so and the rate history is present (the web page may not have it)."""
    return bool(settings(eng).get("enabled", False)) and data_available()


def data_available() -> bool:
    return fxdata.DATA.is_file()


def home_ccy(eng) -> str:
    cdef = eng.companies.get(eng.company, {})
    return cdef.get("home_ccy") or HOME_CCY.get(eng.company, "USD")


def table(eng) -> fxdata.FxTable:
    t = getattr(eng, "_fx_table", None)
    if t is None or t.seed != eng.fx["seed"]:
        s = settings(eng)
        cfg = {k: s[k] for k in ("monthly_cap", "ou_theta", "anchor_years", "sigma_years") if k in s}
        t = fxdata.FxTable(seed=eng.fx["seed"], end_year=eng.cfg["end_year"], cfg=cfg)
        world = getattr(eng, "world", None)
        if world is not None:               # R-030 economy axis: monthly noise around history (none at offset "none")
            from . import scenario
            scenario.apply_fx_noise(t, world, getattr(eng, "_start_year", eng.cfg["start_year"]))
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
    q = table(eng).quarter(ccy, year or eng.year, quarter or eng.quarter)
    if pass_through(eng) == 1.0:
        return q
    damp = lambda r: game_rate(eng, r)   # noqa: E731
    return {"opening": damp(q["opening"]), "monthly": [damp(x) for x in q["monthly"]], "closing": damp(q["closing"])}


def pass_through(eng) -> float:
    return float(settings(eng).get("pass_through", 1.0))


def game_rate(eng, market_rate: float) -> float:
    """The rate the game uses: only a share k (pass_through) of the market's move away from e_ref (log scale)."""
    k, eref = pass_through(eng), eng.fx["e_ref"]
    return market_rate if k == 1.0 else eref * (market_rate / eref) ** k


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


def usd_opex_share(eng) -> float:
    """Share of operating cost priced in USD (materials, gases, spare parts): a natural hedge."""
    if eng.fx is None or eng.fx["home"] == "USD":
        return 0.0
    return float(settings(eng).get("usd_opex_share", 0.0))


def settle_quarter(eng, usd_revenue: float, home_costs: float, op_costs_pnl: float,
                   usd_costs: float = 0.0) -> dict:
    """Run the three monthly sub-steps and the quarter-end revaluation.

    usd_revenue: revenue - penalty (USD-priced, game units at e_ref)
    home_costs:  opex + payroll + interest + principal (cash out, home currency)
    op_costs_pnl: opex + payroll + interest + rd + depreciation (P&L costs, home currency)
    usd_costs:   USD-priced operating costs (game units at e_ref), bought each month at the month rate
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
    r_m, c_m, u_m = usd_revenue / 3.0, home_costs / 3.0, usd_costs / 3.0
    realized = emergency = 0.0
    months = []
    for em in q["monthly"]:
        hedged = a * r_m
        spot = (1 - a) * (1 - b) * r_m
        kept = (1 - a) * b * r_m
        co.cash += hedged * fwd / eref + spot * em / eref - c_m - u_m * em / eref
        st["cash_usd"] += kept
        realized += hedged * (fwd - e0) / eref + spot * (em - e0) / eref - u_m * (em - e0) / eref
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
    operating = (usd_revenue - usd_costs) * e0 / eref - op_costs_pnl
    out = {"home": st["home"], "rate_open": e0, "rate_close": e3, "rate_months": q["monthly"],
           "hedge": a, "retention": b, "operating_income": operating, "fx_realized": realized,
           "fx_unrealized": unrealized, "net_income": operating + realized + unrealized,
           "cash_usd": st["cash_usd"], "cash_usd_home": st["cash_usd"] * e3 / eref,
           "emergency_usd_sold": emergency, "months": months}
    st["last"] = {k: v for k, v in out.items() if k != "months"}
    return out


# ---------- bot treasury (adaptive, uses only rates already known at the start of the quarter) ----------

def _known_avgs(eng, months: int) -> list:
    """Monthly averages of the `months` months before this quarter (nothing from the future)."""
    t, ccy = table(eng), eng.fx["home"]
    y, m = fxdata.quarter_months(eng.year, eng.quarter)[0]
    out = []
    for _ in range(months):
        y, m = fxdata.prev_month(y, m)
        try:
            out.append(game_rate(eng, t.rate(ccy, y, m)))
        except KeyError:
            break
    return out


def treasury_view(eng) -> dict:
    """What a treasurer sees: cash runway, where the rate sits against its known history, and trend."""
    co = eng.player
    last = eng.history[-4:]
    burn = (sum(h["opex"] + h["payroll"] + h["interest"] + h["principal"] for h in last) / len(last)
            if last else 0.0)
    runway = co.cash / burn if burn > 1e-9 else float("inf")
    e0 = rates(eng)["opening"]
    long_ = _known_avgs(eng, 60)
    short = _known_avgs(eng, 6)
    if eng.fx["home"] == "USD" or len(long_) < 6:
        value = trend = 0.0
    else:
        mean = math.exp(sum(math.log(x) for x in long_) / len(long_))
        value = math.log(e0 / mean)              # > 0: USD dear vs the last 5 years (good time to sell USD)
        trend = math.log(e0 / short[-1])         # > 0: USD has been strengthening over the last 6 months
    # quarterly rate risk the company actually carries (game rates), vs the price of hedging it
    sigma = 0.0 if eng.fx["home"] == "USD" else table(eng)._params(eng.fx["home"])[1]
    risk = pass_through(eng) * sigma * math.sqrt(3)
    return {"burn": burn, "runway": runway, "value": value, "trend": trend, "e0": e0, "risk": risk}


def auto_treasury(eng, capex_plan: float = 0.0) -> dict:
    """Bot / auto-pilot treasury, run once at the start of a quarter. Decides:

    * USD to keep: enough to pay `capex_plan` (a USD-priced fab the bot means to build soon, in home
      units at today's rate); nothing extra when the home cash runway is short.
    * Conversion: sell any USD above that reserve now; sell into the reserve too when runway < 2 quarters.
    * Retention: only when a fab is planned, cash is not tight and USD is cheap (more than one quarter's
      rate risk below its 5-year mean): then buy the capex currency while it is cheap. Otherwise 0, since
      parking revenue in USD starves the home cash that pays wages and interest.
    * Hedge: 100% when USD is dear (lock a good rate) or cash is tight; 0% when USD is cheap and already
      recovering (let the conversion float up); otherwise 50% only if the quarter's rate risk is more
      than twice the hedge cost, else 0% (with a small pass_through the risk is not worth paying for).
    Returns the decision for logging and tests. No-op (empty dict) when fx is off or home is USD.
    """
    if eng.fx is None or eng.fx["home"] == "USD":
        return {}
    st, co = eng.fx, eng.player
    v = treasury_view(eng)
    r = ratio_now(eng)
    tight = v["runway"] < 2.0
    reserve_usd = 0.0 if tight else max(0.0, capex_plan) / r
    sold = 0.0
    excess = st["cash_usd"] - reserve_usd
    if excess > 1e-9:
        sold = excess
        convert_usd(eng, excess)
    if co.cash < 0 and st["cash_usd"] > 1e-9:
        sold += st["cash_usd"]
        convert_usd(eng, st["cash_usd"])
    phi = float(settings(eng).get("hedge_cost_per_quarter", 0.004))
    band = max(0.01, v["risk"])                      # what counts as "dear" / "cheap" scales with the risk
    if tight or v["value"] > band:
        hedge = 1.0                                  # lock a good rate, or protect thin cash
    elif v["value"] < -band and v["trend"] > 0:
        hedge = 0.0                                  # USD cheap and recovering: let it float up
    else:
        hedge = 0.5 if v["risk"] > 2 * phi else 0.0  # neutral: hedge only when the risk outweighs the cost
    cap = float(settings(eng).get("max_usd_retention_ratio", 0.8))
    if tight or capex_plan <= 0 or st["cash_usd"] >= reserve_usd - 1e-9 or v["value"] > -band:
        ret = 0.0
    else:
        need = reserve_usd - st["cash_usd"]
        last = eng.history[-1]["revenue"] if eng.history else 0.0
        frac = need / max(last * (1 - hedge), 1e-9)       # share of next quarter's unhedged revenue to keep
        ret = min(cap, RETENTION_STEP * math.ceil(min(frac, cap) / RETENTION_STEP - 1e-9))
    set_policy(eng, hedge, ret)
    return {"hedge": hedge, "retention": st["retention"], "sold_usd": sold, **v}
