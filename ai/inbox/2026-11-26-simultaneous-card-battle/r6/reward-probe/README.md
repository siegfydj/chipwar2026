# R6-R 經營獎勵 shadow telemetry (2026-11-27)

狀態：新研究候選，非正式發券或平衡驗收。既有 R6-C 仍是候選，T BeOS、R6-MC、抽卡率、正式引擎與 main 不變。只新增 ai/inbox 下的程式、測試、資料及交接更新。沒有新增 workflow。

## 已取得的真實資料與推算

成功下載既有 T20 workflow run 45841894905 的 artifact 15129412528 (t20-paired-run-evidence)，ZIP SHA256 7766a14c73ab9097a344b32187e722c05a489c35013aa9dde93fbff16d6fdc66 與 GitHub artifact digest 一致；200 對 seed 1..50 的 baseline.json/current.json 完全相同。基準 0244cc57df43d7c311fda0242f8292a163f0d491；competent/normal、FX forced off、offset none。核對該基準及 main d102845ff3f6010f2a868d29dc1e20c4864f18e6 的實際 tech_nodes、tech_tree、companies、engine 和 t20_compare Git blobs；node chain 19 個，每後續節點均遞迴依賴所有前節點，開局 researched 由 starting_techs + first_fab_node + starting_fabs 的 closure 生成。因此以 final_node rank 減去開局最高 node rank 得到新節點數（包括授權取得，沒有逐次 timestamps；不將 starting nodes 計入）。historical_nodes.py 以原 ZIP 重新生成 historical_nodes.json，保留 200 筆逐 seed 推算及來源 SHA。非新引擎運行、非新獎勵實際券量。

| company | runs | term | mean new nodes | median | range | node tickets/active year | average P(any UR) |
|---|---:|---:|---:|---:|---:|---:|---:|
| tsmc | 50 | 46 | 17.30 | 18 | 7–18 | 0.404 | 58.50% |
| umc | 50 | 32 | 12.66 | 11 | 10–16 | 0.316 | 47.38% |
| samsung | 50 | 46 | 7.22 | 8 | 3–8 | 0.284 | 30.76% |
| globalfoundries | 50 | 42 | 2.88 | 3 | 1–7 | 0.147 | 13.65% |

假設每新節點 1 券、全部立即抽、初始保底0、所有稀有度合格，因 N<25 則 P(至少一張 UR)=1-0.95^N；先逐場算再平均。不等於實際抽卡紀錄。Intel Foundry 2021 年開局已有 5nm，理論上最多再解鎖 3nm、2nm 兩個製程節點；不能套 TSMC 1987 年的 44 年節奏。四家以外未有本 artifact 的實測分布。不能從 final_node 或 first_profit 推測履約或建廠券。

## 候選獎勵規則與實際觸發點

兩套候選共用一份去重 ledger，每項 1 券；不是定案，不改 75/20/5 或 SR10/UR25。Core 計 node、quality、packaging、fab_node、delivery_client、decision；Plus 加 enabler、annual_delivery。技術同一 ID 一次，授權與研發不重複。建廠首次真正投產的每個 node 一次（新建同開局 node 的首座可領，起始工廠不領）；不以動工或名稱判定。履約需原合約至少4季、正數量、正常到期且全期 shortfalls=0，每個客戶一次；初始4季合約若實際完整交付可領。Plus 全年 Q1–Q4 每季都有正量合約、所有當季履約無短交且未提前取消，全年一次；不發空轉或短交券。這是新年度可驗證績效，不是可重複刷同一事件。

策略事件白名單7個：intel_audit、tech_transfer、28nm_battle、info_packaging、euv_mass_production、chips_act_subsidies、ai_cowos_boom。限定 once、真實成功 resolve 選擇後領一次，選哪個合法選項都可，避免用卡券誘導高額支出。不把歷史決策當技術或產能達成。排除重複、無選擇與未完成事件。源碼已查核 engine._begin_quarter 提前記 fired_events；resolve_event 才完成選擇。step_quarter 更新實際 Fab、Contract 物件，違約取消可能從列表消失，必須驗證正常到期，不能只用清單差。首勝對手獎勵未計：現有 finish_meeting 的 share 不是新版三局淨勝結果。待正式同步卡牌引擎才接入，不能拿舊訂單勝率代替。原型 dual_site 不等於真實地理備援、chiplet/pure_play 需另訂確切能力門檻；本 probe 不映射這些 gate，不修改收藏。

## 實作及重現

- reward_probe.py：僅在新遊戲包裝 _check_unlock、license_tech、accept_offer、resolve_event、step_quarter。只觀察成功動作與實際狀態，獎勵記錄不寫進 save、不動財務、不抽 RNG；一個新遊戲一份帳本。每次 engine 對照各跑有/無 observer，以整份正式 save SHA256 和每季 report+主 RNG trace SHA256 驗證相同。用源碼 blob hashes、seed、公司、difficulty、policy、實際遊戲季數、來源分項、逐筆證據、5/10/25券到達日期記錄結果；不推測 UR 實際抽中日期。僅新遊戲 shadow，不是正式跨存檔 ledger 或防回滾。未改正式 API。 
- test_r6_reward_probe.py：本地以合成最小 engine fixture 實跑 8/8 PASS，1 個需完整 repo 的 actual-engine smoke 未在本地執行。包含去重、開局不補發、授權/研發、投產、到期/短交/提前取消、全年完整、事件完成與拒絕重複 attach 等反例。Python 3.13.5、pytest 9.0.2。程式與資料 Git blob 與本地一致。
- 既有 .github/workflows/pages.yml 使用 python -m pytest -q；inbox 新增 test_actual_engine_reward_observation_smoke，預期自動收集並跑8家公司 x seed1 x competent/normal paired（16場），實際 CI 尚待查證。若成功，寫 t20_artifacts/r6_reward_probe.json，由既有 artifact step 保存，不新增 workflow，不更改 pytest 或部署。CI 的 T20 及 FX 長測試仍按既有流程。
- 完整 checkout 重現：`python -m pytest -q ai/inbox/2026-11-26-simultaneous-card-battle/r6/reward-probe/test_r6_reward_probe.py`；量測矩陣：`python ai/inbox/2026-11-26-simultaneous-card-battle/r6/reward-probe/reward_probe.py --runs 10 --seed 1 --policies competent spam --difficulties easy normal hard --out t20_artifacts/r6_reward_matrix.json`（480對/960場；按容量分批，尚未執行，不宣稱結果）。歷史推算：從 run 45841894905 下載 artifact，`python ai/inbox/2026-11-26-simultaneous-card-battle/r6/reward-probe/historical_nodes.py <artifact.zip> --out historical_nodes.json`。本地環境 DNS 無法 git clone 私有 GitHub repo；因此未執行真引擎，已用既有 CI 收集 route 避免要求擁有者手動操作。

## Gate

待 CI smoke 實際完成及擴展矩陣。比較各公司、難度、經營政策的 5/10/25 券達成率與累積年數（包括失敗場，不只倖存者）；若存在晚開局或成熟製程長期缺券，先調整可達成獎勵頻率而非提高 UR。量測與正式平衡仍分開，未接 R6-C UI 或正式存檔，無人機驗收或正式合併。不推 main、不改 #84。 
