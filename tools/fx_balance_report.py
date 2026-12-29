"""PR-010 paired balance report: multi-currency ledger off vs on (docs/design/HISTORY_MODE_FX.md §6).

Same commit, same seeds, same competent bot (fixed 50% hedge / 20% USD retention); only
``config.fx.enabled`` differs. Exchange rates: real monthly history to 2025, then the seeded OU path.
Failure = any non-"term" outcome (bankruptcy, delisting, acquisition); bankruptcy is also listed.

    python tools/fx_balance_report.py --runs 200 --jobs 4 --pass-through 0.5 --out fx_report.json
    python tools/fx_balance_report.py --runs 200 --jobs 8 --offset mid --out fx_report_mid.json   # R-030 FX noise

``--offset`` runs both sides at that R-030 offset level (every axis moves the same way on both sides; with fx on the
rates also carry the economy axis' monthly noise), so the pair still isolates the FX system.
Crisis windows (HISTORY_MODE_FX.md section 6 item 9): failures ending in 1987-1992, 1997-1998 and 2008-2009 are
counted for both sides; tsmc, umc and samsung must not gain failures in them.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import chipwar.engine as engine_module  # noqa: E402
from tools.simulate import run  # noqa: E402

COMPANIES = ("tsmc", "umc", "chartered", "samsung", "globalfoundries", "smic", "intel_foundry", "startup")


def run_mode(enabled: bool, company: str, seed: int, policy: str = "competent", overrides=None,
             offset: str = "none") -> dict:
    original = engine_module.load_json

    def loader(name: str):
        data = original(name)
        if name == "config.json":
            data = dict(data)
            fx = dict(data.get("fx", {}))
            fx["enabled"] = enabled
            fx.update(overrides or {})
            data["fx"] = fx
        return data

    engine_module.load_json = loader
    try:
        return run(seed, False, policy, "normal", company, offset)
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


def _job(a):
    return run_mode(*a)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=50)
    ap.add_argument("--out", default="fx_report.json")
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--pass-through", type=float, default=None, help="override config fx.pass_through")
    ap.add_argument("--companies", default=",".join(COMPANIES))
    ap.add_argument("--offset", default="none", choices=("none", "small", "mid", "big"),
                    help="R-030 offset level for both sides")
    args = ap.parse_args()
    ov = {} if args.pass_through is None else {"pass_through": args.pass_through}
    report, verdicts = {"pass_through": args.pass_through, "offset": args.offset}, []
    seeds = range(1, args.runs + 1)
    pool = ProcessPoolExecutor(args.jobs) if args.jobs > 1 else None
    mapper = pool.map if pool else map
    for company in args.companies.split(","):
        off = list(mapper(_job, [(False, company, s, "competent", ov, args.offset) for s in seeds], **({"chunksize": 8} if pool else {})))
        on = list(mapper(_job, [(True, company, s, "competent", ov, args.offset) for s in seeds], **({"chunksize": 8} if pool else {})))
        so, sn = summary(off), summary(on)
        delta = round(sn["failure_rate"] - so["failure_rate"], 3)
        report[company] = {"off": so, "on": sn, "failure_delta_pp": round(delta * 100, 1)}
        # Gate: FX must not make a company more than 10pp harder (the spec's risk: unexpected failures from FX
        # losses). Easier by more than 10pp is reported as NOTE: 200 chaotic runs carry ~5pp noise per pair.
        ok = delta <= 0.10 + 1e-9
        report[company]["note"] = "easier by more than 10pp" if delta < -0.10 else None
        early = sum(1 for r in on if r["outcome"] != "term" and int(r["year"][:4]) <= 1992)
        early_off = sum(1 for r in off if r["outcome"] != "term" and int(r["year"][:4]) <= 1992)
        report[company]["fail_by_1992"] = {"off": early_off, "on": early}
        if company in ("tsmc", "umc"):      # TWD appreciation 1987-1992 must not add failures
            ok = ok and early <= early_off
        windows = {"1997-1998": (1997, 1998), "2008-2009": (2008, 2009)}
        crisis = {}
        for name, (y0, y1) in windows.items():
            cnt = lambda rows: sum(1 for r in rows if r["outcome"] != "term" and y0 <= int(r["year"][:4]) <= y1)
            crisis[name] = {"off": cnt(off), "on": cnt(on)}
            if company in ("tsmc", "umc", "samsung"):
                ok = ok and crisis[name]["on"] <= crisis[name]["off"]
        report[company]["crisis_failures"] = crisis
        verdicts.append(ok)
        print(f"{company:16} off: fail {so['failure_rate']:.0%} (bk {so['bankruptcy_rate']:.0%}) 28nm {so['28nm']} 7nm {so['7nm']} | "
              f"on: fail {sn['failure_rate']:.0%} (bk {sn['bankruptcy_rate']:.0%}) 28nm {sn['28nm']} 7nm {sn['7nm']} | "
              f"Δfail {delta * 100:+.0f}pp | fail≤1992 {early_off}->{early} "
              f"97-98 {crisis['1997-1998']['off']}->{crisis['1997-1998']['on']} 08-09 {crisis['2008-2009']['off']}->{crisis['2008-2009']['on']} "
              f"{('NOTE easier' if delta < -0.10 else 'OK') if ok else 'CHECK'}")
    report["verdict"] = "PASS" if all(verdicts) else "CHECK"
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print("verdict:", report["verdict"])
    return 0 if report["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
