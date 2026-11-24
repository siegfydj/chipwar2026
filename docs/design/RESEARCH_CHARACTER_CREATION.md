# 研究筆記：RPG 角色自創系統的生成機制（2026-11-24）

> 狀態：**研究筆記，不是決議，也不是需求**。不改任何規格、資料或程式，`REQUIREMENTS.md` 沒有登記。
> 起因：擁有者 2026-11-24 說明，「玩家角色」可以由玩家自建（隨機＋自行配點＋捏外觀），或以抽卡抽出一個角色。這是 PR-018（失敗回歸）裡「玩家本人」的答案，同時是之後轉蛋（R-032）的接口。
> 標記：**【觀察】** 是這次讀過專案資料或網路資料看到的；**【推論】** 是由觀察推出、尚未驗證的。外部資料都是改寫，不含長段引用，來源見文末。
> 若要做，依 `PANEL_REVIEW.md` 先開五人小組（新增核心流程、動存檔、牽涉美術與付費），再登記 R 編號。

## 0. 先看結論

1. 業界的角色生成大致分五類：**隨機骰點、配點、人生歷程表（lifepath）、程序化 NPC 生成、抽卡**。外觀則是另一條線：**預設臉＋少量滑桿／零件、或用種子挑零件的分層頭像**。
2. 最適合本專案的是**混合式**：先隨機生成一組候選角色（有固定總點數與上下限），玩家從中挑、再用少量點數微調，外觀用「預設＋少量零件與色票」。純骰點太容易被重骰，純配點缺少驚喜，抽卡則牽涉付費與法規，應等商業化再說。
3. 專案現有的高管效果倍率被夾在 **0.94～1.06**，所以角色本身對平衡的影響有天花板；這剛好符合 R-032 的擁有者方向（角色不當主要影響因素）。代價是「強角色」的感覺要靠特質、敘事與外觀，而不是數值。
4. 外觀是最大的未決成本：`PORTRAITS.md` §6 已把舊的像素拼接頭像降為歷史草稿，正式美術是統一的 Q 版商業卡通風格。要做捏臉，零件得依這個風格重新出圖。
5. 必須在設計時就處理：**確定性**（不動 `eng.rng`）、**防重骰**（結果寫進存檔）、**預算守恆**（總點數固定或有上下限）、**真實姓名**（自訂名稱的過濾，R-029）。

## 1. 專案現況（【觀察】）

- 高管資料（`chipwar/data/executives.json`，77 位）每人有 `operations`、`research`、`business` 三項能力、`loyalty`、`stamina`、`salary`、`archetype`（10 種原型）、`portrait`（選填）。能力範圍 10～100，三項平均約 63～68；原型以願景型、製程先鋒各 11 位最多，商業間諜只有 1 位。
- 高管效果倍率在 `config.json` 的 `executives.effects` 夾在 **0.94～1.06**，所以單一角色對研發、良率、信任的影響最多約 ±6%。
- 目前**沒有代表玩家本人的角色**；玩家的高管在 `eng.execs["staff"]`。
- 隨機規則：高管與世界相關的抽選用獨立亂數（R-030 的 `axis_rng`），不碰 `eng.rng`；存檔整份保存 `WorldSpec`。
- 美術：`PORTRAITS.md` §6（擁有者 2026-11-22 核定）要求所有可見角色統一為精緻 Q 版風格；舊的 64×80／16 色五片拼接頭像不作為正式美術基礎。美術交給 ChatGPT，Claude 接線。
- R-032（轉蛋研究，todo／P3）：擁有者方向是輕量轉蛋、角色不當主要影響因素，除非以後做對戰模式。

## 2. 業界常見機制

### 2.1 屬性怎麼來

