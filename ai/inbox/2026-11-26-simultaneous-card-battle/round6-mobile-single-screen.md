# R6-M 手機單畫面介面修訂（2026-11-26）

擁有者新裁示：手機版應整合成單一畫面可操作，不要上下拉。R6-M 本地試玩候選完成，待擁有者實機驗收；不改星級、相剋、抽卡、AI、正式引擎或 R4 T 版美術。

## 實作
- 固定五個底部分頁：對戰、抽卡、卡冊、任務、設定。對戰畫面內完成支持度、人物、雙方同步揭牌、手牌、選牌確認、得點及繼續。卡牌詳情、戰報、規則、設定與存讀檔為獨立畫面。
- 卡冊每頁2/4張，任務每頁4/6項，可翻頁及篩選；不以垂直滾動瀏覽30張卡。設定提供場間JSON檔下載/匯入。極短直式視窗揭牌後暫收起手牌；短橫式左右分區；部分長卡名/成本縮略，詳情可查。完整美術總覽仍留桌面。
- 只插入 CSS/JS 介面適配器，原R6資料與61項圖像逐字一致。桌面恢復原DOM，切換尺寸不重置戰鬥。仍是免費試玩原型，原R6 AI難度/平衡及正式引擎/存檔/經營整合未完成。

## 實際驗證
- Chromium 離線 set_content，完整及Lite各7組尺寸：320x480、320x568、360x640、390x844、430x932、568x320、844x390。14/14 PASS、930次版面檢查；document與當前pane沒有溢出或捲動，控制項座標/中心命中無裁切或遮擋。
- 各context完成9項模擬任務、抽卡、全部30張卡翻頁、組牌、場間JSON下載/匯入（拒絕非法存檔）、雙方同步揭牌及3次交鋒、中英文、鍵盤、reduced motion。零JS page errors、零外部HTTP(S)請求。
- 2/2桌面1440x900及桌面→手機→桌面切換回歸PASS。file://導航被環境管理政策ERR_BLOCKED_BY_ADMINISTRATOR阻擋；未測iOS Safari、Android真機與瀏覽器工具列/安全區實際尺寸。

## 本地交付（尚未推遠端HTML/原始碼）
- Chipwar2026_R6M_單畫面手機版.zip，30檔、3,783,842 bytes，SHA256 db0df85e2fc8ac9fc0451ef160ce6f7f6722dc11ee062bef0d4b6866dc67fb0a，ZIP完整性通過。
- negotiation-r6-mobile.html SHA256 eb723acf569c2f0ee7f1afc811e597ed7f06e784e82fe624e498058c624bfc2d
- negotiation-r6-mobile-lite.html SHA256 8f38033817ea05857c78f680c20253dcf24ccf5026d7cae3587e1eb034e6fd13
- ZIP含完整與Lite HTML、source/mobile.css、mobile.js、build_mobile.py、test_mobile.py、20張實際截圖、qa/browser-results.json、identity.json、test-log.txt及README。
- 基準原R6 ZIP SHA256 234127e8769ceec526f2db7766684a788262466e77766808df36947612dcd8c0。解壓後執行 python source/build_mobile.py <R6 ZIP>、python source/test_mobile.py，需Python/Playwright/Chromium。基準ZIP不重複內附。
- 請Lead取得本對話驗收ZIP再整合；本次GitHub只提交交接文字，未提交HTML/適配器/截圖，未改main或#84美術分支，不宣告正式平衡或Gate B通過，不merge。
