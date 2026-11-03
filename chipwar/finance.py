"""Capital markets: bank loans, corporate bonds, IPO / secondary offerings, valuation."""
from __future__ import annotations

from typing import TYPE_CHECKING, Tuple

from .models import Loan

if TYPE_CHECKING:
    from .engine import SemiconductorEngine


class ActionError(Exception):
    """A player action that is not allowed right now (message is player-facing)."""


def book_equity(eng: "SemiconductorEngine") -> float:
    co = eng.player
    return co.cash + sum(f.book_value for f in co.fabs) - co.debt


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
    used = sum(l.principal for l in eng.player.loans if l.kind in ("bank", "emergency"))
    return max(0.0, limit - used)


def bond_capacity(eng: "SemiconductorEngine") -> float:
    f = eng.cfg["finance"]
    used = sum(l.principal for l in eng.player.loans if l.kind == "bond")
    return max(0.0, book_equity(eng) * f["bond_ratio"] - used)


def take_bank_loan(eng: "SemiconductorEngine", amount: float) -> Loan:
    if amount <= 0:
        raise ActionError("借款金額必須大於 0")
    avail = bank_credit_available(eng)
    if amount > avail + 1e-9:
        raise ActionError(f"銀行授信額度不足（剩餘 {avail:.1f} 億）")
    loan = Loan("bank", amount, loan_rate(eng, "bank"), eng.cfg["finance"]["bank_term"])
    eng.player.loans.append(loan)
    eng.player.cash += amount
    eng.log(f"向銀行借款 {amount:.1f} 億，年利率 {loan.rate:.2%}，{loan.quarters_left} 季攤還")
    return loan


def issue_bond(eng: "SemiconductorEngine", amount: float) -> Loan:
    f = eng.cfg["finance"]
    if not eng.player.listed:
        raise ActionError("公司需先上市（IPO）才能發行公司債")
    if amount < f["bond_min"]:
        raise ActionError(f"公司債最低發行額 {f['bond_min']} 億")
    cap = bond_capacity(eng)
    if amount > cap + 1e-9:
        raise ActionError(f"發債額度不足（剩餘 {cap:.1f} 億）")
    loan = Loan("bond", amount, loan_rate(eng, "bond"), f["bond_term"])
    eng.player.loans.append(loan)
    eng.player.cash += amount
    eng.log(f"發行公司債 {amount:.1f} 億，票面利率 {loan.rate:.2%}，{loan.quarters_left} 季後到期")
    return loan


def _offering(eng: "SemiconductorEngine", fraction: float) -> Tuple[float, float]:
    """Issue new shares so that they make up `fraction` of post-offering shares."""
    f = eng.cfg["finance"]
    co = eng.player
    update_valuation(eng)
    new_shares = co.shares_total * fraction / (1 - fraction)
    price = co.share_price * (1 - f["offering_discount"])
    proceeds = new_shares * price
    co.shares_total += new_shares
    co.cash += proceeds
    co.last_offering_t = eng.t
    return new_shares, proceeds


def ipo(eng: "SemiconductorEngine", fraction: float) -> float:
    f = eng.cfg["finance"]
    co = eng.player
    if co.listed:
        raise ActionError("公司已上市")
    if not 0 < fraction <= f["ipo_max_fraction"]:
        raise ActionError(f"IPO 釋股比例需介於 0 ~ {f['ipo_max_fraction']:.0%}")
    need = f["ipo_profitable_quarters"]
    recent = [h["net_income"] for h in eng.history[-4:]]
    if sum(1 for x in recent if x > 0) < need:
        raise ActionError(f"上市條件：近 4 季中至少 {need} 季獲利")
    _, proceeds = _offering(eng, fraction)
    co.listed = True
    eng.add_modifier("market.sentiment", "mul", f["ipo_sentiment_boost"], 4, "IPO 蜜月期")
    eng.log(f"股票上市！釋出 {fraction:.0%} 新股，募得 {proceeds:.1f} 億")
    return proceeds


def secondary_offering(eng: "SemiconductorEngine", fraction: float) -> float:
    f = eng.cfg["finance"]
    co = eng.player
    if not co.listed:
        raise ActionError("公司需先上市")
    if not 0 < fraction <= f["secondary_max_fraction"]:
        raise ActionError(f"現金增資比例需介於 0 ~ {f['secondary_max_fraction']:.0%}")
    if co.last_offering_t is not None and eng.t - co.last_offering_t < f["secondary_cooldown"]:
        raise ActionError(f"距上次募資未滿 {f['secondary_cooldown']} 季")
    _, proceeds = _offering(eng, fraction)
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
    """Market cap = (equity * P/B + trailing-4Q profit * P/E) * sentiment."""
    f = eng.cfg["finance"]
    co = eng.player
    eq = book_equity(eng)
    ttm = sum(h["net_income"] for h in eng.history[-4:])
    mcap = (max(0.0, eq) * f["pb"] + max(0.0, ttm) * f["pe"]) * eng.market.sentiment
    mcap = max(mcap, max(0.0, eq) * f["min_pb"], 1.0)
    co.share_price = mcap / co.shares_total
    return mcap
