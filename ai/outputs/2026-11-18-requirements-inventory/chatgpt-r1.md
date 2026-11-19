# 2026-11-18 Chipwar2026 功能盤點與需求初稿

> 稽核基準：`main` @ `a7956ee260272310488ed2459db4c8a28bc6389b`（2026-11-18）
> 本文件為 ChatGPT 第 1 回合草稿，供 Claude 獨立審查；不代表需求已核准或功能已驗收。
> 判讀原則：區分「觀察」與「推論」；程式／文件存在不等於功能已驗收；測試檔存在不等於測試已執行或通過。

## 1. 回報區塊

```
=== 回報 ===
任務: 2026-11-18-requirements-inventory
代理: chatgpt
回合: 1
狀態: 完成
完成項目: 已讀取交接單、README、HANDOFF、.claude/CLAUDE.md、ai/README.md、ai/TASKS.md、REQUIREMENTS.md、docs/、共用需求標準及回報格式；已盤點程式模組、資料、測試檔、已合併與開啟中的 PR；已整理功能盤點、初版需求及無法確定事項。
未完成或不確定: 未執行 pytest、lint、balance report、web build 或瀏覽器人工驗收；測試與 CI 是否通過未在本回合驗證；若干設計中功能尚無已合併實作。
需要審查的地方: 功能分組與需求拆分、P0/P1/P2、階段編號對應、目前已合併功能是否仍符合產品意圖、證據與測試對應是否足夠。
來源數: Repo 文件、程式、資料、測試及 PR 歷史（以本文件列出的路徑與 PR 為準）。
附檔: ai/outputs/2026-11-18-requirements-inventory/chatgpt-r1.md
=== 回報結束 ===
```

## 2. feature-inventory.md 完整內容

# Chipwar2026 功能盤點

- Repo: `siegfydj/chipwar2026`
- 基準: `main` @ `a7956ee260272310488ed2459db4c8a28bc6389b`
- 日期: 2026-11-18
- 級別: A 程式類
- 狀態定義: 已在 main 找到實作者列為 `review`（待驗收）；僅文件／資料／未合併 PR 者不視為已實作。
- 證據定義: 只有找到實際測試檔或可重跑檢查時才列路徑；本次沒有執行任何測試。

### 2.1 已實作功能盤點

