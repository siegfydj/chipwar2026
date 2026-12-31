# REQUIREMENTS.md｜需求規格與完成狀態

> 格式與規則見共用標準：https://github.com/siegfydj/llm-router/blob/main/docs/requirements-spec.md（v2.1）。任何 AI 或人接手，先讀 `AGENTS.md`、`NOTES.md`（若有），再讀這份。
> 欄位名後用半形冒號加空格；沒有內容寫「無」。禁止放入金鑰、權杖、帳號、私有網址、持股與金額、個資。
> 這份檔案給 AI 讀寫；人要查看時，由「專案總看板」解析本檔後顯示表格與完成度，不在此手寫總覽。
> 專案決定（擁有者 2026-11-23）：舊版存檔只是測試資料，不要求相容、不寫遷移；之後的存檔版本變更不需要讀舊檔。已通過的相容測試保留不刪，也不再擴充。

- 專案: chipwar2026
- 級別: A 程式類
- 最後更新: 2026-12-03
- 目前狀態: R-001～R-026、R-028 程式已實作（#74、#75、#77、#82 已合併），均為 review，待驗證者簽核後才能改 done；R-027 進行中；R-029（beta 前處理真實公司與人名、確認法律風險）進行中，目前在法務確認，資料修正排在最後；R-030（史實偏移模式，從 R-022 拆出；步驟 1 管線、步驟 2 事件時間軸、步驟 3a 節點軸、3b 對手軸已實作、進行中）與 R-031（全架空，從 R-030 拆出）已登記為 todo，五人小組評估見 PR-016、PR-017；PR-016 已全部裁示（事件先後清單已確認）、PR-017 已回覆虛構公司規則、其餘待擁有者裁示。驗證者：擁有者（清單見 docs/handoff/OWNER_VERIFICATION_CHECKLIST.md）

## 下一步

1. R-001～R-019（已實作、狀態 review）：由非 Claude 的驗證者依驗收條件逐項核對，填入驗證者與日期後改 `done`。
2. 開啟中的 PR 在說明中引用 R 編號：#74→R-020、R-012；#75→R-021；#77→R-022；#82→R-026；#83、#84→R-027。
3. 新需求（例如 PR-012 獲利路線）先做五角色評估，再登記新的 R 編號。

## 需求清單

### R-001｜季度回合、訂單履約與市場供需
- 狀態: review
- 優先級: P0
- 描述: 遊戲應依季度推進，產生客戶訂單邀約，支援接受與履約，並依市場需求、產能、供需與價格規則結算營收及短交影響。
- 驗收:
  - [x] 指定隨機種子可重現相同遊戲結果 ｜ 證據: 自動測試｜d5424eb:tests/test_engine.py::test_deterministic_with_seed｜2026-11-19
  - [x] 合約收入不得超過合約約定數量 ｜ 證據: 自動測試｜d5424eb:tests/test_engine.py::test_revenue_capped_by_contract_volume｜2026-11-19
  - [x] 短交會依規則產生違約處罰與信任下降 ｜ 證據: 自動測試｜d5424eb:tests/test_engine.py::test_shortfall_penalty_and_trust_loss｜2026-11-19
  - [x] 市場邀約與現貨銷售受需求／供給限制 ｜ 證據: 自動測試｜d5424eb:tests/test_engine.py::test_offers_bounded_by_market_demand、d5424eb:tests/test_engine.py::test_spot_sales_capped_and_oversupply_cuts_price｜2026-11-19
- 驗證方式: 自動測試、固定種子遊戲模擬
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #1, #8, #18
- 階段編號: T0、T5
- 評估報告: 無
- 原因: 已實作；已勾選項目的證據測試在 d5424eb 存在且通過（2026-11-19 Claude 執行 pytest 324 passed、lint 0 錯誤）；待非 Claude 驗證者驗收
- 變更紀錄: 2026-11-19 Claude 審查 ChatGPT 盤點草稿（PR #80）後登記；證據改為 d5424eb 的具體測試

### R-002｜晶圓廠建設、生產與良率
- 狀態: review
- 優先級: P0
- 描述: 玩家應能建設晶圓廠並管理製程產能、生產量、良率、廠房成本及季度營運結算。
- 驗收:
  - [x] 研發完成後可依規則建造對應製程晶圓廠 ｜ 證據: 自動測試｜d5424eb:tests/test_engine.py::test_research_unlocks_next_node_and_build_fab｜2026-11-19
  - [ ] 晶圓廠建設及生產結果納入季度結算 ｜ 證據: 無
  - [ ] 良率變化符合引擎設定且不超過設定上限 ｜ 證據: 無
- 驗證方式: 自動測試、遊戲結算驗算
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #1
- 階段編號: T0
- 評估報告: 無
- 原因: 已實作；已勾選項目的證據測試在 d5424eb 存在且通過（2026-11-19 Claude 執行 pytest 324 passed、lint 0 錯誤）；待非 Claude 驗證者驗收；建廠結算與良率上限兩項尚無直接測試
- 變更紀錄: 2026-11-19 Claude 審查 ChatGPT 盤點草稿（PR #80）後登記；證據改為 d5424eb 的具體測試

### R-003｜可選公司與歷史特性
- 狀態: review
- 優先級: P1
- 描述: 新遊戲應能選擇資料定義的可玩晶圓代工公司，套用其起始年份、資金、技術、廠房、上市狀態及期間性歷史特性。
- 驗收:
  - [x] 公司特性依啟用年份與條件生效 ｜ 證據: 自動測試｜d5424eb:tests/test_traits.py::test_smic_cannot_research_euv_after_2019、d5424eb:tests/test_traits.py::test_umc_rd_cost_mult_only_for_newer_techs｜2026-11-19
  - [x] 公司起始狀態依公司資料建立 ｜ 證據: 自動測試｜d5424eb:tests/test_engine.py::test_difficulty_presets_change_start｜2026-11-19
  - [x] 禁止技術及客戶限制會阻止相應操作 ｜ 證據: 自動測試｜d5424eb:tests/test_traits.py::test_gf_2018_decision_event_bans_7nm、d5424eb:tests/test_traits.py::test_smic_loses_us_clients_from_2021｜2026-11-19
- 驗證方式: 自動測試、各公司固定種子開局檢查
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #1
- 階段編號: T0
- 評估報告: 無
- 原因: 已實作；已勾選項目的證據測試在 d5424eb 存在且通過（2026-11-19 Claude 執行 pytest 324 passed、lint 0 錯誤）；待非 Claude 驗證者驗收
- 變更紀錄: 2026-11-19 Claude 審查 ChatGPT 盤點草稿（PR #80）後登記；證據改為 d5424eb 的具體測試

### R-004｜競爭對手歷史進程與市場競爭
- 狀態: review
- 優先級: P1
- 描述: 競爭對手應依公司資料與歷史節點進展參與市場，影響玩家搶單機率、市占與價格。
- 驗收:
  - [x] 競爭對手啟用年份及技術進度符合資料設定 ｜ 證據: 自動測試｜d5424eb:tests/test_competitors.py::test_rivals_follow_their_timeline、d5424eb:tests/test_competitors.py::test_exited_rival_drops_out｜2026-11-19
  - [x] 對手市占與玩家搶單能力依競爭權重計算 ｜ 證據: 自動測試｜d5424eb:tests/test_competitors.py::test_share_drops_with_rivals_and_price_pressure、d5424eb:tests/test_competitors.py::test_strong_rivals_steal_all_offers｜2026-11-19
  - [ ] 相同隨機種子下對手行為可重現 ｜ 證據: 無
- 驗證方式: 自動測試、固定種子模擬
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #1, #17
- 階段編號: T0、T4 P1
- 評估報告: 無
- 原因: 已實作；已勾選項目的證據測試在 d5424eb 存在且通過（2026-11-19 Claude 執行 pytest 324 passed、lint 0 錯誤）；待非 Claude 驗證者驗收；同種子對手行為重現尚無直接測試
- 變更紀錄: 2026-11-19 Claude 審查 ChatGPT 盤點草稿（PR #80）後登記；證據改為 d5424eb 的具體測試

### R-005｜歷史事件與遊戲結局
- 狀態: review
- 優先級: P1
- 描述: 遊戲應依日期、條件及隨機機率觸發事件與選項，並在符合設定條件時進入破產、下市或併購結局。
- 驗收:
  - [x] 指定日期事件可依條件觸發並提供可用選項 ｜ 證據: 自動測試｜d5424eb:tests/test_engine.py::test_dated_event_fires_with_choices｜2026-11-19
  - [x] 暫時效果到期後可回復 ｜ 證據: 自動測試｜d5424eb:tests/test_engine.py::test_temporary_modifier_reverts｜2026-11-19
  - [x] 結局條件及結局訊息符合設定 ｜ 證據: 自動測試｜d5424eb:tests/test_end_states.py::test_negative_equity_has_zero_market_value_and_four_quarter_liquidation、d5424eb:tests/test_end_states.py::test_end_state_messages_use_configured_thresholds_in_both_languages｜2026-11-19
- 驗證方式: 自動測試、固定種子及結局門檻驗算
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #21, #61
- 階段編號: T7
- 評估報告: 無
- 原因: 已實作；已勾選項目的證據測試在 d5424eb 存在且通過（2026-11-19 Claude 執行 pytest 324 passed、lint 0 錯誤）；待非 Claude 驗證者驗收
- 變更紀錄: 2026-11-19 Claude 審查 ChatGPT 盤點草稿（PR #80）後登記；證據改為 d5424eb 的具體測試

### R-036｜章節目標、獎牌與獎勵
- 狀態: review
- 優先級: P1
- 描述: 擁有者 2026-12-26 轉述試玩回饋「無聊、沒有動力經營」後的改善第一項（研究與提案 docs/design/FUN_REDESIGN.md；五人小組 docs/design/decisions/PR-020-fun-redesign.md）。擁有者 2026-12-27 裁示採用、目標可以給遊戲內獎勵，門檻與分公司難度交由五人小組決定（docs/design/decisions/PR-021-fun-rulings.md）。1987–2030 分 8 章，每章 3 個目標（製程、對手、財務或營運），章節結束時達成 1／2／3 個得銅／銀／金牌，任期結束依獎牌給 S～D 評等；網頁頂部常駐本章目標與進度，達成、失敗、章節結算有橫幅與音效。目標文字依數字自動產生；後進或較弱的公司依 `company_adjust` 放寬（節點往前、成長目標縮小、排名放寬、短交額度）。獎勵：章節結束時依獎牌發現金（本章最後 4 季營收的 3%／6%／10%），金牌另讓最領先的對手延後 1 季。目標看板是唯讀投影、預設開；獎勵會改模擬，`goals.rewards.enabled` 預設關，等 R-030 平衡裁示後再開（PR-021）。門檻與獎勵為初始值、待平衡。
- 驗收:
  - [x] `goals.enabled` 預設 true（唯讀）、`goals.rewards.enabled` 預設 false；關閉看板時 `state()` 沒有 `goals` 欄位 ｜ 證據: tests/test_goals.py::test_defaults
  - [x] 看板開關前後、以及獎勵關閉時，同種子完整存檔相同；T20 與 main 逐位元相同 ｜ 證據: tests/test_goals.py（test_projection_does_not_change_simulation、test_rewards_off_by_default_keeps_simulation）；tools/t20_compare.py 200/200（2026-12-27）
  - [x] 資料檔驗證：章節連續覆蓋 1987–2030、每章 3 個目標、型別已知、節點存在、ID 不重複、`company_adjust` 只含已知公司 ｜ 證據: tests/test_goals.py（test_data_valid、test_web_wiring）
  - [x] 整局結束每章已結算、獎牌等於達成數、評等 S～D；中途破產的剩餘章節計入分母；讀檔後重算結果相同 ｜ 證據: tests/test_goals.py（test_full_game_grades、test_bankrupt_game_marks_unreached、test_save_load_same_view、test_mid_game_statuses）
  - [x] 獎勵在章節結束的那一季只發一次，金額符合公式，讀檔後不重發；金牌讓最領先對手延後 ｜ 證據: tests/test_goals.py（test_rewards_paid_once_at_chapter_end、test_gold_reward_delays_leading_rival）
  - [x] 分公司難度：competent 機器人普通難度每家 20 局，存活局評等分數中位數落在 0.55～0.75（B 區間附近） ｜ 證據: PR-021 §門檻（tsmc 0.667、umc 0.583、chartered 0.75、samsung 0.6、globalfoundries 0.625、smic 0.667、intel_foundry 0.75、startup 0.708）
  - [x] 獎勵不破壞平衡：8 家公司各 20 局，失敗局數合計 37→32（−3.1 個百分點，低於小組門檻 ±10） ｜ 證據: PR-021 §獎勵
  - [x] 網頁 `?play=rewards`／`?play=all` 打開獎勵、`?play=off` 隱藏看板，網址參數只能改這三個旗標 ｜ 證據: tests/test_goals.py::test_web_wiring；瀏覽器截圖（PR 說明）
  - [ ] R-030 平衡裁示後，把 `goals.rewards.enabled` 改為 true 並在同一個 PR 更新偏移「無」基準證據 ｜ 證據: 無
