"""R-030 economy-noise sweep (2026-12-26): offset mid, seeds 1-300, 8 companies; patches scenario._level_table.
Usage: python ai/inbox/2026-12-25-r030-economy-balance/econ_noise_sweep.py "0:0.25,0.05:0.25"  (sigma_frac:theta)"""
import sys, json, itertools
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[3]))   # repo root
from chipwar import scenario
from tools.simulate import run
ORIG = scenario._level_table
COMP = ["tsmc","umc","chartered","samsung","globalfoundries","smic","intel_foundry","startup"]
def job(a):
    sf, th, comp, seed = a
    base = ORIG()
    def lt():
        d = dict(base); d["market_noise_sigma_frac"] = sf; d["market_noise_theta"] = th; return d
    scenario._level_table = lt
    r = run(seed, False, "competent", "normal", comp, "mid")
    return (sf, th, comp, r["outcome"] != "term")
if __name__ == "__main__":
    grid = [tuple(map(float, g.split(":"))) for g in sys.argv[1].split(",")]
    jobs = [(sf, th, c, s) for sf, th in grid for c in COMP for s in range(1, 301)]
    with ProcessPoolExecutor(15) as p:
        res = list(p.map(job, jobs, chunksize=10))
    none = {"tsmc":9.7,"umc":31.0,"chartered":53.0,"samsung":13.3,"globalfoundries":23.0,"smic":32.3,"intel_foundry":0.0,"startup":74.0}
    for sf, th in grid:
        row = {c: 100*sum(f for a,b,cc,f in res if (a,b,cc)==(sf,th,c))/300 for c in COMP}
        ok = 5 <= row["tsmc"] <= 15 and all(abs(row[c]-none[c]) <= 10 for c in COMP if c != "tsmc")
        print(f"sf={sf} th={th} " + " ".join(f"{c[:5]}={row[c]:.1f}({row[c]-none[c]:+.1f})" for c in COMP) + (" PASS" if ok else ""), flush=True)
