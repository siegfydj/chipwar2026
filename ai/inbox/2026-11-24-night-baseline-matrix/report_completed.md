=== 回報 ===
任務: 2026-11-24-night-baseline-matrix
代理: codex
回合: 1
狀態: 完成
完成項目: 前置測試通過；12,800 局矩陣已執行；內建工具的彙整已產生；12800 列格式、鍵值及結局通過檢核；重現性逐欄一致 10/10 列
未完成或不確定: 無
需要審查的地方: 原始 CSV 完整性、算式與重現性、來源 SHA 是否符合審查版本
來源數: 0
附檔: report_completed.md、files/matrix.csv、files/summary.md、files/repro_check.csv
=== 回報結束 ===

# 2026-11-24-night-baseline-matrix — Baseline Matrix 測量報告

- 原始基準工具分支：`ai/codex-night-batch`；交接時 SHA：`4061c34d8971b44f4ae8364d308aca2e52eb2797`
- 實際執行 `git rev-parse HEAD`：`762151b354c07d8e2bcc47ce3a8912a0e5a5e8a6`；當下分支：`ai/codex-night-baseline-matrix-report-20261124`
- UTC 完成時間：`2026-11-24T14:17:01+00:00`
- 指令：`python -m pytest -q tests/test_night_tools.py -p no:cacheprovider`；`python tools/night_matrix.py run --out ai/inbox/2026-11-24-night-baseline-matrix/files/matrix.csv --seeds 1-200 --companies all --offsets none,small,mid,big --policies competent,spam --workers 0`；`python tools/night_matrix.py summarize ai/inbox/2026-11-24-night-baseline-matrix/files/matrix.csv`
- 局數：12,800；每組 200 個 seed；公司 8 × 偏移 4 ×機器人 2 × seed 200。
- 耗時（wall clock）：測試 9.45s、矩陣 180.94s、內建彙整 0.23s、重現 1.66s；合計 192.27s（不含報表生成）。
- 失敗：`outcome != term`；三種失敗為 `bankruptcy`、`delisting`、`acquisition`。

## A. 各公司 × 偏移 × 機器人的失敗率與 Wilson 95% CI

算式：`p = k/n`；`d = 1 + z²/n`；`center = (p + z²/(2n))/d`；`half = z·sqrt[p(1−p)/n + z²/(4n²)]/d`；`CI = [center−half, center+half]`，`z = 1.9599639845`。 其中 `k = 非 term 局數`，`n = 該組總局數 (200)`。

