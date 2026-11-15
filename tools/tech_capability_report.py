"""50-run competent-bot capability-gap distribution for TSMC and UMC."""
from __future__ import annotations
import argparse
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from chipwar import SemiconductorEngine
from chipwar import tech_capability
from tools.simulate import bot_turn


def percentile(values, p):
    if not values:
        return 0.0
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, int(round((len(ordered) - 1) * p))))
    return ordered[index]


def run_company(company, runs, seed):
    samples = {domain: [] for domain in ("litho", "process", "yield_ops", "design", "packaging")}
    total_gaps = []
    outcomes = []
    milestones = []
    for offset in range(runs):
        g = SemiconductorEngine(seed=seed + offset, difficulty="normal", company=company)
        reached = {}
        while not g.game_over:
            bot_turn(g)
            if g.pending_event:
                continue
            snap = tech_capability.snapshot(g)
            if snap:
                for tid in g.research_targets():
                    rows = snap["techs"].get(tid, [])
                    for row in rows:
                        samples[row["id"]].append(row["remaining"])
                    total_gaps.append(sum(row["remaining"] for row in rows))
            quarter_report = g.step_quarter()
            reached.setdefault(quarter_report["node"], int(quarter_report["date"][:4]))
        milestones.append(reached)
        outcomes.append((g.end_state_result or {}).get("kind") or
                        ("bankruptcy" if g.game_over == "公司破產" else "term"))
    failures = sum(outcome != "term" for outcome in outcomes)
    print(f"{company}: runs={runs}, failures={failures}/{runs} "
          f"(bankruptcy={outcomes.count('bankruptcy')}, delisting={outcomes.count('delisting')}, "
          f"acquisition={outcomes.count('acquisition')}, term={outcomes.count('term')})")
    for node in ("28nm", "7nm"):
        years = [row[node] for row in milestones if node in row]
        median_year = statistics.median(years) if years else None
        print(f"first {node}: median_year={median_year} (n={len(years)}/{runs})")
    print("domain gap points (researchable tech/domain observations):")
    for domain, values in samples.items():
        print(f"  {domain}: n={len(values)} median={statistics.median(values) if values else 0:.1f} "
              f"p90={percentile(values, .90):.1f} max={max(values) if values else 0:.1f}")
    print(f"total per-tech gap: n={len(total_gaps)} "
          f"median={statistics.median(total_gaps) if total_gaps else 0:.1f} "
          f"p90={percentile(total_gaps, .90):.1f} max={max(total_gaps) if total_gaps else 0:.1f}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=50)
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args()
    for company in ("tsmc", "umc"):
        run_company(company, args.runs, args.seed)


if __name__ == "__main__":
    main()