- 驗證方式: 自動測試、T20 比對、機器人校準、瀏覽器截圖、擁有者試玩
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #147
- 階段編號: 無
- 評估報告: docs/design/decisions/PR-020-fun-redesign.md、docs/design/decisions/PR-021-fun-rulings.md
- 原因: 試玩回饋「無聊、沒有動力」；量測顯示沒有中期目標、結局沒有比較基準（FUN_REDESIGN §2 D3）
- 變更紀錄: 2026-12-26 Claude 登記並實作（預設關閉）；2026-12-27 擁有者裁示採用、可給獎勵、門檻交小組；小組決定看板預設開、獎勵預設關（等 R-030）、分公司難度與獎勵數值（PR-021）

### R-037｜年度成績單
- 狀態: review
- 優先級: P2
- 描述: 同 R-036 的改善第二項，擁有者 2026-12-27 裁示採用。每年 Q4 結算後顯示一張可收起的卡片：營收與市值年增率、淨利、製程排名（在市場中的對手間）、主力節點市占與最大對手、違約金、新紀錄徽章（營收、淨利、市值新高、首次製程第一）與 5 星評分。只讀每季歷史與對手節點紀錄，不改模擬、不寫存檔；預設開（PR-021）。
- 驗收:
  - [x] `config.json` 的 `year_report.enabled` 預設 true；關閉時 `state()` 沒有 `year_report` 欄位 ｜ 證據: tests/test_goals.py::test_defaults
  - [x] 只在剛結算完 Q4 時有資料；第一年沒有年增率；紀錄種類與星數在範圍內 ｜ 證據: tests/test_goals.py::test_year_report_only_after_q4
  - [x] 開關前後模擬相同（同 R-036 的存檔比對與 T20） ｜ 證據: tests/test_goals.py::test_projection_does_not_change_simulation
  - [x] 卡片不阻擋操作、可收起；破紀錄才出聲 ｜ 證據: 瀏覽器截圖（PR 說明）
  - [ ] 擁有者試玩確認 ｜ 證據: 無
- 驗證方式: 自動測試、瀏覽器截圖、擁有者試玩
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #147
- 階段編號: 無
- 評估報告: docs/design/decisions/PR-020-fun-redesign.md、docs/design/decisions/PR-021-fun-rulings.md
- 原因: 試玩回饋「無聊」；量測顯示缺少可比較的成績與對手排名（FUN_REDESIGN §2 D3、D5）
- 變更紀錄: 2026-12-26 Claude 登記並實作（預設關閉）；2026-12-27 擁有者裁示採用，小組決定預設開（唯讀，不改基準）

### R-006｜科技樹、研發、技術能力與授權
- 狀態: review
- 優先級: P0
- 描述: 玩家應依科技樹前置條件研發製程及技術，並依設定套用技術能力、硬體依賴與授權效果。
- 驗收:
  - [x] 科技樹前置條件與節點解鎖符合資料設定 ｜ 證據: 自動測試｜d5424eb:tests/test_techtree.py::test_only_available_techs_can_be_researched_and_effects_apply、d5424eb:tests/test_techtree.py::test_lint_catches_cycle_missing_ref_and_bad_effect｜2026-11-19
  - [x] 技術能力點數及可見資訊符合規則 ｜ 證據: 自動測試｜d5424eb:tests/test_tech_capability.py::test_capability_data_matches_formula、d5424eb:tests/test_tech_capability.py::test_public_state_keeps_fog_of_war_for_capability｜2026-11-19
  - [x] 技術授權資格與效果符合設定 ｜ 證據: 自動測試｜d5424eb:tests/test_tech_licensing.py::test_quota_prerequisites_duplicates_cash_and_disabled、d5424eb:tests/test_tech_licensing.py::test_license_matches_research_effects_and_records_it｜2026-11-19
  - [x] 科技樹及硬體依賴資料可通過 lint ｜ 證據: 自動測試｜d5424eb:tests/test_tech_hardware_lint.py::test_shipped_data_has_verified_litho_and_game_design_dependencies｜2026-11-19
- 驗證方式: 自動測試、資料 lint、科技樹平衡報告
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #22, #28, #37, #38, #50, #59, #62
- 階段編號: T8、T17 Phase A、T17 Phase B2a、T18
- 評估報告: 無
- 原因: 已實作；已勾選項目的證據測試在 d5424eb 存在且通過（2026-11-19 Claude 執行 pytest 324 passed、lint 0 錯誤）；待非 Claude 驗證者驗收；預設關閉的子系統（T17、T18）正式驗收範圍待確認
- 變更紀錄: 2026-11-19 Claude 審查 ChatGPT 盤點草稿（PR #80）後登記；證據改為 d5424eb 的具體測試

### R-007｜公司融資、資本市場與財務估值
- 狀態: review
- 優先級: P0
- 描述: 玩家應能依公司狀態使用銀行貸款、公司債、IPO 及現金增資，並依財務規則計算債務服務與公司估值。
- 驗收:
  - [x] 貸款額度、利率與還款符合財務設定 ｜ 證據: 自動測試｜d5424eb:tests/test_engine.py::test_bank_loan_amortizes、d5424eb:tests/test_engine.py::test_loan_limit_enforced｜2026-11-19
  - [x] 公司債上市資格及額度限制有效 ｜ 證據: 自動測試｜d5424eb:tests/test_engine.py::test_bond_requires_listing、d5424eb:tests/test_finance_equity_bond.py::test_bond_negotiation_rate_limit_and_minimum｜2026-11-19
  - [x] IPO 獲利資格與股權稀釋符合設定 ｜ 證據: 自動測試｜d5424eb:tests/test_engine.py::test_ipo_requires_profit_then_dilutes、d5424eb:tests/test_finance_equity_bond.py::test_ipo_prerequisite_still_applies_and_negotiation_lists_after_success｜2026-11-19
- 驗證方式: 自動測試、財務公式驗算
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #58, #63, #70, #73
- 階段編號: T19 F0、F1、F1b、F2
- 評估報告: 無
- 原因: 已實作；已勾選項目的證據測試在 d5424eb 存在且通過（2026-11-19 Claude 執行 pytest 324 passed、lint 0 錯誤）；待非 Claude 驗證者驗收
- 變更紀錄: 2026-11-19 Claude 審查 ChatGPT 盤點草稿（PR #80）後登記；證據改為 d5424eb 的具體測試

### R-008｜融資談判與抵押品條款
- 狀態: review
- 優先級: P1
- 描述: 融資流程應支援談判卡牌、委員評分、抵押品、財務契約、違約處置及提前還款；IPO、現金增資與公司債也走同一套談判。
- 驗收:
  - [x] 融資談判能建立委員並計算支持度 ｜ 證據: 自動測試｜d5424eb:tests/test_finance_negotiation.py::test_manual_terms_formula_caps_and_never_exceed_request、d5424eb:tests/test_finance_negotiation.py::test_same_seed_same_negotiation｜2026-11-19
  - [x] 抵押品及契約違反處置符合設定 ｜ 證據: 自動測試｜d5424eb:tests/test_finance_collateral.py::test_pledge_card_locks_best_fab_raises_credit_and_discounts_rate、d5424eb:tests/test_finance_collateral.py::test_min_cash_breach_warns_then_accelerates_and_compliance_resets｜2026-11-19
  - [x] 提前還款金額與費用可正確計算 ｜ 證據: 自動測試｜d5424eb:tests/test_finance_collateral.py::test_early_repayment_fee_partial_full_and_unlock｜2026-11-19
  - [x] IPO、現金增資、公司債也能走談判：委任＝現行規則加費用（IPO 3%、增資 2%、公司債 0），手動依支持度調整折價或票面利率並有上下限 ｜ 證據: 自動測試｜34d12fa:tests/test_finance_equity_bond.py::test_ipo_delegate_equals_current_rules_plus_underwriting_fee、34d12fa:tests/test_finance_equity_bond.py::test_ipo_manual_discount_moves_with_support_and_is_capped、34d12fa:tests/test_finance_equity_bond.py::test_bond_negotiation_rate_limit_and_minimum｜2026-12-03
  - [x] IPO 先決條件不變；支持度過低限制釋股比例，拒絕時窗口關閉並扣信任；增資仍受間隔限制 ｜ 證據: 自動測試｜34d12fa:tests/test_finance_equity_bond.py::test_ipo_prerequisite_still_applies_and_negotiation_lists_after_success、34d12fa:tests/test_finance_equity_bond.py::test_ipo_low_support_caps_the_fraction_and_refusal_closes_the_window_four_quarters、34d12fa:tests/test_finance_equity_bond.py::test_secondary_offering_negotiation_and_cooldown｜2026-12-03
  - [x] 啟用時一鍵 IPO／公司債／增資等於委任，關閉時維持舊規則；預檢與實際動作一致；存檔含進行中的談判 ｜ 證據: 自動測試｜34d12fa:tests/test_finance_equity_bond.py::test_one_click_routes_to_delegate_when_enabled_and_legacy_when_not、34d12fa:tests/test_finance_equity_bond.py::test_preflight_matches_real_actions_for_every_kind、34d12fa:tests/test_finance_equity_bond.py::test_save_roundtrip_mid_equity_negotiation_and_kind_state｜2026-12-03
- 驗證方式: 自動測試、財務案例驗算
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #63, #70, #73
- 階段編號: T19 F1、F1b、F2
- 評估報告: 無
- 原因: 已實作；已勾選項目的證據測試在 d5424eb 存在且通過（2026-11-19 Claude 執行 pytest 324 passed、lint 0 錯誤）；待非 Claude 驗證者驗收
- 變更紀錄: 2026-11-19 Claude 審查 ChatGPT 盤點草稿（PR #80）後登記；證據改為 d5424eb 的具體測試；2026-12-03 Claude 補登 T19 F2（IPO、現金增資、公司債談判）的驗收條件與證據（原本只涵蓋銀行借款）

### R-009｜年度訂單分配與卡牌談判
- 狀態: review
- 優先級: P1
- 描述: 年度訂單分配應能建立客戶委員會，讓玩家與競爭對手透過卡牌、行動點及支持度競爭訂單。
- 驗收:
  - [x] 會議能建立委員會並依客戶狀態選擇成員 ｜ 證據: 自動測試｜d5424eb:tests/test_negotiation.py::test_committee_selection_order_size_and_rivals｜2026-11-19
  - [x] 卡牌資格、消耗及效果符合規則 ｜ 證據: 自動測試｜d5424eb:tests/test_negotiation.py::test_card_playable_five_blocking_conditions_with_bilingual_messages、d5424eb:tests/test_negotiation.py::test_card_effects_costs_and_deferred_costs｜2026-11-19
  - [x] 會議結束後訂單分配會影響後續邀約 ｜ 證據: 自動測試｜d5424eb:tests/test_negotiation.py::test_allocation_share_controls_offer_wins｜2026-11-19
  - [x] 關閉卡牌戰鬥時維持既有遊戲結果相容性 ｜ 證據: 自動測試｜d5424eb:tests/test_negotiation.py::test_disabled_card_battle_is_bit_identical_to_pre_t4｜2026-11-19
  - [x] 相剋圈（數據＞關係＞條件＞數據）：剋對方最近一張牌效果 ×1.5、被剋 ×0.5，T4 年度會議與融資談判共用 ｜ 證據: 自動測試｜34d12fa:tests/test_card_rules.py::test_wheel_is_a_proper_cycle、34d12fa:tests/test_card_rules.py::test_t4_effect_scales_by_wheel_only_when_enabled、34d12fa:tests/test_card_rules.py::test_losing_card_is_halved_and_same_stance_is_neutral、34d12fa:tests/test_card_rules.py::test_financing_cards_use_the_wheel_and_view_exposes_preview｜2026-12-03
  - [x] 豁免（擋對手某姿態一回合）、陷阱（蓋牌、觸發一次）、全域條件（每場一張）與數量上限符合規則 ｜ 證據: 自動測試｜34d12fa:tests/test_card_specials.py::test_exempt_blocks_that_stance_for_the_round_then_expires、34d12fa:tests/test_card_specials.py::test_trap_is_face_down_triggers_once_halves_and_inverts_and_costs_rival_ap、34d12fa:tests/test_card_specials.py::test_special_limits_enforced_by_shared_checks、34d12fa:tests/test_card_specials.py::test_global_condition_scales_stance_and_criterion｜2026-12-03
  - [x] 對手依難度使用豁免（普通以上）與隱藏陷阱、預告（困難）；預告等於對手實際開局 ｜ 證據: 自動測試｜34d12fa:tests/test_rival_specials.py::test_normal_rival_exempts_the_stance_you_used_most_for_next_round_only、34d12fa:tests/test_rival_specials.py::test_hard_rival_sets_a_hidden_trap_and_telegraphs、34d12fa:tests/test_rival_specials.py::test_telegraph_matches_what_the_rival_actually_leads_with、34d12fa:tests/test_rival_specials.py::test_easy_rival_uses_no_specials｜2026-12-03
  - [x] 關閉 card_rules 時結果與亂數逐位元不變（特殊牌不進牌庫、不抽全域條件、不新增狀態）；存檔含蓋牌與全域條件並可重現 ｜ 證據: 自動測試｜34d12fa:tests/test_card_rules.py::test_disabled_negotiation_results_identical_to_before_rules、34d12fa:tests/test_card_specials.py::test_specials_and_globals_exist_only_when_enabled_and_rng_untouched_when_off、34d12fa:tests/test_rival_specials.py::test_disabled_or_off_state_never_touches_member_fields、34d12fa:tests/test_card_specials.py::test_save_roundtrip_keeps_trap_shield_and_global｜2026-12-03
  - [x] 出牌時限（預設 30 秒，可選 60 秒或不限時）逾時強制委任、最後 10 秒警示、分頁背景暫停，以及加時鬧鐘（每場 1 個、每回合最多用 1 次）在兩種介面（工作站、單頁全覽）與桌機、手機寬度都能操作 ｜ 證據: 瀏覽器量測｜tools/browser_checks/check_t21_negotiation_ui.py：年度會議與財務談判畫面在工作站／單頁全覽 × 桌面／手機四種組合，30 秒起算、60 秒選項、≤10 秒警示、分頁轉背景 40 秒時鐘不走、加時 +15 秒且每回合一次（下一回合恢復）、出牌不重置期限、逾時強制委任並關閉畫面（貸款入帳）、不限時 300 秒不觸發、無橫向溢出；設定範圍另有 tests/test_card_specials.py::test_overtime_lint_range｜HEAD 建置｜2026-12-18｜CPython 替身伺服器、Playwright 假時鐘、僅 Chromium，未涵蓋真正的 Pyodide 與真機