| 公司 | 偏移 | 機器人 | 失敗 k/n | 失敗率 | Wilson 95% CI |
|---|---|---|---:|---:|---|
| tsmc | none | competent | 17/200 | 8.50% | [5.37%, 13.19%] |
| tsmc | none | spam | 200/200 | 100.00% | [98.12%, 100.00%] |
| tsmc | small | competent | 88/200 | 44.00% | [37.30%, 50.93%] |
| tsmc | small | spam | 200/200 | 100.00% | [98.12%, 100.00%] |
| tsmc | mid | competent | 86/200 | 43.00% | [36.33%, 49.93%] |
| tsmc | mid | spam | 200/200 | 100.00% | [98.12%, 100.00%] |
| tsmc | big | competent | 101/200 | 50.50% | [43.63%, 57.35%] |
| tsmc | big | spam | 200/200 | 100.00% | [98.12%, 100.00%] |
| umc | none | competent | 63/200 | 31.50% | [25.46%, 38.23%] |
| umc | none | spam | 200/200 | 100.00% | [98.12%, 100.00%] |
| umc | small | competent | 74/200 | 37.00% | [30.61%, 43.88%] |
| umc | small | spam | 200/200 | 100.00% | [98.12%, 100.00%] |
| umc | mid | competent | 82/200 | 41.00% | [34.42%, 47.92%] |
| umc | mid | spam | 200/200 | 100.00% | [98.12%, 100.00%] |
| umc | big | competent | 96/200 | 48.00% | [41.18%, 54.90%] |
| umc | big | spam | 200/200 | 100.00% | [98.12%, 100.00%] |
| chartered | none | competent | 107/200 | 53.50% | [46.59%, 60.28%] |
| chartered | none | spam | 200/200 | 100.00% | [98.12%, 100.00%] |
| chartered | small | competent | 70/200 | 35.00% | [28.73%, 41.84%] |
| chartered | small | spam | 200/200 | 100.00% | [98.12%, 100.00%] |
| chartered | mid | competent | 63/200 | 31.50% | [25.46%, 38.23%] |
| chartered | mid | spam | 200/200 | 100.00% | [98.12%, 100.00%] |
| chartered | big | competent | 58/200 | 29.00% | [23.15%, 35.64%] |
| chartered | big | spam | 200/200 | 100.00% | [98.12%, 100.00%] |
| samsung | none | competent | 28/200 | 14.00% | [9.87%, 19.49%] |
| samsung | none | spam | 200/200 | 100.00% | [98.12%, 100.00%] |
| samsung | small | competent | 14/200 | 7.00% | [4.22%, 11.41%] |
| samsung | small | spam | 200/200 | 100.00% | [98.12%, 100.00%] |
| samsung | mid | competent | 7/200 | 3.50% | [1.71%, 7.05%] |
| samsung | mid | spam | 200/200 | 100.00% | [98.12%, 100.00%] |
| samsung | big | competent | 11/200 | 5.50% | [3.10%, 9.58%] |
| samsung | big | spam | 200/200 | 100.00% | [98.12%, 100.00%] |
| globalfoundries | none | competent | 47/200 | 23.50% | [18.16%, 29.84%] |
| globalfoundries | none | spam | 200/200 | 100.00% | [98.12%, 100.00%] |
| globalfoundries | small | competent | 40/200 | 20.00% | [15.05%, 26.09%] |
| globalfoundries | small | spam | 200/200 | 100.00% | [98.12%, 100.00%] |
| globalfoundries | mid | competent | 48/200 | 24.00% | [18.61%, 30.37%] |
| globalfoundries | mid | spam | 200/200 | 100.00% | [98.12%, 100.00%] |
| globalfoundries | big | competent | 33/200 | 16.50% | [12.00%, 22.27%] |
| globalfoundries | big | spam | 200/200 | 100.00% | [98.12%, 100.00%] |
| smic | none | competent | 73/200 | 36.50% | [30.14%, 43.37%] |
| smic | none | spam | 200/200 | 100.00% | [98.12%, 100.00%] |
| smic | small | competent | 102/200 | 51.00% | [44.12%, 57.84%] |
| smic | small | spam | 200/200 | 100.00% | [98.12%, 100.00%] |
| smic | mid | competent | 132/200 | 66.00% | [59.19%, 72.21%] |
| smic | mid | spam | 200/200 | 100.00% | [98.12%, 100.00%] |
| smic | big | competent | 140/200 | 70.00% | [63.32%, 75.93%] |
| smic | big | spam | 200/200 | 100.00% | [98.12%, 100.00%] |
| intel_foundry | none | competent | 0/200 | 0.00% | [0.00%, 1.88%] |
| intel_foundry | none | spam | 200/200 | 100.00% | [98.12%, 100.00%] |
| intel_foundry | small | competent | 0/200 | 0.00% | [0.00%, 1.88%] |
| intel_foundry | small | spam | 200/200 | 100.00% | [98.12%, 100.00%] |
| intel_foundry | mid | competent | 0/200 | 0.00% | [0.00%, 1.88%] |
| intel_foundry | mid | spam | 200/200 | 100.00% | [98.12%, 100.00%] |
| intel_foundry | big | competent | 0/200 | 0.00% | [0.00%, 1.88%] |
| intel_foundry | big | spam | 200/200 | 100.00% | [98.12%, 100.00%] |
| startup | none | competent | 151/200 | 75.50% | [69.10%, 80.94%] |
| startup | none | spam | 200/200 | 100.00% | [98.12%, 100.00%] |
| startup | small | competent | 159/200 | 79.50% | [73.37%, 84.51%] |
| startup | small | spam | 200/200 | 100.00% | [98.12%, 100.00%] |
| startup | mid | competent | 144/200 | 72.00% | [65.41%, 77.76%] |
| startup | mid | spam | 200/200 | 100.00% | [98.12%, 100.00%] |
| startup | big | competent | 135/200 | 67.50% | [60.73%, 73.61%] |
| startup | big | spam | 200/200 | 100.00% | [98.12%, 100.00%] |

