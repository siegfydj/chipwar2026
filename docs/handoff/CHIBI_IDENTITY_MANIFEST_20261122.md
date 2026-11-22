# Q 版正式角色 ID 與美術資產契約

狀態：第一階段已實作（manifest + 自動測試），**正式人物素材尚未驗收／上傳**。

## 已完成
- `web/art/chibi_character_manifest.json`：從 `chipwar/data/executives.json` 中的 23 位 `historical` 高管建立固定 ID 與來源年份、所屬公司、不可挖角標記、史實查證狀態。
- `tests/test_chibi_art_manifest.py`：測試名單唯一性、與引擎名冊完全對齊、創辦人三人禁止挖角、三筆待查證名單，以及未完成肖像不可標成已驗收。
- 本次對話曾驗收的六人 Q 版圖只有**造型 PASS**，在 ZIP `chipwar_chibi_approved_six_v1.zip` 中；其六個 prototype 尚未被指派為真實高管，不屬於 GitHub 已上傳資產。

## 避免誤判的規則
- `owner_approved_style=true` 表示整套 Q 版造型已核准，**不**代表 23 位真實人物肖像各自核准。
- `portrait_asset=null` 代表前端不可宣稱已載入正式肖像，不能用 proto 人物冒充真人。
- 史實／架空可選不同的人物登場與招募行為，`character_id` 與畫風都維持穩定。
- `exec_055` 張忠謀、`exec_057` 曹興誠、`exec_062` 張汝京三位不能被挖角。
- `exec_067`、`exec_068`、`exec_071` 仍存在史實查證缺口，繼承既有未驗證註記，不能自動改成 verified。

## 後續實作
1. 將驗收六人參考圖與裁切 WebP 完整納入 GitHub 的二進位資產；本 PR 不謊稱已做。
2. 依人物真實外觀特徵繪製獨立 Q 版肖像，逐批產出能對應 ID 的圖檔，必要時由擁有者做人物辨識驗收。
3. 再接上 `web/index.html` 的頭像總覽與遊戲 UI，驗證桌機、手機、遊戲載入及 CI。
4. 本 PR **不修改**遊戲邏輯、數值、存檔或原始人物年表，也不合併 #71。


## 本次新增個別肖像候選（仍需擁有者核准）
- 已製作四人 Q 版候選：`exec_055` 張忠謀、`exec_057` 曹興誠、`exec_062` 張汝京、`exec_077` 梁孟松。
- 離線驗收包：`chipwar_historical_chibi_four_review_v1.zip`，內含 `review.html`、4 張 `assets/exec_*.webp`、候選資料與原始四格概念圖；該 ZIP 僅在本次對話的交付環境，**沒有**上傳 GitHub。
- **核准關卡：** 擁有者已核准統一畫風，但未核准這四位人物各自的外觀辨識度。不要把候選資產當成已完成、不要設定 `portrait_asset`、不要宣稱前端完成。
- 相關獨立的歷史真人照片僅作人物外觀研究參考；候選 Q 版素材不直接描摹既有照片。
