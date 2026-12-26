# R-036／R-037 試玩截圖（2026-12-26）

- 建置：`python tools/build_web.py`，以 Edge（Playwright `channel="msedge"`）開 `dist/chipwar.html?play=all`。
- `desk.png`：1366px，種子 7 玩到 1989 Q1；頂部目標列（第 1 章三個目標與進度）、1988 年度成績單（5 星、三個新紀錄徽章）。
- `chapters.png`：點目標列開啟的章節總覽。
- `mobile.png`：390px 寬，目標列換行可讀（開局事件視窗在上層）。
- 不加 `?play=` 時目標列與成績單都隱藏（同一腳本檢查），瀏覽器主控台沒有錯誤。