| 做法 | 怎麼運作 | 好處 | 風險 |
|---|---|---|---|
| 骰點（隨機） | 每項屬性擲骰，例如三顆六面骰逐項相加 | 有驚喜、角色有缺點才有個性；快 | 差異大、不公平；玩家容易重骰到滿意為止 |
| 配點（point buy） | 給固定總點數，高數值的單價較高，玩家自行分配 | 公平、可重現、速度穩定 | 最佳解固定，大家做出類似的角色；偏向最佳化而非扮演 |
| 標準陣列 | 給一組固定數字，只決定放在哪一項 | 最簡單、最公平 | 沒有驚喜 |
| 混合 | 擲出一組數字再分配；或逐項隨機、再把主屬性補到固定值 | 保留隨機感，同時有一點掌控 | 設計得不好會得到兩邊的缺點，有論者認為「擲了再分配」是最糟的折衷 |

討論裡常見的區分是「角色生成」（讓骰子帶著你走）與「角色打造」（先有概念再去湊數字）：前者適合要驚喜的人，後者適合要掌控的人。【觀察】配點的缺點在多數討論裡是「千篇一律」，骰點的缺點是「不公平與重骰」。

### 2.2 人生歷程（lifepath）

- 做法：不是直接給數字，而是把角色**從出身到開局前**走一遍小遊戲：每個階段（出身、職業、事件）查表或選擇，累積技能與背景。Traveller 是早期代表，Cyberpunk 的 Lifepath 受它啟發並進一步強調「戲劇性背景」。
- 好處：每個角色都有故事可以接；很適合本專案的「半導體高階主管」，因為履歷本來就是這類角色的身份。
- 風險：隨機結果不平均，有的路徑強、有的弱，作者自己也明說這種系統產生的角色不保證平衡；若表格裡放「獨特」的背景事件，會有多位角色撞到同一個背景。早期一些系統的歷程只是敘事裝飾，對機制幾乎沒有影響——可以當作不傷平衡的做法。

### 2.3 程序化生成與「預算制」

- **Football Manager 的新生代球員**：由系統依規則生成，帶有玩家看不到的隱藏屬性（野心、職業態度等）影響成長；社群實驗顯示部分屬性在生成時就固定，其他在後續階段才定案。重點是：玩家看到的數值只是一部分，隱藏值讓「同樣的數字」有不同的未來。
- **Crusader Kings 3**：角色外觀用「DNA」儲存，DNA 由多個「基因」組成，每個基因決定一個特徵（嘴型到身高）；統治者設計器則是**點數預算制**，年齡會影響可用點數（我只查到年齡這一項的來源，其餘計價規則未驗證）。可借鏡的是：同一套資料結構同時服務隨機生成與玩家自訂。
- 【推論】對本專案：高管早就是「屬性＋原型＋特質」的資料，玩家角色用同一結構最省事。

### 2.4 外觀

- 做法一：**預設臉為起點，再用滑桿或零件微調**。業界經驗是先給預設，玩家比較容易做出好看的結果；選項的「有意義程度」比數量重要，大量沒有效果的滑桿只是假自由。滑桿適合快速跳到大致位置，不適合精確選項。
- 做法二：**用種子挑零件的分層頭像**（DiceBear、Nicedear 這類）：把名字或種子雜湊，再從每一層零件池挑一個。同一個種子永遠同一張臉，不需存圖，只存種子或零件索引。這正是專案舊 `PORTRAITS.md` 的「由 id 雜湊決定組合」做法。
- UX：「隨機」鍵很受歡迎，但需要確認視窗，避免誤觸而丟掉已調整的內容；要能存外觀預設；手機要能單手操作。

### 2.5 抽卡

- 做法：以遊戲內貨幣（可儲值）換取隨機角色，稀有度分級；**保底（pity）**分「硬保底」（累積到固定次數必出）與「軟保底」（接近門檻時機率逐步上升）。例如知名遊戲的最高稀有度基礎機率約 0.6%，約第 74 抽起機率上升，第 90 抽保證。
- 規範：【觀察】2026 年的研究顯示日本手機遊戲有抽卡機制者，九成以上有為至少一種隨機物品公布機率，但全部物品都公布的只有約四成；美國 FTC 已要求某熱門遊戲加上「綜合機率與費用範圍」的說明（可能從 1.98 到 475.20 美元不等）。結論：抽卡一旦商業化，機率揭露、費用說明與各地規範都會變成必做項目，屬於 R-032 的範圍。