- 驗證方式: 自動測試、固定種子談判模擬
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #17, #25, #64, #65, #66, #67, #68
- 階段編號: T4 P1、T4 P2、T21 C1、C2、C2b、C3、C4
- 評估報告: 無
- 原因: 已實作；已勾選項目的證據測試在 d5424eb 存在且通過（2026-11-19 Claude 執行 pytest 324 passed、lint 0 錯誤）；待非 Claude 驗證者驗收；預設關閉的 T21 卡牌規則啟用策略待確認
- 變更紀錄: 2026-11-19 Claude 審查 ChatGPT 盤點草稿（PR #80）後登記；證據改為 d5424eb 的具體測試；2026-12-03 Claude 補登 T21（相剋、特殊牌、對手特殊牌、倒數與加時）的驗收條件與證據，PR 清單補 #66、#68；倒數與加時的介面條件尚無可重複的自動化證據，維持未勾選；2026-12-18 Claude 提交 check_t21_negotiation_ui.py（CPython 替身伺服器、Playwright 假時鐘、僅 Chromium），擴充涵蓋 60 秒選項與分頁背景暫停後四種組合全數通過，該項改為已勾選（狀態仍為 review，待非 Claude 驗證者）

### R-010｜遊戲存檔與讀檔
- 狀態: review
- 優先級: P1
- 描述: 遊戲應保存及恢復必要狀態，包含遊戲進度、談判狀態及隨機數生成器狀態。
- 驗收:
  - [x] 存檔再讀檔後可恢復相同遊戲狀態 ｜ 證據: 自動測試｜d5424eb:tests/test_save.py::test_round_trip_mid_game、d5424eb:tests/test_save.py::test_loaded_game_continues_identically｜2026-11-19
  - [x] 談判進行中存讀檔後能以相同狀態繼續 ｜ 證據: 自動測試｜d5424eb:tests/test_negotiation.py::test_mid_meeting_save_load_resumes_identically｜2026-11-19
  - [x] 舊版存檔相容範圍與失敗訊息有明確規格 ｜ 證據: 自動測試｜d5424eb:tests/test_action_feedback.py::test_save_load_contract_and_invalid_version、d5424eb:tests/test_techtree.py::test_save_roundtrip_keeps_company_and_v1_loads｜2026-11-19
- 驗證方式: 自動測試、跨版本存檔案例
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #1, #7
- 階段編號: T0
- 評估報告: 無
- 原因: 已實作；已勾選項目的證據測試在 d5424eb 存在且通過（2026-11-19 Claude 執行 pytest 324 passed、lint 0 錯誤）；待非 Claude 驗證者驗收
- 變更紀錄: 2026-11-19 Claude 審查 ChatGPT 盤點草稿（PR #80）後登記；證據改為 d5424eb 的具體測試；2026-11-23 擁有者決定舊版存檔視為測試資料、不要求相容：第 3 項已通過的相容測試保留，失敗訊息規格維持，之後不再為舊檔擴充

### R-040｜本機名人堂（F4）
- 狀態: review
- 優先級: P2
- 描述: 試玩回饋「無聊、沒有再玩一局的理由」改善（docs/design/FUN_REDESIGN.md F4；順序與規則見 docs/design/decisions/PR-021-fun-rulings.md）。每局結束（任期完成或出局）把公司、難度、偏移程度、R-036 評等與分數、獎牌、市值、結束日期、是否出局、是否曾手動讀檔、是否開啟章節獎勵存進這台瀏覽器（最多 50 筆，依評等→分數→市值排序）；結算畫面顯示「這家公司的新紀錄」或之前的最佳成績與前 10 名；新遊戲畫面每家公司顯示「最佳 X」。只存在瀏覽器，不上傳、不進存檔、不改模擬。小組決定：手動讀檔過的局照樣記錄，但標「曾讀檔」（重新整理頁面讀自動存檔不算）。依賴 R-036 的評等（#147）。
- 驗收:
  - [x] 只用 localStorage（鍵 `chipwar.halloffame.v1`），上限 50 筆，不發任何網路請求 ｜ 證據: tests/test_hall_of_fame.py::test_storage_is_local_and_bounded
  - [x] 紀錄欄位齊全；排序依評等、分數、市值 ｜ 證據: tests/test_hall_of_fame.py::test_record_fields_and_ranking
  - [x] 只在遊戲結束那一刻記錄一次；結算畫面顯示新紀錄與前 10 名；新遊戲畫面顯示各公司最佳 ｜ 證據: tests/test_hall_of_fame.py::test_recorded_once_on_game_over_and_shown；瀏覽器（Edge）連玩兩局，名人堂 1→2 筆（PR 說明截圖）
  - [x] 手動讀檔標記、新遊戲清除 ｜ 證據: tests/test_hall_of_fame.py::test_loaded_save_marked_and_cleared_on_new_game
  - [ ] 擁有者試玩確認 ｜ 證據: 無
- 驗證方式: 自動測試、瀏覽器截圖、擁有者試玩
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: 無
- 階段編號: 無
- 評估報告: docs/design/decisions/PR-021-fun-rulings.md
- 原因: 結局沒有比較基準、沒有重玩理由（FUN_REDESIGN §2 D3）
- 變更紀錄: 2026-12-27 Claude 登記並實作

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
- 原因: 已實作；已勾選項目的證據測試在 d5424eb 存在且通過（2026-11-19 Claude 執行 pytest 324 passed、lint 0 錯誤）；待非 Claude 驗證者驗收；沒有 CLI 專屬測試
- 變更紀錄: 2026-11-19 Claude 審查 ChatGPT 盤點草稿（PR #80）後登記；證據改為 d5424eb 的具體測試

### R-012｜瀏覽器遊戲介面與 Pyodide 橋接
- 狀態: review
- 優先級: P0
- 描述: 玩家應能透過瀏覽器建立遊戲、執行主要操作、推進季度及存讀檔；瀏覽器 UI 透過 Web API 操作同一遊戲引擎。
- 驗收:
  - [x] Web API 可建立遊戲、推進季度及保存遊戲 ｜ 證據: 自動測試｜d5424eb:tests/test_webapi.py::test_web_bridge_plays_quarters_and_saves｜2026-11-19
  - [x] Web API 能正確回報無效操作與錯誤 ｜ 證據: 自動測試｜d5424eb:tests/test_webapi.py::test_web_bridge_reports_errors_and_lang_switch｜2026-11-19
  - [ ] 桌面及手機瀏覽器能完成核心操作流程 ｜ 證據: 無
  - [ ] 瀏覽器畫面能在目標瀏覽器正常載入且無阻斷性 JS 錯誤 ｜ 證據: 無
- 驗證方式: 自動 API 測試、桌面／手機瀏覽器人工驗收、JS syntax check
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #1, #4, #5, #26, #31
- 階段編號: T0
- 評估報告: 無
- 原因: 已實作；已勾選項目的證據測試在 d5424eb 存在且通過（2026-11-19 Claude 執行 pytest 324 passed、lint 0 錯誤）；待非 Claude 驗證者驗收；瀏覽器端對端與實機驗收尚缺證據
- 變更紀錄: 2026-11-19 Claude 審查 ChatGPT 盤點草稿（PR #80）後登記；證據改為 d5424eb 的具體測試

### R-013｜中文與英文介面
- 狀態: review
- 優先級: P1
- 描述: 遊戲事件、公司／技術名稱及操作錯誤應依目前語言提供一致的中文或英文內容。
- 驗收:
  - [x] 語言切換後事件文字依語言顯示 ｜ 證據: 自動測試｜d5424eb:tests/test_i18n.py::test_english_events_are_applied_with_fallback、d5424eb:tests/test_i18n.py::test_every_shipped_event_has_an_english_translation｜2026-11-19
  - [x] 英文 Web 狀態使用英文公司與技術文字 ｜ 證據: 自動測試｜d5424eb:tests/test_webapi.py::test_english_web_state_uses_english_company_and_technology_copy｜2026-11-19
  - [x] 英文錯誤訊息有對應翻譯 ｜ 證據: 自動測試｜d5424eb:tests/test_webapi.py::test_english_web_errors_are_localized｜2026-11-19
- 驗證方式: 自動測試、介面人工抽查
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #5, #6, #7
- 階段編號: T0
- 評估報告: 無
- 原因: 已實作；已勾選項目的證據測試在 d5424eb 存在且通過（2026-11-19 Claude 執行 pytest 324 passed、lint 0 錯誤）；待非 Claude 驗證者驗收
- 變更紀錄: 2026-11-19 Claude 審查 ChatGPT 盤點草稿（PR #80）後登記；證據改為 d5424eb 的具體測試

### R-014｜科技樹時間河道與資訊迷霧
- 狀態: review
- 優先級: P1
- 描述: 瀏覽器應以時間河道呈現科技節點，並依遊戲規則隱藏尚未揭露的技術資訊。
- 驗收:
  - [x] 未揭露技術的識別碼、年份及效果不出現在 Web payload ｜ 證據: 自動測試｜d5424eb:tests/test_webapi.py::test_technology_fog_hides_identifiers_years_and_effects_until_revealed｜2026-11-19
  - [x] 英文資訊迷霧 payload 不洩漏隱藏技術文字 ｜ 證據: 自動測試｜d5424eb:tests/test_webapi.py::test_english_fog_payload_does_not_reveal_hidden_technology_copy｜2026-11-19
  - [ ] 科技河道在桌面與手機視窗均可操作 ｜ 證據: 無
- 驗證方式: 自動 API 測試、桌面／手機人工驗收
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #22, #28
- 階段編號: T8
- 評估報告: 無
- 原因: 已實作；已勾選項目的證據測試在 d5424eb 存在且通過（2026-11-19 Claude 執行 pytest 324 passed、lint 0 錯誤）；待非 Claude 驗證者驗收；視覺與手機操作未驗證
- 變更紀錄: 2026-11-19 Claude 審查 ChatGPT 盤點草稿（PR #80）後登記；證據改為 d5424eb 的具體測試

### R-015｜客戶與競爭者企業名錄
- 狀態: review
- 優先級: P2
- 描述: 遊戲應提供企業名錄資料，呈現客戶與競爭者的基本身分及分類資訊。
- 驗收:
  - [x] 名錄資料的必要欄位及關聯可通過 lint ｜ 證據: 自動測試｜d5424eb:tests/test_directory_lint.py::test_shipped_directory_passes_lint、d5424eb:tests/test_directory_lint.py::test_directory_lint_rejects_duplicate_ids_unknown_nodes_bad_years_and_role_mismatch｜2026-11-19
  - [ ] 名錄介面可依企業角色呈現對應資料 ｜ 證據: 無
- 驗證方式: 資料 lint、瀏覽器人工驗收
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #12, #14, #30
- 階段編號: T2
- 評估報告: 無
- 原因: 已實作；已勾選項目的證據測試在 d5424eb 存在且通過（2026-11-19 Claude 執行 pytest 324 passed、lint 0 錯誤）；待非 Claude 驗證者驗收；名錄介面完整驗收待補
- 變更紀錄: 2026-11-19 Claude 審查 ChatGPT 盤點草稿（PR #80）後登記；證據改為 d5424eb 的具體測試