## B. 稱職機器人相對 none 的失敗率差（百分點）

算式：`Δ(X) = 100 × [k(X)/n(X) − k(none)/n(none)] pp`；每組 n(X) = n(none) = 200；`X = small, mid, big`。

| 公司 | 偏移 X | X 失敗 | none 失敗 | Δ (pp) |
|---|---|---:|---:|---:|
| tsmc | small | 88/200 | 17/200 | +35.50 |
| tsmc | mid | 86/200 | 17/200 | +34.50 |
| tsmc | big | 101/200 | 17/200 | +42.00 |
| umc | small | 74/200 | 63/200 | +5.50 |
| umc | mid | 82/200 | 63/200 | +9.50 |
| umc | big | 96/200 | 63/200 | +16.50 |
| chartered | small | 70/200 | 107/200 | -18.50 |
| chartered | mid | 63/200 | 107/200 | -22.00 |
| chartered | big | 58/200 | 107/200 | -24.50 |
| samsung | small | 14/200 | 28/200 | -7.00 |
| samsung | mid | 7/200 | 28/200 | -10.50 |
| samsung | big | 11/200 | 28/200 | -8.50 |
| globalfoundries | small | 40/200 | 47/200 | -3.50 |
| globalfoundries | mid | 48/200 | 47/200 | +0.50 |
| globalfoundries | big | 33/200 | 47/200 | -7.00 |
| smic | small | 102/200 | 73/200 | +14.50 |
| smic | mid | 132/200 | 73/200 | +29.50 |
| smic | big | 140/200 | 73/200 | +33.50 |
| intel_foundry | small | 0/200 | 0/200 | +0.00 |
| intel_foundry | mid | 0/200 | 0/200 | +0.00 |
| intel_foundry | big | 0/200 | 0/200 | +0.00 |
| startup | small | 159/200 | 151/200 | +4.00 |
| startup | mid | 144/200 | 151/200 | -3.50 |
| startup | big | 135/200 | 151/200 | -8.00 |

## C. 目標對照（是／否與算式，不作調參結論）