### 2.6 防重骰

- 常見做法：**把結果直接寫進存檔**（抽完才存、讀檔不再重抽）；或存「種子＋亂數狀態」，讀檔後下一次抽選決定性相同；或限制存檔點、讓可重抽的東西更新得慢。用日期當種子只能嚇阻，不是萬無一失。
- 【推論】對本專案：角色生成在**開新局時一次抽完並寫進存檔**，最單純；若允許重骰，要有次數上限或成本，且重骰次數也要存。

## 3. 對照 Chipwar 的可行路線（提案，非決議）

| 代號 | 內容 | 適合 | 主要風險 |
|---|---|---|---|
| P 配點捏人 | 固定總點數分配到三項能力＋選原型＋捏外觀 | 想要掌控的玩家 | 最佳解固定；差異小 |
| R 隨機人生 | 用 2～3 步的履歷表（出身、前一份工作、一件事）決定屬性與特質 | 想要故事的玩家；不傷平衡的裝飾 | 結果不平均；背景撞車 |
| H 混合（建議） | 隨機生成 3 張候選角色（總點數同一範圍），挑一張，再用少量點數微調，外觀用預設＋少量零件 | 兩種玩家都顧到；難以無限重骰 | 工作量中等；需要小組評估 |
| G 抽卡 | 商業化後，以轉蛋取得更多候選角色 | 商業化階段 | 付費優勢、機率揭露、法規；見 R-032 |

### 設計約束（供小組參考，數值皆待平衡）

1. **預算守恆**：每個角色三項能力總和落在固定範圍；稀有度或來源不得擴大範圍（避免付費即優勢）。
2. **效果天花板**：沿用 0.94～1.06；角色影響的是風味與策略，不是勝負。
3. **同一資料模型**：玩家角色是高管資料的一種（同樣的欄位與存檔），`source`（自建、候選、抽卡）只是標記，**資格與效果都不看來源**，這樣日後加抽卡不必改規則。
4. **確定性**：生成用獨立亂數（鍵含存檔種子與創角序號），不碰 `eng.rng`；候選與微調結果寫進存檔；重骰次數寫進存檔。
5. **外觀資料化**：存零件索引與色票索引，不存圖；零件依 Q 版統一風格由 ChatGPT 出，先做「預設臉＋少量零件＋髮色膚色服裝色」的低成本版。
6. **名稱與真實人物**：自訂名稱要過濾真實人物（R-029）；玩家角色不得使用特殊或致敬角色的名稱與外觀。
7. **角色的時間**：遊戲橫跨約 1987～2030，角色要不要老化、離職、退休，是玩法與敘事的大決定（見未決事項）。
8. **平衡量測**：機器人加入「玩家角色」輸入：隨機抽角色各跑 100 局，失敗率差異要在容許範圍內（門檻待小組訂）；擺爛機器人仍要失敗。
9. **手機 390px**：創角分步驟（候選、微調、外觀、確認），一屏一個主要動作。

## 4. 與 PR-018 的關係

- 擁有者的回答把「玩家本人有高幹角色」解成：**玩家角色**。回歸機制的轉職人選因此是玩家角色（而不是名冊裡別的高管）。
- 回歸資格與起點**不得依角色稀有度或取得方式縮放**，否則付費抽到的角色等於付費買「第二次機會」。
- 玩家角色要先存在，回歸機制才有人選；所以 PR-018 的階段 2 排在玩家角色之後。

## 5. 未決事項（需擁有者裁示）

1. **路線**：P 配點、R 隨機人生、H 混合（建議）、還是先只做 H 的隨機候選，不做捏外觀？
2. **屬性**：沿用現有三項能力（營運、研發、商務）與 10 種原型，還是新增專屬於玩家角色的屬性？
3. **時間**：角色會老化、離職或退休嗎？若不會，43 年的時間跨度是否可接受？
4. **名稱**：可自由輸入，還是從名單選？輸入的名稱要不要過濾？
5. **重骰**：開局可重骰幾次？要不要成本？
6. **外觀範圍**：第一版要預設臉＋少量零件，還是完整捏臉？零件由 ChatGPT 出的時程？
7. **抽卡預留**：現在就在資料裡預留稀有度／來源欄位，還是商業化時再加？
8. **流程**：（擁有者 2026-11-24 回覆：不另開 PR-019 登記；五人小組只研究「創造角色系統怎麼做」。）後續由擁有者指定何時開這個小組；是否登記 R 編號與優先級仍未定。

