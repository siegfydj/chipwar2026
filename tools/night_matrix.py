"""Deterministic, sharded, multi-core balance measurement matrix (for long unattended runs).

Runs ``tools/simulate.run`` over companies x offsets x policies x seeds (x optional parameter
overrides), one CSV row per game, then summarizes failure rates. Results never depend on the
worker count or the shard split: every game is seeded by its own seed.

Examples (from the repo root):

    # whole baseline matrix on all cores, 200 seeds
    python tools/night_matrix.py run --out out/matrix.csv --workers 0 --seeds 1-200 \
        --companies all --offsets none,small,mid,big --policies competent,spam

    # one slice of a split job (run the 4 slices on 4 machines / tasks, then merge CSVs)
    python tools/night_matrix.py run --out out/matrix_2of4.csv --shard 2/4 ...

    # parameter sweep (same --set syntax as tools/sweep.py; every value combination is a "variant")
    python tools/night_matrix.py run --out out/rd.csv \
        --set config.rd_early_penalty_per_year=0.15,0.25,0.35 --offsets none,mid --seeds 1-100

    # summary tables (markdown) from one or more CSVs
    python tools/night_matrix.py summarize out/*.csv

A game counts as a failure when its outcome is anything other than ``term`` (bankruptcy,
delisting or acquisition). ``--workers 0`` means one worker per CPU.
"""
from __future__ import annotations

import argparse
import csv
import itertools
import json
import os
import statistics
import sys
import time
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import simulate  # noqa: E402
import sweep  # noqa: E402
from chipwar import engine  # noqa: E402

OFFSETS = ("none", "small", "mid", "big")
FIELDS = ["variant", "company", "offset", "policy", "seed", "outcome", "end", "year", "node",
          "mcap", "cash", "first_profit", *simulate.MILESTONES]


def all_companies() -> list[str]:
    data = json.loads((ROOT / "chipwar" / "data" / "companies.json").read_text(encoding="utf-8"))
    rows = data if isinstance(data, list) else data["companies"]
    return [row["id"] for row in rows]


def parse_seeds(text: str) -> list[int]:
    seeds: list[int] = []
    for part in text.split(","):
        if "-" in part:
            low, high = part.split("-", 1)
            seeds.extend(range(int(low), int(high) + 1))
        else:
            seeds.append(int(part))
    return seeds


def variant_label(over) -> str:
    return ";".join(f"{fname[:-5]}.{'.'.join(keys)}={val:g}" for fname, keys, val in over) or "base"


def build_jobs(companies, offsets, policies, seeds, specs):
    """Fixed, order-stable job list so a shard split is reproducible."""
    grids = [[(fname, keys, val) for val in vals] for fname, keys, vals in specs]   # no specs => one empty combo
    jobs = []
    for combo in itertools.product(*grids):
        for company, offset, policy, seed in itertools.product(companies, offsets, policies, seeds):
            jobs.append((tuple(combo), company, offset, policy, seed))
    return jobs


def run_job(job) -> dict:
    over, company, offset, policy, seed = job
    original = engine.load_json

    def patched(name):
        data = original(name)
        for fname, keys, val in over:
            if fname == name:
                sweep.apply(data, keys, val)
        return data

    engine.load_json = patched
    try:
        result = simulate.run(seed, False, policy, "normal", company, offset)
    finally:
        engine.load_json = original
    row = {"variant": variant_label(over), "company": company, "offset": offset, "policy": policy,
           "seed": seed, "outcome": result["outcome"], "end": result["end"], "year": result["year"],
           "node": result["node"], "mcap": round(result["mcap"], 2), "cash": round(result["cash"], 2),
           "first_profit": result["first_profit"]}
    for milestone in simulate.MILESTONES:
        row[milestone] = result.get(milestone)
    return row


def cmd_run(args) -> int:
    companies = all_companies() if args.companies == "all" else args.companies.split(",")
    offsets = args.offsets.split(",")
    bad = [o for o in offsets if o not in OFFSETS]
    if bad:
        raise SystemExit(f"unknown offset {bad}; use {OFFSETS}")
    policies = args.policies.split(",")
    specs = [sweep.parse(s) for s in args.set]
    jobs = build_jobs(companies, offsets, policies, parse_seeds(args.seeds), specs)
    if args.shard:
        index, total = (int(x) for x in args.shard.split("/"))
        if not 1 <= index <= total:
            raise SystemExit("--shard must look like i/n with 1 <= i <= n")
        jobs = jobs[index - 1::total]
    workers = args.workers or os.cpu_count() or 1
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    started = time.time()
    done = 0
    with out.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        if workers == 1:
            rows = map(run_job, jobs)
            pool = None
        else:
            pool = Pool(workers)
            rows = pool.imap(run_job, jobs, chunksize=4)   # imap keeps job order => identical files
        try:
            for row in rows:
                writer.writerow(row)
                done += 1
                if done % 200 == 0:
                    handle.flush()
                    print(f"{done}/{len(jobs)} games, {time.time() - started:.0f}s", file=sys.stderr, flush=True)
        finally:
            if pool:
                pool.close()
                pool.join()
    print(f"wrote {done} rows to {out} in {time.time() - started:.0f}s with {workers} workers", file=sys.stderr)
    return 0


def read_rows(paths) -> list[dict]:
    rows: list[dict] = []
    for path in paths:
        with open(path, newline="", encoding="utf-8") as handle:
            rows.extend(csv.DictReader(handle))
    return rows


def year_of(text: str) -> int:
    return int(str(text).split()[0])


def summarize(rows: list[dict]) -> str:
    groups: dict[tuple, list[dict]] = defaultdict(list)
    for row in rows:
        groups[(row["variant"], row["policy"], row["offset"], row["company"])].append(row)
    lines = ["| variant | policy | offset | company | games | failures | rate | bankrupt | delisted | acquired | median fail year | median mcap (term) |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for key in sorted(groups):
        items = groups[key]
        failed = [r for r in items if r["outcome"] != "term"]
        term = [float(r["mcap"]) for r in items if r["outcome"] == "term"]
        fail_year = f"{statistics.median(year_of(r['year']) for r in failed):.0f}" if failed else "-"
        mcap = f"{statistics.median(term):.0f}" if term else "-"
        count = lambda name: sum(r["outcome"] == name for r in items)  # noqa: E731
        lines.append("| " + " | ".join([*key, str(len(items)), str(len(failed)), f"{len(failed) / len(items):.0%}",
                                         str(count("bankruptcy")), str(count("delisting")), str(count("acquisition")),
                                         fail_year, mcap]) + " |")
    return "\n".join(lines)


def cmd_summarize(args) -> int:
    rows = read_rows(args.csv)
    print(summarize(rows))
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    run = sub.add_parser("run", help="run the matrix and write a CSV")
    run.add_argument("--out", required=True)
    run.add_argument("--seeds", default="1-100", help="e.g. 1-200 or 1-50,101-150")
    run.add_argument("--companies", default="all", help="'all' or comma separated company ids")
    run.add_argument("--offsets", default="none,mid")
    run.add_argument("--policies", default="competent")
    run.add_argument("--set", action="append", default=[], help="parameter grid, same syntax as tools/sweep.py")
    run.add_argument("--shard", help="i/n: run only slice i of n of the job list")
    run.add_argument("--workers", type=int, default=0, help="0 = all CPUs")
    run.set_defaults(func=cmd_run)
    summ = sub.add_parser("summarize", help="print markdown tables from CSV files")
    summ.add_argument("csv", nargs="+")
    summ.set_defaults(func=cmd_summarize)
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
