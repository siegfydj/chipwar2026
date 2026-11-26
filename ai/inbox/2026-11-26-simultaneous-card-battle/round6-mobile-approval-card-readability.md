# R6-M 擁有者驗收通過／R6-MC 卡牌用途辨識修訂（2026-11-26）

## 擁有者裁示
- 「手機版過關」：R6-M 玩家版面驗收 PASS。受驗收 ZIP SHA256 db0df85e2fc8ac9fc0451ef160ce6f7f6722dc11ee062bef0d4b6866dc67fb0a，見 [round6-mobile-single-screen.md](round6-mobile-single-screen.md)。保持單一視窗、固定五分頁、卡冊／任務翻頁，無整頁上下捲動；不重新選手機版型。使用者未指明手機型號、瀏覽器或實測方式，故不宣稱獨立 iOS/Android 真機測試已通過。
- 「卡牌的be os 風格是沒有問題 但務必讓人一眼能看出來理解這牌的用途」：T 版 BeOS 卡框已獲肯定，不重畫已核准角色、卡框或美術；卡牌用途辨識仍需改善。R6-MC 為本輪新候選，尚未獲使用者驗收。
- 美術及手機版面核定與玩法平衡、正式引擎整合分開；不以此次裁示放行 Gate B 或 #84 合併。

## R6-MC 修改
- 42 張卡（30 玩家／12 對手）全部使用短而有辨識性的中英商務用途標籤。例如競爭性報價→降低單價、良率透明報告→證明良率、營運持續計畫→保障供應、雙地供應規劃→雙廠備援。
- 星級與相剋同時可見：藍色「數據克關係」、綠色「關係克條件」、暖黃「條件克數據」，英文 Data > Trust / Trust > Terms / Terms > Data。以文字和顏色雙重提示，不靠顏色辨識。選牌、揭牌、卡冊、抽卡結果與詳情一致。原全名保留於詳情、桌面卡尾及可及性標籤；AI 虛擬副本使用來源卡標籤，不洩漏蓋牌。
- 用途為商務情境描述，不是新增獨立牌效；R6 仍僅按星級與相剋計分，現有成本是試玩顯示、未接正式引擎。部分卡仍共用原核准分類插畫，未新增逐卡專屬插畫；是否需要逐卡獨立圖案，須依玩家辨識驗收再決定。
- 兩 HTML 透過可逆 UI-only 替換及 CSS 插入生成；逆向復原與基準 R6-M 完全一致，原圖像、權威資料、卡牌 catalog、抽卡 RNG、設定、引擎皆未改。最短英語視窗初次出現 5px 按鈕溢出，移除選牌列重複相剋資訊並縮小極短視窗插畫高度後重測通過。

## 驗證與本地交付
14/14 Chromium 手機 context（完整版／Lite × 320x480、320x568、360x640、390x844、430x932、568x320、844x390），930 次版面檢查，兩版桌面與桌面→手機→桌面回歸均通過。雙語、全部30張卡翻頁、42標籤 ID 核對、三次交鋒、任務、抽卡、牌組、場間匯出匯入、鍵盤與減少動態效果、無整頁水平/垂直溢出、零 JS page errors / 外部 HTTP(S) 請求。file:// 仍遭 Chromium 管理政策阻擋；實測為離線 set_content。沒有新增真機、盲看辨識或獨立QA證據。

- ZIP：Chipwar2026_R6MC_卡牌辨識版.zip；34檔，3,831,009 bytes，SHA256 8d23cf69bc1e730939df0b3ee15d8e56552522994535f92fd0d6aec61bb7661b。完整性驗證通過。
- 完整 HTML SHA256 98f15f8f70bc87d579dfae7776f1b95e3b43ed5a38130ddfee5288eb425afc2d；Lite SHA256 3426275d26bf5e9a911bf8f3d632a2d31be177997a1083296e16eae96cf068c9。
- ZIP 包含兩份自含 HTML、42 筆 TSV、CSS、build_readable.py、test_readable.py、實際截圖及合併 QA JSON。以 R6-M ZIP 為建置輸入，執行 python source/build_readable.py <R6-M ZIP>；測試 python source/test_readable.py（Chromium/Playwright）。
- 同目錄提交 card_purpose.tsv、card_readability.css，核對 Git blob 與本地實測檔一致。建置器、測試腳本、完整 HTML／截圖及 ZIP 仍在本地驗收包，未推到 #84，未部署。Lead 取得驗收包驗證 SHA 後再整合。保留原 T 美術、R6 規則；原 AI 難度曲線、成熟期低星弱勢、正式引擎/經營/存檔與獨立 QA 未解決。不推 main、不 merge、不宣稱 Gate A/B 技術通過。