### R-016｜操作前檢查、錯誤解釋與回饋
- 狀態: review
- 優先級: P1
- 描述: 遊戲操作應提供可讀的前置條件檢查、失敗原因及成功回饋，避免玩家面對無反應操作。
- 驗收:
  - [x] 不符合條件的操作會回報結構化錯誤 ｜ 證據: 自動測試｜d5424eb:tests/test_action_feedback.py::test_action_error_code_and_legacy_string、d5424eb:tests/test_action_feedback.py::test_all_checklist_not_just_first_failed_item｜2026-11-19
  - [x] Preflight 可在不改變遊戲狀態下回報操作條件 ｜ 證據: 自動測試｜d5424eb:tests/test_action_feedback.py::test_readonly_preflight_matches_actual_action｜2026-11-19
  - [x] Web API 回饋包含可供 UI 呈現的操作結果 ｜ 證據: 自動測試｜d5424eb:tests/test_webapi.py::test_t9_web_state_exposes_ephemeral_automatic_meeting_result｜2026-11-19
  - [ ] 動畫、音效及計時器在目標瀏覽器符合視覺規格 ｜ 證據: 無
- 驗證方式: 自動測試、瀏覽器人工驗收
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #20, #23, #53, #56, #66, #68
- 階段編號: T9、T20 Phase A、T21 C2b、C4
- 評估報告: 無
- 原因: 已實作；已勾選項目的證據測試在 d5424eb 存在且通過（2026-11-19 Claude 執行 pytest 324 passed、lint 0 錯誤）；待非 Claude 驗證者驗收；動畫、音效與計時器的瀏覽器驗收待補
- 變更紀錄: 2026-11-19 Claude 審查 ChatGPT 盤點草稿（PR #80）後登記；證據改為 d5424eb 的具體測試

### R-017｜遊戲內容資料與結構驗證
- 狀態: review
- 優先級: P1
- 描述: 事件、公司、科技樹、卡牌、名錄及歷史市場資料應具備可重複執行的結構與規則檢查。
- 驗收:
  - [x] 卡牌及委員會資料可通過資料 lint ｜ 證據: 自動測試｜d5424eb:tests/test_card_data_lint.py::test_shipped_card_negotiation_data_passes_lint、d5424eb:tests/test_card_data_lint.py::test_committee_weights_must_sum_to_100｜2026-11-19
  - [x] 市場、晶圓廠與微影歷史資料可通過 lint ｜ 證據: 自動測試｜d5424eb:tests/test_t5_data_lint.py::test_t5_data_lints_clean｜2026-11-19
  - [x] 專案資料整體 lint 可執行並回報錯誤 ｜ 證據: 可重跑檢查｜d5424eb:chipwar/lint.py（python -m chipwar.lint，結束碼 0）｜2026-11-19
  - [x] 技術硬體資料可通過 lint ｜ 證據: 自動測試｜d5424eb:tests/test_tech_hardware_lint.py::test_shipped_data_has_verified_litho_and_game_design_dependencies｜2026-11-19
- 驗證方式: 自動測試及資料 lint
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #10, #11, #18, #37, #38
- 階段編號: T1、T3、T5、T17 Phase A
- 評估報告: 無
- 原因: 已實作；已勾選項目的證據測試在 d5424eb 存在且通過（2026-11-19 Claude 執行 pytest 324 passed、lint 0 錯誤）；待非 Claude 驗證者驗收
- 變更紀錄: 2026-11-19 Claude 審查 ChatGPT 盤點草稿（PR #80）後登記；證據改為 d5424eb 的具體測試

### R-018｜策略模擬與平衡驗算
- 狀態: review
- 優先級: P1
- 描述: 專案應提供可重跑的 bot 策略模擬、跨種子平衡報告及指定版本成對比較，以檢查遊戲結果是否偏離核准基準。
- 驗收:
  - [x] 可指定 seed 與策略執行完整遊戲模擬 ｜ 證據: 可重跑檢查｜d5424eb:tools/simulate.py｜2026-11-19
  - [x] 測試能區分單純擴廠策略與 competent 策略 ｜ 證據: 自動測試｜d5424eb:tests/test_balance.py::test_spam_building_loses_to_competent_play｜2026-11-19
  - [x] CI 依 workflow 執行核准的平衡報告與 PR 成對比較 ｜ 證據: CI｜7e3027d:.github/workflows/pages.yml（main push 執行結果 success，run 44289925076）｜2026-11-19
- 驗證方式: 固定種子模擬、成對平衡報告、CI
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #40, #42, #44, #45, #50, #51
- 階段編號: T7、T17 Phase B2a、T20
- 評估報告: 無
- 原因: 已實作；已勾選項目的證據測試在 d5424eb 存在且通過（2026-11-19 Claude 執行 pytest 324 passed、lint 0 錯誤）；待非 Claude 驗證者驗收；平衡核准目標值須依設計文件確認
- 變更紀錄: 2026-11-19 Claude 審查 ChatGPT 盤點草稿（PR #80）後登記；證據改為 d5424eb 的具體測試

### R-019｜瀏覽器單檔建置與 CI
- 狀態: review
- 優先級: P1
- 描述: 專案應能將 Python 引擎與資料打包成可部署的單檔瀏覽器遊戲，並在 CI 執行 lint、測試、平衡檢查、建置及 JavaScript 語法檢查。
- 驗收:
  - [x] Web build 可產生指定輸出 HTML ｜ 證據: 可重跑檢查｜d5424eb:tools/build_web.py（輸出 1063 KB）｜2026-11-19
  - [x] CI workflow 包含 lint 與 pytest ｜ 證據: CI｜7e3027d:.github/workflows/pages.yml（run 44289925076 success）｜2026-11-19
  - [x] CI workflow 包含平衡驗算及 JavaScript syntax check ｜ 證據: CI｜7e3027d:.github/workflows/pages.yml（run 44289925076 success）｜2026-11-19
  - [ ] Cloudflare Production 部署版本與指定 main commit 一致 ｜ 證據: 無
- 驗證方式: CI、單檔建置、Cloudflare 部署版本核對
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #4, #46
- 階段編號: T0、部署流程
- 評估報告: 無
- 原因: 已實作；已勾選項目的證據測試在 d5424eb 存在且通過（2026-11-19 Claude 執行 pytest 324 passed、lint 0 錯誤）；待非 Claude 驗證者驗收；Cloudflare 正式站版本未核對
- 變更紀錄: 2026-11-19 Claude 審查 ChatGPT 盤點草稿（PR #80）後登記；證據改為 d5424eb 的具體測試

### R-020｜遊戲內首次遊玩教學
- 狀態: review
- 優先級: P2
- 描述: 首局 10 步互動教學（沿用 Gemini 腳本），用聚光框指出對應面板，中英雙語，可跳過、可重看；只對新局自動顯示一次。
- 驗收:
  - [x] 新局第一季自動顯示一次；已看過、或開機時載入既有自動存檔，都不自動顯示 ｜ 證據: 瀏覽器量測｜tools/browser_checks/check_tutorial_r020.py：工作站／單頁全覽 × 桌面／手機四種組合開局皆自動出現；已有自動存檔時重載不自動出現；跳過後重載不再出現｜main 03095e9 建置｜2026-11-23｜CPython 替身伺服器、僅 Chromium，未涵蓋真 Pyodide、Safari、Firefox；非擁有者簽核
  - [x] 頂部「教學」按鈕可隨時重看；按 Esc 或「跳過」可結束，結束後原本暫收的事件視窗會重新出現 ｜ 證據: 瀏覽器量測｜tools/browser_checks/check_tutorial_r020.py：按「教學」重看、Esc、跳過、跑完十步後，視圖與焦點都恢復；教學期間原本的對話視窗暫收（不可見），結束後重新出現（Esc 與跳過都測）｜main 03095e9 建置｜2026-11-23｜CPython 替身伺服器、僅 Chromium，未涵蓋真 Pyodide、Safari、Firefox；非擁有者簽核
  - [x] 10 步每一步的聚光框寬與高都大於 0，包含與 R-026 分頁介面合併之後 ｜ 證據: 自動測試｜3dcd173:tests/test_r020_r028_tutorial.py::test_tutorial_spotlight_targets_reveal_in_both_layouts；瀏覽器量測｜tools/browser_checks/check_tutorial_r020.py：四種組合 10 步聚光框寬高皆大於 0、目標不被頂部列遮住、卡片在畫面內｜main 03095e9 建置｜2026-11-23｜CPython 替身伺服器、僅 Chromium，未涵蓋真 Pyodide、Safari、Firefox；非擁有者簽核
  - [x] 教學卡片內切換中英後，卡片文字同步切換 ｜ 證據: 瀏覽器量測｜tools/browser_checks/check_tutorial_r020.py：卡片內「EN」切換後標題與內文改為英文，切回後恢復中文（桌面、手機工作站、手機單頁全覽）｜main 03095e9 建置｜2026-11-23｜CPython 替身伺服器、僅 Chromium，未涵蓋真 Pyodide、Safari、Firefox；非擁有者簽核
  - [x] 390px 寬手機畫面沒有橫向捲動，卡片停靠在畫面底部 ｜ 證據: 瀏覽器量測｜tools/browser_checks/check_tutorial_r020.py：390px 教學開啟時橫向溢出 0，卡片底部距畫面底 12px（兩種介面）｜main 03095e9 建置｜2026-11-23｜CPython 替身伺服器、僅 Chromium，未涵蓋真 Pyodide、Safari、Firefox；非擁有者簽核
- 驗證方式: 瀏覽器自動化測試（Playwright）加人工試玩
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #74
- 階段編號: T6
- 評估報告: 無（標準實施前已列入 docs/handoff/NEXT_TASKS.md T6）
- 原因: PR 已合併進 main；證據待補或待驗證者簽核（擁有者 2026-11-22 擔任驗證者，清單見 docs/handoff/OWNER_VERIFICATION_CHECKLIST.md）。實作者為 Claude
- 變更紀錄: 2026-11-19 Claude 依 PR #74 審查與擁有者決定細化驗收（只對新局自動顯示、與 R-026 相容）；2026-11-22 Claude 更正：先前誤標 done／in_progress，依規格『完成的定義』改為 review，已填證據者見各項

### R-021｜高管引擎：屬性、職位、忠誠與挖角（預設關閉）
- 狀態: review
- 優先級: P2
- 描述: 77 位高管（48 位虛構、23 位史實高管、5 位遮字致敬、1 位原創特殊角色 Alice Huang；其中 29 位為特殊角色，擁有者 2026-11-23 決定全部使用）可擔任 CEO、CTO、COO、CSO 與廠長，影響研發、良率、信任；有體力、忠誠、人才市場與雙向挖角。由 `executives.enabled` 控制，預設關閉。
- 驗收:
  - [x] `executives.enabled=false` 時，T20 200 局成對比較與 main 逐位元相同 ｜ 證據: 自動測試｜3dcd173:tests/test_executives.py::test_disabled_bot_runs_are_unchanged_by_the_hook；CI T20 200/200｜2026-11-22
  - [x] 開啟時各職位效果依公式計算，倍率限制在 0.94～1.06 ｜ 證據: 自動測試｜3dcd173:tests/test_executives.py::test_multiplier_is_clamped、test_cto_research_formula_and_ceo_third｜2026-11-22
  - [x] 存檔版本 7 往返後狀態相同；版本 1～6 的舊存檔可讀 ｜ 證據: 自動測試｜3dcd173:tests/test_executives.py::test_save_roundtrip_and_old_save、test_old_saves_v1_to_v6_load｜2026-11-22
  - [x] 開啟時 200 局平衡報告中，各公司失敗率的變化都在擁有者核准範圍內 ｜ 證據: 擁有者決定｜docs/handoff/PR_REVIEW_74_75_77_82_2026-11-19.md §7（接受中芯 −10pp）｜2026-11-19
  - [x] `executives.special_characters=false` 時，全部 29 位特殊角色（含 exec_050～054）不出現在名單、人才市場與存檔中 ｜ 證據: 自動測試｜3dcd173:tests/test_executives.py::test_special_characters_off_strips_them_from_a_saved_game、test_special_characters_off_never_enter_a_new_game、test_roster_lints_clean_and_special_switch（斷言 48＋29＝77）｜2026-11-22
- 驗證方式: 自動測試、成對平衡報告
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #75
- 階段編號: T10
- 評估報告: 無（設計見 docs/design/EXECUTIVES_FACTIONS.md，標準實施前已核准）
- 原因: PR 已合併進 main；證據待補或待驗證者簽核（擁有者 2026-11-22 擔任驗證者，清單見 docs/handoff/OWNER_VERIFICATION_CHECKLIST.md）。實作者為 Claude
- 變更紀錄: 2026-11-19 擁有者接受 T10 平衡報告中芯失敗率 −10pp（工具判定 CHECK）；真人原型特殊角色可預設顯示，或改以 Q 版呈現；2026-11-22 Claude 更正：先前誤標 done／in_progress，依規格『完成的定義』改為 review，已填證據者見各項；2026-11-23 擁有者決定：高管全部使用（描述由 54 位改為現況 77 位）；網頁不需要加隱藏開關，高管系統只做示範測試，R-021 以自動測試證據加擁有者確認平衡結果為準

