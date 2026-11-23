"""T20 deterministic 4-company x 50-seed comparison with approved main baseline.

Run on a PR checkout:
    python tools/t20_compare.py --base-ref <main SHA> --out t20_artifacts

The baseline is checked out separately; both sets run with the identical bot
and source-local data. Every result field is compared, not only failure rates.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

COMPANIES = ("tsmc", "umc", "samsung", "globalfoundries")
SEEDS = range(1, 51)
# Both sides run with the PR-010 FX ledger forced off (it is also off by default, owner decision 2026-11-23), so this
# stays an exact regression check of everything else; FX on is gated by tools/fx_balance_report.py.
COLLECT = """
import json
import chipwar.engine as _engine
_load = _engine.load_json
def _no_fx(name):
    data = _load(name)
    if name == "config.json" and isinstance(data.get("fx"), dict):
        data["fx"]["enabled"] = False
    return data
_engine.load_json = _no_fx
from tools.simulate import run
companies = ("tsmc", "umc", "samsung", "globalfoundries")
rows = {}
for company in companies:
    rows[company] = [run(seed, False, "competent", "normal", company) for seed in range(1, 51)]
print(json.dumps(rows, sort_keys=True, ensure_ascii=False))
"""


def collect(root: Path):
    process = subprocess.run(
        [sys.executable, "-c", COLLECT], cwd=root, text=True,
        capture_output=True, check=True,
    )
    return json.loads(process.stdout)


def summarize(results):
    report = {}
    for company, rows in results.items():
        report[company] = {
            "runs": len(rows),
            "term": sum(row["outcome"] == "term" for row in rows),
            "bankruptcy": sum(row["outcome"] == "bankruptcy" for row in rows),
            "delisting": sum(row["outcome"] == "delisting" for row in rows),
            "acquisition": sum(row["outcome"] == "acquisition" for row in rows),
            "failures": sum(row["outcome"] != "term" for row in rows),
        }
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-ref", required=True)
    parser.add_argument("--out", default="t20_artifacts")
    opts = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    out = (root / opts.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="t20-baseline-") as temporary:
        base = Path(temporary) / "repo"
        subprocess.run(
            ["git", "worktree", "add", "--detach", str(base), opts.base_ref],
            cwd=root, check=True, capture_output=True, text=True,
        )
        try:
            baseline = collect(base)
        finally:
            subprocess.run(["git", "worktree", "remove", "--force", str(base)],
                           cwd=root, check=True, capture_output=True, text=True)
    current = collect(root)
    (out / "baseline.json").write_text(json.dumps(baseline, indent=2, ensure_ascii=False), encoding="utf-8")
    (out / "current.json").write_text(json.dumps(current, indent=2, ensure_ascii=False), encoding="utf-8")
    differences = []
    for company in COMPANIES:
        for seed, (old, new) in enumerate(zip(baseline[company], current[company]), start=1):
            if old != new:
                differences.append({"company": company, "seed": seed, "baseline": old, "current": new})
    summary = {
        "base_ref": opts.base_ref, "companies": list(COMPANIES), "seeds": list(SEEDS),
        "total_pairs": sum(len(rows) for rows in baseline.values()),
        "baseline": summarize(baseline), "current": summarize(current),
        "difference_count": len(differences), "differences": differences,
    }
    (out / "comparison.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "differences"},
                     ensure_ascii=False, indent=2))
    if differences:
        print(f"FAIL: {len(differences)} paired results changed (details in comparison.json)",
              file=sys.stderr)
        return 1
    print("PASS: 200/200 exact per-seed paired results match the baseline")
    return 0


if __name__ == "__main__":
    sys.exit(main())