| # | 功能 | 所在位置 | 對應測試／可重跑檢查 | 需求 |
|---|---|---|---|---|
| 1 | 季度回合、遊戲狀態與主流程 | `chipwar/engine.py`, `chipwar/models.py` | `tests/test_engine.py` | R-001 |
| 2 | 訂單邀約、接受、履約、短交與客戶信任 | `chipwar/engine.py` | `tests/test_engine.py` | R-001 |
| 3 | 產能、生產、良率、廠房建設與營運成本 | `chipwar/engine.py`, `chipwar/models.py` | `tests/test_engine.py` | R-002 |
| 4 | 市場需求、供需、報價、超額供給及現貨銷售 | `chipwar/market.py`, `chipwar/engine.py` | `tests/test_engine.py` | R-001 |
| 5 | 可選玩家公司、起始狀態與公司差異 | `chipwar/data/companies.json`, `chipwar/engine.py` | `tests/test_traits.py`, `tests/test_engine.py` | R-003 |
| 6 | 公司歷史特性、限制及期間效果 | `chipwar/traits.py`, `chipwar/data/companies.json` | `tests/test_traits.py` | R-003 |
| 7 | 競爭對手歷史節點、市占、搶單及價格影響 | `chipwar/competitors.py`, `chipwar/data/competitors.json` | `tests/test_competitors.py` | R-004 |
| 8 | 歷史／隨機事件、事件選項、暫時效果 | `chipwar/events.py`, `chipwar/data/events.json`, `chipwar/data/events_en.json` | `tests/test_engine.py` | R-005 |
| 9 | 破產、下市、併購結局與提示文字 | `chipwar/engine.py`, `chipwar/data/config.json` | `tests/test_end_states.py` | R-005 |
| 10 | 技術節點研發、前置條件、成本與效果 | `chipwar/techtree.py`, `chipwar/engine.py`, `chipwar/data/tech_tree.json` | `tests/test_techtree.py` | R-006 |
| 11 | 軟性技術能力點數及可見度 | `chipwar/tech_capability.py`, `chipwar/data/tech_capability.json` | `tests/test_tech_capability.py` | R-006 |
| 12 | 技術硬體依賴資料及檢查 | `chipwar/data/tech_hardware.json`, `chipwar/tech_hardware_lint.py` | `tests/test_tech_hardware_lint.py` | R-006 |
| 13 | 技術授權機制 | `chipwar/tech_licensing.py`, `chipwar/data/config.json` | `tests/test_tech_licensing.py` | R-006 |
| 14 | 銀行貸款、公司債、IPO、現金增資及估值 | `chipwar/finance.py`, `chipwar/engine.py` | `tests/test_finance_equity_bond.py` | R-007 |
| 15 | 廠房抵押、財務契約、違約加速到期及提前還款 | `chipwar/finance_collateral.py` | `tests/test_finance_collateral.py` | R-007 |
| 16 | 銀行／股權融資談判、委員支持度與融資卡牌 | `chipwar/finance_negotiation.py`, `chipwar/data/finance_cards.json` | `tests/test_finance_negotiation.py` | R-008 |
| 17 | 年度客戶訂單分配會議、委員會與對手談判 | `chipwar/negotiation.py`, `chipwar/data/committee.json` | `tests/test_negotiation.py` | R-009 |
| 18 | 訂單談判卡牌立場、特殊卡、陷阱及全域條件 | `chipwar/card_rules.py`, `chipwar/data/cards.json`, `chipwar/data/card_specials.json` | `tests/test_card_rules.py`, `tests/test_card_specials.py`, `tests/test_rival_specials.py` | R-009 |
| 19 | 存檔、讀檔及 RNG 狀態保存 | `chipwar/save.py` | `tests/test_save.py`；另有 `tests/test_negotiation.py` 的談判中存讀檔案例 | R-010 |
| 20 | CLI 啟動、參數及終端機操作 | `chipwar/__main__.py`, `chipwar/cli.py` | 未找到專屬 CLI 測試 | R-011 |
| 21 | Web/Pyodide 遊戲 API、操作橋接與狀態輸出 | `chipwar/webapi.py`, `web/index.html` | `tests/test_webapi.py` | R-012 |
| 22 | 瀏覽器遊戲面板、季度操作、存讀檔與互動 | `web/index.html` | 部分 API 測試：`tests/test_webapi.py`；未找到完整瀏覽器 E2E 測試 | R-012 |
| 23 | 中文／英文事件、介面與錯誤訊息 | `chipwar/i18n.py`, `chipwar/data/events_en.json`, `web/index.html` | `tests/test_i18n.py`, `tests/test_webapi.py` | R-013 |
| 24 | 科技樹時間河道、技術解鎖及資訊迷霧 | `web/index.html`, `chipwar/webapi.py` | `tests/test_webapi.py`（資訊揭露 API） | R-014 |
| 25 | 客戶／競爭者企業名錄資料與介面 | `chipwar/data/directory.json`, `web/index.html` | `tests/test_directory_lint.py` | R-015 |
| 26 | 動作前條件檢查、Preflight 與可理解錯誤 | `chipwar/action_checks.py`, `chipwar/action_error_lint.py`, `chipwar/webapi.py` | `tests/test_action_feedback.py` | R-016 |
| 27 | 操作結果摘要、事件類別與視覺／音效回饋介面 | `chipwar/webapi.py`, `web/index.html` | `tests/test_action_feedback.py` | R-016 |
| 28 | 卡牌、委員會、訂單戰鬥資料及結構驗證 | `chipwar/card_data_lint.py`, `chipwar/data/cards.json`, `chipwar/data/committee.json`, `chipwar/data/order_battles.json` | `tests/test_card_data_lint.py` | R-017 |
| 29 | 市場、晶圓廠與微影歷史資料驗證 | `chipwar/t5_data_lint.py`, `chipwar/data/market_history.json`, `chipwar/data/fab_history.json`, `chipwar/data/litho.json` | `tests/test_t5_data_lint.py` | R-017 |
| 30 | 公司、事件、科技樹、名錄及翻譯資料 lint | `chipwar/lint.py` | `tests/test_engine.py`, `tests/test_i18n.py`；另可重跑 `python -m chipwar.lint` | R-017 |
| 31 | 遊戲平衡模擬及策略比較 | `tools/simulate.py`, `tools/balance_tester.py`, `tools/sweep.py` | `tests/test_balance.py`；可重跑模擬命令見 README | R-018 |
| 32 | T7、T18、T20 等成對平衡驗算報告工具 | `tools/t7_balance_report.py`, `tools/tech_capability_report.py`, `tools/t20_compare.py` 等 | 可重跑報告腳本；本次未執行 | R-018 |
| 33 | 單檔 Web 版建置 | `tools/build_web.py`, `web/index.html` | 可重跑 `python tools/build_web.py --out dist/chipwar.html`；CI workflow 也執行 build | R-019 |
| 34 | CI：lint、pytest、平衡報告、Web build、JS syntax check | `.github/workflows/pages.yml` | Workflow 定義上述步驟；本次未查驗本 PR 的 CI 結果 | R-019 |
| 35 | Cloudflare Pages 部署設定／文件流程 | `HANDOFF.md`, `.github/workflows/pages.yml` | 部署成功須查 Cloudflare 執行紀錄；本次未驗證線上版本 | R-019 |

### 2.2 有資料／設計，但不應當作已實作功能

