# Central Lead follow-up — 2026-11-26

## Scope and provenance

- Original simulation source SHA: `4061c34d8971b44f4ae8364d308aca2e52eb2797` (V1, before rival-axis change).
- PR #111 final HEAD: `f00327cf0fc5e927ccfe8146e8c35b652b8d248c`; merged as `5f92acf6c7fed28ed32b289bfb6cfdb4a554ec81`.
- Current main at inspection: `d102845ff3f6010f2a868d29dc1e20c4864f18e6`.
- #113 HEAD: `2267bb0e7d3c67a59e23d004cfa7b615511ebbbd`; #114 HEAD: `a3ec06eb8d12fb174d432fd347f6e048d3c63059`.
- No merge, no engine changes, no final balance recommendation.

## PR #111 revised HEAD review

Retrieved the actual diff from the independently reviewed old HEAD `be450908ff2bad31ed39de659117d597b483bd29` to final HEAD. Also retrieved GitHub CI run [45608489132](https://github.com/siegfydj/chipwar2026/actions/runs/45608489132), build job 139185510425. The job logs explicitly show 681 passed in 35.96s, T20 200/200 exact paired matches and difference_count=0, and lint sections with zero errors (three T17 hardware warnings). This is observed CI execution on the final HEAD, not a new independently run suite.

| Original finding | Final-head disposition |
|---|---|
| F1 old v9 save changes rival timelines | Fixed in code: save.from_dict inserts frozen flag for old shifted worlds without rivals axis; apply_rival_years restores original rival dates. Regression test added. The previously archived cross-version fixture has not been independently replayed on this final HEAD. |
| F2 huge integer/unknown rival ID | Original concrete examples addressed by 200-quarter absolute cap and unknown-ID rejection; regression tests cover huge integer, unknown ID, frozen=false. Residual semantic validation remains: enter/exit values within 200 but outside actual time_quarters are accepted by shape validation and applied without clamping (scenario.py 535–577). A mid save with a known rival and enter=200 is a static counterexample, not newly executed. A cap against overflow is not proof of validity against the selected level, presence, or dates. Do not claim full malformed-input verification. |
| F3 short/late presence | Revised joint entry/exit bounds, plus late and short-presence regression tests; CI passes. |
| F4 same-quarter moved nodes | Owner's 2026-11-25 gap ruling implemented, allowing final-quarter exception; regression tests added. |
| F5 vacuous entry assertion | New independently calculated expected first/last quarter and mutation-like broken update tests for absent/late/staying rivals; CI passes. |
| GF bound event | Final tests explicitly assert abs(t1-t0)<=T for the two GF events over 60 seeds per company/level; CI passes. Not a proof for every seed or arbitrary synthetic collision. |

Conclusion: **APPROVE_WITH_SCOPE for resolution of the concrete original F1, F3–F5 regression findings and observed final-head CI; F2 semantic residual remains a follow-up QA issue.** This is post-merge review, not authorization to merge again or modify rules. Recommend a small follow-up test of level-aware offsets and enter/exit ordering, with an explicit legacy compatibility policy.

## Docs factcheck follow-up

Original independent evidence is already preserved on main:
`ai/inbox/2026-11-24-docs-factcheck/handoff-lead.md` and `simulation-evidence.tar.gz`. The handoff records 200 V1 games (100 each none/mid), 5/5 replay and 10/10 native cross-check; none 91/100 survive and 9/100 fail; mid 56/100 survive and 44/100 fail. The old none failure-year Q3 is 2018 with inclusive interpolation and 2020.5 with exclusive interpolation, not the claimed 2019 without a specified method. Do not mix these data with V2.

- #113 revised document correctly adds company opex multiplier, marks hypothetical fab name collision and trading opportunity as inference, clarifies exit year, and uses fee proportion consistently. Remaining: update the old 100-seed figures as independently reproduced **on the old version only**, link the archived evidence, keep new-version retest separate; describe selling fabs as a hypothesis until a trading-enabled experiment exists.
- #114 revised document corrects role flags vs real identities, optional fictionalization, effect multiplier range, R-032 registration, cross-company continuation as unimplemented, and revised rival-axis status. Remaining: the acquisition rule still omits the listed-company/estimable-rival preconditions and the market-share denominator includes the player (as identified in the original C07/C08 review). The Q3 claim requires an explicit method and provenance. Independent external verification of the cited news is not repeated here; the game should not treat allegations as fact.
- Both PRs remain open; no changes to their source files and no merge. Recommend scoped corrections and links to the preserved V1 evidence rather than another redundant simulation. The docs should clearly distinguish old-engine reproduced data and a current-engine retest.

## Central run queue

- PoC run 45816381761, 134 rows, 9 tests passed, 24 s.
- RD initial run 45827013944 stopped at Python setup, zero continuation rows.
- RD corrected run 45844935533: exact Python 3.13.5 on Ubuntu 24.04; 224-row replay hash verified against original checkpoint, then 7 company shards dispatched.
- Remaining run 45845351564: queued behind RD with 8 baseline and 3 event ablation company jobs; independent cloud baseline reproduction is necessary because the existing local 12,800-row CSV is not accessible through GitHub or authorized Library materialization. Do not double count the local run.
- Final status depends on actual artifacts, validation and archival. No claim that queued simulations completed.
