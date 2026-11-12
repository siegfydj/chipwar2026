"""Paired 50-seed normal-difficulty balance report for T7.

Baseline is the current main-branch ruleset with end_states disabled; because T7's
disabled path keeps the old valuation floor and all original mechanics, this provides
a same-commit baseline without a second checkout. Seeds are paired company by company.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import chipwar.engine as engine_module  # noqa: E402
from tools.simulate import run  # noqa: E402


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=50)
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args()
    companies = json.loads((ROOT / "chipwar" / "data" / "companies.json").read_text(encoding="utf-8"))
    original_loader = engine_module.load_json

    def run_mode(company_id: str, enabled: bool, seed: int):
        def loader(name: str):
            data = original_loader(name)
            if name == "config.json":
                data = dict(data)
                end_states = dict(data.get("end_states", {}))
                end_states["enabled"] = enabled
                data["end_states"] = end_states
            return data

        engine_module.load_json = loader
        try:
            return run(seed, False, "competent", "normal", company_id)
        finally:
            engine_module.load_json = original_loader

    rows = []
    for company in companies:
        cid = company["id"]
        baseline = [run_mode(cid, False, args.seed + i) for i in range(args.runs)]
        current = [run_mode(cid, True, args.seed + i) for i in range(args.runs)]
        base_bankrupt = sum(x["bankrupt"] for x in baseline)
        bankrupt = sum(x["outcome"] == "bankruptcy" for x in current)
        delisted = sum(x["outcome"] == "delisting" for x in current)
        acquired = sum(x["outcome"] == "acquisition" for x in current)
        combined = bankrupt + delisted + acquired
        base_rate = base_bankrupt / args.runs
        current_rate = combined / args.runs
        rows.append((cid, base_bankrupt, bankrupt, delisted, acquired, combined,
                     (current_rate - base_rate) * 100))

    print("| Company | Baseline bankrupt | T7 bankruptcy | Delisted | Acquired | T7 combined / runs | Delta pp |")
    print("|---|---:|---:|---:|---:|---:|---:|")
    for cid, base, bankrupt, delisted, acquired, combined, delta in rows:
        print(f"| {cid} | {base}/{args.runs} | {bankrupt}/{args.runs} | {delisted}/{args.runs} | "
              f"{acquired}/{args.runs} | {combined}/{args.runs} ({combined / args.runs:.0%}) | {delta:+.1f} |")

    tsmc = next(row for row in rows if row[0] == "tsmc")
    rate = tsmc[5] / args.runs
    if not 0.05 <= rate <= 0.15:
        raise SystemExit(f"TSMC normal T7 combined end-state rate {rate:.1%} is outside the 5–15% target")
    print(f"PASS: TSMC normal T7 combined end-state rate = {rate:.1%} ({tsmc[5]}/{args.runs})")


if __name__ == "__main__":
    main()
