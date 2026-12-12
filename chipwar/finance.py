"""Capital markets: bank loans, corporate bonds, IPO / secondary offerings, valuation."""
from __future__ import annotations

from typing import TYPE_CHECKING, Optional, Tuple

from .models import Loan

if TYPE_CHECKING:
    from .engine import SemiconductorEngine


class ActionError(Exception):
    """Structured player-facing error; plain-string callers remain compatible."""

    def __init__(self, code: str, params: dict | None = None):
        from .action_checks import catalog, message
        self.code = code if code in catalog() else None
        self.params = params or {}
        if self.code:
            super().__init__(message(self.code, self.params, "zh"))
        else:
            super().__init__(code)

    def localized(self, lang="zh"):
        if self.code:
            from .action_checks import message
            return message(self.code, self.params, lang)
        return str(self)


def book_equity(eng: "SemiconductorEngine") -> float:
    co = eng.player
    equity = co.cash + sum(f.book_value for f in co.fabs) - co.debt
    if getattr(eng, "fx", None) is not None:        # PR-010: home value of the USD account
        from . import fx_engine as fxe
        equity += fxe.usd_home_value(eng)
    return equity


def leverage(eng: "SemiconductorEngine") -> float:
    return eng.player.debt / max(1.0, book_equity(eng))


def loan_rate(eng: "SemiconductorEngine", kind: str) -> float:
    f = eng.cfg["finance"]
    rate = eng.market.base_rate + f["spread_base"] + f["spread_per_leverage"] * leverage(eng)
    if kind == "bond":
        rate -= f["bond_discount"]
    elif kind == "emergency":
        rate += f["emergency_rate_premium"]
    return max(0.005, rate)


def bank_credit_available(eng: "SemiconductorEngine") -> float:
    f = eng.cfg["finance"]
    limit = max(f["min_credit"], book_equity(eng) * f["credit_ratio"])
    if any(l.collateral_fab for l in eng.player.loans):       # T19 F1b: pledged fabs raise the limit
        from . import finance_collateral as fc
        limit += fc.collateral_bonus(eng)
    used = sum(l.principal for l in eng.player.loans if l.kind in ("bank", "emergency"))
    return max(0.0, limit - used)


def bond_capacity(eng: "SemiconductorEngine") -> float:
    f = eng.cfg["finance"]
    used = sum(l.principal for l in eng.player.loans if l.kind == "bond")
    return max(0.0, book_equity(eng) * f["bond_ratio"] - used)


def take_bank_loan(eng: "SemiconductorEngine", amount: float, rate_adj: float = 0.0) -> Loan:
    from .action_checks import require_action
    require_action(eng, "loan_core", amount=amount)
    loan = Loan("bank", amount, max(0.005, loan_rate(eng, "bank") + rate_adj), eng.cfg["finance"]["bank_term"])
    eng.player.loans.append(loan)
    eng.player.cash += amount
    eng.log(f"向銀行借款 {amount:.1f} 億，年利率 {loan.rate:.2%}，{loan.quarters_left} 季攤還")
    return loan


def issue_bond(eng: "SemiconductorEngine", amount: float, rate_adj: float = 0.0, fee: float = 0.0) -> Loan:
    f = eng.cfg["finance"]
    from .action_checks import require_action
    require_action(eng, "bond_core", amount=amount)
    loan = Loan("bond", amount, max(0.005, loan_rate(eng, "bond") + rate_adj), f["bond_term"])
    eng.player.loans.append(loan)
    eng.player.cash += amount - fee
    eng.log(f"發行公司債 {amount:.1f} 億，票面利率 {loan.rate:.2%}，{loan.quarters_left} 季後到期")
    return loan


def _offering(eng: "SemiconductorEngine", fraction: float, discount: Optional[float] = None) -> Tuple[float, float]:
    """Issue new shares so that they make up `fraction` of post-offering shares."""
    f = eng.cfg["finance"]
    co = eng.player
    update_valuation(eng)
    new_shares = co.shares_total * fraction / (1 - fraction)
    price = co.share_price * (1 - (f["offering_discount"] if discount is None else discount))
    proceeds = new_shares * price
    co.shares_total += new_shares
    co.cash += proceeds
    co.last_offering_t = eng.t
    return new_shares, proceeds


def ipo(eng: "SemiconductorEngine", fraction: float, discount: Optional[float] = None, fee: float = 0.0) -> float:
    f = eng.cfg["finance"]
    co = eng.player
    from .action_checks import require_action
    require_action(eng, "ipo_core", fraction=fraction)
    _, proceeds = _offering(eng, fraction, discount)
    co.cash -= fee                                  # T19 F2: underwriting fee (0 on the legacy path)
    co.listed = True
    eng.add_modifier("market.sentiment", "mul", f["ipo_sentiment_boost"], 4, "IPO 蜜月期")
    eng.log(f"股票上市！釋出 {fraction:.0%} 新股，募得 {proceeds:.1f} 億")
    return proceeds


