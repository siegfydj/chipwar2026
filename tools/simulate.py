"""Auto-play a full game with a simple heuristic bot and print yearly KPIs.

Used for balance tuning: edit chipwar/data/*.json, re-run, compare.
    python tools/simulate.py [--seed N] [--runs N]
"""
from __future__ import annotations

import argparse
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from chipwar import ActionError, SemiconductorEngine  # noqa: E402
from chipwar import events as ev  # noqa: E402
from chipwar import finance  # noqa: E402


def bot_turn(g: SemiconductorEngine):
    co = g.player
    if g.pending_event:
        ok = ev.available_choices(g, g.pending_event)
        g.resolve_event(ok.index(True) if True in ok else 0)
    # take offers that fit capacity (plus fabs under construction)
    cap = g.capacity_by_node()
    for f in co.fabs:
        if not f.operational:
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
    cost = g.tech_tree[best].fab_cost
    building = any(not f.operational for f in co.fabs)
    if not building and com.get(best, 0) >= cap.get(best, 0) * 0.6:
        short = cost - co.cash * 0.8
        if short > 0:
            try:
                g.take_loan(min(short, finance.bank_credit_available(g)))
            except ActionError:
                pass
            if co.listed and co.cash < cost:
                try:
                    g.issue_bond(max(g.cfg["finance"]["bond_min"],
                                     min(cost - co.cash, finance.bond_capacity(g))))
                except ActionError:
                    pass
        if co.cash >= cost:
            g.build_fab(best)
    # research with a share of spare cash
    if g.next_research_node() and co.cash > 30:
        g.research(co.cash * 0.25)


def run(seed: int, verbose: bool) -> dict:
    g = SemiconductorEngine(seed=seed)
    while not g.game_over:
        bot_turn(g)
        if g.pending_event:
            continue
        r = g.step_quarter()
        if verbose and r["date"].endswith("Q4"):
            print(f"{r['date'][:4]} node={r['node']:6} fabs={len(g.player.fabs):2} rev={r['revenue']:8.1f} "
                  f"NI={r['net_income']:8.1f} cash={r['cash']:8.1f} debt={r['debt']:8.1f} "
                  f"trust={r['trust']:5.1f} util={r['utilization']:4.0%} mcap={r['market_cap']:9.0f} "
                  f"stake={r['stake']:.0%}")
    if verbose:
        print("RESULT:", g.game_over)
    last = g.history[-1]
    return {"end": g.game_over, "year": last["date"], "node": g.player.best_node,
            "mcap": last["market_cap"], "bankrupt": g.game_over == "公司破產"}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--runs", type=int, default=1)
    a = ap.parse_args()
    if a.runs == 1:
        run(a.seed, True)
    else:
        res = [run(a.seed + i, False) for i in range(a.runs)]
        print(f"runs={a.runs} bankrupt={sum(r['bankrupt'] for r in res)} "
              f"median_mcap={statistics.median(r['mcap'] for r in res):.0f} "
              f"nodes={sorted({r['node'] for r in res})}")
