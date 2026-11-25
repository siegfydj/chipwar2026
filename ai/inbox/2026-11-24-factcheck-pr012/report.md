# 2026-11-24-factcheck-pr012

=== 回報 ===
任務: 2026-11-24-factcheck-pr012
代理: chatgpt
回合: 1
狀態: 部分完成
完成項目: PR #113 F01–F21 靜態事實查核；既有 T20 重統計
未完成或不確定: 缺 100 seed 新模擬及廠數原始資料
需要審查的地方: F04、F06/F13、F14–F17 等
來源數: 0（無新增外部來源；沿用合併版證據）
附檔: report.md
=== 回報結束 ===

本檔係依最新交接單拆分合併版 [report.md](../2026-11-24-docs-factcheck/report.md)（提交 df041b6151aea5b027d1d545d18e4e762609d412），非新的獨立複審。未重新驗證 PR 最新 HEAD；使用下列原查核基準。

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

## 既有 T20 資料重新統計（非新模擬）

讀 main t20_artifacts/current.json 及 comparison.json，TSMC seed 1–50：正常結束46、破產4、下市0、併購0；失敗年份 2009/2014/2016/2023，中位2015。計算方式：依 outcome != term 篩選，取 year 的前四碼排序，偶數樣本取中間兩數平均；依 outcome 計數。HISTORY_MODE_FX.md:191 記錄 none 1–50 為4、51–100為5，與總計9沒有表面矛盾。不能證明100局分類、四分位數、mid數字或廠數。

建議重現命令（未執行）：

~~~bash
python tools/night_matrix.py run --out /tmp/docs-factcheck.csv --companies tsmc --offsets none,mid --policies competent --seeds 1-100 --workers 0
python tools/night_matrix.py summarize /tmp/docs-factcheck.csv
~~~

工具沒有逐局廠數欄位，F16 需另外取得原腳本或以暫存腳本收集。原始文件未交代四分位數算法，重跑時需固定口徑。不得以既存統計冒充新的模擬。