| # | 項目 | 所在位置／狀態 | 對應需求 | 不納入已實作功能的原因 |
|---|---|---|---|---|
| 1 | 新手教學 | PR #74 開啟中；`docs/handoff/incoming/gemini_t6_tutorial_script.json` | R-020 | PR 未合併；腳本資料不等於遊戲流程已上線 |
| 2 | 高管屬性、職位、忠誠與挖角引擎 | PR #75 開啟中；`docs/design/EXECUTIVES_FACTIONS.md` | R-021 | PR 未合併；資料草稿亦不能證明引擎完整 |
| 3 | T14 人物肖像素材 | PR #71 開啟中；`docs/design/PORTRAITS.md` | 不納入（美術資產工作包，尚非遊戲功能） | 草稿素材及預覽不能視為正式遊戲功能 |
| 4 | 多幣制、歷年匯率及史實／架空模式 | PR #77 開啟中 | R-022 | 規格 PR 未合併，未證明遊戲引擎已支援 |
| 5 | T11 廠區擴充、T12 關鍵機台、T13 陣營商戰 | `docs/handoff/NEXT_TASKS.md`、`docs/design/EXECUTIVES_FACTIONS.md` | R-023 | 文件是後續工作規劃，未見已合併完整功能 |
| 6 | T15 逐筆訂單戰鬥 | `docs/design/ORDER_COMBAT_SYSTEM.md` | R-024 | 設計規格存在；`order_battles.json` 是歷史案例資料，不代表戰鬥引擎存在 |
| 7 | T16 特別事件／產業年曆 | `docs/design/SPECIAL_EVENTS.md` | R-024 | 設計文件存在；現有歷史事件系統不等於該新系統已完成 |
| 8 | T2b 企業情報檔案／分級揭露 | `docs/design/BEOS_VISUAL_DIRECTION.md`、PR #57 | R-025 | 名錄與科技迷霧已存在，但完整公司情報檔案分級規格尚不能由此證明已實作 |
| 9 | 供應商互動、設備採購與配額 | `chipwar/data/suppliers.json`、`docs/handoff/NEXT_TASKS.md` | R-023 | 供應商資料存在，不代表採購／稀缺分配機制已接入遊戲 |
| 10 | 新版 UI 視覺方向 | `docs/design/BEOS_VISUAL_DIRECTION.md` | 不納入（設計規範） | 視覺規範不是可獨立執行的遊戲功能 |

### 2.3 功能盤點觀察與推論

**觀察**
- README 將遊戲描述為 1987–2030 年季度制晶圓代工經營遊戲，列出 Browser、Terminal、Develop 三種使用／開發入口。
- `chipwar/engine.py` 是目前核心引擎；`web/index.html` 與 `chipwar/webapi.py` 構成瀏覽器操作層。
- main 上存在多個子系統及對應測試檔；測試檔名稱及測試函式可由 Repo 直接查得。
- PR 歷史中已合併的功能包括 T2、T4、T5、T7–T9、T17–T21 等；PR #74、#75、#77 等仍開啟，不能當成 main 已實作。
- `REQUIREMENTS.md` 的「需求清單」目前仍是範本，沒有正式 R 條目。
- `AGENTS.md`、`ai/AGENTS.md`、`ai/handoffs/AGENTS.md` 在 main 上不存在；本次遵循交接單及 `HANDOFF.md`。

**推論**
- 現有遊戲可按核心模擬、技術與生產、企業競爭、融資、談判、存檔、介面、資料品質及建置部署等需求群組管理。
- 測試檔存在只足以列為測試證據候選；是否完整覆蓋各驗收條件，仍須逐項審查測試內容並實際執行。
- P0/P1/P2 是依遊戲主流程依賴性提出的初步建議，不是使用者已核准的優先級。

## 3. REQUIREMENTS.md「需求清單」段落草稿

### R-001｜季度回合、訂單履約與市場供需
- 狀態: review
- 優先級: P0
- 描述: 遊戲應依季度推進，產生客戶訂單邀約，支援接受與履約，並依市場需求、產能、供需與價格規則結算營收及短交影響。
- 驗收:
  - [ ] 指定隨機種子可重現相同遊戲結果 ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_engine.py（test_deterministic_with_seed）｜2026-11-18
  - [ ] 合約收入不得超過合約約定數量 ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_engine.py（test_revenue_capped_by_contract_volume）｜2026-11-18
  - [ ] 短交會依規則產生違約處罰與信任下降 ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_engine.py（test_shortfall_penalty_and_trust_loss）｜2026-11-18
  - [ ] 市場邀約與現貨銷售受需求／供給限制 ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_engine.py（test_offers_bounded_by_market_demand、test_spot_sales_capped_and_oversupply_cuts_price）｜2026-11-18
- 驗證方式: 自動測試、固定種子遊戲模擬
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #1, #8, #18
- 階段編號: T0、T5
- 評估報告: 無
- 原因: 已實作，待獨立驗收；本回合未執行測試
- 變更紀錄: 無

### R-002｜晶圓廠建設、生產與良率
- 狀態: review
- 優先級: P0
- 描述: 玩家應能建設晶圓廠並管理製程產能、生產量、良率、廠房成本及季度營運結算。
- 驗收:
  - [ ] 研發完成後可依規則建造對應製程晶圓廠 ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_engine.py（test_research_unlocks_next_node_and_build_fab）｜2026-11-18
  - [ ] 晶圓廠建設及生產結果納入季度結算 ｜ 證據: 無
  - [ ] 良率變化符合引擎設定且不超過設定上限 ｜ 證據: 無
- 驗證方式: 自動測試、遊戲結算驗算
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #1
- 階段編號: T0
- 評估報告: 無
- 原因: 已實作；後兩項缺少本次確認的直接測試證據
- 變更紀錄: 無

### R-003｜可選公司與歷史特性
- 狀態: review
- 優先級: P1
- 描述: 新遊戲應能選擇資料定義的可玩晶圓代工公司，套用其起始年份、資金、技術、廠房、上市狀態及期間性歷史特性。
- 驗收:
  - [ ] 公司特性依啟用年份與條件生效 ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_traits.py｜2026-11-18
  - [ ] 公司起始狀態依公司資料建立 ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_engine.py（test_difficulty_presets_change_start）｜2026-11-18
  - [ ] 禁止技術及客戶限制會阻止相應操作 ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_traits.py｜2026-11-18
