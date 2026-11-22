# Q 版正式角色 ID 與美術資產契約

狀態：第一階段已實作（manifest + 自動測試）；**共 23 位真實高管個別肖像已獲擁有者 2026-11-22 核准，圖片尚未上傳 GitHub 或接入遊戲**。其餘人物仍待個別驗收。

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


## 第一批四位個別肖像候選（2026-11-22 已核准）
- 已製作四人 Q 版候選：`exec_055` 張忠謀、`exec_057` 曹興誠、`exec_062` 張汝京、`exec_077` 梁孟松。
- 離線驗收包：`chipwar_historical_chibi_four_review_v1.zip`，內含 `review.html`、4 張 `assets/exec_*.webp`、候選資料與原始四格概念圖；該 ZIP 僅在本次對話的交付環境，**沒有**上傳 GitHub。
- **驗收紀錄：** 擁有者明確回覆「四位真人高管 Q 版肖像驗收通過，依照目前的美術與身份映射繼續製作。」四個 ID（055、057、062、077）的 `identity_art_approved=true`。因圖片尚未入 GitHub，`portrait_asset` 繼續保持 null，**不得宣稱前端整合完成**。
- 相關獨立的歷史真人照片僅作人物外觀研究參考；候選 Q 版素材不直接描摹既有照片。

## 第二批四位肖像（2026-11-22 已獲擁有者核准）

- 已依統一 Q 版畫風產出：`exec_056` 曾繁城、`exec_058` 尹鍾龍、`exec_059` 權五鉉、`exec_060` 李潤雨（依四格圖左上、右上、左下、右下）。
- 交付離線 ZIP：`chipwar_historical_chibi_batch2_review.zip`，包含四張 WebP、候選圖、ID JSON、離線 `review.html`。
- **驗收結果：PASS。** 擁有者回覆「四位真人高管 Q 版肖像驗收通過，依照目前的美術與身份映射繼續製作。」已核准的是人物造型，不是每一項歷史或生物特徵都經獨立考證。ZIP 存於本次對話附件環境，未上傳 GitHub。
- 已將 `exec_056`、`exec_058`、`exec_059`、`exec_060` 標記為 `owner_approved_asset_not_uploaded`，並更新回歸測試；`portrait_asset` 仍是 null。

## 第三批四位肖像（2026-11-22 已獲擁有者核准）

- 依同一已核准 Q 版畫風製作候選：左上 `exec_061` Doug Grose、右上 `exec_063` Pat Gelsinger、左下 `exec_064` Randhir Thakur、右下 `exec_065` 蔣尚義。
- 可離線開啟的審查包：`chipwar_historical_chibi_batch3_review.zip`（`review.html`、四張 WebP、`candidates.json` 及原始候選合圖）。
- **驗收結果：PASS**。擁有者明確回覆第三批四位 Q 版肖像驗收通過、要求記錄到 GitHub。`exec_061`、`exec_063`、`exec_064`、`exec_065` 已記錄 `owner_approved_asset_not_uploaded`、審查包與驗收日期；`portrait_asset` 仍為 null。人物特徵未宣稱經獨立史實查證。

## 第四批四位肖像（2026-11-22 擁有者驗收通過）

- 左上 `exec_069` 何晶、右上 `exec_070` Barry Waite、左下 `exec_072` 謝松輝、右下 `exec_073` Hector Ruiz。
- 已製作離線檢視包 `chipwar_historical_chibi_batch4_review.zip`，包含 4 張 WebP、候選合圖、`candidates.json`、`review.html` 與 README。
- **結果：PASS**。擁有者回覆「第四批四位高管：驗收通過」，已於 manifest 標記四人 `owner_approved_asset_not_uploaded`；二進位圖片尚未上傳，所以 `portrait_asset` 仍為 null。
- 使用者先前提出將「郭台銘那張改老改醜」之美術調整，其指涉可能和目前正規 `exec_055`～`exec_078` 名冊不同，未查明確對應前不得錯綁成任何史實人物 ID。

## 2026-11-22 美術偏差修正與郭台銘需求

