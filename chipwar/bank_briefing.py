"""Bank briefing: an optional three-question quiz when borrowing from a bank (R-034).

Replaces the bank-loan *negotiation* only (IPO / bonds keep the card negotiation). Default OFF
(``config.bank_briefing.enabled``). One-click borrowing is unchanged and is the "AI plays" path:
you borrow at the standard rate. Answering questions about your own company's numbers moves the
rate within a capped range. Pure logic; state is JSON on ``eng.briefing``.
"""
from __future__ import annotations

from typing import List, Optional, TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover
    from .engine import SemiconductorEngine

DEFAULTS = {
    "enabled": False,
    "questions": 3,
    "options": 3,
    "time_limit": 15,                  # seconds; the page counts down and sends "no answer" on timeout
    "rate_adj": {"0": 0.005, "1": 0.0, "2": -0.0075, "3": -0.015},   # by number of correct answers
}


def cfg(eng: "SemiconductorEngine") -> dict:
    out = dict(DEFAULTS)
    out.update(eng.cfg.get("bank_briefing", {}))
    return out


def enabled(eng: "SemiconductorEngine") -> bool:
    return bool(cfg(eng).get("enabled", False))


def _fmt(x: float) -> str:
    return f"{x:,.0f}" if abs(x) >= 100 else f"{x:,.1f}"


def _numeric(eng, text: str, value: float) -> dict:
    """A question whose answer is a number on the player's own screen; distractors are clearly off."""
    k = cfg(eng)["options"]
    vals = [value]
    for f in (0.5, 1.8, 0.25, 2.6):
        cand = value * f if abs(value) >= 1 else (1.0 + len(vals) * 2.5) * (1 if value >= 0 else -1)
        if all(abs(cand - v) > max(0.5, 0.08 * abs(v)) for v in vals):
            vals.append(cand)
        if len(vals) == k:
            break
    while len(vals) < k:
        vals.append(vals[-1] + max(3.0, abs(value) * 0.7))
    opts = [_fmt(v) for v in vals]
    order = list(range(k))
    eng.rng.shuffle(order)
    return {"text": text, "options": [opts[i] for i in order], "answer": order.index(0)}


def _idle_question(eng) -> Optional[dict]:
    cap, com = eng.capacity_by_node(), eng.committed_by_node()
    idle = {n: cap[n] - com.get(n, 0.0) for n in cap if cap[n] > 0}
    if len(idle) < 2:
        return None
    ranked = sorted(idle, key=lambda n: -idle[n])
    if idle[ranked[0]] - idle[ranked[1]] < 0.5:                 # ambiguous: skip
        return None
    k = cfg(eng)["options"]
    names = ranked[:k]
    eng.rng.shuffle(names)
    return {"text": "你哪個製程的閒置產能最多？", "options": names, "answer": names.index(ranked[0])}


def _pool(eng) -> List[dict]:
    co = eng.player
    last = eng.history[-1] if eng.history else None
    qs = [_numeric(eng, "你現在的現金有多少（億）？", co.cash),
          _numeric(eng, "你目前的總負債是多少（億）？", co.debt)]
    if last:
        qs.append(_numeric(eng, "你上一季的淨利是多少（億）？", last["net_income"]))
        qs.append(_numeric(eng, "你上一季的營收是多少（億）？", last["revenue"]))
    nodes = list(eng.node_order)
    if co.best_node in nodes:
        qs.append(_numeric(eng, f"蓋一座 {co.best_node} 的廠要多少億？", eng.fab_cost(co.best_node)))
    idle = _idle_question(eng)
    if idle:
        qs.append(idle)
    return qs


def start(eng: "SemiconductorEngine", amount: float) -> dict:
    from .action_checks import require_action
    eng._require_no_event()
    require_action(eng, "loan_core", amount=amount)
    if getattr(eng, "finance_negotiation", None):
        raise ValueError("a financing negotiation is already running")
    k = cfg(eng)
    pool = _pool(eng)
    eng.rng.shuffle(pool)
    eng.briefing = {"amount": float(amount), "questions": pool[:k["questions"]], "answers": [],
                    "done": False, "result": None}
    return eng.briefing


def _need(eng) -> dict:
    b = eng.briefing
    if not b or b["done"]:
        raise ValueError("no bank briefing in progress")
    return b


def answer(eng: "SemiconductorEngine", choice: int) -> dict:
    """``choice`` = option index, or -1 for no answer (timeout). The last answer books the loan."""
    from . import finance
    eng._require_no_event()
    b = _need(eng)
    q = b["questions"][len(b["answers"])]
    ok = choice == q["answer"]
    b["answers"].append({"choice": int(choice), "correct": bool(ok), "right": q["answer"]})
    if len(b["answers"]) >= len(b["questions"]):
        n = sum(1 for a in b["answers"] if a["correct"])
        adj = float(cfg(eng)["rate_adj"][str(n)])
        loan = finance.take_bank_loan(eng, b["amount"], rate_adj=adj)
        b["done"] = True
        b["result"] = {"correct": n, "rate_adj": adj, "rate": round(loan.rate, 4)}
        eng.log(f"銀行簡報答對 {n}/{len(b['questions'])} 題，利率調整 {adj * 100:+.2f} 個百分點")
    return b


def abandon(eng: "SemiconductorEngine") -> dict:
    """Walk away without borrowing (nothing booked)."""
    _need(eng)
    eng.briefing = None
    return {"ok": True}
