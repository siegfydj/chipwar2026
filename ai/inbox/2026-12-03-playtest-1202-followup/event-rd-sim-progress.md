> **後續更新（2026-12-12～12-16）：** 2026-12-12 續作已補上研發倍率夾限（commit `3bce37e`：事件 `rd_cost_mult` 夾在 0.75～1.25，事件×研發團隊×製程數據合計下限 0.5，`config.rd_bonus_floor`）、GIGO／鎖定／詛咒牌卡面（`99c27e3`、`16433d3`），`ai/TASKS.md` 標記 done（`a5ab531`，728 測試通過）。2026-12-15 查證 PR #132 無衝突、CI build 成功。擁有者 2026-12-16 決定以 #132 為主收尾，#134／#136 擱置。本文件於收尾時回寫 inbox；`event_rd_effects` 仍預設關閉。2026-12-11 那次 GitHub 直接寫入本身未跑本地 pytest，之後的 728 測試為 2026-12-12 續作紀錄。

> **套用結果（2026-12-11，寫入後補記）：** 已依 sugnodpen 方案寫入 `chipwar/data/events.json`（PR #132 分支 `claude/project-thread-m4t4zz`，commit `a91140b8ba064090edd8d7fe8b5aef51980fac90`，讀回驗證 24 個 `rd_cost_mult` 效果、與清單逐項一致）。表 1 的 13 個改值＋表 2 的 6 個新增折扣已採納；表 2 的 2 個新增懲罰（tech_transfer 選項 2 的 1.1×、dotcom_bust 選項 1 的 1.05×）**未採納**。`event_rd_effects` 仍預設關閉，本地 pytest 未跑。

# 進度回報：chipwar2026 事件研發數值審查 — 模擬驗證（PR #132）

- 日期：2026-12-10
- Repo：`siegfydj/chipwar2026`，分支 `claude/project-thread-m4t4zz`（PR #132，Draft，head `d96ee73`）
- 依據：審查草稿 `~/workspace/chipwar2026-event-rd-review-draft.md`（表 1：18 個現有效果，13 改、5 維持；表 2：新增 8 個）
- 狀態：**模擬驗證已跑完（試點＋確認 A＋確認 C），sugnodpen 數值已於 2026-12-11 寫入 `events.json`（commit `a91140b`，24 個效果，2 個新增懲罰未加），`event_rd_effects` 仍預設關閉，本地 pytest 未跑。** 本文件為回寫 repo 的 inbox 版本，更新於 2026-12-12。

## 做了什麼

1. **五人小組討論（模擬設計）**：對照組、統計、bot 行為、實作、挑戰者各一。共識：
   - 60 局不夠判失敗率（交接基準 5/60 vs 1/60，Fisher p=0.207，檢定力約 38%），改兩階段：試點 60 局／組（種子 0–59）＋確認 200 局／組（新鮮種子 1000–1199）。
   - 各組同種子配對比較；預先登記主指標失敗率、副指標 7nm 年份與 mcap，方向一致才算支持，不只看 p<0.05。
   - competent bot 原樣測不到選項 2 的折扣（結構上 0%），加開 investor 變體（負擔得起且付完現金 ≥30 億時優先選 rd 折扣選項）測上限。
   - rd_team／rd_materials 第一階段全關（隔離事件效果），第二階段全開測疊加。
