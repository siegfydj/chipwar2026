# PR #111 獨立審查 — 2026-11-24

```text
=== 回報 ===
任務: 2026-11-24-pr111-independent-review
代理: codex
回合: 1
狀態: 部分完成
完成項目: 交接單、PR HEAD / base 原始碼、a～g 靜態審查、邊界反例分析、CI 狀態查詢
未完成或不確定: pytest、lint、T20、跨版本整合測試、CI 完整日誌均未獨立取得
需要審查的地方: F1、F2 阻擋；F3～F5 建議修正或確認規格
來源數: 3（交接單、PR HEAD、main 基準）
附檔: report.md
=== 回報結束 ===
```

- PR: https://github.com/siegfydj/chipwar2026/pull/111
- HEAD: `be450908ff2bad31ed39de659117d597b483bd29`
- Base: `764f74565a28228a9e8683dd5474d0abe350dd43`
- 判定: **CHANGES_REQUIRED（靜態審查；完整執行尚未驗證）**

## 測試與 T20 結果

| 項目 | 獨立驗證 | 作者自述 |
|---|---|---|
| pytest -q | 未執行 | 667 passed |
| python -m chipwar.lint | 未執行 | 0 errors |
| T20 4 公司 × 50 seeds | 未執行 | 200/200 PASS |
| GitHub Actions | workflow failure；job steps 空白，日誌下載 404 BlobNotFound | 作者稱帳單問題 |
 
CI: https://github.com/siegfydj/chipwar2026/actions/runs/45395539634 ，job 138450204559。不能將 CI failure 歸因於程式或帳單，亦不能把作者自述視為獨立測試結果。本環境以 GitHub 唯讀 API 取得原始碼，未取得完整可執行 checkout。本報告的最小反例均標示為靜態推導或待執行，不冒充完整 Python 執行紀錄。

## 發現

| 編號 | 嚴重度 | 檔案:行 | 問題 | 最小重現步驟 |
|---|---|---|---|---|
| F1 | 阻擋 | chipwar/scenario.py:546–564; chipwar/engine.py:174–179; chipwar/save.py:19,91–95 | 舊 v9 存檔語意改變。PR #110 的 v9 存檔含 nodes、不含 rivals，原一般對手時程不受節點偏移；新版本載入後仍套用共用節點偏移。 | 在 base 產生任一非 none 且具有非零共享節點偏移的存檔，於 HEAD 載入，比對一般對手時間線。需實際執行跨版本 fixture。 |
| F2 | 阻擋 | chipwar/scenario.py:454–457,528–538,555–556; chipwar/save.py:92–95 | rivals 驗證只檢查型別，不檢查偏移上限、有效 ID、進退場關係。超大整數除以 4 可拋出 OverflowError，save 只攔 ValueError。 | 將合法 mid 存檔 axes.rivals.enter 設為 {"umc":10**500}，期望 ActionError("save_invalid")；按程式路徑會遇到 OverflowError。另 offset={"umc":10000}、未知 ID 會通過形狀檢查。待整合執行。 |
| F3 | 建議 | chipwar/scenario.py:497–515; tests/test_rival_axis.py:74–77 | 最短在場 4 季在不可行的末期邊界不受保證；draw 將 lo 壓到 hi，而測試只在非零 exit 偏移存在時才檢查。 | 合成對手 enter_year=2030、exit_year=2030，big、end=2030；若 enter 抽到 +1 季，exit 上界為 0，最多只在場 3 季。此為條件式反例，未證實現有正式資料觸發。 |
| F4 | 建議（規格確認） | chipwar/scenario.py:559–568; tests/test_rival_axis.py:86–87 | 節點可同季：tau < prev 時被設為 prev，且測試允許相等。這符合目前「不早於上一節點」文字，不一定是 bug。 | 在合成時間線令兩個相鄰節點原年差 1 年，分別給 +4/-4 季共用偏移且 T>=4，兩節點會被壓為相同時點。正式資料 seed 反例尚待實測。 |
| F5 | 建議 | tests/test_rival_axis.py:159–177 | 進場測試無法抓到完全不出場或任意延遲出場：first 中沒有的對手被過濾；all(empty) 為 True，or first > enter 允許任意延遲。 | 將 comp.update 替換成始終令所有 rival.node=None 的測試替身；first 保持空，moved 非空時末尾斷言仍成立。需以 mutation test 驗證。 |

### 修正建議

- F1：明確區分舊版 v9 缺少 rivals 軸與新版只有共用偏移的語意；保留舊存檔原時程，新增 base→HEAD fixture，不以同版本往返取代跨版本驗證。
- F2：檢查軸 ID、偏移數值和範圍、可用時窗、進退場一致性；拒絕不合法輸入並轉成 save_invalid。應兼顧保存的 world 參數及未來平衡調整，不盲目依當前配置重算。
- F3：進退場需聯合約束，明確處理不可行時窗；即使 exit 偏移為零也要驗證在場期間。
- F4：由規格決定同季是否允許。若允許，不必強制最小間隔。
- F5：分開驗證 active 邊界與首個可生產節點；對應每個預期可出場的對手，避免空集合通過，並測試晚到及缺席。

## 已驗證沒問題（a～g 逐項，範圍限靜態審查）

- a. none：新增亂數不直接消耗 eng.rng；初始化順序有變更，逐位元結果仍需 T20。
- b. RNG：world:{seed}:rivals:{id}:{item} 為獨立 Random 實例（未直接呼叫 axis_rng helper，但鍵語意一致），各對手抽選互不依賴；讀檔以保存軸重套用。
- c. 節點：正常資料歷史節點保留，後續節點夾在首末季，並有非遞減限制；同季允許，見 F4。
- d. 進退場：Rival.active(now) 半開區間在整數年份與舊邏輯一致；已掃描 chipwar Python 模組，未發現遺漏 r.active(eng.year)。最短在場的合成邊界見 F3。
- e. 存檔：形狀型別錯誤有 ValueError → ActionError 路徑，v1–v8 缺少 world 時有 none 預設；實際相容性待測，F1/F2 未通過。
- f. GF：兩筆事件綁 7nm 與 globalfoundries；bound_delta 加總，schedule_events 在初始 want 夾限 ±T。最終 pinned slot 的搜尋範圍可延至 t_end（scenario.py:231–238），所以不能普遍保證碰撞後仍在 ±T；實際出貨資料是否觸發待獨立 sweep。缺少 rival shift 時預設 0，沒有在場檢查；目前 GF 無退場年。GF 當玩家時對手表不含 GF 是正常設計，gf_7nm_decision 仍會使用 GF 軸。
- g. 測試：同版本存檔 round-trip、基本 active 邊界、抽選等有覆蓋；F5 及 malformed 數值、跨版本、極端時窗需補測。GF 測試 exact/n > 0.7 不等同每次完全同步（碰撞順延屬設計允許，仍應測最終上限）。

## 證據與限制

- 交接單: https://github.com/siegfydj/chipwar2026/blob/ai/codex-night-batch/ai/handoffs/2026-11-24-pr111-independent-review.md
- HEAD: https://github.com/siegfydj/chipwar2026/tree/be450908ff2bad31ed39de659117d597b483bd29
- Base: https://github.com/siegfydj/chipwar2026/tree/764f74565a28228a9e8683dd5474d0abe350dd43
- 先前聊天回報中的特定 seed / 季度結果沒有可保存的實際執行日誌，故本檔改為可重現的條件式反例；不宣稱這些 seed 已實跑。
- 初次審查保持唯讀；後續依擁有者要求回寫本報告，不改任何程式、不合併 PR、不推 main。
