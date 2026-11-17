"""T19 F1b: fab collateral, loan covenants and early repayment (docs/design/FINANCE_NEGOTIATION.md §3.6).

Only reachable through a manual financing negotiation (the pledge and covenant cards) or the early
repayment action, so with ``finance_negotiation.enabled`` false (default) and for delegated loans
nothing here runs and results are bit-identical.

* Collateral: a pledged fab is listed as security for one bank loan; it cannot be pledged twice, its
  book value x ``ltv`` counts toward the bank credit limit while pledged and the loan's rate gets
  ``rate_discount`` off. Repaying the loan unlocks the fab automatically. (There is no sell/close-fab
  action in the game, so "cannot sell" would have no effect; see PR-008.)
* Covenants (card "accept covenants"): a minimum cash balance and a capex cap per new fab. A breach
  first warns (strike 1); a second breach in a row accelerates the loan: it falls due next quarter
  (not a seizure of the fab). Compliant quarters reset the strikes.
* Early repayment of a bank loan is allowed any time for ``repay_fee_pct`` of the amount repaid.
"""
from __future__ import annotations

from typing import List, Optional, Set

DEFAULTS = {"ltv": 0.6, "rate_discount": 0.005, "repay_fee_pct": 1.0, "min_cash_pct": 15.0,
            "capex_cap_equity_pct": 50.0, "strikes_to_accelerate": 2}


def cfg(eng) -> dict:
    c = dict(DEFAULTS)
    c.update(eng.cfg.get("finance_negotiation", {}).get("collateral", {}))
    return c


def pledged_names(eng) -> Set[str]:
    return {l.collateral_fab for l in eng.player.loans if l.collateral_fab}


def pledgeable_fabs(eng) -> list:
    """Fabs that can still be pledged (any fab with book value left that is not already security)."""
    taken = pledged_names(eng)
    return [f for f in eng.player.fabs if f.name not in taken and f.book_value > 0]


def best_pledgeable(eng):
    fabs = pledgeable_fabs(eng)
    return max(fabs, key=lambda f: (f.book_value, f.name)) if fabs else None


def collateral_bonus(eng) -> float:
    """Extra bank credit from pledged fabs' book value (0 when nothing is pledged)."""
    names = pledged_names(eng)
    if not names:
        return 0.0
    ltv = float(cfg(eng)["ltv"])
    return sum(f.book_value * ltv for f in eng.player.fabs if f.name in names)


def prospective_bonus(eng, fab) -> float:
    return fab.book_value * float(cfg(eng)["ltv"]) if fab else 0.0


def make_covenants(eng, principal: float) -> dict:
    from . import finance
    c = cfg(eng)
    return {"min_cash": round(principal * float(c["min_cash_pct"]) / 100, 2),
            "capex_cap": round(max(0.0, finance.book_equity(eng)) * float(c["capex_cap_equity_pct"]) / 100, 1)}


def _strike(eng, loan, reason: str) -> None:
    c = cfg(eng)
    loan.covenant_strikes += 1
    loan.violation_t = eng.t
    if loan.covenant_strikes >= int(c["strikes_to_accelerate"]) and not loan.accelerated:
        loan.accelerated = True
        loan.quarters_left = 1
        eng.log(f"✖ 限制條款再度違反（{reason}）：銀行宣布貸款加速到期，餘額 {loan.principal:.1f} 億下季到期")
    elif not loan.accelerated:
        eng.log(f"⚠ 違反貸款限制條款（{reason}）：這是第 {loan.covenant_strikes} 次警告，"
                f"連續 {int(c['strikes_to_accelerate'])} 次將加速到期")


def on_build(eng, cost: float) -> None:
    """A new fab was started: check every loan's capex cap."""
    for loan in eng.player.loans:
        cap = loan.covenants.get("capex_cap") if loan.covenants else None
        if cap is not None and cost > cap + 1e-9 and loan.violation_t != eng.t:
            _strike(eng, loan, f"建廠 {cost:.0f} 億超過資本支出上限 {cap:.0f} 億")


def quarter_end(eng) -> None:
    """Called after the quarter's cash flows: minimum-cash test; compliant quarters clear the strikes."""
    for loan in eng.player.loans:
        if not loan.covenants or loan.accelerated:
            continue
        floor = loan.covenants.get("min_cash")
        low = floor is not None and eng.player.cash < floor - 1e-9
        if low and loan.violation_t != eng.t:
            _strike(eng, loan, f"現金 {eng.player.cash:.0f} 億低於最低現金 {floor:.0f} 億")
        elif not low and loan.violation_t != eng.t:
            loan.covenant_strikes = 0


def repay_fee(eng, amount: float) -> float:
    return round(amount * float(cfg(eng)["repay_fee_pct"]) / 100, 4)


def repay_loan(eng, index: int, amount: float) -> dict:
    """Repay part or all of a bank loan early; the fee is paid on top of the repaid principal."""
    from .action_checks import require_action
    eng._require_no_event()
    require_action(eng, "repay_core", index=index, amount=amount)
    loan = eng.player.loans[index]
    amount = min(float(amount), loan.principal)
    fee = repay_fee(eng, amount)
    eng.player.cash -= amount + fee
    loan.principal -= amount
    released = None
    if loan.principal <= 1e-9:
        released = loan.collateral_fab
        eng.player.loans.remove(loan)
    eng.log(f"提前還款 {amount:.1f} 億，手續費 {fee:.2f} 億" + (f"，解除 {released} 質押" if released else ""))
    return {"repaid": round(amount, 4), "fee": fee, "closed": released is not None or loan not in eng.player.loans,
            "released": released}


def loan_view(loan) -> dict:
    return {"collateral_fab": loan.collateral_fab, "covenants": dict(loan.covenants or {}),
            "strikes": loan.covenant_strikes, "accelerated": loan.accelerated}