2. **本地模擬腳本**：`/tmp/balance_event_rd.py`（不在 repo 內）。單一工作副本＋記憶體 patch（沿用 `balance_rd_extras.py` 先例子類別做法），開跑前斷言 patch 命中、舊值相符、效果總數 18／18／26、指紋 hash，跑前跑後 `git status` 皆乾淨。儀器：覆寫 `add_modifier` 記錄每次 rd 效果觸發，每季快照 `rd_cost_mult` 與實際研發花費。
3. **試點已跑**：60 局／組，A 階段 6 組（off／cur／sug／sugnew × competent，cur／sugnew × investor）＋ B 階段 2 組（sugnew × competent／investor，rd_team＋rd_materials 全開）。原始逐局數據：`/tmp/event_rd_pilot_A.json`、`/tmp/event_rd_pilot_B.json`。
4. **確認跑已跑完**：200 局新鮮種子（1000–1199）× A 階段 6 組，結果見下「確認 A 結果」。原始逐局數據：`/tmp/event_rd_confirm_A.json`（09:11:50 UTC 寫完）、日誌 `/tmp/confirm_A_log.txt`。
5. **確認 C 已跑完**：200 局同批新鮮種子 × 2 組 sugnodpen（表 1＋表 2 扣掉兩個新增懲罰，只留 6 個折扣新增，共 24 個效果），用來隔離懲罰是不是失敗率上升的元兇。原始逐局數據：`/tmp/event_rd_confirm_C.json`（09:14:51 UTC 寫完）、日誌 `/tmp/confirm_C_log.txt`。跑完當下 `ps` 已無模擬進程，`/tmp/chipwar2026` 的 `git status` 乾淨。

## 確認 A 結果（200 局／組，種子 1000–1199，配對比較）

| 組 | 失敗 | 28nm 中位年 | 7nm 中位年 | mcap 中位數 |
|---|---|---|---|---|
| off / competent | 10/200（5.0%） | 2011 | 2018 | 585,125 |
| cur / competent | 9/200（4.5%） | 2011 | 2017 | 606,814 |
| sug / competent | 10/200（5.0%） | 2011 | 2017 | 614,864 |
| sugnew / competent | **16/200（8.0%）** | 2011 | 2017 | 612,420 |
| cur / investor | 14/200（7.0%） | 2011 | 2016 | 641,151 |
| sugnew / investor | 11/200（5.5%） | 2010 | 2015 | 706,658 |

配對差異（同種子比較）：
- cur→sug（competent）：失敗多 1 局（0 好轉／1 惡化）、7nm 平均 −0.17 年（42 局提早、8 局延後）、mcap 中位差 0。**表 1 改值在 200 局下仍幾乎測不到，也沒變壞。**
- cur→sugnew（competent）：失敗多 7 局淨值（3 好轉／10 惡化，新增失敗種子 1019、1043、1048、1057、1106、1126、1162、1175、1191、1197）、7nm 平均 +0.12 年、mcap 平均 −12,581。**完整提案在 competent 下反而更危險。**
- cur→sugnew（investor）：失敗少 3 局淨值（6 好轉／3 惡化）、7nm 平均 −1.07 年（中位 −1，121 局提早、18 局延後）、mcap 中位 +54,660。**只有積極買折扣的玩家才受益。**
- off→cur（competent）：失敗少 1 局淨值、7nm 平均 −0.56 年、mcap 中位 +15,075。現值本身開啟後已有小幅正面效果。
- 懲罰觸發：sugnew／competent 懲罰觸發 524 次（cur 128 次），其中 dotcom_bust 199/200、tech_transfer 200/200——幾乎每局都吃到，符合試點「窮人稅」判斷。
- 最低倍率：sugnew／investor 全域最低 0.394（低於建議下限 0.5）；2026 年後實際研發花費中位數全組皆 0，再次確認 2026 年後兩個折扣幾乎是空氣。

## 確認 C 結果（sugnodpen：表 1＋6 個折扣新增，拿掉兩個懲罰）

| 組 | 失敗 | 28nm 中位年 | 7nm 中位年 | mcap 中位數 |
|---|---|---|---|---|
| sugnodpen / competent | 10/200（5.0%） | 2011 | 2017 | 624,590 |
| sugnodpen / investor | **8/200（4.0%）** | 2010 | 2015 | 704,945 |

配對差異：
- cur→sugnodpen（competent）：失敗多 1 局淨值（0 好轉／1 惡化）、7nm 平均 −0.18 年、mcap 平均 +16,923。**拿掉懲罰後，失敗率回到基準水準。**
- sugnew→sugnodpen（competent）：失敗少 6 局淨值（9 好轉／3 惡化）、7nm 平均 −0.32 年、mcap 平均 +29,504。**懲罰就是 competent 下失敗率 9→16 的主因，隔離成立。**
- cur→sugnodpen（investor）：失敗少 6 局淨值（6 好轉／0 惡化）、7nm 平均 −1.30 年（中位 −1，133 局提早、9 局延後）、mcap 中位 +70,068。**這是全部 8 組裡失敗率最低、且 investor 下受益最大的一組。**
- 懲罰觸發回到 121 次（competent，僅 immersion_litho 既有懲罰）／5 次（investor）；最低倍率仍 0.394（investor），下限 0.5 仍值得加。

