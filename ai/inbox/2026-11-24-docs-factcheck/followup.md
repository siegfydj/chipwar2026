# Factcheck follow-up — 2026-11-24

## C01 resolved

SEC Form 8-K Item 5.02 records reinstatement on 2026-11-22; Exhibit 99.1 press release and filing date are 2026-11-23. C01 is now verified for the narrow claim of the announcement, not any unrelated allegations.

- https://www.sec.gov/Archives/edgar/data/1045810/000104581026000090/nvda-20261122.htm
- https://www.sec.gov/Archives/edgar/data/1045810/000104581026000090/nov23pressrelease.htm
- https://www.sec.gov/Archives/edgar/data/1045810/000104581026000090/0001045810-26-000090-index.htm

## Independent simulation still pending

The inbox had no night-matrix-tsmc results at the time of this check. The local container has no repo checkout; git ls-remote fails with "Could not resolve host: github.com". The GitHub connector reads and writes individual text files but does not provide a runnable checkout. No simulation output has been fabricated.

Added reproduce.py in this inbox, a standalone probe against exact main SHA 764f74565a28228a9e8683dd5474d0abe350dd43. It mirrors tools/simulate.py run's game loop, uses the competent policy, normal difficulty, TSMC, none/mid, seeds 1–100 each, all CPU workers by default. It records reason, subtype, final date, fabs including construction, old fabs (node != player best node), both common quartile methods, and repeats mid seeds 1–5. It refuses wrong SHA or dirty checkout. No dependencies installed. The script is source-reviewed, not executed or validated against the engine here.

Classification follows chipwar/engine.py:570–630,688–705, preserving original reason; any unidentified bankruptcy is explicitly unknown. The previous report's F14–F17/C09 remain pending.

## Minimal human support

Preferred: provide a ZIP of pinned main source (git archive --format=zip --output=chipwar-main-764f745.zip 764f74565a28228a9e8683dd5474d0abe350dd43). The assistant can run it locally after verifying provenance; archive lacks .git so reproduce.py's SHA gate would require an explicit alternate verification workflow, not silently skipped.

Alternative: on an authenticated repo host, run (Git Bash/Linux, from repository root):

~~~bash
git fetch origin main ai/codex-night-batch
git worktree add --detach ../chipwar-factcheck-main 764f74565a28228a9e8683dd5474d0abe350dd43
git show a229ea553ef2768b30b7cf68b554f15392ed8f83:ai/inbox/2026-11-24-docs-factcheck/reproduce.py > ../chipwar-factcheck-reproduce.py
python ../chipwar-factcheck-reproduce.py --repo ../chipwar-factcheck-main --out ../chipwar-factcheck-results --workers 0
~~~

Return factcheck.csv and summary.json, or the full error if the probe fails. If the commit is not present locally after fetch, fetch the named remote branch again. No push or merge required. A clean worktree is used to avoid changing the user's working files.

R-032 owner decision: provide the original decision reference only if a formal R-032 claim must remain; otherwise mark it as proposal/owner direction not registered on pinned main. Other static contradictions remain author corrections, not simulation blockers.