- 驗證方式: 自動測試、各公司固定種子開局檢查
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #1
- 階段編號: T0
- 評估報告: 無
- 原因: 已實作，待獨立驗收
- 變更紀錄: 無

### R-004｜競爭對手歷史進程與市場競爭
- 狀態: review
- 優先級: P1
- 描述: 競爭對手應依公司資料與歷史節點進展參與市場，影響玩家搶單機率、市占與價格。
- 驗收:
  - [ ] 競爭對手啟用年份及技術進度符合資料設定 ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_competitors.py｜2026-11-18
  - [ ] 對手市占與玩家搶單能力依競爭權重計算 ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_competitors.py｜2026-11-18
  - [ ] 相同隨機種子下對手行為可重現 ｜ 證據: 無
- 驗證方式: 自動測試、固定種子模擬
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #1, #17
- 階段編號: T0、T4 P1
- 評估報告: 無
- 原因: 已實作，待獨立驗收
- 變更紀錄: 無

### R-005｜歷史事件與遊戲結局
- 狀態: review
- 優先級: P1
- 描述: 遊戲應依日期、條件及隨機機率觸發事件與選項，並在符合設定條件時進入破產、下市或併購結局。
- 驗收:
  - [ ] 指定日期事件可依條件觸發並提供可用選項 ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_engine.py（test_dated_event_fires_with_choices）｜2026-11-18
  - [ ] 暫時效果到期後可回復 ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_engine.py（test_temporary_modifier_reverts）｜2026-11-18
  - [ ] 結局條件及結局訊息符合設定 ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_end_states.py｜2026-11-18
- 驗證方式: 自動測試、固定種子及結局門檻驗算
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #21, #61
- 階段編號: T7
- 評估報告: 無
- 原因: 已實作，待獨立驗收
- 變更紀錄: 無

### R-006｜科技樹、研發、技術能力與授權
- 狀態: review
- 優先級: P0
- 描述: 玩家應依科技樹前置條件研發製程及技術，並依設定套用技術能力、硬體依賴與授權效果。
- 驗收:
  - [ ] 科技樹前置條件與節點解鎖符合資料設定 ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_techtree.py｜2026-11-18
  - [ ] 技術能力點數及可見資訊符合規則 ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_tech_capability.py｜2026-11-18
  - [ ] 技術授權資格與效果符合設定 ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_tech_licensing.py｜2026-11-18
  - [ ] 科技樹及硬體依賴資料可通過 lint ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_tech_hardware_lint.py｜2026-11-18
- 驗證方式: 自動測試、資料 lint、科技樹平衡報告
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #22, #28, #37, #38, #50, #59, #62
- 階段編號: T8、T17 Phase A、T17 Phase B2a、T18
- 評估報告: 無
- 原因: 已實作；需確認 default OFF 子系統的正式驗收範圍
- 變更紀錄: 無

### R-007｜公司融資、資本市場與財務估值
- 狀態: review
- 優先級: P0
- 描述: 玩家應能依公司狀態使用銀行貸款、公司債、IPO 及現金增資，並依財務規則計算債務服務與公司估值。
- 驗收:
  - [ ] 貸款額度、利率與還款符合財務設定 ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_engine.py（test_bank_loan_amortizes、test_loan_limit_enforced）及 tests/test_finance_equity_bond.py｜2026-11-18
  - [ ] 公司債上市資格及額度限制有效 ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_engine.py（test_bond_requires_listing）及 tests/test_finance_equity_bond.py｜2026-11-18
  - [ ] IPO 獲利資格與股權稀釋符合設定 ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_engine.py（test_ipo_requires_profit_then_dilutes）及 tests/test_finance_equity_bond.py｜2026-11-18
- 驗證方式: 自動測試、財務公式驗算
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #58, #63, #70, #73
- 階段編號: T19 F0、F1、F1b、F2
- 評估報告: 無
- 原因: 已實作，待獨立驗收
- 變更紀錄: 無

### R-008｜融資談判與抵押品條款
- 狀態: review
- 優先級: P1
- 描述: 融資流程應支援談判卡牌、委員評分、抵押品、財務契約、違約處置及提前還款。
- 驗收:
  - [ ] 融資談判能建立委員並計算支持度 ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_finance_negotiation.py｜2026-11-18
  - [ ] 抵押品及契約違反處置符合設定 ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_finance_collateral.py｜2026-11-18
  - [ ] 提前還款金額與費用可正確計算 ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_finance_collateral.py｜2026-11-18
- 驗證方式: 自動測試、財務案例驗算
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #63, #70, #73
- 階段編號: T19 F1、F1b、F2
- 評估報告: 無
- 原因: 已實作，待獨立驗收
- 變更紀錄: 無

