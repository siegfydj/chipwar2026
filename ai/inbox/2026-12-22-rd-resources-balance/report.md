# R-035 多資源配方：平衡驗收（未通過，依停止規則停下）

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
