# 交接：2026-11-24-pr111-independent-review

【目標】獨立審查 PR #111（R-030 步驟 3b：對手軸），找出實作者（Claude）可能漏掉的錯誤。**唯讀審查，不改程式。**

【背景】
- 專案 `siegfydj/chipwar2026`；PR #111，分支 `r030-rival-axis`，對 `main`，14 個檔案、約 +433／−45。審查時以 PR 目前的 head 為準（寫交接單時是 `be45090`）。
- R-030 史實偏移模式：世界由 `WorldSpec` 的多條「軸」描述（events／nodes／rivals）。偏移「none」必須與合併前**逐位元相同**（T20：4 公司 × 50 seed 配對比較 200/200）。存檔 `VERSION = 9`。
- 對手軸的規則（實作者的設計）：對手的節點年份 = 原年份 + 夾限（共用節點偏移 + 個別偏移）；個別偏移分小 1／中 2／大 4 季；限制在「公司開局後第一季」到「遊戲最後一季」之間，且不早於該對手自己的上一個節點；對手進出場年份也可偏移，最短在場 4 季；`Rival.active(now)` ＝ `enter_year <= now < exit_year + 1`，`engine.now = year + (quarter-1)/4`。GF 事件 `gf_drop_7nm`、`gf_7nm_decision` 綁定 `"rival": "globalfoundries"`。

【限制】
- **只讀、只回報**：不推任何分支、不開 PR、不修改 repo 檔案。需要重現問題時，在暫存目錄（不在 repo 內）寫腳本。
- 不安裝新套件。每項發現都要附檔案路徑與行號、嚴重度（阻擋／建議／小）、能重現的最小步驟；沒有把握的標「推測」，不要當事實寫。
- 不要稱讚或總結 PR；只列問題與已驗證沒問題的項目（各一行）。

【現況】
- 檢出方式：`git fetch origin pull/111/head:pr111 && git checkout pr111`（或 `gh pr checkout 111`）。主要檔案：`chipwar/scenario.py`（`make_rival_axis`、`with_rivals`、`_check_rival_axis`、`apply_rival_years`、`bound_delta`）、`chipwar/engine.py`、`chipwar/competitors.py`、`chipwar/executives.py`、`chipwar/finance.py`、`chipwar/tech_licensing.py`、`chipwar/data/config.json`、`chipwar/data/event_links.json`、`tests/test_rival_axis.py`。
- 全部測試：`python -m pytest -q`；lint：`python -m chipwar.lint`。

【請求】
1. 跑全部測試與 lint，回報結果（含失敗項的完整訊息）。
2. 跑 T20 配對比較，確認偏移 none 與 main 逐位元相同：`python tools/t20_compare.py --base-ref <main 最新 SHA> --out /tmp/t20`；回報 200/200 與否。
3. 重點審查（逐項回答）：
   - a. 偏移 none 的路徑上，新程式有沒有動到 `eng.rng` 的消耗順序，或呼叫順序變了？
   - b. 新增的隨機抽選是否都用獨立的 `axis_rng`，且鍵（seed、對手 id、軸名）足以讓各對手互相獨立、讀檔後重算相同？
   - c. 夾限邊界：節點年份在「公司開局後第一季」、「遊戲最後一季」、「對手自己的上一個節點」三個邊界的處理；是否可能出現兩個節點同一季、順序顛倒，或超出遊戲年限？
   - d. 進出場偏移：最短在場 4 季的規則在極端偏移下是否可能被破壞？`Rival.active` 的邊界（`now` 剛好等於 enter／exit）是否一致，是否所有使用處都改用 `r.active(eng.now)`，有沒有遺漏仍用舊判斷的地方？
   - e. 存檔往返與損壞輸入：`save.from_dict` 對不合格的 rivals 軸是否一律丟 `ActionError("save_invalid")`；舊版（< 9）存檔載入後是否仍成立？
   - f. `bound_delta(binding, node_shift, rival_shift)` 與 GF 事件綁定：事件日期是否永遠落在偏移容許範圍內；綁定的對手不存在或已退場時怎麼辦？
   - g. `tests/test_rival_axis.py`：有沒有空洞或永遠為真的斷言（例如用 `or` 讓斷言失效）、測試名稱與實際檢查不符、只測了好路徑的地方。
4. 另外自行找一項實作者沒提到、你認為最可能出問題的地方，附證據。

【回傳格式】
- 回報區塊在最前面，再接 `report.md`：「測試與 T20 結果」、「發現」（表：編號｜嚴重度｜檔案:行｜問題｜重現步驟）、「已驗證沒問題」（a～g 逐項一行）。
- 以文字回覆即可；若環境允許，把 `report.md` 存成 `ai/inbox/2026-11-24-pr111-independent-review/report.md` 並以草稿 PR 只新增這個檔案。

【回報】（必填，放在回覆最前面）
```
=== 回報 ===
任務: 2026-11-24-pr111-independent-review
代理: codex
回合: 1
狀態: 完成｜部分完成｜無法完成
完成項目:
未完成或不確定:
需要審查的地方:
來源數: 0
附檔:
=== 回報結束 ===
```