### R-009｜年度訂單分配與卡牌談判
- 狀態: review
- 優先級: P1
- 描述: 年度訂單分配應能建立客戶委員會，讓玩家與競爭對手透過卡牌、行動點及支持度競爭訂單。
- 驗收:
  - [ ] 會議能建立委員會並依客戶狀態選擇成員 ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_negotiation.py（test_committee_selection_order_size_and_rivals）｜2026-11-18
  - [ ] 卡牌資格、消耗及效果符合規則 ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_negotiation.py（test_card_playable_five_blocking_conditions_with_bilingual_messages、test_card_effects_costs_and_deferred_costs）｜2026-11-18
  - [ ] 會議結束後訂單分配會影響後續邀約 ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_negotiation.py（test_allocation_share_controls_offer_wins）｜2026-11-18
  - [ ] 關閉卡牌戰鬥時維持既有遊戲結果相容性 ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_negotiation.py（test_disabled_card_battle_is_bit_identical_to_pre_t4）｜2026-11-18
- 驗證方式: 自動測試、固定種子談判模擬
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #17, #25, #64, #65, #67
- 階段編號: T4 P1、T4 P2、T21 C1、C2、C3
- 評估報告: 無
- 原因: 已實作，待獨立驗收；需確認 default OFF 功能啟用策略
- 變更紀錄: 無

### R-010｜遊戲存檔與讀檔
- 狀態: review
- 優先級: P1
- 描述: 遊戲應保存及恢復必要狀態，包含遊戲進度、談判狀態及隨機數生成器狀態。
- 驗收:
  - [ ] 存檔再讀檔後可恢復相同遊戲狀態 ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_save.py｜2026-11-18
  - [ ] 談判進行中存讀檔後能以相同狀態繼續 ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_negotiation.py（test_mid_meeting_save_load_resumes_identically）｜2026-11-18
  - [ ] 舊版存檔相容範圍與失敗訊息有明確規格 ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_save.py｜2026-11-18
- 驗證方式: 自動測試、跨版本存檔案例
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #1, #7
- 階段編號: T0
- 評估報告: 無
- 原因: 已實作，待獨立驗收
- 變更紀錄: 無

### R-011｜CLI 文字操作介面
- 狀態: review
- 優先級: P2
- 描述: 玩家應能由命令列啟動遊戲、指定種子／難度／公司／語言，並透過文字選單完成遊戲操作。
- 驗收:
  - [ ] README 所列 CLI 啟動參數可正常解析 ｜ 證據: 無
  - [ ] CLI 可完成新遊戲、讀檔及至少一個季度操作 ｜ 證據: 無
- 驗證方式: CLI 自動化測試或人工操作紀錄
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #1
- 階段編號: T0
- 評估報告: 無
- 原因: 已找到實作，未找到專屬測試檔；列入待驗證
- 變更紀錄: 無

### R-012｜瀏覽器遊戲介面與 Pyodide 橋接
- 狀態: review
- 優先級: P0
- 描述: 玩家應能透過瀏覽器建立遊戲、執行主要操作、推進季度及存讀檔；瀏覽器 UI 透過 Web API 操作同一遊戲引擎。
- 驗收:
  - [ ] Web API 可建立遊戲、推進季度及保存遊戲 ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_webapi.py（test_web_bridge_plays_quarters_and_saves）｜2026-11-18
  - [ ] Web API 能正確回報無效操作與錯誤 ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_webapi.py（test_web_bridge_reports_errors_and_lang_switch）｜2026-11-18
  - [ ] 桌面及手機瀏覽器能完成核心操作流程 ｜ 證據: 無
  - [ ] 瀏覽器畫面能在目標瀏覽器正常載入且無阻斷性 JS 錯誤 ｜ 證據: 無
- 驗證方式: 自動 API 測試、桌面／手機瀏覽器人工驗收、JS syntax check
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #1, #4, #5, #26, #31
- 階段編號: T0
- 評估報告: 無
- 原因: 已實作；瀏覽器 E2E 及實機驗收尚缺證據
- 變更紀錄: 無

### R-013｜中文與英文介面
- 狀態: review
- 優先級: P1
- 描述: 遊戲事件、公司／技術名稱及操作錯誤應依目前語言提供一致的中文或英文內容。
- 驗收:
  - [ ] 語言切換後事件文字依語言顯示 ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_i18n.py｜2026-11-18
  - [ ] 英文 Web 狀態使用英文公司與技術文字 ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_webapi.py（test_english_web_state_uses_english_company_and_technology_copy）｜2026-11-18
  - [ ] 英文錯誤訊息有對應翻譯 ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_webapi.py（test_english_web_errors_are_localized）｜2026-11-18
- 驗證方式: 自動測試、介面人工抽查
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #5, #6, #7
- 階段編號: T0
- 評估報告: 無
- 原因: 已實作，待獨立驗收
- 變更紀錄: 無

### R-014｜科技樹時間河道與資訊迷霧
- 狀態: review
- 優先級: P1
- 描述: 瀏覽器應以時間河道呈現科技節點，並依遊戲規則隱藏尚未揭露的技術資訊。
- 驗收:
  - [ ] 未揭露技術的識別碼、年份及效果不出現在 Web payload ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_webapi.py（test_technology_fog_hides_identifiers_years_and_effects_until_revealed）｜2026-11-18
  - [ ] 英文資訊迷霧 payload 不洩漏隱藏技術文字 ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_webapi.py（test_english_fog_payload_does_not_reveal_hidden_technology_copy）｜2026-11-18
  - [ ] 科技河道在桌面與手機視窗均可操作 ｜ 證據: 無