## 建議值站得住嗎？——確認後判斷（更新）

9. **採納 sugnodpen，不要照草稿原樣上 sugnew。** 表 1 改值＋6 個折扣新增：competent 下失敗率與現值相當（10 vs 9/200）、mcap ＋約 1.8 萬；investor 下失敗率 14→8/200、7nm 快 1.3 年、mcap ＋約 6.4 萬。兩個新增懲罰（tech_transfer 選項 2 的 1.1×、dotcom_bust 選項 1 的 1.05×）是失敗率上升的主因，建議拿掉或重設計，不要直接上。
10. 其餘試點判斷（第 1–8 點）維持不變，確認跑加強了第 4、6、7 點的證據。

## 試點結果（60 局／組，配對種子 0–59）

| 組 | 失敗 | 28nm 中位年 | 7nm 中位年 | mcap 中位數 |
|---|---|---|---|---|
| off / competent | 5/60（全破產） | 2011 | 2018 | 594,335 |
| cur / competent | 6/60（全破產） | 2011 | 2017 | 608,711 |
| sug / competent | 6/60（全破產） | 2011 | 2017 | 608,117 |
| sugnew / competent | 7/60（6 破產＋1 下市） | 2011 | 2017 | 605,174 |
| cur / investor | 8/60（全破產） | 2011 | 2017 | 631,277 |
| sugnew / investor | 8/60（7 破產＋1 下市） | 2010 | 2015 | 693,078 |
| sugnew / competent / both | **0/60** | 2009 | 2014 | 736,897 |
| sugnew / investor / both | **0/60** | 2009 | 2014 | 789,338 |

配對差異（同種子比較，勝＝該組較好）：
- 7nm 年份 cur→sug（competent）：平均 −0.17 年，中位 0，10 局提早、1 局延後、43 局不變。**表 1 改值在 competent 下幾乎測不到。**
- 7nm 年份 cur→sugnew（investor）：平均 −1.39 年，中位 −1，37 局提早、2 局延後、12 局不變。28nm 平均 −0.87 年。**完整提案在積極買折扣的前提下，研發快約 1–1.4 年。**
- mcap 配對差異：cur→sug（competent）中位 0；cur→sugnew（investor）中位 +55,515，36/60 局為正。
- 失敗率配對：off→cur 多 1 敗（種子 36）；cur→sug 完全相同；sug→sugnew 多 1 敗（種子 3，下市變破產）；investor 比 competent 多 2 敗。**60 局下失敗率差異全在雜訊內，無法下結論。**

## 確認跑結果（200 局／組，新鮮種子 1000–1199，配對比較）

| 組 | 失敗 | 28nm 中位年 | 7nm 中位年 | mcap 中位數 |
|---|---|---|---|---|
| off / competent | 10/200（全破產） | 2011 | 2018 | 585,125 |
| cur / competent | 9/200（全破產） | 2011 | 2017 | 606,814 |
| sug / competent | 10/200（全破產） | 2011 | 2017 | 614,864 |
| sugnew / competent | **16/200（全破產）** | 2011 | 2017 | 612,420 |
| cur / investor | 14/200（全破產） | 2011 | 2016 | 641,151 |
| sugnew / investor | 11/200（10 破產＋1 下市） | 2010 | 2015 | 706,658 |
| sugnodpen / competent（表 1＋6 個新增折扣，不含 2 懲罰） | 10/200（全破產） | 2011 | 2017 | 624,590 |
| sugnodpen / investor | 8/200（7 破產＋1 下市） | 2010 | 2015 | 704,945 |