### R-022｜多幣制與歷年匯率資料（引擎已合併、預設關閉；介面待做）
- 狀態: review
- 優先級: P2
- 描述: 引擎改以美元記帳，支援 9 種貨幣與 1987–2025 年月匯率；玩家仍每季決策一次，引擎在季內跑 3 個月子步驟。史實／架空模式與偏移程度已移到 R-030（擁有者 2026-11-23）。PR #77 交付規格、決策紀錄 PR-010 與匯率資料；PR #88 合併匯率引擎，`fx.enabled` 預設關閉；匯率介面另開 PR，介面完成並經擁有者驗證後才把預設改為開。
- 驗收:
  - [x] 匯率資料每筆都有來源、月份、平均與月底匯率、信心等級，`python -m chipwar.lint` 的匯率檢查 0 錯誤 ｜ 證據: 自動測試｜3dcd173:tests/test_fx_data_lint.py::FxDataLintTest::test_shipped_data_is_clean｜2026-11-22
  - [x] 匯率資料不打包進單檔網頁；只在需要時才讀取（擁有者 2026-11-19） ｜ 證據: 自動測試｜3dcd173:tests/test_web_build.py::WebBuildTest::test_fx_history_is_not_bundled、WebBuildTest::test_python_side_still_reads_fx_history｜2026-11-22
  - [x] 引擎功能預設關閉時，T20 200 局成對比較與 main 逐位元相同 ｜ 證據: CI T20 200/200 逐位元相同（#77 合併前）｜2026-11-20
  - [x] 匯率引擎隨 #88 合併、`fx.enabled` 預設關閉（擁有者 2026-11-23）；預設關閉時網頁不抓 `fx_history.json`、不跳提示，設為開時抓一次且不跳提示 ｜ 證據: 自動測試｜8e62a78:tests/test_fx_engine.py::test_off_by_default_and_on_switch；本機 Chromium＋CPython 替身（非真實 Pyodide）兩種設定各量一次｜2026-11-23
  - [ ] 匯率介面：財務頁顯示目前匯率與匯兌損益，提供避險（0／50／100%）與美元留存（0–80%）選項；中英文、手機 390px 不溢出；完成並經擁有者驗證後，才把 `fx.enabled` 預設改為開 ｜ 證據: 無
  - [ ] 匯率平衡關卡在偏移「中」（預設）下重驗（依賴 R-030 的偏移功能），結果不得比偏移「無」差過關卡門檻（擁有者 2026-11-23 接受目前偏移「無」的數字，要求之後重驗） ｜ 證據: 無
- 驗證方式: 資料 lint、自動測試、存檔相容測試
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #77、#88
- 階段編號: PR-010
- 評估報告: 無（擁有者裁示見 PR #77 的 docs/design/decisions/PR-010-fx-and-history-mode.md）
- 原因: PR 已合併進 main；證據待補或待驗證者簽核（擁有者 2026-11-22 擔任驗證者，清單見 docs/handoff/OWNER_VERIFICATION_CHECKLIST.md）。實作者為 Claude
- 變更紀錄: 2026-11-19 擁有者問「為何要包進網頁，不能即時讀？」，改為不打包、按需讀取；2026-11-22 Claude 更正：先前誤標 done／in_progress，依規格『完成的定義』改為 review，已填證據者見各項；2026-11-23 擁有者決定舊版存檔不要求相容、不寫遷移；第 4 項改為「新局選模式後鎖定並寫入存檔」（措辭待確認），不再要求舊存檔視為純史實；2026-11-23 擁有者決定史實模式不把時間寫死、由玩家選偏移程度（無／小／中／大）、教材級史實＝偏移無；新增兩條驗收（未勾選），幅度表為 Claude 草擬待確認；2026-11-23 擁有者裁示：#88 合併但 `fx.enabled` 預設關閉，介面好了再打開；史實／架空模式拆成 R-030（原第 4 項與偏移兩條移過去，措辭沿用但改在 R-030 重寫）；平衡數字全部接受，之後在偏移「中」重驗；標題與描述改為只含多幣制與匯率；新增三條驗收（預設關閉已有證據、匯率介面、偏移「中」重驗）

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
- 評估報告: docs/design/decisions/PR-013-factory-equipment-bloc.md（2026-11-23 五人小組提案，待擁有者裁示）
- 原因: 僅見設計／交接規劃及部分資料，尚未確認完整引擎實作
- 變更紀錄: 2026-11-19 Claude 審查 ChatGPT 盤點草稿（PR #80）後登記；2026-11-23 Claude 完成五人小組評估提案（PR-013），內含需擁有者裁示的項目；狀態維持 todo，不代表已開工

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
- 評估報告: docs/design/decisions/PR-014-order-battle-and-special-events.md（2026-11-23 五人小組提案，待擁有者裁示）
- 原因: 設計文件與案例資料存在，尚未證明引擎已實作
- 變更紀錄: 2026-11-19 Claude 審查 ChatGPT 盤點草稿（PR #80）後登記；2026-11-23 Claude 完成五人小組評估提案（PR-014），內含需擁有者裁示的項目；狀態維持 todo，不代表已開工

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
- 評估報告: docs/design/decisions/PR-015-corporate-intel-dossiers.md（2026-11-23 五人小組提案，待擁有者裁示）
- 原因: 設計規範與部分資訊迷霧存在；完整企業情報檔案尚待確認
- 變更紀錄: 2026-11-19 Claude 審查 ChatGPT 盤點草稿（PR #80）後登記；2026-11-23 Claude 完成五人小組評估提案（PR-015），內含需擁有者裁示的項目；狀態維持 todo，不代表已開工

### R-026｜工作站介面外殼與模組導覽（BeOS 精神致敬）
- 狀態: review
- 優先級: P1
- 描述: 以 BeOS 的工作方式為靈感重做主畫面外殼：頂部列、左側模組啟動器、分頁式模組視窗與總覽頁。只致敬精神，不使用 BeOS 名稱與素材；不改遊戲規則。
- 驗收:
  - [x] 只改 `web/index.html`（擁有者 2026-11-22 接受 #82 另加測試檔）；T20 200 局成對比較與 main 逐位元相同 ｜ 證據: CI T20 200/200｜#82 head f991b7e｜2026-11-20；擁有者決定｜2026-11-22
  - [ ] 淺色與系統深色模式下，頂部數字、總覽與圖表文字的對比度都至少 4.5:1 ｜ 證據: Claude 本機 Playwright 掃描 2026-11-20 與 2026-11-23 重掃（main 03095e9，工作站與單頁、淺色與深色，最低 5.02:1；僅停用的「發行公司債」低於 4.5:1，淺色 2.53、深色 3.29，擁有者 2026-11-22 接受此例外）；待擁有者目視驗收
  - [x] 開對話框時頂部列在遮罩之下，不擋住對話框 ｜ 證據: 瀏覽器量測｜tools/browser_checks/check_layout_r026_r028.py：1280×620 開對話框後，頂部列位置的點擊落在遮罩與對話框上，不是頂部列｜main 03095e9 建置｜2026-11-23｜CPython 替身伺服器、僅 Chromium，未涵蓋真 Pyodide、Safari、Firefox；非擁有者簽核
  - [x] 桌面版在任一分頁捲到底時，「下一季」按鈕與主要數字仍在畫面內 ｜ 證據: 瀏覽器量測｜tools/browser_checks/check_layout_r026_r028.py：1366×768 七個分頁與單頁全覽捲到底，「下一季」皆在畫面內｜main 03095e9 建置｜2026-11-23｜CPython 替身伺服器、僅 Chromium，未涵蓋真 Pyodide、Safari、Firefox；非擁有者簽核
  - [ ] 新增的文字與 aria-label 都有中英文 ｜ 證據: 部分證據｜tools/browser_checks/check_layout_r026_r028.py：英文模式下頂部列、啟動器、介面切換、總覽、橫幅的文字與 aria-label／title 無中文（橫幅只剩遊戲名「晶圓戰爭」與語言鈕「中文」）。尚未全過：英文模式晶圓廠卡的單位「K/月」（web/index.html:1948）、報告頁事件紀錄、名錄的里程碑與國名仍是中文（名錄與事件紀錄屬遊戲資料，單位是介面字串）；2026-11-23 main 03095e9；待擁有者決定要不要在本條處理
  - [x] 介面不出現「BeOS」字樣；工作區底色為 #28394A；只有活動視窗使用黃色標籤 ｜ 證據: 瀏覽器量測｜tools/browser_checks/check_layout_r026_r028.py：標題、可見文字、aria-label／title／alt／placeholder 都沒有「BeOS」；body 底色 rgb(40,57,74)＝#28394A；七個分頁每頁只有 1 個黃色標籤｜main 03095e9 建置｜2026-11-23｜CPython 替身伺服器、僅 Chromium，未涵蓋真 Pyodide、Safari、Firefox；非擁有者簽核
  - [ ] 總覽頁採 BeOS 視窗式呈現，不使用一排大型數字卡 ｜ 證據: 部分證據｜tools/browser_checks/check_layout_r026_r028.py：總覽有 5 個視窗；「看起來是視窗式、不是一排大數字卡」是目視判斷，待擁有者驗收；2026-11-23 main 03095e9
  - [x] 與 R-020 教學相容：10 步的聚光框寬與高都大於 0 ｜ 證據: 瀏覽器量測｜tools/browser_checks/check_tutorial_r020.py：工作站與單頁全覽 10 步聚光框寬高皆大於 0（桌面與手機）｜main 03095e9 建置｜2026-11-23｜CPython 替身伺服器、僅 Chromium，未涵蓋真 Pyodide、Safari、Firefox；非擁有者簽核
  - [x] 390px 寬手機與 1366×768 桌面都沒有橫向捲動，所有模組都能切換 ｜ 證據: 瀏覽器量測｜tools/browser_checks/check_layout_r026_r028.py：1366×768 七個分頁、390px 七個模組 × 兩種介面，橫向溢出皆為 0，皆可切換｜main 03095e9 建置｜2026-11-23｜CPython 替身伺服器、僅 Chromium，未涵蓋真 Pyodide、Safari、Firefox；非擁有者簽核
  - [ ] 沒有畫風切換；人物區只保留一個標示預覽的位置，等 R-027 的美術 ｜ 證據: 部分證據｜tools/browser_checks/check_layout_r026_r028.py：畫面上沒有畫風切換鈕，也沒有殘留的畫風設定；人物區「只留一個預覽位置」是目視判斷，待擁有者驗收；2026-11-23 main 03095e9
- 驗證方式: 瀏覽器自動化測試（Playwright）、對比度量測、人工試玩
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #82
- 階段編號: 無（設計依 docs/design/BEOS_VISUAL_DIRECTION.md）
- 評估報告: 無（擁有者 2026-11-16 決策「BeOS-first」，見 HANDOFF.md；標準實施前已核准）
- 原因: PR 已合併進 main；證據待補或待驗證者簽核（擁有者 2026-11-22 擔任驗證者，清單見 docs/handoff/OWNER_VERIFICATION_CHECKLIST.md）。實作者為 Claude
- 變更紀錄: 2026-11-19 擁有者決定：介面拿掉「BeOS」字樣（只是致敬）、總覽改 BeOS 視窗式、工作區改回 #28394A、人物只留單一輕 Q 畫風；2026-11-22 Claude 更正：先前誤標 done／in_progress，依規格『完成的定義』改為 review，已填證據者見各項

### R-027｜談判舞台 UI V3（年度訂單會議畫面重做）
- 狀態: in_progress
- 優先級: P1
- 描述: 依 UI V3 工單 v2.2 與 V3.1 增補，重做年度訂單會議畫面：單一輕 Q 人物、單一拔河支持度條、卡牌、秘書與團隊角色。先做 Gate A 美術，通過後做 Gate B 實作。
- 驗收:
  - [ ] Gate A 美術通過擁有者審查，並寫入決策紀錄 PR-011 ｜ 證據: 無
  - [ ] 支持度條左側數字依 V3.1 公式（S 乘 10 四捨五入後除以 10），右側＝100 減左側，右側標「流向競爭者」 ｜ 證據: 無
  - [ ] 會議進行中只擋「下一季」，與現行引擎行為一致 ｜ 證據: 無
  - [ ] 遊戲規則不變：T20 200 局成對比較與 main 逐位元相同 ｜ 證據: 無
  - [ ] 重做後的畫面保留 T21 已有功能：姿態徽章與相剋提示、全域條件／豁免／陷阱／對手陷阱與預告狀態列、出牌倒數與逾時強制委任、加時鬧鐘與其鬧鐘動畫（減少動態效果時關閉），並在工作站與單頁兩種介面都可操作 ｜ 證據: 無