## 6. 來源

- 骰點與配點：ENWorld〈Worlds of Design: Rolls vs. Points in Character Building〉討論串（https://www.enworld.org/goto/post?id=7989922 、 https://www.enworld.org/goto/post?id=7984932 、 https://www.enworld.org/goto/post?id=7986621 、 https://www.enworld.org/goto/post?id=7985021 ）。
- 人生歷程：Black Gate〈Many Paths of Character Creation〉（https://www.blackgate.com/2020/09/15/many-paths-of-character-creation/ ）、dampfkraft〈Lifepaths in Tabletop RPGs〉（https://www.dampfkraft.com/games/lifepaths.html ）、Eclipse Phase 人生路徑說明（https://eclipsephase.github.io/en/SUPP/02-CO/01/01-life-path-character-creation.html ）、RPG.net 專欄（https://www.rpg.net/news+reviews/columns/chopshop28jan03.html ）。
- 程序化生成：Football Manager 隱藏屬性（https://www.videogamer.com/?p=1131692 ）、新生代分析（https://www.inkl.com/news/does-a-head-of-youth-development-actually-matter-in-fm26-one-player-analyzed-800-newgens ）；Crusader Kings 3 統治者設計器（https://www.pcgamesn.com/crusader-kings-3/ruler-designer-ck3-patch-12 ）與外觀 DNA 開發日誌（https://forum.paradoxplaza.com/forum/threads/ck3-dev-diary-34-its-all-about-appearances.1406933/page-4 ）。
- 外觀：Game Developer〈How to help non-professional players better customize their character faces?〉（https://www.gamedeveloper.com/design/how-to-help-non-professional-players-better-customize-their-character-faces- ）、bugnet〈How to design a character creator〉（https://bugnet.io/blog/how-to-design-a-character-creator ）、DiceBear 風格文件（https://www.dicebear.com/create-styles/from-scratch/index.md ）、Nicedear 說明（https://cbrtl.github.io/posts/nicedear ）、魔獸世界創角介面改版說明（https://warcraft-secrets.com/news/shadowlands-an-inside-look-at-the-character-creation-ui-redesign ）。
- 抽卡：Gacha game（維基百科，https://wikipedia.com/wiki/Gacha_game ）、日本手機遊戲抽卡機率揭露研究（https://www.jstage.jst.go.jp/article/digrajproc/16/0/16_83/_article/-char/en ）、FTC 要求的抽卡說明報導（https://www.gamesradar.com/games/open-world/thanks-to-the-ftc-genshin-impact-has-to-say-the-quiet-part-out-loud-obtaining-a-single-character-can-cost-up-to-usd475 ）、保底機制說明（https://gamespace.com/all-articles/news/genshin-7-1-odds-what-gacha-pulls-really-tell-you/ ）。
- 防重骰：bugnet〈How to fix RNG save scumming〉（https://bugnet.io/blog/how-to-fix-rng-save-scumming-by-reloading-before-a-loot-roll ）、Tim Cain〈Randomness in games〉整理（https://turbo-wiki.pages.dev/tim-cain/system-design/randomness-in-games ）、Unity 討論串（https://discussions.unity.com/t/how-do-you-handle-save-scumming-in-mobile-games/822235 ）。
- 專案內：`chipwar/data/executives.json`、`chipwar/data/config.json`（`executives.effects`）、`docs/design/PORTRAITS.md`（§6）、`docs/design/EXECUTIVES_FACTIONS.md`、`REQUIREMENTS.md`（R-021、R-032）、`docs/design/decisions/PR-018-comeback-run.md`。
