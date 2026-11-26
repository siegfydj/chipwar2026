# Round 6 補充：抽卡業界機率研究及 MVP 初值（2026-11-26）

## 擁有者裁示與範圍

擁有者：「同意 抽卡機率請研究業界標準」。同意上一輪星級、免費收藏與經營獎勵設計方向；抽卡數值需研究，不將所有提案數值解讀為已通過平衡。原提案：[round6-card-collection-design-proposal.md](round6-card-collection-design-proposal.md)。
本案僅研究免費 PvE 經營獎勵；R-032 付費轉蛋研究仍延期，不引入現金、購買抽卡券、付費機率或商業化。沒有修改正式引擎、素材、存檔、config、正式 UI 或 main，也沒有 merge。保留 R4 T 版美術與 R5 同時揭牌設計方向。

## 1. 代表性遊戲公開資料（查閱 2026-11-26）

沒有統一的產業機率標準。以下比較具名、特定卡池的最高稀有度基礎總機率；不是單張指定卡機率，也不是所有卡池或最新活動的通用機率。商業手遊的資源頻率、收藏規模、保底和 CHIPWAR 不等價。

| 遊戲/卡池 | 基礎機率 | 保底/交換 | 證據 |
| --- | --- | --- | --- |
| Fire Emblem Heroes 官方一般召喚教學 | 5★ Focus 3%、普通 5★ 3%（兩類合計 6%，不是所有特殊分類的完整現行機率表） | 每連續 5 次低星未中 5★ 提升；部分 New Heroes 活動 40 抽可選一名焦點 5★ | [FEH official summoning guide](https://new-guide.fire-emblem-heroes.com/en-US/feh-2020.html)、[40 summons](https://new-guide.fire-emblem-heroes.com/en-US/feh-3020.html) |
| 明日方舟，官方 Special Headhunting / Kernel 公告 | Special 公告列 6★ 2%、5★ 8%、4★ 50%、3★ 40% | 連續 50 次未中 6★，第 51 抽起每次提高 2 個百分點；不同卡池保底延續政策不同 | [Special rates](https://www.arknights.global/news/393)、[Kernel pity](https://www.arknights.global/news/346) |
| 原神，常駐祈願 | 5★ 0.6%、4★ 5.1%（含角色與武器） | 90 抽五星，10 抽至少四星；含保底 5★ 1.6%、4★ 13% | [官方祈願詳情](https://webstatic-sea.hoyoverse.com/genshin/event/e20190909gacha/index.html?gacha_id=fecafa7b6560db5f3182222395d88aaa6aaac1bc&lang=en&region=os_asia) |
| 崩壞：星穹鐵道，角色活動躍遷 | 5★ 0.6%，含保底 1.6% | 90 抽五星、10 抽至少四星；不同躍遷類型保底分開 | [HoYoverse official support](https://support.hoyoverse.com/hc/en-us/articles/50913710696217-How-does-the-pity-system-work-for-different-banners-and-reruns) |
| 闇影詩章，官方所列一般卡包 | 前七張單卡：傳說 1.5%、黃金 6%、白銀 25%、青銅 67.5% | 八張一包，末張至少白銀，傳說率仍 1.5% | [Cygames 官方機率表](https://shadowverse.com/cht/drawrates/?pack_category=0&pack_id=15032) |
| Pokémon TCG Pocket | 以卡包及卡位公布機率，不簡化成單一卡片頂級率；Genetic Apex 稀有整包 0.05% 是第三方轉錄數字，不等於 UR 單卡率 | 官方確認任務可獲開包資源、主題池、開包點數可指定交換該擴充卡 | [Pokémon official strategy](https://www.pokemon.com/uk/strategy/a-guide-to-collecting-cards-and-using-wonder-picks-in-pokemon-trading-card-game-pocket)、[official pack points FAQ](https://app-ptcgp.pokemon-support.com/hc/en-us/articles/39080370063001-Can-pack-points-be-used-on-all-booster-packs)、[secondary Genetic Apex rates](https://bulbapedia.bulbagarden.net/wiki/Genetic_Apex_%28TCG_Pocket%29) |

最接近的設計參考是 FEH 的 3/4/5 星與相剋、Pokémon 的收藏/主題池/自選、Shadowverse 的卡牌品質保障。不要採商業手遊的 0.6% / 90 抽方案或刻意製造長時間等待。此研究不是全市場統計、現行所有卡池查核或商業化法規研究。

## 2. CHIPWAR 機率模型（建議初值，待平衡）

普通抽卡 R 75%、SR 20%、UR 5%。SR+ 10 抽、UR 25 抽硬保底；不是每 10 或 25 抽額外再送一張。UR 保底優先；平時 UR 仍保持 5%，SR+ 保底只把原本的 R 結果提升成 SR。獲 SR 或 UR 重置 SR+ 未中計數，獲 UR 同時重置兩計數。SR 保底當抽為 95% SR、5% UR；UR 保底當抽 100% UR。保底不因遊戲年份或主題變動失效，建議只在同一個完整合格免費卡池系列共享計數；不符合候選條件的池不啟用該抽卡契約、不消耗券或保底。里程碑直接指定卡/點數兌換不改抽卡保底。非付費機制。

以下用精確機率遞推，非遊戲平衡模擬。假設每次抽卡獨立、所有稀有度都有可用卡、同一長期卡池計數連續、每次抽獎一張卡；不計直接獎勵或點數兌換。

| 候選 R/SR/UR | UR 硬保底 | 首次 UR 平均抽數 | 中位抽數 | 10 抽至少 1 UR | 20 抽至少 1 UR | 含保底長期 UR |
| --- | --- | --- | --- | --- | --- | --- |
| 87/10/3% | 30 | 19.97 | 23 | 26.26% | 45.62% | 5.01% |
| **75/20/5%** | **25** | **14.45** | **14** | **40.13%** | **64.15%** | **6.92%** |
| 65/27/8% | 20 | 10.14 | 9 | 56.56% | 100% | 9.86% |

三組 SR+ 保底均為 10 抽。建議組含保底長期稀有度約 R 72.26%、SR 20.82%、UR 6.92%。在保底重置後的首次 UR 機率：5 抽 22.62%、10 抽 40.13%、15 抽 53.67%、20 抽 64.15%、25 抽 100%。首張 UR 不是保證首張未持有 UR 或指定卡；若池內 5 張 UR 等權，普通抽指定 UR 機率為 1%，UR 保底當抽指定卡為 20%。可保留已核准方向的重複卡戰略點/指定兌換提案，避免玩家被隨機收藏卡住。

### 可重現方法
令 p 為普通 UR 機率、N 為 UR 硬保底。首次 UR 累積機率在 n<N 時是 1-(1-p)^n，在 n>=N 時是 1。平均抽數 E=(1-(1-p)^N)/p；長期 UR 率=1/E。完整三稀有度長期率以一次 UR 重置到下次 UR 的週期遞推：
初始 live[0]=1（連續無 SR+ 次數）。逐抽 n=1..N，對每個 live[s] 質量 q：
u=(n==N?1:pUR)，r=(n==N 或 s==9?0:pR)，sr=1-u-r。累加各稀有度期望次數 q*u、q*r、q*sr；下一狀態 liveNext[0]+=q*sr、liveNext[s+1]+=q*r；UR 結束此週期。總期望次數相加得 E，各稀有度期望次數除 E 即長期含保底比例。三組 UR 終止機率和均為 1（浮點誤差內）。本研究用上述遞推實算，不是隨機抽樣；未宣稱已跑遊戲。

## 3. 經營節奏與後續

main config（blob 986bf912761508a5729c4b03c8fdb8f15d745b6c）起訖年 1987/2030。實際各公司/策略的可獲券量尚未量測。先以每遊戲年 2–4 張券做敏感度情境，非核定發券數或實測：建議組平均首張 UR 約 3.6–7.2 遊戲年，25 抽上限約 6.25–12.5 年；若發券明顯少於此，先調整里程碑獎勵/直接指定卡，而非盲目拉高 UR 率。公司陷入困境不應因無法獲獎而永久落後；保留基礎牌組的策略競爭力，免費、無限時、無購買刺激。

請 Lead 將 75/20/5、10/25 作 MVP 測試組，另比較低/高組。先做牌池稀有度/時代/姿態配置及獎勵來源清單、可達成性；明定券與點數來源、不可重複領取；記錄獨立 RNG、存檔/讀檔/種子及公開機率。實際開局與早期卡池必須各稀有度都有合法候選才能承諾上述機率，否則改用明示規則或直接獎勵，禁止靜默重抽、空池吞券或顯示不存在的卡。各卡稀有度不等於單張指定概率，顯示實際 eligible 名單與各自機率。用固定 seed 對照不同公司/難度/遊戲年代，記錄券量分布、首張 UR、收藏唯一數、重複兌換、全 UR 與無抽卡勝率、訂單與財務平衡；檢查 3/4/5 星相剋、AI 牌組深度公平性及全功能關閉相容。此前不承諾最終平衡率，不將 R-032 標完成。
