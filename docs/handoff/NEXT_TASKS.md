# NEXT_TASKS — 可交接工作清單（2026-11-10，Claude Lead 盤點）

> **2026-11-13 更新：最新狀態與執行順序以 `docs/handoff/HANDOFF_WHILE_CLAUDE_AWAY.md` 為準。** T2 已合併；新核准的逐筆訂單戰鬥系統見 `docs/design/ORDER_COMBAT_SYSTEM.md`。T4 P3 史實劇本戰併入新系統，不再獨立實作。

> 給 ChatGPT / 其他代理：先讀 `HANDOFF.md`。每個任務一個 feature branch＋PR，**不得直接推 main**。
> 每個 PR 都必須通過：`python -m chipwar.lint`、`python -m pytest -q`、`python tools/build_web.py --out dist/chipwar.html`。
> 不要改動平衡數值，以及聯電／格芯 2018 的待試玩分支（見 HANDOFF §7）。

## 現況摘要
- 部署：Cloudflare Pages（https://chipwar2026.pages.dev），英文版已驗收。82 項測試通過，lint 0 錯誤。
- 已完成資料：tech_tree（48）、companies（8，含 traits）、competitors（真實時程）、clients（24）、events（69，中英）。
- 已存在但**尚未接入遊戲**的資料：`cards.json`（40）、`order_battles.json`（15）、`suppliers.json`（14）。

---

## T1｜清理 Gemini Actions 雜檔並收緊 workflow（建議負責：ChatGPT，小）
問題：`.github/workflows/gemini_auto.yml` 在任何 issue 開啟時執行，`git add .` 後直接推 main，schema 檢查 `|| true` 不會擋。已推入無用檔案。
- 刪除：`chipwar/engine/core_engine.py`（及空資料夾）、`web/main.js`、`web/style.css`、`chipwar/data/rules_config.json`、`chipwar/data/economy_config.json`、`chipwar/data/last_action_run.log`，並從 `web/index.html` 的 `FILES` 清單移除（確認沒有程式在讀）。
- workflow 改為：只允許 `workflow_dispatch`（移除 `issues` 觸發）；輸出寫到新 branch 並開 PR，不推 main；`git add` 只加 `chipwar/data/*.json` 與 `docs/handoff/incoming/`；schema 檢查失敗要讓 job 失敗（拿掉 `|| true`）。
- HANDOFF.md 移除「`chipwar/engine/core_engine.py` 是 placeholder」那段說明。
- 完成標準：CI 綠燈、web build 正常、workflow 不再能寫 main。

## T2｜企業名錄 `directory.json` ＋遊戲內「企業名錄」面板（✅ 已合併 PR #30）
來源：Gemini r7-fix 報告（Google Doc「chipwar2026_round7_company_directory_fix」，26 家：客戶 15＋對手 11，含節點歷史與里程碑；使用者可提供內容）＋ Perplexity 查證（llm-router `outputs/2026-11-04-chipwar2026-r7-verify/perplexity.md`，**衝突時以查證為準**）。
- 新檔 `chipwar/data/directory.json`，每筆：`id, name_zh, name_en, country, roles[], segment, active:[start,end], as_customer{since,tier,size,best_node,milestones[{year,text_zh}]}, as_rival{foundry_since,best_node_history[[year,node]],notes_zh}, relationship_notes_zh, confidence`。節點 id 只用 `tech_nodes.json` 的 19 個。
- 必須套用的查證修正：Cirrus Logic 中文名＝**思睿邏輯**；華虹最先進＝**28nm**（不是 65nm）；世界先進成為純代工＝**2004**；力積電最先進＝40nm；NVIDIA＝5nm 級；Realtek 最先進節點與 ATI 委外起始年＝「待查」（不要填數字）；intel_foundry 的 roles 含 customer 與 rival；不得出現真人姓名。
- 不覆蓋 `companies.json`、`competitors.json`、`clients.json`。
- lint：id 唯一、節點 id 合法、active 年份合理、roles 與子物件一致。
- 網頁新增「企業名錄」面板（中英）：依角色篩選、每家顯示里程碑時間軸；英文模式顯示 name_en。
- 完成標準：測試＋lint 綠燈，面板在手機寬度可用。

