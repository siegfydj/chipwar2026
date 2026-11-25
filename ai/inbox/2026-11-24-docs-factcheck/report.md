# 2026-11-24 docs factcheck — independent review

=== 回報 ===
任務: 2026-11-24-docs-factcheck
代理: chatgpt
回合: 1
狀態: 部分完成
完成項目: PR #113/#114 靜態事實查核、引用及文件一致性、既有 T20 資料重新統計。
未完成或不確定: 未重新執行 100-seed 模擬；缺原始 /tmp 腳本及完整逐局結果。外部新聞證據未在本次回寫時重新取得。
需要審查的地方: 下列 ❌、❓ 與觀察/推論混用。
附檔: 本報告
=== 回報結束 ===

## 基準與範圍

- main: 764f74565a28228a9e8683dd5474d0abe350dd43
- 原始交接: 4061c34d8971b44f4ae8364d308aca2e52eb2797，ai/handoffs/2026-11-24-docs-factcheck.md
- PR #113: b5e97315d8619ac22915f1d8f63eba6d13a2ae7b
- PR #114: 6f3d31e26843d72df639006fe1f67eb3f49da9dd
- 查核期間交接分支改為 006ccf35f2ffd1e52f80b4d3199898a90f7d5fea，原交接拆成兩份；本報告保留原任務的合併範圍，依擁有者後續要求回寫。
- 只查事實，不評價玩法。未修改原設計、程式或資料。證據路徑均相對 main 根目錄，另註者除外。

## PR #113 — PR-012 買賣晶圓廠

目標：docs/design/decisions/PR-012-fab-trading.md

| 編號 | 文件主張 | 結論 | 證據 |
|---|---|---|---|
| F01 | L19 Fab 七欄位；只有建廠，無出售、關閉、閒置、報廢、買入 | ✅ | chipwar/models.py:38–55；chipwar/engine.py:325–344；docs/design/decisions/PR-008-finance-rulings.md:7 |
| F02 | L20 建廠成本 100–10000 億、4–8 季 | ✅ | chipwar/data/tech_nodes.json:2–20；為基礎價格，實價另受公司倍率及 FX 影響，engine.py:346–348 |
| F03 | L20 量產後 20 季直線折舊 | ✅ | chipwar/data/config.json:40；chipwar/engine.py:494–499 |
| F04 | L20 每季營運費＝節點成本 ×0.032；28nm 57.6 億 | ❌ | chipwar/engine.py:491–492 另乘 tr.mult(self,"opex_mult")；57.6 為未加成基礎值 |
| F05 | L21 len(fabs)+1 命名、質押與廠長鍵 | ✅ | chipwar/engine.py:337；chipwar/models.py:75；chipwar/executives.py:436–440 |
| F06 | L21 賣 Fab 2 再建會撞名 | ✅ | 現行命名式可推導，但是假設新增賣廠後的風險，非已發生觀察 |
| F07 | L22 不存在廠房會解除廠長 | ✅ | chipwar/executives.py:194–208；正常刪廠路徑未驗證 |
| F08 | L25 資產處分預設關閉、第二階段評估、未實作 | ✅ | docs/design/decisions/PR-008-finance-rulings.md:30–44；docs/design/FINANCE_NEGOTIATION.md:110–114,136,150 |
| F09 | L26 結局警告建議出售資產但無動作 | ✅ | chipwar/engine.py:654–667 |
| F10 | L29 對手無廠房；供過於求使用玩家產能 | ✅ | chipwar/competitors.py:28–43；chipwar/market.py:49–61；需求仍受對手競爭份額影響 |
| F11 | L30 技術授權預設關閉、高價、每季一次 | ✅ | chipwar/data/config.json:132–150；chipwar/tech_licensing.py:11–15,26–27,97–99 |
| F12 | L31 六個景氣事件日期及 Chartered 2009 exit、GF 2009 enter | ✅ | chipwar/data/events.json:357,997,1419,1785,2638,3027 各 trigger；chipwar/data/competitors.json:6,8。active() 包含 exit_year，故 Chartered 2009 仍 active |
| F13 | L31 現成的廠房換手時點 | ❓ | 景氣事件存在，換手機制不存在；應為推論 |
| F14 | L33–37 100 seeds：none 91/8/0/1，mid 56/40/4/0（存活/流動性破產/淨值破產/下市） | ❓ | 缺完整原始逐局輸出；docs/design/HISTORY_MODE_FX.md:191 只佐證 none 4+5 次失敗、mid 前50次中21失敗 |
| F15 | L38 流動性破產 8/9、40/44 | ❓ | 同 F14，未獨立重跑 |
| F16 | L39 存活平均 28.5–29 廠、舊廠24.7–25.5；失敗平均18–20廠、舊廠17–19 | ❓ | night_matrix.py 不輸出逐局廠數；原腳本未入庫 |
| F17 | L40 mid 44% 高於 5–15% 關卡 | ❓ | 關卡見 docs/design/PLAYTEST_2026-11-11.md:21；44% 未重跑。R-030 的門檻與偏移口徑見 REQUIREMENTS.md:584 |
| F18 | 現行 save.VERSION=9 | ✅ | chipwar/save.py:19 |
| F19 | #build 面板 | ✅ | web/index.html:909 |
| F20 | coin/bad/alert/accept/unlock 音效 | ✅ | web/index.html:1117–1134 |
| F21 | 既有 T20 200 局比較基準 | ✅ | t20_artifacts/comparison.json，difference_count=0；非新增功能已驗收 |

