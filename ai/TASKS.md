# AI 任務

狀態：todo → review（已收到回覆，待 Claude 審查）→ done／blocked。交接單在 `handoffs/<任務>.md`。

| 任務 | 負責 | 狀態 | 說明 |
| --- | --- | --- | --- |
| 2026-11-18-requirements-inventory | chatgpt | done | 功能盤點與初版需求清單草稿；回覆後由 Claude 整合進 `REQUIREMENTS.md`。驗證者不得是實作者，審查可請 gemini 或使用者。交接單：`handoffs/2026-11-18-requirements-inventory.md`。2026-11-19 Claude 審查後整合為 R-001～R-027，見 `outputs/2026-11-18-requirements-inventory/review.md`；原始回覆在 PR #80 |
| 2026-11-19-pr82-workstation-shell-fixes | chatgpt | todo | 修正 PR #82 工作站介面外殼（R-026）與雙介面（R-028），並與 R-020 教學相容。驗證者：Claude。第 1～3 次交付已審查（`outputs/2026-11-19-pr82-workstation-shell-fixes/review.md`）：教學整合通過；仍需修改。第 4 回合：必修 A 對比度、B 單頁跳轉被頂部列蓋住、D 手機單頁模式教學定位；#74 合併後同步 main（9 處衝突採 #82 版本）。交接單：`handoffs/2026-11-19-pr82-workstation-shell-fixes.md`，修正清單見 review.md §4、§6.4 |
| 2026-11-24-night-baseline-matrix | chatgpt | blocked | 已派出；ChatGPT 環境無法取得 repo，未量測（PR #118，只有執行器與報告）。剩餘工作改由 `night-matrix-<公司>` 8 片完成。交接單：`handoffs/2026-11-24-night-baseline-matrix.md` |
| 2026-11-24-night-rd-penalty-sweep | chatgpt | review | 已派出；部分完成 8,960／16,800 局（PR #119）：台積電 100 seed 完整、擺爛機器人完整，其餘 7 家稱職機器人只有 seed 1–20。Claude 已獨立重算台積電 0.25、0.30 兩組，與報告一致。剩餘 7,840 局由 `night-rdsweep-<公司>` 補。交接單：`handoffs/2026-11-24-night-rd-penalty-sweep.md` |
| 2026-11-24-night-event-ablation | chatgpt | blocked | 已派出；ChatGPT 環境無法取得 repo，未執行（PR #117，只有報表產生器）。改由 `night-ablation-<公司>` 3 片完成。交接單：`handoffs/2026-11-24-night-event-ablation.md` |
| 2026-11-24-pr111-independent-review | chatgpt | done | 已交回：`inbox/2026-11-24-pr111-independent-review/report.md`（CHANGES_REQUIRED，F1～F5）。Claude 已處理：F1、F2 在 #111（33c70fb），F3、F5 與擁有者 2026-11-25 裁示的 F4（對手節點至少隔 2 季）在 #120。交接單：`handoffs/2026-11-24-pr111-independent-review.md` |
| 2026-11-24-docs-factcheck | chatgpt | review | 已交回：`inbox/2026-11-24-docs-factcheck/`（report.md、followup.md、handoff-lead.md、重現腳本與模擬證據），待 Claude 審查。交接單：`handoffs/2026-11-24-docs-factcheck.md` |
| 2026-11-24-night-matrix-tsmc | chatgpt | todo | 基準矩陣第 1／8 片：台積電，4 偏移 × 2 機器人 × 200 seed（1,600 局）；只量不調。工具 `tools/night_matrix.py`，分支 `ai/codex-night-batch`。交接單：`handoffs/2026-11-24-night-matrix-tsmc.md` |
| 2026-11-24-night-matrix-umc | chatgpt | todo | 基準矩陣第 2／8 片：聯電，4 偏移 × 2 機器人 × 200 seed（1,600 局）；只量不調。工具 `tools/night_matrix.py`，分支 `ai/codex-night-batch`。交接單：`handoffs/2026-11-24-night-matrix-umc.md` |
| 2026-11-24-night-matrix-chartered | chatgpt | todo | 基準矩陣第 3／8 片：特許，4 偏移 × 2 機器人 × 200 seed（1,600 局）；只量不調。工具 `tools/night_matrix.py`，分支 `ai/codex-night-batch`。交接單：`handoffs/2026-11-24-night-matrix-chartered.md` |
| 2026-11-24-night-matrix-samsung | chatgpt | todo | 基準矩陣第 4／8 片：三星，4 偏移 × 2 機器人 × 200 seed（1,600 局）；只量不調。工具 `tools/night_matrix.py`，分支 `ai/codex-night-batch`。交接單：`handoffs/2026-11-24-night-matrix-samsung.md` |
| 2026-11-24-night-matrix-globalfoundries | chatgpt | todo | 基準矩陣第 5／8 片：格芯，4 偏移 × 2 機器人 × 200 seed（1,600 局）；只量不調。工具 `tools/night_matrix.py`，分支 `ai/codex-night-batch`。交接單：`handoffs/2026-11-24-night-matrix-globalfoundries.md` |
| 2026-11-24-night-matrix-smic | chatgpt | todo | 基準矩陣第 6／8 片：中芯，4 偏移 × 2 機器人 × 200 seed（1,600 局）；只量不調。工具 `tools/night_matrix.py`，分支 `ai/codex-night-batch`。交接單：`handoffs/2026-11-24-night-matrix-smic.md` |
| 2026-11-24-night-matrix-intel_foundry | chatgpt | todo | 基準矩陣第 7／8 片：英特爾代工，4 偏移 × 2 機器人 × 200 seed（1,600 局）；只量不調。工具 `tools/night_matrix.py`，分支 `ai/codex-night-batch`。交接單：`handoffs/2026-11-24-night-matrix-intel_foundry.md` |
| 2026-11-24-night-matrix-startup | chatgpt | todo | 基準矩陣第 8／8 片：新創，4 偏移 × 2 機器人 × 200 seed（1,600 局）；只量不調。工具 `tools/night_matrix.py`，分支 `ai/codex-night-batch`。交接單：`handoffs/2026-11-24-night-matrix-startup.md` |
| 2026-11-24-night-rdsweep-tsmc | chatgpt | dropped | 已不需要：台積電稱職機器人 100 seed 與擺爛機器人已由原任務量完（PR #119）。工具 `tools/night_matrix.py`。交接單：`handoffs/2026-11-24-night-rdsweep-tsmc.md` |
| 2026-11-24-night-rdsweep-umc | chatgpt | todo | 研發懲罰掃描第 2／8 片：聯電，7 個值 × none／mid（2,100 局）；只量不調。工具 `tools/night_matrix.py`。交接單：`handoffs/2026-11-24-night-rdsweep-umc.md` |
| 2026-11-24-night-rdsweep-chartered | chatgpt | todo | 研發懲罰掃描第 3／8 片：特許，7 個值 × none／mid（2,100 局）；只量不調。工具 `tools/night_matrix.py`。交接單：`handoffs/2026-11-24-night-rdsweep-chartered.md` |
| 2026-11-24-night-rdsweep-samsung | chatgpt | todo | 研發懲罰掃描第 4／8 片：三星，7 個值 × none／mid（2,100 局）；只量不調。工具 `tools/night_matrix.py`。交接單：`handoffs/2026-11-24-night-rdsweep-samsung.md` |
| 2026-11-24-night-rdsweep-globalfoundries | chatgpt | todo | 研發懲罰掃描第 5／8 片：格芯，7 個值 × none／mid（2,100 局）；只量不調。工具 `tools/night_matrix.py`。交接單：`handoffs/2026-11-24-night-rdsweep-globalfoundries.md` |
| 2026-11-24-night-rdsweep-smic | chatgpt | todo | 研發懲罰掃描第 6／8 片：中芯，7 個值 × none／mid（2,100 局）；只量不調。工具 `tools/night_matrix.py`。交接單：`handoffs/2026-11-24-night-rdsweep-smic.md` |
| 2026-11-24-night-rdsweep-intel_foundry | chatgpt | todo | 研發懲罰掃描第 7／8 片：英特爾代工，7 個值 × none／mid（2,100 局）；只量不調。工具 `tools/night_matrix.py`。交接單：`handoffs/2026-11-24-night-rdsweep-intel_foundry.md` |
| 2026-11-24-night-rdsweep-startup | chatgpt | todo | 研發懲罰掃描第 8／8 片：新創，7 個值 × none／mid（2,100 局）；只量不調。工具 `tools/night_matrix.py`。交接單：`handoffs/2026-11-24-night-rdsweep-startup.md` |
| 2026-11-24-night-ablation-tsmc | chatgpt | todo | 事件隔離第 1／3 片：台積電，偏移「中」65 個事件逐一隔離（6,700 局）；只量不調。工具 `tools/night_event_ablation.py`。交接單：`handoffs/2026-11-24-night-ablation-tsmc.md` |
| 2026-11-24-night-ablation-umc | chatgpt | todo | 事件隔離第 2／3 片：聯電，偏移「中」65 個事件逐一隔離（6,700 局）；只量不調。工具 `tools/night_event_ablation.py`。交接單：`handoffs/2026-11-24-night-ablation-umc.md` |
| 2026-11-24-night-ablation-startup | chatgpt | todo | 事件隔離第 3／3 片：新創，偏移「中」65 個事件逐一隔離（6,700 局）；只量不調。工具 `tools/night_event_ablation.py`。交接單：`handoffs/2026-11-24-night-ablation-startup.md` |
| 2026-11-24-pr111-review-a | chatgpt | todo | PR #111 獨立審查（a）：測試、lint、T20 配對、確定性；唯讀。交接單：`handoffs/2026-11-24-pr111-review-a.md` |
| 2026-11-24-pr111-review-b | chatgpt | todo | PR #111 獨立審查（b）：夾限邊界、對手進出場、事件綁定；唯讀。交接單：`handoffs/2026-11-24-pr111-review-b.md` |
| 2026-11-24-pr111-review-c | chatgpt | todo | PR #111 獨立審查（c）：存檔往返與損壞輸入、測試品質、自選一項；唯讀。交接單：`handoffs/2026-11-24-pr111-review-c.md` |
| 2026-11-24-factcheck-pr012 | chatgpt | todo | 唯讀查核 PR-012-fab-trading.md（#113）的【觀察】與數字是否與 main 相符。交接單：`handoffs/2026-11-24-factcheck-pr012.md` |
| 2026-11-24-factcheck-pr018 | chatgpt | todo | 唯讀查核 PR-018-comeback-run.md（#114）的【觀察】與數字是否與 main 相符。交接單：`handoffs/2026-11-24-factcheck-pr018.md` |
| 2026-11-25-docs-factcheck-review | chatgpt-go | todo | 複核 `2026-11-24-docs-factcheck` 報告的 ❌／❓ 結論並抽查 ✅；唯讀、只做靜態比對，需模擬的條目轉交。擁有者 2026-11-25 指派。交接單：`handoffs/2026-11-25-docs-factcheck-review.md` |
| 2026-11-25-r030-balance-retest | chatgpt-a | blocked | R-030 所有偏移軸合併進 main 後的完整平衡重測（主矩陣 12,800 局＋研發掃描 11,200 局）；只量不調，須能實際執行 checkout。等所有軸合併，Claude 填入 SHA 後改 todo。擁有者 2026-11-25 指派。交接單：`handoffs/2026-11-25-r030-balance-retest.md` |
| 2026-11-25-ui-v3-gate-a-revision | chatgpt-a | review | Round 4 本地候選玩家美術驗收 PASS（2026-11-26：「審核過關 T的模式比較好」），正式方向 T（純科技＋BeOS），取代 R2 H 偏好。R4 ZIP 已驗收，6/6 本地 Chromium 回歸通過；遠端 PR #84 仍是 R2 HEAD `1945b393`／Draft。待 Lead 整合 R4 三檔、回讀與 Claude 獨立技術複審；file://、真機、盲看、髮型分件仍有未驗證／未完成事項。不得自動合併或進 Gate B。最新：[owner-acceptance-r4.md](inbox/2026-11-25-ui-v3-gate-a-revision/owner-acceptance-r4.md)；[R4 交付與 QA](inbox/2026-11-25-ui-v3-gate-a-revision/round4-reference-candidate.md)。 |
| 2026-11-26-simultaneous-card-battle | Claude / Lead | review | R6 星級/免費收藏本地可玩原型已交付：103/103 Node、6/6 Chromium、60萬抽、1.5萬場卡牌戰。75/20/5%＋10/25保底實測UR6.9235%。AI難度曲線不單調、成熟期低星弱勢，平衡未通過。核心/測試/數據六檔與本地實測 blob 一致，HTML/截圖仍在 ZIP。見 [R6 實作交接](inbox/2026-11-26-simultaneous-card-battle/round6-implementation-report.md)；[機率研究](inbox/2026-11-26-simultaneous-card-battle/round6-gacha-rate-research.md)。保留 T 美術、不啟動付費；待 Lead 平衡、引擎、存檔與獨立 QA。R6-M 手機單畫面原型已交付，14/14 手機＋2/2 桌面回歸，930 次版面檢查；玩家回報「手機版過關」＝版面 PASS，保留單畫面；T BeOS 卡框獲肯定，R6-MC 42 張用途短標籤＋相剋提示候選已交付，14/14手機、2/2桌面回歸，擁有者回覆「ok」，記為 R6-MC 方向確認及後續介面基準；非逐卡盲看／技術驗收。[最新確認](inbox/2026-11-26-simultaneous-card-battle/round6-card-readability-owner-confirmation.md)。[手機核定與卡牌辨識](inbox/2026-11-26-simultaneous-card-battle/round6-mobile-approval-card-readability.md)；[原手機交接](inbox/2026-11-26-simultaneous-card-battle/round6-mobile-single-screen.md)。 R6-B 平衡候選、對照測試與原始數據已補提交，整體改善但個別難度反轉與全UR優勢仍待修。[R6-B](inbox/2026-11-26-simultaneous-card-battle/r6/balance/README.md)。 |