## T2b｜BeOS-first 介面方向＋企業情報檔案（擁有者決策 2026-11-16；視覺企劃）

規格：`docs/design/BEOS_VISUAL_DIRECTION.md`。這是既有 T2（PR #30 已合併）的後續改版，不重做原始企業資料。

- **全遊戲視覺基準：BeOS-first。** BeOS 的工作站精神、視窗、黃色活動標籤、霧面灰階、Tracker 式資料瀏覽與 Deskbar 式快速入口為主；NeXTSTEP 不再是平行主風格。避免 SaaS 大圓角卡片、Cyberpunk、霓虹、玻璃擬態與軍事 HUD。
- 企業名錄列表只顯示 Logo／placeholder 與公司名稱；保留「全部／客戶／競爭對手」篩選。正式 Logo 美術等公司資料與顯示名稱定稿後再做。
- 點擊公司開啟獨立企業情報檔案；分頁呈現概況、歷史、技術、營運、關係網絡及戰略情報。
- 企業資料依建議 T0–T4 情報等級漸進揭露；未掌握欄位不可出現在 UI、DOM、公開 state 或 API 回應。
- 情蒐來源、成本、成功率、時間消耗及反情報規則另行設計／核准；本文件不擅自訂遊戲平衡。
- 必須檢查 Pyodide／單檔 bundle 是否包含未揭露完整資料。離線客戶端無法保證防止玩家檢視原始 bundle；若要求真正保密，需要伺服器權威架構。
- 目前範圍是設計規格，不改程式、不改資料、不改平衡；後續按 Phase A 資料規格 → Phase B 揭露 API → Phase C UI → Phase D 正式美術執行。

- **2026-11-17 審查補充：** T0 的「全部」顯示所有名錄項目；客戶／競爭對手篩選只使用玩家已掌握的關係資料，不得從完整主資料的 `roles` 推導。完整規則見 `docs/design/BEOS_VISUAL_DIRECTION.md` §4.1、§5.1。

**狀態：** 設計規格已建立；實作尚未開始。T2 原始面板維持既有版本，T2b 不併入 T20 PR #56。

## T3｜卡牌談判資料補齊（負責：**ChatGPT**，原 Gemini；完成後由 Perplexity 抽查事實、Claude 審查）
設計：`docs/design/CARD_BATTLE.md`。需求規格：`docs/handoff/GEMINI_round8_order_battles_cards.md`＋`docs/handoff/GEMINI_followups_round6_8.md` 的「第 8 輪」段落（照規格做，不用管文中寫給 Gemini 的語氣）。
- `chipwar/data/cards.json`：改寫成設計 schema，40～60 張（player 30～40、rival 10～20）。欄位：`id, name_zh, name_en, side, category, ap(1–3), effects[{criterion, value 1–5}], cost{cash, margin_pct, reserve_capacity_pct, penalty_risk}, requires{tech, company_type, min_relationship}, real_basis_zh, flavor_zh`；rival 卡加 `rivals[]`。`requires.tech` 只能用 `chipwar/data/tech_tree.json` 的 id 或 null；rival id 只能用 `competitors.json` 的 id。只收正當採購作法（不得有回扣、暗盤、漂綠）。
- 新檔 `chipwar/data/committee.json`：12～20 位客戶委員，`{customer, eras[[start,end]], weights{price,tech,yield,capacity,trust,ecosystem}（每個 era 加總 100）, special_zh, confidence}`；customer 名稱對齊 `clients.json`。
- `order_battles.json`：保留 15 案，補 `confidence` 與 `basis`，不確定的寫「待查」。
- 在 `chipwar/lint.py` 加入上述三檔的 schema 檢查與測試。**不改引擎與平衡。**
- 每筆資料要有 `confidence`；不得出現真人姓名。

## T4｜卡牌談判系統（P1／P2 已完成；原 P3 納入 T15）
T3 資料、P1 引擎與 P2 會議畫面已完成。原 §8 史實劇本戰不得另建第二套引擎，改由 T15 Order Combat 共用戰鬥流程處理；史實與模擬對手仍須分開標示，Huawei 2020 不做卡牌戰。