| 檢查對象 | 算式／樣本數 | 是否符合 |
|---|---|:---:|
| tsmc，competent，mid 失敗率在 5%～15% | 86/200 = 43.00%；`5 ≤ 100×86/200 ≤ 15` | 否 |
| umc，competent，mid−none 在 ±10pp 內 | `100×(82/200−63/200)=+9.50pp`；`abs(Δ)≤10` | 是 |
| chartered，competent，mid−none 在 ±10pp 內 | `100×(63/200−107/200)=-22.00pp`；`abs(Δ)≤10` | 否 |
| samsung，competent，mid−none 在 ±10pp 內 | `100×(7/200−28/200)=-10.50pp`；`abs(Δ)≤10` | 否 |
| globalfoundries，competent，mid−none 在 ±10pp 內 | `100×(48/200−47/200)=+0.50pp`；`abs(Δ)≤10` | 是 |
| smic，competent，mid−none 在 ±10pp 內 | `100×(132/200−73/200)=+29.50pp`；`abs(Δ)≤10` | 否 |
| intel_foundry，competent，mid−none 在 ±10pp 內 | `100×(0/200−0/200)=+0.00pp`；`abs(Δ)≤10` | 是 |
| startup，competent，mid−none 在 ±10pp 內 | `100×(144/200−151/200)=-3.50pp`；`abs(Δ)≤10` | 是 |
| tsmc，spam，none 仍有失敗 | `200/200 > 0` | 是 |
| tsmc，spam，small 仍有失敗 | `200/200 > 0` | 是 |
| tsmc，spam，mid 仍有失敗 | `200/200 > 0` | 是 |
| tsmc，spam，big 仍有失敗 | `200/200 > 0` | 是 |
| umc，spam，none 仍有失敗 | `200/200 > 0` | 是 |
| umc，spam，small 仍有失敗 | `200/200 > 0` | 是 |
| umc，spam，mid 仍有失敗 | `200/200 > 0` | 是 |
| umc，spam，big 仍有失敗 | `200/200 > 0` | 是 |
| chartered，spam，none 仍有失敗 | `200/200 > 0` | 是 |
| chartered，spam，small 仍有失敗 | `200/200 > 0` | 是 |
| chartered，spam，mid 仍有失敗 | `200/200 > 0` | 是 |
| chartered，spam，big 仍有失敗 | `200/200 > 0` | 是 |
| samsung，spam，none 仍有失敗 | `200/200 > 0` | 是 |
| samsung，spam，small 仍有失敗 | `200/200 > 0` | 是 |
| samsung，spam，mid 仍有失敗 | `200/200 > 0` | 是 |
| samsung，spam，big 仍有失敗 | `200/200 > 0` | 是 |
| globalfoundries，spam，none 仍有失敗 | `200/200 > 0` | 是 |
| globalfoundries，spam，small 仍有失敗 | `200/200 > 0` | 是 |
| globalfoundries，spam，mid 仍有失敗 | `200/200 > 0` | 是 |
| globalfoundries，spam，big 仍有失敗 | `200/200 > 0` | 是 |
| smic，spam，none 仍有失敗 | `200/200 > 0` | 是 |
| smic，spam，small 仍有失敗 | `200/200 > 0` | 是 |
| smic，spam，mid 仍有失敗 | `200/200 > 0` | 是 |
| smic，spam，big 仍有失敗 | `200/200 > 0` | 是 |
| intel_foundry，spam，none 仍有失敗 | `200/200 > 0` | 是 |
| intel_foundry，spam，small 仍有失敗 | `200/200 > 0` | 是 |
| intel_foundry，spam，mid 仍有失敗 | `200/200 > 0` | 是 |
| intel_foundry，spam，big 仍有失敗 | `200/200 > 0` | 是 |
| startup，spam，none 仍有失敗 | `200/200 > 0` | 是 |
| startup，spam，small 仍有失敗 | `200/200 > 0` | 是 |
| startup，spam，mid 仍有失敗 | `200/200 > 0` | 是 |
| startup，spam，big 仍有失敗 | `200/200 > 0` | 是 |

## D. 稱職機器人失敗年份與三種失敗類型

只納入 `policy=competent` 且 `outcome!=term` 的局；年份取 `year` 的西元年，Q1/Q3 使用 `statistics.quantiles(n=4, method="inclusive")`（含端點線性插值），中位用 `statistics.median`。類型占比以同組失敗局數 `f` 為分母，`占比 = 類型局數/f`；沒有失敗局時四分位與占比顯示 `-`。

