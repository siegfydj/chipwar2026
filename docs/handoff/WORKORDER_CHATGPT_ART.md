# 工單：給 ChatGPT 的美術項目（T14 人物頭像零件庫＋原創圖示組）

> 發單：Claude（設計／審查）｜驗收與合併：專案擁有者｜日期：2026-11-17
> 規格來源：`docs/design/PORTRAITS.md`（T14）、`docs/design/BEOS_VISUAL_DIRECTION.md`（視覺方向）、`docs/design/EXECUTIVES_FACTIONS.md`、`docs/handoff/incoming/executives_draft.json`（54 位高管，含 `archetype`）。
> 先讀 `HANDOFF.md`。**每個工作包一個 feature branch＋Draft PR，不得推 main，不得合併。** 完成後留言「等待 Claude 複審」。

## 0. 為什麼給你這包
- 美術是純資料／圖像產出，你的強項；不需要執行遊戲或測試。
- 你若沒有指令執行環境也能做：**只交付資料與預覽頁**，Claude 負責跑 lint、整合進遊戲（Canvas 繪製、`portraits.json` 載入、頭像總覽頁、測試與平衡驗收）。
- 品質由我用腳本把關：先在交付前自行對照 §4 的檢查表，再跑 `python tools/check_portraits_draft.py <檔案>`（若你的環境不能執行就跳過，我會跑）。

## 1. 硬性規則（違反即退件）
1. **全部原創。** 只參考「大眾臉」的做法（一張臉拆成數片零件，換一片就是另一個人）；**不得使用、描摹或改作任何既有遊戲、動畫、照片的圖像、像素或調色盤。**
2. **不得做出任何真實人物的肖像或可辨識的似像。** 一般 48 位高管都是虛構人物。**特殊人物 exec_049～054 本工單不處理**（另行由擁有者指示；專屬零件與外觀由擁有者核准後才做）。
3. 不新增圖檔格式的遊戲資產：頭像零件以**資料**（JSON，調色盤索引字串列）交付，由遊戲用 Canvas 繪製；預覽頁為**單檔 HTML、無外部資源、無 CDN**。
4. 不改任何遊戲規則或平衡；不動 `chipwar/` 的程式與既有資料。
5. 風格：復古像素，限定調色盤＋抖色（dithering）；不是現代插畫，也不是照片風。BeOS 方向只影響介面外殼，不影響頭像風格。

## 2. 工作包 A：頭像零件庫（優先）

### 2.1 規格（沿用 `PORTRAITS.md` §1，補上可執行的細節）
- **畫布 64×80 像素**，遊戲內整數倍放大、`image-rendering: pixelated`。
- 六類零件的**固定外框**（x,y,寬,高；座標以畫布左上為原點）與**最少數量**：

| 類別 | 外框 (x,y,w,h) | 內容 | 最少數量 |
|---|---|---|---|
| `attire` 服裝 | (0,56,64,24) | 肩膀與衣領：西裝、無塵衣、工程夾克、襯衫、套裝… | 8 |
| `lower` 下 | (0,36,64,34) | 下巴輪廓、鬍鬚、頸部 | 10 |
| `top` 上 | (0,0,64,38) | 頭型上半、髮型、額頭、帽子或頭飾 | 14 |
| `nose` 鼻 | (24,40,16,12) | 鼻子與兩頰 | 8 |
| `eyes` 眼 | (12,28,40,12) | 眼睛、眉毛、眼鏡 | 14 |
| `mouth` 口 | (22,52,20,8) | 嘴型與表情 | 10 |

- **繪製順序（由後到前）**：`attire` → `lower` → `top` → `nose` → `eyes` → `mouth`。
- **接縫契約**（任意組合都要接得起來）：
  - 臉部膚色在 `top` 的最後一列（y=37）與 `lower` 的第一列（y=36）必須**恰好佔 x∈[16,47]**（32 像素寬）；頭髮、帽子、耳朵可以超出這個範圍，但膚色不得。
  - `eyes`、`nose`、`mouth` 只能在自己的外框內有像素，且膚色像素只能落在 x∈[16,47]。
  - `attire` 的領口與 `lower` 的頸部在 y=56～69 的交會處：頸部膚色佔 x∈[26,37]。
- **調色盤（16 色）與可替換槽**：索引用單一字元 `0-9a-f`，`.` 為透明。

