# Chipwar2026 功能盤點

- Repo: `siegfydj/chipwar2026`
- 基準: `main` @ `d5424eb`（ChatGPT 草稿依 `a7956ee` 盤點；兩者之間只有 CI 與文件變更）
- 日期: 2026-11-19
- 來源: ChatGPT 第 1 回合草稿（PR #80，`ai/outputs/2026-11-18-requirements-inventory/chatgpt-r1.md`），Claude 審查後整合；審查紀錄見 `ai/outputs/2026-11-18-requirements-inventory/review.md`
- 級別: A 程式類
- 狀態定義: 已在 main 找到實作者列為 `review`（待驗收）；僅文件／資料／未合併 PR 者不視為已實作。
- 證據定義: 只有找到實際測試檔或可重跑檢查時才列路徑。2026-11-19 Claude 在 `d5424eb` 執行 `python -m pytest -q`（324 passed）與 `python -m chipwar.lint`（0 錯誤），本表引用的 23 個測試檔、27 個具名測試都存在且通過。

## 1. 已實作功能盤點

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

## 2. 有資料／設計，但不應當作已實作功能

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
| 10 | 新版 UI 視覺方向 | `docs/design/BEOS_VISUAL_DIRECTION.md` | 不納入（設計規範） | 視覺規範不是可獨立執行的遊戲功能；依此規範實作的介面外殼另列 R-026 |
| 11 | 工作站介面外殼與模組導覽 | PR #82 開啟中（需修改） | R-026 | PR 未合併（Claude 2026-11-19 補登） |
| 12 | 談判舞台 UI V3（年度訂單會議畫面重做） | PR #83（工單）、#84（Gate A 美術）開啟中 | R-027 | 美術與工單未合併，尚無實作（Claude 2026-11-19 補登） |

## 3. 功能盤點觀察與推論

**觀察**
- README 將遊戲描述為 1987–2030 年季度制晶圓代工經營遊戲，列出 Browser、Terminal、Develop 三種使用／開發入口。
- `chipwar/engine.py` 是目前核心引擎；`web/index.html` 與 `chipwar/webapi.py` 構成瀏覽器操作層。
- main 上存在多個子系統及對應測試檔；測試檔名稱及測試函式可由 Repo 直接查得。
- PR 歷史中已合併的功能包括 T2、T4、T5、T7–T9、T17–T21 等；PR #74、#75、#77、#82、#83、#84 仍開啟，不能當成 main 已實作。
- `REQUIREMENTS.md` 的「需求清單」目前仍是範本，沒有正式 R 條目。
- `AGENTS.md`、`ai/AGENTS.md`、`ai/handoffs/AGENTS.md` 在 main 上不存在；本次遵循交接單及 `HANDOFF.md`。

**推論**
- 現有遊戲可按核心模擬、技術與生產、企業競爭、融資、談判、存檔、介面、資料品質及建置部署等需求群組管理。
- 測試檔存在只足以列為測試證據候選；是否完整覆蓋各驗收條件，仍須逐項審查測試內容並實際執行。
- P0/P1/P2 是依遊戲主流程依賴性提出的初步建議，不是使用者已核准的優先級。