- **唯一核准畫風：** 使用者先前驗收的精緻 Q 版大頭小身、深色粗輪廓、柔和漸層與生動表情；後續任何扁平企業簡報風示意圖不得視為角色設計或交付。
- **改錯對象糾正：** 使用者原意是調整**郭台銘（Terry Gou）**的年齡感及較粗獷的臉部造型，不是 Doug Grose（`exec_061`）。曾經把第三批左上角 Doug Grose 畫老的變體一律作廢，不取代第三批原始已核准版。
- **身分查核：** `chipwar/data/executives.json` 現有 77 位名冊中尚未找到郭台銘／Terry Gou 條目，也沒有可確認的正式 `exec_*` ID。未經人物資料規格及 ID 核定，不能把郭台銘綁定其他人物或宣稱已進遊戲。
- **第四批已核准：** `exec_069`、`exec_070`、`exec_072`、`exec_073` 已獲個別肖像通過；仍不得借用無關四人商業插畫代替。
- **安全開發順序：** 將郭台銘製作為獨立、未綁定遊戲 ID 的 Q 版候選並核對人物特徵；其他高管依 manifest 既有 ID 製作，不變更引擎、史實／架空規則及創辦人不能挖角名單。

## 郭台銘獨立 Q 版候選 v1（2026-11-22）

- 已依擁有者要求建立年長、臉部線條更粗獷的郭台銘 Q 版候選，**未再更動 Doug Grose 的第三批已核准原圖**。
- 對話交付包：`chipwar_terry_gou_chibi_review_v1.zip`（內含單獨 WebP、`candidate.json`、離線 `review.html`）；GitHub 尚未存入 WebP。
- **角色 ID：未分配。肖像：擁有者已驗收通過。** `chipwar/data/executives.json` 名冊未列郭台銘，不得虛構 `exec_` ID 或擅自擴寫史實人才規則。

## 2026-11-22 第四批與郭台銘驗收裁示

- 擁有者明確核准郭台銘年長 Q 版修訂稿，以及第四批 `exec_069` 何晶、`exec_070` Barry Waite、`exec_072` 謝松輝、`exec_073` Hector Ruiz 四張肖像。
- manifest 現為 **16/23 已核准史實高管**。另郭台銘獨立美術候選已核准，但 **不在 23 位名冊中**，`character_id=null`，不得捏造 ID 或取代 Doug Grose；不等於新增可玩角色。
- 所有核准素材目前仍在對話交付包，未經 GitHub 實際圖片入庫與遊戲驗收；`portrait_asset=null` 正確保留。
- 後續美術仍遵守已驗收 Q 版，不使用無關的扁平企業簡報圖。

## 第五批四位 Q 版肖像（2026-11-22 擁有者已核准）

- 左上 `exec_074` Jim Doran（GlobalFoundries）、右上 `exec_075` Bruce McDougall（GlobalFoundries）、左下 `exec_076` 王寧國／David N. K. Wang（SMIC）、右下 `exec_078` Keyvan Esfarjani（Intel Foundry）。
- 已產出：`chipwar_historical_chibi_batch5_review.zip`，內含原始四格 PNG、4 張 WebP、`candidates.json`、可離線開啟的 `review.html` 和 README。套用已核准 Q 版造型；圖片本身不含姓名，人物對照由 JSON/HTML 提供。
- **已驗收 PASS**。擁有者已明確核准四位肖像；對應的 `identity_art_approved` 已設為 true，`portrait_status` 設為 `owner_approved_asset_not_uploaded`。未宣稱獨立史實照片核實；`portrait_asset` 仍為 null。
- 資產 ZIP 在當前對話工作區，不可宣稱已存入 GitHub 或已串到遊戲。這次只提交驗收紀錄。

## 第五批正式驗收裁示與未完成項目

- 2026-11-22：擁有者明確核准 Jim Doran、Bruce McDougall、王寧國、Keyvan Esfarjani 四人的 Q 版肖像，manifest 進度 **20/23**。
- **尚未驗收的 3 位：** `exec_067` 劉英達（I. D. Liu）、`exec_068` 宣明智（John Hsuan）、`exec_071` John Martin。這三筆名冊中的 `historical.verified=false` 是履歷史實查證狀態，跟人物美術核准是兩種不同的維度，不可混用。
- GitHub API 支援 Git blob 的 base64 上傳，但現有工作階段的 connector 與本機素材跨環境傳遞未完成，因此二進位圖像仍未進 repo；不得把 manifest 的 `portrait_asset` 指向不存在的檔案。下一個整合 PR 應以原圖檔實際上傳並以瀏覽器驗證載入為準。

## 第六批：剩餘三位人物候選與頭像預覽入口（2026-11-22）