- 驗證方式: 擁有者美術審查、瀏覽器自動化測試、成對比較
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #83, #84
- 階段編號: T4 P2（UI V3）
- 評估報告: 無（工單與審查見 PR #83 的 docs/handoff/WORKORDER_UI_V3_NEGOTIATION.md）
- 原因: Gate A 美術由 ChatGPT 修改中（PR #84）
- 變更紀錄: 2026-11-19 Claude 登記；2026-12-03 Claude 補驗收條件：舊畫面已有 T21 的計時、加時、姿態與特殊牌，V3 重做不得遺失

### R-028｜雙操作介面：單頁全覽／工作站分頁（擁有者指定必做）
- 狀態: review
- 優先級: P0
- 描述: 玩家必須可以在同一局遊戲中自行選擇兩種操作介面：「單頁全覽」（同一頁連續顯示所有現有指令及模組操作，參考原有單頁遊戲布局）及「工作站分頁」（R-026 的工作站外殼與七模組分頁）。兩者是同一套遊戲引擎、資料與操作的兩種視圖，不是教學彈窗或新遊戲模式。擁有者 2026-11-19 明示「無須評估必做」，因此不得排入可選方案或等待五角色評估。此需求的實作可納入 #82 階段二，但需要與 R-020 教學整合。
- 驗收:
  - [x] 介面有容易辨識且中英雙語、鍵盤與觸控可操作的「單頁全覽／工作站分頁」切換入口；兩種模式均可在開局及遊戲途中切換 ｜ 證據: 瀏覽器量測｜tools/browser_checks/check_layout_r026_r028.py：鍵盤 Enter／Space 可切換、觸控點擊可切換（390px）、開局與打完一季後切換都不推進季度、不呼叫引擎；英文模式切換入口文字與 aria-label 無中文｜main 03095e9 建置｜2026-11-23｜CPython 替身伺服器、僅 Chromium，未涵蓋真 Pyodide、Safari、Firefox；非擁有者簽核
  - [x] 單頁全覽同一頁可捲動看到現有所有七類模組的資訊與實際操作（晶圓廠／產能、訂單、研發、財務、企業、報告、總覽），不以只有快捷入口、靜態圖片或教學彈窗代替；重要操作如接單、研發、建廠、借款、下一季、存讀檔正常可用 ｜ 證據: 瀏覽器量測｜tools/browser_checks/check_layout_r026_r028.py：單頁全覽七類模組區塊皆可見，接單、研發、建廠、借款、下一季、存檔、讀檔控制項皆可操作；實際執行接單、研發、建廠、借款、下一季、存讀檔後狀態正確｜main 03095e9 建置｜2026-11-23｜CPython 替身伺服器、僅 Chromium，未涵蓋真 Pyodide、Safari、Firefox；非擁有者簽核
  - [ ] 工作站分頁保留已通過玩家試玩的七個模組入口、固定狀態列、焦點視窗及工作站視覺；選單與操作不因新增單頁模式而退化 ｜ 證據: 部分證據｜tools/browser_checks/check_layout_r026_r028.py：七個模組入口皆可切換、每頁一個黃色焦點視窗、狀態列固定；「與先前玩家試玩過的樣子一致」是目視判斷，待擁有者驗收；2026-11-23 main 03095e9
  - [x] 切換只改呈現方式，使用同一份已掛載的 DOM 操作元件與遊戲狀態；不開新局、不推進季度、不重設未提交輸入、不複製可執行控制或重複綁定事件、不影響已保存的存檔與歷史紀錄 ｜ 證據: 自動測試｜3dcd173:tests/test_r028_layout.py::test_layout_router_shared_dom_and_storage｜2026-11-22
  - [x] 使用者的介面選擇在重新整理頁面後保留；localStorage 不可用時可正常運作並採用工作站分頁作為預設，舊存檔可載入，不變更存檔 schema ｜ 證據: 自動測試｜3dcd173:tests/test_r028_layout.py::test_layout_router_shared_dom_and_storage｜2026-11-22
  - [x] R-020 的新局／舊存檔條件、可重看／可跳過及十步聚光框在兩種模式都能定位可見操作目標；切換及結束教學後能恢復開始前的視圖與焦點 ｜ 證據: 瀏覽器量測｜tools/browser_checks/check_tutorial_r020.py：兩種介面都能定位聚光框目標；Esc、跳過、跑完後，介面、視圖與焦點恢復到開始前｜main 03095e9 建置｜2026-11-23｜CPython 替身伺服器、僅 Chromium，未涵蓋真 Pyodide、Safari、Firefox；非擁有者簽核
  - [ ] 桌面 1366×768 與手機 390px 在兩種模式均無橫向捲動、可完成主要操作；新增文字及 aria-label 中英雙語、鍵盤焦點可見，深淺色可讀 ｜ 證據: 部分證據｜tools/browser_checks/check_layout_r026_r028.py：兩種介面在 1366×768、390px 皆無橫向溢出；鍵盤焦點在兩種介面各約 38～39 個控制項都有可見外框；淺色與深色對比度同 R-026（僅停用按鈕例外）；尚未量測「手機上完成接單、研發、建廠等主要操作」；2026-11-23 main 03095e9
  - [x] 只修改前端顯示與必要的前端測試；lint、pytest、Web build、node --check 全部通過，T20 200 局與同一主線基準逐位元相同 ｜ 證據: CI：lint、pytest 379、build、node --check、T20 200/200｜#82 head f991b7e｜2026-11-20
- 驗證方式: 獨立 Playwright 桌面／手機雙模式端對端測試、玩家 UAT、T20 200 局逐位元比較
- 驗證者: Claude（由非 #82/R-028 實作者的獨立對話核驗）
- 驗證日期: 無
- Issue: 無
- PR: #82（預計實作於階段二；本條需求先由獨立文件 PR 登記）
- 階段編號: R-026 延伸／UI 模式
- 評估報告: 無（擁有者 2026-11-19 明確決議無須評估、必做）
- 原因: PR 已合併進 main；證據待補或待驗證者簽核（擁有者 2026-11-22 擔任驗證者，清單見 docs/handoff/OWNER_VERIFICATION_CHECKLIST.md）。實作者為 Claude
- 變更紀錄: 2026-11-19 擁有者追加：「加一個需求 無須評估必做 玩家可以選擇 一頁全看所有指令 (教學頁面介面)或是工作站(分頁)」。此處「教學頁面介面」解作原本連續顯示所有操作的單頁布局，**不是** R-020 的十步引導對話框；2026-11-22 Claude 更正：先前誤標 done／in_progress，依規格『完成的定義』改為 review，已填證據者見各項

### R-029｜Beta 前處理真實公司與真實人名資料，並確認法律風險
- 狀態: in_progress
- 優先級: P0
- 描述: 擁有者 2026-11-22 說明：目前遊戲內使用真實公司名稱與真實人名只是開發階段做法；等 beta 測試前，所有真實公司資料與人名都要再修過，並確認是否有法律問題。處理方式（改名、架空化、取得授權、或保留）由擁有者決定；Claude 不是律師，不做法律結論。擁有者 2026-11-23 決定：①公司名稱目前不更動，先做法務確認清單；②人物與肖像照常使用，名字改為遮字（例：吳OO、李OO）；③資料修正放在最後、上線前、法務釐清後再做，本階段不動任何資料。已知涉及位置（Claude 2026-11-22 以資料檔計數，尚未逐筆審視、也尚未掃描文件、測試、事件與歷史資料）：chipwar/data/companies.json（8 家，其中 7 家為真實公司）、clients.json（24）、suppliers.json（14）、directory.json（28）、competitors.json；executives.json（77 位，其中 23 位為史實高管、28 位標示 based_on_real_person），以及 main 已合併的 23 張史實高管 Q 版肖像（web/art/portraits/、chibi_character_manifest.json；#92）。
- 驗收:
  - [ ] 擁有者決定處理方式與範圍（哪些真實名稱要換、哪些保留，肖像是否保留） ｜ 證據: 無（2026-11-23 已決定方向，見描述；公司名稱、遮字格式、肖像是否維持原樣仍待法務結論）
  - [ ] Beta 版本不再含擁有者決定要處理的真實公司名稱與人名（含資料檔、遊戲畫面文字、文件、圖片檔名與 manifest） ｜ 證據: 無
  - [ ] 法律風險已由擁有者指定的人確認並留下結論 ｜ 證據: 無（確認清單見 docs/handoff/R029_LEGAL_CHECKLIST_20261123.md，結論欄尚空）
  - [ ] 處理後 pytest、lint、CI 全綠，遊戲規則與平衡沒有非預期變化（或差異已被擁有者接受） ｜ 證據: 無
- 驗證方式: 擁有者人工確認；法律確認由擁有者指定
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: 無
- 階段編號: 無
- 評估報告: 無（尚未評估，是否評估由擁有者決定）
- 原因: 現行資料政策為「真實姓名預設顯示」（executives.json 說明；special_characters=false 時隱藏），beta 前需改寫或收斂此政策
- 變更紀錄: 2026-11-22 Claude 依擁有者訊息登記。優先級 P0 與驗收第 2～4 項為 Claude 依擁有者一句話說明草擬，待擁有者確認或修改；2026-11-23 Claude 完成資料盤點（只盤點、未處理任何名稱），見 docs/handoff/R029_REAL_NAME_INVENTORY_20261123.md，同名 .csv 有 owner_decision 欄供擁有者填寫；2026-11-23 記錄擁有者三項決定（見描述），Claude 建立法務確認清單 docs/handoff/R029_LEGAL_CHECKLIST_20261123.md，狀態改為 in_progress（只做了盤點與清單，尚未動任何資料，驗收項均未勾）；2026-11-23 補記專案既有決定（ORDER_COMBAT_SYSTEM.md §8、HISTORY_MODE_FX.md §4.2：內部 id 不變，只改顯示層）與擁有者的人名政策沿革，並把 R-023～R-025 評估中涉及真實公司與在世真人的未決事項併入 docs/handoff/R029_LEGAL_CHECKLIST_20261123.md；2026-11-23 擁有者回覆 exec_049「Alice Huang」非對應真人、同名巧合、不遮字（專案規格早有此記載，Claude 先前誤問，已更正）