def secondary_offering(eng: "SemiconductorEngine", fraction: float, discount: Optional[float] = None,
                       fee: float = 0.0) -> float:
    f = eng.cfg["finance"]
    co = eng.player
    from .action_checks import require_action
    require_action(eng, "secondary_core", fraction=fraction)
    _, proceeds = _offering(eng, fraction, discount)
    co.cash -= fee
    eng.add_modifier("market.sentiment", "mul", f["secondary_sentiment_hit"], 2, "增資稀釋疑慮")
    eng.log(f"現金增資 {fraction:.0%}，募得 {proceeds:.1f} 億")
    return proceeds


def service_debt(eng: "SemiconductorEngine") -> Tuple[float, float]:
    """Pay one quarter of interest and due principal. Returns (interest, principal)."""
    interest = principal = 0.0
    for loan in eng.player.loans[:]:
        interest += loan.principal * loan.rate / 4
        if loan.kind == "bond":
            due = loan.principal if loan.quarters_left <= 1 else 0.0
        else:
            due = loan.principal / max(1, loan.quarters_left)
        principal += due
        loan.principal -= due
        loan.quarters_left -= 1
        if loan.quarters_left <= 0 or loan.principal <= 1e-9:
            eng.player.loans.remove(loan)
    return interest, principal


def update_valuation(eng: "SemiconductorEngine") -> float:
    """Market cap = (equity * P/B + trailing-4Q profit * P/E) * sentiment (also refreshes the share price)."""
    mcap = market_cap_now(eng)
    co = eng.player
    co.share_price = mcap / co.shares_total if co.shares_total > 0 else 0.0
    return mcap


def market_cap_now(eng: "SemiconductorEngine") -> float:
    """Read-only market cap (what update_valuation assigns); used by offering quotes in previews."""
    f = eng.cfg["finance"]
    eq = book_equity(eng)
    ttm = sum(h["net_income"] for h in eng.history[-4:])
    end_cfg = eng.cfg.get("end_states", {})
    enabled = end_cfg.get("enabled", False)
    if enabled and eq < 0:
        # T7: negative book equity is not assigned an artificial one-unit market-cap floor.
        mcap = 0.0
    else:
        mcap = (max(0.0, eq) * f["pb"] + max(0.0, ttm) * f["pe"]) * eng.market.sentiment
        floor = 0.0 if enabled else 1.0
        mcap = max(mcap, max(0.0, eq) * f["min_pb"], floor)
    return mcap


def offering_quote(eng: "SemiconductorEngine", fraction: float, discount: Optional[float] = None) -> dict:
    """Read-only quote for selling ``fraction`` of post-offering shares at the given issue discount."""
    f = eng.cfg["finance"]
    co = eng.player
    disc = f["offering_discount"] if discount is None else discount
    price_now = market_cap_now(eng) / co.shares_total if co.shares_total > 0 else 0.0
    new_shares = co.shares_total * fraction / (1 - fraction) if fraction < 1 else 0.0
    price = price_now * (1 - disc)
    return {"new_shares": new_shares, "price": price, "proceeds": new_shares * price, "discount": disc}


def strongest_rival_market_value(eng: "SemiconductorEngine"):
    """Estimate the strongest active rival's value from the year's foundry market baseline.

    This is a game-model estimate, not a reported public-company market capitalization:
    rival revenue is allocated by competitive strength, then multiplied by a configurable
    revenue multiple and converted from USD billions into the game's NT$100M unit.
    """
    from . import competitors as comp

    row = getattr(eng, "market_history", {}).get(eng.year)
    revenue = row.get("foundry_revenue_usd_b") if row else None
    if revenue is None or revenue <= 0:
        return None
    rivals = [r for r in eng.rivals if r.active(eng.now) and r.node and r.strength > 0]
    if not rivals:
        return None
    player_weight = max(0.0, comp.player_strength(eng))
    weights = [(r, max(0.0, r.strength)) for r in rivals]
    total = player_weight + sum(w for _, w in weights)
    if total <= 0:
        return None
    cfg = eng.cfg.get("end_states", {})
    fx = float(cfg.get("rival_valuation_fx_twd", 32.0))
    multiple = float(cfg.get("rival_revenue_multiple", 2.0))
    estimates = [
        (r, float(revenue) * fx * 10.0 * multiple * weight / total)
        for r, weight in weights
    ]
    rival, value = max(estimates, key=lambda item: item[1])
    return {"name": rival.name, "market_cap": value, "revenue_usd_b": float(revenue),
            "method": "foundry_revenue × competitive_strength_share × revenue_multiple × FX"}
