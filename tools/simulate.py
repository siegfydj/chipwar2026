"""Auto-play a full game with a simple heuristic bot and print yearly KPIs.

Used for balance tuning: edit chipwar/data/*.json, re-run, compare.
    python tools/simulate.py [--seed N] [--runs N] [--policy competent|spam] [--difficulty normal]

Policies:
  competent  accepts only deliverable offers, builds when its leading node is busy and finances are healthy
  spam       the "just keep building" strategy: accepts every offer, builds a fab on its best node whenever
             cash + borrowing allow. Must do clearly worse than competent (see tests/test_balance.py).
"""
from __future__ import annotations

import argparse
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from chipwar import tech_licensing as tl
from chipwar import ActionError, SemiconductorEngine  # noqa: E402
from chipwar import events as ev  # noqa: E402
from chipwar import finance  # noqa: E402
from chipwar import rd_resources as rr  # noqa: E402
from chipwar import executives as ex  # noqa: E402
from chipwar import fx_engine as fxe  # noqa: E402
from chipwar import order_battle as ob  # noqa: E402


def _resolve_event(g: SemiconductorEngine):
    co = g.player
    if g.pending_event:
        ok = ev.available_choices(g, g.pending_event)
        if True not in ok:          # cannot happen with linted data; be robust anyway
            g.pending_event = None
        else:
            # pay for an option only if it costs < 30% of cash; otherwise take the cheapest
            from chipwar.lint import _choice_cost
            choices = g.pending_event["choices"]
            affordable = [i for i in range(len(choices))
                          if ok[i] and _choice_cost(choices[i]) <= 0.3 * max(0.0, co.cash)]
            pick = affordable[0] if affordable else min(
                (i for i in range(len(choices)) if ok[i]), key=lambda i: _choice_cost(choices[i]))
            g.resolve_event(pick)


def _meeting(g: SemiconductorEngine):
    """Card negotiation: delegate the annual meeting to negotiation.auto_play (once the event is handled)."""
    if g.pending_meeting and not g.pending_event and not g.game_over:
        g.auto_meeting()


def spam_turn(g: SemiconductorEngine):
    co = g.player
    _resolve_event(g)
    _meeting(g)
    ob.auto_all(g)             # order battles: AI resolve (no-op when disabled)
    ex.auto_manage(g)          # T10 executives (no-op when disabled)
    for i in reversed(range(len(g.offers))):
        g.accept_offer(i)
    try:
        if not co.listed:
            g.ipo(0.25)
    except ActionError:
        pass
    best = co.best_node
    cost = g.fab_cost(best)
    if co.cash < cost:
        try:
            g.take_loan(min(cost - co.cash, finance.bank_credit_available(g)))
        except ActionError:
            pass
    if co.listed and co.cash < cost:
        try:
            g.issue_bond(max(g.cfg["finance"]["bond_min"], min(cost - co.cash, finance.bond_capacity(g))))
        except ActionError:
            pass
    while co.cash >= cost:
        g.build_fab(best)
    _research(g, co.cash * 0.25)


def _research(g: SemiconductorEngine, budget: float):
    """Spend up to `budget` on the suggested targets (cheapest step toward the next node)."""
    if g.player.cash <= 30:
        return
    for _ in range(6):
        target = g.suggested_target()
        if target is None or budget <= 1e-6:
            return
        before = g.player.cash
        if rr.enabled(g):                   # R-035: buy this quarter's quota of the materials it lacks
            rr.supply(g, target)
            if g.player.cash <= 1e-6:
                return
        g.research(min(budget, g.player.cash), target)
        budget -= before - g.player.cash
        if target not in g.player.researched:
            return


def bot_turn(g: SemiconductorEngine):
    co = g.player
    _resolve_event(g)
    _meeting(g)
    ob.auto_all(g)             # order battles: AI resolve (no-op when disabled)
    ex.auto_manage(g)          # T10 executives (no-op when disabled)
    if g.fx is not None:       # PR-010: adaptive treasury, keeps USD only for a fab it means to build
        building = any(not f.operational for f in co.fabs)
        fxe.auto_treasury(g, 0.0 if building else g.fab_cost(co.best_node))
    # take offers that fit operational capacity (fabs under construction count only
    # if they finish within 1 quarter)
    cap = g.capacity_by_node()
    for f in co.fabs:
        if not f.operational and f.quarters_to_complete <= 1:
            cap[f.node] = cap.get(f.node, 0) + f.capacity * 3 * f.yield_rate
    com = g.committed_by_node()
    for i in reversed(range(len(g.offers))):
        o = g.offers[i]
        if com.get(o.tech_node, 0) + o.wafers_per_quarter <= cap.get(o.tech_node, 0) * 1.05:
            g.accept_offer(i)
            com[o.tech_node] = com.get(o.tech_node, 0) + o.wafers_per_quarter
    # fund: IPO when allowed, borrow when building
    try:
        if not co.listed:
            g.ipo(0.25)
    except ActionError:
        pass
    # build a fab on the best node when leading-node demand outstrips capacity
    best = co.best_node
    cost = g.fab_cost(best)
    building = any(not f.operational for f in co.fabs)
    healthy = co.trust >= 40 and finance.leverage(g) < 1.5
    if not building and healthy and com.get(best, 0) >= cap.get(best, 0) * 0.6:
        short = cost - (co.cash if g.fx is None else fxe.available_cash(g)) * 0.8
        if short > 0:
            try:
                g.take_loan(min(short, finance.bank_credit_available(g)))
            except ActionError:
                pass
            if co.listed and (co.cash if g.fx is None else fxe.available_cash(g)) < cost:
                try:
                    # a real treasurer grosses the issue up for the underwriting fee (T19 F2, when negotiation
                    # is enabled) so the proceeds still cover the shortfall; fee is 0 otherwise
                    fee_pct = 0.0
                    if g.cfg.get("finance_negotiation", {}).get("enabled") and "bond" in g.cfg["finance_negotiation"].get("kinds", []):
                        fee_pct = g.cfg["finance_negotiation"]["bond"]["delegate_fee_pct"]
                    gross = (cost - co.cash) / (1 - fee_pct / 100) + (1e-6 if fee_pct else 0.0)   # epsilon: float rounding
                    g.issue_bond(max(g.cfg["finance"]["bond_min"], min(gross, finance.bond_capacity(g))))
                except ActionError:
                    pass
        if (co.cash if g.fx is None else fxe.available_cash(g)) >= cost:
            g.build_fab(best)
    # T18: license the next node from a rival when it is cheap enough (only when enabled)
    if tl.enabled(g):
        _license(g)
    # research with a share of spare cash
    _research(g, co.cash * 0.25)


