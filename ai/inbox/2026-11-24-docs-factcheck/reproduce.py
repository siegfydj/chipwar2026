"""Independent factcheck probe. Run against the pinned main checkout, not this inbox branch."""
import argparse
import csv
import hashlib
import json
import multiprocessing as mp
import statistics
import subprocess
import sys
from pathlib import Path

EXPECTED = "764f74565a28228a9e8683dd5474d0abe350dd43"

def init(root):
    sys.path[:0] = [root, str(Path(root) / "tools")]

def run(job):
    from simulate import SemiconductorEngine, POLICIES
    offset, seed = job
    g = SemiconductorEngine(seed=seed, difficulty="normal", company="tsmc", offset=offset)
    while not g.game_over:
        POLICIES["competent"](g)
        if g.pending_event:
            continue
        g.step_quarter()
    result = g.end_state_result or {}
    reason = result.get("reason", str(g.game_over))
    outcome = result.get("kind") or ("bankruptcy" if g.game_over == "公司破產" else "term")
    subtype = outcome
    if outcome == "bankruptcy":
        if g.game_over == "公司破產" or "資金缺口" in reason or "funding shortfall" in reason.lower():
            subtype = "liquidity"
        elif "淨值" in reason or "equity" in reason.lower():
            subtype = "negative_equity"
        else:
            subtype = "unknown_bankruptcy"
    return dict(offset=offset, seed=seed, outcome=outcome, subtype=subtype, reason=reason,
                year=int(g.history[-1]["date"][:4]), date=g.history[-1]["date"],
                best_node=g.player.best_node, fabs=len(g.player.fabs),
                old_fabs=sum(f.node != g.player.best_node for f in g.player.fabs))

def summarize(rows):
    out = {}
    for offset in ("none", "mid"):
        items = [r for r in rows if r["offset"] == offset]
        failed = [r for r in items if r["outcome"] != "term"]
        years = sorted(r["year"] for r in failed)
        groups = {}
        for name, group in (("survivors", [r for r in items if r["outcome"] == "term"]), ("failed", failed)):
            groups[name] = dict(n=len(group), mean_fabs=statistics.mean(r["fabs"] for r in group) if group else None,
                                mean_old_fabs=statistics.mean(r["old_fabs"] for r in group) if group else None)
        out[offset] = dict(n=len(items), counts={k:sum(r["subtype"] == k for r in items) for k in sorted({r["subtype"] for r in items})},
                           failure_years=years, min=min(years) if years else None, median=statistics.median(years) if years else None,
                           max=max(years) if years else None,
                           quartiles_inclusive=statistics.quantiles(years,n=4,method="inclusive") if len(years)>1 else None,
                           quartiles_exclusive=statistics.quantiles(years,n=4,method="exclusive") if len(years)>1 else None,
                           fabs=groups)
    return out

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--repo", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--workers", type=int, default=0)
    a = p.parse_args()
    root = str(Path(a.repo).resolve())
    sha = subprocess.check_output(["git","-C",root,"rev-parse","HEAD"],text=True).strip()
    if sha != EXPECTED:
        raise SystemExit("Wrong checkout: " + sha + "; expected " + EXPECTED)
    dirty = subprocess.check_output(["git","-C",root,"status","--porcelain","--untracked-files=all"],text=True)
    if dirty.strip():
        raise SystemExit("Checkout not clean; use a separate git worktree.")
    jobs = [(o,s) for o in ("none","mid") for s in range(1,101)]
    with mp.Pool(a.workers or mp.cpu_count(), initializer=init, initargs=(root,)) as pool:
        rows = pool.map(run,jobs)
    init(root)
    replay = [run(("mid",s)) == rows[99+s] for s in range(1,6)]
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    csv_path = out / "factcheck.csv"
    with csv_path.open("w",encoding="utf-8",newline="") as f:
        w = csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    report = dict(main_sha=sha, python=sys.version, policy="competent", difficulty="normal",
                  company="tsmc", seeds="1-100", replay_mid_1_5=replay,
                  csv_sha256=hashlib.sha256(csv_path.read_bytes()).hexdigest(), summary=summarize(rows))
    (out/"summary.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False,indent=2))
    if not all(replay):
        raise SystemExit("Replay mismatch")

if __name__ == "__main__":
    main()