配對差異（200 局）：
- 7nm 年份 cur→sug（competent）：平均 −0.17 年，**與試點完全相同**，42 局提早、8 局延後、140 局不變。表 1 的效果是真的，但只有約 2 個月。
- 7nm 年份 cur→sugnew（competent）：平均 +0.12 年，57 局提早、49 局延後——折扣與懲罰互相抵銷。
- 7nm 年份 cur→sugnew（investor）：平均 −1.07 年，中位 −1，121 局提早、18 局延後。
- 失敗率配對：sug→sugnew（competent）3 局翻好、9 局翻壞（McNemar 雙尾 p≈0.09）；cur→sugnew 3 對 10。**新增懲罰在 competent 下顯著偏向有害。**
- 拿掉 2 個懲罰後（sugnodpen）：competent 失敗 16→10/200（配對：sugnew 對 sugnodpen，9 局翻好、3 局翻壞），investor 失敗 11→8/200（4 翻好、1 翻壞），7nm 在 investor 下 −1.30 年（133 局提早、9 局延後，全部組別中最佳）。**懲罰是完整提案中唯一有害的成分，折扣部分本身沒問題。**

## 建議值站得住嗎？——最終判斷（試點＋確認，260／200 局）

1. **表 1 改值（sug vs cur）：站得住（無害、微幅加速），但「有感」程度很低。** 失敗率 9→10/200（配對只差 1 局），7nm 平均快 0.17 年（試點與確認完全一致），mcap 配對中位 0。0.9→0.85 的 5pp 差異在現實採用率下就是這麼小。
2. **完整提案（sugnew vs cur）：只有在玩家積極買折扣時才有感。** investor 下 7nm 快 1.07–1.39 年、28nm 快 0.59–0.87 年、mcap 中位 +55k；competent 下幾乎不動。建議值的價值取決於玩家會不會選那些選項，不是倍率本身。
3. **積極買投資選項反而更容易破產。** investor 失敗 14/200，高於 competent 的 9/200（同為 cur 值）；配對 3 翻好、8 翻壞。前期大額投資的現金壓力大過折扣回報，生存看的是現金不是折扣。
4. **新增懲罰是「窮人稅」，不是抉擇——建議不要照草稿原樣採用。** competent 下 dotcom_bust 選項 1 懲罰觸發 199/200（免費選項必選）、tech_transfer 選項 2 懲罰觸發 200/200（選項 1 付不起時被迫選）。種子 3 的對照最極端：cur 值時終局 2nm、mcap 671,121；sugnew 時 16nm 破產，5 次觸發中有 4 次是懲罰。懲罰的設計原意是「選錯邊的代價」，但在 bot 玩法裡它是現金不足時的預設結果。拿掉兩個懲罰後失敗率立刻從 16 回到 10/200。給真人玩家的抉擇意義需另行判斷，**至少 dotcom_bust 選項 1（凍結人事）那個 1.05× 要重想**——它是免費選項，玩家不選它沒有替代方案，懲罰等於無條件課稅。
5. **選項 2 的折扣在 competent 下觸發率是 0。** rand_tax_incentive 選項 2、dotcom_bust 選項 2、表 2 三個隨機事件選項 2，competent 200 局一次都沒選到（選項 1 免費永遠先被選）。表 2 有一半在現實 bot 玩法裡等於沒驗證；只有 investor 下才測得到（隨機事件折扣觸發 239–542 次／200 局）。
6. **tech_transfer 的 0.8× 建議在 competent 下根本拿不到。** 1991 年 bot 現金付不起 25 億引進費（需 ≥83 億），折扣選項觸發率 0/200；investor 下也只有 23/200（11.5%）。草稿把 tech_transfer 列為「早期小額給 0.8」的代表，但這個折扣在實戰中幾乎不存在。早期折扣要生效，得先解決「玩家付不付得起」的問題，不是調倍率。
7. **2026 年後兩個折扣幾乎是空氣。** 所有組別 2026 年後實際研發花費中位數都是 0，只有 6.5–10% 的對局有任何花費。spec_high_na_euv（維持 0.88×12）與 spec_backside_power（建議 0.85×8）對 competent／investor bot 幾乎沒有價值。建議改成其他獎勵，或只留給落後的人類玩家（無法用此 bot 驗證）。
8. **疊加上限是真風險。** sugnew／investor 下全域最低倍率 0.39（無團隊／素材，僅多事件窗口重疊）；sugnew／investor／both 下 0.44。草稿建議的下限 0.5 值得採納。
9. **rd_team＋rd_materials 全開的效果壓過事件數值。** sugnew／competent／both：失敗 0/60（對照組 7/60，配對 7 敗全數翻轉）、7nm 平均快 2.55 年、mcap 配對中位 +141,765。事件研發值是二階調整，團隊／素材才是主導平衡的因子；放行前的安全門應放在疊加上限，而不是表 1 的小數點。