- 已製作最後三名史實名冊人物候選，依三格圖左至右：`exec_067` 劉英達（I. D. Liu）、`exec_068` 宣明智（John Hsuan）、`exec_071` John Martin。離線驗收包 `chipwar_historical_chibi_batch6_review.zip`，包含三張 WebP、原始 PNG、名冊 JSON 與 `review.html`。
- **三位均未獲個別肖像驗收**；同時三筆史實資料均標記 `historical.verified=false`，美術驗收與史實驗證是兩條獨立流程。不能因為畫出候選就當成史實核實。
- 新增 `web/art/preview.html`：以相鄰 `chibi_character_manifest.json` 為來源，顯示 23 位角色、篩選已核准／待核准／缺少圖片，沒有正式圖片時展示清楚占位與核准狀態。讀取失敗要顯示明確錯誤，對話中的離線 ZIP `review.html` 仍可獨立查看。
- **遊戲接入未完成**：目前 20 位已核准肖像的圖片二進位尚未入 GitHub；`portrait_asset=null`，`preview.html` 只能展示 ID 與狀態占位，不可宣稱已有完整角色畫面。下一步需提交真實圖片、測試檔案載入後，再整合到遊戲人物元件。

## 第六批正式核准與入庫／遊戲預覽實作（2026-11-22）

- **人物美術 23/23 PASS**。使用者明確核准 `exec_067` 劉英達、`exec_068` 宣明智、`exec_071` John Martin，最後三位已寫入 manifest 並標 `owner_approved_asset_not_uploaded`。這三人的歷史履歷 `historical.verified=false` 不變，不能用美術核准取代史實查證。
- 提供嚴格匯入工具 `tools/import_approved_chibi.py`：使用六批**原始核准 ZIP**，逐個驗證 WebP header、精確角色 ID 與對應審查包，缺檔、重複、錯誤來源一律拒絕；成功後才寫入 `web/art/portraits/exec_*.webp`，更新 manifest 的路徑、SHA256、來源與 committed 狀態。
- 輸出專案可使用的 **23 張原始核准 WebP 資產包** `chipwar_23_approved_portraits_repo_assets.zip`（含 `web/art/portraits/`、`ASSET_PROVENANCE.json`、`README.md`，共 23 張；生成與檔案完整性在本次對話環境驗證通過）。注意：此 ZIP 尚在對話檔案，不在 GitHub repo。所有圖片都由核准 ZIP 原樣複製，沒有重新生成。
- `web/art/preview.html` 已增加讀取與篩選；`web/index.html` 角色面板加「開啟高管肖像總覽」入口；`tools/build_web.py` 將 `web/art` 作為外部靜態檔複製至輸出 `dist/art`，不把圖片內嵌進 Pyodide 單檔 bundle。
- 新增嚴格匯入與預覽部署測試；工作區利用原始六批 ZIP 做了 23 張 WebP 的匯入 dry-run 與完整匯入驗證，均通過。GitHub Actions 新 HEAD 的 CI 尚需另看結果，不能以本地工具檢查取代 CI。
- **未完成事項**：GitHub PR #92 目前仍未提交二進位 WebP；manifest 的 `portrait_asset` 保持 null，遊戲中的實際高管個別卡片尚未顯示人像。將核准圖片入庫後須在正式部署連結檢查並確保 23 張均可載入，之後再完成個別人物卡片元件。
- 郭台銘新版仍為核准但未進人物名冊的獨立素材，不能擅自造 ID 或混入 23 張。

## 2026-11-22 人物史實補查已完成（取代舊版「三人待查」記錄）

- **已新增查證包** `docs/handoff/EXECUTIVES_HISTORY_VERIFICATION_20261122.md`，包含逐條來源、角色年份更正、未證實部分的保留口徑。
- `exec_067` 劉英達：可用年修至 1987–2002；公司履歷證據涵蓋 1980–2002。
- `exec_068` 宣明智：1982 年加入聯電、1991 年任總經理及 2006 年董事職務結束均可證實；遊戲 1987–2006 不改。
- `exec_071` John Martin：遊戲起年修至 1998；1998–至少 2004 的任職紀錄核實，但 2009 年末仍為遊戲上限，**不是已查實的離職年份**。另有 `end_year_verified=false` 明確註記。
- 以上三人均已將 `historical.verified=true` 用於已核實之**身分與關鍵任職事實**，不是用來證明人物資料中的每一個推定年；詳見該查證包的 `verified_scope` 欄位。
- 本節為較新的查證結論，優先於本文前段「三筆仍待查證」的舊交接敘述。美術 23/23 PASS 不受影響。

