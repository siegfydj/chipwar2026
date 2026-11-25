"""Single-event isolation for the R-030 event axis: which events drive failures at a given offset?

For one offset (default ``mid``) every event on the world's event axis is tested alone: the other
events of that world are removed, so the failure rate of the variant shows what that one event does
on top of the base game. Reference variants:

    __none__   no axis event at all
    __all__    the unmodified world (every axis event present)
    fixed:<id> / window:<id>   only that event, in its original group

The node axis is switched off by default so only the event axis is measured (``--keep-nodes`` keeps
it). Results do not depend on worker count: each game is seeded by its own seed.

    python tools/night_event_ablation.py run --out out/ablation_mid.csv --offset mid --seeds 1-100 --workers 0
    python tools/night_event_ablation.py summarize out/ablation_mid.csv
"""
from __future__ import annotations

import argparse
import csv
import dataclasses
import os
import sys
import time
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import simulate  # noqa: E402
from chipwar import scenario  # noqa: E402
from chipwar import SemiconductorEngine  # noqa: E402

FIELDS = ["variant", "company", "offset", "policy", "seed", "outcome", "year"]
_STATE: dict = {}


def parse_seeds(text: str) -> list[int]:
    seeds: list[int] = []
    for part in text.split(","):
        if "-" in part:
            low, high = part.split("-", 1)
            seeds.extend(range(int(low), int(high) + 1))
        else:
            seeds.append(int(part))
    return seeds


def variant_ids(offset: str, company: str) -> list[str]:
    axis = SemiconductorEngine(seed=1, offset=offset, company=company).world.axes.get("events")
    if not axis:
        raise SystemExit(f"offset '{offset}' has no event axis; use small, mid or big")
    ids = ["__all__", "__none__"]
    ids += [f"fixed:{key}" for key in sorted(axis["fixed"])]
    ids += [f"window:{key}" for key in sorted(axis["window"])]
    return ids


def run_one(job) -> dict:
    variant, seed, offset, company, policy, keep_nodes = job
    original_events, original_nodes = scenario.with_events, scenario.with_nodes
    if variant != "__all__":
        def only(world, *a, **k):
            built = original_events(world, *a, **k)
            axis = built.axes.get("events")
            if not axis:
                return built
            if variant == "__none__":
                new = {"fixed": {}, "window": {}}
            else:
                group, key = variant.split(":", 1)
                new = {"fixed": {}, "window": {}}
                new[group] = {key: axis[group][key]}
            return dataclasses.replace(built, axes={**built.axes, "events": new})
        scenario.with_events = only
    if not keep_nodes:
        scenario.with_nodes = lambda world, *a, **k: world
    try:
        result = simulate.run(seed, False, policy, "normal", company, offset)
    finally:
        scenario.with_events, scenario.with_nodes = original_events, original_nodes
    return {"variant": variant, "company": company, "offset": offset, "policy": policy, "seed": seed,
            "outcome": result["outcome"], "year": result["year"]}


def cmd_run(args) -> int:
    variants = variant_ids(args.offset, args.company)
    jobs = [(v, s, args.offset, args.company, args.policy, args.keep_nodes)
            for v in variants for s in parse_seeds(args.seeds)]
    workers = args.workers or os.cpu_count() or 1
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    started, done = time.time(), 0
    with out.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        pool = Pool(workers) if workers > 1 else None
        rows = pool.imap(run_one, jobs, chunksize=4) if pool else map(run_one, jobs)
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


def summarize(rows: list[dict]) -> str:
    by_variant: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        by_variant[row["variant"]].append(row)
    fails = {v: sum(r["outcome"] != "term" for r in items) for v, items in by_variant.items()}
    games = {v: len(items) for v, items in by_variant.items()}
    base = fails.get("__none__", 0) / max(1, games.get("__none__", 1))
    lines = ["| variant | games | failures | rate | vs __none__ (pp) |", "|---|---|---|---|---|"]
    for variant in sorted(fails, key=lambda v: (-fails[v] / games[v], v)):
        rate = fails[variant] / games[variant]
        lines.append(f"| {variant} | {games[variant]} | {fails[variant]} | {rate:.0%} | {(rate - base) * 100:+.0f} |")
    return "\n".join(lines)


def cmd_summarize(args) -> int:
    rows: list[dict] = []
    for path in args.csv:
        with open(path, newline="", encoding="utf-8") as handle:
            rows.extend(csv.DictReader(handle))
    print(summarize(rows))
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    run = sub.add_parser("run")
    run.add_argument("--out", required=True)
    run.add_argument("--offset", default="mid")
    run.add_argument("--company", default="tsmc")
    run.add_argument("--policy", default="competent")
    run.add_argument("--seeds", default="1-100")
    run.add_argument("--keep-nodes", action="store_true", help="keep the node axis on (default: off, events only)")
    run.add_argument("--workers", type=int, default=0, help="0 = all CPUs")
    run.set_defaults(func=cmd_run)
    summ = sub.add_parser("summarize")
    summ.add_argument("csv", nargs="+")
    summ.set_defaults(func=cmd_summarize)
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