## T5｜供應商與市場歷史資料（負責：**ChatGPT**，原 Gemini；完成後由 Perplexity 抽查、Claude 設計機制）
需求規格：`docs/handoff/GEMINI_round6_market_suppliers.md`＋`GEMINI_followups_round6_8.md` 的「第 6 輪」段落。只做資料，不改引擎與平衡。
- 新檔 `chipwar/data/market_history.json`：1987–2030 每年一筆（2026 起標 projection），欄位依規格 Part A。
- 新檔 `chipwar/data/fab_history.json`：Part B（台積電歷年廠數、產能、資本支出、營收；各世代新廠規格；廠址限制）。
- 擴充 `chipwar/data/suppliers.json` 或新檔 `litho.json`：`{"suppliers": [...], "tool_generations": [...], "milestones": [...]}`（ASML、Nikon、Canon；g-line → High-NA；各時期市占要註明以營收或台數計）。已知更正：首台 High-NA 交給 Intel 奧勒岡；2004 年浸潤式機型為 XT:1250i。
- 每個數字都要有 `confidence`；不確定寫「待查」，不要臆測。lint 加 schema 檢查與測試。

## T6｜新手教學（建議負責：ChatGPT，低優先）
首局引導 8～10 步（接單 → 研發 → 建廠 → 借款 → 事件 → 下一季），中英雙語，可跳過、可重看，以 localStorage 記住是否看過（try/catch）。
✅ 已實作（Claude，2026-11-18，分支 `claude/project-thread-a3zh79`）：`web/index.html` 的 `TUTORIAL` 模組，10 步沿用 Gemini 腳本（第 9 步用 `_after_t4` 文字）。對應：`rnd`→`#rd`、`fabs`→`#build`（建廠區）、`event`→`#log`（訊息區，加註事件會跳窗）；首季事件視窗會先暫收，教學結束後再開。頂部「教學」鈕可重看，卡片內可切換中英。

## T7｜公司結局機制（負責：ChatGPT；**T4 P1 合併後**）
規格：`docs/design/PLAYTEST_2026-11-11.md` §1。破產清算（淨值為負連續 4 季）、下市、被併購三種結局，提前警告，移除市值人為下限，disabled 時行為不變。

## T8｜科技樹時間河道＋迷霧（負責：ChatGPT；只改介面）
規格：同上 §2。年代河道取代逐項年份，未解鎖技術以問號隱藏，直到上一層解鎖。

## T9｜動畫＋音效回饋（負責：ChatGPT；只改介面；2026-11-12 使用者追加）
規格：`docs/design/FEEDBACK_FX.md`。所有行動與事件結果都要有動畫／圖像效果與音效（金額飄字、數字滾動、金幣、解鎖橫幅、事件卡翻面、季結算摘要）；統一 `FX` 模組，之後的介面任務一律沿用。

## T10～T13｜高管、廠區擴充、關鍵機台、陣營商戰（2026-11-12 使用者追加）
規格：`docs/design/EXECUTIVES_FACTIONS.md`。T10 高管（五項屬性、職位、忠誠與挖角；**虛構姓名**）→ T11 廠區（廠長、資本支出等級、專利壁壘）→ T12 機台與 EDA（接 `litho.json`，供應稀缺）→ T13 商譽、外交與計略。各自有 `enabled` 開關，disabled 時行為不變。排在現有清單之後；T10 高管資料可先交 Gemini。

## T14｜人物頭像：五片組裝式像素畫（負責：ChatGPT；2026-11-13 使用者追加）
規格：`docs/design/PORTRAITS.md`。上、眼、鼻、下、口五片零件＋服裝組合成頭像，零件以資料儲存、Canvas 繪製、全部原創；特殊人物用專屬零件。T10 資料就位後進行。**2026-11-17 工單已發**：`docs/handoff/WORKORDER_CHATGPT_ART.md`（工作包 A 零件庫＋48 位指派＋預覽頁；工作包 B 原創圖示組）；ChatGPT 只交付資料與預覽頁（`docs/handoff/incoming/`），Claude 以 `tools/check_portraits_draft.py` 驗收並負責整合進遊戲。特殊人物 exec_049～054 不在此工單。


