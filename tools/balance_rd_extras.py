"""Balance check for rd_team / rd_materials (2026-12-02): competent bot, off vs mat vs team vs both.
The flat-fee bot hires the best pct-per-cost candidate when cash > 4x fee + 30; under cost_model "salary"
it hires only when the expected saving beats 1.5x the salary and keeps 8 quarters of salary in cash. Prints failures and median milestone years.
Modes: off, mat, team, both use the shipped cost_model; team_flat / both_flat force the 2026-12-02 flat fee.
usage: python tools/balance_rd_extras.py 60 [mode,mode,...]
"""
import sys, statistics, multiprocessing as mp
sys.path.insert(0, '.'); sys.path.insert(0, 'tools')
import simulate as S
from chipwar import SemiconductorEngine, rd_team as rdt
MODE = None
class E(SemiconductorEngine):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        if MODE in ("mat", "both", "both_flat"): self.cfg["rd_materials"]["enabled"] = True
        if MODE in ("team", "both", "team_flat", "both_flat"):
            self.cfg["rd_team"]["enabled"] = True
            if MODE.endswith("_flat"): self.cfg["rd_team"]["cost_model"] = "flat"
            rdt.refresh_pool(self)
orig = S.bot_turn
def value(g, c):
    """Expected R&D saving per quarter: pct x the dearest available tech of the specialty, spread over 8 quarters."""
    ks = rdt.SPECIALTIES[c["spec"]]["kinds"]
    costs = [g.tech_cost(t) for t in g.research_targets() if g.techs.techs[t]["kind"] in ks]
    return c["pct"] * (max(costs) if costs else 0.0) / 8
def bot(g):
    if rdt.enabled(g) and g.player.recruit_pool and not g.pending_event and len(g.player.rd_team) < rdt.max_team(g):
        if rdt.salary_model(g):    # salary model: hire only when the saving beats the salary by half
            c = max(g.player.recruit_pool, key=lambda c: value(g, c) - rdt.salary(g, c["rarity"]))
            ok = value(g, c) > 1.5 * rdt.salary(g, c["rarity"])
        else:
            c = min(g.player.recruit_pool, key=lambda x: x["cost"] / x["pct"])
            ok = True
        if ok and g.player.cash > 4 * c["cost"] + 30 + 8 * rdt.salary(g, c["rarity"]):
            rdt.hire(g, c["id"])
    return orig(g)
S.SemiconductorEngine = E; S.POLICIES["competent"] = bot
def one(args):
    global MODE; MODE, seed = args
    r = S.run(seed, False)
    return MODE, r
if __name__ == "__main__":  # usage: python tools/balance_rd_extras.py 60
    N = int(sys.argv[1])
    MODES = sys.argv[2].split(",") if len(sys.argv) > 2 else ["off", "mat", "team", "both"]
    jobs = [(m, s) for m in MODES for s in range(N)]
    with mp.Pool(8) as p: out = p.map(one, jobs)
    for m in MODES:
        rs = [r for mm, r in out if mm == m]
        fail = sum(r["outcome"] != "term" for r in rs)
        def med(k):
            xs = [r[k] for r in rs if r.get(k) is not None]; return f"{statistics.median(xs):.0f}(n={len(xs)})" if xs else "-"
        ms = {k: med(k) for k in S.MILESTONES}
        print(m, "fail", fail, "/", len(rs), "mcap", med("mcap"), ms)