- 驗證方式: 自動 API 測試、桌面／手機人工驗收
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #22, #28
- 階段編號: T8
- 評估報告: 無
- 原因: 資訊隱藏 API 有測試；視覺及手機操作未驗證
- 變更紀錄: 無

### R-015｜客戶與競爭者企業名錄
- 狀態: review
- 優先級: P2
- 描述: 遊戲應提供企業名錄資料，呈現客戶與競爭者的基本身分及分類資訊。
- 驗收:
  - [ ] 名錄資料的必要欄位及關聯可通過 lint ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_directory_lint.py｜2026-11-18
  - [ ] 名錄介面可依企業角色呈現對應資料 ｜ 證據: 無
- 驗證方式: 資料 lint、瀏覽器人工驗收
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #12, #14, #30
- 階段編號: T2
- 評估報告: 無
- 原因: 資料與介面已存在；完整 UI 驗收待補
- 變更紀錄: 無

### R-016｜操作前檢查、錯誤解釋與回饋
- 狀態: review
- 優先級: P1
- 描述: 遊戲操作應提供可讀的前置條件檢查、失敗原因及成功回饋，避免玩家面對無反應操作。
- 驗收:
  - [ ] 不符合條件的操作會回報結構化錯誤 ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_action_feedback.py｜2026-11-18
  - [ ] Preflight 可在不改變遊戲狀態下回報操作條件 ｜ 證據: 無
  - [ ] Web API 回饋包含可供 UI 呈現的操作結果 ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_webapi.py（test_t9_web_state_exposes_ephemeral_automatic_meeting_result）｜2026-11-18
  - [ ] 動畫、音效及計時器在目標瀏覽器符合視覺規格 ｜ 證據: 無
- 驗證方式: 自動測試、瀏覽器人工驗收
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #20, #23, #53, #56, #66, #68
- 階段編號: T9、T20 Phase A、T21 C2b、C4
- 評估報告: 無
- 原因: 已實作，部分 UI／互動驗收仍缺證據
- 變更紀錄: 無

### R-017｜遊戲內容資料與結構驗證
- 狀態: review
- 優先級: P1
- 描述: 事件、公司、科技樹、卡牌、名錄及歷史市場資料應具備可重複執行的結構與規則檢查。
- 驗收:
  - [ ] 卡牌及委員會資料可通過資料 lint ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_card_data_lint.py｜2026-11-18
  - [ ] 市場、晶圓廠與微影歷史資料可通過 lint ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_t5_data_lint.py｜2026-11-18
  - [ ] 專案資料整體 lint 可執行並回報錯誤 ｜ 證據: 可重跑檢查｜a7956ee260272310488ed2459db4c8a28bc6389b:chipwar/lint.py（python -m chipwar.lint）｜2026-11-18
  - [ ] 技術硬體資料可通過 lint ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_tech_hardware_lint.py｜2026-11-18
- 驗證方式: 自動測試及資料 lint
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #10, #11, #18, #37, #38
- 階段編號: T1、T3、T5、T17 Phase A
- 評估報告: 無
- 原因: 已實作，待獨立驗收；尚未執行檢查
- 變更紀錄: 無

### R-018｜策略模擬與平衡驗算
- 狀態: review
- 優先級: P1
- 描述: 專案應提供可重跑的 bot 策略模擬、跨種子平衡報告及指定版本成對比較，以檢查遊戲結果是否偏離核准基準。
- 驗收:
  - [ ] 可指定 seed 與策略執行完整遊戲模擬 ｜ 證據: 可重跑檢查｜a7956ee260272310488ed2459db4c8a28bc6389b:tools/simulate.py｜2026-11-18
  - [ ] 測試能區分單純擴廠策略與 competent 策略 ｜ 證據: 自動測試｜a7956ee260272310488ed2459db4c8a28bc6389b:tests/test_balance.py（test_spam_building_loses_to_competent_play）｜2026-11-18
  - [ ] CI 依 workflow 執行核准的平衡報告與 PR 成對比較 ｜ 證據: 可重跑檢查｜a7956ee260272310488ed2459db4c8a28bc6389b:.github/workflows/pages.yml｜2026-11-18
- 驗證方式: 固定種子模擬、成對平衡報告、CI
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #40, #42, #44, #45, #50, #51
- 階段編號: T7、T17 Phase B2a、T20
- 評估報告: 無
- 原因: 工具及 CI 步驟已存在；本回合未執行，核准目標仍須依設計文件確認
- 變更紀錄: 無

### R-019｜瀏覽器單檔建置與 CI
- 狀態: review
- 優先級: P1
- 描述: 專案應能將 Python 引擎與資料打包成可部署的單檔瀏覽器遊戲，並在 CI 執行 lint、測試、平衡檢查、建置及 JavaScript 語法檢查。
- 驗收:
  - [ ] Web build 可產生指定輸出 HTML ｜ 證據: 可重跑檢查｜a7956ee260272310488ed2459db4c8a28bc6389b:tools/build_web.py｜2026-11-18
  - [ ] CI workflow 包含 lint 與 pytest ｜ 證據: 可重跑檢查｜a7956ee260272310488ed2459db4c8a28bc6389b:.github/workflows/pages.yml｜2026-11-18
  - [ ] CI workflow 包含平衡驗算及 JavaScript syntax check ｜ 證據: 可重跑檢查｜a7956ee260272310488ed2459db4c8a28bc6389b:.github/workflows/pages.yml｜2026-11-18
  - [ ] Cloudflare Production 部署版本與指定 main commit 一致 ｜ 證據: 無
