"""T21 C5 paired balance report: GIGO off vs on, card_rules on in both (docs/design/GIGO_CARD.md §8).

Same commit, same seeds, same competent bot; only ``config.card_rules.gigo.enabled`` differs.
The bot delegates meetings (auto_meeting), so it never plays GIGO itself; what changes is the
rival's GIGO and any curses. Also reports the mean final support per annual-meeting member and
how often the rival's GIGO fires per meeting.

    python tools/gigo_balance_report.py --runs 50 --difficulty normal --out gigo_report.json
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
from chipwar import negotiation as nego  # noqa: E402
from tools import simulate  # noqa: E402

COMPANIES = ("tsmc", "umc", "chartered", "samsung", "globalfoundries", "smic", "intel_foundry", "startup")
TARGETS = {"fail_min": 0.05, "fail_max": 0.15, "28nm": 2011, "7nm": 2018}
STATS = {"supports": [], "meetings": 0, "rival_gigo": 0}


def _patch_finish():
    orig = nego.finish_meeting

    def finish(eng):
        mt = eng.pending_meeting
        for m in mt["members"]:
            if m.get("rival_id") is not None:
                STATS["supports"].append(float(m["support"]))
            STATS["rival_gigo"] += sum(1 for p in m["plays"] if p["side"] == "rival" and p.get("gigo"))
        STATS["meetings"] += 1
        return orig(eng)
    nego.finish_meeting = finish


def run_mode(gigo_on: bool, company: str, seed: int, difficulty: str, policy: str = "competent") -> dict:
    original = engine_module.load_json

    def loader(name: str):
        data = original(name)
        if name == "config.json":
            data = dict(data)
            cr = dict(data["card_rules"], enabled=True)
            cr["gigo"] = dict(cr["gigo"], enabled=gigo_on)
            data["card_rules"] = cr
        return data

    engine_module.load_json = loader
    try:
        return simulate.run(seed, False, policy, difficulty, company)
    finally:
        engine_module.load_json = original


def summary(rows: list) -> dict:
    n = len(rows)

    def med(key):
        xs = [r[key] for r in rows if r.get(key) is not None]
        return statistics.median(xs) if xs else None
    fails = sum(r["outcome"] != "term" for r in rows)
    return {"runs": n, "failure_rate": round(fails / n, 3), "28nm": med("28nm"), "7nm": med("7nm")}


def batch(gigo_on, company, runs, difficulty, policy="competent"):
    for k in ("supports",):
        STATS[k] = []
    STATS["meetings"] = STATS["rival_gigo"] = 0
    rows = [run_mode(gigo_on, company, s, difficulty, policy) for s in range(1, runs + 1)]
    out = summary(rows)
    out["mean_support"] = round(statistics.mean(STATS["supports"]), 2) if STATS["supports"] else None
    out["rival_gigo_per_meeting"] = round(STATS["rival_gigo"] / STATS["meetings"], 3) if STATS["meetings"] else 0.0
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=50)
    ap.add_argument("--difficulty", default="normal")
    ap.add_argument("--companies", default=",".join(COMPANIES))
    ap.add_argument("--out", default="gigo_report.json")
    args = ap.parse_args()
    _patch_finish()
    report, verdicts = {"difficulty": args.difficulty, "runs": args.runs}, []
    for company in args.companies.split(","):
        so, sn = batch(False, company, args.runs, args.difficulty), batch(True, company, args.runs, args.difficulty)
        delta = round(sn["failure_rate"] - so["failure_rate"], 3)
        sdelta = None if so["mean_support"] is None else round(sn["mean_support"] - so["mean_support"], 2)
        ok = abs(delta) <= 0.10 and (sdelta is None or abs(sdelta) <= 3) and sn["rival_gigo_per_meeting"] <= 1
        if company == "tsmc" and args.difficulty == "normal":
            ok = ok and TARGETS["fail_min"] <= sn["failure_rate"] <= TARGETS["fail_max"] \
                and sn["28nm"] is not None and abs(sn["28nm"] - TARGETS["28nm"]) <= 1 \
                and sn["7nm"] is not None and abs(sn["7nm"] - TARGETS["7nm"]) <= 1
        report[company] = {"off": so, "on": sn, "failure_delta_pp": round(delta * 100, 1), "support_delta": sdelta}
        verdicts.append(ok)
        print(f"{company:16} off fail {so['failure_rate']:.0%} 28nm {so['28nm']} 7nm {so['7nm']} sup {so['mean_support']} | "
              f"on fail {sn['failure_rate']:.0%} 28nm {sn['28nm']} 7nm {sn['7nm']} sup {sn['mean_support']} "
              f"gigo/mtg {sn['rival_gigo_per_meeting']} | Δfail {delta * 100:+.0f}pp Δsup {sdelta} {'OK' if ok else 'CHECK'}",
              flush=True)
    spam = [run_mode(True, "tsmc", s, args.difficulty, "spam") for s in range(1, args.runs + 1)]
    spam_fail = summary(spam)["failure_rate"]
    report["spam_bot_on"] = spam_fail
    print(f"spam bot (gigo on): fail {spam_fail:.0%} {'OK' if spam_fail >= 0.5 else 'CHECK'}")
    report["verdict"] = "PASS" if all(verdicts) and spam_fail >= 0.5 else "CHECK"
    Path(args.out).write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print("verdict:", report["verdict"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