## T15｜逐筆訂單戰鬥系統（使用者核准，2026-11-13）
規格：`docs/design/ORDER_COMBAT_SYSTEM.md`。每筆新訂單機會都建立獨立戰鬥階段；戰鬥勝出才產生可接／婉拒的 offer；沿用既有 42 張卡牌、AP／回合制與六項評選標準。人物攻防沿用 T10 的五項屬性（精力、營運、研發、商務、忠誠），不另建平行屬性系統。逐筆戰報、逐場手動或委任自動結算；戰鬥 UI 最後採原創 8-bit 像素風，沿用 T14 肖像及 FX／SFX。原 T4 P3 史實劇本戰併入此系統。

## T16｜特別事件與產業年曆（使用者追加，2026-11-13）
規格：`docs/design/SPECIAL_EVENTS.md`。新增 CES、COMPUTEX、SEMICON Taiwan／Korea／West、ISSCC、IEDM、VLSI、Hot Chips、DAC、NVIDIA GTC、OCP、MWC 等年度大會機會事件；按各年真實舉辦年份／季節觸發，未查證年份不得硬套。
- 2026 Q4 增加 NVIDIA 創辦人卸任執行長的致敬事件，依官方公告標示來源，不採用未證實爭議內容。
- 使用特殊人物 `exec_051` 有效任用／委派時，台灣參訪＋夜市兩階段事件鏈 **100% 保證觸發**；每個存檔限一次。
- 原「特定角色對局 100% 必敗」規則已於 2026-11-14 經五人小組討論取消，改為可反制、有上限、有曝光代價的「情報干擾」能力：`docs/design/decisions/PR-001-counter-rule.md`。之後有爭議的設計一律依 `docs/design/PANEL_REVIEW.md` 開小組。
- Alice Huang 可完整使用角色名與完整原創遊戲設定，不遮字；其他黃姓／Jensen 相關角色仍虛構化以避免直接對應真實人物。Alice 的間諜行動屬虛構劇情，不得當作現實事實。
- 間諜事件曝光後，預設 70% 機率啟動完整政府監管→正式聽證會連鎖（單次抽選，不做機率相乘）；一旦啟動就進入聽證程序，玩家選擇影響裁定與懲處，不無條件定罪；同一 incident 不得重複觸發。
- 年曆資料需有來源、信心等級、實際／推估日期標示與 lint；事件效果可存讀檔、可重現並沿用 FX／SFX。

## T17｜科技研發加入時間、硬體與軟體需求（2026-11-14 使用者試玩回報；已經五人小組：`docs/design/decisions/PR-002-tech-hardware.md`）

規格：`docs/design/TECH_HARDWARE_DEPENDENCIES.md`；資料草稿：`docs/handoff/incoming/tech_hardware_draft.json`。階段 A（資料）已完成；階段 C 併入 T12；階段 D 仍待後續規劃。

**2026-11-15 owner decision（PR-006 Option C）：** 固定研發時間 Phase B 擱置，PR #47 已關閉且未合併，保留原分支。順序改為 **B2a 軟門檻 → B2b 硬門檻＋T18 技術授權 → C 曝光機取得 → D**；B2a 不依賴舊 Phase B。

