"""Paired 50-seed Phase B R&D-time acceptance report.

The shipped config remains OFF. This script runs identical company/seed pairs with
tech_time.enabled=False and True in memory and exits non-zero on any failed target.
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


def run_mode(company_id: str, enabled: bool, seed: int, policy: str = "competent") -> dict:
    original_loader = engine_module.load_json

    def loader(name: str):
        data = original_loader(name)
        if name == "config.json":
            data = dict(data)
            tech_time = dict(data.get("tech_time", {}))
            tech_time["enabled"] = enabled
            data["tech_time"] = tech_time
        return data

    engine_module.load_json = loader
    try:
        return run(seed, False, policy, "normal", company_id)
    except Exception as exc:
        return {"error": f"{type(exc).__name__}: {exc}", "seed": seed, "company": company_id,
                "policy": policy, "bankrupt": False, "mcap": 0}
    finally:
        engine_module.load_json = original_loader


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=50)
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args()
    if args.runs != 50:
        print(f"WARNING: acceptance is specified for 50 runs; received {args.runs}.")

    companies = json.loads((ROOT / "chipwar" / "data" / "companies.json").read_text(encoding="utf-8"))
    paired, failures = {}, []
    for company in companies:
        cid = company["id"]
        off = [run_mode(cid, False, args.seed + i) for i in range(args.runs)]
        on = [run_mode(cid, True, args.seed + i) for i in range(args.runs)]
        for label, rows in (("OFF", off), ("ON", on)):
            for row in rows:
                if row.get("error"):
                    failures.append(f"{cid} {label} seed {row.get('seed')}: {row['error']}")
        paired[cid] = {"off": off, "on": on}

    print("| Company | OFF bankrupt | ON bankrupt | Delta pp | ON median 28nm | ON median 7nm |")
    print("|---|---:|---:|---:|---:|---:|")
    for company in companies:
        cid = company["id"]
        off, on = paired[cid]["off"], paired[cid]["on"]
        off_n = sum(bool(r["bankrupt"]) for r in off)
        on_n = sum(bool(r["bankrupt"]) for r in on)
        off_rate, on_rate = off_n / args.runs, on_n / args.runs
        delta = (on_rate - off_rate) * 100
        n28, n7 = median_year(on, "28nm"), median_year(on, "7nm")
        print(f"| {cid} | {off_n}/{args.runs} ({off_rate:.0%}) | {on_n}/{args.runs} ({on_rate:.0%}) | "
              f"{delta:+.1f} pp | {n28 if n28 is not None else '—'} | {n7 if n7 is not None else '—'} |")
        if cid != "tsmc" and abs(delta) > 10.0 + 1e-9:
            failures.append(f"{cid}: bankruptcy-rate delta {delta:+.1f} pp exceeds ±10 pp")

    tsmc = paired["tsmc"]["on"]
    tsmc_rate = sum(bool(r["bankrupt"]) for r in tsmc) / args.runs
    n28, n7 = median_year(tsmc, "28nm"), median_year(tsmc, "7nm")
    print(f"TSMC ON bankruptcy rate: {tsmc_rate:.1%}; target 5–15%.")
    print(f"TSMC ON median first 28nm year: {n28}; target 2010–2012.")
    print(f"TSMC ON median first 7nm year: {n7}; target 2017–2019.")
    if not 0.05 <= tsmc_rate <= 0.15:
        failures.append(f"TSMC bankruptcy rate {tsmc_rate:.1%} outside 5–15%")
    if n28 is None or not 2010 <= n28 <= 2012:
        failures.append(f"TSMC median 28nm year {n28} outside 2010–2012")
    if n7 is None or not 2017 <= n7 <= 2019:
        failures.append(f"TSMC median 7nm year {n7} outside 2017–2019")

    print("\nSpam-build regression (Phase B ON; seeds 1–5):")
    competent = [run_mode("tsmc", True, seed, "competent") for seed in range(1, 6)]
    spam = [run_mode("tsmc", True, seed, "spam") for seed in range(1, 6)]
    for policy, rows in (("competent", competent), ("spam", spam)):
        for row in rows:
            if row.get("error"):
                failures.append(f"TSMC {policy} seed {row.get('seed')}: {row['error']}")
    if not any(r.get("error") for r in competent + spam):
        good_med = statistics.median(r["mcap"] for r in competent)
        spam_med = statistics.median(r["mcap"] for r in spam)
        spam_bankrupt = sum(bool(r["bankrupt"]) for r in spam)
        print(f"competent median mcap={good_med:.2f}; spam median mcap={spam_med:.2f}; spam bankrupt={spam_bankrupt}/5.")
        if not spam_med < 0.1 * good_med or spam_bankrupt < 3:
            failures.append("spam-build bot did not satisfy the existing lose-to-competent guard")

    print("\nPhase B acceptance:")
    if failures:
        for item in failures:
            print(f"FAIL: {item}")
        print("STOP: preserve this report; do not tune other balance values.")
        return 1
    print("PASS: all Phase B targets met. Shipped config remains OFF.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
