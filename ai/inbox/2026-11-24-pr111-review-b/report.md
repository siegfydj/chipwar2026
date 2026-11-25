# 2026-11-24-pr111-review-b

=== 回報 ===
任務: 2026-11-24-pr111-review-b
代理: chatgpt
回合: 1
狀態: 部分完成
完成項目: c/d/f 夾限、active 呼叫處、GF 綁定靜態審查
未完成或不確定: 合成邊界、GF 最終時窗、實際正式資料反例未整合實跑
需要審查的地方: F3/F4、事件 pinned slot 最終夾限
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
| F3 | 建議 | chipwar/scenario.py:497–515; tests/test_rival_axis.py:74–77 | 最短在場 4 季在不可行的末期邊界不受保證；draw 將 lo 壓到 hi，而測試只在非零 exit 偏移存在時才檢查。 | 合成對手 enter_year=2030、exit_year=2030，big、end=2030；若 enter 抽到 +1 季，exit 上界為 0，最多只在場 3 季。此為條件式反例，未證實現有正式資料觸發。 |
| F4 | 建議（規格確認） | chipwar/scenario.py:559–568; tests/test_rival_axis.py:86–87 | 節點可同季：tau < prev 時被設為 prev，且測試允許相等。這符合目前「不早於上一節點」文字，不一定是 bug。 | 在合成時間線令兩個相鄰節點原年差 1 年，分別給 +4/-4 季共用偏移且 T>=4，兩節點會被壓為相同時點。正式資料 seed 反例尚待實測。 |

## 已驗證項目（靜態）

- c. 節點：正常資料歷史節點保留，後續節點夾在首末季，並有非遞減限制；同季允許，見 F4。
- d. 進退場：Rival.active(now) 半開區間在整數年份與舊邏輯一致；已掃描 chipwar Python 模組，未發現遺漏 r.active(eng.year)。最短在場的合成邊界見 F3。
- f. GF：兩筆事件綁 7nm 與 globalfoundries；bound_delta 加總，schedule_events 在初始 want 夾限 ±T。最終 pinned slot 的搜尋範圍可延至 t_end（scenario.py:231–238），所以不能普遍保證碰撞後仍在 ±T；實際出貨資料是否觸發待獨立 sweep。缺少 rival shift 時預設 0，沒有在場檢查；目前 GF 無退場年。GF 當玩家時對手表不含 GF 是正常設計，gf_7nm_decision 仍會使用 GF 軸。