| 範圍 | 偏移 | 失敗局數 f | 最小 | Q1 | 中位 | Q3 | 最大 | 破產 | 下市 | 併購 |
|---|---|---:|---:|---:|---:|---:|---:|---|---|---|
| 全部 8 家合併 | none | 486 | 2000 | 2014.00 | 2018.00 | 2023.00 | 2030 | 465/486 (95.68%) | 21/486 (4.32%) | 0/486 (0.00%) |
| 全部 8 家合併 | small | 547 | 1997 | 2014.00 | 2018.00 | 2023.00 | 2030 | 522/547 (95.43%) | 25/547 (4.57%) | 0/547 (0.00%) |
| 全部 8 家合併 | mid | 562 | 1996 | 2014.00 | 2018.00 | 2023.00 | 2030 | 542/562 (96.44%) | 20/562 (3.56%) | 0/562 (0.00%) |
| 全部 8 家合併 | big | 574 | 1995 | 2014.00 | 2018.00 | 2023.00 | 2030 | 547/574 (95.30%) | 27/574 (4.70%) | 0/574 (0.00%) |
| tsmc | none | 17 | 2002 | 2014.00 | 2016.00 | 2018.00 | 2026 | 15/17 (88.24%) | 2/17 (11.76%) | 0/17 (0.00%) |
| tsmc | small | 88 | 1998 | 2007.00 | 2013.50 | 2016.00 | 2026 | 80/88 (90.91%) | 8/88 (9.09%) | 0/88 (0.00%) |
| tsmc | mid | 86 | 2001 | 2008.25 | 2013.00 | 2015.00 | 2030 | 81/86 (94.19%) | 5/86 (5.81%) | 0/86 (0.00%) |
| tsmc | big | 101 | 1997 | 2009.00 | 2014.00 | 2017.00 | 2029 | 96/101 (95.05%) | 5/101 (4.95%) | 0/101 (0.00%) |
| umc | none | 63 | 2017 | 2028.00 | 2029.00 | 2030.00 | 2030 | 63/63 (100.00%) | 0/63 (0.00%) | 0/63 (0.00%) |
| umc | small | 74 | 2018 | 2027.00 | 2029.00 | 2030.00 | 2030 | 74/74 (100.00%) | 0/74 (0.00%) | 0/74 (0.00%) |
| umc | mid | 82 | 2016 | 2027.00 | 2029.00 | 2029.00 | 2030 | 82/82 (100.00%) | 0/82 (0.00%) | 0/82 (0.00%) |
| umc | big | 96 | 2012 | 2026.75 | 2028.00 | 2029.00 | 2030 | 94/96 (97.92%) | 2/96 (2.08%) | 0/96 (0.00%) |
| chartered | none | 107 | 2000 | 2014.00 | 2017.00 | 2020.00 | 2028 | 103/107 (96.26%) | 4/107 (3.74%) | 0/107 (0.00%) |
| chartered | small | 70 | 2009 | 2014.25 | 2018.00 | 2020.00 | 2029 | 65/70 (92.86%) | 5/70 (7.14%) | 0/70 (0.00%) |
| chartered | mid | 63 | 1997 | 2014.00 | 2017.00 | 2020.50 | 2028 | 61/63 (96.83%) | 2/63 (3.17%) | 0/63 (0.00%) |
| chartered | big | 58 | 1995 | 2012.00 | 2015.00 | 2017.00 | 2026 | 56/58 (96.55%) | 2/58 (3.45%) | 0/58 (0.00%) |
| samsung | none | 28 | 2019 | 2019.00 | 2024.50 | 2027.25 | 2030 | 27/28 (96.43%) | 1/28 (3.57%) | 0/28 (0.00%) |
| samsung | small | 14 | 2019 | 2019.00 | 2020.00 | 2025.50 | 2029 | 14/14 (100.00%) | 0/14 (0.00%) | 0/14 (0.00%) |
| samsung | mid | 7 | 2019 | 2019.50 | 2020.00 | 2025.00 | 2029 | 7/7 (100.00%) | 0/7 (0.00%) | 0/7 (0.00%) |
| samsung | big | 11 | 2019 | 2022.50 | 2025.00 | 2028.00 | 2030 | 11/11 (100.00%) | 0/11 (0.00%) | 0/11 (0.00%) |
| globalfoundries | none | 47 | 2014 | 2014.00 | 2014.00 | 2018.00 | 2030 | 43/47 (91.49%) | 4/47 (8.51%) | 0/47 (0.00%) |
| globalfoundries | small | 40 | 2014 | 2014.00 | 2016.00 | 2018.00 | 2030 | 39/40 (97.50%) | 1/40 (2.50%) | 0/40 (0.00%) |
| globalfoundries | mid | 48 | 2014 | 2014.00 | 2018.00 | 2018.00 | 2030 | 46/48 (95.83%) | 2/48 (4.17%) | 0/48 (0.00%) |
| globalfoundries | big | 33 | 2014 | 2014.00 | 2014.00 | 2018.00 | 2030 | 31/33 (93.94%) | 2/33 (6.06%) | 0/33 (0.00%) |
| smic | none | 73 | 2014 | 2019.00 | 2022.00 | 2025.00 | 2030 | 72/73 (98.63%) | 1/73 (1.37%) | 0/73 (0.00%) |
| smic | small | 102 | 2014 | 2019.00 | 2022.00 | 2025.00 | 2029 | 100/102 (98.04%) | 2/102 (1.96%) | 0/102 (0.00%) |
| smic | mid | 132 | 2016 | 2019.00 | 2022.00 | 2024.00 | 2030 | 130/132 (98.48%) | 2/132 (1.52%) | 0/132 (0.00%) |
| smic | big | 140 | 2013 | 2018.00 | 2021.00 | 2023.00 | 2029 | 136/140 (97.14%) | 4/140 (2.86%) | 0/140 (0.00%) |
| intel_foundry | none | 0 | - | - | - | - | - | - | - | - |
| intel_foundry | small | 0 | - | - | - | - | - | - | - | - |
| intel_foundry | mid | 0 | - | - | - | - | - | - | - | - |
| intel_foundry | big | 0 | - | - | - | - | - | - | - | - |
| startup | none | 151 | 2006 | 2013.00 | 2016.00 | 2019.00 | 2030 | 142/151 (94.04%) | 9/151 (5.96%) | 0/151 (0.00%) |
| startup | small | 159 | 1997 | 2011.00 | 2014.00 | 2017.00 | 2027 | 150/159 (94.34%) | 9/159 (5.66%) | 0/159 (0.00%) |
| startup | mid | 144 | 1996 | 2010.00 | 2014.00 | 2017.00 | 2030 | 135/144 (93.75%) | 9/144 (6.25%) | 0/144 (0.00%) |
| startup | big | 135 | 2002 | 2011.00 | 2015.00 | 2018.00 | 2029 | 123/135 (91.11%) | 12/135 (8.89%) | 0/135 (0.00%) |