| 索引 | 用途 | 可替換？ |
|---|---|---|
| `0` | 輪廓線／最深色 | 否 |
| `1` `2` `3` | 膚色：亮／中／暗 | **是**（6 組膚色） |
| `4` `5` `6` | 髮色：亮／中／暗 | **是**（8 組髮色） |
| `7` `8` `9` | 服裝主色：亮／中／暗 | **是**（8 組服裝色） |
| `a` | 眼白 | 否 |
| `b` | 虹膜／眼珠 | 否 |
| `c` | 唇色 | 否 |
| `d` | 強調色（領帶、眼鏡框、胸牌） | **是**（併在服裝色組） |
| `e` | 高光 | 否 |
| `f` | 柔陰影（抖色用） | 否 |

  請給出完整 16 色固定值（十六進位）以及 6 組膚色、8 組髮色、8 組服裝色（每組以 3～4 色表示）。**整體色彩要與 BeOS 方向協調**（工作區深藍灰 `#28394A`、視窗灰 `#D7DADF`、活動黃 `#F2C94C`），頭像不要用過飽和的霓虹色。
- **每個零件要有屬性標籤**，之後用來依人物設定限制可選零件：
  - `top`：`gender_presentation`（`any`／`f`／`m`／`neutral`）、`age`（`young`／`mid`／`senior`）、`hair`（`none`／`short`／`long`／`bald`／`hat`…）、`hair_color_locked`（是否固定白髮等）。
  - `eyes`：`glasses`（`none`／`round`／`square`…）、`age_hint`。
  - `lower`：`beard`（`none`／`stubble`／`full`…）、`gender_presentation`。
  - `attire`：`style`（`suit`／`cleanroom`／`engineer_jacket`／`shirt`／`dress_suit`…）、`formality`（1～3）。
  - `nose`／`mouth`：`expression`（`neutral`／`smile`／`stern`／`worried`…）。
- 多樣性：膚色、年齡、性別呈現、髮型要**自然多元**，涵蓋台灣、美國、日本、韓國、歐洲等半導體產業常見背景，**不要刻板化或戲謔**。

### 2.2 交付檔案（放 `docs/handoff/incoming/`，不要放進 `chipwar/data/`）
1. `portraits_draft.json`
```json
{
  "version": 1,
  "canvas": {"w": 64, "h": 80},
  "boxes": {"attire": [0,56,64,24], "lower": [0,36,64,34], "top": [0,0,64,38],
            "nose": [24,40,16,12], "eyes": [12,28,40,12], "mouth": [22,52,20,8]},
  "palette": ["#1c2730", "..."],
  "skin_sets": [["#...", "#...", "#..."]],
  "hair_sets": [["#...", "#...", "#..."]],
  "attire_sets": [["#...", "#...", "#...", "#..."]],
  "parts": {
    "top":   [{"id": "top_01", "tags": {"gender_presentation": "m", "age": "mid", "hair": "short"},
               "rows": ["................................................................", "..."]}],
    "eyes":  [], "nose": [], "lower": [], "mouth": [], "attire": []
  }
}
```
   - `rows` 的**列數＝外框高、每列字元數＝外框寬**；只能用 `.` 與 `0-9a-f`。
   - `id` 用 `類別_兩位數`（如 `top_01`），不重複。
2. `portrait_assignments_draft.json`：48 位一般高管（`exec_001`～`exec_048`）各一組零件與色組，**不得有兩人五片（top/eyes/nose/lower/mouth）完全相同**；同原型（`archetype`）的人可以刻意只差一兩片（「三胞胎」趣味），但至少差一片。依原型選合理的服裝與年齡（例如 `veteran_operator` 偏資深、`rising_star` 偏年輕、`yield_master` 偏無塵衣或工程夾克）。格式：
```json
{"exec_001": {"top": "top_03", "eyes": "eyes_07", "nose": "nose_02", "lower": "lower_04",
              "mouth": "mouth_01", "attire": "attire_02", "skin": 1, "hair": 0, "attire_set": 2}}
```
3. `portraits_preview.html`：**單檔、無外部資源**，用 Canvas 讀取內嵌（或同目錄 fetch 失敗時內嵌）的 `portraits_draft.json` 與 `portrait_assignments_draft.json`，顯示：
   - 上方：48 位高管頭像總覽（放大 3 倍、顯示 id 與原型）；
   - 下方：每類零件的完整清單（逐一顯示，標 id）；
   - 一個「隨機組合」按鈕與六個下拉選單（手動組合預覽）；
   - 手機寬度可用。
   不需要美術完美，需要能讓人一眼檢查接縫與破圖。