### R-030｜史實偏移模式與偏移程度（全架空另開 R-031）
- 狀態: in_progress
- 優先級: P2
- 描述: 新局可選史實模式的偏移程度（教材級史實＝偏移無／偏移小／中／大；畫面預設選項為「中」，擁有者 2026-11-24 確認），選定後鎖定並寫入存檔；三軸微調與全架空見 R-031。史實模式依玩家選的偏移程度（無／小／中／大）把事件、對手進場與技術節點年份、人物在職年份前後移動，把匯率、市場與人物能力上下浮動，讓玩家無法靠記憶預判；偏移「無」就是教材級史實，與現行逐位元相同。偏移「中」＝前後 1 年、上下 10%（擁有者指定）；「小」「大」由擁有者授權 Claude 訂定（小＝前後 2 季、上下 5%；大＝前後 2 年、上下 20%），各項限制為 Claude 草擬。固定日期的文字（事件標題與內文、目錄里程碑）依偏移後的日期顯示，真實日期事件（例如 NVIDIA 交接）一樣偏移，匯率偏移用逐月獨立雜訊（擁有者 2026-11-24）。舊版存檔不要求相容。從 R-022 拆出（擁有者 2026-11-23）；全架空另開 R-031（擁有者 2026-11-24）。
- 驗收:
  - [x] 偏移「無」：既有測試全過，T20 200 局與 main 逐位元相同（步驟 1；之後每個步驟都要重驗） ｜ 證據: 自動測試｜87b92bc:既有 445 項＋tests/test_scenario.py（27 項）全數通過；本機 `tools/t20_compare.py --base-ref origin/main`：PASS 200/200，差異 0｜2026-11-24
  - [x] 同 seed、同程度的 `WorldSpec` 相同，存檔讀回後相同；不同 seed 至少一筆事件年季不同 ｜ 證據: 自動測試｜5f58242:tests/test_scenario.py::test_same_seed_and_level_give_the_same_spec_and_other_seeds_differ、5f58242:tests/test_scenario.py::test_save_carries_the_world_and_loads_it_back_whole、5f58242:tests/test_event_axis.py::test_same_seed_and_level_give_the_same_dates_and_other_seeds_differ、5f58242:tests/test_event_axis.py::test_a_saved_game_keeps_its_dates_and_does_not_recompute_them（目前只有事件軸；之後每加一軸要補同樣的測試）｜2026-11-24
  - [ ] 偏移量不超過各級上限，且在 1000 個 seed 上正負兩側都出現 ｜ 證據: 事件軸已有測試（5f58242:tests/test_event_axis.py::test_draws_cover_both_directions_and_stay_inside_the_level、test_schedule_obeys_every_rule：8 家公司×3 級×60 個 seed 偏移都在上限內）；節點軸（3a）已有測試（8de001d:tests/test_node_axis.py::test_nodes_stay_in_order_apart_inside_the_level_and_the_game：8 家公司×3 級×50 個 seed 偏移在上限內、節點先後與最小間隔成立；test_node_shifts_cover_both_directions_and_have_no_drift：正負兩側都出現且平均不漂移）；對手軸（3b）已有測試（92dd74a:tests/test_rival_axis.py::test_rivals_stay_inside_the_level_and_the_game：8 家公司×小／中／大×30 個 seed，個別偏移、進退場、節點年份都在上限內且不出遊戲年限、對手節點不早於自己的前一個節點且移動後至少隔 2 季（F4，test_two_moved_rival_nodes_never_land_in_the_same_quarter）、在場至少 4 季（F3，含結尾邊界：test_a_rival_too_late_to_move_freely_still_keeps_its_minimum_presence）；test_the_draw_covers_both_directions_and_has_no_drift：400 個 seed 正負兩側都出現且平均不漂移）；人物、經濟兩軸尚未做，做完才能勾
  - [x] 相依事件順序保持；開局事件不動；時點在遊戲年限內且不早於公司起始年 ｜ 證據: 自動測試｜5f58242:tests/test_event_axis.py::test_schedule_obeys_every_rule（8 家公司×小／中／大×60 個 seed：10 組先後約束成立、開局事件與節點綁定事件不動、時點在公司起始年～2030 內）、test_the_opening_event_does_not_move、test_events_before_the_company_starts_are_history_and_not_scheduled；節點綁定事件在步驟 3a 起跟著節點偏移，8de001d:tests/test_node_axis.py::test_node_bound_events_move_with_their_nodes_and_keep_every_rule、test_the_7nm_events_share_the_7nm_shift、test_bound_events_that_would_clash_are_kept_apart_and_in_order、test_a_node_bound_event_keeps_its_place_at_the_company_start_quarter；對手時程已在 3b 接上，92dd74a:tests/test_rival_axis.py::test_a_bound_event_adds_its_rivals_own_shift_to_the_node_shift、test_the_gf_events_follow_the_7nm_shift_and_gf_shift_and_stay_inside_the_level（`gf_drop_7nm`、`gf_7nm_decision` 的偏移＝7nm 節點偏移＋格芯個別偏移，夾在上限內）｜2026-11-24
  - [x] 沒有固定日期事件因碰撞而永遠不發生 ｜ 證據: 自動測試｜5f58242:tests/test_event_axis.py::test_every_scheduled_event_fires_once_at_its_moved_quarter（台積電、聯電、中芯×中／大×3 個 seed，逐季呼叫 `roll_event`：每個排程事件剛好在存檔裡的那一季觸發一次）、test_schedule_obeys_every_rule（同一季沒有兩個固定日期事件、順延不超過上限、後備路徑 0 次）｜2026-11-24
  - [ ] 偏移不為「無」時，事件標題與內文、目錄里程碑裡的固定日期都顯示偏移後的日期，沒有原始年份；日期代號標題（如「921」）改為以偏移後年季組成的名稱（lint 掃描年份數字與日期代號；目錄里程碑已由擁有者 2026-11-24 確認納入） ｜ 證據: 事件部分已做（5f58242:tests/test_event_axis.py::test_moved_events_show_the_moved_date_and_no_other_year、test_the_921_title_is_named_after_the_moved_year_and_quarter、test_shipped_event_dates_and_links_pass_the_lint；偏移「無」逐字相同：test_offset_none_reads_exactly_as_before_and_keeps_every_date）；目錄里程碑尚未做，做完才能勾
  - [x] 事件先後關係清單（10 組先後約束、10 筆節點綁定）進資料檔並有測試；沒列入的事件視為獨立。清單已由擁有者 2026-11-24 確認採用 ｜ 證據: 自動測試｜5f58242:chipwar/data/event_links.json＋tests/test_event_axis.py::test_shipped_event_dates_and_links_pass_the_lint、test_the_lint_catches_broken_dates_and_links、test_schedule_obeys_every_rule（先後約束已生效；節點綁定事件在步驟 3a 起跟著節點偏移；`gf_drop_7nm`、`gf_7nm_decision` 已在 3b 與格芯 7nm 時程同步）｜2026-11-24
  - [ ] 匯率偏移為逐月獨立雜訊（振幅＝歷史月波動 σ×係數，累積偏離夾在上限內）；偏移「無」或 `fx.enabled=false` 時不套用；重做歷史危機回測（1987–92、1997–98、2008 Q4）與 #88 匯率平衡關卡後通過 ｜ 證據: 無
  - [x] `WorldSpec` 生成不改變 `eng.rng` 狀態 ｜ 證據: 自動測試｜87b92bc:tests/test_scenario.py::test_the_level_never_touches_the_engine_rng（四個級別開局與逐季亂數狀態皆與基準相同）｜2026-11-24
  - [ ] 新局可選模式與偏移程度，選定後鎖定、存讀檔一致；手機 390px 不溢出、中英文都完整 ｜ 證據: 無
  - [ ] 機器人 200 局×各程度不當機不卡季；偏移「中」下台積電 50 局失敗率 5～15%、其餘公司與「無」相差 ±10pp、擺爛機器人仍失敗（跨多組 seed） ｜ 證據: 尚未達標。3a 實測（競爭型機器人，seed 1～50）：偏移「無」失敗 4/50；偏移「中」節點軸＋事件軸 21/50（42%，關卡 5～15%）；只開節點軸小 17/50、中 18/50、大 19/50；只開事件軸「中」14/50（主因 `intel_audit` 提早到 1987 年，見 HISTORY_MODE_FX §4.1a 步驟 3a 紀錄）；擺爛機器人在「無」與「中」都 50/50 失敗。擁有者 2026-11-24 裁示研發成本跟著偏移後年份、開局事件先不處理，平衡等人物、經濟軸接上後整體調。3b 實測（seed 1～100）：偏移「無」9/100；偏移「中」對手時程不動 44、只跟節點軸 51、完整對手軸 53；偏移「小」不動 47／完整 46；偏移「大」不動 50／完整 48；小與大看不出差別，「中」多出的 7～9 個百分點是否為雜訊未查證（一個標準誤約 5 個百分點）；擺爛機器人（seed 1～50）偏移「無」「中」都 50/50 失敗。之後要在偏移「中」重新量測
- 驗證方式: 自動測試、固定種子模擬、瀏覽器量測、擁有者人工確認
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: #107、#109、#110、#111
- 階段編號: PR-010（規格 §4、§4.1a）
- 評估報告: docs/design/decisions/PR-016-history-mode-and-offset.md（2026-11-23 五人小組提案；2026-11-24 擁有者裁示全部 7 題；事件先後清單已確認採用，見附錄第二版）
- 原因: 擁有者 2026-11-23 裁示從 R-022 拆出，並要求先做五人小組評估再登記
- 變更紀錄: 2026-11-23 Claude 登記；驗收條件為 PR-016 提案內容，取代 R-022 原第 4～6 項，待擁有者確認；狀態 todo 不代表已開工；2026-11-24 擁有者裁示：全架空另開 R-031、固定日期文字依偏移日期顯示、真實日期事件一樣偏移、小／大幅度由 Claude 先訂、事件先後清單由 Claude 提出擁有者確認、匯率用逐月雜訊；驗收新增相依清單與匯率雜訊兩條，日期條改寫（Claude 依裁示改寫，待擁有者確認措辭）；2026-11-24 擁有者回覆「ABC都同意採用」，清單確認（Claude 理解為照建議：A 類 7 組、B 類 3 組、C 類 10 筆），並確認第 2 題與目錄里程碑；2026-11-24 擁有者同意開工，Claude 完成步驟 1（`scenario.py`、`new_game(offset=)`、存檔 v9；尚不偏移任何東西），狀態改 in_progress，其餘驗收未勾選；2026-11-24 步驟 2：事件時間軸（偏移不為「無」時固定日期事件與年份窗口事件前後移動，撞季順延、10 組先後約束、開局事件與節點綁定事件不動；事件文字的日期改為 `{date}` 佔位符，偏移「無」逐字還原；目錄里程碑、對手與節點、人物、經濟、新局畫面尚未做），勾選 4 項；2026-11-24 步驟 3a（節點軸）實作；擁有者裁示：研發成本跟著偏移後年份、`euv_mass_production` 偏移量取兩節點平均、開局事件（`intel_audit`）造成的失敗率先不處理，平衡等其餘軸接上後整體調；目前偏移「中」機器人失敗率 42%，高於關卡 5～15%；2026-11-24 步驟 3b（對手軸）實作：對手到達節點的年份＝原年份＋共用節點偏移＋個別小偏移（上限 小 1／中 2／大 4 季），開局後進場或退場的對手另抽進退場偏移，`gf_drop_7nm`、`gf_7nm_decision` 與格芯 7nm 時程同步；偏移「無」仍逐位元相同（T20 200/200）；目錄里程碑、人物、經濟、新局畫面尚未做

### R-031｜全架空世界模式
- 狀態: todo
- 優先級: P3
- 描述: 新局可選「全架空」：劇本軸由事件模板池產生虛構危機（對手可能提前、延後，是否允許不出現待裁示）、人物軸由生成器產生虛構人物、經濟軸由生成器產生並只保留長期趨勢。三個生成器只用 `WorldSpec` 自己的 RNG、結果整份寫進存檔，常駐「架空」徽章。從 R-030 拆出（擁有者 2026-11-24「另開」）；依賴 R-030 的 `WorldSpec`、存檔欄位與新局畫面。優先級 P3 為 Claude 草擬，待擁有者確認。擁有者 2026-11-24 裁示：遊戲進行中每年依「史實該年公司數」與市場集中度檢查，公司數不足或過度集中就補虛擬公司，難度越高補越多只用在全架空；每年檢查，有公司下市或競爭者不足、造成寡頭獨占（無競爭、無遊戲性）時補（擁有者 2026-11-24，見 PR-017）。
- 驗收:
  - [ ] 同 seed 同設定生成結果相同，存檔讀回後相同 ｜ 證據: 無
  - [ ] 生成的名冊、事件表、對手時程、經濟序列通過現有 JSON 的 lint 與嚴重度上限 lint ｜ 證據: 無
  - [ ] 虛構名冊掃描不出現真實人名 ｜ 證據: 無
  - [ ] 虛構事件都有選項與反制；中英文欄位完整且不相同 ｜ 證據: 無
  - [ ] 機器人 200 局×多組 seed：稱職機器人存活率在實測後訂定的範圍內、擺爛機器人仍失敗、沒有開局即不可能存活的 seed ｜ 證據: 無
  - [ ] 對手不出現、提前、延後各情況不當機、不卡季，難度補償有效 ｜ 證據: 無
  - [ ] 虛擬公司補位：每年檢查公司數與集中度，低於史實該年公司數或過度集中時補虛擬公司，難度越高補越多；補入的公司與時點寫進存檔，同 seed 重現；虛擬公司名稱不與真實公司重複；史實各級（含偏移「無」）不補（擁有者 2026-11-24：只用在全架空）；有公司下市或競爭者不足造成寡頭獨占時補 ｜ 證據: 無
  - [ ] 史實逐年公司數表建立並經擁有者確認來源（Perplexity 查證，Claude 不自行編數字） ｜ 證據: 無
  - [ ] 新局可選全架空，常駐「架空」徽章，選定後鎖定、存讀檔一致；手機 390px 不溢出 ｜ 證據: 無
  - [ ] 虛構人物都有頭像（依擁有者選的策略）；與 28 位真實人物沒有可辨識的相似 ｜ 證據: 無
- 驗證方式: 自動測試、固定種子模擬、瀏覽器量測、擁有者人工確認
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: 無
- 階段編號: PR-010（規格 §4.1、§4.3）
- 評估報告: docs/design/decisions/PR-017-fictional-world-mode.md（2026-11-24 五人小組提案，待擁有者裁示）
- 原因: 擁有者 2026-11-24 回覆 PR-016 第 1 題，要求全架空另開需求；依規則先做五人小組評估再登記
- 變更紀錄: 2026-11-24 Claude 登記；驗收條件為 PR-017 提案內容，待擁有者確認；狀態 todo 不代表已開工；2026-11-24 擁有者回覆虛構公司規則：補虛擬公司只用在全架空、每年檢查、有公司下市或競爭者不足造成寡頭獨占時補，Claude 據此改寫描述與兩條驗收