- 驗證方式: CI、單檔建置、Cloudflare 部署版本核對
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #4, #46
- 階段編號: T0、部署流程
- 評估報告: 無
- 原因: Build 與 CI 定義存在；Production 版本未在本回合驗證
- 變更紀錄: 無

### R-020｜遊戲內首次遊玩教學
- 狀態: todo
- 優先級: P2
- 描述: 提供可由玩家理解並完成首次遊戲主要操作的互動教學；PR #74 尚未合併，先列為待辦需求。
- 驗收:
  - [ ] 新玩家可由遊戲內入口啟動教學 ｜ 證據: 無
  - [ ] 教學可引導玩家完成開局、研發、接單及季度推進 ｜ 證據: 無
  - [ ] 教學可略過，略過後仍可正常遊戲 ｜ 證據: 無
- 驗證方式: 瀏覽器人工試玩及自動化 UI/API 測試
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #74（開啟中，未合併）
- 階段編號: T6
- 評估報告: 無
- 原因: PR 未合併；本條是待審查的初步需求
- 變更紀錄: 無

### R-021｜高管屬性、職位與忠誠／挖角
- 狀態: todo
- 優先級: P2
- 描述: 規劃中的高管系統應能以人物屬性、職位、忠誠及挖角機制影響公司管理；PR #75 尚未合併。
- 驗收:
  - [ ] 高管資料可載入並指派職位 ｜ 證據: 無
  - [ ] 高管屬性與忠誠能依規則影響公司狀態 ｜ 證據: 無
  - [ ] 挖角與反挖角具備可檢查的條件及結果 ｜ 證據: 無
- 驗證方式: 自動測試及遊戲內人工驗收
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #75（開啟中，未合併）
- 階段編號: T10
- 評估報告: 無
- 原因: 尚未合併；需求細節須由設計與 PR 審查確認
- 變更紀錄: 無

### R-022｜多幣制與歷史匯率
- 狀態: todo
- 優先級: P2
- 描述: 評估加入多幣別現金流及歷史匯率，並區分史實與架空模式；目前只有未合併規格提案。
- 驗收:
  - [ ] 可明確指定遊戲內基準幣別與換算時點 ｜ 證據: 無
  - [ ] 歷史匯率資料具備來源、單位、基準日及取得日 ｜ 證據: 無
  - [ ] 史實／架空模式切換不造成既有存檔或財務資料錯置 ｜ 證據: 無
- 驗證方式: 匯率資料驗證、財務自動測試、存檔相容測試
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #77（開啟中，未合併）
- 階段編號: PR-010
- 評估報告: 無
- 原因: 規格 PR 未合併；資料來源及換算規則尚待核准
- 變更紀錄: 無

### R-023｜廠區、設備採購與陣營商戰
- 狀態: todo
- 優先級: P2
- 描述: T11–T13 規劃擴充廠區、關鍵機台／工具供應、設備稀缺分配及陣營策略；目前文件與供應商資料不代表引擎已完成。
- 驗收:
  - [ ] 廠區與晶圓廠的歸屬及容量關係有明確規格 ｜ 證據: 無
  - [ ] 設備供應量與採購分配可重現 ｜ 證據: 無
  - [ ] 出口管制與陣營狀態依歷史條件生效 ｜ 證據: 無
- 驗證方式: 規格審查、自動測試及固定種子模擬
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: 無
- 階段編號: T11、T12、T13
- 評估報告: 無
- 原因: 僅見設計／交接規劃及部分資料，尚未確認完整引擎實作
- 變更紀錄: 無

### R-024｜逐筆訂單戰鬥與產業特別事件
- 狀態: todo
- 優先級: P2
- 描述: 評估將歷史訂單案例轉為可互動的逐筆訂單競爭，並新增具明確觸發條件的產業年曆／特別事件系統。
- 驗收:
  - [ ] 訂單案例可對應客戶、年份、競爭者及決策因素 ｜ 證據: 無
  - [ ] 訂單戰鬥結果能影響合約或市場狀態 ｜ 證據: 無
  - [ ] 特別事件能依指定日期或條件觸發並留下紀錄 ｜ 證據: 無
- 驗證方式: 設計審查、自動測試、歷史案例人工驗收
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: 無
- 階段編號: T15、T16
- 評估報告: 無
- 原因: 設計文件與案例資料存在，尚未證明引擎已實作
- 變更紀錄: 無

### R-025｜企業情報檔案與分級揭露
- 狀態: todo
- 優先級: P2
- 描述: 在現有企業名錄與資訊迷霧基礎上，評估提供可依情報等級揭露的公司檔案；名錄索引與完整情報檔案應區分。
- 驗收:
  - [ ] 企業索引僅顯示核准公開的識別資訊 ｜ 證據: 無
  - [ ] 公司檔案依情報等級揭露不同欄位 ｜ 證據: 無
  - [ ] 未達揭露等級的資料不出現在 API payload ｜ 證據: 無
