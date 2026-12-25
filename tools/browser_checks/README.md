# 瀏覽器量測腳本（R-009／R-020／R-026／R-028／R-034／R-035）

這些腳本在 Chromium 裡量測介面的客觀項目（橫向溢出、聚光框尺寸、對比度、焦點外框、字串是否殘留中文等），結果作為 `REQUIREMENTS.md` 驗收項的證據。**只量測，不代替驗證者簽核**；「看起來像不像、順不順手」仍由人判斷。

## 限制

- 用 CPython 的 `chipwar.webapi` 取代 Pyodide（`serve_stub.py`），所以**沒有**驗證真正的 Pyodide 執行環境、CDN 載入、`file://` 行為。
- 只跑 Chromium；沒有 Safari、Firefox，也沒有真機。
- 對比度掃描只算文字與背景，不涵蓋圖片與裝飾。

## 執行

需要 Python 的 `playwright` 套件與已安裝的 Chromium。

```bash
python tools/build_web.py                       # 產生 dist/chipwar.html
python tools/browser_checks/serve_stub.py . dist/chipwar.html 8765 &
mkdir -p /tmp/shots
python tools/browser_checks/check_layout_r026_r028.py http://127.0.0.1:8765/ /tmp/shots > layout.json
python tools/browser_checks/check_tutorial_r020.py   http://127.0.0.1:8765/ /tmp/shots > tutorial.json
```


T21 腳本需要預設關閉的功能，伺服器要多帶第 4 個參數（設定覆蓋檔，只在該行程內與 `config.json` 深度合併，不改任何檔案）：

```bash
python tools/browser_checks/serve_stub.py . dist/chipwar.html 8766 tools/browser_checks/t21_config.json &
python tools/browser_checks/check_t21_negotiation_ui.py http://127.0.0.1:8766/ /tmp/shots . > t21.json   # all_passed 與每個組合的 checks
```

研發團隊與研發資源（R-034、R-035，預設關閉）用 `rd_config.json`：

```bash
python tools/browser_checks/serve_stub.py . dist/chipwar.html 8767 tools/browser_checks/rd_config.json &
python tools/browser_checks/check_rd_team_resources_ui.py http://127.0.0.1:8767/ /tmp/shots . > rd.json   # 沒有 R-035 的建置，資源檢查記為 null
```

若 pip 安裝的 Playwright 找不到瀏覽器，可設環境變數 `CHROMIUM_PATH` 指向現有的 Chromium 執行檔。

各腳本把 JSON 結果印到標準輸出，截圖放在第二個參數指定的資料夾。腳本不修改任何檔案。

## 各腳本量什麼

| 腳本 | 量測項目 |
|---|---|
| `check_layout_r026_r028.py` | 外部請求、「BeOS」字樣、底色、黃色標籤數、七個分頁與單頁全覽的橫向溢出與「下一季」位置、淺深色對比度、切換入口（鍵盤、觸控、不呼叫引擎、開局與遊戲中）、單頁全覽的實際操作、重整後保留、英文模式殘留中文、對話框與頂部列、鍵盤焦點外框、localStorage 被擋時的行為 |
| `check_t21_negotiation_ui.py` | R-009：年度會議與財務談判（銀行貸款）畫面的 30 秒計時（起始、≤10 秒警示、時鐘狀態）、加時鬧鐘（+15 秒、每回合一次、剩餘數量、下一回合恢復）、出牌不重置期限、時間到強制委任並關閉畫面／貸款入帳、60 秒選項、分頁轉到背景時時鐘暫停、「不限時」不觸發、覆蓋整個視窗、無橫向溢出；工作站／單頁全覽 × 桌面／手機四種組合；時間用 Playwright 假時鐘推進 |
| `check_rd_team_resources_ui.py` | R-034：研發團隊成員卡的季薪與資遣費、標題的季薪合計、應徵者季薪與簽約金、團隊滿時延攬鈕停用、請離扣資遣、延攬扣簽約金；R-035：研發資源列 5 種資源、所選科技的配方與短缺、緊急採購按鈕有效；工作站／單頁全覽 × 桌面／手機四種組合的頁面與區塊橫向溢出 |
| `check_tutorial_r020.py` | 開局自動出現、已有存檔或跳過後不再出現、十步聚光框尺寸、Esc／跳過／跑完後的視圖與焦點恢復、暫收視窗回來、卡片內中英切換、390px 貼底與無橫向溢出 |

已知結果：`check_layout_r026_r028.py` 的 `en_cjk_all_banner` 會列出遊戲名與語言鈕（預期內）；停用的「發行公司債」對比度低於 4.5:1（擁有者 2026-11-22 接受）。
