# NEXT_TASKS — 可交接工作清單（2026-11-10，Claude Lead 盤點）

> 給 ChatGPT / Copilot / 其他代理：先讀 `HANDOFF.md`。每個任務一個 feature branch＋PR，**不得直接推 main**。
> 每個 PR 都必須通過：`python -m chipwar.lint`、`python -m pytest -q`、`python tools/build_web.py --out dist/chipwar.html`。
> 不要改動平衡數值，以及聯電／格芯 2018 的待試玩分支（見 HANDOFF §7）。

## 現況摘要
- 部署：Cloudflare Pages（https://chipwar2026.pages.dev），英文版已驗收。82 項測試通過，lint 0 錯誤。
- 已完成資料：tech_tree（48）、companies（8，含 traits）、competitors（真實時程）、clients（24）、events（69，中英）。
- 已存在但**尚未接入遊戲**的資料：`cards.json`（40）、`order_battles.json`（15）、`suppliers.json`（14）。

---

## T1｜清理 Gemini Actions 雜檔並收緊 workflow（建議負責：ChatGPT/Copilot，小）
問題：`.github/workflows/gemini_auto.yml` 在任何 issue 開啟時執行，`git add .` 後直接推 main，schema 檢查 `|| true` 不會擋。已推入無用檔案。
- 刪除：`chipwar/engine/core_engine.py`（及空資料夾）、`web/main.js`、`web/style.css`、`chipwar/data/rules_config.json`、`chipwar/data/economy_config.json`、`chipwar/data/last_action_run.log`，並從 `web/index.html` 的 `FILES` 清單移除（確認沒有程式在讀）。
- workflow 改為：只允許 `workflow_dispatch`（移除 `issues` 觸發）；輸出寫到新 branch 並開 PR，不推 main；`git add` 只加 `chipwar/data/*.json` 與 `docs/handoff/incoming/`；schema 檢查失敗要讓 job 失敗（拿掉 `|| true`）。
- HANDOFF.md 移除「`chipwar/engine/core_engine.py` 是 placeholder」那段說明。
- 完成標準：CI 綠燈、web build 正常、workflow 不再能寫 main。

## T2｜企業名錄 `directory.json` ＋遊戲內「企業名錄」面板（建議負責：ChatGPT/Copilot，中）
來源：Gemini r7-fix 報告（Google Doc「chipwar2026_round7_company_directory_fix」，26 家：客戶 15＋對手 11，含節點歷史與里程碑；使用者可提供內容）＋ Perplexity 查證（llm-router `outputs/2026-11-04-chipwar2026-r7-verify/perplexity.md`，**衝突時以查證為準**）。
- 新檔 `chipwar/data/directory.json`，每筆：`id, name_zh, name_en, country, roles[], segment, active:[start,end], as_customer{since,tier,size,best_node,milestones[{year,text_zh}]}, as_rival{foundry_since,best_node_history[[year,node]],notes_zh}, relationship_notes_zh, confidence`。節點 id 只用 `tech_nodes.json` 的 19 個。
- 必須套用的查證修正：Cirrus Logic 中文名＝**思睿邏輯**；華虹最先進＝**28nm**（不是 65nm）；世界先進成為純代工＝**2004**；力積電最先進＝40nm；NVIDIA＝5nm 級；Realtek 最先進節點與 ATI 委外起始年＝「待查」（不要填數字）；intel_foundry 的 roles 含 customer 與 rival；不得出現真人姓名。
- 不覆蓋 `companies.json`、`competitors.json`、`clients.json`。
- lint：id 唯一、節點 id 合法、active 年份合理、roles 與子物件一致。
- 網頁新增「企業名錄」面板（中英）：依角色篩選、每家顯示里程碑時間軸；英文模式顯示 name_en。
- 完成標準：測試＋lint 綠燈，面板在手機寬度可用。

## T3｜卡牌談判資料補齊（建議負責：Gemini 研究 → Claude 審查）
設計：`docs/design/CARD_BATTLE.md`。現有 `cards.json` 40 張**不符設計 schema**（缺 `side/ap/effects{criterion,value}/requires/real_basis_zh`），`order_battles.json` 15 案大致可用，**委員權重（Part B）完全缺**。
- 交接用 `docs/handoff/GEMINI_followups_round6_8.md` 的「第 8 輪」段落（資料請改用 Google 文件給 Gemini，Gemini 讀不到私人 GitHub）。

## T4｜卡牌談判系統實作（建議負責：Claude 設計規格 → ChatGPT/Copilot 實作；等 T3）
依 `CARD_BATTLE.md`：每年 Q4 年度產能分配會議（3～5 位客戶委員、6 個評選面向、支持度條、AP 制、3 回合）＋史實劇本戰。結果取代 `competitors.share` 的看不見的隨機搶單。開工前由 Claude 補一份引擎介面規格（`docs/design/CARD_BATTLE_ENGINE.md`）。

## T5｜供應商與曝光機（ASML 等）機制（建議負責：Gemini 補 round 6 Part A/B → Claude 設計）
`suppliers.json` 已有 14 家名錄型資料，但沒有機台世代、年出貨量、分配規則；round 6 的市場規模與晶圓廠歷史也未交。交接用 `GEMINI_followups_round6_8.md` 的「第 6 輪」段落。

## T6｜新手教學（建議負責：ChatGPT，低優先）
首局引導 8～10 步（接單 → 研發 → 建廠 → 借款 → 事件 → 下一季），中英雙語，可跳過、可重看，以 localStorage 記住是否看過（try/catch）。

## 需要使用者處理
- 聯電 2018／格芯 2018「繼續投資先進製程」分支的實際試玩（HANDOFF §7）。
- T2 需要使用者把 Gemini r7-fix 的 Google Doc 內容提供給執行者（或由 Claude 轉成 JSON 草稿）。
