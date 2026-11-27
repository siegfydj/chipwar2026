# RD early penalty sweep — actual partial checkpoint

**Source archive commit SHA:** `4061c34d8971b44f4ae8364d308aca2e52eb2797`. Archive CRC: PASS, git archive ZIP comment matches expected SHA.

**Status: PARTIAL — measured data, not a full matrix.** 8,960/16,800 games complete (53.33%). Competent 3,360/11,200; spam 5,600/5,600. TSMC competent seeds 1–100; every other competent company seeds 1–20. All spam seeds 1–50.

Original engine/configuration unchanged, no packages installed. `--workers 0` (5 visible CPUs, effective cgroup quota 4 cores). Python 3.13.5. `pytest`: 9 passed, 2 warnings in 6.38s (fork deprecation warnings).

Measured sweep wall time (sum of completed batch command durations, excludes analysis/overhead): competent 215.42s; spam 19.18s.

Baseline check: 32/32 rows match the unmodified 0.35 baseline at seed 1 (8 companies × 2 offsets × 2 policies, every output field except variant). Original baseline CSV was not present in the supplied archive. Direct `tools/simulate.py --company tsmc --seed 1` ends `term`, 2030 Q4, node 2nm, mcap 219786.94, cash 16496.81 (CSV values; CLI rounds display).

## A. TSMC competent (complete, 100 seeds per cell)

| Coefficient | none failure | mid failure | mid-none (pp) |
| --- | --- | --- | --- |
| 0.00 | 0/100 (0%) | 0/100 (0%) | +0 |
| 0.10 | 0/100 (0%) | 1/100 (1%) | +1 |
| 0.15 | 3/100 (3%) | 2/100 (2%) | -1 |
| 0.20 | 4/100 (4%) | 3/100 (3%) | -1 |
| 0.25 | 5/100 (5%) | 11/100 (11%) | +6 |
| 0.30 | 8/100 (8%) | 34/100 (34%) | +26 |
| 0.35 | 9/100 (9%) | 44/100 (44%) | +35 |

## B. Other seven companies: competent mid-none (pp), **partial**, n=20 each offset

Each cell = (mid failures − none failures)/20 × 100 pp. Max absolute delta includes ties.

| Coefficient | umc | chartered | samsung | globalfoundries | smic | intel_foundry | startup | max abs pp (companies) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.00 | +0 | +0 | +0 | +0 | +5 | +0 | +0 | 5: smic |
| 0.10 | +0 | +0 | -5 | +5 | +25 | +0 | +0 | 25: smic |
| 0.15 | +0 | +0 | -10 | +5 | +20 | +0 | +30 | 30: startup |
| 0.20 | +0 | -5 | -20 | +10 | +20 | +0 | +40 | 40: startup |
| 0.25 | +15 | +0 | -15 | +15 | +35 | +0 | -15 | 35: smic |
| 0.30 | +0 | +30 | -20 | +15 | +25 | +0 | -15 | 30: chartered |
| 0.35 | +10 | -15 | -15 | +15 | +45 | +0 | +20 | 45: smic |

## C. Spam (complete, 400 games per offset for each coefficient)

| Coefficient | none | mid |
| --- | --- | --- |
| 0.00 | 400/400 (100%) | 400/400 (100%) |
| 0.10 | 400/400 (100%) | 400/400 (100%) |
| 0.15 | 400/400 (100%) | 400/400 (100%) |
| 0.20 | 400/400 (100%) | 400/400 (100%) |
| 0.25 | 400/400 (100%) | 400/400 (100%) |
| 0.30 | 400/400 (100%) | 400/400 (100%) |
| 0.35 | 400/400 (100%) | 400/400 (100%) |

Every spam cell across all 8 companies, 7 coefficients and both offsets: 50/50 bankruptcy. Total 5600/5600.

## D. Target comparison — no coefficient recommendation

