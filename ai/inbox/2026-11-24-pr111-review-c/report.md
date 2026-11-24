# 2026-11-24-pr111-review-c

=== 回報 ===
任務: 2026-11-24-pr111-review-c
代理: chatgpt
回合: 1
狀態: 部分完成
完成項目: e/g/h 存檔相容性、損壞輸入、測試品質靜態審查
未完成或不確定: 跨版本 fixture、malformed 整合測試、mutation test 未執行
需要審查的地方: F1/F2 阻擋，F5 建議
來源數: 0（無新增外部來源；沿用合併版證據）
附檔: report.md
=== 回報結束 ===

## 來源與範圍

本檔為已交付合併版審查依最新交接單拆分，非第二位獨立審查者、非重新實測。2026-11-24 再查 PR #111 仍 open，HEAD 未變。
- HEAD: be450908ff2bad31ed39de659117d597b483bd29
- PR base: 764f74565a28228a9e8683dd5474d0abe350dd43（未驗證 main 最新 tip）
- 原報告: [report.md](../2026-11-24-pr111-independent-review/report.md)，提交 20c1197121c355c0f0c48ca4fc13bc9d1c825aff。
- 執行環境 git ls-remote 仍失敗：Could not resolve host: github.com。未取得完整 checkout。

## 發現

| 編號 | 嚴重度 | 檔案:行 | 問題 | 最小重現步驟 |
|---|---|---|---|---|
| F1 | 阻擋 | chipwar/scenario.py:546–564; chipwar/engine.py:174–179; chipwar/save.py:19,91–95 | 舊 v9 存檔語意改變。PR #110 的 v9 存檔含 nodes、不含 rivals，原一般對手時程不受節點偏移；新版本載入後仍套用共用節點偏移。 | 在 base 產生任一非 none 且具有非零共享節點偏移的存檔，於 HEAD 載入，比對一般對手時間線。需實際執行跨版本 fixture。 |
| F2 | 阻擋 | chipwar/scenario.py:454–457,528–538,555–556; chipwar/save.py:92–95 | rivals 驗證只檢查型別，不檢查偏移上限、有效 ID、進退場關係。超大整數除以 4 可拋出 OverflowError，save 只攔 ValueError。 | 將合法 mid 存檔 axes.rivals.enter 設為 {"umc":10**500}，期望 ActionError("save_invalid")；按程式路徑會遇到 OverflowError。另 offset={"umc":10000}、未知 ID 會通過形狀檢查。待整合執行。 |
| F5 | 建議 | tests/test_rival_axis.py:159–177 | 進場測試無法抓到完全不出場或任意延遲出場：first 中沒有的對手被過濾；all(empty) 為 True，or first > enter 允許任意延遲。 | 將 comp.update 替換成始終令所有 rival.node=None 的測試替身；first 保持空，moved 非空時末尾斷言仍成立。需以 mutation test 驗證。 |

## 修正建議

- F1：明確區分舊版 v9 缺少 rivals 軸與新版只有共用偏移的語意；保留舊存檔原時程，新增 base→HEAD fixture，不以同版本往返取代跨版本驗證。
- F2：檢查軸 ID、偏移數值和範圍、可用時窗、進退場一致性；拒絕不合法輸入並轉成 save_invalid。應兼顧保存的 world 參數及未來平衡調整，不盲目依當前配置重算。
- F5：分開驗證 active 邊界與首個可生產節點；對應每個預期可出場的對手，避免空集合通過，並測試晚到及缺席。

## 已驗證項目（靜態）

- e. 存檔：形狀型別錯誤有 ValueError → ActionError 路徑，v1–v8 缺少 world 時有 none 預設；實際相容性待測，F1/F2 未通過。
- g. 測試：同版本存檔 round-trip、基本 active 邊界、抽選等有覆蓋；F5 及 malformed 數值、跨版本、極端時窗需補測。GF 測試 exact/n > 0.7 不等同每次完全同步（碰撞順延屬設計允許，仍應測最終上限）。

h. 自選問題為 F1：同版 v9 舊存檔語意漂移，需 base→HEAD 實測。

結論：CHANGES_REQUIRED（靜態）。
