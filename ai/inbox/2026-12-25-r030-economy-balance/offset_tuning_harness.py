"""R-030 offset tuning harness (2026-12-30): variants = history_offset overrides + axes switched off; offset mid unless
'offset' is given. Usage: python offset_tuning_harness.py sweep_g4.json 1-300
Prints failure rates and the difference from the offset-none reference (seeds 1-300 unless a variant gives 'ref')."""
import sys, json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]   # repo root
sys.path.insert(0, str(ROOT))
import chipwar.engine as em
from chipwar import scenario
from tools.simulate import run
ORIG_LT, ORIG_LJ = scenario._level_table, em.load_json
SAVED = {k: getattr(scenario, k) for k in ("with_nodes", "with_rivals", "with_events", "with_economy")}
ALL = ["tsmc","umc","chartered","samsung","globalfoundries","smic","intel_foundry","startup"]
NONE = {"tsmc":9.7,"umc":31.0,"chartered":53.0,"samsung":13.3,"globalfoundries":23.0,"smic":32.3,"intel_foundry":0.0,"startup":74.0}

def setup(v):
    ov, off = v.get("set", {}), set(v.get("off", []))
    def merge(d):
        d = dict(d)
        for k, x in ov.items():
            d[k] = x
        return d
    scenario._level_table = lambda: merge(ORIG_LT())
    def lj(name):
        d = ORIG_LJ(name)
        if name == "config.json":
            d = dict(d); d["history_offset"] = merge(d["history_offset"])
        return d
    em.load_json = lj
    for k, f in SAVED.items():
        ax = k[5:]
        setattr(scenario, k, (lambda w, *a, **kw: w) if ax in off else f)

def job(a):
    vi, v, comp, seed, policy = a
    setup(v)
    r = run(seed, False, policy, "normal", comp, v.get("offset", "mid"))
    return (vi, comp, r["outcome"] != "term")

if __name__ == "__main__":
    variants = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    lo, hi = map(int, sys.argv[2].split("-"))
    policy = "competent"
    jobs = [(i, v, c, s, v.get("policy", policy)) for i, v in enumerate(variants) for c in v.get("companies", ALL) for s in range(lo, hi + 1)]
    with ProcessPoolExecutor(15) as p:
        res = list(p.map(job, jobs, chunksize=10))
    n = hi - lo + 1
    base = variants[0].get("base") if variants else None
    for i, v in enumerate(variants):
        comps = v.get("companies", ALL)
        row = {c: 100 * sum(f for vi, cc, f in res if vi == i and cc == c) / n for c in comps}
        ref = v.get("ref", NONE)
        ok = ("tsmc" not in row or 5 <= row["tsmc"] <= 15) and all(abs(row[c] - ref[c]) <= 10 for c in comps if c != "tsmc" and c in ref)
        print(f"{v.get('name', i):28s} " + " ".join(f"{c[:5]}={row[c]:.1f}({row[c]-ref.get(c,0):+.1f})" for c in comps) + (" PASS" if ok and len(comps) == 8 else ""), flush=True)
