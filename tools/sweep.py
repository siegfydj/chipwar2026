"""Grid-search balance parameters without editing files.

    python tools/sweep.py --runs 30 \
        --set config.opex_rate=0.02,0.025,0.032 \
        --set competitors.settings.player_base_strength=2,2.5,3

Each --set is <file>.<dotted.key>=<comma separated values>, where <file> is a JSON in
chipwar/data without extension. For list files use <file>.*.<key>*=<factors> to scale that
key in every entry, e.g. --set "tech_nodes.*.wafer_price*=1.0,1.2". Prints one line per combination.
"""
from __future__ import annotations

import argparse
import itertools
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import simulate  # noqa: E402
from chipwar import engine  # noqa: E402


def parse(spec: str):
    target, values = spec.split("=", 1)
    fname, key = target.split(".", 1)
    return fname + ".json", key.split("."), [float(v) for v in values.split(",")]


def apply(d, keys, val):
    if keys[0] == "*" and keys[-1].endswith("*"):           # scale key in every list entry
        k = keys[-1][:-1]
        for item in d:
            item[k] = item[k] * val
        return
    node = d
    for k in keys[:-1]:
        node = node[k]
    node[keys[-1]] = val


def run_combo(overrides, runs, seed, policy="competent", difficulty="normal", company="tsmc"):
    orig = engine.load_json

    def patched(name):
        d = orig(name)
        for fname, keys, val in overrides:
            if fname == name:
                apply(d, keys, val)
        return d

    engine.load_json = patched
    try:
        return [simulate.run(seed + i, False, policy, difficulty, company) for i in range(runs)]
    finally:
        engine.load_json = orig


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", action="append", default=[], required=True)
    ap.add_argument("--runs", type=int, default=30)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--policy", default="competent")
    ap.add_argument("--difficulty", default="normal")
    ap.add_argument("--company", default="tsmc")
    a = ap.parse_args()
    specs = [parse(s) for s in a.set]
    for combo in itertools.product(*[vals for _, _, vals in specs]):
        overrides = [(f, k, v) for (f, k, _), v in zip(specs, combo)]
        res = run_combo(overrides, a.runs, a.seed, a.policy, a.difficulty, a.company)
        label = " ".join(f"{'.'.join(k)}={v:g}" for _, k, v in overrides)

        def med(key):
            xs = [r[key] for r in res if r.get(key)]
            return f"{statistics.median(xs):.0f}" if xs else "-"
        failures = sum(r.get("outcome", "term") != "term" for r in res)
        bk = sum(r["outcome"] == "bankruptcy" for r in res)
        dl = sum(r["outcome"] == "delisting" for r in res)
        acq = sum(r["outcome"] == "acquisition" for r in res)
        print(f"{label:60} failures={failures:3}/{len(res)} ({failures / len(res):4.0%}) "
              f"bankruptcy={bk:3} delisting={dl:3} acquisition={acq:3}  "
              f"7nm={med('7nm'):>4} 28nm={med('28nm'):>4}  mcap={statistics.median(r['mcap'] for r in res):9.0f}",
              flush=True)


if __name__ == "__main__":
    main()
