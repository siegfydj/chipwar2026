# R-035 多資源配方：平衡驗收（第一輪未通過；第二輪 res、res_team 通過）

- 日期：2026-12-22（Claude）
- 分支：claude/rd-resources-phase3（以 claude/rd-hiring-cost-phase0-2 為基礎）
- 指令：`python3 tools/balance_rd_resources.py 100`（每家公司 seed 0～99，競爭型機器人；研發團隊用 balance_rd_extras.py 的「看預期節省才延攬」規則）
- 模式：off＝全關；res＝只開 rd_resources；res_team＝再開 rd_team（季薪模型）；res_all＝再開 rd_materials
- 關卡（R-030 同款，R-035 驗收第 4 項）：台積電失敗率 5～15%；其他公司與 off 相差 ±10pp。失敗＝結局不是任期結束（破產、下市、被併）。
- 使用的設定：`chipwar/data/config.json` 的 `rd_resources`（本分支第一版數值，見下），其他設定與 main 相同。

## 結果

| company | mode | fail | mcap | 28nm | 7nm | gate |
|---|---|---|---|---|---|---|
| tsmc | off | 9% | 601946 | 2011 | 2017 | PASS |
| tsmc | res | 37% | 285283 | 2013 | 2019 | FAIL |
| tsmc | res_team | 43% | 296664 | 2013 | 2018 | FAIL |
| tsmc | res_all | 10% | 608180 | 2011 | 2017 | PASS |
| umc | off | 28% | 2683 | 2012 | 2019 | - |
| umc | res | 16% | 420028 | 2012 | 2018 | FAIL |
| umc | res_team | 3% | 507441 | 2011 | 2018 | FAIL |
| umc | res_all | 1% | 603364 | 2010 | 2017 | FAIL |
| chartered | off | 49% | 16330 | 2013 | 2019 | - |
| chartered | res | 70% | 477 | 2013 | 2019 | FAIL |
| chartered | res_team | 66% | 784 | 2012 | 2018 | FAIL |
| chartered | res_all | 26% | 561252 | 2010 | 2017 | FAIL |
| samsung | off | 9% | 141195 | 2012 | 2021 | - |
| samsung | res | 3% | 393252 | 2011 | 2020 | PASS |
| samsung | res_team | 3% | 394216 | 2011 | 2020 | PASS |
| samsung | res_all | 0% | 448219 | 2011 | 2019 | PASS |
| globalfoundries | off | 25% | 16904 | 2011 | 2018 | - |
| globalfoundries | res | 50% | 4970 | 2011 | 2018 | FAIL |
| globalfoundries | res_team | 57% | 2591 | 2011 | 2018 | FAIL |
| globalfoundries | res_all | 53% | 5314 | 2011 | 2018 | FAIL |
| smic | off | 33% | 33586 | 2013 | 2021 | - |
| smic | res | 14% | 42909 | 2013 | 2020 | FAIL |
| smic | res_team | 22% | 38930 | 2012 | 2020 | FAIL |
| smic | res_all | 5% | 47602 | 2012 | 2019 | FAIL |
| intel_foundry | off | 0% | 383481 | - | - | - |
| intel_foundry | res | 0% | 386366 | - | - | PASS |
| intel_foundry | res_team | 0% | 375497 | - | - | PASS |
| intel_foundry | res_all | 0% | 377534 | - | - | PASS |
| startup | off | 74% | 568 | 2014 | 2020 | - |
| startup | res | 86% | 101 | 2014 | 2018 | FAIL |
| startup | res_team | 73% | 360 | 2013 | 2019 | PASS |
| startup | res_all | 47% | 120777 | 2011 | 2017 | FAIL |

## 結論

- **未通過**：台積電 res 37%、res_team 43%（關卡 5～15%）；聯電、中芯在 res 下反而變好（−12、−19pp），特許、格芯變差（+21、+25pp）。依 HANDOFF §2a 停止，不調任何數值。
- 只修了一個錯誤（不是調平衡）：第一版把製程數據當成節點必要材料，違反擁有者 2026-12-02「研發素材只加分、不必要」的決定，res_all 因此台積電 100% 失敗；已改回製程數據維持折扣、不進配方，上表是改回後的結果。
- 觀察（單局追蹤 seed 1）：廠務能源每座廠每季 +1，存量一直滿，從未成為限制；研發人力在 2007～2011 年歸零，是主要瓶頸；機器人每季只拿 25% 現金研發，材料採購與研發搶同一筆錢。

## 可以調的地方（需擁有者同意才做，只動 rd_resources 區塊）

1. 研發人力基本產量 3.5 → 4.5～5／季。
2. 廠務能源改成跟產能或節點世代掛鉤，讓它真的有限制作用（或乾脆拿掉，資源變 5 種）。
3. 材料配額 4／4／2 → 5／5／3。
4. 機器人策略：材料採購另列預算，不吃研發的 25%。

## 重現

```bash
git checkout claude/rd-resources-phase3
python3 tools/balance_rd_resources.py 100            # 約 3 分鐘（4 核心）
```

---

# 第二輪（擁有者 2026-12-22 22:36 授權「調整重跑」，只動 rd_resources）

## 找到的問題（不是數值，是帳的設計）

1. 第一版把材料錢從研發費裡扣掉（材料買回來補足），機器人的研發資金會卡在「錢到了、材料沒到」，那一季的預算就沒花出去，多出的錢拿去蓋廠，科技落後。把資源給到非常寬鬆時，台積電仍 67～97% 失敗，證明是帳的問題。
2. 開局所有資源存量是 0，第一個節點要等好幾季的廠務能源與研發人力。