## 重現性檢查

- 台積電 `tsmc`，`mid`，seed 1～5，`competent` 與 `spam`：10/10 列逐欄一致，差異 0 欄。
- 逐欄比較範圍：`variant,company,offset,policy,seed,outcome,end,year,node,mcap,cash,first_profit,0.18um,28nm,7nm`。

## 觀察到的事實（數據描述）

1. 稱職機器人全體失敗 2169/6400（33.89%）；擺爛機器人全體失敗 6400/6400（100.00%）。
2. 台積電 `mid`、稱職機器人失敗 86/200（43.00%）。
3. 其餘七家公司中，`mid−none` 絕對差距最大的是 smic，差距 +29.50pp（單組 n=200）。
4. 四種偏移合併 8 家公司的稱職機器人中，失敗局數最多的偏移是 big，574/1600。
5. 全矩陣結局計數：term=4231；bankruptcy=8476；delisting=93；acquisition=0。

## 原始檔與核對

- `files/matrix.csv`：12,800 局原始 CSV（含標頭）。
- `files/summary.md`：原工具 `summarize` 的輸出。
- `files/repro_check.csv`：台積電 mid、seed 1～5、兩種機器人重跑證據。
- `files/test_night_tools.log`、`files/matrix_run.log`、`files/summary_run.log`、`files/repro_run.log`：各命令與結束碼、耗時。

- 執行器：run_baseline_continue.py；CPU 數：16；整體時間：約 192.76s。