### R-032｜付費轉蛋機制研究與輕量轉蛋設計（商業化時才啟動）
- 狀態: todo
- 優先級: P3
- 描述: 後期研究項目，要商業化時才做，目前不開工（擁有者 2026-11-24）。研究遊戲是否做成可抽轉蛋的付費機制，以及輕量級轉蛋的設計。擁有者方向：可以做輕量級的轉蛋機制；角色不作為影響遊戲結果的主要部分；除非以後做成對戰模式（對戰模式目前沒有需求編號，屆時另案）。初步調查（Claude 2026-11-24，網路搜尋，不是系統性統計）：抽卡手遊裡的經營元素多是副玩法，服務角色收集與抽卡，類型有偶像經紀人（偶像大師灰姑娘女孩、Idoly Pride、學園偶像大師）、餐廳與王國建設（Food Fantasy、Cookie Run: Kingdom；Shop Titans 免費遊玩但沒查到抽卡）、基地產線（明日方舟）、養成加卡組（賽馬娘）、球隊經營加球員卡（SEGA Football Club Champions）；以經營公司為核心的多是買斷制（Kairosoft《Game Dev Story》）或直接賣遊戲幣的免費遊戲，沒查到以經營公司為核心的抽卡遊戲。可借鏡的是有限名額加搭配（高階主管與人物的搭配、輪替），不需要抽卡。與 R-029（真實公司與人名的法律風險）相關。優先級與驗收條件為 Claude 草擬，待擁有者確認。
- 驗收:
  - [ ] 五人小組評估（商業化路線、輕量轉蛋設計方案、各地區轉蛋法規與商店政策、機率公示與保底、消費上限、與教材級史實定位的衝突）完成並經擁有者裁示 ｜ 證據: 無
  - [ ] 設計規格寫入 docs/design，並明文：抽到的角色或卡不是影響遊戲結果的主要因素（對戰模式除外，另案） ｜ 證據: 無
  - [ ] 若實作：預設關閉時既有測試與 T20 逐位元不變；啟用後機器人平衡關卡通過 ｜ 證據: 無
- 驗證方式: 五人小組評估報告、自動測試、擁有者人工確認
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: 無
- 階段編號: 無
- 評估報告: 無（商業化啟動時才做五人小組評估；規格原本是先評估再登記，這次由擁有者指示先登記）
- 原因: 擁有者 2026-11-24 看完抽卡手遊經營模擬調查後，指示寫入待辦清單、後期研究，商業化再說
- 變更紀錄: 2026-11-24 Claude 登記；內容來自擁有者指示與 Claude 初步調查；狀態 todo 不代表已開工

<!-- 格式範本，複製後修改，編號依序 R-001、R-002，不重用：

### R-001｜（一句話標題）
- 狀態: todo
- 優先級: P0
- 描述: 無
- 驗收:
  - [ ] （可檢查的條件） ｜ 證據: 無
- 驗證方式: 自動測試
- 驗證者: 無
- 驗證日期: 無
- Issue: 無
- PR: 無
- 階段編號: 無
- 評估報告: 無
- 原因: 無
- 變更紀錄: 無

-->

## 已放棄的需求（dropped）

（不刪除，移到這裡，並在「原因」寫明）

## 合併紀錄

> 由 GitHub Actions 在 PR 合併後自動追加，供追蹤與日後審計；只記錄，不代表需求已完成。需求狀態與證據仍以上方各條為準。

- 2026-11-18｜PR #81｜[Claude] ci: PR 合併後自動記錄到 REQUIREMENTS.md（標準 v2.2）｜需求: 無｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 無
- 2026-11-19｜PR #80｜[ChatGPT] docs: requirements inventory draft (2026-11-18)｜需求: R-001, R-025｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 無
- 2026-11-19｜PR #85｜[Claude] docs: 登記需求 R-001～R-027，並開 PR #74/#75/#77/#82 合併前工單｜需求: R-001, R-019, R-020, R-022, R-026, R-027｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 擁有者審閱；盤點草稿由
- 2026-11-19｜PR #74｜[Claude] feat(T6): in-game first-game tutorial + mobile viewport fix｜需求: R-012, R-020｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 待指派
- 2026-11-19｜PR #77｜[Claude] PR-010：多幣制規格、1987–2025 月匯率資料與匯率 lint（資料不打包進網頁）｜需求: R-022｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 待指派
- 2026-11-19｜PR #75｜[Claude] feat(T10): executive engine — attributes, positions, loyalty and poachi｜需求: R-021｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 待指派
- 2026-11-19｜PR #86｜docs(R-028): 必做雙介面 — 單頁全覽與工作站分頁可切換｜需求: R-020, R-026, R-028｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: Claude（非實作者對話
- 2026-11-19｜PR #82｜feat(R-026,R-028): 工作站分頁與單頁全覽可切換｜需求: R-020, R-026, R-027, R-028｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: Claude（非
- 2026-11-19｜PR #87｜[Claude] docs(ai): PR #82 獨立驗證 — R-026／R-028（需修改）｜需求: R-026, R-028｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: Claude；#82
- 2026-11-22｜PR #78｜docs: 給 AndyC 的一週交接清單｜需求: 無｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 無
- 2026-11-22｜PR #60｜docs: resolve PR57 review follow-ups and T0 role disclosure｜需求: 無｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 無
- 2026-11-22｜PR #89｜docs: R-020/21/22/26/28 改回 review，新增擁有者驗收清單｜需求: R-020, R-021, R-022, R-026, R-028｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 擁有者（尚未簽核
- 2026-11-22｜PR #90｜[Claude] feat(T10): historical founder teams + historical/fictional appearance m｜需求: R-021｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 無。擁有者
- 2026-11-22｜PR #91｜docs(art): 全角色 Q 版美術定稿與史實高管外觀規則｜需求: 無｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 無
- 2026-11-22｜PR #92｜feat(art): 23 位史實高管 Q 版角色 ID 契約與回歸驗證｜需求: 無｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 無
- 2026-11-22｜PR #93｜docs: 登記 R-029（beta 前處理真實公司與人名、確認法律風險），記錄 #92 擁有者驗證｜需求: R-029｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 無
- 2026-11-23｜PR #94｜docs(R-029): 真實公司與人名盤點（報告、CSV 決策欄、可重跑掃描腳本）｜需求: R-029｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 擁有者（R-029
- 2026-11-23｜PR #95｜docs(R-029): 法務確認清單，記錄擁有者 2026-11-23 的三項決定｜需求: R-029｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 無
- 2026-11-23｜PR #96｜docs: PR #88 匯率引擎擁有者驗收清單（含 Claude 實測結果與三項待裁示）｜需求: R-022｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 無
- 2026-11-23｜PR #97｜[Claude] docs: R-023～R-025 五人小組評估提案（PR-013～015）並補記 R-029 既有決定｜需求: R-023, R-024, R-025, R-029｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: ＿＿＿（文件提案，需擁有者裁示後評估才算完成；Claude
- 2026-11-23｜PR #98｜[Claude] docs: 記錄 Alice Huang 非對應真人，更正 PR-014 的誤問｜需求: R-024, R-029｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: ＿＿＿（文件記錄，依擁有者
- 2026-11-23｜PR #99｜[Claude] docs/tools: R-021 決定入帳；R-020／R-026／R-028 量測證據與腳本入庫｜需求: R-020, R-021, R-026, R-028｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: ＿＿＿（Claude
- 2026-11-23｜PR #100｜[Claude] docs: 舊版存檔不要求相容（擁有者 2026-11-23）｜需求: R-010, R-021, R-022｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: ＿＿＿（文件記錄，依擁有者
- 2026-11-23｜PR #101｜[Claude] docs: 史實模式不把時間寫死，玩家可選偏移程度｜需求: R-022｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: ＿＿＿（文件記錄，依擁有者
- 2026-11-23｜PR #88｜[Claude] PR-010 引擎：多幣制雙帳戶、避險、美元留存、季內月結算（預設關閉）｜需求: R-022, R-030｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 待指派
- 2026-11-23｜PR #102｜[Claude] docs: R-030 史實／架空模式與偏移程度——五人小組評估 PR-016 並登記需求｜需求: R-022, R-030｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 待擁有者指派；本
- 2026-11-23｜PR #103｜[Claude] docs: 記錄 PR-016 擁有者裁示（2026-11-24）；新增 PR-017 並登記 R-031 全架空｜需求: R-030, R-031｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 待擁有者指派；本
- 2026-11-23｜PR #104｜[Claude] docs: PR-016 附錄——事件先後關係清單草稿（待擁有者確認）｜需求: R-030｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 待擁有者指派；本
- 2026-11-24｜PR #105｜[Claude] docs: 事件先後清單第二版；記錄第 2 題、目錄與虛構公司規則的裁示｜需求: R-030, R-031｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 待擁有者指派；本
- 2026-11-24｜PR #106｜[Claude] docs: 記錄事件先後清單已確認採用，整理成實作依據｜需求: R-030｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 待擁有者指派；本
- 2026-11-24｜PR #107｜[Claude] R-030 步驟 1：WorldSpec 管線（偏移「無」逐位元相同，不改玩法）｜需求: R-030｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 待擁有者指派
- 2026-11-24｜PR #108｜[Claude] docs: 記錄虛構公司規則的回覆（只用在全架空、每年檢查）｜需求: R-031｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 待擁有者指派；本
- 2026-11-24｜PR #109｜[Claude] R-030 步驟 2：事件時間軸（偏移不為「無」時事件日期前後移動，文字跟著改日期）｜需求: R-030｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 無
- 2026-11-24｜PR #110｜[Claude] R-030 步驟 3a：節點軸（製程節點與技術年份跟著偏移）｜需求: R-030｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 無
- 2026-11-24｜PR #111｜[Claude] R-030 步驟 3b：對手軸（對手時程、進場與退場跟著偏移，格芯 7nm 事件同步）｜需求: R-030｜作者: siegfydj｜合併者: 待合併｜GitHub 審查: 無｜PR 填的驗證者: 無
- 2026-11-25｜PR #116｜[Claude] tools/ai: 夜間量測工具與 24 份可平行的 ChatGPT 交接單（不改規則）｜需求: 無｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 無
- 2026-11-25｜PR #83｜[Claude] docs: UI V3 談判舞台 Gate A 重作工單（交給 ChatGPT）｜需求: R-027｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 擁有者
- 2026-11-25｜PR #112｜[Claude] docs: 登記 R-032 付費轉蛋機制研究（後期研究，商業化時才啟動）｜需求: R-032｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 無
- 2026-11-25｜PR #115｜[Claude] docs: 研究筆記——RPG 角色自創系統的生成機制（玩家角色：自建或抽卡）｜需求: R-032｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 無
- 2026-11-25｜PR #121｜[Claude] ai: 交接單——事實查核複核給 ChatGPT Go，所有軸接上後的平衡重測給 ChatGPT A｜需求: R-030｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 無
- 2026-11-26｜PR #126｜[Claude] Add FEH artwork as internal reference (art/reference)｜需求: 無｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 無
- 2026-11-27｜PR #127｜[Claude] R-030 偏移「中」失敗率修正：研發加價改用史實年份、開局兩年事件不偏移｜需求: R-030｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 無
- 2026-11-27｜PR #125｜[ChatGPT A] research: rival foundry fab inventory｜需求: 無｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 無
- 2026-11-29｜PR #129｜[Claude] ai: V1 夜間批次 48,400 局驗收入 main，並規劃 V2 平衡驗證｜需求: R-030｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 無
- 2026-11-29｜PR #123｜[Docs] Archive Gate A owner R2–R4 acceptance records only｜需求: 無｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 無
- 2026-12-01｜PR #122｜[Claude] R-030 對手軸讀檔驗證（F2 後續）＋事實查核歸檔＋真實晶圓廠盤點交接單｜需求: R-030｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 無
- 2026-12-01｜PR #131｜[Claude] ai: TASKS 真實晶圓廠盤點改為待審查｜需求: 無｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 無
- 2026-12-01｜PR #114｜[Claude] docs: PR-018 失敗回歸機制（破產併吞與一次重來）——五人小組評估（待擁有者裁示）｜需求: R-021｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 無
- 2026-12-10｜PR #137｜Gate A negotiation stage art (T deck default), lands #84｜需求: 無｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 無
- 2026-12-10｜PR #84｜[ART DRAFT] Negotiation Stage V3 — BeOS theater, 2 portrait styles, H/T cards (G｜需求: 無｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 無
- 2026-12-17｜PR #132｜[Claude] 試玩回報改善＋接單卡牌戰＋借款簡報（新玩法預設關）｜需求: 無｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: Claude
- 2026-12-17｜PR #133｜[Claude] docs: REQUIREMENTS 補登 T19 F2 與 T21 的驗收條件與證據（R-008、R-009、R-027）｜需求: R-008, R-009, R-027｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 無，待非
- 2026-12-18｜PR #135｜[Claude] ai：建廠、招募高管小遊戲設計交接單｜需求: 無｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 無
- 2026-12-20｜PR #138｜[Claude] test: R-009 出牌計時與加時鬧鐘的可重複瀏覽器量測腳本｜需求: R-009｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 待非
- 2026-12-31｜PR #146｜[Claude] docs: 「無聊、沒動力經營」診斷、研究、提案與小組決議（PR-020、PR-021）｜需求: R-030, R-036, R-037, R-038, R-039, R-040, R-041, R-042｜作者: siegfydj｜合併者: siegfydj｜GitHub 審查: 無｜PR 填的驗證者: 罵斯，擁有者
