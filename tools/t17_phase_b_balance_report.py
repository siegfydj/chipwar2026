"""Paired 50-seed Phase B R&D-time acceptance report.

Compares current main rules (Phase B disabled) with Phase B enabled using identical
company/seed pairs. Does not tune values. Any failed acceptance target exits non-zero.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import chipwar.engine as engine_module  # noqa: E402
from tools.simulate import run  # noqa: E402


def median_year(rows: list[dict], key: str):
    years = [row[key] for row in rows if row.get(key) is not None]
    return statistics.median(years) if years else None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=50)
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args()
    if args.runs != 50:
        print(f"WARNING: acceptance is specified for 50 runs; received {args.runs}.")

    companies = json.loads((ROOT / "chipwar" / "data" / "companies.json").read_text(encoding="utf-8"))
    original_loader = engine_module.load_json

    def run_mode(company_id: str, enabled: bool, seed: int):
        def loader(name: str):
            data = original_loader(name)
            if name == "tech_hardware.json":
                data = dict(data)
                rule = dict(data.get("rule", {}))
                rule["phase_b_enabled"] = enabled
                data["rule"] = rule
            return data
        engine_module.load_json = loader
        try:
            return run(seed, False, "competent", "normal", company_id)
        finally:
            engine_module.load_json = original_loader

    paired = {}
    for company in companies:
        cid = company["id"]
        baseline = [run_mode(cid, False, args.seed + i) for i in range(args.runs)]
        phase_b = [run_mode(cid, True, args.seed + i) for i in range(args.runs)]
        paired[cid] = {"baseline": baseline, "phase_b": phase_b}

    print("| Company | Phase B off bankrupt | Phase B on bankrupt | Delta pp |")
    print("|---|---:|---:|---:|")
    failures = []

    for company in companies:
        cid = company["id"]
        base = paired[cid]["baseline"]
        current = paired[cid]["phase_b"]
        base_rate = sum(row["bankrupt"] for row in base) / args.runs
        current_rate = sum(row["bankrupt"] for row in current) / args.runs
        delta = (current_rate - base_rate) * 100
        print(f"| {cid} | {sum(r['bankrupt'] for r in base)}/{args.runs} ({base_rate:.0%}) | "
              f"{sum(r['bankrupt'] for r in current)}/{args.runs} ({current_rate:.0%}) | {delta:+.1f} pp |")
        if cid != "tsmc" and abs(delta) > 10.0 + 1e-9:
            failures.append(f"{cid}: bankruptcy-rate delta {delta:+.1f} pp exceeds ±10 pp")

    tsmc = paired["tsmc"]["phase_b"]
    tsmc_rate = sum(row["bankrupt"] for row in tsmc) / args.runs
    node28 = median_year(tsmc, "28nm")
    node7 = median_year(tsmc, "7nm")
    print(f"TSMC Phase B bankruptcy rate: {tsmc_rate:.1%} ({sum(r['bankrupt'] for r in tsmc)}/{args.runs}); target 5–15%.")
    print(f"TSMC median first 28nm year: {node28}; target 2010–2012.")
    print(f"TSMC median first 7nm year: {node7}; target 2017–2019.")

    if not 0.05 <= tsmc_rate <= 0.15:
        failures.append(f"TSMC bankruptcy rate {tsmc_rate:.1%} outside 5–15%")
    if node28 is None or not 2010 <= node28 <= 2012:
        failures.append(f"TSMC median 28nm year {node28} outside 2010–2012")
    if node7 is None or not 2017 <= node7 <= 2019:
        failures.append(f"TSMC median 7nm year {node7} outside 2017–2019")

    print("\nPhase B acceptance:")
    if failures:
        for item in failures:
            print(f"FAIL: {item}")
        print("STOP: preserve this report and do not tune balance values.")
        raise SystemExit(1)
    print("PASS: all Phase B balance targets met. Spam-build failure remains covered by tests/test_balance.py.")


if __name__ == "__main__":
    main()
