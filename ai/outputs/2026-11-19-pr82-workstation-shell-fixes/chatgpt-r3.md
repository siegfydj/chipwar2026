## R-020 × R-028：#74 十步教學與 #82 雙模式整合進度（ChatGPT）

**範圍**：這是 #82 分支上的整合，不是把 PR #74 提前合併到 main；合併順序仍 #77 → #75 → #74 → #82。

### 已直接提交
- #82 的 commit `c561a00` 已整合 #74 的 T6 教學：`TUTORIAL`、教學入口、提示遮罩與卡片、僅對新局自動顯示的 `freshGame = !!S && (S.history || []).length === 0` 條件。
- 在每步測量 spotlight 前呼叫 `beRevealTutorialTarget(rawTarget)`：**工作站模式**會切到目標所在的分頁，**單頁全覽**則維持全展開。
- 教學開始記住 `returnView`、`returnLayout`、`returnFocus`；完成／跳過／Esc 後恢復原本的模式與焦點。
- 新增 `tests/test_r020_r028_tutorial.py`：pytest 使用 Node VM 執行現有 router，驗證 10 個教學目標在兩種模式下的顯示路徑，以及新局條件與復原契約。測試使用**真實原始碼路由，但不量測真實像素尺寸**。
- 修正新測試沙箱模擬物件，最新整合 commit `442701ab5468c6729d604f872428857ad0bfe161`。

### CI／證據
- 最新 [GitHub Actions #44553853720](https://github.com/siegfydj/chipwar2026/actions/runs/44553853720) 已通過 lint 與 pytest 階段；T7/T17/T20/建置尚在執行，待同一 HEAD 完整成功才可標「整體通過」。
- #74 原 PR HEAD `cbd7194` 曾有 CI 成功及玩家 UAT（新局／舊存檔、390px 十步教學）。
- 尚缺：**整合版**（即 #82，非單獨 #74）的 390px/1366×768 Playwright、十步聚光框真實寬高、對話框遮擋、英文、切換後輸入保留之獨立瀏覽器驗證。

**狀態**：功能已在 #82 開發分支，尚需 CI 結束及非實作者 Claude 的實際瀏覽器審核。兩個 PR 繼續 Draft；沒有合併 main。
