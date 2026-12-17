"""Balance check for rd_team / rd_materials (2026-12-02): competent bot, off vs mat vs team vs both.
The bot hires the best pct-per-cost candidate when cash > 4x fee + 30. Prints failures and median milestone years.
"""
import sys, statistics, multiprocessing as mp
sys.path.insert(0, '.'); sys.path.insert(0, 'tools')
import simulate as S
from chipwar import SemiconductorEngine, rd_team as rdt
MODE = None
class E(SemiconductorEngine):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        if MODE in ("mat", "both"): self.cfg["rd_materials"]["enabled"] = True
        if MODE in ("team", "both"): self.cfg["rd_team"]["enabled"] = True; rdt.refresh_pool(self)
orig = S.bot_turn
def bot(g):
    if rdt.enabled(g) and g.player.recruit_pool and not g.pending_event and len(g.player.rd_team) < 5:
        c = min(g.player.recruit_pool, key=lambda x: x["cost"] / x["pct"])
        if g.player.cash > 4 * c["cost"] + 30:
            rdt.hire(g, c["id"])
    return orig(g)
S.SemiconductorEngine = E; S.POLICIES["competent"] = bot
def one(args):
    global MODE; MODE, seed = args
    r = S.run(seed, False)
    return MODE, r
if __name__ == "__main__":  # usage: python tools/balance_rd_extras.py 60
    N = int(sys.argv[1])
    jobs = [(m, s) for m in ("off", "mat", "team", "both") for s in range(N)]
    with mp.Pool(8) as p: out = p.map(one, jobs)
    for m in ("off", "mat", "team", "both"):
        rs = [r for mm, r in out if mm == m]
        fail = sum(r["outcome"] != "term" for r in rs)
        def med(k):
            xs = [r[k] for r in rs if r.get(k) is not None]; return f"{statistics.median(xs):.0f}(n={len(xs)})" if xs else "-"
        ms = {k: med(k) for k in S.MILESTONES}
        print(m, "fail", fail, "/", len(rs), "mcap", med("mcap"), ms)