| Coefficient | TSMC mid | Other seven (partial only) | Spam fails |
| --- | --- | --- | --- |
| 0.00 | NO: 0/100=0% vs 5–15% | PARTIAL YES: max abs(delta)=5pp vs <= 10pp (n=20; final unknown) | YES: 400/400 and 400/400 failures |
| 0.10 | NO: 1/100=1% vs 5–15% | PARTIAL NO: max abs(delta)=25pp vs <= 10pp (n=20; final unknown) | YES: 400/400 and 400/400 failures |
| 0.15 | NO: 2/100=2% vs 5–15% | PARTIAL NO: max abs(delta)=30pp vs <= 10pp (n=20; final unknown) | YES: 400/400 and 400/400 failures |
| 0.20 | NO: 3/100=3% vs 5–15% | PARTIAL NO: max abs(delta)=40pp vs <= 10pp (n=20; final unknown) | YES: 400/400 and 400/400 failures |
| 0.25 | YES: 11/100=11% vs 5–15% | PARTIAL NO: max abs(delta)=35pp vs <= 10pp (n=20; final unknown) | YES: 400/400 and 400/400 failures |
| 0.30 | NO: 34/100=34% vs 5–15% | PARTIAL NO: max abs(delta)=30pp vs <= 10pp (n=20; final unknown) | YES: 400/400 and 400/400 failures |
| 0.35 | NO: 44/100=44% vs 5–15% | PARTIAL NO: max abs(delta)=45pp vs <= 10pp (n=20; final unknown) | YES: 400/400 and 400/400 failures |

Spam target has no numeric threshold in design; observed failure is 100% across every cell, so failure is observed under both offsets. Other-company target remains unknown at prescribed n=100.

## E. Median failure year, competent mid

Calendar year only; n is number of failed games. TSMC complete (100 games/group); other companies partial (20 games/group).

| Coefficient | tsmc | umc | chartered | samsung | globalfoundries | smic | intel_foundry | startup |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.00 | N/A (n=0) | N/A (n=0) | N/A (n=0) | N/A (n=0) | 2016 (n=2) | 2021 (n=4) | N/A (n=0) | N/A (n=0) |
| 0.10 | 2013 (n=1) | N/A (n=0) | N/A (n=0) | N/A (n=0) | 2018 (n=3) | 2024 (n=5) | N/A (n=0) | N/A (n=0) |
| 0.15 | 2014 (n=2) | N/A (n=0) | N/A (n=0) | N/A (n=0) | 2018 (n=3) | 2025 (n=5) | N/A (n=0) | 2014 (n=7) |
| 0.20 | 2009 (n=3) | N/A (n=0) | N/A (n=0) | N/A (n=0) | 2018 (n=4) | 2023 (n=7) | N/A (n=0) | 2015.5 (n=12) |
| 0.25 | 2015 (n=11) | 2029 (n=3) | 2018 (n=3) | N/A (n=0) | 2018 (n=5) | 2022 (n=11) | N/A (n=0) | 2013.5 (n=10) |
| 0.30 | 2013 (n=34) | 2028 (n=3) | 2019.5 (n=8) | N/A (n=0) | 2018 (n=5) | 2022 (n=10) | N/A (n=0) | 2017 (n=11) |
| 0.35 | 2013 (n=44) | 2029 (n=8) | 2017 (n=6) | N/A (n=0) | 2018 (n=5) | 2022 (n=13) | N/A (n=0) | 2013 (n=17) |

## Observed facts (only measured data)

- At 0.35 TSMC competent mid has 44/100 failures versus none 9/100, a +35pp difference.

- At 0.25 TSMC competent mid has 11/100 failures versus none 5/100; at 0.30 the counts are 34/100 and 8/100.

- TSMC competent mid has 0/100 failures at 0.00, 1/100 at 0.10, 2/100 at 0.15, and 3/100 at 0.20.

- Every spam game ended in bankruptcy, including all 7 coefficient values, 8 companies, both offsets and all 50 seeds.

- 32/32 seed-1 baseline comparisons match (no change to game rules).

## Remaining work and provenance

Other seven companies: seeds 21–100, 7 coefficients × 7 companies × 2 offsets × 80 seeds = **7,840** additional competent games. No sample is duplicated; all remaining cells are known explicitly. Do not treat B/E other-company entries as final or merge this as completed research.

Data files: `files/competent.partial.csv`, `files/spam.csv`, `files/summary.partial.md`, `files/baseline_check.json`, `files/baseline_tsmc_seed1.log`, `files/pytest.log`. All 8,960 original measured rows retained. The full matrix should be computed only after completion.