### 需要作者修正

- F04：營運費應包含公司倍率；57.6 億是基礎值。
- F06/F13：分離觀察與未來風險推論。
- F12：exit_year 2009 為含該年的上界，避免誤讀為 2009 年初即退出。
- F14–F17：保存可重現指令、逐局資料與分類、廠數統計口徑。
- L46/L64 減手續費金額，L100 乘 (1−手續費比例)，統一單位與公式。
- L75「賣廠會直接救這類失敗」尚未驗證，不宜視為必然結果。

## PR #114 — PR-018 失敗回歸

目標：docs/design/decisions/PR-018-comeback-run.md

| 編號 | 文件主張 | 結論 | 證據 |
|---|---|---|---|
| C01 | L6 2026-11-23 NVIDIA 領導層回任公告 | ❓ | 前次聊天回報為屬實，但本次回寫未取得可持久引用的原始官方公告/SEC 8-K URL，不能視為已獨立驗證；不影響 repo 內事實查核 |
| C02 | L7 exec_051 原型對應 NVIDIA 創辦人 | ✅ | docs/design/SPECIAL_EVENTS.md:22–27（專案設定） |
| C03 | L7 2026 tribute、法務前不實作 | ✅ | docs/design/SPECIAL_EVENTS.md:22–36；docs/design/decisions/PR-014-order-battle-and-special-events.md:77–79。僅設計提案，events.json 尚無該事件 |
| C04 | L23 三類失敗結局 | ✅ | chipwar/engine.py:570–630；docs/design/PLAYTEST_2026-11-11.md:10–15 |
| C05 | L23 淨值負4季或資金缺口拒貸2季 | ✅ | chipwar/data/config.json:47,112–120；chipwar/engine.py:599–628,688–705 |
| C06 | L23 end_states.enabled=true、結局只有重新開始按鈕 | ✅ | chipwar/data/config.json:112–113；web/index.html:2333–2339 |
| C07 | L24 併購市值5%、持股30%、4季，結果有對手資訊 | ✅ | chipwar/engine.py:599–629；chipwar/data/config.json:118–122；另須已上市且有可估值對手 |
| C08 | L25 按市場營收/strength估值、倍數2 | ✅ | chipwar/finance.py:184–214；分母含玩家權重，另有FX及單位換算 |
| C09 | L26 none 9失敗、中位2014、最早2002、Q3 2019、最晚2026；mid 44失敗、中位2013、最早2002、Q3 2014、最晚2030 | ❓ | 無完整逐局數據，未獨立重跑；2030 結束見 config.json:4 |
| C10 | L29 executives.enabled=false、R-021 review、全部使用高管 | ✅ | chipwar/data/config.json:254–257；REQUIREMENTS.md:388–406；「不是長期阻礙」為推論 |
| C11 | L29 staff/rivals、忠誠低於70可能挖角 | ✅ | chipwar/executives.py:8–16,393–416；chipwar/data/config.json:293；機率事件 |
| C12 | L30 77高管、3名 no_poach、四高管職位及廠長 | ✅ | chipwar/executives.py:26–29；chipwar/data/executives.json:1232,1310,1505；JSON 解析共77筆，只有055/057/062標記 |
| C13 | L31 special_characters=true；049/051年份2022–2030、1993–2030，均無no_poach | ✅ | chipwar/data/config.json:256–257；chipwar/data/executives.json:1055–1125 |
| C14 | L31 049及051均不是創辦人 | ❌ | 專案明文記載051原型為創辦人，SPECIAL_EVENTS.md:27；遊戲無 no_poach 不等同原型不是創辦人 |
| C15 | L31 §4.3/5.4規定致敬角色要虛構化 | ❌ | docs/design/SPECIAL_EVENTS.md:126 為「可再虛構化修飾」；新聞隔離限制確實存在，169–175 |
| C16 | L32 無玩家本人角色；PR115研究筆記 | ✅ | chipwar/models.py、chipwar/executives.py；PR #115 docs/research-character-creation 分支 docs/design/RESEARCH_CHARACTER_CREATION.md:18–23（非 main） |
| C17 | L33 所有高管影響最多約±6% | ❌ | chipwar/data/config.json:265–273,331–338；chipwar/executives.py:240–272,292–308；基本乘數0.94–1.06，yield_cap_bonus是加法、領域主管0.8–1.4 |
| C18 | L33/L75 R-032 擁有者方向 | ❓ | main REQUIREMENTS.md 查無 R-032；PR115研究筆記引用不等於正式登記 |
| C19 | L36 對手無現金、廠、合約、持股 | ✅ | chipwar/competitors.py:28–43 |
| C20 | L37 8家公司、現金110–1500億、1–2廠、28nm 1800億 | ✅ | chipwar/data/companies.json JSON 解析；chipwar/data/tech_nodes.json:14 |
| C21 | L37 原開局狀態搬到中途會直接不可玩 | ❓ | 未有中途開局模擬；屬平衡推論 |
| C22 | L38 WorldSpec 整份存檔恢復 | ✅ | chipwar/scenario.py:39–51；chipwar/save.py:67,91–94 |
| C23 | L38 事件、節點、對手時程可原樣跨公司延續 | ❌ | chipwar/scenario.py:8–12；REQUIREMENTS.md:574–593；對手時程軸未實作，跨公司延續尚未驗證 |
| C24 | L39 排行榜/成就未實作 | ✅ | docs/design/HISTORY_MODE_FX.md:196–200 僅規劃；未發現對應程式 |
| C25 | save.VERSION=9、axis_rng獨立 | ✅ | chipwar/save.py:19；chipwar/scenario.py:95–98 |
| C26 | 既有 bad/unlock/accept 音效 | ✅ | web/index.html:1117–1134；回歸接線未做 |