## 2026-11-22 已核准圖片鎖定與一次性匯入（PR #92）

- `web/art/APPROVED_PORTRAIT_SHA256.txt` 已提交 23 張核准 WebP 的精確 SHA-256，不只檢查圖片檔名：任何換臉、錯裁切、重新生成或其他位元組不同的圖片都拒絕匯入。
- `tools/import_approved_chibi.py` 增加 `--bundle`：直接讀取本次對話交付的 `chipwar_23_approved_portraits_repo_assets.zip`，從 `ASSET_PROVENANCE.json` 驗證 23 張檔案大小、來源 ZIP、實際 SHA-256 與核准清單；重建六批來源關係後執行嚴格匯入。
- 在有完整 Git 工作目錄且已取得核准 ZIP 的環境，先執行：

  ```bash
  python tools/import_approved_chibi.py --bundle chipwar_23_approved_portraits_repo_assets.zip --dry-run
  python tools/import_approved_chibi.py --bundle chipwar_23_approved_portraits_repo_assets.zip
  python -m pytest -q tests/test_chibi_art_manifest.py tests/test_import_approved_chibi.py
  ```

- 第二條命令會實際寫入 `web/art/portraits/exec_*.webp` 並更新 manifest 的 `portrait_asset`、`portrait_sha256` 與來源；**務必再將這些變更提交 PR #92** 才算真正 GitHub 入庫。
- 目前 GitHub 連接器只收到 repo 文字更新，不能直接讀取這個對話沙盒中的 WebP 原始位元組。因此 **`portrait_asset` 仍維持 null**，CI 的文字檢查 PASS 不等於正式圖片已部署。

## 2026-11-22 遊戲內頭像面板銜接（讀取層）

- `chipwar/webapi.py` 在高管系統實際啟用時輸出 `executives.snapshot()` 內的 `staff`，未啟用時不增加 `executives` 欄位。此變更只讀，不改招募、職位、存檔格式、史實／架空規則。
- `web/index.html` 的「人物與情報」面板依現有 staff ID 搜尋高管 manifest 中的**實際圖片路徑**。符合 `art/portraits/exec_NNN.webp` 格式且檔案可讀時才顯示人物肖像、姓名與職位；缺檔／失敗則顯示占位，不借用錯誤人物圖像。
- 本工作屬於**顯示讀取層**，並非完整員工管理畫面、人才市場或 Q 版動畫功能已驗收。二進位圖片仍未提交 GitHub；圖像預覽目前維持缺檔狀態，不宣稱已完成上線。
- 新增 regression 檢查：高管啟用時 webapi 可取得 staff ID、停用時無此欄位；其他 CI 必須使用最新 HEAD 重新驗證。

## 2026-11-22 Claude 審查更正與現行驗收口徑

- 權威名冊為 `chipwar/data/executives.json` 的 **23 位** `historical` 人物，`exec_066` 為刻意保留空號。#91 文件中先前曾有 24 人說法，已在其合併前更正為 23 人。
- 正式頭像總覽入口採 **`art/preview.html`**，不是早期 T14 文件的 `?portraits=1`。該 query-string 只屬舊像素組裝構想，不應用來判定本次 Q 版交付失敗；待下一次規格整理將舊條文標為 superseded。
- Claude 2026-11-22 對 HEAD `563ffa5` 提出 `CHANGES_REQUIRED`：P1 圖片遭裁切、預設狀態錯稱「未入庫」。本次修正使人物圖採 `100% × 100%` 且 `object-fit:contain`；缺少員工名冊時區分高管系統未啟用、尚未指派、高管圖片無法載入等狀態。
- P2 同步修正職位本地化、過時的藝術階段提示、ARIA 包裹標籤、讀圖失敗剪影恢復、每張原始 WebP 位元組 Hash 回歸測試、匯入器解壓上限與 staged rollback、預覽頁禁用「BeOS Workstation」文字、PR 內文虛假舊狀態，以及薪資數字非必要格式差異。
- 現有 23 張肖像**已入庫並且 owner-approved**，但瀏覽器桌機/手機的裁切 P1 是否已真正消除，仍必須由 Claude 按最新 HEAD 在真實畫面再次獨立驗收。PR 繼續維持 Draft。