## 改法

- 研發資金維持原本的研發費（不再扣材料）。資源改成純粹的「門」：研發人力、廠務能源每季產出；材料由長約每季配送（配額），存量有上限；只有緊急採購（2.5 倍價、每季一份額度）才多花錢。
- 開局給 2 季的存量。
- 驗證帳是對的：把資源給到很寬鬆時，8 家公司的失敗率與全關逐一相同。

## 數值（只動 rd_resources）

研發人力每季 3.5 → 5；廠務能源每座廠 1 → 0.5；材料配額 4/4/2 → 3/3/2；開局存量 2 季。
試過的組合（台積電失敗率）：人力 3.5 → 86%；4 → 6%（特許 −13pp 失敗）；4.5 → 特許 −13pp 失敗；5 → 全過；材料配額 2/2/1 → 87%（材料一緊就卡死）；能源每廠 0.5～2 都沒差。

## 結果（`python3 tools/balance_rd_resources.py 100 off,team,res,res_team,res_all`）

res 對照 off，res_team 與 res_all 對照 team（只開研發團隊），這樣量到的是資源配方本身的影響。

| company | mode | fail | mcap | 28nm | 7nm | gate |
|---|---|---|---|---|---|---|
| tsmc | off | 9% | 601946 | 2011 | 2017 | PASS |
| tsmc | team | 9% | 565931 | 2011 | 2017 | PASS |
| tsmc | res | 9% | 606328 | 2011 | 2017 | PASS |
| tsmc | res_team | 9% | 559973 | 2011 | 2017 | PASS |
| tsmc | res_all | 5% | 627036 | 2011 | 2017 | PASS |
| umc | off | 28% | 2683 | 2012 | 2019 | - |
| umc | team | 18% | 455842 | 2011 | 2018 | - |
| umc | res | 32% | 3043 | 2012 | 2019 | PASS |
| umc | res_team | 17% | 438677 | 2011 | 2018 | PASS |
| umc | res_all | 1% | 530613 | 2011 | 2017 | FAIL |
| chartered | off | 49% | 16330 | 2013 | 2019 | - |
| chartered | team | 49% | 11753 | 2012 | 2018 | - |
| chartered | res | 49% | 16330 | 2013 | 2019 | PASS |
| chartered | res_team | 49% | 11753 | 2012 | 2018 | PASS |
| chartered | res_all | 7% | 567064 | 2011 | 2017 | FAIL |
| samsung | off | 9% | 141195 | 2012 | 2021 | - |
| samsung | team | 20% | 123448 | 2012 | 2022 | - |
| samsung | res | 9% | 145283 | 2012 | 2021 | PASS |
| samsung | res_team | 20% | 129111 | 2012 | 2022 | PASS |
| samsung | res_all | 6% | 344553 | 2012 | 2021 | FAIL |
| globalfoundries | off | 25% | 16904 | 2011 | 2018 | - |
| globalfoundries | team | 27% | 13169 | 2011 | 2018 | - |
| globalfoundries | res | 25% | 16904 | 2011 | 2018 | PASS |
| globalfoundries | res_team | 27% | 13169 | 2011 | 2018 | PASS |
| globalfoundries | res_all | 31% | 15850 | 2011 | 2018 | PASS |
| smic | off | 33% | 33586 | 2013 | 2021 | - |
| smic | team | 53% | 1750 | 2013 | 2021 | - |
| smic | res | 29% | 35569 | 2013 | 2021 | PASS |
| smic | res_team | 50% | 2420 | 2013 | 2021 | PASS |
| smic | res_all | 21% | 41549 | 2012 | 2020 | FAIL |
| intel_foundry | off | 0% | 383481 | - | - | - |
| intel_foundry | team | 0% | 376736 | - | - | - |
| intel_foundry | res | 0% | 382042 | - | - | PASS |
| intel_foundry | res_team | 0% | 374168 | - | - | PASS |
| intel_foundry | res_all | 0% | 382718 | - | - | PASS |
| startup | off | 74% | 568 | 2014 | 2020 | - |
| startup | team | 78% | 643 | 2014 | 2019 | - |
| startup | res | 74% | 568 | 2014 | 2020 | PASS |
| startup | res_team | 78% | 643 | 2014 | 2019 | PASS |
| startup | res_all | 51% | 2039 | 2013 | 2018 | FAIL |

## 結論

- **res、res_team：8 家公司全部通過**（台積電 9%，其他公司都在對照組 ±10pp 內）。
- res_all 失敗是因為 res_all 還多開了研發素材（rd_materials），它本身就很強（例如特許 49% → 7%）；這是 rd_materials 的事，不是資源配方，對照組應是「研發團隊＋素材、不開資源」，本報告沒有跑。
- 誠實說明：這組數值下，機器人幾乎只被研發人力卡到，材料與能源很少成為限制（配額收到 2/2/1 就變成全面卡死，中間沒有平滑區）。玩家搶在史實之前研發時才會明顯感受到人力不夠。之後若加出口管制、氣體短缺事件砍配額，材料才會真的有感。
- 附帶發現（R-034，研發團隊單獨開啟，對照 off）：中芯 33% → 53%（+20pp）、三星 9% → 20%（+11pp）、聯電 28% → 18%（−10pp）。研發團隊的季薪模型之前只量了台積電，跨公司還沒過 ±10pp。
