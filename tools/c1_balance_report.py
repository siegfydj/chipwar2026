"""T21 C1 paired balance report: card_rules (stance wheel) off vs on (docs/design/CARD_COUNTERS.md §5).

Same commit, same seeds, same competent bot; only ``config.card_rules.enabled`` differs; the bot plays annual meetings with auto_meeting (greedy, now wheel-aware).
Failure = any non-"term" outcome (bankruptcy, delisting, acquisition); bankruptcy is also listed.

    python tools/c1_balance_report.py --runs 50 --out c1_report.json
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

COMPANIES = ("tsmc", "umc", "chartered", "samsung", "globalfoundries", "smic", "intel_foundry", "startup")
TARGETS = {"tsmc": {"fail_min": 0.05, "fail_max": 0.15, "28nm": 2011, "7nm": 2018}}


def run_mode(enabled: bool, company: str, seed: int, policy: str = "competent") -> dict:
    original = engine_module.load_json

    def loader(name: str):
        data = original(name)
        if name == "config.json":
            data = dict(data)
            lic = dict(data.get("card_rules", {}))
            lic["enabled"] = enabled
            data["card_rules"] = lic
        return data

    engine_module.load_json = loader
    try:
        return run(seed, False, policy, "normal", company)
    finally:
        engine_module.load_json = original


def summary(rows: list) -> dict:
    n = len(rows)

    def med(key):
        xs = [r[key] for r in rows if r.get(key) is not None]
        return statistics.median(xs) if xs else None
    outcomes = {k: sum(r["outcome"] == k for r in rows) for k in ("term", "bankruptcy", "delisting", "acquisition")}
    return {"runs": n, **outcomes, "failures": n - outcomes["term"],
            "failure_rate": round((n - outcomes["term"]) / n, 3),
            "bankruptcy_rate": round(outcomes["bankruptcy"] / n, 3),
            "28nm": med("28nm"), "7nm": med("7nm"), "0.18um": med("0.18um")}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=50)
    ap.add_argument("--out", default="c1_report.json")
    args = ap.parse_args()
    report, verdicts = {}, []
    for company in COMPANIES:
        off = [run_mode(False, company, s) for s in range(1, args.runs + 1)]
        on = [run_mode(True, company, s) for s in range(1, args.runs + 1)]
        so, sn = summary(off), summary(on)
        licensed_runs = None
        delta = round(sn["failure_rate"] - so["failure_rate"], 3)
        report[company] = {"off": so, "on": sn, "failure_delta_pp": round(delta * 100, 1)}
        ok = abs(delta) <= 0.10
        if company == "tsmc":
            t = TARGETS["tsmc"]
            ok = ok and t["fail_min"] <= sn["failure_rate"] <= t["fail_max"] \
                and sn["28nm"] is not None and abs(sn["28nm"] - t["28nm"]) <= 1 \
                and sn["7nm"] is not None and abs(sn["7nm"] - t["7nm"]) <= 1
        verdicts.append(ok)
        print(f"{company:16} off: fail {so['failure_rate']:.0%} (bk {so['bankruptcy_rate']:.0%}) 28nm {so['28nm']} 7nm {so['7nm']} | "
              f"on: fail {sn['failure_rate']:.0%} (bk {sn['bankruptcy_rate']:.0%}) 28nm {sn['28nm']} 7nm {sn['7nm']} | "
              f"Δfail {delta * 100:+.0f}pp {'OK' if ok else 'CHECK'}")
    spam = [run_mode(True, "tsmc", s, "spam") for s in range(1, args.runs + 1)]
    spam_fail = summary(spam)["failure_rate"]
    report["spam_bot_on"] = summary(spam)
    print(f"spam bot (negotiation on): fail {spam_fail:.0%} {'OK' if spam_fail >= 0.5 else 'CHECK'}")
    report["verdict"] = "PASS" if all(verdicts) and spam_fail >= 0.5 else "CHECK"
    Path(args.out).write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print("verdict:", report["verdict"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