- 驗證方式: API 自動測試及 UI 人工驗收
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #57（設計方向已合併；完整功能尚未驗證）
- 階段編號: T2b
- 評估報告: 無
- 原因: 設計規範與部分資訊迷霧存在；完整企業情報檔案尚待確認
- 變更紀錄: 無

## 4. 無法確定的事

| 編號 | 待確認事項 | 為何無法判斷／需要補充的資訊 |
|---|---|---|
| U-001 | 本次優先級 P0/P1/P2 是否符合產品優先順序 | 目前依主流程依賴性推論，需使用者或 Claude 確認 |
| U-002 | R-001 至 R-019 的需求拆分是否合適 | 部分子系統可獨立驗收，也可能應依既有 T 任務合併；需決定需求追蹤粒度 |
| U-003 | 各項測試是否完整覆蓋驗收條件 | 本次只確認測試檔及部分測試函式存在，未逐一執行或做覆蓋率分析 |
| U-004 | 測試檔是否已依 v2.1 要求標記 R 編號 | 目前測試函式名稱多未見 R 編號；需決定是否由後續追蹤腳本要求測試名稱／註解包含 R-xxx |
| U-005 | PR #74 教學功能最終範圍 | PR 未合併，需由 Claude 審查教學步驟、略過／重播與保存需求 |
| U-006 | PR #75 高管系統的正式玩法與數值 | PR 未合併；人物數量、職位效果、忠誠與挖角規則須依最終規格判定 |
| U-007 | PR #77 多幣制規格是否採納 | PR 未合併；基準幣別、匯率來源、換算日期及史實／架空模式尚待決定 |
| U-008 | T11–T13 的正式範圍與順序 | 交接文件列出廠區、設備、陣營系統，但目前無完整核准驗收條件 |
| U-009 | T15 訂單戰鬥是否取代或補充年度訂單談判 | `order_battles.json` 是歷史案例資料；是否進入遊戲回合尚待產品決策 |
| U-010 | T16 特別事件與既有 events 系統的界線 | 需定義是新增事件資料、獨立年曆 UI，還是另一套事件引擎 |
| U-011 | T2b 情報等級及資料揭露規則 | 現有科技迷霧測試不等於公司情報分級；需定義等級、資料欄位與玩家取得方式 |
| U-012 | CLI 是否仍是正式支援介面 | README 有使用說明，但未找到 CLI 專屬測試或支援矩陣 |
| U-013 | 手機與桌面瀏覽器的正式支援矩陣 | 未取得瀏覽器版本、最小解析度、行動裝置驗收紀錄 |
| U-014 | Cloudflare Production 是否對應目前 main | 本次未登入 Cloudflare 或檢查線上部署版本；不可據此宣稱部署已完成 |
| U-015 | 本次基準 commit 的 CI 是否通過 | 已讀 workflow 定義，但未查驗對應 commit 的最新 Actions run 結果 |
| U-016 | 遊戲平衡的核准目標值 | HANDOFF 設有 acceptance stop rule；需引用核准的目標值與成對報告，不能自行設定門檻 |
| U-017 | 供應商資料是否有任何執行時用途 | `suppliers.json` 存在，但未找到對應採購引擎；需確認是否僅供未來 T12 |
| U-018 | `order_battles.json` 是否已由其他流程讀取 | 資料檔與 lint 存在，不足以證明遊戲引擎已載入並使用 |
| U-019 | `REQUIREMENTS.md` 是否應立即加入 P0 測試命名與 CI 關聯檢查 | 共用標準將測試命名／R 編號自動對照列為第二階段；本次交付不實作該檢查 |
| U-020 | 是否存在本次未讀取的未追蹤執行時功能 | 已依 Repo tree、主要模組、資料及測試盤點；仍需 Claude 審查是否有動態載入或隱藏入口未納入 |

### 待驗證項目（本次不得標 done）
- R-001 至 R-019：已實作功能均為 review；本回合未執行測試與驗收。
- R-002：良率與建廠結算的個別驗收證據尚不足。
- R-004：競爭對手行為固定種子重現的直接測試證據尚不足。
- R-011：CLI 無專屬測試檔。
- R-012、R-014、R-015、R-016：完整瀏覽器 UI／手機人工驗收尚未完成。
- R-018、R-019：工具及 workflow 存在，但本回合未執行。
- R-020 至 R-025：待辦／設計階段，不可視為已實作。

### 來源與版本註記
- Repo 文件：`README.md`、`HANDOFF.md`、`docs/DESIGN.md`、`docs/MANUAL.md`、`docs/MANUAL.en.md`、`docs/design/*`、`docs/handoff/*`。
- 專案規範：`REQUIREMENTS.md`、`ai/README.md`、`ai/TASKS.md`、`.claude/CLAUDE.md`、`.github/pull_request_template.md`。
- 共用規範：`siegfydj/llm-router/docs/requirements-spec.md`、`docs/report-block.md`。標準文件標示 v2，Repo README 引用 v2.1；其內文註明測試對應為 v2.1 新增，版本標示需統一。
- PR 狀態以本次讀取 GitHub PR 列表為準：#79 已合併；#74、#75、#77 開啟中；PR 編號僅作功能來源線索，不替代程式或測試證據。
- 本次未執行任何本機或 CI 測試；所有列出的測試檔均只代表已找到對應檔案。
