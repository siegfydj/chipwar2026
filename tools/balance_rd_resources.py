"""R-035 balance report: competent bot, every company, rd_resources off vs on (alone, with the R&D team on the
salary model, and with team + rd_materials). Prints failures (any outcome but "term"), median market cap and
median milestone years per company and mode, and the R-030-style gate: TSMC failure 5-15%, every other company
within +-10pp of "off". The R&D-team hiring rule is the value-aware bot of tools/balance_rd_extras.py.
usage: python tools/balance_rd_resources.py 100 [mode,mode,...] [company,company,...]
"""
import json, sys, statistics, multiprocessing as mp
from pathlib import Path
sys.path.insert(0, '.'); sys.path.insert(0, 'tools')
import simulate as S
import balance_rd_extras as B
from chipwar import SemiconductorEngine, rd_team as rdt

ROOT = Path(__file__).resolve().parents[1]
MODES = ("off", "res", "res_team", "res_all")
MODE = None


class E(SemiconductorEngine):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        if MODE in ("res", "res_team", "res_all"):
            self.cfg["rd_resources"]["enabled"] = True
        if MODE in ("res_team", "res_all"):
            self.cfg["rd_team"]["enabled"] = True
            rdt.refresh_pool(self)
        if MODE == "res_all":
            self.cfg["rd_materials"]["enabled"] = True


S.SemiconductorEngine = E
B.S.SemiconductorEngine = E
S.POLICIES["competent"] = B.bot


def one(args):
    global MODE
    MODE, company, seed = args
    return (MODE, company), S.run(seed, False, company=company)


def companies():
    data = json.loads((ROOT / "chipwar" / "data" / "companies.json").read_text(encoding="utf-8"))
    rows = data if isinstance(data, list) else data["companies"]
    return [c["id"] for c in rows]


if __name__ == "__main__":
    n = int(sys.argv[1])
    modes = sys.argv[2].split(",") if len(sys.argv) > 2 else list(MODES)
    cos = sys.argv[3].split(",") if len(sys.argv) > 3 else companies()
    jobs = [(m, c, s) for m in modes for c in cos for s in range(n)]
    with mp.Pool() as p:
        out = p.map(one, jobs)
    res = {}
    for k, r in out:
        res.setdefault(k, []).append(r)

    def med(rs, k):
        xs = [r[k] for r in rs if r.get(k) is not None]
        return f"{statistics.median(xs):.0f}" if xs else "-"
    print("| company | mode | fail | mcap | 28nm | 7nm | gate |")
    print("|---|---|---|---|---|---|---|")
    for c in cos:
        base = sum(r["outcome"] != "term" for r in res.get(("off", c), [])) / n if ("off", c) in res else None
        for m in modes:
            rs = res[(m, c)]
            f = sum(r["outcome"] != "term" for r in rs) / n
            if c == "tsmc":
                gate = "PASS" if 0.05 <= f <= 0.15 else "FAIL"
            else:
                gate = "-" if base is None or m == "off" else ("PASS" if abs(f - base) <= 0.10 + 1e-9 else "FAIL")
            print(f"| {c} | {m} | {f:.0%} | {med(rs, 'mcap')} | {med(rs, '28nm')} | {med(rs, '7nm')} | {gate} |")