def _license(g: SemiconductorEngine):
    """Buy the next node's licence when a rival has it and it costs <= bot_cash_fraction of cash."""
    from chipwar.action_checks import checks
    nxt = g.next_research_node()
    if nxt is None or nxt in g.player.researched:
        return
    limit = g.player.cash * g.cfg["tech_licensing"]["bot_cash_fraction"]
    need = [t for t in list(g.techs.closure(nxt)) + [nxt] if t not in g.player.researched]
    for tid in sorted(need, key=g.techs.order.index):
        if all(c["ok"] for c in checks(g, "license", {"tech_id": tid})) and tl.price(g, tid) <= limit:
            g.license_tech(tid)
            return


MILESTONES = ("0.18um", "28nm", "7nm")


POLICIES = {"competent": bot_turn, "spam": spam_turn}


def run(seed: int, verbose: bool, policy: str = "competent", difficulty: str = "normal",
        company: str = "tsmc", offset: str = "none") -> dict:
    g = SemiconductorEngine(seed=seed, difficulty=difficulty, company=company, offset=offset)
    turn = POLICIES[policy]
    reached = {}
    first_profit = None
    while not g.game_over:
        turn(g)
        if g.pending_event:
            continue
        r = g.step_quarter()
        reached.setdefault(r["node"], int(r["date"][:4]))
        if first_profit is None and len(g.history) >= 4 and r["date"].endswith("Q4") \
                and sum(h["net_income"] for h in g.history[-4:]) > 0:
            first_profit = int(r["date"][:4])
        if verbose and r["date"].endswith("Q4"):
            print(f"{r['date'][:4]} node={r['node']:6} fabs={len(g.player.fabs):2} rev={r['revenue']:8.1f} "
                  f"NI={r['net_income']:8.1f} cash={r['cash']:8.1f} debt={r['debt']:8.1f} "
                  f"trust={r['trust']:5.1f} util={r['utilization']:4.0%} mcap={r['market_cap']:9.0f} "
                  f"stake={r['stake']:.0%}")
    if verbose:
        print("RESULT:", g.game_over)
    last = g.history[-1]
    outcome = (g.end_state_result or {}).get("kind")
    if outcome is None:
        outcome = "bankruptcy" if g.game_over == "公司破產" else "term"
    return {"end": g.game_over, "year": last["date"], "node": g.player.best_node,
            "mcap": last["market_cap"], "cash": last["cash"], "outcome": outcome,
            "bankrupt": outcome == "bankruptcy", "delisted": outcome == "delisting",
            "acquired": outcome == "acquisition",
            "first_profit": first_profit, **{m: reached.get(m) for m in MILESTONES}}


def summarize(res: list) -> str:
    def med(key):
        xs = [r[key] for r in res if r.get(key) is not None]
        return f"{statistics.median(xs):.0f} (n={len(xs)})" if xs else "-"
    failures = sum(r.get("outcome", "term") != "term" for r in res)
    alive = [r for r in res if r.get("outcome", "term") == "term"]
    lines = [f"runs={len(res)} failures={failures}/{len(res)} ({failures / len(res):.0%}) "
             f"bankruptcy={sum(r['bankrupt'] for r in res)} delisting={sum(r['delisted'] for r in res)} "
             f"acquisition={sum(r['acquired'] for r in res)}",
             f"median mcap={statistics.median(r['mcap'] for r in res):.0f}  "
             f"median final cash (survivors)={statistics.median(r['cash'] for r in alive) if alive else 0:.0f}",
             "milestones (median year): " + "  ".join(f"{m}={med(m)}" for m in MILESTONES),
             f"first profitable year (median)={med('first_profit')}",
             f"final nodes={sorted({r['node'] for r in res}, key=lambda n: -len(n))}"]
    return "\n".join(lines)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--policy", choices=sorted(POLICIES), default="competent")
    ap.add_argument("--difficulty", default="normal")
    ap.add_argument("--company", default="tsmc")
    a = ap.parse_args()
    if a.runs == 1:
        run(a.seed, True, a.policy, a.difficulty, a.company)
    else:
        print(summarize([run(a.seed + i, False, a.policy, a.difficulty, a.company) for i in range(a.runs)]))