## 推薦採納方案

- **採納**：表 1 的 13 個改值（無害、微幅加速，兩階段複現一致）。
- **採納**：表 2 的 6 個新增折扣（28nm_battle、40nm_ramp、spec_cpo_photonics、三個隨機事件留才／專利折扣）。拿掉懲罰後的版本（sugnodpen）在 competent 與 investor 下都是全部組別中最好或並列最好：失敗 10／8、7nm investor 下快 1.30 年。
- **不採納（至少不照原樣）**：表 2 的 2 個新增懲罰（tech_transfer 選項 2 的 1.1×、dotcom_bust 選項 1 的 1.05×）。它們在 competent 下讓失敗率從 9 升到 16/200，且觸發邏輯是「付不起／免費必選」而非抉擇。
- **建議另議**：2026 年後兩個事件的獎勵形式、研發倍率下限 0.5 是否加入程式、tech_transfer 早期折扣的可及性問題。

## 還沒做什麼

- [x] 確認跑（200 局新鮮種子 1000–1199 × 6 組）結果分析與補入本文件——已完成，見「確認 A 結果」
- [x] 確認 C（sugnodpen，200 局 × 2 組）結果分析與補入本文件——已完成，見「確認 C 結果」；懲罰是失敗率上升主因的隔離成立
- [x] 決定是否採納：(a) 表 1 改值＋6 個折扣新增（sugnodpen，24 個效果）已採納並於 2026-12-11 寫入，兩個新增懲罰未加；(b) 2026 年後兩個事件的獎勵是否改掉（未決）；(c) 研發倍率下限 0.5 是否加入程式（未決）
- [x] 依決定把數值寫進 `chipwar/data/events.json`——已於 2026-12-11 以 GitHub 直接寫入（commit `a91140b`，讀回驗證 24 個效果），本地 pytest 未跑，`event_rd_effects` 保持預設關閉
- [ ] 通過後在 PR #132 補說明，列出 pytest 與模擬結果
- [ ] 卡面驗證（pytest `tests/test_meeting_card_art.py` ＋截圖）尚未跑——卡面本身已在 commit `d39c5a2` 完成，只差驗證

## 交接給下一個 AI

- 審查草稿：`~/workspace/chipwar2026-event-rd-review-draft.md`
- 模擬腳本（本地，不在 repo）：`/tmp/balance_event_rd.py`；試點數據 `/tmp/event_rd_pilot_A.json`、`/tmp/event_rd_pilot_B.json`；確認跑數據 `/tmp/event_rd_confirm_A.json`（200 局 × 6 組，已完成）、`/tmp/event_rd_confirm_C.json`（200 局 × 2 組 sugnodpen，已完成）
- 本地工作副本：`/tmp/chipwar2026`（HEAD `d96ee73`，`git status` 乾淨，跑模擬全程未動 repo）
- 重跑方式：`cd /tmp/chipwar2026 && python3 /tmp/balance_event_rd.py --seeds 60 --arms A`（試點）；`--seeds 200 --seed-offset 1000 --arms A`（確認）；`--arms B`（疊加）
- 專案開發準則：(1) 依要求做，資訊不足直接提問、不亂猜補；(2) 多選擇時用五人小組找最佳解；(3) 額度不足前先中斷，回寫 repo 進度回報與成果紀錄並完成交接 md