### 2.3 工作方式建議
- 先做**一套完整的最小組合**（每類各 2～3 個）＋預覽頁，確認接縫契約沒問題，再擴充到最少數量。
- 先畫輪廓與接縫，再上色與抖色；抖色只用 `f`（柔陰影）與 `2`／`3`（膚色暗部）的棋盤格或有序抖色。
- 輸出前逐檔檢查列長度：**列長度錯誤是最常見的退件原因。**

## 3. 工作包 B：原創介面圖示組（次要，A 完成並被接受後再做）
目的：取代目前畫面上臨時用的表情符號，配合 BeOS 方向的「清楚、工具感」圖示。
- 格式：**單一 SVG 檔**，用 `<symbol id="ic-…" viewBox="0 0 24 24">`，單色（`currentColor`）描邊＋少量填色，線寬 2，端點圓或方皆可但全套一致；**可在深色與淺色主題下辨識**；不描摹 BeOS 或任何既有圖示。
- 交付：`docs/handoff/incoming/icons_draft.svg`＋`icons_preview.html`（單檔、列出全部圖示與名稱，淺深色各一排）。
- 清單（名稱即 id 後綴）：`finance` 財務、`rd` 研發、`fab` 晶圓廠、`orders` 訂單、`report` 報告、`directory` 企業名錄、`tech-tree` 科技樹、`save`、`load`、`new-game`、`sound-on`／`sound-off`、`motion`、`help`、`delegate` 委任、`negotiate` 談判、`card` 卡牌、`stance-data` 數據、`stance-trust` 關係、`stance-terms` 條件、`clock` 時鐘、`alarm` 鬧鐘、`trap` 陷阱、`shield` 豁免、`globe` 全域條件、`warning`、`lock` 擔保品鎖定、`coin` 現金、`loan` 借款、`ipo` 上市。
- 每個圖示附一行用途說明（放在預覽頁，不放進 SVG）。

## 4. 交付前自我檢查表（逐項勾選後貼在 PR 說明）
- [ ] 全部原創，沒有參考或複製既有遊戲／動畫／照片的圖像。
- [ ] 一般 48 位為虛構人物，沒有任何真實人物似像；沒有碰 exec_049～054。
- [ ] 每類零件數量達最少數量（top 14、eyes 14、nose 8、lower 10、mouth 10、attire 8）。
- [ ] 每個零件的 `rows` 列數與字元數都等於外框尺寸；只含 `.` 與 `0-9a-f`。
- [ ] 接縫契約：`top` 最後一列與 `lower` 第一列的膚色恰好佔 x∈[16,47]；頸部膚色 x∈[26,37]；`eyes`/`nose`/`mouth` 的膚色都在 x∈[16,47]。
- [ ] 6 組膚色、8 組髮色、8 組服裝色齊全，且在深色背景與淺色背景上都看得清楚。
- [ ] 48 位指派無重複的五片組合；同原型至少差一片。
- [ ] 預覽頁單檔離線可開、手機寬度可用、沒有外部資源。
- [ ] `python tools/check_portraits_draft.py docs/handoff/incoming/portraits_draft.json docs/handoff/incoming/portrait_assignments_draft.json`（若能執行）回報 0 個錯誤。

## 5. 驗收與後續（Claude 負責）
1. Claude 跑 `tools/check_portraits_draft.py`、目視預覽頁、挑出接縫或審美問題，逐項回覆修改清單。
2. 通過後 Claude 把資料轉入 `chipwar/data/portraits.json`、加正式 lint 與測試、在 `web/index.html` 以 Canvas 繪製（高管名單、派任、會議委員卡、事件卡）與 `?portraits=1` 總覽頁，確認不改規則與平衡。
3. 特殊人物 exec_049～054 的專屬零件在擁有者另行指示後再做。

## 6. PR 規範
- 分支：`art/portraits-parts-draft`（A）、`art/icons-draft`（B）。標題加 `[ART DRAFT]`，保持 Draft。
- 說明欄：交付檔案清單、§4 檢查表、你**沒有**執行過的檢查（誠實列出）、任何對規格的疑問。
- 不要修改 `docs/design/*`；規格有疑問請在 PR 留言，不要自行改規格。
