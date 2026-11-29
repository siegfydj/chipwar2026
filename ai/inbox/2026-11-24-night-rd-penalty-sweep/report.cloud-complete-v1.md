# R&D sweep V1 — 16,800/16,800 measured and independently audited

**Status: COMPLETE SAMPLE GRID; final 0.35 baseline cross-check pending.** No balance change, no coefficient recommendation.

Source `4061c34d8971b44f4ae8364d308aca2e52eb2797`. Cloud [run 45844935533](https://github.com/siegfydj/chipwar2026/actions/runs/45844935533), seven company jobs success. Exact Python 3.13.5, Ubuntu 24.04. Actual 224-row seed-1 replay digest `618743b36fbd9099dc46f601dc1f12c3538be7a9a46587520546bb63028c888f` matches original checkpoint. Original 8,960 + cloud continuation 7,840 = 16,800 unique keys. All eight companies have 100 competent and 50 spam seeds per coefficient/offset. All original six evidence file checksums, all seven artifact manifest CSV digests, and full Cartesian grid independently verified in execution container. Failure = outcome != term. Original raw files preserved byte-for-byte in checkpoint ZIP; merged CSV is sorted by experiment key.

## A. TSMC competent (n=100 each)

| coefficient | none | mid | delta pp |
|---|---:|---:|---:|
|0|0%|0%|0|
|0.10|0%|1%|+1|
|0.15|3%|2%|-1|
|0.20|4%|3%|-1|
|0.25|5%|11%|+6|
|0.30|8%|34%|+26|
|0.35|9%|44%|+35|

## B. Other companies competent mid−none (pp, n=100 per cell)

| coefficient | UMC | Chartered | Samsung | GlobalFoundries | SMIC | Intel Foundry | Startup |
|---|---:|---:|---:|---:|---:|---:|---:|
|0|0|0|0|-5|13|0|2|
|0.10|3|2|0|-5|26|0|6|
|0.15|4|1|-1|-3|21|0|7|
|0.20|13|1|-9|-1|31|0|21|
|0.25|14|3|-5|1|35|0|-16|
|0.30|9|17|-9|2|41|0|-6|
|0.35|8|-20|-4|3|38|0|3|

Formula: 100 × (mid failures/100 − none failures/100).

## C. Spam

Every one of 112 cells (8 companies × 7 coefficients × 2 offsets) has 50/50 failures, all bankruptcy. Total 5,600/5,600. Competent total 11,200: 9,313 term, 1,794 bankruptcy, 93 delisting, 0 acquisition.

## D. Target checks

| coefficient | TSMC mid | max abs other delta pp | TSMC 5–15% | other ≤10pp | spam failures |
|---|---:|---:|---|---|---:|
|0|0%|13|NO|NO|800/800|
|0.10|1%|26|NO|NO|800/800|
|0.15|2%|21|NO|NO|800/800|
|0.20|3%|31|NO|NO|800/800|
|0.25|11%|35|YES|NO|800/800|
|0.30|34%|41|NO|NO|800/800|
|0.35|44%|38|NO|NO|800/800|

None of the tested coefficients meets both competent criteria. These are V1 observations; do not transfer to V2.

## E. Competent mid failure year / failure count / outcome counts

Each cell: median calendar year; failed n; bankruptcy/delisting/acquisition counts. Divide each outcome count by failed n for type shares. Dash = no failures; each source cell contains 100 games.

| coefficient | TSMC | UMC | Chartered | Samsung | GF | SMIC | Intel Foundry | Startup |
|---|---|---|---|---|---|---|---|---|
|0|-;0;0/0/0|-;0;0/0/0|-;0;0/0/0|2022;2;2/0/0|2014;16;14/2/0|2022;36;35/1/0|-;0;0/0/0|2015.5;2;2/0/0|
|0.10|2013;1;1/0/0|2029;3;3/0/0|2013.5;2;2/0/0|2025.5;4;4/0/0|2017.5;20;17/3/0|2022;42;41/1/0|-;0;0/0/0|2017.5;6;5/1/0|
|0.15|2014;2;2/0/0|2029;4;4/0/0|2007;1;1/0/0|2025;4;4/0/0|2017;22;18/4/0|2022;45;43/2/0|-;0;0/0/0|2016;18;16/2/0|
|0.20|2009;3;3/0/0|2029;14;14/0/0|2017.5;6;6/0/0|2026.5;2;2/0/0|2015.5;24;21/3/0|2022;55;52/3/0|-;0;0/0/0|2016;39;36/3/0|
|0.25|2015;11;11/0/0|2029;17;17/0/0|2018;15;14/1/0|2028;3;3/0/0|2014;26;24/2/0|2022;59;56/3/0|-;0;0/0/0|2015.5;50;46/4/0|
|0.30|2013;34;34/0/0|2029;30;30/0/0|2020;29;29/0/0|2025;3;3/0/0|2014;27;25/2/0|2021;65;64/1/0|-;0;0/0/0|2016;65;61/4/0|
|0.35|2013;44;44/0/0|2029;36;36/0/0|2016.5;28;28/0/0|2025;5;5/0/0|2014;28;27/1/0|2022;71;70/1/0|-;0;0/0/0|2014;78;72/6/0|

## Evidence and SHA-256

Original checkpoint ZIP `e8f8d4c902e897800dd9757c0388e06c8f054d7c159c9e3a3078b3d4da14cd40`; original checkpoint retained in the conversation. Merged competent CSV 11,200 rows `aa6c44c3fe838ad6a6f9a708928e0c42b4fcd4605255172940d0f18b67310c7d`; sorted merged spam CSV 5,600 rows `59fc53e5b17af7308dbf2b1fb5a34d3840ffb258066399631b09572dbf0ae952`. Full evidence ZIP 576,952 bytes `820a178438c0e4e55bf8177182c7b9e92df75dd625ed4f4986c82e884899e51c`, delivered in the central conversation; includes original checkpoint ZIP, eight downloaded workflow ZIPs, merge script, complete CSVs and report. GitHub raw archive of newly generated cloud shards is scheduled in remaining run 45845351564; it is not yet confirmed written. Original full checkpoint/merged CSVs are not represented as already committed.

| company | new rows | verified CSV SHA-256 |
|---|---:|---|
|chartered|1120|98a0f2f43adf3b466b1eaa8429233b9e1e0dc1a93a154d9e0ba05690ce607c29|
|globalfoundries|1120|df1bec87ac70617bdf24a2a4c35eaf975ca3eb8e20edf8b742352416791fe518|
|intel_foundry|1120|84c19bbfedf2a7c8c21c92998693282f4349eab8e3b97d33c3e2765060045117|
|samsung|1120|ec04432f4935d354182b5d3dd7acb7cc3aa1f0110cb9d1ba4756f2f7c1c4f38b|
|smic|1120|45b6a8660878bc9c2d7dec8fa5ff79f372981a9116e263f0ae6f5add33ffcea0|
|startup|1120|b6edf26afd3374ca2237948914372a67883ffc4b92a2a3c81e22cafba0e3ddbb|
|umc|1120|0045f441ca0065ed3f45171a37d48affbb573f00b88754d0f7051ec98bba8c2c|

Remaining acceptance gate: compare all 2,400 coefficient-0.35 rows against the complete pinned V1 baseline (same keys and all fields except variant), not merely seed-1 replay. Keep #119 draft. Do not modify game rules, push main or merge. Reproduction helper: `tools/central_rd_merge.py` on central branch.