### 需要作者修正

- C01：補可追溯的官方公告與 SEC 申報原始連結、日期。僅查證新聞來源，不延伸私人指控。
- C03：明寫 tribute 是規格提案而非現行遊戲事件；PR-014 決議仍屬提案，不宜稱已核定法務結論。
- C07/C08：補已上市條件與估值分母含玩家權重。
- C14：分開角色資料旗標與人物原型身分。
- C15：還原「可再虛構化」原文，保留新聞隔離。
- C17：限定0.94–1.06適用的乘數，另列良率加法及領域主管界線。
- C18：補 R-032 正式來源，或標尚未登記。
- C23：分開目前事件/節點軸及未完成對手軸；跨公司回歸不是現成能力。
- Visual Lead 的 special_characters=false 「隱藏真名」錯誤：chipwar/executives.py:41–49,109–123 實際排除特殊角色與清理狀態，不是改名。
- C09/C21：缺模擬證據，保留未驗證或改為推論。

## 既有 T20 資料重新統計（非新模擬）

讀 main t20_artifacts/current.json 及 comparison.json，TSMC seed 1–50：正常結束46、破產4、下市0、併購0；失敗年份 2009/2014/2016/2023，中位2015。計算方式：依 outcome != term 篩選，取 year 的前四碼排序，偶數樣本取中間兩數平均；依 outcome 計數。HISTORY_MODE_FX.md:191 記錄 none 1–50 為4、51–100為5，與總計9沒有表面矛盾。不能證明100局分類、四分位數、mid數字或廠數。

建議重現命令（未執行）：

~~~bash
python tools/night_matrix.py run --out /tmp/docs-factcheck.csv --companies tsmc --offsets none,mid --policies competent --seeds 1-100 --workers 0
python tools/night_matrix.py summarize /tmp/docs-factcheck.csv
~~~

工具沒有逐局廠數欄位，F16 需另外取得原腳本或以暫存腳本收集。原始文件未交代四分位數算法，重跑時需固定口徑。不得以既存統計冒充新的模擬。

## 結論

CHANGES_REQUIRED（文件事實與證據範圍）。多數基礎程式/資料主張屬實，以上錯誤、推論與未驗證項目應修正或補證據。未執行新測試，未對玩法作批准。此次回寫依擁有者後續授權，只新增本報告，不修改既有檔案或合併 main。