**B2a 狀態：** 實作在 [PR #50](https://github.com/siegfydj/chipwar2026/pull/50)，Draft、CI 已於 run #43686549488 通過（155 tests、lint 0 errors、T7 paired 50-seed、TSMC/UMC 各 50-run gap report、web build 與 JS syntax）。PR 保持 Draft 等待 Claude review，不得合併。B2b、BM、B3、B4、B5 均未在本 PR 實作；人物與對手能力依原分期處理。所有平衡驗收以「任何非正常結束」計失敗。
 
## T18｜技術授權（對手已完成的科技可用高價立即取得；2026-11-15 擁有者提議，已經五人小組）
規格：`docs/design/TECH_LICENSING.md`；決議 `docs/design/decisions/PR-006-option-c-and-tech-licensing.md`。與 B2b 同期。 擁有者已確認三項細節（解讀、不加持續權利金、不縮短設備交期），規格定案。✅ 已實作（Claude，PR 待合併；`chipwar/tech_licensing.py`，預設關閉 `config.tech_licensing.enabled=false`，存檔 v6；B4 之前只開放節點類；同盟／敵對倍率留待 T13）。驗收報告：`tools/t18_balance_report.py`。

## T19｜財務說明與融資談判（2026-11-15 擁有者回饋；已經五人小組：`docs/design/decisions/PR-007-finance-negotiation.md`）
規格：`docs/design/FINANCE_NEGOTIATION.md`。F2 IPO／公司債／現金增資談判 ✅ 已實作（同一談判模組依種類運作）；F1b 擔保品質押＋限制條款（警告後加速到期）＋提前還款 ✅ 已實作（`chipwar/finance_collateral.py`）；F1 銀行借款談判後端 ✅ 已實作（Claude，PR 待合併；`chipwar/finance_negotiation.py`、`data/finance_cards.json`，預設關閉；介面 F3 ✅ 已做於同一系列 PR：融資面板「委任借款／親自談判」、談判畫面沿用 T4 會議版型、條件預覽、手機版；限時、相剋、陷阱見 T21）；F0 財務面板說明 ✅ 已實作（Claude，PR 待合併；數字全部來自 `state().finance.rules` → `config.json`）；F1 起把借款與 IPO 改成談判卡牌戰（先銀行借款與 IPO，再公司債與現金增資），沿用 T4 談判引擎，預設關閉。談判不消耗遊戲時間（吸取階段 B 的教訓），驗收計入所有非正常結束。 擁有者裁示已定（`decisions/PR-008-finance-rulings.md`）：先做銀行借款與 IPO；委任＝市場標準條件、手動出牌可更好也可更差；擔保品不設「不能出售」（遊戲沒有出售動作），改為質押鎖定與限制條款違反時貸款加速到期；允許架空的銀行家與委員性格。

## T20｜每個按鈕都要有回應：成功摘要與可理解的失敗說明（2026-11-15 擁有者回饋）
規格：`docs/design/ACTION_FEEDBACK.md`。結構化錯誤代碼與 `preflight` 條件清單、不准無聲的灰按鈕、成功要給前後數字摘要、建議動作可一鍵執行；之後所有新增動作必須同時交付成功摘要、失敗清單、動畫、音效、雙語、手機版。與 T9（`FEEDBACK_FX.md`）互補，T19 財務說明與融資談判應最先沿用。


## T21｜卡牌戰：限時出牌、相剋、豁免與陷阱（2026-11-17 擁有者試玩回報；已經五人小組：`docs/design/decisions/PR-009-card-counters.md`）
規格：`docs/design/CARD_COUNTERS.md`。出牌時限 30／60 秒（介面計時，逾時強制委任，不耗遊戲時間）；三姿態相剋圈（數據 > 關係 > 條件 > 數據）；豁免、陷阱、全域條件三類特殊牌；T4 年度會議與 T19 融資共用 `card_rules` 模組，預設關閉。出牌時限預設 30 秒；加時道具（動畫必備）列 C4，後面定案再做。分期 C0～C4：C0 規格、C1 相剋圈、C2 特殊牌（豁免、陷阱、全域條件；T4＋融資共用、預設關閉）已實作；C2b 倒數計時與逾時委任（預設 30 秒，介面計時）已實作；C3 對手豁免／隱藏陷阱／預告（依難度）已實作；C4 加時鬧鐘（介面，每場 1 個 +15 秒，含時鐘與鬧鐘動畫；取得方式後面定案）已實作。


## T4 P4／P5｜預算審議攻防戰、事件卡牌化（Claude 先補規格）
規格大綱：同上 §3、§4。

## 分工變更
- 2026-11-10：使用者決定把原本給 Gemini 的 T3、T5 改派給 ChatGPT（原定 Copilot，但 Copilot 無法存取 GitHub；ChatGPT 可直接讀寫 repo 並開 PR，不需 Google 文件轉交）。事實查證仍由 Perplexity 抽查。

## 需要使用者處理
- 聯電 2018／格芯 2018「繼續投資先進製程」分支的實際試玩（HANDOFF §7）。
- T2 資料與面板已在 main；後續像素風與企業名稱匿名化列為最終視覺／內容階段，不動穩定 ID。
